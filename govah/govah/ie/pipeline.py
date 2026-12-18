from __future__ import annotations

import json
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from govah import paths
from govah.data.loaders import load_combined_reviews, load_faculty_roster, load_jobs
from govah.ie.cards import build_professor_cards, cards_to_jsonable
from govah.ie.claims import detect_claim_conflicts, extract_all_claims, extract_assessment_hints
from govah.ie.names import roster_coverage
from govah.ie.skills import ALIAS_CATALOG, build_role_skill_index


def _ie_mode(prefer_ml: bool) -> tuple[str, bool, bool]:
    """Return (mode_label, review_ml_loaded, skill_ml_loaded)."""
    review_ml = skill_ml = False
    if prefer_ml:
        try:
            from govah.ie.models.review_clf import get_cached_review_ie_model
            from govah.ie.models.skill_tagger import get_cached_skill_crf_model

            review_ml = get_cached_review_ie_model() is not None
            skill_ml = get_cached_skill_crf_model() is not None
        except Exception:
            review_ml = skill_ml = False
    if review_ml and skill_ml:
        mode = "offline_ml"
    elif review_ml or skill_ml:
        mode = "offline_ml_partial"
    else:
        mode = "offline_heuristic"
    return mode, review_ml, skill_ml


def run_offline_pipeline(
    use_llm: bool = False,
    job_limit: int | None = None,
    sleep_every: int = 200,
    prefer_ml: bool = True,
) -> dict:
    """Build precomputed artifacts. Offline by default (no cloud LLM API).

    Default IE uses trained local models under artifacts/models/ when present;
    heuristics are weak-label / fallback only.
    """
    paths.PRECOMPUTED.mkdir(parents=True, exist_ok=True)
    paths.ARTIFACTS.mkdir(parents=True, exist_ok=True)

    # Force offline unless explicitly requested
    if use_llm:
        # still only fires if keys exist; documented optional path
        pass
    else:
        use_llm = False

    mode, review_ml, skill_ml = _ie_mode(prefer_ml)

    reviews = load_combined_reviews()
    claims = []
    for i, r in enumerate(reviews):
        claims.extend(
            extract_all_claims(
                [r],
                use_llm=bool(use_llm),
                prefer_ml=prefer_ml,
            )
        )
        if sleep_every and i and i % sleep_every == 0:
            time.sleep(0.05)

    claims_path = paths.CLAIMS_PATH
    with claims_path.open("w", encoding="utf-8") as f:
        for c in claims:
            f.write(c.model_dump_json() + "\n")

    cards = build_professor_cards(claims, reviews, include_roster_stubs=True)
    paths.CARDS_PATH.write_text(
        json.dumps(cards_to_jsonable(cards), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    conflicts = detect_claim_conflicts(claims)
    paths.CONFLICTS_PATH.write_text(
        json.dumps([c.model_dump() for c in conflicts], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    jobs = load_jobs(limit=job_limit)
    role_index = build_role_skill_index(jobs)
    paths.ROLE_INDEX_PATH.write_text(
        json.dumps(role_index, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    paths.ALIAS_CATALOG_PATH.write_text(
        json.dumps(ALIAS_CATALOG, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    paths.SKILLS_PATH.write_text(
        json.dumps(
            {
                "n_jobs": len(jobs),
                "n_jobs_with_skills": role_index.get("n_jobs_with_skills"),
                "global_skills": role_index.get("global_skills", []),
                "n_roles": len(role_index.get("roles", {})),
                "skill_cooccurrence_top": role_index.get("skill_cooccurrence_top", [])[:20],
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    cards_jsonable = cards_to_jsonable(cards)
    coverage = roster_coverage(cards_jsonable, reviews)
    paths.COVERAGE_PATH.write_text(
        json.dumps(coverage, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    aspect_counts = Counter(c.aspect for c in claims)
    polarity_counts = Counter(c.polarity for c in claims)
    source_counts = Counter((r.get("source") or "unknown") for r in reviews)
    hints_n = sum(1 for card in cards.values() if card.assessment_hints)
    assessment_cue_reviews = sum(
        1 for r in reviews if extract_assessment_hints(r.get("text") or "").raw_cues
    )

    method_counts = Counter(getattr(c, "method", "unknown") for c in claims)
    roster = load_faculty_roster()
    summary = {
        "built_at": datetime.now(timezone.utc).isoformat(),
        "mode": mode,
        "llm_used": False,
        "prefer_ml": prefer_ml,
        "review_ml_loaded": review_ml,
        "skill_ml_loaded": skill_ml,
        "claim_methods": dict(method_counts),
        "n_reviews": len(reviews),
        "n_claims": len(claims),
        "n_professor_cards": len(cards),
        "n_roster_faculty": roster.get("faculty_count") or len(roster.get("faculty") or []),
        "n_conflicts": len(conflicts),
        "n_contradict": sum(1 for c in conflicts if c.relation == "contradict"),
        "n_support": sum(1 for c in conflicts if c.relation == "support"),
        "n_jobs": len(jobs),
        "n_jobs_with_skills": role_index.get("n_jobs_with_skills"),
        "n_roles": len(role_index.get("roles") or {}),
        "n_cards_with_assessment_hints": hints_n,
        "n_reviews_with_assessment_cues": assessment_cue_reviews,
        "aspect_counts": dict(aspect_counts.most_common()),
        "polarity_counts": dict(polarity_counts),
        "review_sources": dict(source_counts),
        "coverage": coverage,
        "artifacts": {
            "claims": paths.rel_to_project(claims_path),
            "cards": paths.rel_to_project(paths.CARDS_PATH),
            "conflicts": paths.rel_to_project(paths.CONFLICTS_PATH),
            "role_index": paths.rel_to_project(paths.ROLE_INDEX_PATH),
            "skills": paths.rel_to_project(paths.SKILLS_PATH),
            "aliases": paths.rel_to_project(paths.ALIAS_CATALOG_PATH),
            "coverage": paths.rel_to_project(paths.COVERAGE_PATH),
            "review_ie_model": paths.rel_to_project(paths.REVIEW_IE_MODEL_PATH),
            "skill_crf_model": paths.rel_to_project(paths.SKILL_CRF_MODEL_PATH),
            "train_metrics": paths.rel_to_project(paths.TRAIN_METRICS_PATH),
        },
    }
    (paths.PRECOMPUTED / "pipeline_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return summary


if __name__ == "__main__":
    print(json.dumps(run_offline_pipeline(), ensure_ascii=False, indent=2))
