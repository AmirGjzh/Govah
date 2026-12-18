"""Shared tokenization / CRF feature functions for skill BIO tagging."""

from __future__ import annotations

import re

TOKEN_RE = re.compile(r"[\w+#.\u0600-\u06FF]+|[^\s\w]", re.UNICODE)


def tokenize(text: str) -> list[str]:
    return TOKEN_RE.findall(text or "")


def _token_features(tokens: list[str], i: int) -> dict:
    w = tokens[i]
    wl = w.lower()
    feats = {
        "bias": 1.0,
        "word.lower": wl,
        "word[-3:]": wl[-3:],
        "word[-2:]": wl[-2:],
        "word[:3]": wl[:3],
        "word.isdigit": w.isdigit(),
        "word.isalpha": w.isalpha(),
        "word.has_latin": bool(re.search(r"[A-Za-z]", w)),
        "word.has_fa": bool(re.search(r"[\u0600-\u06FF]", w)),
        "word.len": min(len(w), 20),
        "word.is_title": w[:1].isupper() and w[1:].islower() if w else False,
    }
    if i > 0:
        prev = tokens[i - 1].lower()
        feats.update(
            {
                "-1:word.lower": prev,
                "-1:word[-3:]": prev[-3:],
                "-1:has_latin": bool(re.search(r"[A-Za-z]", tokens[i - 1])),
            }
        )
    else:
        feats["BOS"] = True
    if i < len(tokens) - 1:
        nxt = tokens[i + 1].lower()
        feats.update(
            {
                "+1:word.lower": nxt,
                "+1:word[-3:]": nxt[-3:],
                "+1:has_latin": bool(re.search(r"[A-Za-z]", tokens[i + 1])),
            }
        )
    else:
        feats["EOS"] = True
    if i > 1:
        feats["-2:word.lower"] = tokens[i - 2].lower()
    if i < len(tokens) - 2:
        feats["+2:word.lower"] = tokens[i + 2].lower()
    return feats


def sent2features(tokens: list[str]) -> list[dict]:
    return [_token_features(tokens, i) for i in range(len(tokens))]
