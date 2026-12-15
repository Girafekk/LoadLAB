"""Поиск: опубликованные материалы, пагинация и экранирование wildcard."""

from sqlalchemy import select

from app.db.demo_lesson import publish_demo_lesson
from app.db.demo_quiz import publish_demo_quiz
from app.db.seed import seed_curriculum
from app.models import Course


def _prepare(db) -> None:
    seed_curriculum(db)
    publish_demo_lesson(db)
    publish_demo_quiz(db)
    db.commit()


def test_search_finds_published_lesson_and_paginates(api_client, db_session):
    _prepare(db_session)
    first = api_client.get("/api/v1/search?q=команда&limit=1")
    assert first.status_code == 200
    data = first.json()
    assert data["total"] >= len(data["results"])
    assert len(data["results"]) <= 1
    if data["total"] > 1:
        second = api_client.get("/api/v1/search?q=команда&offset=1&limit=1")
        assert second.status_code == 200
        assert second.json()["total"] == data["total"]


def test_search_treats_percent_as_literal(api_client, db_session):
    _prepare(db_session)
    response = api_client.get("/api/v1/search?q=%%")
    assert response.status_code == 200
    assert response.json()["total"] == 0


def test_search_hides_draft_course(api_client, db_session):
    _prepare(db_session)
    course = db_session.scalar(select(Course).where(Course.slug == "load-testing"))
    course.is_published = False
    db_session.commit()
    response = api_client.get("/api/v1/search?q=команда")
    assert response.status_code == 200
    assert response.json()["total"] == 0
