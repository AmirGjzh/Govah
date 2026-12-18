from __future__ import annotations

import json
import re
from pathlib import Path

from govah import paths
from govah.ie.names import align_to_roster, normalize_fa
from govah.ie.skills import match_professor_to_role, resolve_role_query


def _norm(s: str) -> str:
    return normalize_fa(s)


# Course theme → skills for elective bridging
COURSE_SKILL_HINTS: dict[str, list[str]] = {
    "برنامه سازی": ["java", "python", "algorithms"],
    "برنامه\u200cسازی": ["java", "python", "algorithms"],
    "جاوا": ["java"],
    "گسسته": ["algorithms"],
    "ساختمان داده": ["algorithms", "python"],
    "نظریه زبان": ["algorithms"],
    "مدار منطقی": ["c++", "embedded"],
    "هوش مصنوعی": ["machine_learning", "python", "data_science"],
    "یادگیری ماشین": ["machine_learning", "python", "data_science"],
    "شبکه های کامپیوتری": ["networks", "linux", "security"],
    "شبکه\u200cهای کامپیوتری": ["networks", "linux", "security"],
    "مهندسی اینترنت": ["networks", "javascript"],
    "سیستم عامل": ["linux", "c++"],
    "پایگاه": ["sql"],
    "وب": ["javascript", "react", "nodejs"],
    "ریزپردازنده": ["c++", "embedded"],
    "مهارت": ["ui_ux"],
    "امنیت": ["security", "networks"],
    "کامپایلر": ["c++", "algorithms"],
    "ابری": ["cloud", "docker", "kubernetes"],
}


class GovahIndex:
    """Fast online layer over precomputed JSON artifacts."""

    def __init__(self, precomputed_dir: Path | None = None):
        self.root = precomputed_dir or paths.PRECOMPUTED
        self.cards: dict = {}
        self.role_index: dict = {}
        self.claims: list[dict] = []
        self.conflicts: list[dict] = []
        self.coverage: dict = {}
        self._load()

    def _load(self) -> None:
        cards_path = self.root / "professor_cards.json"
        role_path = self.root / "role_skill_index.json"
        claims_path = self.root / "review_claims.jsonl"
        conflicts_path = self.root / "claim_conflicts.json"
        coverage_path = self.root / "roster_coverage.json"
        if cards_path.exists():
            self.cards = json.loads(cards_path.read_text(encoding="utf-8"))
        if role_path.exists():
            self.role_index = json.loads(role_path.read_text(encoding="utf-8"))
        if claims_path.exists():
            with claims_path.open(encoding="utf-8") as f:
                self.claims = [json.loads(line) for line in f if line.strip()]
        if conflicts_path.exists():
            self.conflicts = json.loads(conflicts_path.read_text(encoding="utf-8"))
        if coverage_path.exists():
            self.coverage = json.loads(coverage_path.read_text(encoding="utf-8"))

    def resolve_professor(self, query: str) -> str | None:
        nq = _norm(query)
        if not nq:
            return None
        aligned = align_to_roster(query)
        if aligned and aligned in self.cards:
            return aligned
        for name in self.cards:
            nn = _norm(name)
            if nq == nn or nq in nn or nn in nq:
                return name
        nq_c = nq.replace(" ", "")
        for name in self.cards:
            nn_c = _norm(name).replace(" ", "")
            if len(nq_c) >= 4 and (nq_c in nn_c or nn_c in nq_c):
                return name
        best, best_score = None, 0
        q_tokens = set(nq.split())
        for name in self.cards:
            tokens = set(_norm(name).split())
            score = len(q_tokens & tokens)
            if score > best_score:
                best_score = score
                best = name
        return best if best_score >= 1 else None

    def step1_professor_evidence(self, professor_query: str) -> dict:
        name = self.resolve_professor(professor_query)
        if not name:
            return {
                "ok": False,
                "error": "professor_not_found",
                "query": professor_query,
                "available_sample": list(self.cards.keys())[:10],
            }
        card = self.cards[name]
        return {
            "ok": True,
            "step": 1,
            "professor": name,
            "card": card,
            "evidence": card.get("top_claims", []),
            "assessment_hints": card.get("assessment_hints"),
            "conflicts": card.get("conflicts") or [],
            "conflict_summary": {
                "support_pairs": card.get("support_pairs", 0),
                "contradict_pairs": card.get("contradict_pairs", 0),
            },
            "coverage_tier": card.get("coverage_tier"),
            "on_roster": card.get("on_roster"),
            "is_new_faculty": card.get("is_new_faculty"),
            "source_polarity": card.get("source_polarity"),
            "course_aspects": card.get("course_aspects"),
        }

    def step2_role_skills(self, role_query: str) -> dict:
        roles = self.role_index.get("roles") or {}
        matched = resolve_role_query(role_query, roles.keys())
        if not matched:
            return {
                "ok": False,
                "error": "role_not_found",
                "query": role_query,
                "available_roles": sorted(roles.keys()),
            }
        info = roles[matched]
        skill_names = [s["skill"] for s in info.get("skills", [])[:15]]
        related = self._courses_for_skills(skill_names)
        # top matching professors for this role
        matches = []
        for name, card in self.cards.items():
            m = match_professor_to_role(card, matched, self.role_index, COURSE_SKILL_HINTS)
            if m["score"] > 0:
                matches.append(m)
        matches.sort(key=lambda x: -x["score"])
        return {
            "ok": True,
            "step": 2,
            "role": matched,
            "n_jobs": info.get("n_jobs"),
            "skills": info.get("skills", [])[:20],
            "top_skill_names": info.get("top_skill_names") or skill_names[:12],
            "related_course_signals": related,
            "professor_match_signals": matches[:10],
            "matching": {
                "query": role_query,
                "resolved_role": matched,
                "method": "alias+bucket+course_overlap",
            },
            "cooccurrence_hint": (self.role_index.get("skill_cooccurrence_top") or [])[:8],
        }

    def _courses_for_skills(self, skills: list[str]) -> list[dict]:
        skill_set = set(skills)
        hits: list[dict] = []
        for course_key, hinted in COURSE_SKILL_HINTS.items():
            overlap = [s for s in hinted if s in skill_set]
            if overlap:
                profs = []
                for name, card in self.cards.items():
                    for c in card.get("courses") or []:
                        if course_key.replace("\u200c", "")[:4] in _norm(c):
                            profs.append(name)
                            break
                hits.append(
                    {
                        "course_theme": course_key,
                        "overlapping_skills": overlap,
                        "professors_with_signal": sorted(set(profs))[:8],
                    }
                )
        return hits

    def elective_rank_stub(self, target_role: str) -> dict:
        """Ranking via course–skill overlap, polarity, conflict & coverage penalties."""
        roles = self.role_index.get("roles") or {}
        matched = resolve_role_query(target_role, roles.keys())
        if not matched:
            return {
                "ok": False,
                "error": "role_not_found",
                "query": target_role,
                "available_roles": sorted(roles.keys()),
            }
        ranked = []
        for name, card in self.cards.items():
            m = match_professor_to_role(card, matched, self.role_index, COURSE_SKILL_HINTS)
            if m["score"] > 0:
                ranked.append(
                    {
                        "professor": name,
                        "score": m["score"],
                        "reasons": m["reasons"],
                        "overlapping_skills": m["overlapping_skills"],
                        "contradict_pairs": card.get("contradict_pairs", 0),
                        "coverage_tier": card.get("coverage_tier"),
                        "n_reviews": card.get("n_reviews", 0),
                    }
                )
        ranked.sort(key=lambda x: -x["score"])
        return {
            "ok": True,
            "target_role": matched,
            "ranking": ranked[:15],
            "note": "Heuristic elective ranking with conflict/coverage penalties — not production recommender.",
        }

    def list_conflicts(self, professor_query: str | None = None) -> dict:
        if professor_query:
            name = self.resolve_professor(professor_query)
            if not name:
                return {"ok": False, "error": "professor_not_found", "query": professor_query}
            card = self.cards.get(name) or {}
            return {
                "ok": True,
                "professor": name,
                "conflicts": card.get("conflicts") or [],
                "support_pairs": card.get("support_pairs", 0),
                "contradict_pairs": card.get("contradict_pairs", 0),
            }
        return {
            "ok": True,
            "n_conflicts": len(self.conflicts),
            "conflicts": self.conflicts[:50],
        }

    def coverage_report(self) -> dict:
        return {"ok": True, **(self.coverage or {})}
