from __future__ import annotations

from functools import lru_cache

from fastapi import FastAPI, HTTPException, Query

from govah.online.query import GovahIndex

app = FastAPI(
    title="Govah",
    description=(
        "Step1 professor evidence from reviews (claims, assessment hints, conflicts) · "
        "Step2 role skills from JobVision ads · elective ranking stub"
    ),
    version="0.2.0",
)


@lru_cache(maxsize=1)
def get_index() -> GovahIndex:
    return GovahIndex()


@app.get("/health")
def health():
    idx = get_index()
    return {
        "status": "ok",
        "n_professors": len(idx.cards),
        "n_claims": len(idx.claims),
        "n_conflicts": len(idx.conflicts),
        "n_roles": len((idx.role_index.get("roles") or {})),
    }


@app.get("/step1/professor")
def step1_professor(q: str = Query(..., description="Professor name (Persian, partial OK)")):
    res = get_index().step1_professor_evidence(q)
    if not res.get("ok"):
        raise HTTPException(status_code=404, detail=res)
    return res


@app.get("/step2/role")
def step2_role(q: str = Query(..., description="Job role bucket or keyword, e.g. backend / بک")):
    res = get_index().step2_role_skills(q)
    if not res.get("ok"):
        raise HTTPException(status_code=404, detail=res)
    return res


@app.get("/elective/rank")
def elective_rank(role: str = Query(..., description="Target career role")):
    res = get_index().elective_rank_stub(role)
    if not res.get("ok"):
        raise HTTPException(status_code=404, detail=res)
    return res


@app.get("/conflicts")
def conflicts(q: str | None = Query(None, description="Optional professor name filter")):
    res = get_index().list_conflicts(q)
    if not res.get("ok"):
        raise HTTPException(status_code=404, detail=res)
    return res


@app.get("/professors")
def list_professors():
    idx = get_index()
    return {
        "professors": [
            {
                "name": name,
                "n_reviews": card.get("n_reviews"),
                "n_claims": card.get("n_claims"),
                "courses": card.get("courses"),
                "contradict_pairs": card.get("contradict_pairs"),
                "support_pairs": card.get("support_pairs"),
                "has_assessment_hints": bool(card.get("assessment_hints")),
                "coverage_tier": card.get("coverage_tier"),
                "on_roster": card.get("on_roster"),
                "is_new_faculty": card.get("is_new_faculty"),
            }
            for name, card in sorted(idx.cards.items())
        ]
    }


@app.get("/coverage")
def coverage():
    return get_index().coverage_report()
