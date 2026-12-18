"""Persian name normalization and roster alignment (no LLM)."""

from __future__ import annotations

import re
from functools import lru_cache


def normalize_fa(s: str) -> str:
    t = (s or "").replace("\u200c", " ").replace("\u200d", "")
    for a, b in {
        "ي": "ی",
        "ك": "ک",
        "ة": "ه",
        "ؤ": "و",
        "إ": "ا",
        "أ": "ا",
        "آ": "ا",
        "ۀ": "ه",
    }.items():
        t = t.replace(a, b)
    t = re.sub(r"\s+", " ", t).strip().lower()
    return t


def compact_fa(s: str) -> str:
    return normalize_fa(s).replace(" ", "")


@lru_cache(maxsize=1)
def _roster_maps() -> tuple[dict[str, str], dict[str, str], list[str]]:
    """Return (norm→canonical, compact→canonical, canonical_names)."""
    from govah.data.loaders import load_faculty_roster

    roster = load_faculty_roster()
    names = [f.get("name") for f in roster.get("faculty") or [] if f.get("name")]
    by_norm: dict[str, str] = {}
    by_compact: dict[str, str] = {}
    for name in names:
        by_norm[normalize_fa(name)] = name
        by_compact[compact_fa(name)] = name
        # also index ostadio_name variants when present
    for f in roster.get("faculty") or []:
        canon = f.get("name")
        if not canon:
            continue
        for alt in (f.get("ostadio_name"),):
            if alt:
                by_norm[normalize_fa(alt)] = canon
                by_compact[compact_fa(alt)] = canon
    return by_norm, by_compact, names


def align_to_roster(name: str | None) -> str | None:
    """Map a free-form professor string onto official roster name when possible."""
    if not name or name == "UNKNOWN":
        return name
    by_norm, by_compact, names = _roster_maps()
    n = normalize_fa(name)
    if n in by_norm:
        return by_norm[n]
    c = compact_fa(name)
    if c in by_compact:
        return by_compact[c]
    # substring / token overlap against roster
    best, best_score = None, 0
    n_tokens = set(n.split())
    for canon in names:
        cn = normalize_fa(canon)
        if n in cn or cn in n:
            return canon
        score = len(n_tokens & set(cn.split()))
        if score > best_score and score >= 2:
            best_score = score
            best = canon
        # compact containment for glued forms
        cc = compact_fa(canon)
        if len(c) >= 6 and (c in cc or cc in c):
            return canon
    return best or name


def roster_coverage(cards: dict, reviews: list[dict] | None = None) -> dict:
    """Summarize which official faculty have review evidence."""
    _, _, names = _roster_maps()
    from govah.data.loaders import load_faculty_roster

    roster = load_faculty_roster()
    by_name = {f["name"]: f for f in roster.get("faculty") or [] if f.get("name")}

    covered = []
    thin = []
    missing = []
    for name in names:
        card = cards.get(name) or {}
        n_rev = int(card.get("n_reviews") or 0)
        # also count unaligned cards? handled by align during card build
        entry = {
            "name": name,
            "n_reviews": n_rev,
            "n_claims": int(card.get("n_claims") or 0),
            "is_new": bool((by_name.get(name) or {}).get("is_new_vs_previous_ostadio27")),
            "sources": card.get("sources") or {},
        }
        if n_rev <= 0:
            missing.append(entry)
        elif n_rev <= 2:
            thin.append(entry)
            covered.append(entry)
        else:
            covered.append(entry)

    # reviews by source for analysis
    src_counts: dict[str, int] = {}
    if reviews:
        for r in reviews:
            s = r.get("source") or "unknown"
            src_counts[s] = src_counts.get(s, 0) + 1

    return {
        "faculty_total": len(names),
        "with_reviews": len(covered),
        "thin_coverage": len(thin),
        "zero_reviews": [m["name"] for m in missing],
        "zero_review_count": len(missing),
        "new_faculty": [
            n for n, f in by_name.items() if f.get("is_new_vs_previous_ostadio27")
        ],
        "new_with_reviews": [
            n
            for n, f in by_name.items()
            if f.get("is_new_vs_previous_ostadio27") and (cards.get(n) or {}).get("n_reviews", 0) > 0
        ],
        "new_without_reviews": [
            n
            for n, f in by_name.items()
            if f.get("is_new_vs_previous_ostadio27")
            and (cards.get(n) or {}).get("n_reviews", 0) <= 0
        ],
        "review_sources": src_counts,
        "thin_professors": [t["name"] for t in thin],
    }
