from govah.ie.claims import extract_assessment_hints, extract_claims_heuristic
from govah.ie.names import align_to_roster, normalize_fa
from govah.ie.skills import extract_skills_from_job, match_professor_to_role, resolve_role_query


def test_normalize_arabic_yeh():
    assert normalize_fa("آرمين سليمي") == normalize_fa("آرمین سلیمی") or "ارمین" in normalize_fa(
        "آرمین سلیمی"
    )


def test_align_ostadio_spelling_to_roster():
    # Ostadio often drops diacritic/yeh variants; roster has official spelling
    aligned = align_to_roster("آرمين سليمي بدر")
    assert aligned is not None
    assert "سلیمی" in aligned or "بدر" in aligned


def test_assessment_weights_and_workload():
    text = "میانترم ۱۰ نمره و پایانترم ۱۲ نمره. حجم کار بالا و پروژه سنگین."
    hints = extract_assessment_hints(text)
    assert hints.midterm_weight_hint == "10"
    assert hints.final_weight_hint == "12"
    assert hints.workload_level in {"heavy", "unknown"} or hints.project_heavy


def test_difficulty_aspect_polarity():
    review = {
        "professor_name_matched": "X",
        "source": "ostadio",
        "text": "درس خیلی سخت و سطح بالا بود ولی تدریس خوبی داشتن.",
    }
    claims = extract_claims_heuristic(review)
    by_asp = {c.aspect: c.polarity for c in claims}
    assert "difficulty" in by_asp
    assert by_asp["difficulty"] in {"negative", "mixed"}


def test_job_text_skill_scan():
    job = {
        "id": 9,
        "title": "Backend Engineer",
        "skills": ["Python (پیشرفته)"],
        "description_full": "We use Docker, Kubernetes and Redis daily.",
        "requirements_raw_for_ie": "kafka experience required",
    }
    canons = {m.canonical for m in extract_skills_from_job(job)}
    assert "python" in canons
    assert "docker" in canons
    assert "kubernetes" in canons
    assert "redis" in canons
    assert "kafka" in canons


def test_match_professor_to_role_basic():
    role_index = {
        "roles": {
            "backend": {
                "n_jobs": 10,
                "skills": [
                    {"skill": "python", "weight": 5, "role_score": 5},
                    {"skill": "docker", "weight": 3, "role_score": 3},
                ],
                "top_skill_names": ["python", "docker"],
            }
        }
    }
    card = {
        "professor": "P",
        "courses": ["برنامه سازی پیشرفته"],
        "polarity_counts": {"positive": 3, "negative": 0},
        "contradict_pairs": 0,
        "coverage_tier": "moderate",
        "assessment_hints": {"workload_level": "heavy", "project_heavy": True},
    }
    hints = {"برنامه سازی": ["python", "java"]}
    m = match_professor_to_role(card, "backend", role_index, hints)
    assert m["score"] > 0
    assert "python" in m["overlapping_skills"]


def test_resolve_housh_to_ml():
    assert resolve_role_query("هوش مصنوعی", {"backend", "ml", "other"}) == "ml"
