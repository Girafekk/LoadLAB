"""Очередь ручной вычитки ответов."""

from sqlalchemy import update

from app.models import InterviewQuestion, User
from tests.api.helpers import register


def _admin(api_client, db_session) -> None:
    response = register(api_client, email="review@example.com")
    assert response.status_code == 201
    db_session.execute(update(User).where(User.email == "review@example.com").values(role="admin"))
    db_session.commit()


def test_review_queue_requires_admin(api_client):
    assert api_client.get("/api/v1/admin/interview/review").status_code == 401
    register(api_client, email="student-review@example.com")
    assert api_client.get("/api/v1/admin/interview/review").status_code == 403


def test_review_updates_answer_and_status(api_client, db_session):
    _admin(api_client, db_session)
    item = InterviewQuestion(
        fingerprint="review-question-1",
        text="Что такое p95?",
        topic="Метрики",
        status="approved",
        reference_answer="Черновик ответа",
    )
    db_session.add(item)
    db_session.commit()

    queue = api_client.get("/api/v1/admin/interview/review?status=pending")
    assert queue.status_code == 200
    assert queue.json()["total"] >= 1

    response = api_client.patch(
        f"/api/v1/admin/interview/{item.id}/review",
        json={
            "status": "approved",
            "comment": "Проверено",
            "reference_answer": "95 % запросов быстрее этого значения.",
            "answer_criteria": "Понимает перцентиль",
        },
    )
    assert response.status_code == 200
    assert response.json()["review_status"] == "approved"
    db_session.refresh(item)
    assert item.reference_answer == "95 % запросов быстрее этого значения."
    assert item.review_comment == "Проверено"
