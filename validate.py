"""Gate 2: Deterministic validation (date logic, amount check). No LLM."""
from datetime import datetime

from exceptions import AmountMismatchError, DateRecordedBeforeSignedError

# Word-to-number for dollar amounts (deterministic; handles "One Million Two Hundred Thousand" etc.)
_WORDS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
    "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12,
    "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16, "seventeen": 17,
    "eighteen": 18, "nineteen": 19, "twenty": 20, "thirty": 30, "forty": 40,
    "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90,
    "hundred": 100, "thousand": 1_000, "million": 1_000_000,
}
# Ignore in parsing
_SKIP = {"dollars", "and", ",", ""}


def words_to_amount(text: str) -> float:
    """Convert written amount (e.g. 'One Million Two Hundred Thousand Dollars') to number."""
    if not (text or "").strip():
        raise ValueError("Empty amount words")
    t = (
        text.strip()
        .replace("Dollars", "")
        .replace("dollars", "")
        .replace("$", "")
        .replace(",", " ")
        .strip()
    )
    tokens = [w.lower() for w in t.split() if w.lower() not in _SKIP]
    if not tokens:
        raise ValueError("No amount words")
    total = 0
    current = 0
    for w in tokens:
        if w not in _WORDS:
            continue
        v = _WORDS[w]
        if v >= 1000:
            if current == 0:
                current = 1
            total += current * v
            current = 0
        elif v == 100:
            if current == 0:
                current = 1
            current *= 100
        else:
            current += v
    total += current
    return float(total)


def parse_date(s: str) -> datetime:
    """Parse date string; supports YYYY-MM-DD and common variants."""
    s = (s or "").strip()
    for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%m/%d/%Y", "%d/%m/%Y"):
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            continue
    raise ValueError(f"Cannot parse date: {s!r}")


def validate_dates(date_signed: str, date_recorded: str) -> None:
    """Raise DateRecordedBeforeSignedError if recorded < signed."""
    signed = parse_date(date_signed)
    recorded = parse_date(date_recorded)
    if recorded < signed:
        raise DateRecordedBeforeSignedError(
            date_signed=date_signed, date_recorded=date_recorded
        )


def validate_amount(amount_numeric: float | int, amount_words: str) -> None:
    """Raise AmountMismatchError if numeric and words-derived amount differ."""
    from_words = words_to_amount(amount_words)
    n = int(round(float(amount_numeric)))
    w = int(round(from_words))
    if n != w:
        raise AmountMismatchError(amount_numeric=amount_numeric, amount_from_words=from_words)


def validate(extracted: dict) -> None:
    """Run all Gate 2 validations on extracted deed. Raises on first failure."""
    validate_dates(
        extracted.get("date_signed", ""),
        extracted.get("date_recorded", ""),
    )
    validate_amount(
        extracted.get("amount_numeric", 0),
        extracted.get("amount_words", ""),
    )
