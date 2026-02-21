"""Load environment and counties data."""
import json
from pathlib import Path

from dotenv import load_dotenv

# Load .env on import so OPENAI_API_KEY is available
load_dotenv()

# Default path to counties.json relative to project root
COUNTIES_PATH = Path(__file__).resolve().parent / "counties.json"


def load_counties(path: Path | None = None) -> list[dict]:
    """Load counties from JSON file. Returns list of {name, tax_rate}."""
    p = path or COUNTIES_PATH
    with open(p, encoding="utf-8") as f:
        return json.load(f)
