from govah.data.loaders import (
    load_combined_reviews,
    load_faculty_roster,
    load_jobs,
    load_professors,
    load_telegram_cs_reviews,
)


def test_load_professors():
    profs = load_professors()
    assert len(profs) >= 20
    assert any("ناوی" in p["professor_name"] for p in profs)


def test_load_telegram_optional():
    rows = load_telegram_cs_reviews()
    assert isinstance(rows, list)
    if rows:
        assert "professor_name_matched" in rows[0]
        assert rows[0].get("source") == "telegram"


def test_load_jobs_limit():
    jobs = load_jobs(limit=5)
    assert len(jobs) == 5
    assert "title" in jobs[0]


def test_load_faculty_roster():
    roster = load_faculty_roster()
    assert roster.get("faculty_count", 0) >= 30
    names = [f["name"] for f in roster.get("faculty") or []]
    assert any("ناوی" in n for n in names)


def test_combined_reviews_nonempty():
    rows = load_combined_reviews()
    assert len(rows) >= 150
    sources = {r.get("source") for r in rows}
    assert "ostadio" in sources
    assert "telegram" in sources
