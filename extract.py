"""Gate 1: LLM extraction with CoT, ReACT, ToT, and reflection. OpenAI 5.2."""
import json
import os
import re

from openai import OpenAI

# Load .env so OPENAI_API_KEY is set (config loads it on import)
import config  # noqa: F401

# Exact OCR string from the PDF (use as default input)
SAMPLE_OCR = """*** RECORDING REQ ***
Doc: DEED-TRUST-0042
County: S. Clara | State: CA
Date Signed: 2024-01-15
Date Recorded: 2024-01-10
Grantor: T.E.S.L.A. Holdings LLC
Grantee: John & Sarah Connor
Amount: $1,250,000.00 (One Million Two Hundred Thousand Dollars)
APN: 992-001-XA
Status: PRELIMINARY
*** END ***"""

EXTRACTION_SYSTEM_PROMPT = """You are a precise deed parser. You will receive raw OCR text from a deed and must extract structured fields.

Use this process (do not skip steps):

1. **Chain-of-Thought (CoT):** Reason step-by-step. First list every line in the OCR text. For each line, identify what field it represents (doc_id, county, state, date_signed, date_recorded, grantor, grantee, amount_numeric, amount_words, apn, status). Then write the extracted value.

2. **ReACT (Reason + Act):** For each line: Observe the line → Reason which field it is → Extract the value. Do this for every line before producing the final JSON.

3. **Tree of Thought (ToT):** If a line is ambiguous (e.g. two date lines), consider multiple interpretations, then choose the best fit with a one-sentence justification.

4. **Reflection:** Before outputting JSON, verify: (a) Every non-header/non-separator line was used. (b) Dates are in YYYY-MM-DD. (c) amount_numeric is the number only (no commas in JSON number). (d) amount_words is the exact written phrase in parentheses (e.g. "One Million Two Hundred Thousand Dollars"). If anything is missing or wrong, correct it, then output.

Output only a single JSON object, no markdown fences, no explanation after. Required keys (use null if truly absent):
- doc_id (string)
- county (string, exactly as in text e.g. "S. Clara")
- state (string)
- date_signed (string YYYY-MM-DD)
- date_recorded (string YYYY-MM-DD)
- grantor (string)
- grantee (string)
- amount_numeric (number, e.g. 1250000)
- amount_words (string, the written amount in parentheses)
- apn (string)
- status (string)
"""


def extract_with_llm(
    ocr_text: str,
    model: str | None = None,
) -> dict:
    """
    Gate 1: Call OpenAI to parse OCR into structured JSON. Uses CoT, ReACT, ToT, reflection in prompt.
    Raises if API key missing or response is not valid JSON.
    """
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY not set. Add it to .env or environment.")

    model = model or os.environ.get("OPENAI_MODEL", "gpt-5.2")
    client = OpenAI(api_key=api_key)
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": EXTRACTION_SYSTEM_PROMPT},
            {"role": "user", "content": ocr_text},
        ],
        temperature=0.1,
    )
    raw = response.choices[0].message.content.strip()

    # Strip markdown code block if present
    if raw.startswith("```"):
        raw = re.sub(r"^```(?:json)?\s*", "", raw)
        raw = re.sub(r"\s*```$", "", raw)

    try:
        return json.loads(raw)
    except json.JSONDecodeError as e:
        raise ValueError(f"LLM returned invalid JSON: {e}") from e
