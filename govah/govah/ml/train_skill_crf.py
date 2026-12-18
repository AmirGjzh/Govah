"""Train a BIO CRF skill tagger with distant supervision from JobVision skills[].

Skills listed in the structured field are aligned into description text as
weak BIO labels; CRF learns token-level sequence labeling (real IE, not dict-only).
"""

from __future__ import annotations

import json
import random
import re
import time
from pathlib import Path

import joblib
from sklearn_crfsuite import CRF
from sklearn_crfsuite.metrics import flat_classification_report, flat_f1_score

from govah import paths
from govah.data.loaders import load_jobs
from govah.ie.skills import ALIAS_CATALOG, build_alias_index, canonicalize_skill
from govah.ml.skill_features import sent2features, tokenize


def _alias_patterns(alias_index: dict[str, str]) -> list[tuple[list[str], str]]:
    """Longest-first multi-token alias patterns."""
    pats: list[tuple[list[str], str]] = []
    for alias, canon in alias_index.items():
        alias = alias.strip()
        if len(alias) < 2:
            continue
        toks = tokenize(alias)
        if not toks:
            continue
        pats.append((toks, canon))
    pats.sort(key=lambda x: (-sum(len(t) for t in x[0]), -len(x[0])))
    return pats


def align_skills_bio(
    text: str,
    skill_raws: list[str],
    alias_index: dict[str, str],
    patterns: list[tuple[list[str], str]],
) -> tuple[list[str], list[str]]:
    tokens = tokenize(text)
    labels = ["O"] * len(tokens)
    wanted = {canonicalize_skill(s, alias_index) for s in skill_raws if s}
    wanted.discard("")
    if not tokens:
        return tokens, labels

    lower = [t.lower() for t in tokens]
    used = [False] * len(tokens)

    def try_place(pat: list[str], canon: str) -> bool:
        if canon not in wanted:
            # still allow catalog hits in text when skills empty? no — distant only from skills[]
            return False
        n = len(pat)
        for i in range(len(lower) - n + 1):
            if any(used[i : i + n]):
                continue
            if lower[i : i + n] == [p.lower() for p in pat]:
                labels[i] = f"B-{canon}"
                for j in range(i + 1, i + n):
                    labels[j] = f"I-{canon}"
                for j in range(i, i + n):
                    used[j] = True
                return True
        return False

    # Prefer aliases of wanted skills first
    for pat, canon in patterns:
        if canon in wanted:
            try_place(pat, canon)

    return tokens, labels


def job_text_for_ie(job: dict) -> str:
    # Prefer short fields + skills string so BIO distant labels stay dense.
    parts = [
        str(job.get("title") or ""),
        str(job.get("description_excerpt") or ""),
        str(job.get("requirements") or ""),
        str(job.get("requirements_text") or ""),
        " ".join(str(x) for x in (job.get("software_requirements") or [])),
        " ".join(str(x) for x in (job.get("skills") or [])),
    ]
    return " ".join(parts)


def build_skill_sequences(
    jobs: list[dict] | None = None,
    max_jobs: int | None = None,
) -> list[dict]:
    alias_index = build_alias_index()
    patterns = _alias_patterns(alias_index)
    jobs = jobs if jobs is not None else load_jobs()
    if max_jobs is not None:
        jobs = jobs[:max_jobs]
    rows: list[dict] = []
    for job in jobs:
        skills = [str(x) for x in (job.get("skills") or [])]
        if not skills:
            continue
        text = job_text_for_ie(job)
        tokens, labels = align_skills_bio(text, skills, alias_index, patterns)
        if not any(l.startswith("B-") for l in labels):
            continue
        rows.append(
            {
                "job_id": job.get("id"),
                "tokens": tokens,
                "labels": labels,
                "skills": skills,
            }
        )
    return rows


def _split(rows: list[dict], seed: int = 7) -> tuple[list, list, list]:
    rng = random.Random(seed)
    idx = list(range(len(rows)))
    rng.shuffle(idx)
    n = len(idx)
    n_test = max(1, int(n * 0.15))
    n_val = max(1, int(n * 0.15))
    test_i = set(idx[:n_test])
    val_i = set(idx[n_test : n_test + n_val])
    train, val, test = [], [], []
    for i, r in enumerate(rows):
        if i in test_i:
            test.append(r)
        elif i in val_i:
            val.append(r)
        else:
            train.append(r)
    return train, val, test


def _xy(rows: list[dict]):
    X = [sent2features(r["tokens"]) for r in rows]
    y = [r["labels"] for r in rows]
    return X, y


def train_skill_crf(out_path: Path | None = None, max_jobs: int | None = None) -> dict:
    t0 = time.time()
    rows = build_skill_sequences(max_jobs=max_jobs)
    train, val, test = _split(rows)

    # persist dataset meta
    paths.EVAL_DATASETS_DIR.mkdir(parents=True, exist_ok=True)
    meta = {
        "n_sequences": len(rows),
        "n_train": len(train),
        "n_val": len(val),
        "n_test": len(test),
        "distant_supervision": "JobVision skills[] aligned into job text as BIO spans",
    }
    (paths.EVAL_DATASETS_DIR / "skill_split_meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    X_train, y_train = _xy(train)
    X_val, y_val = _xy(val)
    X_test, y_test = _xy(test)

    crf = CRF(
        algorithm="lbfgs",
        c1=0.1,
        c2=0.1,
        max_iterations=80,
        all_possible_transitions=True,
    )
    crf.fit(X_train, y_train)

    def score(X, y, name: str) -> dict:
        if not y:
            return {"n": 0}
        pred = crf.predict(X)
        labels = sorted({lab for seq in y for lab in seq if lab != "O"})
        f1 = flat_f1_score(y, pred, average="weighted", labels=labels or None, zero_division=0)
        f1_macro = flat_f1_score(y, pred, average="macro", labels=labels or None, zero_division=0)
        report = flat_classification_report(y, pred, labels=labels or None, zero_division=0)
        return {
            "n": len(y),
            "weighted_f1": round(float(f1), 4),
            "macro_f1": round(float(f1_macro), 4),
            "report": report,
        }

    metrics = {
        "val": score(X_val, y_val, "val"),
        "test": score(X_test, y_test, "test"),
    }

    bundle = {
        "version": 1,
        "method": "sklearn_crfsuite_bio",
        "crf": crf,
        "alias_catalog": ALIAS_CATALOG,
        "trained_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "n_train": len(train),
    }
    out_path = out_path or paths.SKILL_CRF_MODEL_PATH
    out_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(bundle, out_path)

    report = {
        "model": "crf_bio_skill_tagger",
        "path": paths.rel_to_project(out_path),
        "seconds": round(time.time() - t0, 2),
        "data": meta,
        "metrics": {
            "val": {k: v for k, v in metrics["val"].items() if k != "report"},
            "test": {k: v for k, v in metrics["test"].items() if k != "report"},
            "val_report": metrics["val"].get("report"),
            "test_report": metrics["test"].get("report"),
        },
        "note": (
            "Sequence labeling CRF with distant supervision from structured skills; "
            "not dictionary if/else alone."
        ),
    }
    existing = {}
    if paths.TRAIN_METRICS_PATH.exists():
        try:
            existing = json.loads(paths.TRAIN_METRICS_PATH.read_text(encoding="utf-8"))
        except Exception:
            existing = {}
    existing["skill_crf"] = report
    paths.TRAIN_METRICS_PATH.write_text(
        json.dumps(existing, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return report


if __name__ == "__main__":
    print(json.dumps(train_skill_crf(), ensure_ascii=False, indent=2))
