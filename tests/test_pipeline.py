"""Integration test: pipeline with mocked Gate 1 (sample extracted) -> Gate 2 catches errors."""
import sys
from pathlib import Path

# Add project root so imports work when running this file directly (e.g. python tests/test_pipeline.py)
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest

import config
from enrich import enrich
from exceptions import AmountMismatchError, DateRecordedBeforeSignedError
from main import run_pipeline
from validate import validate


# Extracted shape as LLM would return for the PDF sample (with its intentional errors)
SAMPLE_EXTRACTED = {
    "doc_id": "DEED-TRUST-0042",
    "county": "S. Clara",
    "state": "CA",
    "date_signed": "2024-01-15",
    "date_recorded": "2024-01-10",
    "grantor": "T.E.S.L.A. Holdings LLC",
    "grantee": "John & Sarah Connor",
    "amount_numeric": 1250000,
    "amount_words": "One Million Two Hundred Thousand Dollars",
    "apn": "992-001-XA",
    "status": "PRELIMINARY",
}


def test_gate2_rejects_sample_deed_date():
    """Sample has date_recorded before date_signed -> DateRecordedBeforeSignedError."""
    counties = config.load_counties()
    extracted = SAMPLE_EXTRACTED.copy()
    enrich(extracted, counties)
    with pytest.raises(DateRecordedBeforeSignedError):
        validate(extracted)


def test_gate2_rejects_sample_deed_amount():
    """Sample has amount_numeric 1.25M vs words 1.2M -> AmountMismatchError."""
    corrected_dates = {
        **SAMPLE_EXTRACTED,
        "date_recorded": "2024-01-20",
    }
    counties = config.load_counties()
    enrich(corrected_dates, counties)
    with pytest.raises(AmountMismatchError):
        validate(corrected_dates)


def test_gate2_accepts_corrected_deed():
    """If dates and amount match, pipeline (enrich + validate) accepts."""
    corrected = {
        **SAMPLE_EXTRACTED,
        "date_recorded": "2024-01-20",
        "amount_words": "One Million Two Hundred Fifty Thousand Dollars",
    }
    counties = config.load_counties()
    enrich(corrected, counties)
    validate(corrected)
    assert corrected["tax_rate"] == 0.012
    assert corrected["county_canonical"] == "Santa Clara"
