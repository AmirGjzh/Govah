"""Load / predict with trained review aspect+polarity IE model."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

import joblib

from govah import paths


@dataclass
class SentencePrediction:
    text: str
    aspects: list[str]
    polarity: str
    aspect_scores: dict[str, float]
    confidence: float
    method: str = "ml_tfidf"


class ReviewIEModel:
    def __init__(self, bundle: dict[str, Any]):
        self.bundle = bundle
        self.vectorizer = bundle["vectorizer"]
        self.aspect_clf = bundle["aspect_clf"]
        self.polarity_clf = bundle["polarity_clf"]
        self.mlb = bundle["mlb"]
        self.aspects = list(bundle.get("aspects") or self.mlb.classes_)
        self.method = str(bundle.get("method") or "ml_tfidf")

    def predict_sentences(self, sentences: list[str]) -> list[SentencePrediction]:
        if not sentences:
            return []
        X = self.vectorizer.transform(sentences)
        asp_bin = self.aspect_clf.predict(X)
        # decision_function for confidence when available
        try:
            asp_scores = self.aspect_clf.decision_function(X)
        except Exception:
            asp_scores = None
        pols = list(self.polarity_clf.predict(X))
        try:
            pol_scores = self.polarity_clf.decision_function(X)
        except Exception:
            pol_scores = None

        out: list[SentencePrediction] = []
        for i, sent in enumerate(sentences):
            labels = [a for a, on in zip(self.aspects, asp_bin[i]) if on]
            score_map: dict[str, float] = {}
            if asp_scores is not None:
                row = asp_scores[i]
                # OneVsRest may return 1D when n_classes==1
                if getattr(row, "ndim", 1) == 0:
                    row = [float(row)]
                for a, s in zip(self.aspects, row):
                    score_map[a] = float(s)
                # Soft threshold: recall-friendly for multi-label IE
                soft = [a for a, s in score_map.items() if s > -0.15 and a != "other"]
                for a in soft:
                    if a not in labels:
                        labels.append(a)
                if not labels:
                    best = max(score_map.items(), key=lambda x: x[1])
                    if best[1] > -0.35:
                        labels = [best[0]]
            if not labels:
                labels = ["other"]
            # keep top 4 non-other preferentially
            if score_map:
                labels = sorted(
                    [a for a in labels if a != "other"] or labels,
                    key=lambda a: -score_map.get(a, 0.0),
                )[:4]
            else:
                labels = labels[:4]

            pol = str(pols[i])
            conf = 0.72
            if pol_scores is not None:
                # margin proxy
                import numpy as np

                ps = np.atleast_1d(pol_scores[i])
                if len(ps) > 1:
                    top2 = sorted(map(float, ps), reverse=True)[:2]
                    margin = top2[0] - top2[1] if len(top2) == 2 else abs(top2[0])
                else:
                    margin = abs(float(ps[0]))
                conf = float(min(0.95, 0.55 + 0.08 * margin))
            if score_map:
                conf = float(min(0.95, max(conf, 0.55 + 0.05 * max(score_map.values()))))
            out.append(
                SentencePrediction(
                    text=sent,
                    aspects=labels,
                    polarity=pol,
                    aspect_scores=score_map,
                    confidence=round(conf, 3),
                    method=self.method,
                )
            )
        return out


def load_review_ie_model(path: Path | None = None) -> ReviewIEModel | None:
    path = path or paths.REVIEW_IE_MODEL_PATH
    if not path.exists():
        return None
    try:
        bundle = joblib.load(path)
        return ReviewIEModel(bundle)
    except Exception:
        return None


@lru_cache(maxsize=1)
def get_cached_review_ie_model() -> ReviewIEModel | None:
    return load_review_ie_model()


def clear_review_ie_cache() -> None:
    get_cached_review_ie_model.cache_clear()
