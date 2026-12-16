"""Модульные контрольные и итоговый экзамен."""

from __future__ import annotations

from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.api.deps import get_current_user
from app.db.curriculum_data import COURSE
from app.db.session import get_db
from app.models import Course, ExamAttempt, Lesson, Module, Quiz, QuizQuestion, User
from app.services.option_feedback import option_feedback

router = APIRouter(prefix="/exams", tags=["Экзамены"])


class ExamStart(BaseModel):
    module_id: int | None = None


class ExamAnswer(BaseModel):
    question_id: int
    option_ids: list[int] = Field(default_factory=list)


class ExamSubmit(BaseModel):
    attempt_id: int
    answers: list[ExamAnswer]


def _published_questions():
    return (
        select(QuizQuestion)
        .join(Quiz, Quiz.id == QuizQuestion.quiz_id)
        .join(Lesson, Lesson.id == Quiz.lesson_id)
        .join(Module, Module.id == Lesson.module_id)
        .join(Course, Course.id == Module.course_id)
        .where(
            Course.is_published.is_(True),
            Lesson.is_published.is_(True),
            Quiz.is_published.is_(True),
        )
        .options(selectinload(QuizQuestion.options))
    )


def _question_payload(item: QuizQuestion) -> dict:
    return {
        "id": item.id,
        "text": item.text,
        "options": [
            {"id": option.id, "text": option.text}
            for option in sorted(item.options, key=lambda option: option.position)
        ],
    }


@router.get("/modules", summary="Модули для контрольных")
def modules(db: Session = Depends(get_db)) -> list[dict]:
    rows = db.execute(
        select(Module.id, Module.title, Module.position, func.count(QuizQuestion.id))
        .join(Lesson, Lesson.module_id == Module.id)
        .join(Course, Course.id == Module.course_id)
        .join(Quiz, Quiz.lesson_id == Lesson.id)
        .join(QuizQuestion, QuizQuestion.quiz_id == Quiz.id)
        .where(
            Course.is_published.is_(True),
            Lesson.is_published.is_(True),
            Quiz.is_published.is_(True),
        )
        .group_by(Module.id, Module.title, Module.position)
        .order_by(Module.position)
    ).all()
    return [
        {"id": module_id, "title": title, "position": position, "questions": count}
        for module_id, title, position, count in rows
    ]


@router.post("/start", summary="Начать экзамен и зафиксировать набор вопросов")
def start(
    data: ExamStart,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    if data.module_id is not None:
        module = db.get(Module, data.module_id)
        if module is None:
            raise HTTPException(status_code=404, detail="Модуль не найден")
        query = _published_questions().where(Lesson.module_id == data.module_id)
        limit = 10
    else:
        # Дополнительная неделя доступна в отдельной контрольной.
        # Уже выданные экзамены проверяются по прежнему набору ID.
        query = _published_questions().where(
            or_(
                Course.slug != COURSE.slug,
                Lesson.content_key.is_(None),
                ~Lesson.content_key.startswith("w9-l"),
            )
        )
        limit = 20
    items = db.scalars(query.order_by(func.random()).limit(limit)).all()
    if len(items) < limit:
        raise HTTPException(status_code=422, detail="Недостаточно опубликованных вопросов")
    attempt = ExamAttempt(
        user_id=user.id,
        module_id=data.module_id,
        question_ids=[item.id for item in items],
        status="in_progress",
        total=len(items),
        correct=0,
        percent=0,
    )
    db.add(attempt)
    db.commit()
    db.refresh(attempt)
    return {
        "attempt_id": attempt.id,
        "total": len(items),
        "questions": [_question_payload(item) for item in items],
    }


@router.post("/submit", summary="Проверить экзамен")
def submit(
    data: ExamSubmit,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    attempt = db.scalar(
        select(ExamAttempt)
        .where(ExamAttempt.id == data.attempt_id, ExamAttempt.user_id == user.id)
        .with_for_update()
    )
    if attempt is None:
        raise HTTPException(status_code=404, detail="Экзаменационная попытка не найдена")
    if attempt.status != "in_progress":
        raise HTTPException(status_code=409, detail="Попытка уже завершена")
    attempt_ids = [int(value) for value in attempt.question_ids]
    answer_ids = [answer.question_id for answer in data.answers]
    if len(answer_ids) != len(set(answer_ids)):
        raise HTTPException(status_code=422, detail="Ответы содержат повторяющиеся вопросы")
    if set(answer_ids) != set(attempt_ids) or len(answer_ids) != len(attempt_ids):
        raise HTTPException(
            status_code=422, detail="Нужно ответить на все вопросы именно этой попытки"
        )
    if any(not answer.option_ids for answer in data.answers):
        raise HTTPException(status_code=422, detail="Нужно выбрать вариант для каждого вопроса")
    if any(len(answer.option_ids) != len(set(answer.option_ids)) for answer in data.answers):
        raise HTTPException(status_code=422, detail="В ответе повторяется вариант")

    query = _published_questions().where(QuizQuestion.id.in_(attempt_ids))
    if attempt.module_id is not None:
        query = query.where(Lesson.module_id == attempt.module_id)
    items = db.scalars(query).all()
    by_id = {item.id: item for item in items}
    if set(by_id) != set(attempt_ids):
        raise HTTPException(status_code=422, detail="Вопросы попытки изменились")

    details = []
    correct_count = 0
    for answer in data.answers:
        item = by_id[answer.question_id]
        option_ids = {option.id for option in item.options}
        if not set(answer.option_ids).issubset(option_ids):
            raise HTTPException(status_code=422, detail="Вариант не относится к вопросу")
        correct = {option.id for option in item.options if option.is_correct}
        is_correct = set(answer.option_ids) == correct
        correct_count += int(is_correct)
        details.append(
            {
                "question_id": item.id,
                "correct": is_correct,
                "correct_option_ids": sorted(correct),
                "selected_option_ids": sorted(answer.option_ids),
                "explanation": item.explanation,
                "option_feedback": option_feedback(item),
            }
        )

    attempt.correct = correct_count
    attempt.total = len(details)
    attempt.percent = round(correct_count * 100 / len(details)) if details else 0
    attempt.status = "completed"
    attempt.submitted_at = datetime.now(UTC)
    db.commit()
    return {
        "attempt_id": attempt.id,
        "total": attempt.total,
        "correct": attempt.correct,
        "percent": attempt.percent,
        "details": details,
    }


@router.get("/history", summary="История экзаменов ученика")
def history(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict]:
    rows = db.execute(
        select(ExamAttempt, Module.title)
        .outerjoin(Module, Module.id == ExamAttempt.module_id)
        .where(ExamAttempt.user_id == user.id, ExamAttempt.status == "completed")
        .order_by(ExamAttempt.created_at.desc())
        .limit(20)
    ).all()
    return [
        {
            "id": attempt.id,
            "module_id": attempt.module_id,
            "module_title": module_title,
            "correct": attempt.correct,
            "total": attempt.total,
            "percent": attempt.percent,
            "created_at": attempt.created_at,
        }
        for attempt, module_title in rows
    ]
