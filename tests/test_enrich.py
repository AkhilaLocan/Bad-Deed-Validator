"""Unit tests for Gate 2: county enrichment."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest

from enrich import enrich, resolve_county
from exceptions import CountyNotFoundError


COUNTIES = [
    {"name": "Santa Clara", "tax_rate": 0.012},
    {"name": "San Mateo", "tax_rate": 0.011},
    {"name": "Santa Cruz", "tax_rate": 0.010},
]


def test_resolve_s_clara():
    """PDF sample: 'S. Clara' -> Santa Clara, tax_rate 0.012."""
    r = resolve_county("S. Clara", COUNTIES)
    assert r["name"] == "Santa Clara"
    assert r["tax_rate"] == 0.012


def test_resolve_exact():
    assert resolve_county("Santa Cruz", COUNTIES)["name"] == "Santa Cruz"
    assert resolve_county("San Mateo", COUNTIES)["tax_rate"] == 0.011


def test_resolve_not_found():
    with pytest.raises(CountyNotFoundError) as exc_info:
        resolve_county("Unknown County", COUNTIES)
    assert "Unknown County" in str(exc_info.value)


def test_enrich_adds_tax_rate_and_canonical():
    extracted = {"county": "S. Clara", "state": "CA"}
    enrich(extracted, COUNTIES)
    assert extracted["tax_rate"] == 0.012
    assert extracted["county_canonical"] == "Santa Clara"
    assert extracted["county"] == "S. Clara"
    assert extracted["state"] == "CA"
