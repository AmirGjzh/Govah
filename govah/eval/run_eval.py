#!/usr/bin/env python3
"""Offline evaluation of Govah IE on held-out gold data.

Primary review metric: sentence-level aspect/polarity evaluation on the
held-out test split (``eval/datasets/review_test.jsonl``), whose parent
reviews are excluded from both training and silver data.

Reports are separated by inference mode:
  - ``ml_pure``: trained classifier only (no heuristic aspect enrichment)
  - ``hybrid``: production behaviour (ML + recall-oriented cue enrichment)
  - ``heuristic``: regex baseline

Also evaluates skill extraction on ``eval/skill_gold_samples.json`` and
records pipeline sanity metrics.
"""

from __future__ import annotations

import json
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))

from sklearn.metrics import (  # noqa: E402
    accuracy_score,
    f1_score,
    precision_recall_fscore_support,
)
from sklearn.preprocessing import MultiLabelBinarizer  # noqa: E402

from govah import paths  # noqa: E402
from govah.ie.claims import (  # noqa: E402
    extract_claims,
    extract_claims_heuristic,
)
from govah.ie.skills import (  # noqa: E402
    canonicalize_skill,
    extract_skills_from_job,
    extract_skills_heuristic,
    resolve_role_query,
    role_bucket,
)
from govah.ml.prepare_review_data import ASPECTS  # noqa: E402


GOLD = ROOT / "gold_samples.json"
SKILL_GOLD = ROOT / "skill_gold_samples.json"
TEST_SPLIT = paths.EVAL_DATASETS_DIR / "review_test.jsonl"
VAL_SPLIT = paths.EVAL_DATASETS_DIR / "review_val.jsonl"


def _load_jsonl(path: Path) -> list[dict]:
    rows: list[dict] = []
    if not path.exists():
        return rows
    with path.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def _model_status() -> dict:
    review = paths.REVIEW_IE_MODEL_PATH.exists()
    skill = paths.SKILL_CRF_MODEL_PATH.exists()
    train_metrics = None
    if paths.TRAIN_METRICS_PATH.exists():
        try:
            train_metrics = json.loads(paths.TRAIN_METRICS_PATH.read_text(encoding="utf-8"))
        except Exception:
            train_metrics = None
    return {
        "review_ie_model": review,
        "skill_crf_model": skill,
        "review_ie_path": paths.rel_to_project(paths.REVIEW_IE_MODEL_PATH),
        "skill_crf_path": paths.rel_to_project(paths.SKILL_CRF_MODEL_PATH),
        "train_metrics": train_metrics,
    }


def _multilabel_report(true_rows: list[list[str]], pred_rows: list[list[str]]) -> dict:
    mlb = MultiLabelBinarizer(classes=ASPECTS)
    y_true = mlb.fit_transform(true_rows)
    y_pred = mlb.transform(pred_rows)
    per_aspect: dict[str, dict] = {}
    for i, aspect in enumerate(ASPECTS):
        support = int(y_true[:, i].sum())
        predicted = int(y_pred[:, i].sum())
        if support == 0 and predicted == 0:
            continue
        p, r, f, _ = precision_recall_fscore_support(
            y_true[:, i], y_pred[:, i], average="binary", zero_division=0
        )
        per_aspect[aspect] = {
            "support": support,
            "predicted": predicted,
            "precision": round(float(p), 4),
            "recall": round(float(r), 4),
            "f1": round(float(f), 4),
        }
    return {
        "micro_f1": round(float(f1_score(y_true, y_pred, average="micro", zero_division=0)), 4),
        "macro_f1": round(float(f1_score(y_true, y_pred, average="macro", zero_division=0)), 4),
        "samples_f1": round(float(f1_score(y_true, y_pred, average="samples", zero_division=0)), 4),
        "per_aspect": per_aspect,
    }


def _polarity_report(true_labels: list[str], pred_labels: list[str]) -> dict:
    labels = sorted(set(true_labels) | set(pred_labels))
    p, r, f, support = precision_recall_fscore_support(
        true_labels, pred_labels, labels=labels, average=None, zero_division=0
    )
    per_label = {
        label: {
            "support": int(support[i]),
            "precision": round(float(p[i]), 4),
            "recall": round(float(r[i]), 4),
            "f1": round(float(f[i]), 4),
        }
        for i, label in enumerate(labels)
    }
    return {
        "accuracy": round(float(accuracy_score(true_labels, pred_labels)), 4),
        "macro_f1": round(
            float(f1_score(true_labels, pred_labels, labels=labels, average="macro", zero_division=0)),
            4,
        ),
        "weighted_f1": round(
            float(f1_score(true_labels, pred_labels, labels=labels, average="weighted", zero_division=0)),
            4,
        ),
        "per_label": per_label,
    }


def _claims_to_prediction(claims: list) -> tuple[list[str], str]:
    if not claims:
        return ["other"], "neutral"
    aspects = sorted({c.aspect for c in claims})
    polarity = Counter(c.polarity for c in claims).most_common(1)[0][0]
    return aspects, polarity


def _warmup_review_model() -> None:
    """Load / warm the cached model before measuring latency."""
    if not paths.REVIEW_IE_MODEL_PATH.exists():
        return
    try:
        extract_claims(
            {
                "professor_name_matched": "WARMUP",
                "source": "eval",
                "text": "کیفیت تدریس خوب بود.",
            },
            prefer_ml=True,
            enrich_with_cues=False,
        )
    except Exception:
        pass


def eval_review_units(units: list[dict], mode: str) -> dict:
    """Evaluate sentence-level claims for one inference mode.

    mode: ``ml_pure`` | ``hybrid`` | ``heuristic``
    """
    if not units:
        return {"n_units": 0}

    if mode != "heuristic":
        _warmup_review_model()

    true_aspects: list[list[str]] = []
    pred_aspects: list[list[str]] = []
    true_polarities: list[str] = []
    pred_polarities: list[str] = []
    method_counts: Counter = Counter()
    details: list[dict] = []
    infer_seconds = 0.0

    for unit in units:
        review = {
            "professor_name_matched": "GOLD",
            "source": "eval",
            "text": unit.get("text") or "",
            "rating": unit.get("rating"),
        }
        t0 = time.perf_counter()
        if mode == "heuristic":
            claims = extract_claims_heuristic(review)
        else:
            claims = extract_claims(
                review,
                prefer_ml=True,
                enrich_with_cues=(mode == "hybrid"),
            )
        infer_seconds += time.perf_counter() - t0
        for c in claims:
            method_counts[c.method] += 1

        gold_aspects = list(unit.get("aspects") or ["other"])
        gold_polarity = unit.get("polarity") or "neutral"
        pred_asp, pred_pol = _claims_to_prediction(claims)

        true_aspects.append(gold_aspects)
        pred_aspects.append(pred_asp)
        true_polarities.append(gold_polarity)
        pred_polarities.append(pred_pol)
        details.append(
            {
                "id": unit.get("id"),
                "text": unit.get("text"),
                "gold_aspects": gold_aspects,
                "pred_aspects": pred_asp,
                "gold_polarity": gold_polarity,
                "pred_polarity": pred_pol,
                "n_claims": len(claims),
                "methods": sorted({c.method for c in claims}),
            }
        )

    return {
        "n_units": len(units),
        "aspect": _multilabel_report(true_aspects, pred_aspects),
        "polarity": _polarity_report(true_polarities, pred_polarities),
        "claim_methods": dict(method_counts),
        "latency_ms_per_unit": round(infer_seconds * 1000 / len(units), 3),
        "details": details,
    }


def _set_prf(true_sets: list[set[str]], pred_sets: list[set[str]]) -> dict:
    tp = sum(len(a & b) for a, b in zip(true_sets, pred_sets))
    fp = sum(len(b - a) for a, b in zip(true_sets, pred_sets))
    fn = sum(len(a - b) for a, b in zip(true_sets, pred_sets))
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
        "tp": tp,
        "fp": fp,
        "fn": fn,
    }


def eval_skills(samples: list[dict], prefer_ml: bool = True) -> dict:
    if not samples:
        return {"n_samples": 0}

    true_sets: list[set[str]] = []
    pred_ml: list[set[str]] = []
    pred_heur: list[set[str]] = []
    for s in samples:
        job = s.get("job") or {}
        true_sets.append(set(s.get("gold_skills") or []))
        pred_ml.append({m.canonical for m in extract_skills_from_job(job, prefer_ml=prefer_ml)})
        pred_heur.append({m.canonical for m in extract_skills_heuristic(job)})

    resolve_ok = resolve_total = 0
    for s in samples:
        if s.get("gold_resolve_query") and s.get("gold_role"):
            resolve_total += 1
            roles = set(s.get("available_roles") or ["backend", "frontend", "ml", "data", "other"])
            if resolve_role_query(s["gold_resolve_query"], roles) == s["gold_role"]:
                resolve_ok += 1

    bucket_ok = bucket_total = 0
    for s in samples:
        if s.get("gold_role") and s.get("job"):
            bucket_total += 1
            if role_bucket((s["job"] or {}).get("title") or "") == s["gold_role"]:
                bucket_ok += 1

    alias_ok = (
        canonicalize_skill("پایتون") == "python"
        and canonicalize_skill("Docker (پیشرفته)") == "docker"
        and canonicalize_skill("kubernetes") == "kubernetes"
    )

    return {
        "n_samples": len(samples),
        "note": "Only 3 gold jobs; skill metrics are a smoke test, not a reliable estimate.",
        "skill_ml_hybrid": _set_prf(true_sets, pred_ml),
        "skill_heuristic": _set_prf(true_sets, pred_heur),
        "role_bucket_accuracy": round(bucket_ok / bucket_total, 3) if bucket_total else None,
        "role_resolve_accuracy": round(resolve_ok / resolve_total, 3) if resolve_total else None,
        "alias_smoke_ok": alias_ok,
    }


def pipeline_sanity() -> dict:
    summary_path = paths.PRECOMPUTED / "pipeline_summary.json"
    if not summary_path.exists():
        return {"available": False}
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    return {
        "available": True,
        "n_reviews": summary.get("n_reviews"),
        "n_claims": summary.get("n_claims"),
        "n_professor_cards": summary.get("n_professor_cards"),
        "n_conflicts": summary.get("n_conflicts"),
        "n_jobs": summary.get("n_jobs"),
        "coverage_zero_reviews": (summary.get("coverage") or {}).get("zero_reviews"),
        "llm_used": summary.get("llm_used"),
        "mode": summary.get("mode"),
        "review_ml_loaded": summary.get("review_ml_loaded"),
        "skill_ml_loaded": summary.get("skill_ml_loaded"),
        "claim_methods": summary.get("claim_methods"),
    }


def _split_report(units: list[dict], review_model_available: bool) -> dict:
    if not units:
        return {"n_units": 0}
    out = {
        "n_units": len(units),
        "heuristic": eval_review_units(units, "heuristic"),
    }
    if review_model_available:
        out["ml_pure"] = eval_review_units(units, "ml_pure")
        out["hybrid"] = eval_review_units(units, "hybrid")
    else:
        out["ml_pure"] = None
        out["hybrid"] = eval_review_units(units, "heuristic")
    return out


def main() -> None:
    status = _model_status()
    review_model_available = bool(status["review_ie_model"])
    skill_model_available = bool(status["skill_crf_model"])

    test_units = _load_jsonl(TEST_SPLIT)
    val_units = _load_jsonl(VAL_SPLIT)
    test_report = _split_report(test_units, review_model_available)
    val_report = _split_report(val_units, review_model_available)

    skill_samples = []
    if SKILL_GOLD.exists():
        skill_samples = json.loads(SKILL_GOLD.read_text(encoding="utf-8"))
    skill_report = eval_skills(skill_samples, prefer_ml=skill_model_available)

    if review_model_available and skill_model_available:
        mode = "offline_ml"
    elif review_model_available or skill_model_available:
        mode = "offline_ml_partial"
    else:
        mode = "offline_heuristic"

    report = {
        "built_at": datetime.now(timezone.utc).isoformat(),
        "mode": mode,
        "models": status,
        "review_sentence_eval": {
            "test_source": paths.rel_to_project(TEST_SPLIT),
            "val_source": paths.rel_to_project(VAL_SPLIT),
            "test": test_report,
            "val": val_report,
        },
        "skills_gold": skill_report,
        "pipeline_sanity": pipeline_sanity(),
        "notes": [
            f"Primary review metric is sentence-level on held-out test parents ({len(test_units)} units).",
            "val/test parent reviews are excluded from silver and train data.",
            "ml_pure reports the trained classifier without heuristic cue enrichment.",
            "hybrid is the production pipeline behaviour.",
            "Skill gold has only 3 jobs; treat skill metrics as a smoke test.",
        ],
    }

    out = ROOT / "eval_report.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    paths.ARTIFACTS.mkdir(parents=True, exist_ok=True)
    metrics = {
        "built_at": report["built_at"],
        "mode": mode,
        "models": {
            "review_ie": status["review_ie_model"],
            "skill_crf": status["skill_crf_model"],
            "paths": {
                "review_ie": status["review_ie_path"],
                "skill_crf": status["skill_crf_path"],
            },
        },
        "eval": {
            "review_sentence_test": {
                k: (v if k in {"n_units"} or not isinstance(v, dict) else {
                    kk: vv for kk, vv in v.items() if kk != "details"
                })
                for k, v in test_report.items()
            },
            "review_sentence_val": {
                k: (v if k in {"n_units"} or not isinstance(v, dict) else {
                    kk: vv for kk, vv in v.items() if kk != "details"
                })
                for k, v in val_report.items()
            },
            "skills": skill_report,
        },
        "train": status.get("train_metrics"),
        "pipeline": report["pipeline_sanity"],
    }
    summary_path = paths.PRECOMPUTED / "pipeline_summary.json"
    if summary_path.exists():
        summary = json.loads(summary_path.read_text(encoding="utf-8"))
        metrics["pipeline_summary"] = {
            k: summary.get(k)
            for k in (
                "n_reviews",
                "n_claims",
                "n_professor_cards",
                "n_roster_faculty",
                "n_conflicts",
                "n_contradict",
                "n_support",
                "n_jobs",
                "n_jobs_with_skills",
                "n_roles",
                "n_cards_with_assessment_hints",
                "review_sources",
                "aspect_counts",
                "polarity_counts",
                "coverage",
                "llm_used",
                "mode",
                "review_ml_loaded",
                "skill_ml_loaded",
                "claim_methods",
            )
        }
    paths.METRICS_PATH.write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    print(f"\nWrote {out}")
    print(f"Wrote {paths.METRICS_PATH}")


if __name__ == "__main__":
    main()
