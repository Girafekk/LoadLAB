"""Явные исправления ключей и пояснений по независимому аудиту контента."""

from __future__ import annotations

import re

from app.db.content.lesson1_fixes import LESSON1_QUIZ
from app.db.content.lesson_fixes import LESSON_FIXES
from app.db.content.pilot_quiz_fixes import PILOT_QUIZ_FIXES
from app.db.content.sequence_fixes import SEQUENCE_QUESTIONS, SEQUENCE_REPLACEMENTS

FIXES = {
    ("w4-l1", 2): {
        "text": "Какие утверждения о типах данных верны? Выберите все.",
        "explanation": "Литерал 300 — целое (int), 0.45 — дробное (float). Но правило «нет точки — значит int» неверно: 1e3 тоже "
        "float. Строка «500» остаётся строкой, пока её не превратят в число.",
        "options": (
            ("Литерал 1e3 — целое (int), потому что нет точки", False),
            ("Строка '500' — число без преобразования", False),
            ("Литерал 300 — целое (int)", True),
            ("Литерал 0.45 — дробное (float)", True),
        ),
    },
}


def apply_audit_fixes(weeks: dict) -> None:
    for key, fields in LESSON_FIXES.items():
        match = re.fullmatch(r"w(\d+)-l(\d+)", key)
        if match is None:
            continue
        lesson = weeks[int(match.group(1))][int(match.group(2)) - 1]
        lesson.update(fields)
    for (key, position), fix in FIXES.items():
        match = re.fullmatch(r"w(\d+)-l(\d+)", key)
        if match is None:
            continue
        week = int(match.group(1))
        lesson_index = int(match.group(2)) - 1
        question = weeks[week][lesson_index]["questions"][position - 1]
        question["text"] = fix["text"]
        question["explanation"] = fix["explanation"]
        question["options"] = fix["options"]
    for (key, position), fix in PILOT_QUIZ_FIXES.items():
        match = re.fullmatch(r"w(\d+)-l(\d+)", key)
        if match is None:
            continue
        week = int(match.group(1))
        lesson_index = int(match.group(2)) - 1
        question = weeks[week][lesson_index]["questions"][position - 1]
        question["text"] = fix["text"]
        question["explanation"] = fix["explanation"]
        question["options"] = fix["options"]
    for position, fix in LESSON1_QUIZ.items():
        question = weeks[1][0]["questions"][position - 1]
        question["kind"] = fix["kind"]
        question["text"] = fix["text"]
        question["explanation"] = fix["explanation"]
        question["options"] = fix["options"]
    for (key, position), fix in SEQUENCE_QUESTIONS.items():
        match = re.fullmatch(r"w(\d+)-l(\d+)", key)
        if match is None:
            continue
        question = weeks[int(match.group(1))][int(match.group(2)) - 1]["questions"][position - 1]
        question.update(fix)
    for (key, position), replacements in SEQUENCE_REPLACEMENTS.items():
        match = re.fullmatch(r"w(\d+)-l(\d+)", key)
        if match is None:
            continue
        question = weeks[int(match.group(1))][int(match.group(2)) - 1]["questions"][position - 1]
        for old, new in replacements:
            question["text"] = question["text"].replace(old, new)
            question["explanation"] = question["explanation"].replace(old, new)
            question["options"] = tuple(
                (text.replace(old, new), correct) for text, correct in question["options"]
            )
