from govah.ie.skills import canonicalize_skill, extract_skills_from_job, role_bucket


def test_canonicalize_python_alias():
    assert canonicalize_skill("Python (پیشرفته)") == "python"
    assert canonicalize_skill("پایتون") == "python"


def test_extract_job_skills():
    job = {
        "id": 1,
        "title": "توسعه‌دهنده Backend",
        "skills": ["Python (پیشرفته)", "Docker (متوسط)", "Git (متوسط)"],
        "description_excerpt": "کار با PostgreSQL و Redis",
    }
    mentions = extract_skills_from_job(job)
    canons = {m.canonical for m in mentions}
    assert "python" in canons
    assert "docker" in canons
    assert "git" in canons


def test_role_bucket_backend():
    assert role_bucket("توسعه‌دهنده ارشد Back-End") == "backend"
    assert role_bucket("Frontend Developer") == "frontend"
