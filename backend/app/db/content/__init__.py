"""Контент курса по неделям. Каждая неделя — отдельный файл."""

import random

from app.db.content import week1, week2, week3, week4, week5, week6, week7, week8, week9
from app.db.content.audit_fixes import apply_audit_fixes


def shuffle_quiz_options(lessons: tuple[dict, ...]) -> None:
    """Детерминированно перемешивает варианты, чтобы верный не был всегда первым."""
    for lesson in lessons:
        for index, question in enumerate(lesson["questions"]):
            options = list(question["options"])
            random.Random(f"{lesson['title']}:{index}").shuffle(options)
            question["options"] = tuple(options)


WEEKS = {
    1: week1.LESSONS,
    2: week2.LESSONS,
    3: week3.LESSONS,
    4: week4.LESSONS,
    5: week5.LESSONS,
    6: week6.LESSONS,
    7: week7.LESSONS,
    8: week8.LESSONS,
    9: week9.LESSONS,
}

apply_audit_fixes(WEEKS)

for week_lessons in WEEKS.values():
    shuffle_quiz_options(week_lessons)
