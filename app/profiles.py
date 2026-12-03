"""Reviewer backgrounds, stored separately from credentials and ratings."""

import json
import os
from datetime import datetime, timezone
from tempfile import NamedTemporaryFile

from config import DATA_DIR

PROFILE_DIR = DATA_DIR / "profiles"
FIELDS = ("title", "years_experience", "specialty", "subspecialty")


def load(slug: str) -> dict:
    path = PROFILE_DIR / f"{slug}.json"
    if not path.is_file():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def save(slug: str, **fields) -> None:
    PROFILE_DIR.mkdir(parents=True, exist_ok=True)
    record = {field: fields[field] for field in FIELDS}
    record["updated_at"] = datetime.now(timezone.utc).isoformat()
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=PROFILE_DIR, delete=False) as temporary:
        json.dump(record, temporary, ensure_ascii=False)
    os.replace(temporary.name, PROFILE_DIR / f"{slug}.json")


def export_rows() -> list[dict]:
    return [{"rater": path.stem, **load(path.stem)} for path in sorted(PROFILE_DIR.glob("*.json"))]
