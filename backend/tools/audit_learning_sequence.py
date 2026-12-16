"""Аудит последовательности: не использует ли квиз термин раньше его объяснения."""

from __future__ import annotations

import os
import re
from collections import defaultdict
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.db.session import Session, get_engine
from app.models import Lesson, Quiz, QuizQuestion

# Термин → регулярное выражение. Это не исчерпывающий словарь, а сигналы
# для методиста: совпадение нужно подтвердить чтением вопроса и урока.
TERMS: dict[str, str] = {
    "p95": r"\bp95\b",
    "p99": r"\bp99\b",
    "RPS": r"\bRPS\b",
    "VU": r"\bVU\b",
    "throughput": r"throughput",
    "SLA/SLO": r"\bSLA\b|\bSLO\b",
    "JMeter": r"JMeter",
    "JTL": r"\bJTL\b",
    "CSV": r"\bCSV\b",
    "корреляция": r"корреляц",
    "Kafka": r"Kafka",
    "Kubernetes": r"Kubernetes|K8s",
    "Prometheus": r"Prometheus",
    "Grafana": r"Grafana",
    "SQL": r"\bSQL\b",
    "Linux": r"\bLinux\b",
    "Python": r"\bPython\b",
    "GC": r"\bGC\b",
    "heap": r"\bheap\b",
    "пул соединений": r"пул\w*\s+соединен",
    "узкое место": r"узк\w*\s+мест",
    "Литтл": r"Литтл",
}


def main() -> int:
    db = Session(get_engine())
    lessons = list(db.scalars(select(Lesson).order_by(Lesson.id)))
    lesson_text = {
        lesson.id: " ".join(str(block.content) for block in lesson.blocks) for lesson in lessons
    }
    first_teaching: dict[str, int] = {}
    for label, pattern in TERMS.items():
        first_teaching[label] = next(
            (lesson.id for lesson in lessons if re.search(pattern, lesson_text[lesson.id], re.I)),
            -1,
        )

    violations: dict[str, list[dict[str, object]]] = defaultdict(list)
    checked = 0
    for lesson in lessons:
        quiz = db.scalar(select(Quiz).where(Quiz.lesson_id == lesson.id))
        if quiz is None:
            continue
        questions = db.scalars(
            select(QuizQuestion)
            .where(QuizQuestion.quiz_id == quiz.id)
            .order_by(QuizQuestion.position)
            .options(selectinload(QuizQuestion.options))
        ).all()
        for question in questions:
            checked += 1
            haystack = " ".join(
                [question.text, question.explanation] + [option.text for option in question.options]
            )
            for label, pattern in TERMS.items():
                first = first_teaching[label]
                if first != -1 and lesson.id < first and re.search(pattern, haystack, re.I):
                    violations[label].append(
                        {
                            "question_id": question.id,
                            "lesson_id": lesson.id,
                            "lesson_key": lesson.content_key,
                            "position": question.position,
                            "text": question.text,
                            "first_teaching": first,
                        }
                    )

    total = sum(len(items) for items in violations.values())
    lines = [
        "# Аудит последовательности обучения",
        "",
        "Проверка не заменяет экспертное чтение: термин может быть допустим как",
        "бытовое слово или как пример из будущего, если он не требуется для ответа.",
        "Но каждый сигнал ниже нужно открыть и подтвердить вручную.",
        "",
        f"Проверено вопросов: {checked}. Сигналов: {total}.",
        "",
        "| Термин | Впервые в блоках | Вопросов до объяснения |",
        "|---|---:|---:|",
    ]
    for label in TERMS:
        lines.append(f"| {label} | L{first_teaching[label]} | {len(violations[label])} |")
    lines.append("")
    for label, items in violations.items():
        if not items:
            continue
        lines.extend(
            [
                f"## {label} (объяснение в L{first_teaching[label]})",
                "",
                "| Вопрос | Урок | Позиция | Формулировка |",
                "|---|---:|---:|---|",
            ]
        )
        lines.extend(
            f"| Q{item['question_id']} | L{item['lesson_id']} | {item['position']} | "
            f"{str(item['text']).replace('|', '\\|')[:180]} |"
            for item in items
        )
        lines.append("")
    report = Path(os.environ.get("REPORT_PATH", "docs/LEARNING_SEQUENCE_AUDIT.md"))
    report.write_text("\n".join(lines), encoding="utf-8")
    print(f"checked={checked} signals={total} report={report}")
    db.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
