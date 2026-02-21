"""Unit tests for Gate 2: date and amount validation."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest

from exceptions import AmountMismatchError, DateRecordedBeforeSignedError
from validate import validate, validate_amount, validate_dates, words_to_amount


def test_words_to_amount():
    assert words_to_amount("One Million Two Hundred Thousand") == 1_200_000
    assert words_to_amount("One Million Two Hundred Fifty Thousand Dollars") == 1_250_000


def test_validate_dates_ok():
    validate_dates("2024-01-15", "2024-01-20")  # recorded after signed


def test_validate_dates_fail():
    with pytest.raises(DateRecordedBeforeSignedError) as exc_info:
        validate_dates("2024-01-15", "2024-01-10")  # recorded before signed
    assert "2024-01-10" in str(exc_info.value)
    assert "2024-01-15" in str(exc_info.value)


def test_validate_amount_ok():
    validate_amount(1_250_000, "One Million Two Hundred Fifty Thousand Dollars")


def test_validate_amount_mismatch():
    """PDF sample: $1,250,000 vs 'One Million Two Hundred Thousand' -> $50k discrepancy."""
    with pytest.raises(AmountMismatchError) as exc_info:
        validate_amount(1_250_000, "One Million Two Hundred Thousand Dollars")
    assert exc_info.value.amount_numeric == 1_250_000
    assert exc_info.value.amount_from_words == 1_200_000


def test_validate_full_raises_date():
    """Extracted deed with recorded before signed."""
    with pytest.raises(DateRecordedBeforeSignedError):
        validate({
            "date_signed": "2024-01-15",
            "date_recorded": "2024-01-10",
            "amount_numeric": 1_250_000,
            "amount_words": "One Million Two Hundred Fifty Thousand Dollars",
        })


def test_validate_full_raises_amount():
    """Extracted deed with amount mismatch (PDF sample)."""
    with pytest.raises(AmountMismatchError):
        validate({
            "date_signed": "2024-01-15",
            "date_recorded": "2024-01-20",
            "amount_numeric": 1_250_000,
            "amount_words": "One Million Two Hundred Thousand Dollars",
        })


def test_validate_full_pass():
    validate({
        "date_signed": "2024-01-15",
        "date_recorded": "2024-01-20",
        "amount_numeric": 1_250_000,
        "amount_words": "One Million Two Hundred Fifty Thousand Dollars",
    })
