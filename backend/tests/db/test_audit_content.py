"""Регрессии по независимому аудиту содержания."""

from app.db.content import WEEKS


def _question(week: int, lesson: int, position: int) -> dict:
    return WEEKS[week][lesson - 1]["questions"][position - 1]


def test_json_definition_is_accurate():
    question = _question(2, 7, 1)
    assert "объекты, массивы" in question["explanation"]
    assert "true/false/null" in question["explanation"]


def test_json_log_count_uses_status_field():
    question = _question(3, 2, 9)
    assert "status" in question["text"]
    assert "awk" in question["explanation"]


def test_python_numeric_literals_cover_exponent():
    question = _question(4, 1, 2)
    texts = [option[0] for option in question["options"]]
    assert any("1e3" in text for text in texts)
    assert "float" in question["explanation"]


def test_leak_definition_uses_unneeded_objects():
    question = _question(9, 2, 1)
    assert "Ненужные объекты" in question["explanation"]
    assert all(option[0] != "Нужные объекты не освобождаются" for option in question["options"])


def test_lesson_fixes_replace_contradictory_practice():
    lesson_13 = WEEKS[2][5]
    assert "/api/docs" in lesson_13["practice"]
    assert "найдите в Network запрос /api/login" not in lesson_13["practice"]
    lesson_55 = WEEKS[8][0]
    assert "сведите их" not in lesson_55["practice"]
    assert "Pacing" in lesson_55["practice"] or "HTTP" in lesson_55["practice"]
    lesson_29 = WEEKS[4][5]
    assert "products[0]" in lesson_29["practice"]
    assert "проверки длины" in lesson_29["practice"]
    lesson_67 = WEEKS[9][4]
    assert "vars.put('token', token)" in lesson_67["example"][1]["code"]


def test_kafka_partition_answer_explains_consumer_group():
    question = _question(9, 11, 10)
    assert "consumer group" in question["explanation"]
    assert "3+2" in question["explanation"]
