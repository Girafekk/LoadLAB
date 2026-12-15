"""Поиск: опубликованные материалы, пагинация и экранирование wildcard."""

from sqlalchemy import select, update

from app.db.demo_lesson import publish_demo_lesson
from app.db.demo_quiz import publish_demo_quiz
from app.db.seed import seed_curriculum
from app.models import Course, Lesson, Quiz, QuizQuestion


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


def test_search_pagination_is_stable(api_client, db_session):
    _prepare(db_session)
    db_session.execute(update(Lesson).values(is_published=True))
    db_session.commit()
    first = api_client.get("/api/v1/search?q=SQL&limit=1").json()
    total = first["total"]
    assert total > 1
    seen: set[tuple[str, str]] = set()
    for offset in range(total):
        page = api_client.get(f"/api/v1/search?q=SQL&limit=1&offset={offset}").json()
        assert page["total"] == total
        assert len(page["results"]) == 1
        key = (page["results"][0]["url"], page["results"][0]["title"])
        assert key not in seen
        seen.add(key)


def test_search_hides_draft_quiz(api_client, db_session):
    _prepare(db_session)
    quiz = db_session.scalar(select(Quiz).where(Quiz.is_published.is_(True)))
    question = db_session.scalar(select(QuizQuestion).where(QuizQuestion.quiz_id == quiz.id))
    first_word = next(
        word for word in question.text.replace("?", " ").split() if len(word) >= 3
    ).strip(".,:")
    quiz.is_published = False
    db_session.commit()
    response = api_client.get("/api/v1/search", params={"q": first_word})
    assert response.status_code == 200
    assert all(item["type"] != "Вопрос квиза" for item in response.json()["results"])


def test_search_hides_draft_course(api_client, db_session):
    _prepare(db_session)
    course = db_session.scalar(select(Course).where(Course.slug == "load-testing"))
    course.is_published = False
    db_session.commit()
    response = api_client.get("/api/v1/search?q=команда")
    assert response.status_code == 200
    assert response.json()["total"] == 0
