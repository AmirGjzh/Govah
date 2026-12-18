from govah.ie.claims import extract_claims_heuristic, extract_course


def test_extract_course_hashtag():
    text = "دانشکده مهندسی#کامپیوتر صادق علی‌اکبری درس ارائه شده: برنامه سازی پیشرفته استاد خوبه"
    course = extract_course(text)
    assert course is not None
    assert "برنامه" in course or "سازی" in course


def test_grading_and_negative():
    review = {
        "professor_name_matched": "کیوان ناوی",
        "source": "telegram",
        "message_id": 1,
        "text": "نمره دهی افتضاح بود و اعتراض قبول نمیکردن. تدریس هم خسته کننده بود. توصیه نمیکنم.",
    }
    claims = extract_claims_heuristic(review)
    aspects = {c.aspect for c in claims}
    assert "grading" in aspects or "recommendation" in aspects or "teaching_quality" in aspects
    assert any(c.polarity in {"negative", "mixed"} for c in claims)


def test_positive_teaching():
    review = {
        "professor_name_matched": "مجتبی وحیدی اصل",
        "source": "ostadio",
        "text": "نحوه تدریسشون عالی و فن بیان خوبی دارن. کلاس مفیدی بود.",
    }
    claims = extract_claims_heuristic(review)
    assert claims
    assert any(c.aspect == "teaching_quality" for c in claims)
