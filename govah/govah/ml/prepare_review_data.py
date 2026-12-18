"""Build train/val/test sentence units for review aspect + polarity IE.

Gold (hand labels) is held mostly for evaluation; heuristic labels provide
silver weak-supervision for training.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

from govah import paths
from govah.data.loaders import load_combined_reviews
from govah.ie.claims import ASPECT_CUES, _polarity, _sentences

ASPECTS = [
    "teaching_quality",
    "grading",
    "workload",
    "attendance",
    "exams",
    "projects",
    "materials",
    "behavior",
    "difficulty",
    "recommendation",
    "assessment_contract",
    "other",
]


def _norm_text(t: str) -> str:
    t = (t or "").replace("\u200c", " ").replace("\xa0", " ")
    t = re.sub(r"\s+", " ", t).strip().lower()
    return t


def silver_label_sentence(sent: str) -> dict[str, Any] | None:
    matched: list[str] = []
    for cre, aspect, _hint in ASPECT_CUES:
        if cre.search(sent):
            matched.append(aspect)
    # de-dupe preserve order
    aspects: list[str] = []
    for a in matched:
        if a not in aspects:
            aspects.append(a)
    if not aspects:
        if len(sent) < 40:
            return None
        aspects = ["other"]
    # polarity from first matched aspect (or other)
    pol = _polarity(sent, aspect=aspects[0] if aspects[0] != "other" else None)
    return {
        "text": sent.strip()[:280],
        "aspects": aspects[:4],
        "polarity": pol,
        "label_source": "silver_heuristic",
    }


def units_from_gold_sample(sample: dict) -> list[dict]:
    out: list[dict] = []
    for sl in sample.get("sentence_labels") or []:
        text = (sl.get("text") or "").strip()
        if len(text) < 8:
            continue
        aspects = list(sl.get("aspects") or ["other"])
        polarity = sl.get("polarity") or "neutral"
        out.append(
            {
                "id": f"{sample.get('id')}_{len(out)}",
                "text": text[:280],
                "aspects": aspects,
                "polarity": polarity,
                "label_source": "gold",
                "parent_id": sample.get("id"),
            }
        )
    if out:
        return out
    # fallback: whole review as one unit
    text = (sample.get("text") or "").strip()
    if len(text) < 12:
        return []
    return [
        {
            "id": f"{sample.get('id')}_0",
            "text": text[:280],
            "aspects": list(sample.get("gold_aspects") or ["other"]) or ["other"],
            "polarity": (sample.get("gold_polarity_any") or ["neutral"])[0],
            "label_source": "gold",
            "parent_id": sample.get("id"),
        }
    ]


def build_silver_from_reviews(exclude_norms: set[str] | None = None) -> list[dict]:
    exclude_norms = exclude_norms or set()
    rows: list[dict] = []
    for i, rev in enumerate(load_combined_reviews()):
        text = rev.get("text") or ""
        if _norm_text(text) in exclude_norms:
            continue
        for j, sent in enumerate(_sentences(text)):
            lab = silver_label_sentence(sent)
            if not lab:
                continue
            if _norm_text(lab["text"]) in exclude_norms:
                continue
            lab["id"] = f"silver_{i}_{j}"
            lab["parent_id"] = str(rev.get("message_id") or rev.get("professor_id") or i)
            rows.append(lab)
    return rows


def split_gold_units(units: list[dict], seed: int = 42) -> tuple[list[dict], list[dict], list[dict]]:
    """Deterministic split by parent review id: ~50/20/30 train/val/test."""
    by_parent: dict[str, list[dict]] = {}
    for u in units:
        by_parent.setdefault(str(u.get("parent_id") or u["id"]), []).append(u)
    parents = sorted(by_parent.keys())
    # Stable across processes/platforms (Python's built-in hash() is salted).
    parents = sorted(
        parents,
        key=lambda p: (hashlib.sha256(f"{p}:{seed}".encode("utf-8")).hexdigest(), p),
    )
    n = len(parents)
    n_train = max(1, int(n * 0.5))
    n_val = max(1, int(n * 0.2))
    train_p = set(parents[:n_train])
    val_p = set(parents[n_train : n_train + n_val])
    test_p = set(parents[n_train + n_val :])
    if not test_p and parents:
        # ensure non-empty test
        move = parents[-1]
        test_p.add(move)
        train_p.discard(move)
        val_p.discard(move)

    def take(ps: set[str]) -> list[dict]:
        out: list[dict] = []
        for p in sorted(ps):
            out.extend(by_parent[p])
        return out

    return take(train_p), take(val_p), take(test_p)


def prepare_datasets(
    gold_path: Path | None = None,
    out_dir: Path | None = None,
) -> dict:
    gold_path = gold_path or (paths.PROJECT_ROOT / "eval" / "gold_samples.json")
    out_dir = out_dir or paths.EVAL_DATASETS_DIR
    out_dir.mkdir(parents=True, exist_ok=True)

    gold_samples = json.loads(gold_path.read_text(encoding="utf-8"))
    gold_units: list[dict] = []
    for s in gold_samples:
        gold_units.extend(units_from_gold_sample(s))

    train_g, val_g, test_g = split_gold_units(gold_units)

    holdout_parents = {
        str(u.get("parent_id"))
        for u in (val_g + test_g)
        if u.get("parent_id") is not None
    }
    exclude = {_norm_text(u["text"]) for u in test_g}
    exclude |= {_norm_text(u["text"]) for u in val_g}
    # Exclude full review texts of every held-out parent (both val and test)
    # so silver sentences from the same review cannot leak into training.
    for s in gold_samples:
        if str(s.get("id")) in holdout_parents:
            exclude.add(_norm_text(s.get("text") or ""))

    silver = build_silver_from_reviews(exclude_norms=exclude)
    train = silver + train_g

    def dump(name: str, rows: list[dict]) -> Path:
        p = out_dir / name
        with p.open("w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        return p

    paths_out = {
        "train": paths.rel_to_project(dump("review_train.jsonl", train)),
        "val": paths.rel_to_project(dump("review_val.jsonl", val_g)),
        "test": paths.rel_to_project(dump("review_test.jsonl", test_g)),
        "gold_all": paths.rel_to_project(dump("review_gold_all.jsonl", gold_units)),
        "silver": paths.rel_to_project(dump("review_silver.jsonl", silver)),
    }

    manifest = {
        "seed": 42,
        "split_policy": "grouped by parent review id; deterministic sha256 ordering",
        "holdout_parent_ids": sorted(holdout_parents),
        "parent_ids": {
            "train": sorted({str(u.get("parent_id")) for u in train_g if u.get("parent_id")}),
            "val": sorted({str(u.get("parent_id")) for u in val_g if u.get("parent_id")}),
            "test": sorted({str(u.get("parent_id")) for u in test_g if u.get("parent_id")}),
        },
        "unit_ids": {
            "train_gold": [str(u.get("id")) for u in train_g],
            "val": [str(u.get("id")) for u in val_g],
            "test": [str(u.get("id")) for u in test_g],
            "gold_all": [str(u.get("id")) for u in gold_units],
        },
        "counts": {
            "gold_reviews": len(gold_samples),
            "gold_units": len(gold_units),
            "train_silver": len(silver),
            "train_gold": len(train_g),
            "val": len(val_g),
            "test": len(test_g),
        },
    }
    manifest_path = out_dir / "review_split_manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    meta = {
        "n_gold_reviews": len(gold_samples),
        "n_gold_units": len(gold_units),
        "n_train": len(train),
        "n_train_silver": len(silver),
        "n_train_gold": len(train_g),
        "n_val": len(val_g),
        "n_test": len(test_g),
        "aspects": ASPECTS,
        "paths": paths_out,
        "manifest": paths.rel_to_project(manifest_path),
        "method_note": (
            "Silver labels from heuristic aspect cues + polarity rules; "
            "gold sentence labels for supervised eval / partial train. "
            "Held-out val/test parents are fully excluded from silver."
        ),
    }
    (out_dir / "review_split_meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return meta


if __name__ == "__main__":
    print(json.dumps(prepare_datasets(), ensure_ascii=False, indent=2))
