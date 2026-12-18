from govah.ie.claims import (
    detect_claim_conflicts,
    extract_assessment_hints,
    extract_claims_heuristic,
)
from govah.ie.schema import ReviewClaim
from govah.ie.skills import resolve_role_query, role_bucket


def test_conflict_contradict_same_aspect():
    claims = [
        ReviewClaim(
            professor="P",
            aspect="grading",
            polarity="positive",
            evidence_span="نمره دهی منصف و خوب بود",
            source="ostadio",
            review_id="1",
        ),
        ReviewClaim(
            professor="P",
            aspect="grading",
            polarity="negative",
            evidence_span="نمره دهی افتضاح و سخت گیر",
            source="telegram",
            review_id="2",
        ),
    ]
    conflicts = detect_claim_conflicts(claims)
    assert any(c.relation == "contradict" for c in conflicts)


def test_support_across_reviews():
    claims = [
        ReviewClaim(
            professor="P",
            aspect="teaching_quality",
            polarity="positive",
            evidence_span="تدریس عالی و روان",
            source="ostadio",
            review_id="1",
        ),
        ReviewClaim(
            professor="P",
            aspect="teaching_quality",
            polarity="positive",
            evidence_span="نحوه تدریسشون خیلی خوبه",
            source="telegram",
            review_id="2",
        ),
    ]
    conflicts = detect_claim_conflicts(claims)
    assert any(c.relation == "support" for c in conflicts)


def test_assessment_hints_patterns():
    text = (
        "میانترم ۱۰ نمره و پایانترم ۱۰ نمره بود. حضور غیاب حساس بودن. "
        "پروژه های ترم خیلی زمان بر و سنگین بود."
    )
    hints = extract_assessment_hints(text)
    assert hints.attendance_matters is True
    assert hints.project_heavy is True or hints.workload_level == "heavy"
    assert hints.raw_cues


def test_multi_aspect_sentence():
    review = {
        "professor_name_matched": "X",
        "source": "t",
        "text": "نمره دهی افتضاح بود و توصیه نمیکنم این استاد را.",
    }
    aspects = {c.aspect for c in extract_claims_heuristic(review)}
    assert "grading" in aspects or "recommendation" in aspects


def test_role_resolve_persian():
    roles = {"backend", "frontend", "ml", "other"}
    assert resolve_role_query("بک‌اند", roles) == "backend"
    assert resolve_role_query("frontend developer", roles) == "frontend"
    assert role_bucket("توسعه‌دهنده ارشد Back-End") == "backend"
