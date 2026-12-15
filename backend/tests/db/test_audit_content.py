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
    assert "три шага чтения" in lesson_55["practice"]
    assert "контрольная покупка" in lesson_55["practice"]
    lesson_29 = WEEKS[4][5]
    assert "products[0]" in lesson_29["practice"]
    assert "проверки длины" in lesson_29["practice"]
    lesson_67 = WEEKS[9][4]
    assert "vars.put('token', token)" in lesson_67["example"][1]["code"]


def test_module9_explanations_are_specific_not_templated():
    module9 = WEEKS[9]
    assert all(
        len(question["explanation"]) >= 60 for lesson in module9 for question in lesson["questions"]
    )
    assert all(
        "В JVM важны тип GC" not in question["explanation"]
        for lesson in module9
        for question in lesson["questions"]
    )
    assert "props" in module9[4]["questions"][3]["explanation"]
    assert "Grafana" in module9[5]["questions"][1]["explanation"]
    assert "mock" in module9[8]["questions"][8]["explanation"].lower()
    assert "60–90" in module9[9]["questions"][6]["explanation"]


def test_l29_example_handles_bad_json_and_empty_item():
    code = WEEKS[4][5]["example"][1]["code"]
    assert "except ValueError" in code
    assert "isinstance(products, list)" in code


def test_final_project_and_kafka_theory_are_consistent():
    assert "три шага чтения" in WEEKS[8][0]["practice"]
    assert "контрольная покупка" in WEEKS[8][2]["practice"]
    assert "может читать несколько партиций" in WEEKS[9][10]["theory"]
    assert "возможен OOMKilled" in WEEKS[9][10]["theory"]
    rows = WEEKS[8][1]["visual"][1]["rows"]
    labels = " ".join(str(cell) for row in rows for cell in row)
    assert "Load" in labels and "контрольная покупка" in labels
    assert "полный путь заказа" not in labels


def test_uniqueness_pilot_question_is_scenario_based():
    question = WEEKS[9][6]["questions"][5]
    assert "генератора" in question["text"]
    assert "не пересекаются" in question["explanation"]


def test_kafka_partition_answer_explains_consumer_group():
    question = _question(9, 11, 10)
    assert "consumer group" in question["explanation"]
    assert "3+2" in question["explanation"]


def test_scenario_quizzes_require_more_than_option_length():
    for week, lesson in ((6, 4), (6, 5), (6, 7), (9, 7), (9, 11)):
        questions = WEEKS[week][lesson - 1]["questions"]
        for choose in (min, max):
            # Считаем даже ничьи в пользу угадывающего.
            hits = 0
            for question in questions:
                options = question["options"]
                target = choose(len(text) for text, _ in options)
                hits += any(correct and len(text) == target for text, correct in options)
            assert hits < 8, (week, lesson, choose.__name__, hits)


def test_examples_match_python_and_sql_semantics():
    def correct(week, lesson, position):
        return [s for s, ok in _question(week, lesson, position)["options"] if ok]

    assert str("420" * 2) in correct(4, 5, 5)[0]
    assert "COUNT(o.id)" in correct(8, 5, 4)
    assert "LEFT JOIN" in _question(8, 5, 4)["text"]
    assert correct(7, 2, 7) == ["400 мс"]
