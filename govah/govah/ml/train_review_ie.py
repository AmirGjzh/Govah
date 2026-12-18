"""Train sentence-level aspect (multi-label) + polarity classifiers.

Model: TF-IDF (char+word n-grams) + LinearSVC via OneVsRest / single SVC.
No cloud LLM. Designed for CPU-friendly short training.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

import joblib
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import accuracy_score, f1_score
from sklearn.multiclass import OneVsRestClassifier
from sklearn.pipeline import FeatureUnion
from sklearn.preprocessing import MultiLabelBinarizer
from sklearn.svm import LinearSVC

from govah import paths
from govah.ml.prepare_review_data import ASPECTS, prepare_datasets


def _load_jsonl(path: Path) -> list[dict]:
    rows = []
    with path.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def _build_vectorizer() -> FeatureUnion:
    # Char n-grams help Persian morphology; word n-grams capture cues.
    return FeatureUnion(
        [
            (
                "word",
                TfidfVectorizer(
                    analyzer="word",
                    ngram_range=(1, 2),
                    min_df=1,
                    max_features=25_000,
                    sublinear_tf=True,
                ),
            ),
            (
                "char",
                TfidfVectorizer(
                    analyzer="char_wb",
                    ngram_range=(3, 5),
                    min_df=1,
                    max_features=40_000,
                    sublinear_tf=True,
                ),
            ),
        ]
    )


def _eval_aspect(mlb: MultiLabelBinarizer, y_true, y_pred) -> dict:
    return {
        "micro_f1": round(float(f1_score(y_true, y_pred, average="micro", zero_division=0)), 4),
        "macro_f1": round(float(f1_score(y_true, y_pred, average="macro", zero_division=0)), 4),
        "samples_f1": round(float(f1_score(y_true, y_pred, average="samples", zero_division=0)), 4),
    }


def _eval_polarity(y_true, y_pred) -> dict:
    return {
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "macro_f1": round(float(f1_score(y_true, y_pred, average="macro", zero_division=0)), 4),
        "weighted_f1": round(
            float(f1_score(y_true, y_pred, average="weighted", zero_division=0)), 4
        ),
    }


def train_review_ie(
    prepare: bool = True,
    out_path: Path | None = None,
) -> dict:
    t0 = time.time()
    if prepare:
        meta = prepare_datasets()
    else:
        meta_path = paths.EVAL_DATASETS_DIR / "review_split_meta.json"
        meta = json.loads(meta_path.read_text(encoding="utf-8"))

    ds = paths.EVAL_DATASETS_DIR
    train = _load_jsonl(ds / "review_train.jsonl")
    val = _load_jsonl(ds / "review_val.jsonl")
    test = _load_jsonl(ds / "review_test.jsonl")
    gold_all = _load_jsonl(ds / "review_gold_all.jsonl")

    X_train = [r["text"] for r in train]
    y_asp_train = [r.get("aspects") or ["other"] for r in train]
    y_pol_train = [r.get("polarity") or "neutral" for r in train]

    mlb = MultiLabelBinarizer(classes=ASPECTS)
    Y_train = mlb.fit_transform(y_asp_train)

    vec = _build_vectorizer()
    Xtr = vec.fit_transform(X_train)

    aspect_clf = OneVsRestClassifier(
        LinearSVC(C=1.0, class_weight="balanced", max_iter=4000, dual="auto"),
        n_jobs=1,
    )
    aspect_clf.fit(Xtr, Y_train)

    pol_clf = LinearSVC(C=1.0, class_weight="balanced", max_iter=4000, dual="auto")
    pol_clf.fit(Xtr, y_pol_train)

    def predict_split(rows: list[dict]) -> tuple[np.ndarray, list[str], np.ndarray, list[str]]:
        if not rows:
            empty = np.zeros((0, len(ASPECTS)), dtype=int)
            return empty, [], empty, []
        X = vec.transform([r["text"] for r in rows])
        y_true_a = mlb.transform([r.get("aspects") or ["other"] for r in rows])
        y_pred_a = aspect_clf.predict(X)
        y_true_p = [r.get("polarity") or "neutral" for r in rows]
        y_pred_p = list(pol_clf.predict(X))
        return y_true_a, y_true_p, y_pred_a, y_pred_p

    metrics: dict = {"splits": {}}
    for name, rows in (("val", val), ("test", test), ("gold_all", gold_all)):
        yt_a, yt_p, yp_a, yp_p = predict_split(rows)
        if len(rows) == 0:
            metrics["splits"][name] = {"n": 0}
            continue
        metrics["splits"][name] = {
            "n": len(rows),
            "aspect": _eval_aspect(mlb, yt_a, yp_a),
            "polarity": _eval_polarity(yt_p, yp_p),
        }

    # Heuristic baseline on gold_all for honest comparison
    from govah.ml.prepare_review_data import silver_label_sentence

    if gold_all:
        base_asp = []
        base_pol = []
        true_asp = []
        true_pol = []
        for r in gold_all:
            lab = silver_label_sentence(r["text"]) or {
                "aspects": ["other"],
                "polarity": "neutral",
            }
            base_asp.append(lab["aspects"])
            base_pol.append(lab["polarity"])
            true_asp.append(r.get("aspects") or ["other"])
            true_pol.append(r.get("polarity") or "neutral")
        metrics["heuristic_baseline_on_gold_all"] = {
            "n": len(gold_all),
            "aspect": _eval_aspect(mlb, mlb.transform(true_asp), mlb.transform(base_asp)),
            "polarity": _eval_polarity(true_pol, base_pol),
        }
        metrics["gold_all_note"] = (
            "Diagnostic only: gold_all includes the gold units used for training; "
            "use the held-out test split for evaluation."
        )

    bundle = {
        "version": 1,
        "method": "tfidf_linearsvc",
        "aspects": ASPECTS,
        "vectorizer": vec,
        "aspect_clf": aspect_clf,
        "polarity_clf": pol_clf,
        "mlb": mlb,
        "trained_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "n_train": len(train),
    }

    out_path = out_path or paths.REVIEW_IE_MODEL_PATH
    out_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(bundle, out_path)

    report = {
        "model": "tfidf_char_word_linearsvc",
        "path": paths.rel_to_project(out_path),
        "seconds": round(time.time() - t0, 2),
        "data": {
            "n_train": len(train),
            "n_val": len(val),
            "n_test": len(test),
            "n_gold_units": len(gold_all),
            "split_meta": meta,
        },
        "metrics": metrics,
        "note": (
            "Classical supervised IE (not ChatGPT). Silver weak labels + gold mix; "
            "held-out gold for metrics."
        ),
    }

    # merge into train_metrics.json
    paths.MODELS_DIR.mkdir(parents=True, exist_ok=True)
    existing = {}
    if paths.TRAIN_METRICS_PATH.exists():
        try:
            existing = json.loads(paths.TRAIN_METRICS_PATH.read_text(encoding="utf-8"))
        except Exception:
            existing = {}
    existing["review_ie"] = report
    paths.TRAIN_METRICS_PATH.write_text(
        json.dumps(existing, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return report


if __name__ == "__main__":
    print(json.dumps(train_review_ie(), ensure_ascii=False, indent=2))
