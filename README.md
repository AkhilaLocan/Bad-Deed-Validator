# Bad Deed Validator

Two-gate pipeline: LLM extraction (Gate 1) then code-only validation and enrichment (Gate 2). Critical checks (dates, amounts, county lookup) are deterministic; the LLM is not trusted for correctness.

---

## Architecture

```
OCR text → [Gate 1: extract.py] → structured dict → [Gate 2: enrich.py + validate.py] → accept | raise
                                                                        ↑
                                                              counties.json (load once)
```

- **Gate 1:** Single OpenAI chat completion; system prompt enforces CoT → ReACT → ToT → reflection; response parsed as JSON. No validation logic in the model.
- **Gate 2:** Enrich (county → tax_rate) then validate (date ordering, amount digits vs words). All logic in code; specific exceptions on failure.

---

## Module responsibilities

| Module | Role |
|--------|------|
| `config.py` | `load_dotenv()` on import; `load_counties(path)` returns list of `{name, tax_rate}` from `counties.json`. |
| `extract.py` | Gate 1. `extract_with_llm(ocr_text, model?)` → dict. Uses `OPENAI_API_KEY` from env; model from env `OPENAI_MODEL` or default `gpt-5.2`. Prompt demands JSON with required keys; strips markdown fences before `json.loads`. |
| `enrich.py` | Gate 2. `resolve_county(extracted_county, counties)` → county dict (normalize-then-exact, then rapidfuzz score_cutoff=80). `enrich(extracted, counties)` mutates extracted, adds `tax_rate`, `county_canonical`. Raises `CountyNotFoundError` on no match. |
| `validate.py` | Gate 2. `parse_date(s)`, `words_to_amount(text)` (in-house parser for dollar phrases), `validate_dates(...)`, `validate_amount(...)`, `validate(extracted)`. Raises `DateRecordedBeforeSignedError` or `AmountMismatchError`. |
| `exceptions.py` | `DeedValidationError` base; `DateRecordedBeforeSignedError(signed, recorded)`, `AmountMismatchError(numeric, from_words)`, `CountyNotFoundError(extracted_name)`. |
| `main.py` | `run_pipeline(ocr_text?)` → extract → enrich → validate; returns enriched dict or raises. CLI: `main()` uses sample OCR or argv[1], exits 1 on validation/API error. |

---

## Gate 2: validation logic (code only)

**Date check** (`validate.py`): `parse_date()` supports `%Y-%m-%d`, `%Y/%m/%d`, `%m/%d/%Y`, `%d/%m/%Y`. If `date_recorded < date_signed` → `DateRecordedBeforeSignedError`. No LLM involvement.

**Amount check** (`validate.py`): `words_to_amount()` tokenizes the written phrase (e.g. "One Million Two Hundred Thousand Dollars"), maps words to numbers via an in-house dict (one, two, …, hundred, thousand, million), accumulates; compared to `amount_numeric` as integers. Mismatch → `AmountMismatchError`; we never silently pick one value.

**County resolution** (`enrich.py`): Normalize extracted string (lowercase, strip, expand "S." → "santa" for leading token); exact match against normalized county names. On miss, `rapidfuzz.process.extractOne` with `score_cutoff=80`. No match or low score → `CountyNotFoundError`.

---

## Gate 1: prompting design

Prompt instructs the model to: (1) **CoT** – list each line and map to field then value; (2) **ReACT** – observe line → reason field → extract value, then output JSON; (3) **ToT** – for ambiguous lines, consider alternatives and justify choice; (4) **Reflection** – before JSON: confirm every line used, dates YYYY-MM-DD, `amount_numeric` and `amount_words` both present and literal; correct then output. Single JSON object only; we strip ```json fences and parse. Temperature 0.1.

---

## Setup and run

```bash
python3 -m venv deed_env
source deed_env/bin/activate
pip install -r requirements.txt
```

Create `.env` in project root:

```
OPENAI_API_KEY=sk-...
# optional: OPENAI_MODEL=gpt-5.2
```

- Run validator (default: sample OCR from task PDF; Gate 2 will reject sample due to date/amount):  
  `python main.py`
- Run tests:  
  `pytest tests/ -v`

From project root you can also run a single test file: `python tests/test_pipeline.py`.

---

## Deliverables

- `counties.json` – three entries (Santa Clara, San Mateo, Santa Cruz); not expanded; used only for lookup.
- `.env` – `OPENAI_API_KEY=` and optional `OPENAI_MODEL`; `.gitignore` includes `.env`.
- Dependencies: `openai`, `python-dotenv`, `rapidfuzz`, `pytest`.
