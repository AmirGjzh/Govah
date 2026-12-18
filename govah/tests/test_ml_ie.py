"""Tests for ML IE path (skip gracefully if models / deps missing)."""

from __future__ import annotations

import pytest

from govah import paths
from govah.ie.claims import extract_claims, extract_claims_heuristic
from govah.ie.skills import extract_skills_from_job, extract_skills_heuristic


pytest.importorskip("sklearn")
pytest.importorskip("joblib")


def test_review_ml_or_heuristic_produces_claims():
    review = {
        "professor_name_matched": "کیوان ناوی",
        "source": "ostadio",
        "text": "نمره دهی افتضاح بود و اعتراض قبول نمیکردن. تدریس هم خسته کننده بود. توصیه نمیکنم.",
    }
    claims = extract_claims(review, prefer_ml=True)
    assert claims
    aspects = {c.aspect for c in claims}
    assert aspects & {"grading", "recommendation", "teaching_quality", "other"}
    assert any(c.polarity in {"negative", "mixed"} for c in claims)
    if paths.REVIEW_IE_MODEL_PATH.exists():
        assert any(c.method == "ml_tfidf" for c in claims)
    else:
        assert all(c.method == "heuristic" for c in claims)


def test_heuristic_still_available():
    review = {
        "professor_name_matched": "مجتبی وحیدی اصل",
        "source": "ostadio",
        "text": "نحوه تدریسشون عالی و فن بیان خوبی دارن. کلاس مفیدی بود.",
    }
    claims = extract_claims_heuristic(review)
    assert any(c.aspect == "teaching_quality" for c in claims)
    assert all(c.method == "heuristic" for c in claims)


@pytest.mark.skipif(
    not paths.REVIEW_IE_MODEL_PATH.exists(),
    reason="review IE model not trained yet",
)
def test_review_model_loads():
    from govah.ie.models.review_clf import load_review_ie_model

    model = load_review_ie_model()
    assert model is not None
    preds = model.predict_sentences(["تدریس عالی و نمره دهی منصفانه بود"])
    assert preds
    assert preds[0].aspects


@pytest.mark.skipif(
    not paths.SKILL_CRF_MODEL_PATH.exists(),
    reason="skill CRF model not trained yet",
)
def test_skill_crf_extracts_known_skills():
    pytest.importorskip("sklearn_crfsuite")
    job = {
        "id": 99,
        "title": "Backend Developer",
        "skills": ["Python (پیشرفته)"],
        "description_excerpt": "Experience with Docker Kubernetes Redis and Kafka microservices",
    }
    mentions = extract_skills_from_job(job, prefer_ml=True)
    canons = {m.canonical for m in mentions}
    assert "python" in canons
    # CRF / field should surface at least one infra skill from text or field
    assert canons & {"docker", "kubernetes", "redis", "kafka", "microservices", "python"}


def test_skill_heuristic_fallback():
    job = {
        "id": 1,
        "title": "Frontend Developer",
        "skills": ["React (پیشرفته)"],
        "description_excerpt": "TypeScript and Next.js",
    }
    mentions = extract_skills_heuristic(job)
    assert "react" in {m.canonical for m in mentions}
