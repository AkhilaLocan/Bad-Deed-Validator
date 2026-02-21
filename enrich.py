"""Gate 2: County resolution (code only). S. Clara -> Santa Clara, attach tax_rate."""
from rapidfuzz import fuzz, process

from exceptions import CountyNotFoundError

# Common abbreviation expansions for county names
ABBREVS = {"s.": "santa", "st.": "saint", "san": "san", "santa": "santa"}


def normalize_county_name(s: str) -> str:
    """Lowercase, strip, expand common abbrevs (e.g. S. -> Santa for S. Clara)."""
    if not s:
        return ""
    t = s.lower().strip().replace(".", "")
    # "s clara" -> try "santa clara" for matching
    if t.startswith("s "):
        t = "santa " + t[2:]
    if t.startswith("st "):
        t = "saint " + t[3:]
    return t


def resolve_county(extracted_county: str, counties: list[dict]) -> dict:
    """
    Resolve extracted county string (e.g. 'S. Clara') to a county from counties.json.
    Uses normalize-then-exact match, then fuzzy fallback. Returns the matched county
    dict with 'name' and 'tax_rate'. Raises CountyNotFoundError if no match.
    """
    if not extracted_county or not counties:
        raise CountyNotFoundError(extracted_county or "(empty)")
    names = [c["name"] for c in counties]
    normalized = {normalize_county_name(n): c for n, c in zip(names, counties)}

    # 1) Try normalized exact match
    key = normalize_county_name(extracted_county)
    if key in normalized:
        return normalized[key].copy()

    # 2) Fuzzy match with threshold 80
    best = process.extractOne(
        extracted_county,
        names,
        scorer=fuzz.ratio,
        score_cutoff=80,
    )
    if best:
        name, score, _ = best
        return next(c.copy() for c in counties if c["name"] == name)

    raise CountyNotFoundError(extracted_county)


def enrich(extracted: dict, counties: list[dict]) -> dict:
    """Attach tax_rate (and canonical county name) to extracted deed. Mutates and returns."""
    county_str = extracted.get("county") or ""
    resolved = resolve_county(county_str, counties)
    extracted["tax_rate"] = resolved["tax_rate"]
    extracted["county_canonical"] = resolved["name"]
    return extracted
