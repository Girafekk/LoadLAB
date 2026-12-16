"""Экзамены: снимок вопросов, проверка, история и негативные сценарии."""

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.db.demo_lesson import publish_demo_lesson
from app.db.demo_quiz import publish_demo_quiz
from app.db.seed import seed_curriculum
from app.models import Course, Lesson, Module, Quiz, QuizOption, QuizQuestion
from tests.api.helpers import register


def _prepare(db) -> None:
    seed_curriculum(db)
    publish_demo_lesson(db)
    publish_demo_quiz(db)
    db.commit()


def _start(api_client, module_id: int | None) -> dict:
    response = api_client.post("/api/v1/exams/start", json={"module_id": module_id})
    assert response.status_code == 200
    return response.json()


def _answers_from_db(db, attempt: dict) -> list[dict]:
    ids = [question["id"] for question in attempt["questions"]]
    items = db.scalars(
        select(QuizQuestion)
        .where(QuizQuestion.id.in_(ids))
        .options(selectinload(QuizQuestion.options))
    ).all()
    by_id = {item.id: item for item in items}
    return [
        {
            "question_id": question_id,
            "option_ids": [option.id for option in by_id[question_id].options if option.is_correct],
        }
        for question_id in ids
    ]


def test_guest_cannot_start_or_submit_exam(api_client, db_session):
    _prepare(db_session)
    assert api_client.post("/api/v1/exams/start", json={"module_id": None}).status_code == 401
    assert (
        api_client.post("/api/v1/exams/submit", json={"attempt_id": 1, "answers": []}).status_code
        == 401
    )


def test_exam_starts_with_server_snapshot_and_saves_history(api_client, db_session):
    _prepare(db_session)
    register(api_client, email="exam@example.com")
    module_id = db_session.scalar(select(Module.id).order_by(Module.id))
    attempt = _start(api_client, module_id)
    assert attempt["total"] == 10
    assert all(
        "is_correct" not in option
        for question in attempt["questions"]
        for option in question["options"]
    )

    result = api_client.post(
        "/api/v1/exams/submit",
        json={
            "attempt_id": attempt["attempt_id"],
            "answers": _answers_from_db(db_session, attempt),
        },
    )
    assert result.status_code == 200
    assert result.json()["percent"] == 100
    repeated = api_client.post(
        "/api/v1/exams/submit",
        json={
            "attempt_id": attempt["attempt_id"],
            "answers": _answers_from_db(db_session, attempt),
        },
    )
    assert repeated.status_code == 409
    history = api_client.get("/api/v1/exams/history")
    assert history.status_code == 200
    assert len(history.json()) == 1
    assert history.json()[0]["percent"] == 100
    assert history.json()[0]["module_title"]


def test_exam_rejects_duplicate_questions(api_client, db_session):
    _prepare(db_session)
    register(api_client, email="duplicate@example.com")
    module_id = db_session.scalar(select(Module.id).order_by(Module.id))
    attempt = _start(api_client, module_id)
    answers = _answers_from_db(db_session, attempt)
    duplicate = [
        {"question_id": attempt["questions"][0]["id"], "option_ids": answers[0]["option_ids"]}
        for _ in range(len(attempt["questions"]))
    ]
    response = api_client.post(
        "/api/v1/exams/submit",
        json={"attempt_id": attempt["attempt_id"], "answers": duplicate},
    )
    assert response.status_code == 422


def test_exam_rejects_foreign_module_and_unknown_questions(api_client, db_session):
    _prepare(db_session)
    register(api_client, email="foreign@example.com")
    module_id = db_session.scalar(select(Module.id).order_by(Module.id))
    attempt = _start(api_client, module_id)
    answers = _answers_from_db(db_session, attempt)

    unknown = answers[:-1] + [{"question_id": 999999, "option_ids": [1]}]
    response = api_client.post(
        "/api/v1/exams/submit",
        json={"attempt_id": attempt["attempt_id"], "answers": unknown},
    )
    assert response.status_code == 422

    foreign_lesson = db_session.scalar(
        select(Lesson).where(Lesson.module_id != module_id).order_by(Lesson.id)
    )
    foreign_quiz = Quiz(lesson_id=foreign_lesson.id, title="Чужой квиз", is_published=True)
    db_session.add(foreign_quiz)
    db_session.flush()
    foreign_question = QuizQuestion(
        quiz_id=foreign_quiz.id,
        kind="theory",
        text="Чужой вопрос",
        explanation="Нет",
        position=1,
    )
    db_session.add(foreign_question)
    db_session.flush()
    foreign_option = QuizOption(
        question_id=foreign_question.id, text="Да", is_correct=True, position=1
    )
    db_session.add(foreign_option)
    db_session.commit()
    foreign = answers[:-1] + [
        {"question_id": foreign_question.id, "option_ids": [foreign_option.id]}
    ]
    response = api_client.post(
        "/api/v1/exams/submit",
        json={"attempt_id": attempt["attempt_id"], "answers": foreign},
    )
    assert response.status_code == 422


def test_exam_history_is_isolated_between_users(api_client, db_session):
    _prepare(db_session)
    register(api_client, email="first@example.com")
    module_id = db_session.scalar(select(Module.id).order_by(Module.id))
    attempt = _start(api_client, module_id)
    submitted = api_client.post(
        "/api/v1/exams/submit",
        json={
            "attempt_id": attempt["attempt_id"],
            "answers": _answers_from_db(db_session, attempt),
        },
    )
    assert submitted.status_code == 200
    assert len(api_client.get("/api/v1/exams/history").json()) == 1
    assert api_client.post("/api/v1/auth/logout").status_code == 204
    register(api_client, email="second@example.com")
    assert api_client.get("/api/v1/exams/history").json() == []


def test_exam_content_is_not_available_when_course_is_draft(api_client, db_session):
    _prepare(db_session)
    course = db_session.scalar(select(Course).where(Course.slug == "load-testing"))
    course.is_published = False
    db_session.commit()
    assert api_client.get("/api/v1/exams/modules").json() == []
    register(api_client, email="draft@example.com")
    response = api_client.post("/api/v1/exams/start", json={"module_id": None})
    assert response.status_code == 422


def test_final_exam_uses_core_but_optional_module_is_available(api_client, db_session):
    from app.db.content_loader import seed_content

    seed_curriculum(db_session)
    seed_content(db_session)
    db_session.commit()
    register(api_client, email="core-exam@example.com")
    extra = db_session.scalar(select(Lesson.module_id).where(Lesson.content_key == "w9-l1"))
    optional_ids = set(
        db_session.scalars(
            select(QuizQuestion.id).join(Quiz).join(Lesson).where(Lesson.module_id == extra)
        )
    )
    assert len(optional_ids) == 110
    module = _start(api_client, extra)
    assert {q["id"] for q in module["questions"]} <= optional_ids
    core = _start(api_client, None)
    assert not {q["id"] for q in core["questions"]} & optional_ids
    # При наличии только углублённого материала нельзя добрать им общий экзамен.
    for lesson in db_session.scalars(select(Lesson).where(Lesson.module_id != extra)):
        lesson.is_published = False
    db_session.commit()
    assert api_client.post("/api/v1/exams/start", json={"module_id": None}).status_code == 422
    assert _start(api_client, extra)["total"] == 10


def test_exam_feedback_matches_submitted_option_ids(api_client, db_session):
    from app.db.content.pilot_quiz_fixes import PILOT_QUIZ_FIXES

    _prepare(db_session)
    register(api_client, email="review-exam@example.com")
    question = next(q for q in db_session.scalars(select(QuizQuestion)) if len(q.options) == 4)
    pilot = PILOT_QUIZ_FIXES["w8-l1", 5]
    question.text = pilot["text"]
    question.explanation = pilot["explanation"]
    for option, (text, correct) in zip(question.options, pilot["options"], strict=True):
        option.text, option.is_correct = text, correct
    db_session.flush()
    attempt = _start(api_client, db_session.scalar(select(Module.id).order_by(Module.id)))
    assert all("option_feedback" not in q for q in attempt["questions"])
    answers = _answers_from_db(db_session, attempt)
    chosen = [o.id for o in question.options if not o.is_correct][:2]
    next(a for a in answers if a["question_id"] == question.id)["option_ids"] = chosen
    response = api_client.post(
        "/api/v1/exams/submit", json={"attempt_id": attempt["attempt_id"], "answers": answers}
    )
    assert response.status_code == 200
    detail = next(d for d in response.json()["details"] if d["question_id"] == question.id)
    assert not detail["correct"] and detail["selected_option_ids"] == sorted(chosen)
    for option in question.options:
        assert detail["option_feedback"][str(option.id)] == pilot["feedback"][option.text]
