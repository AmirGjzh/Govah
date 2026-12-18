#!/usr/bin/env python3
"""Filter asatidebeheshti Telegram posts for CS professor reviews (loose Persian names)."""

from __future__ import annotations

import json
import re
import time
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA_ROOT = ROOT.parent
POSTS_PATH = ROOT / "asatidebeheshti_posts.jsonl"
PROFESSORS_PATH = DATA_ROOT / "ostadio" / "professors.json"
FACULTY_OFFICIAL_PATH = DATA_ROOT / "faculty_official.json"
OUT_REVIEWS = ROOT / "cs_professor_reviews.jsonl"
OUT_SUMMARY = ROOT / "cs_professor_reviews_summary.json"
OUT_README = ROOT / "README_cs_reviews.md"
COMBINED_DIR = DATA_ROOT / "combined_reviews"

# Extra hand aliases / typos beyond auto token subsequences.
EXTRA_ALIASES: dict[str, list[tuple[str, float, str]]] = {
    "آرمین سلیمی بدر": [
        ("آرمین سلیمی بدر", 0.97, "full"),
        ("آرمين سليمي بدر", 0.97, "typo"),
        ("ارمین سلیمی بدر", 0.95, "typo"),
        ("آرمین سلیمی", 0.9, "first_family"),
        ("ارمین سلیمی", 0.88, "typo"),
        ("سلیمی بدر", 0.92, "compound_last"),
    ],
    "آرمين سليمي بدر": [
        ("آرمین سلیمی بدر", 0.97, "full"),
        ("ارمین سلیمی بدر", 0.95, "typo"),
        ("آرمین سلیمی", 0.9, "first_family"),
        ("ارمین سلیمی", 0.88, "typo"),
        ("سلیمی بدر", 0.92, "compound_last"),
    ],
    "مجتبی وحیدی اصل": [
        ("مجتبی وحیدی اصل", 0.98, "full"),
        ("مجتبی وحیدی", 0.94, "first_family"),
        ("وحیدی اصل", 0.92, "compound_last"),
    ],
    "محمود نشاطی": [
        ("محمود نشاطی", 0.97, "full"),
    ],
    "کیوان ناوی": [
        ("کیوان ناوی", 0.98, "full"),
    ],
    "اسلام ناظمی": [
        ("اسلام ناظمی", 0.97, "full"),
    ],
    "حمیدرضا مهدیانی": [
        ("حمیدرضا مهدیانی", 0.98, "full"),
        ("حمید رضا مهدیانی", 0.96, "typo"),
        ("مهدیانی", 0.9, "lastname"),
    ],
    "حامد ملک": [
        ("حامد ملک", 0.97, "full"),
    ],
    "رامک قوامی زاده میبدی": [
        ("رامک قوامی زاده میبدی", 0.98, "full"),
        ("رامک قوامی زاده", 0.96, "partial"),
        ("قوامی زاده میبدی", 0.94, "compound_last"),
        ("قوامی زاده", 0.93, "compound_last"),
        ("رامک قوامی", 0.92, "first_family"),
        ("قوامی زاده", 0.93, "compound_last"),
    ],
    "منا قاسمیان": [
        ("منا قاسمیان", 0.97, "full"),
    ],
    "صادق علی اکبری": [
        ("صادق علی اکبری", 0.98, "full"),
        ("صادق علیاکبری", 0.96, "typo"),
        ("علی اکبری", 0.86, "lastname_cs"),
    ],
    "سید حسین عطارزاده نیاکی": [
        ("سید حسین عطارزاده نیاکی", 0.98, "full"),
        ("سیدحسین عطارزاده نیاکی", 0.97, "typo"),
        ("حسین عطارزاده نیاکی", 0.95, "partial"),
        ("عطارزاده نیاکی", 0.94, "compound_last"),
        ("عطارزاده", 0.91, "lastname"),
        ("عطار زاده", 0.9, "typo"),
    ],
    "منیره عبدوس": [
        ("منیره عبدوس", 0.97, "full"),
        ("عبدوس", 0.9, "lastname"),
    ],
    "مقصود عباسپور": [
        ("مقصود عباسپور", 0.98, "full"),
        ("مقصود عباس پور", 0.97, "typo"),
        ("عباسپور", 0.84, "lastname_cs_strict"),
    ],
    "هادی طباطبایی ملاذی": [
        ("هادی طباطبایی ملاذی", 0.98, "full"),
        ("طباطبایی ملاذی", 0.94, "compound_last"),
        ("طباطبائی ملاذی", 0.93, "typo"),
        ("ملاذی", 0.91, "lastname"),
    ],
    "علیرضا طالب پور": [
        ("علیرضا طالب پور", 0.98, "full"),
        ("علیرضا طالبپور", 0.96, "typo"),
        ("طالب پور", 0.92, "compound_last"),
        ("طالبپور", 0.92, "compound_last"),
    ],
    "فرشاد صفایی سمنانی": [
        ("فرشاد صفایی سمنانی", 0.98, "full"),
        ("صفایی سمنانی", 0.94, "compound_last"),
        ("صفائی سمنانی", 0.93, "typo"),
        ("فرشاد صفایی", 0.92, "first_family"),
    ],
    "حمیده صبوری قمی": [
        ("حمیده صبوری قمی", 0.98, "full"),
        ("حمیده صبوری", 0.94, "first_family"),
        ("صبوری قمی", 0.93, "compound_last"),
        # NEVER bare صبوری — collides with امیرعباس صبوری دودران / adjective
    ],
    "فریدون شمس علیئی": [
        ("فریدون شمس علیئی", 0.98, "full"),
        ("فریدون شمس", 0.92, "first_family"),
        ("شمس علیئی", 0.92, "compound_last"),
    ],
    "مهرنوش شمس فرد": [
        ("مهرنوش شمس فرد", 0.98, "full"),
        ("مهرنوش شمسفرد", 0.96, "typo"),
        ("شمس فرد", 0.91, "compound_last"),
        ("مهرنوش شمس", 0.9, "first_family"),
    ],
    "یاسر شکفته": [
        ("یاسر شکفته", 0.97, "full"),
        ("شکفته", 0.9, "lastname"),
    ],
    "علیرضا شاملی سندی": [
        ("علیرضا شاملی سندی", 0.98, "full"),
        ("شاملی سندی", 0.94, "compound_last"),
        ("علیرضا شاملی", 0.92, "first_family"),
    ],
    "علی ذاکرالحسینی": [
        ("علی ذاکرالحسینی", 0.98, "full"),
        ("ذاکرالحسینی", 0.94, "lastname"),
        ("ذاکر الحسینی", 0.94, "typo"),
    ],
    "حسن حقیقی": [
        ("حسن حقیقی", 0.97, "full"),
    ],
    "علی جهانیان": [
        ("علی جهانیان", 0.97, "full"),
        ("جهانیان", 0.9, "lastname"),
    ],
    "قاسم جابری پور": [
        ("قاسم جابری پور", 0.98, "full"),
        ("جابری پور", 0.93, "compound_last"),
        ("جابریپور", 0.93, "typo"),
        ("قاسم جابری", 0.92, "first_family"),
    ],
    "احمدعلی آبین": [
        ("احمدعلی آبین", 0.98, "full"),
        ("احمد علی آبین", 0.96, "typo"),
        ("احمدعلی ابین", 0.95, "typo"),
        ("احمد علی ابین", 0.95, "typo"),
        # bare آبین/ابین excluded (substring of «گاها بین» after de-spacing)
    ],
    "محسن ابراهیمی مقدم": [
        ("محسن ابراهیمی مقدم", 0.98, "full"),
        ("ابراهیمی مقدم", 0.94, "compound_last"),
        ("محسن ابراهیمی", 0.92, "first_family"),
        # NEVER bare مقدم — collides with مقدماتی
    ],
    # --- NEW faculty (official CS list, not previously in ostadio 27) ---
    "عبدالمعین اسقائی": [
        ("عبدالمعین اسقائی", 0.98, "full"),
        ("عبدالمعین اسقایی", 0.96, "typo"),
        ("عبد المعین اسقائی", 0.95, "typo"),
        ("اسقائی", 0.9, "lastname"),
        ("اسقایی", 0.88, "typo"),
    ],
    "الهام چشمی خانی خانقاه": [
        ("الهام چشمی خانی خانقاه", 0.98, "full"),
        ("الهام چشمی خانی", 0.96, "partial"),
        ("چشمی خانی خانقاه", 0.95, "compound_last"),
        ("چشمی خانی", 0.93, "compound_last"),
        ("الهام چشمی", 0.92, "first_family"),
        ("چشمیخانی", 0.92, "typo"),
        # NEVER bare خانقاه — collides with محسن محمدی خانقاهی
    ],
    "سید محمد حسینی": [
        ("سید محمد حسینی", 0.97, "full"),
        ("سیدمحمد حسینی", 0.97, "typo"),
        ("سید محمدحسینی", 0.95, "typo"),
        # «محمد حسینی» alone too common — require CS via lastname_cs if used
        ("محمد حسینی", 0.84, "lastname_cs"),
    ],
    "دارا رحمتی": [
        ("دارا رحمتی", 0.98, "full"),
        ("دارا رحمتي", 0.96, "typo"),
        ("رحمتی", 0.86, "lastname_cs"),
    ],
    "محبوبه ریاحی مدوار": [
        ("محبوبه ریاحی مدوار", 0.98, "full"),
        ("ریاحی مدوار", 0.95, "compound_last"),
        ("محبوبه ریاحی", 0.93, "first_family"),
        ("ریاحی", 0.86, "lastname_cs"),
    ],
    "راضیه سالاری فرد": [
        ("راضیه سالاری فرد", 0.98, "full"),
        ("راضیه سالاری‌فرد", 0.98, "full"),
        ("راضیه سالاریفرد", 0.96, "typo"),
        ("سالاری فرد", 0.94, "compound_last"),
        ("سالاریفرد", 0.93, "typo"),
        ("راضیه سالاری", 0.92, "first_family"),
        ("سالاری", 0.86, "lastname_cs"),
    ],
    "محبوبه صمدی": [
        ("محبوبه صمدی", 0.98, "full"),
        ("صمدی", 0.86, "lastname_cs"),
    ],
    "مهران علیدوست نیا": [
        ("مهران علیدوست نیا", 0.98, "full"),
        ("مهران علی دوست نیا", 0.96, "typo"),
        ("علیدوست نیا", 0.95, "compound_last"),
        ("علی دوست نیا", 0.94, "typo"),
        ("مهران علیدوست", 0.93, "first_family"),
        ("علیدوست", 0.9, "lastname"),
    ],
    "مائده مشرف دهکردی": [
        ("مائده مشرف دهکردی", 0.98, "full"),
        ("مایده مشرف دهکردی", 0.96, "typo"),
        ("مشرف دهکردی", 0.95, "compound_last"),
        ("مائده مشرف", 0.93, "first_family"),
        # NEVER bare مشرف — collides with مریم مشرف الملک
        # NEVER bare دهکردی — common geographic surname
    ],
}

# Last tokens that are distinctive enough among the 27 to match alone
# (still prefer CS context when kind=lastname_cs).
DISTINCTIVE_LAST: dict[str, tuple[float, str]] = {
    "وحیدی": (0.84, "lastname_cs"),
    "نشاطی": (0.86, "lastname_cs"),
    "ناوی": (0.84, "lastname_cs"),
    "ناظمی": (0.84, "lastname_cs"),
    "مهدیانی": (0.9, "lastname"),
    "قوامی": (0.86, "lastname_cs"),
    "قاسمیان": (0.84, "lastname_cs"),
    "عطارزاده": (0.91, "lastname"),
    "عبدوس": (0.9, "lastname"),
    "ملاذی": (0.91, "lastname"),
    "سمنانی": (0.88, "lastname"),
    "شکفته": (0.9, "lastname"),
    "شاملی": (0.84, "lastname_cs"),
    "ذاکرالحسینی": (0.94, "lastname"),
    "جهانیان": (0.9, "lastname"),
    "جابری": (0.84, "lastname_cs"),
    "اسقائی": (0.9, "lastname"),
    "اسقایی": (0.88, "lastname"),
    "علیدوست": (0.9, "lastname"),
    "سالاری": (0.86, "lastname_cs"),
    "ریاحی": (0.86, "lastname_cs"),
    # آبین/بدر/خانقاه/مشرف/دهکردی/صمدی/رحمتی/حسینی excluded or CS-gated via aliases
}

# Ambiguous last tokens: never auto-add alone
BLOCKED_BARE = {
    "اصل",
    "ملک",
    "پور",
    "زاده",
    "فرد",
    "قمی",
    "سندی",
    "مقدم",
    "شمس",
    "علی",
    "حسین",
    "سید",
    "بدر",  # substring of بدرخشی etc.
    "ابین",  # substring of "گاها بین" when spaces removed
    "آبین",
    "اکبری",  # too common outside roster without صادق
    "حقیقی",  # keep only with حسن
    "عباسپور",  # campus
    "صبوری",  # other professor + adjective
    "صفایی",  # keep first_family / compound
    "خانقاه",  # collides with خانقاهی
    "مشرف",  # collides with مریم مشرف الملک
    "دهکردی",  # common geographic surname
    "صمدی",  # need محبوبه or CS context via alias
    "رحمتی",  # common; use lastname_cs alias
    "حسینی",  # extremely common
    "نیا",  # too short / common suffix
}

# Tokens that must not form weak auto spans (titles / very common)
GENERIC_TOKENS = {
    "سید",
    "آقا",
    "دکتر",
    "استاد",
    "علی",
    "حسین",
    "محمد",
    "پور",
    "زاده",
}

CS_CONTEXT = re.compile(
    r"(علوم\s*کامپیوتر|مهندسی\s*و\s*علوم\s*کامپیوتر|مهندسی\s*کامپیوتر|"
    r"#\s*کامپیوتر|دانشکده\s*برق\s*و\s*کامپیوتر|مهندسی‌?\s*#\s*کامپیوتر|"
    r"کامیپوتر)",  # common typo in channel
    re.IGNORECASE,
)

REVIEW_HINTS = re.compile(
    r"(استاد|درس|نمره|کلاس|امتحان|حضور|غیبت|جزوه|تمرین|توصیه|"
    r"میانترم|میان\s*ترم|پایانترم|پایان\s*ترم|نمره\s*من\s*به|تدریس|"
    r"سیلابس|اسلاید|انتخاب\s*واحد|برنامه\s*سازی|نظریه\s*زبان|"
    r"شیوه\s*تدریس|بارم|کوئیز|کوییز|پروژه)",
    re.IGNORECASE,
)

AD_HINTS = re.compile(
    r"(ثبت[\s‌-]*نام|دوره[‌\s]*(آنلاین|جامع|آموزشی)|grehouse|تافل|آیلتس|"
    r"کد\s*تخفیف|ظرفیت\s*باقی|اقساط)",
    re.IGNORECASE,
)

REQUEST_ONLY = re.compile(r"#درخواستی")


def normalize(text: str) -> str:
    if not text:
        return ""
    t = text
    repl = {
        "ي": "ی",
        "ك": "ک",
        "ة": "ه",
        "أ": "ا",
        "إ": "ا",
        "آ": "ا",
        "ؤ": "و",
        "ئ": "ی",
        "‌": " ",
        "ـ": "",
        "ٔ": "",
        "ٕ": "",
        "ً": "",
        "ٌ": "",
        "ٍ": "",
        "َ": "",
        "ُ": "",
        "ِ": "",
        "ّ": "",
        "ْ": "",
    }
    for a, b in repl.items():
        t = t.replace(a, b)
    t = re.sub(r"[^\w\s]", " ", t, flags=re.UNICODE)
    t = re.sub(r"\s+", " ", t).strip().lower()
    return t


def compact(text: str) -> str:
    """Space / ZWNJ insensitive form."""
    return re.sub(r"\s+", "", normalize(text))


def contains_phrase(haystack: str, phrase: str, hay_compact: str | None = None) -> bool:
    """Match spaced phrase, sticky boundary, or fully glued compact form."""
    if not phrase:
        return False
    padded = f" {haystack} "
    if f" {phrase} " in padded:
        return True

    tokens = phrase.split()
    multi = len(tokens) >= 2
    pc = compact(phrase)

    # Sticky / list-paste: multi-token phrase may be glued to neighbors
    # (دهکردیحسن حقیقیاینستاگرام، مهدیانیمدار). Single-token sticky only if long.
    if multi and phrase in haystack and len(pc) >= 7:
        return True
    if (not multi) and len(pc) >= 5:
        idx = 0
        while True:
            i = haystack.find(phrase, idx)
            if i < 0:
                break
            before_ok = i == 0 or haystack[i - 1] == " "
            after_i = i + len(phrase)
            glued_after = after_i < len(haystack) and haystack[after_i] != " "
            if before_ok and glued_after:
                return True
            idx = i + 1

    # compact / glued-within-name (رامکقوامی، مجتبیوحیدی).
    # len>=9 avoids «صادقعلی» inside «محمدصادقعلیزاده».
    if multi and len(pc) >= 9:
        hc = hay_compact if hay_compact is not None else compact(haystack)
        if pc in hc:
            return True
    return False


def is_abbaspour_campus(norm: str, raw: str) -> bool:
    compact_raw = raw.replace("\u200c", "").replace(" ", "")
    if "عباسپوری" in compact_raw:
        return True
    if re.search(r"(پردیس|توی|تو|از|میان|محل|سایت).{0,12}عباس\s*پور", norm):
        return True
    if re.search(r"عباس\s*پور.{0,12}(میان|ارائه|پردیس|و\s+شنبه|و\s+چهارشنبه)", norm):
        return True
    if "پردیس" in norm and ("عباس پور" in norm or "عباسپور" in compact_raw.lower()):
        return True
    if re.search(r"عباس\s*پور\s*(و|استاد|دانشگاه|چهارشنبه|شنبه)", norm):
        return True
    if "بهشتی و" in norm and "عباس پور" in norm:
        return True
    if "کانال" in norm and "عباس پور" in norm and "مقصود" not in norm:
        return True
    # schedule posts naming campus عباسپور without مقصود
    if "عباس پور" in norm and "مقصود" not in norm and re.search(
        r"(لینک\s*گروه|ویژه\s*عباس|و\s+\d+|ساعت)", norm
    ):
        return True
    return False


def looks_like_review(text: str, *, strong_name_hit: bool = False) -> bool:
    if not text or len(text) < 25:
        return False
    if text.startswith("❗️کانال") or text.startswith("🖥 نسخه"):
        return False
    # Directory / request posts naming a CS professor are useful soft evidence
    if REQUEST_ONLY.search(text):
        if strong_name_hit and CS_CONTEXT.search(text):
            return True
        if len(text) < 200:
            return False
    if AD_HINTS.search(text) and not CS_CONTEXT.search(text) and "نمره من به" not in text:
        return False
    if "نمره من به" in text:
        return True
    if CS_CONTEXT.search(text) and REVIEW_HINTS.search(text) and len(text) >= 80:
        return True
    if strong_name_hit and CS_CONTEXT.search(text) and len(text) >= 40:
        return True
    if REVIEW_HINTS.search(text) and len(text) >= 100 and "استاد" in text:
        if AD_HINTS.search(text) and text.count("دوره") >= 2:
            return False
        return True
    return False


def _weak_span(span: list[str]) -> bool:
    """Reject auto spans that are only titles/common first names."""
    if not span:
        return True
    if all(t in GENERIC_TOKENS for t in span):
        return True
    if len(span) == 2 and (
        span[0] in GENERIC_TOKENS
        or span[1] in GENERIC_TOKENS
        or span[1] in {"حسین", "علی", "محمد", "اکبری"}
    ):
        # «صادق علی» / «سید حسین» / «علی اکبری» are too common alone
        return True
    # first_last with generic last like پور
    if span[-1] in {"پور", "زاده", "فرد", "اصل"}:
        return True
    return False


# Ambiguous multi-token phrases that need CS faculty context
CS_REQUIRED_PHRASES = {
    "علی اکبری",
    "علیاکبری",
}


def _token_subsequence_variants(name: str) -> list[tuple[str, float, str]]:
    """Generate first+last, first+middle, consecutive spans from official name."""
    toks = [t for t in normalize(name).split() if t]
    if not toks:
        return []
    out: list[tuple[str, float, str]] = []
    n = len(toks)
    # full
    out.append((" ".join(toks), 0.97, "full"))
    # all consecutive spans length >= 2
    for i in range(n):
        for j in range(i + 2, n + 1):
            span = toks[i:j]
            if span == toks:
                continue
            joined = " ".join(span)
            if joined in CS_REQUIRED_PHRASES or compact(joined) in CS_REQUIRED_PHRASES:
                out.append((joined, 0.86, "lastname_cs"))
                continue
            if _weak_span(span):
                continue
            conf = 0.93 if j - i >= 3 else 0.9
            kind = "partial" if i == 0 else "compound_last"
            out.append((joined, conf, kind))
    # first + last (skip middle) — only if both ends are informative
    if n >= 3 and not _weak_span([toks[0], toks[-1]]) and toks[0] not in GENERIC_TOKENS:
        out.append((f"{toks[0]} {toks[-1]}", 0.88, "first_last"))
    # distinctive last alone
    last = toks[-1]
    if last in DISTINCTIVE_LAST and last not in BLOCKED_BARE and len(last) >= 4:
        conf, kind = DISTINCTIVE_LAST[last]
        out.append((last, conf, kind))
    # mid-name distinctive tokens (قوامی)
    for t in toks[:-1]:
        if t in DISTINCTIVE_LAST and t not in BLOCKED_BARE and len(t) >= 4:
            conf, kind = DISTINCTIVE_LAST[t]
            out.append((t, conf - 0.02, kind))
    return out


def build_catalog(official_names: list[str]) -> list[dict]:
    catalog = []
    for name in official_names:
        phrases: list[tuple[str, float, str]] = []
        phrases.extend(_token_subsequence_variants(name))
        phrases.extend(EXTRA_ALIASES.get(name, []))
        best_by_compact: dict[str, tuple[str, float, str]] = {}
        for phrase, conf, kind in phrases:
            n = normalize(phrase)
            c = compact(phrase)
            if len(c) < 3:
                continue
            if " " not in n and n in BLOCKED_BARE:
                continue
            prev = best_by_compact.get(c)
            if prev is None or conf > prev[1]:
                best_by_compact[c] = (n, conf, kind)
        normed = sorted(best_by_compact.values(), key=lambda x: (-len(compact(x[0])), -x[1]))
        catalog.append({"name": name, "variants": normed})
    return catalog


# Names that collide with same-named faculty in other SBU colleges
CS_ONLY_NAMES = {
    "سید محمد حسینی",  # الهیات also has سیدمحمد حسینی (تفسیر قرآن)
}

NON_CS_FACULTY_HINTS = re.compile(
    r"(الهیات|دروس\s*عمومی|#دروس_عمومی|تفسیر\s*قرآن|ادبیات\s*فارسی|#ادبیات)",
    re.IGNORECASE,
)


def match_professors(text: str, catalog: list[dict]) -> list[tuple[str, float, str]]:
    """Return all professors matched in text (can be multi)."""
    norm = normalize(text)
    hay_compact = compact(text)
    head = norm[:320]
    head_compact = compact(head)
    cs = bool(CS_CONTEXT.search(text))
    non_cs_faculty = bool(NON_CS_FACULTY_HINTS.search(text))
    campus = is_abbaspour_campus(norm, text)
    hits: list[tuple[str, float, str]] = []

    for entry in catalog:
        if entry["name"] in CS_ONLY_NAMES and (not cs or non_cs_faculty):
            continue
        best = None
        for phrase, conf, kind in entry["variants"]:
            in_full = contains_phrase(norm, phrase, hay_compact)
            in_head = contains_phrase(head, phrase, head_compact)
            if not in_full:
                continue
            score = conf
            if kind in {"lastname_cs", "lastname_cs_strict"} and not cs:
                continue
            if kind == "lastname_cs_strict" and campus:
                continue
            if ("عباس پور" in phrase or phrase == "عباسپور") and campus and "مقصود" not in phrase:
                continue
            # textbook / bibliography citation mid-text
            if not in_head:
                if re.search(rf"کتاب.{{0,20}}{re.escape(phrase)}", norm):
                    continue
                # single-token mid-text only if CS + lastname kinds
                if " " not in phrase and kind not in {"full", "lastname", "lastname_cs"}:
                    continue
                if " " not in phrase and not cs and score < 0.9:
                    continue
                score -= 0.08
            if best is None or score > best[0]:
                best = (score, kind, phrase)
        if best and best[0] >= 0.78:
            hits.append((entry["name"], round(min(best[0], 0.99), 3), best[1]))

    by_name: dict[str, tuple[str, float, str]] = {}
    for name, conf, kind in hits:
        if name not in by_name or conf > by_name[name][1]:
            by_name[name] = (name, conf, kind)
    return list(by_name.values())


def quick_strong_hit(text: str, catalog: list[dict]) -> bool:
    """Cheap pre-check: any multi-token / high-conf phrase present (compact OK)."""
    norm = normalize(text)
    hc = compact(text)
    for entry in catalog:
        for phrase, conf, kind in entry["variants"]:
            if conf < 0.88:
                continue
            if " " not in phrase and kind not in {"lastname", "full"}:
                continue
            if contains_phrase(norm, phrase, hc):
                return True
    return False


def merge_combined(reviews: list[dict]) -> None:
    COMBINED_DIR.mkdir(parents=True, exist_ok=True)
    ostadio_path = DATA_ROOT / "ostadio" / "reviews_cs.json"
    combined = []
    if ostadio_path.exists():
        for r in json.loads(ostadio_path.read_text(encoding="utf-8")):
            combined.append(
                {
                    "source": "ostadio",
                    "professor_name_matched": r.get("professor_name"),
                    "confidence": 1.0,
                    "date": r.get("date"),
                    "text": r.get("text"),
                    "url": None,
                    "message_id": None,
                    "rating": r.get("rating"),
                    "course_info": r.get("course_info"),
                    "professor_id": r.get("professor_id"),
                }
            )
    for r in reviews:
        combined.append(r)

    out = COMBINED_DIR / "all_cs_reviews.jsonl"
    with out.open("w", encoding="utf-8") as f:
        for row in combined:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    by_prof: dict[str, Counter] = defaultdict(Counter)
    for row in combined:
        name = row.get("professor_name_matched") or "UNKNOWN"
        by_prof[name][row.get("source", "?")] += 1

    index = {
        "total": len(combined),
        "by_professor": {
            k: {"total": sum(v.values()), "by_source": dict(v)} for k, v in sorted(by_prof.items())
        },
        "sources": dict(Counter(r.get("source") for r in combined)),
    }
    (COMBINED_DIR / "index.json").write_text(
        json.dumps(index, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (COMBINED_DIR / "README.md").write_text(
        "# Combined CS professor reviews\n\n"
        f"- Total: **{len(combined)}** (ostadio + telegram CS matches)\n"
        "- Files: `all_cs_reviews.jsonl`, `index.json`\n"
        "- Built by `telegram/filter_cs_reviews.py`\n"
        "- Name matching: partial first/last, space/ZWNJ-insensitive, glued forms\n",
        encoding="utf-8",
    )


def load_official_names() -> list[str]:
    """Prefer authoritative faculty list; fall back to ostadio professors.json."""
    if FACULTY_OFFICIAL_PATH.exists():
        data = json.loads(FACULTY_OFFICIAL_PATH.read_text(encoding="utf-8"))
        names = data.get("names") or []
        if names:
            return list(names)
    professors = json.loads(PROFESSORS_PATH.read_text(encoding="utf-8"))
    return [p["professor_name"] for p in professors]


def main() -> None:
    all_names = load_official_names()
    catalog = build_catalog(all_names)

    reviews: list[dict] = []
    unmatched_reviewish: list[dict] = []
    per_prof: Counter = Counter()
    match_kinds: Counter = Counter()
    total = 0
    reviewish = 0

    with POSTS_PATH.open(encoding="utf-8") as f:
        for i, line in enumerate(f):
            total += 1
            if i and i % 500 == 0:
                time.sleep(0.03)
            post = json.loads(line)
            text = post.get("text") or ""
            strong = quick_strong_hit(text, catalog)
            if not looks_like_review(text, strong_name_hit=strong):
                continue
            reviewish += 1
            matches = match_professors(text, catalog)
            if not matches:
                if len(unmatched_reviewish) < 35 and CS_CONTEXT.search(text):
                    unmatched_reviewish.append(
                        {
                            "message_id": post.get("message_id"),
                            "url": post.get("url"),
                            "date": post.get("date"),
                            "text_preview": text[:240],
                        }
                    )
                continue
            for name, conf, kind in matches:
                row = {
                    "professor_name_matched": name,
                    "confidence": conf,
                    "match_kind": kind,
                    "date": post.get("date"),
                    "text": text,
                    "url": post.get("url"),
                    "message_id": post.get("message_id"),
                    "source": "telegram",
                }
                reviews.append(row)
                per_prof[name] += 1
                match_kinds[kind] += 1

    reviews.sort(key=lambda r: (r["professor_name_matched"], r.get("date") or ""))

    with OUT_REVIEWS.open("w", encoding="utf-8") as f:
        for row in reviews:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    counts = {n: per_prof.get(n, 0) for n in all_names}
    summary = {
        "posts_total": total,
        "reviewish_posts": reviewish,
        "cs_matched_reviews": len(reviews),
        "unique_posts_matched": len({r["message_id"] for r in reviews}),
        "professors": len(all_names),
        "counts_per_professor": counts,
        "match_kinds": dict(match_kinds),
        "unmatched_cs_context_samples": unmatched_reviewish,
        "notes": [
            "Loose matching: first+last / first+middle / consecutive spans, space+ZWNJ insensitive, glued forms.",
            "Bare صبوری / مقدم / عباسپور campus / اکبری / خانقاه / مشرف without CS context excluded.",
            "lastname_cs phrases require کامپیوتر faculty/hashtag context.",
            "#درخواستی posts with strong CS professor name kept as soft evidence.",
            "Catalog source: faculty_official.json (32 CS faculty), not only ostadio 27.",
        ],
        "output": OUT_REVIEWS.name,
        "faculty_source": str(FACULTY_OFFICIAL_PATH.name),
        "previous_strict_total": 21,
    }
    OUT_SUMMARY.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    lines = [
        "# CS professor reviews from Telegram (`asatidebeheshti`)",
        "",
        "## What",
        "Filtered student-review-like posts mentioning Shahid Beheshti CS faculty "
        f"(from `faculty_official.json`, **{len(all_names)}** names) with **loose** Persian "
        "matching: partial names (first+last, first+middle), distinctive surnames, "
        "space/ZWNJ-insensitive and glued forms.",
        "",
        "## Outputs",
        f"- `{OUT_REVIEWS.name}` — **{len(reviews)}** structured rows "
        f"({summary['unique_posts_matched']} unique posts; multi-professor posts emit multiple rows)",
        f"- `{OUT_SUMMARY.name}` — counts + unmatched CS-context samples",
        "- `../combined_reviews/` — merge with Ostadio CS reviews",
        "",
        "## Counts per professor",
        "",
        "| Professor | Telegram reviews |",
        "|---|---:|",
    ]
    for name, c in sorted(counts.items(), key=lambda x: (-x[1], x[0])):
        lines.append(f"| {name} | {c} |")
    lines += [
        "",
        f"**Total matched rows:** {len(reviews)} from {reviewish} review-like / {total} posts "
        f"(was 21 under strict matching).",
        "",
        "## Fields",
        "`professor_name_matched`, `confidence`, `match_kind`, `date`, `text`, `url`, "
        "`message_id`, `source=telegram`",
        "",
        "## Regenerate",
        "```bash",
        "python filter_cs_reviews.py",
        "```",
        "",
    ]
    OUT_README.write_text("\n".join(lines), encoding="utf-8")
    merge_combined(reviews)
    print(
        json.dumps(
            {
                "posts_total": total,
                "reviewish_posts": reviewish,
                "cs_matched_reviews": len(reviews),
                "unique_posts": summary["unique_posts_matched"],
                "counts_per_professor": counts,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    print("Top:", per_prof.most_common(15))


if __name__ == "__main__":
    main()
