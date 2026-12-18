from __future__ import annotations

import os
from pathlib import Path

PKG_ROOT = Path(__file__).resolve().parent
PROJECT_ROOT = PKG_ROOT.parent
WORKSPACE_ROOT = PROJECT_ROOT.parent


def rel_to_project(path: Path | str) -> str:
    """Return a portable path relative to the project root when possible."""
    try:
        return os.path.relpath(Path(path).resolve(), PROJECT_ROOT)
    except ValueError:
        return str(path)
DATA_ROOT = WORKSPACE_ROOT / "govah_data"
ARTIFACTS = PROJECT_ROOT / "artifacts"
PRECOMPUTED = ARTIFACTS / "precomputed"

OSTADIO_PROFESSORS = DATA_ROOT / "ostadio" / "professors.json"
OSTADIO_REVIEWS_CS = DATA_ROOT / "ostadio" / "reviews_cs.json"
TELEGRAM_CS_REVIEWS = DATA_ROOT / "telegram" / "cs_professor_reviews.jsonl"
COMBINED_REVIEWS = DATA_ROOT / "combined_reviews" / "all_cs_reviews.jsonl"
JOBVISION_JOBS = DATA_ROOT / "jobvision" / "jobs.jsonl"
FACULTY_ROSTER = DATA_ROOT / "faculty_roster.json"

CLAIMS_PATH = PRECOMPUTED / "review_claims.jsonl"
SKILLS_PATH = PRECOMPUTED / "job_skills.json"
CARDS_PATH = PRECOMPUTED / "professor_cards.json"
ROLE_INDEX_PATH = PRECOMPUTED / "role_skill_index.json"
ALIAS_CATALOG_PATH = PRECOMPUTED / "skill_aliases.json"
CONFLICTS_PATH = PRECOMPUTED / "claim_conflicts.json"
METRICS_PATH = ARTIFACTS / "metrics.json"
COVERAGE_PATH = PRECOMPUTED / "roster_coverage.json"

MODELS_DIR = ARTIFACTS / "models"
REVIEW_IE_MODEL_PATH = MODELS_DIR / "review_ie.joblib"
SKILL_CRF_MODEL_PATH = MODELS_DIR / "skill_crf.joblib"
TRAIN_METRICS_PATH = MODELS_DIR / "train_metrics.json"
EVAL_DATASETS_DIR = PROJECT_ROOT / "eval" / "datasets"
