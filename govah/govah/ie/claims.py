from __future__ import annotations

import os
import re
from collections import defaultdict
from typing import Iterable

from govah.ie.names import align_to_roster
from govah.ie.schema import AssessmentHints, ClaimConflict, ReviewClaim

# aspect cue → (aspect, default polarity hint)
ASPECT_CUES: list[tuple[re.Pattern, str, str | None]] = [
    (
        re.compile(
            r"(تدریس|نحوه\s*تدریس|فن\s*بیان|اسلاید|جزوه|مطلب\s*رو\s*خوب|"
            r"انتقال\s*مطلب|مفهومی|از\s*روی\s*پاور|تسلط|رو[یي]\s*مبحث|"
            r"کلاس\s*(?:خوب|بد|مفید|خشک)|شیوه\s*تدریس)"
        ),
        "teaching_quality",
        None,
    ),
    (
        re.compile(
            r"(نمره|نمره‌دهی|نمره\s*دهی|اعتراض|میانگین\s*نمره|بارم|نمره\s*من\s*به|"
            r"نمر[ه‌ه]\s*دهی|ارفاق|سخت\s*گیر\s*نمره|نمره\s*دهی|تصحیح)"
        ),
        "grading",
        None,
    ),
    (
        re.compile(
            r"(سخت|آسان|آسون|سنگین|سبک|دشواری|گنگ|سطح\s*بالا|سطح\s*پایین|"
            r"سخت\s*گیر|راحت|دشوار)"
        ),
        "difficulty",
        None,
    ),
    (
        re.compile(r"(حضور\s*غیاب|غیبت|تاخیر|حضور\s*و\s*غیاب|حساس\s*به\s*حضور)"),
        "attendance",
        None,
    ),
    (
        re.compile(
            r"(امتحان|میانترم|میان\s*ترم|پایانترم|پایان\s*ترم|کوئیز|کوییز|"
            r"نمونه\s*سوال|سوالات\s*امتحان)"
        ),
        "exams",
        None,
    ),
    (
        re.compile(
            r"(پروژه|تمرین|تکلیف|آزمایشگاه|کار\s*عملی|هوم‌?ورک|homework|تمرینات)"
        ),
        "projects",
        None,
    ),
    (
        re.compile(r"(منبع|کتاب|سیلابس|رفرنس|جزوه|اسلاید|پاورپوینت|ویدیو)"),
        "materials",
        None,
    ),
    (
        re.compile(
            r"(اخلاق|برخورد|رفتار|توهین|احترام|چاپلوس|مهربان|خوش\s*برخورد|"
            r"بد\s*اخلاق|شوخ\s*طبع|متکبر)"
        ),
        "behavior",
        None,
    ),
    (
        re.compile(
            r"(توصیه|پیشنهاد|بردارید|برندارید|پیشنهاد\s*میکنم|توصیه\s*میکنم|"
            r"توصیه\s*نمیکنم|پیشنهاد\s*نمیکنم)"
        ),
        "recommendation",
        None,
    ),
    (
        re.compile(
            r"(حجم|وقت|زمان\s*بر|کار\s*زیاد|workload|سنگینی\s*کار|بار\s*کاری|"
            r"وقت\s*زیاد|زمان\s*زیاد|وقت\s*میخواد)"
        ),
        "workload",
        None,
    ),
    (
        re.compile(
            r"(بارم\s*بندی|از\s*\d+\s*نمره|نمره\s*میان|نمره\s*پایان|"
            r"\d+\s*نمره\s*(میان|پایان|پروژه|تمرین|حضور)|"
            r"حذف[یي]|میانترم\s*حذف|وزن\s*(میان|پایان|پروژه))"
        ),
        "assessment_contract",
        None,
    ),
]

POS = re.compile(
    r"(عالی|خوب|عالی‌اند|پیشنهاد\s*میکنم|توصیه\s*میکنم|مسلط|روان|منظم|مهربان|"
    r"خوش\s*اخلاق|خوش\s*برخورد|مفید|قوی|بهترین|راضی|ارفاق|منصف|جذاب|"
    r"پیشنهاد\s*میش[هو]|بردارید|عالی\s*بود|خیلی\s*خوبه|درک\s*میکن)",
    re.I,
)
NEG = re.compile(
    r"(بد|افتضاح|ضعیف|خسته\s*کننده|خسته‌کننده|توصیه\s*نمیکنم|برندارید|بی\s*سواد|"
    r"بی‌سواد|توهین|سخت\s*گیر|نمره\s*پایین|افت\s*نمره|بدترین|کسل|بی\s*نظم|"
    r"تبعیض|گنگ|پیشنهاد\s*نمیکنم|افتضاحه|وحشتناک|فاجعه|تسلط\s*ندار)",
    re.I,
)

# Aspect-conditioned polarity cues (override generic when unambiguous)
ASPECT_POS: dict[str, re.Pattern] = {
    "difficulty": re.compile(r"(آسان|آسون|سبک|راحت|سطح\s*پایین)"),
    "workload": re.compile(r"(حجم\s*کم|سبک|وقت\s*نمیگیر|آسون\s*پیش)"),
    "grading": re.compile(r"(ارفاق|منصف|نمره\s*خوب|دست\s*باز|مهربون)"),
    "attendance": re.compile(r"(حساس\s*نیست|حضور\s*اجباری\s*نیست|غیبت\s*اشکال)"),
    "recommendation": re.compile(r"(توصیه\s*میکنم|پیشنهاد\s*میکنم|بردارید)"),
}
ASPECT_NEG: dict[str, re.Pattern] = {
    "difficulty": re.compile(r"(سخت|سنگین|دشوار|سطح\s*بالا|گنگ)"),
    "workload": re.compile(r"(حجم\s*بالا|کار\s*زیاد|زمان\s*بر|خیلی\s*سنگین|وقت\s*زیاد)"),
    "grading": re.compile(r"(سخت\s*گیر|نمره\s*پایین|ارفاق\s*ندار|افتضاح|اعتراض)"),
    "attendance": re.compile(r"(حساس|اجبار|غیبت.{0,12}نمره)"),
    "recommendation": re.compile(r"(توصیه\s*نمیکنم|پیشنهاد\s*نمیکنم|برندارید)"),
}

KNOWN_COURSES = re.compile(
    r"(نظریه\s*زبان[‌\s]*ها\s*و\s*ماشین[‌\s]*ها|برنامه[‌\s]*سازی\s*پیشرفته|"
    r"مدار\s*(?:های\s*)?منطقی|ریاضیات\s*گسسته|گسسته|"
    r"مبانی\s*کامپیوتر(?:\s*و\s*برنامه[‌\s]*سازی)?|ساختمان\s*(?:های\s*)?داده|"
    r"هوش\s*مصنوعی|الکترونیک\s*دیجیتال|پایگاه\s*(?:های\s*)?داده|"
    r"سیستم[‌\s]*عامل|شبکه[‌\s]*های\s*کامپیوتری|طراحی\s*الگوریتم|الگوریتم|"
    r"مهارت[‌\s]*های\s*نرم\s*شغلی|مدارهای\s*الکتریکی|"
    r"ریزپردازنده|مدارهای\s*واسط|بینایی\s*کامپیوتر|"
    r"کامپایلر|مهندسی\s*نرم[‌\s]*افزار|رایانش\s*ابری|"
    r"یادگیری\s*ماشین|پردازش\s*زبان|گرافیک\s*کامپیوتری|"
    r"امنیت\s*(?:شبکه|اطلاعات|نرم)|برنامه[‌\s]*نویسی\s*وب)",
    re.I,
)
COURSE_FROM_LESSON = re.compile(
    r"درس\s*(?:ارائه‌?\s*شده|ارائه\s*شده)?\s*[:：]?\s*#?([\w\u0600-\u06FF\s‌\-_]{2,40})",
    re.I,
)
HASHTAG = re.compile(r"#([\w\u0600-\u06FF‌\-_]{2,40})")
STOP_TAGS = {
    "مهندسی",
    "کامپیوتر",
    "برق",
    "دروس_عمومی",
    "درخواستی",
    "فیزیک",
    "حقوق",
}

_PERSIAN_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")


def _latin_digits(s: str | None) -> str | None:
    if s is None:
        return None
    return str(s).translate(_PERSIAN_DIGITS)


# Label-first only (avoids midterm digits being stolen by final reverse patterns)
MIDTERM_W = re.compile(
    r"(?:میان(?:\s*|‌)?ترم|میانترم).{0,40}?([0-9۰-۹٠-٩]+)\s*نمره",
    re.I,
)
FINAL_W = re.compile(
    r"(?:پایان(?:\s*|‌)?ترم|پایانترم|فینال).{0,40}?([0-9۰-۹٠-٩]+)\s*نمره",
    re.I,
)
PROJECT_W = re.compile(
    r"(?:پروژه).{0,30}?([0-9۰-۹٠-٩]+)\s*نمره",
    re.I,
)
PROJECT_HEAVY = re.compile(
    r"(پروژه.{0,30}(زیاد|سنگین|اصلی|بخش\s*زیاد|زمان\s*بر)|نمره\s*اصلی.{0,15}پروژه|"
    r"پروژه‌?\s*های\s*ترم\s*خیلی)",
    re.I,
)
ATT_MATTERS = re.compile(
    r"(حضور\s*(?:و\s*)?غیاب.{0,30}(حساس|نمره|اجبار)|غیبت.{0,20}نمره|"
    r"حساس\s*به\s*حضور)",
    re.I,
)
GENEROUS = re.compile(r"(ارفاق|نمره\s*خوب\s*میدن|دست\s*باز|مهربون\s*نمره)", re.I)
STRICT = re.compile(r"(سخت\s*گیر|نمره\s*پایین|ارفاق\s*ندار|سخت\s*نمره)", re.I)
HEAVY_WL = re.compile(
    r"(حجم\s*بالا|کار\s*زیاد|زمان\s*بر|خیلی\s*سنگین|وقت\s*زیاد\s*میخواد|workload\s*heavy)",
    re.I,
)
LIGHT_WL = re.compile(r"(حجم\s*کم|سبک|وقت\s*نمیگیر|آسون\s*پیش\s*میر)", re.I)

_OPPOSE = {
    ("positive", "negative"),
    ("negative", "positive"),
}
_SUPPORT = {
    ("positive", "positive"),
    ("negative", "negative"),
}


def extract_course(text: str) -> str | None:
    t = text or ""
    m = KNOWN_COURSES.search(t)
    if m:
        return re.sub(r"\s+", " ", m.group(0)).strip()[:60]
    m = COURSE_FROM_LESSON.search(t)
    if m:
        course = m.group(1).strip(" #‌-_")
        if course and course.lower() not in STOP_TAGS and len(course) >= 3:
            return course[:60]
    for m in HASHTAG.finditer(t):
        course = m.group(1).replace("_", " ").strip()
        if course.lower() in STOP_TAGS or len(course) < 3:
            continue
        if " " in course or len(course) >= 6:
            return course[:60]
    return None


def _polarity(span: str, aspect: str | None = None, hinted: str | None = None) -> str:
    if aspect and aspect in ASPECT_POS:
        ap = bool(ASPECT_POS[aspect].search(span))
        an = bool(ASPECT_NEG[aspect].search(span)) if aspect in ASPECT_NEG else False
        if ap and not an:
            return "positive"
        if an and not ap:
            return "negative"
        if ap and an:
            return "mixed"
    pos = bool(POS.search(span))
    neg = bool(NEG.search(span))
    if pos and neg:
        return "mixed"
    if pos:
        return "positive"
    if neg:
        return "negative"
    if hinted:
        return hinted
    return "neutral"


def _sentences(text: str) -> list[str]:
    parts = re.split(r"[.!?\n]|؟|۔", text or "")
    out: list[str] = []
    for p in parts:
        p = p.strip()
        if len(p) < 18:
            continue
        if len(p) > 220:
            chunks = re.split(r"(?:[.،؛]|\s{2,})", p)
            out.extend(c.strip() for c in chunks if len(c.strip()) >= 18)
        else:
            out.append(p)
    return out[:50]


def extract_assessment_hints(text: str) -> AssessmentHints:
    """Soft assessment-contract / workload cues from free text."""
    t = text or ""
    cues: list[str] = []
    mid = None
    fin = None
    m = MIDTERM_W.search(t)
    if m:
        mid = _latin_digits(m.group(1))
        if mid:
            cues.append(f"midterm≈{mid}")
    m = FINAL_W.search(t)
    if m:
        fin = _latin_digits(m.group(1))
        if fin:
            cues.append(f"final≈{fin}")
    m = PROJECT_W.search(t)
    proj_w = None
    if m:
        proj_w = _latin_digits(m.group(1))
        if proj_w:
            cues.append(f"project≈{proj_w}")

    project_heavy = True if PROJECT_HEAVY.search(t) else None
    if project_heavy:
        cues.append("project_heavy")
    if proj_w and int(proj_w) >= 8:
        project_heavy = True
        if "project_heavy" not in cues:
            cues.append("project_heavy")
    attendance_matters = True if ATT_MATTERS.search(t) else None
    if attendance_matters:
        cues.append("attendance_matters")

    curve = None
    if GENEROUS.search(t):
        curve = "generous"
        cues.append("generous")
    elif STRICT.search(t):
        curve = "strict"
        cues.append("strict")

    workload = None
    if HEAVY_WL.search(t):
        workload = "heavy"
        cues.append("workload_heavy")
    elif LIGHT_WL.search(t):
        workload = "light"
        cues.append("workload_light")
    elif project_heavy:
        workload = "heavy"

    return AssessmentHints(
        midterm_weight_hint=mid,
        final_weight_hint=fin,
        project_heavy=project_heavy,
        attendance_matters=attendance_matters,
        curve_or_generosity=curve,
        workload_level=workload,
        raw_cues=cues[:12],
    )


def merge_assessment_hints(hints: list[AssessmentHints]) -> AssessmentHints | None:
    if not hints:
        return None
    cues: list[str] = []
    mid = fin = curve = workload = None
    project_heavy = attendance_matters = None
    for h in hints:
        cues.extend(h.raw_cues)
        mid = mid or h.midterm_weight_hint
        fin = fin or h.final_weight_hint
        if h.project_heavy:
            project_heavy = True
        if h.attendance_matters:
            attendance_matters = True
        if h.curve_or_generosity:
            curve = h.curve_or_generosity if curve in (None, h.curve_or_generosity) else "mixed"
        if h.workload_level:
            if workload is None:
                workload = h.workload_level
            elif workload != h.workload_level:
                workload = "mixed"
    seen = []
    for c in cues:
        if c not in seen:
            seen.append(c)
    if not seen and mid is None and fin is None:
        return None
    return AssessmentHints(
        midterm_weight_hint=mid,
        final_weight_hint=fin,
        project_heavy=project_heavy,
        attendance_matters=attendance_matters,
        curve_or_generosity=curve if curve != "mixed" else "unknown",
        workload_level=workload if workload != "mixed" else "unknown",
        raw_cues=seen[:20],
    )


def _confidence(aspect: str, polarity: str, source: str, rating: float | None) -> float:
    base = 0.74 if aspect != "other" else 0.55
    if polarity in {"positive", "negative"}:
        base += 0.04
    if aspect in {"assessment_contract", "recommendation", "grading"}:
        base += 0.03
    if source == "ostadio":
        base += 0.02
    if rating is not None:
        # extreme ratings slightly boost confidence of polarity direction
        if rating <= 2.0 or rating >= 4.5:
            base += 0.03
    return round(min(0.92, base), 3)


def _clean_course(course: str | None) -> str | None:
    if not course:
        return None
    c = str(course).strip()
    if c.startswith("درس:"):
        c = c.replace("درس:", "", 1).strip()
    # Ostadio often appends "• نمره: 12.5"
    c = re.split(r"\s*[•·|]\s*نمره", c)[0].strip()
    c = re.sub(r"\s*نمره\s*[:：]?\s*\d+(?:[./]\d+)?\s*$", "", c).strip()
    return c[:60] if c else None


def extract_claims_heuristic(review: dict) -> list[ReviewClaim]:
    text = review.get("text") or ""
    raw_prof = review.get("professor_name_matched") or review.get("professor_name") or "UNKNOWN"
    professor = align_to_roster(raw_prof) or raw_prof
    source = review.get("source") or "unknown"
    review_id = str(review.get("message_id") or review.get("professor_id") or "")
    course = _clean_course(review.get("course_info")) or extract_course(text)
    rating = review.get("rating")
    try:
        rating_f = float(rating) if rating is not None else None
    except (TypeError, ValueError):
        rating_f = None

    claims: list[ReviewClaim] = []
    seen: set[tuple[str, str]] = set()
    for sent in _sentences(text):
        matched_aspects = []
        for cre, aspect, hint in ASPECT_CUES:
            if cre.search(sent):
                matched_aspects.append((aspect, hint))
        for aspect, hint in matched_aspects[:4]:
            key = (aspect, sent[:80])
            if key in seen:
                continue
            seen.add(key)
            pol = _polarity(sent, aspect=aspect, hinted=hint)
            claims.append(
                ReviewClaim(
                    professor=professor,
                    course=course,
                    aspect=aspect,  # type: ignore[arg-type]
                    polarity=pol,  # type: ignore[arg-type]
                    evidence_span=sent[:280],
                    confidence=_confidence(aspect, pol, source, rating_f),
                    source=source,
                    review_id=review_id or None,
                    method="heuristic",
                )
            )
    if not claims and len(text) >= 40:
        pol = _polarity(text[:300])
        # soft rating-informed polarity when no cue matched
        if pol == "neutral" and rating_f is not None:
            if rating_f <= 2.0:
                pol = "negative"
            elif rating_f >= 4.0:
                pol = "positive"
        claims.append(
            ReviewClaim(
                professor=professor,
                course=course,
                aspect="other",
                polarity=pol,  # type: ignore[arg-type]
                evidence_span=text[:280],
                confidence=_confidence("other", pol, source, rating_f),
                source=source,
                review_id=review_id or None,
                method="heuristic",
            )
        )
    return claims


def detect_claim_conflicts(
    claims: list[ReviewClaim],
    *,
    max_pairs_per_aspect: int = 8,
) -> list[ClaimConflict]:
    """Find support/contradict pairs for same professor + aspect."""
    by_key: dict[tuple[str, str], list[ReviewClaim]] = defaultdict(list)
    for c in claims:
        if c.polarity == "neutral" or c.aspect == "other":
            continue
        by_key[(c.professor, c.aspect)].append(c)

    out: list[ClaimConflict] = []
    for (prof, aspect), group in by_key.items():
        if len(group) < 2:
            continue
        pairs = 0
        for i in range(len(group)):
            for j in range(i + 1, len(group)):
                a, b = group[i], group[j]
                if a.evidence_span[:60] == b.evidence_span[:60]:
                    continue
                rel = None
                if (a.polarity, b.polarity) in _OPPOSE:
                    rel = "contradict"
                elif (a.polarity, b.polarity) in _SUPPORT:
                    if (a.review_id or a.source) == (b.review_id or b.source):
                        continue
                    rel = "support"
                if not rel:
                    continue
                # prefer cross-source conflicts (more informative noise signal)
                note = (
                    f"{a.polarity} vs {b.polarity} on {aspect}"
                    if rel == "contradict"
                    else f"agree {a.polarity} on {aspect}"
                )
                if a.source != b.source:
                    note += f" [{a.source}|{b.source}]"
                out.append(
                    ClaimConflict(
                        professor=prof,
                        aspect=aspect,  # type: ignore[arg-type]
                        relation=rel,  # type: ignore[arg-type]
                        claim_a=a,
                        claim_b=b,
                        note=note,
                    )
                )
                pairs += 1
                if pairs >= max_pairs_per_aspect:
                    break
            if pairs >= max_pairs_per_aspect:
                break
    return out


def extract_claims_llm(review: dict) -> list[ReviewClaim] | None:
    """
    Optional OpenAI-compatible extraction — NEVER used unless:
      - use_llm=True is passed AND
      - GOVAH_LLM_API_KEY / OPENAI_API_KEY is set AND openai package exists.
    Default offline path never reaches here.
    """
    api_key = os.environ.get("GOVAH_LLM_API_KEY") or os.environ.get("OPENAI_API_KEY")
    if not api_key:
        return None
    try:
        from openai import OpenAI  # type: ignore
    except Exception:
        return None

    base = os.environ.get("GOVAH_LLM_BASE_URL")
    model = os.environ.get("GOVAH_LLM_MODEL", "gpt-4o-mini")
    client = OpenAI(api_key=api_key, base_url=base) if base else OpenAI(api_key=api_key)
    text = (review.get("text") or "")[:1500]
    professor = review.get("professor_name_matched") or review.get("professor_name")
    prompt = (
        "Extract JSON list of claims from this Persian student review. "
        "Each item: aspect (teaching_quality|grading|workload|attendance|exams|projects|"
        "materials|behavior|difficulty|recommendation|assessment_contract|other), polarity "
        "(positive|negative|neutral|mixed), evidence_span, course (or null).\n"
        f"Professor: {professor}\nReview:\n{text}"
    )
    try:
        resp = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0,
        )
        content = resp.choices[0].message.content or "[]"
        m = re.search(r"\[.*\]", content, re.S)
        if not m:
            return None
        import json

        raw = json.loads(m.group(0))
        out: list[ReviewClaim] = []
        for item in raw:
            out.append(
                ReviewClaim(
                    professor=align_to_roster(professor) or professor or "UNKNOWN",
                    course=item.get("course"),
                    aspect=item.get("aspect", "other"),
                    polarity=item.get("polarity", "neutral"),
                    evidence_span=str(item.get("evidence_span", ""))[:280],
                    confidence=0.85,
                    source=review.get("source") or "unknown",
                    review_id=str(review.get("message_id") or review.get("professor_id") or "")
                    or None,
                    method="llm",
                )
            )
        return out
    except Exception:
        return None


def extract_claims_ml(
    review: dict,
    *,
    enrich_with_cues: bool = True,
) -> list[ReviewClaim] | None:
    """Sentence-level aspect/polarity IE via trained TF-IDF + LinearSVC (local).

    ``enrich_with_cues=False`` gives the pure classifier prediction, which is
    what evaluation reports should use when comparing model variants. The
    production pipeline keeps the recall-friendly cue enrichment enabled.
    """
    try:
        from govah.ie.models.review_clf import get_cached_review_ie_model
    except Exception:
        return None
    model = get_cached_review_ie_model()
    if model is None:
        return None

    text = review.get("text") or ""
    raw_prof = review.get("professor_name_matched") or review.get("professor_name") or "UNKNOWN"
    professor = align_to_roster(raw_prof) or raw_prof
    source = review.get("source") or "unknown"
    review_id = str(review.get("message_id") or review.get("professor_id") or "")
    course = _clean_course(review.get("course_info")) or extract_course(text)
    rating = review.get("rating")
    try:
        rating_f = float(rating) if rating is not None else None
    except (TypeError, ValueError):
        rating_f = None

    sents = _sentences(text)
    if not sents and len(text.strip()) >= 20:
        sents = [text.strip()[:280]]
    if not sents:
        return []

    preds = model.predict_sentences(sents)
    claims: list[ReviewClaim] = []
    seen: set[tuple[str, str]] = set()
    for pred in preds:
        aspects = [a for a in pred.aspects if a]
        # Weak cue enrichment: if ML under-fires, add heuristic aspect hits
        # for the same evidence span (polarity still comes from the classifier).
        if enrich_with_cues:
            cue_aspects: list[str] = []
            for cre, aspect, _hint in ASPECT_CUES:
                if cre.search(pred.text) and aspect not in cue_aspects:
                    cue_aspects.append(aspect)
            for a in cue_aspects:
                if a not in aspects:
                    aspects.append(a)
        aspects = [a for a in aspects if a != "other"] or aspects or ["other"]
        if not aspects:
            aspects = ["other"]
        for aspect in aspects[:4]:
            key = (aspect, pred.text[:80])
            if key in seen:
                continue
            seen.add(key)
            pol = pred.polarity if pred.polarity in {"positive", "negative", "neutral", "mixed"} else "neutral"
            # soft rating nudge only for other/neutral
            if pol == "neutral" and aspect == "other" and rating_f is not None:
                if rating_f <= 2.0:
                    pol = "negative"
                elif rating_f >= 4.0:
                    pol = "positive"
            conf = float(pred.confidence)
            if source == "ostadio":
                conf = min(0.95, conf + 0.02)
            claims.append(
                ReviewClaim(
                    professor=professor,
                    course=course,
                    aspect=aspect,  # type: ignore[arg-type]
                    polarity=pol,  # type: ignore[arg-type]
                    evidence_span=pred.text[:280],
                    confidence=round(conf, 3),
                    source=source,
                    review_id=review_id or None,
                    method="ml_tfidf",
                )
            )
    return claims


def extract_claims(
    review: dict,
    use_llm: bool = False,
    prefer_ml: bool = True,
    enrich_with_cues: bool = True,
) -> list[ReviewClaim]:
    """Default offline path: trained ML IE if model artifacts exist, else heuristics."""
    if use_llm:
        llm = extract_claims_llm(review)
        if llm:
            return llm
    if prefer_ml:
        ml = extract_claims_ml(review, enrich_with_cues=enrich_with_cues)
        if ml is not None:
            return ml
    return extract_claims_heuristic(review)


def extract_all_claims(
    reviews: Iterable[dict],
    use_llm: bool = False,
    prefer_ml: bool = True,
    enrich_with_cues: bool = True,
) -> list[ReviewClaim]:
    out: list[ReviewClaim] = []
    for r in reviews:
        out.extend(
            extract_claims(
                r,
                use_llm=use_llm,
                prefer_ml=prefer_ml,
                enrich_with_cues=enrich_with_cues,
            )
        )
    return out
