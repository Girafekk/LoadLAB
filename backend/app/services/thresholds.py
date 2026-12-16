"""Проверка явных выводов о двух верхних границах в учебном кейсе."""

import re
from decimal import Decimal

_NUMBER = r"\d+(?:[.,]\d+)?"
_TIME = r"(миллисекунд\w*|мс|ms|секунд\w*|сек|с|s)\b"
_LIMIT = r"(?:не выше|не более|≤|<=)\s*"
_ERROR = r"ошиб\w*"
_MARKER = re.compile(r"\b(?:получили|замерили|измерили|результат(?:ы)?|факт(?:ически)?)\b")


def _number(value: str) -> Decimal:
    return Decimal(value.replace(",", "."))


def _milliseconds(match: re.Match[str]) -> Decimal:
    value = _number(match[1])
    return value if match[2].startswith(("м", "m")) else value * 1000


def _limits(text: str) -> tuple[Decimal | None, Decimal | None]:
    latency = re.search(r"\bp95\b[^.\n%]{0,80}?" + _LIMIT + f"({_NUMBER})\\s*" + _TIME, text)
    errors = re.search(_ERROR + r"[^.\n%]{0,60}?" + _LIMIT + f"({_NUMBER})\\s*%", text)
    return _milliseconds(latency) if latency else None, _number(errors[1]) if errors else None


def _claims(text: str, checks: dict[str, bool]) -> list[bool]:
    """Каждый элемент — согласованность одного утверждения с его измерением."""
    result = []
    both = len(checks) == 2
    for clause in re.split(r"[.!?,;\n]|\s+(?:а|но|и)\s+", text):
        metric = None
        if re.search(r"\b(?:p95|задержк\w*|времени отклика)\b", clause):
            metric = "p95"
        elif re.search(_ERROR, clause):
            metric = "ошибки"
        if re.search(r"\bне все\b", clause):
            if both and "выполн" in clause:
                result.append(not all(checks.values()))
            continue
        if re.search(r"\bне наруш|\bне превыш", clause):
            passed = True
        elif re.search(r"\bне (?:выполн|пройден|соблюд)|\bнаруш|\bпревыш|\bпровален", clause):
            passed = False
        elif re.search(r"\bвыполн|\bпройден|\bсоблюд|в норме", clause):
            passed = True
        else:
            continue
        if metric is not None:
            if metric in checks:
                result.append(checks[metric] == passed)
        elif both and re.search(r"\b(?:оба|обе|все)\b", clause):
            result.append(all(value == passed for value in checks.values()))
        elif both and re.search(r"\b(?:тест|прогон|требован\w*|всё)\b", clause):
            result.append(all(checks.values()) == passed)
    return result


def assess_thresholds(answer: str, criteria: str, reference: str) -> tuple[int, str] | None:
    """Вернуть ограничение балла и разбор только при наличии числового кейса."""
    # Без вводного слова разбираем только явное измерение, а не само условие.
    marker = _MARKER.search(answer)
    if marker:
        start, end = marker.span()
    else:
        observed = re.search(
            r"\bp95\b\s*(?:[=:—-]|составил[ао]?)?\s*" + _NUMBER + r"\s*" + _TIME,
            answer,
        )
        if not observed:
            return None
        start = end = observed.start()
    limits = _limits(answer[:start])
    if limits == (None, None):
        limits = _limits(reference.casefold() + "\n" + criteria.casefold())
    latency_limit, error_limit = limits
    if limits == (None, None):
        return None
    tail = answer[end:]
    latency = re.search(r"\bp95\b[^\d.\n]{0,16}(" + _NUMBER + r")\s*" + _TIME, tail)
    errors = re.search(rf"({_NUMBER})\s*%\s*{_ERROR}|{_ERROR}[^\d.\n]{{0,20}}({_NUMBER})\s*%", tail)
    checks = {}
    ends = []
    if latency and latency_limit is not None:
        checks["p95"] = _milliseconds(latency) <= latency_limit
        ends.append(latency.end())
    if errors and error_limit is not None:
        observed = _number(errors[1] or errors[2])
        if observed > 100:
            return 0, "Доля ошибок должна быть в диапазоне от 0 до 100%."
        checks["ошибки"] = observed <= error_limit
        ends.append(errors.end())
    if not checks:
        return None
    summary = (
        ". ".join(
            f"{name} — " + ("в пределах порога" if ok else "выше порога")
            for name, ok in checks.items()
        )
        + "."
    )
    claims = _claims(tail[max(ends) :], checks)
    if not claims:
        return 3, summary + " Не удалось проверить вывод. Сравните каждую метрику с порогом."
    if not all(claims):
        return 1, summary + " Вывод противоречит измерениям."
    return 4, summary + " Вывод согласуется с измерениями."
