"""Tests for loose Persian professor-name matching used on Telegram posts."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
FILTER = ROOT / "govah_data" / "telegram" / "filter_cs_reviews.py"
PROFESSORS = ROOT / "govah_data" / "ostadio" / "professors.json"

pytest.importorskip("json")
sys.path.insert(0, str(FILTER.parent))

from filter_cs_reviews import (  # noqa: E402
    build_catalog,
    compact,
    contains_phrase,
    match_professors,
    normalize,
)


@pytest.fixture(scope="module")
def catalog():
    names = [p["professor_name"] for p in json.loads(PROFESSORS.read_text(encoding="utf-8"))]
    return build_catalog(names)


def _names(matches):
    return {m[0] for m in matches}


def test_normalize_zwnj_and_alef():
    assert "قوامی زاده" in normalize("قوامی‌زاده")
    assert normalize("آرمین") == normalize("ارمین") or "ارمین" in normalize("آرمین")


def test_compact_glued():
    assert compact("رامک قوامی") == compact("رامک‌قوامی")
    assert "رامکقوامی" == compact("رامک قوامی")


def test_qavami_partials(catalog):
    target = "رامک قوامی زاده میبدی"
    for text in [
        "استاد رامک قوامی درس نظریه زبان دانشکده کامپیوتر تدریس نمره کلاس",
        "رامک قوامی زاده نظریه زبان‌ها مهندسی کامپیوتر تدریس عالی",
        "رامکقوامی زاده میبدی دانشکده مهندسی کامپیوتر تدریس نمره",
        "رامک قوامی‌زاده خوب کلا حضور غیاب نمیکنن مهندسی کامپیوتر",
    ]:
        assert target in _names(match_professors(text, catalog)), text


def test_vahidi_partials(catalog):
    target = "مجتبی وحیدی اصل"
    for text in [
        "مجتبی وحیدی برنامه سازی پیشرفته مهندسی کامپیوتر تدریس نمره",
        "مجتبیوحیدی اصل دانشکده کامپیوتر تدریس نمره کلاس استاد",
        "عموما وحیدی رو پیشنهاد میکنم مهندسی کامپیوتر تدریس کلاس نمره",
    ]:
        assert target in _names(match_professors(text, catalog)), text


def test_no_false_bedrakhshi(catalog):
    assert not match_professors("وقتشه بدرخشی جزوه مهندسی برق بفرست", catalog)


def test_no_false_gaha_bein(catalog):
    assert "احمدعلی آبین" not in _names(
        match_professors("گاها بین حرف شوخی میکنن سر کلاس دانشکده", catalog)
    )


def test_no_false_seyed_hossein_sajjadi(catalog):
    text = "سیدحسین سجادی حسابرسی ۱ دانشکده مدیریت استاد تدریس نمره کلاس"
    assert "سید حسین عطارزاده نیاکی" not in _names(match_professors(text, catalog))


def test_contains_phrase_sticky_and_compact():
    assert contains_phrase(normalize("مهدیانیمدار منطقی"), "مهدیانی")
    assert contains_phrase("رامکقوامی درس", "رامک قوامی", "رامکقوامیدرس")
