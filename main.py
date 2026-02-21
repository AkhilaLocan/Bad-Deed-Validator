"""
Bad Deed Validator: two gates.
  Gate 1: LLM extraction (OpenAI 5.2, CoT/ReACT/ToT/reflection).
  Gate 2: Code validation (date, amount) and enrichment (county -> tax_rate).
"""
import sys

import config
import extract
from enrich import enrich
from exceptions import (
    AmountMismatchError,
    CountyNotFoundError,
    DateRecordedBeforeSignedError,
    DeedValidationError,
)
from validate import validate


def run_pipeline(ocr_text: str | None = None) -> dict:
    """
    Run full pipeline: Gate 1 (extract) -> Gate 2 (enrich + validate).
    Returns enriched deed dict on success. Raises on validation failure.
    """
    text = ocr_text or extract.SAMPLE_OCR
    counties = config.load_counties()

    # Gate 1: LLM extraction
    extracted = extract.extract_with_llm(text)

    # Gate 2: Enrich (county -> tax_rate)
    enrich(extracted, counties)

    # Gate 2: Validate (date logic, amount match)
    validate(extracted)

    return extracted


def main() -> None:
    ocr = extract.SAMPLE_OCR if len(sys.argv) <= 1 else sys.argv[1]
    try:
        result = run_pipeline(ocr)
        print("Deed accepted.")
        print(result)
    except DeedValidationError as e:
        print(f"Validation failed: {e}", file=sys.stderr)
        sys.exit(1)
    except (ValueError, RuntimeError) as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
