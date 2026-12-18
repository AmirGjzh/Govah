from __future__ import annotations

from collections import Counter, defaultdict

from govah.data.loaders import load_faculty_roster
from govah.ie.claims import detect_claim_conflicts, extract_assessment_hints, merge_assessment_hints
from govah.ie.names import align_to_roster
from govah.ie.schema import AssessmentHints, ProfessorCard, ReviewClaim


def _coverage_tier(n_reviews: int) -> str:
    if n_reviews <= 0:
        return "none"
    if n_reviews <= 2:
        return "thin"
    if n_reviews <= 6:
        return "moderate"
    return "rich"


def build_professor_cards(
    claims: list[ReviewClaim],
    reviews: list[dict] | None = None,
    *,
    include_roster_stubs: bool = True,
) -> dict[str, ProfessorCard]:
    by_prof_claims: dict[str, list[ReviewClaim]] = defaultdict(list)
    for c in claims:
        prof = align_to_roster(c.professor) or c.professor
        # keep claim professor aligned for consistent keys
        if prof != c.professor:
            c = c.model_copy(update={"professor": prof})
        by_prof_claims[prof].append(c)

    review_counts: Counter = Counter()
    source_counts: dict[str, Counter] = defaultdict(Counter)
    texts_by_prof: dict[str, list[str]] = defaultdict(list)
    ratings_by_prof: dict[str, list[float]] = defaultdict(list)
    if reviews:
        for r in reviews:
            raw = r.get("professor_name_matched") or r.get("professor_name")
            if not raw:
                continue
            name = align_to_roster(raw) or raw
            review_counts[name] += 1
            source_counts[name][r.get("source") or "unknown"] += 1
            if r.get("text"):
                texts_by_prof[name].append(r["text"])
            if r.get("rating") is not None:
                try:
                    ratings_by_prof[name].append(float(r["rating"]))
                except (TypeError, ValueError):
                    pass

    all_conflicts = detect_claim_conflicts(
        [c for clist in by_prof_claims.values() for c in clist]
    )
    conflicts_by_prof: dict[str, list] = defaultdict(list)
    for conf in all_conflicts:
        conflicts_by_prof[conf.professor].append(conf)

    roster = load_faculty_roster()
    roster_meta = {
        f["name"]: f for f in roster.get("faculty") or [] if f.get("name")
    }

    cards: dict[str, ProfessorCard] = {}
    names = set(by_prof_claims) | set(review_counts)
    if include_roster_stubs:
        names |= set(roster_meta)

    for professor in sorted(names):
        clist = by_prof_claims.get(professor, [])
        aspect_summary: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
        polarity_counts: Counter = Counter()
        source_polarity: dict[str, Counter] = defaultdict(Counter)
        course_aspects: dict[str, dict[str, dict[str, int]]] = defaultdict(
            lambda: defaultdict(lambda: defaultdict(int))
        )
        courses: set[str] = set()
        for c in clist:
            aspect_summary[c.aspect][c.polarity] += 1
            polarity_counts[c.polarity] += 1
            source_polarity[c.source][c.polarity] += 1
            if c.course:
                courses.add(c.course)
                course_aspects[c.course][c.aspect][c.polarity] += 1

        ranked = sorted(
            clist,
            key=lambda c: (
                0 if c.aspect == "recommendation" else 1,
                0 if c.aspect == "assessment_contract" else 1,
                0 if c.polarity in {"positive", "negative"} else 1,
                -c.confidence,
            ),
        )

        hints = merge_assessment_hints(
            [extract_assessment_hints(t) for t in texts_by_prof.get(professor, [])]
        )
        if any(c.aspect == "workload" for c in clist) and hints is None:
            wl_pols = [c.polarity for c in clist if c.aspect == "workload"]
            level = (
                "heavy"
                if "negative" in wl_pols
                else ("light" if "positive" in wl_pols else "unknown")
            )
            hints = AssessmentHints(workload_level=level, raw_cues=["from_workload_claims"])

        n_reviews = review_counts.get(professor, 0)
        meta = roster_meta.get(professor) or {}
        ratings = ratings_by_prof.get(professor) or []
        avg_rating = round(sum(ratings) / len(ratings), 2) if ratings else None
        if avg_rating is None and meta.get("ostadio_overall_rating") is not None:
            try:
                avg_rating = float(meta["ostadio_overall_rating"])
            except (TypeError, ValueError):
                avg_rating = None

        p_conflicts = conflicts_by_prof.get(professor, [])
        cards[professor] = ProfessorCard(
            professor=professor,
            courses=sorted(courses),
            n_reviews=n_reviews,
            n_claims=len(clist),
            aspect_summary={a: dict(v) for a, v in aspect_summary.items()},
            polarity_counts=dict(polarity_counts),
            top_claims=ranked[:10],
            sources=dict(source_counts.get(professor, {})),
            assessment_hints=hints,
            conflicts=p_conflicts[:12],
            support_pairs=sum(1 for x in p_conflicts if x.relation == "support"),
            contradict_pairs=sum(1 for x in p_conflicts if x.relation == "contradict"),
            on_roster=professor in roster_meta,
            is_new_faculty=bool(meta.get("is_new_vs_previous_ostadio27")),
            coverage_tier=_coverage_tier(n_reviews),
            course_aspects={
                course: {asp: dict(pols) for asp, pols in aspects.items()}
                for course, aspects in course_aspects.items()
            },
            avg_ostadio_rating=avg_rating,
            source_polarity={src: dict(pols) for src, pols in source_polarity.items()},
        )
    return cards


def cards_to_jsonable(cards: dict[str, ProfessorCard]) -> dict:
    return {k: v.model_dump() for k, v in sorted(cards.items())}
