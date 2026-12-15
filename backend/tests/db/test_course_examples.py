"""Содержательные проверки расчётов на учебных данных и профиля сдачи."""

from app.db.content import WEEKS


def test_pilot_extreme_lengths_and_quiz_guessing():
    pilot = {(6, 4), (6, 5), (6, 7), (9, 7), (9, 11)}
    extremes = 0
    size = 0
    for week, lessons in WEEKS.items():
        for number, lesson in enumerate(lessons, start=1):
            questions = lesson["questions"]
            ranks = [0] * 4
            for q in questions:
                options = q["options"]
                if sum(correct for _, correct in options) != 1:
                    continue
                ordered = sorted(options, key=lambda pair: len(pair[0]))
                rank = next(i for i, (_, correct) in enumerate(ordered) if correct)
                ranks[rank] += 1
                if (week, number) in pilot:
                    size += 1
                    length = len(ordered[rank][0])
                    extremes += length in (len(ordered[0][0]), len(ordered[-1][0]))
            assert max(ranks) * 5 < len(questions) * 4, (lesson["title"], ranks)
    assert size == 50 and extremes <= 2


def test_worked_percentiles_match_generated_table():
    import statistics

    lesson = WEEKS[7][1]
    scope = {}
    exec(lesson["example"][1]["code"], scope)
    times = scope["times"]
    actual = [statistics.mean(times), statistics.median(times)]
    actual.extend(scope["percentile"](times, p) for p in (90, 95, 99))
    cells = [row[1] for row in lesson["visual"][1]["rows"]]
    assert actual == [
        float(cell.removesuffix(" мс").replace(" ", "").replace(",", ".")) for cell in cells
    ]
    assert scope["percentile"]([100] * 95 + [2000] * 5, 95) == 100


def test_csv_analysis_handles_empty_input_and_errors(tmp_path, monkeypatch):
    import json

    import pytest

    monkeypatch.chdir(tmp_path)
    source = WEEKS[4][-1]["example"][1]["code"]
    data = tmp_path / "results.csv"
    header = "time_ms,code\n"
    data.write_text(header)
    with pytest.raises(ValueError):
        exec(source, {})
    assert not (tmp_path / "summary.json").exists()
    data.write_text(header + "100,200\n" * 19 + "500,500\n")
    exec(source, {})
    report = json.loads((tmp_path / "summary.json").read_text())
    assert report["requests"] == 20
    assert report["p95_ms"] == 100
    assert report["error_rate_percent"] == 5


def test_all_interview_groups_are_exclusive(api_client, db_session, monkeypatch):
    from sqlalchemy import select

    from app.db.content.interview_groups import GROUP_BY_MEMBER, GROUPS
    from app.models import InterviewQuestion, MockInterviewAnswer
    from app.services import mock_interview_service
    from tests.api.helpers import register

    assert len(GROUPS) == 22
    assert GROUP_BY_MEMBER == {
        int(key): number for number, (members, _) in enumerate(GROUPS) for key in members.split(",")
    }
    register(api_client, email="group-review@example.com")
    for key in GROUP_BY_MEMBER:
        db_session.add(
            InterviewQuestion(
                id=key,
                fingerprint=f"quiz-review-{key}",
                text=f"Задание {key}",
                topic="Метрики",
                status="approved",
                occurrences=1,
            )
        )
    db_session.commit()

    def by_group(items):
        items.sort(key=lambda item: GROUP_BY_MEMBER[item.id])

    monkeypatch.setattr(mock_interview_service.random, "shuffle", by_group)
    response = api_client.post("/api/v1/mock-interviews")
    assert response.status_code == 201
    chosen = db_session.scalars(
        select(MockInterviewAnswer.question_id).where(
            MockInterviewAnswer.interview_id == response.json()["id"]
        )
    ).all()
    assert len(chosen) == len({GROUP_BY_MEMBER[key] for key in chosen}) == 5
