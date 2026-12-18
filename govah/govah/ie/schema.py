from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


Aspect = Literal[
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

Polarity = Literal["positive", "negative", "neutral", "mixed"]

ConflictRelation = Literal["contradict", "support"]


class ReviewClaim(BaseModel):
    professor: str
    course: str | None = None
    aspect: Aspect = "other"
    polarity: Polarity = "neutral"
    evidence_span: str
    confidence: float = Field(ge=0.0, le=1.0, default=0.7)
    source: str
    review_id: str | None = None
    method: str = "heuristic"


class AssessmentHints(BaseModel):
    """Soft signals about grading contract / workload extracted from review text."""

    midterm_weight_hint: str | None = None
    final_weight_hint: str | None = None
    project_heavy: bool | None = None
    attendance_matters: bool | None = None
    curve_or_generosity: str | None = None  # generous | strict | unknown
    workload_level: str | None = None  # light | moderate | heavy | unknown
    raw_cues: list[str] = Field(default_factory=list)


class ClaimConflict(BaseModel):
    professor: str
    aspect: Aspect
    relation: ConflictRelation
    claim_a: ReviewClaim
    claim_b: ReviewClaim
    note: str = ""


class SkillMention(BaseModel):
    canonical: str
    raw: str
    aliases: list[str] = Field(default_factory=list)
    job_id: int | str | None = None
    job_title: str | None = None


class ProfessorCard(BaseModel):
    professor: str
    courses: list[str] = Field(default_factory=list)
    n_reviews: int = 0
    n_claims: int = 0
    aspect_summary: dict[str, dict[str, int]] = Field(default_factory=dict)
    polarity_counts: dict[str, int] = Field(default_factory=dict)
    top_claims: list[ReviewClaim] = Field(default_factory=list)
    sources: dict[str, int] = Field(default_factory=dict)
    assessment_hints: AssessmentHints | None = None
    conflicts: list[ClaimConflict] = Field(default_factory=list)
    support_pairs: int = 0
    contradict_pairs: int = 0
    # roster / coverage metadata
    on_roster: bool = False
    is_new_faculty: bool = False
    coverage_tier: str = "unknown"  # none | thin | moderate | rich
    course_aspects: dict[str, dict[str, dict[str, int]]] = Field(default_factory=dict)
    avg_ostadio_rating: float | None = None
    source_polarity: dict[str, dict[str, int]] = Field(default_factory=dict)


class RoleMatchSignal(BaseModel):
    """Heuristic match between a professor card and a job-role skill profile."""

    professor: str
    role: str
    score: float
    overlapping_skills: list[str] = Field(default_factory=list)
    course_hits: list[str] = Field(default_factory=list)
    reasons: list[str] = Field(default_factory=list)
