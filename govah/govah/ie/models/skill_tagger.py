"""Load / predict with trained BIO CRF skill tagger."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

import joblib

from govah import paths
from govah.ml.skill_features import sent2features, tokenize


@dataclass
class SkillSpan:
    canonical: str
    raw: str
    start: int
    end: int


class SkillCRFModel:
    def __init__(self, bundle: dict[str, Any]):
        self.bundle = bundle
        self.crf = bundle["crf"]
        self.method = str(bundle.get("method") or "ml_crf")

    def tag(self, text: str) -> tuple[list[str], list[str]]:
        tokens = tokenize(text or "")
        if not tokens:
            return [], []
        feats = sent2features(tokens)
        labels = self.crf.predict_single(feats)
        return tokens, labels

    def extract_spans(self, text: str) -> list[SkillSpan]:
        tokens, labels = self.tag(text)
        spans: list[SkillSpan] = []
        i = 0
        while i < len(tokens):
            lab = labels[i]
            if lab.startswith("B-"):
                canon = lab[2:]
                j = i + 1
                while j < len(tokens) and labels[j] == f"I-{canon}":
                    j += 1
                raw = " ".join(tokens[i:j])
                spans.append(SkillSpan(canonical=canon, raw=raw, start=i, end=j))
                i = j
            else:
                i += 1
        return spans


def load_skill_crf_model(path: Path | None = None) -> SkillCRFModel | None:
    path = path or paths.SKILL_CRF_MODEL_PATH
    if not path.exists():
        return None
    try:
        bundle = joblib.load(path)
        return SkillCRFModel(bundle)
    except Exception:
        return None


@lru_cache(maxsize=1)
def get_cached_skill_crf_model() -> SkillCRFModel | None:
    return load_skill_crf_model()


def clear_skill_crf_cache() -> None:
    get_cached_skill_crf_model.cache_clear()
