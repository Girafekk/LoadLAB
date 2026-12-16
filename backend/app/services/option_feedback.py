"""Выдавать адресный разбор только при совпадении опубликованной редакции."""

from app.db.content.pilot_quiz_fixes import PILOT_QUIZ_FIXES
from app.models import QuizQuestion

_REVIEWS = {item["text"]: item for item in PILOT_QUIZ_FIXES.values()}


def option_feedback(question: QuizQuestion) -> dict[int, str]:
    review = _REVIEWS.get(question.text)
    if not review or review["explanation"] != question.explanation:
        return {}
    options = question.options
    if sorted((o.text, o.is_correct) for o in options) != sorted(review["options"]):
        return {}
    return {o.id: review["feedback"][o.text] for o in options}
