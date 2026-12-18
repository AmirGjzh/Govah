from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Iterator

from govah import paths


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _iter_jsonl(path: Path) -> Iterator[dict]:
    with path.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                yield json.loads(line)


def load_professors(path: Path | None = None) -> list[dict]:
    return _read_json(path or paths.OSTADIO_PROFESSORS)


def load_ostadio_cs_reviews(path: Path | None = None) -> list[dict]:
    return _read_json(path or paths.OSTADIO_REVIEWS_CS)


def load_telegram_cs_reviews(path: Path | None = None) -> list[dict]:
    p = path or paths.TELEGRAM_CS_REVIEWS
    if not p.exists():
        return []
    return list(_iter_jsonl(p))


def load_combined_reviews(path: Path | None = None) -> list[dict]:
    p = path or paths.COMBINED_REVIEWS
    if p.exists():
        return list(_iter_jsonl(p))
    # fallback merge
    rows: list[dict] = []
    for r in load_ostadio_cs_reviews():
        rows.append(
            {
                "source": "ostadio",
                "professor_name_matched": r.get("professor_name"),
                "confidence": 1.0,
                "date": r.get("date"),
                "text": r.get("text"),
                "url": None,
                "message_id": None,
                "rating": r.get("rating"),
                "course_info": r.get("course_info"),
                "professor_id": r.get("professor_id"),
            }
        )
    for r in load_telegram_cs_reviews():
        rows.append(r)
    return rows


def load_jobs(path: Path | None = None, limit: int | None = None) -> list[dict]:
    rows = []
    for i, row in enumerate(_iter_jsonl(path or paths.JOBVISION_JOBS)):
        rows.append(row)
        if limit is not None and i + 1 >= limit:
            break
    return rows


def load_faculty_roster(path: Path | None = None) -> dict:
    p = path or paths.FACULTY_ROSTER
    if not p.exists():
        return {"faculty_count": 0, "faculty": [], "summary": {}}
    return _read_json(p)


def load_faculty_names(path: Path | None = None) -> list[str]:
    roster = load_faculty_roster(path)
    return [f["name"] for f in roster.get("faculty") or [] if f.get("name")]
