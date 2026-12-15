"""Регистрация, вход, выход и «кто я»."""

import hashlib

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_client_ip, get_current_user, get_session_token
from app.core.config import Settings, get_settings
from app.core.rate_limit import FailureRateLimiter, login_rate_limiter
from app.db.session import get_db
from app.models import User
from app.schemas.auth import AttachSessionRequest, LoginRequest
from app.schemas.user import SessionUser, UserCreate, UserRead
from app.services import auth_service

router = APIRouter(prefix="/auth")


def get_login_rate_limiter() -> FailureRateLimiter:
    return login_rate_limiter


def _set_session_cookie(response: Response, token: str, settings: Settings) -> None:
    response.set_cookie(
        key=settings.session_cookie_name,
        value=token,
        max_age=int(auth_service.SESSION_TTL.total_seconds()),
        path="/",
        # httponly: JavaScript на странице не может прочитать cookie.
        httponly=True,
        samesite="lax",
        # secure: только по HTTPS. В разработке сайт работает по HTTP.
        secure=settings.is_production,
    )


def _clear_session_cookie(response: Response, settings: Settings) -> None:
    response.delete_cookie(
        key=settings.session_cookie_name,
        path="/",
        httponly=True,
        samesite="lax",
        secure=settings.is_production,
    )


@router.post(
    "/register",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
    summary="Регистрация",
    description="Создаёт учётную запись ученика и сразу выполняет вход.",
)
def register(
    data: UserCreate,
    response: Response,
    token_only: bool = Query(default=False),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> UserRead:
    if token_only and settings.is_production:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Режим token_only отключён в production",
        )
    try:
        user, token = auth_service.register_user_with_session(db, data.email, data.password)
    except auth_service.EmailAlreadyRegisteredError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Пользователь с таким email уже зарегистрирован",
        ) from None

    if token_only:
        return UserRead.model_validate(user).model_copy(update={"session_token": token})
    _set_session_cookie(response, token, settings)
    return UserRead.model_validate(user)


@router.post(
    "/login",
    response_model=UserRead,
    summary="Вход",
    description=(
        "Проверяет email и пароль и ставит cookie сессии. После 5 неудачных попыток "
        "за 15 минут для пары «IP-адрес + email» вход временно блокируется."
    ),
)
def login(
    data: LoginRequest,
    response: Response,
    token_only: bool = Query(default=False),
    client_ip: str = Depends(get_client_ip),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    limiter: FailureRateLimiter = Depends(get_login_rate_limiter),
) -> UserRead:
    if token_only and settings.is_production:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Режим token_only отключён в production",
        )
    try:
        # Попытка занимается до проверки пароля: иначе параллельные запросы
        # успевали пройти лимит, пока первый ещё сверял хэш.
        auth_service.reserve_login_attempt(limiter, client_ip, data.email)
    except auth_service.TooManyLoginAttemptsError as error:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Слишком много неудачных попыток входа. Попробуйте позже",
            headers={"Retry-After": str(error.retry_after_seconds)},
        ) from None

    try:
        user = auth_service.authenticate(db, data.email, data.password)
    except auth_service.InvalidCredentialsError:
        # Не уточняем, что именно неверно: иначе можно подбирать адреса.
        # Попытка уже учтена при резервировании.
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Неверный email или пароль"
        ) from None
    except auth_service.InactiveUserError:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Учётная запись отключена"
        ) from None

    auth_service.clear_login_failures(limiter, client_ip, data.email)
    auth_service.delete_expired_sessions(db)
    token = auth_service.create_session(db, user)
    if token_only:
        return UserRead.model_validate(user).model_copy(update={"session_token": token})
    _set_session_cookie(response, token, settings)
    return UserRead.model_validate(user)


@router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Выход",
    description="Удаляет сессию на сервере и очищает cookie.",
)
def logout(
    request: Request,
    response: Response,
    token: str | None = Depends(get_session_token),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> None:
    expected = request.headers.get("x-loadlab-user")
    if token and expected is not None:
        current = auth_service.get_user_by_session_token(db, token)
        if current is not None and str(current.id) != expected:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Сессия изменилась",
                headers={"X-Session-Changed": "1"},
            )
    if token:
        auth_service.delete_session(db, token)
    # Cookie не очищаем: запоздалый ответ выхода старой вкладки не должен
    # удалить cookie уже нового входа. Сессия на сервере уже отозвана.


@router.post(
    "/attach",
    response_model=SessionUser,
    summary="Привязать сессию к cookie",
    description="Ставит cookie только для последней созданной сессии пользователя.",
)
def attach_session(
    data: AttachSessionRequest,
    response: Response,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> SessionUser:
    user = auth_service.get_user_by_session_token(db, data.session_token)
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Сессия не найдена")
    if not auth_service.is_latest_session(db, data.session_token, user.id):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Сессия уже заменена более новым входом",
            headers={"X-Session-Changed": "1"},
        )
    _set_session_cookie(response, data.session_token, settings)
    return SessionUser.model_validate(user).model_copy(
        update={"session_id": hashlib.sha256(data.session_token.encode()).hexdigest()[:16]}
    )


@router.get(
    "/me",
    response_model=SessionUser,
    summary="Текущий пользователь",
    description="Кто сейчас вошёл. Без действующей сессии — 401.",
)
def read_current_user(
    user: User = Depends(get_current_user),
    token: str | None = Depends(get_session_token),
) -> SessionUser:
    payload = SessionUser.model_validate(user)
    if token:
        payload.session_id = hashlib.sha256(token.encode()).hexdigest()[:16]
    return payload
