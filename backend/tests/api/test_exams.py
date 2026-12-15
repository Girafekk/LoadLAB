"""Экзамены: фильтры публикации, проверка и история."""

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.db.demo_lesson import publish_demo_lesson
from app.db.demo_quiz import publish_demo_quiz
from app.db.seed import seed_curriculum
from app.models import Course, Module, Quiz, QuizQuestion
from tests.api.helpers import register


def _prepare(db) -> None:
    seed_curriculum(db)
    publish_demo_lesson(db)
    publish_demo_quiz(db)
    db.commit()


def _correct_answers(db) -> list[dict]:
    quiz = db.scalar(select(Quiz).where(Quiz.is_published.is_(True)))
    questions = db.scalars(
        select(QuizQuestion)
        .where(QuizQuestion.quiz_id == quiz.id)
        .options(selectinload(QuizQuestion.options))
        .order_by(QuizQuestion.position)
    ).all()
    return [
        {
            "question_id": item.id,
            "option_ids": [option.id for option in item.options if option.is_correct],
        }
        for item in questions
    ]


def test_guest_cannot_submit_exam(api_client, db_session):
    _prepare(db_session)
    response = api_client.post("/api/v1/exams/submit", json={"answers": []})
    assert response.status_code == 401


def test_exam_does_not_return_correct_flags_and_saves_history(api_client, db_session):
    _prepare(db_session)
    register(api_client, email="exam@example.com")
    questions = api_client.get("/api/v1/exams/questions?limit=30")
    assert questions.status_code == 200
    data = questions.json()
    assert data["total"] == 10
    assert all(
        "is_correct" not in option
        for question in data["questions"]
        for option in question["options"]
    )

    module_id = db_session.scalar(select(Module.id).order_by(Module.id))
    result = api_client.post(
        "/api/v1/exams/submit",
        json={"answers": _correct_answers(db_session), "module_id": module_id},
    )
    assert result.status_code == 200
    assert result.json()["percent"] == 100
    history = api_client.get("/api/v1/exams/history")
    assert history.status_code == 200
    assert len(history.json()) == 1
    assert history.json()[0]["percent"] == 100


def test_exam_hides_draft_course(api_client, db_session):
    _prepare(db_session)
    course = db_session.scalar(select(Course).where(Course.slug == "load-testing"))
    course.is_published = False
    db_session.commit()
    response = api_client.get("/api/v1/exams/questions?limit=30")
    assert response.status_code == 200
    assert response.json()["total"] == 0
