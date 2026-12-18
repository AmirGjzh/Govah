# -*- coding: utf-8 -*-
"""Build faculty_roster.json: ostadio + telegram + official links per CS faculty."""
from __future__ import annotations

import json
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OFFICIAL = json.loads((ROOT / "faculty_official.json").read_text(encoding="utf-8"))
OSTADIO_PROFS = json.loads((ROOT / "ostadio" / "professors.json").read_text(encoding="utf-8"))
OSTADIO_REVIEWS = ROOT / "ostadio" / "reviews.jsonl"
EXTRA_PROFS = ROOT / "ostadio" / "professors_faculty_extra.json"
EXTRA_REVIEWS = ROOT / "ostadio" / "reviews_faculty_extra.jsonl"
TG_SUMMARY = json.loads(
    (ROOT / "telegram" / "cs_professor_reviews_summary.json").read_text(encoding="utf-8")
)
OUT = ROOT / "faculty_roster.json"

# Official CSE bios (from cse.sbu.ac.ir / konkurcomputer mirror of faculty table).
# %5F decoded to _.
CSE_BIOS: dict[str, str] = {
    "احمدعلی آبین": "https://cse.sbu.ac.ir/~a_abin",
    "محسن ابراهیمی مقدم": "https://cse.sbu.ac.ir/~m_moghadam",
    "عبدالمعین اسقائی": "https://cse.sbu.ac.ir/~a_esghaei",
    "علی جهانیان": "https://cse.sbu.ac.ir/~jahanian",
    "الهام چشمی خانی خانقاه": "https://cse.sbu.ac.ir/~e_cheshmikhani",
    "سید محمد حسینی": "https://cse.sbu.ac.ir/~m-hosseini",
    "حسن حقیقی": "https://cse.sbu.ac.ir/~h_haghighi",
    "دارا رحمتی": "https://cse.sbu.ac.ir/~d_rahmati",
    "محبوبه ریاحی مدوار": "https://cse.sbu.ac.ir/~m_riahi",
    "راضیه سالاری فرد": "https://cse.sbu.ac.ir/~r_salarifard",
    "آرمین سلیمی بدر": "https://cse.sbu.ac.ir/~a_salimibadr",
    "علیرضا شاملی سندی": "https://cse.sbu.ac.ir/~a_shameli",
    "یاسر شکفته": "https://cse.sbu.ac.ir/~y_shekofteh",
    "فریدون شمس علیئی": "https://cse.sbu.ac.ir/~f_shams",
    "مهرنوش شمس فرد": "https://cse.sbu.ac.ir/~m-shams",
    "فرشاد صفایی سمنانی": "https://cse.sbu.ac.ir/~f_safaei",
    "محبوبه صمدی": "https://cse.sbu.ac.ir/~m_samadi",
    "علیرضا طالب پور": "https://cse.sbu.ac.ir/~talebpour",
    "مقصود عباسپور": "https://cse.sbu.ac.ir/~maghsoud",
    "منیره عبدوس": "https://cse.sbu.ac.ir/~m_abdoos",
    "سید حسین عطارزاده نیاکی": "https://cse.sbu.ac.ir/~h_attarzadeh",
    "صادق علی اکبری": "https://cse.sbu.ac.ir/~s_aliakbary",
    "مهران علیدوست نیا": "https://cse.sbu.ac.ir/~alidoostnia",
    "رامک قوامی زاده میبدی": "https://cse.sbu.ac.ir/~r-ghavami",
    "مائده مشرف دهکردی": "https://cse.sbu.ac.ir/~m_mosharraf",
    "حامد ملک": "https://cse.sbu.ac.ir/~h_malek",
    "حمیدرضا مهدیانی": "https://cse.sbu.ac.ir/~mahdiani",
    "مجتبی وحیدی اصل": "https://cse.sbu.ac.ir/~mo_vahidi",
    "محمود نشاطی": "https://cse.sbu.ac.ir/~m_neshati",
    "کیوان ناوی": "https://cse.sbu.ac.ir/~navi",
}

EXTRA_LINKS: dict[str, list[dict]] = {
    "الهام چشمی خانی خانقاه": [
        {"title": "آزمایشگاه پردازش در حافظه (سرپرست)", "url": "https://cse.sbu.ac.ir/dspim", "type": "lab"},
    ],
    "دارا رحمتی": [
        {
            "title": "آزمایشگاه شتاب‌دهنده‌های سخت‌افزاری (سرپرست)",
            "url": "https://cse.sbu.ac.ir/%D8%B4%D8%AA%D8%A7%D8%A8%E2%80%8C%D8%AF%D9%87%D9%86%D8%AF%D9%87%E2%80%8C%D9%87%D8%A7%DB%8C-%D8%B3%D8%AE%D8%AA%E2%80%8C%D8%A7%D9%81%D8%B2%D8%A7%D8%B1%DB%8C",
            "type": "lab",
        },
    ],
    "مائده مشرف دهکردی": [
        {
            "title": "آزمایشگاه فناوری‌های نوین وب (سرپرست)",
            "url": "https://cse.sbu.ac.ir/%D9%81%D9%86%D8%A7%D9%88%D8%B1%DB%8C%E2%80%8F%E2%80%8C%D9%87%D8%A7%DB%8C-%D9%86%D9%88%DB%8C%D9%86-%D9%88%D8%A8",
            "type": "lab",
        },
    ],
    "راضیه سالاری فرد": [
        {
            "title": "نمایه ElmNet",
            "url": "https://elmnet.ir/author/%d8%b1%d8%a7%d8%b6%db%8c%d9%87-%d8%b3%d8%a7%d9%84%d8%a7%d8%b1%db%8c-%d9%81%d8%b1%d8%af",
            "type": "publications",
        },
    ],
    "قاسم جابری پور": [
        {
            "title": "لیست بازنشستگان دانشکده",
            "url": "https://cse.sbu.ac.ir/retired-list",
            "type": "retired_list",
        },
    ],
}


def norm(s: str) -> str:
    s = (s or "").replace("\u200c", " ").replace("ي", "ی").replace("ك", "ک")
    return re.sub(r"\s+", " ", s).strip()


def soft_eq(a: str, b: str) -> bool:
    a, b = norm(a), norm(b)
    if a == b or a in b or b in a:
        return True
    at, bt = a.split(), b.split()
    if not at or not bt:
        return False
    if at[0] == bt[0] and at[-1] == bt[-1]:
        return True
    if len(at) >= 2 and len(bt) >= 2 and at[0] == bt[0] and at[1] == bt[1]:
        return True
    return False


def count_ostadio_reviews() -> Counter:
    c: Counter = Counter()
    paths = [OSTADIO_REVIEWS]
    if EXTRA_REVIEWS.exists():
        paths.append(EXTRA_REVIEWS)
    for path in paths:
        if not path.exists():
            continue
        with path.open(encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                r = json.loads(line)
                c[norm(r.get("professor_name") or "")] += 1
    return c


def main():
    review_counts = count_ostadio_reviews()
    tg_counts = TG_SUMMARY.get("counts_per_professor") or {}

    ostadio_by_norm = {norm(p["professor_name"]): p for p in OSTADIO_PROFS}
    if EXTRA_PROFS.exists():
        for p in json.loads(EXTRA_PROFS.read_text(encoding="utf-8")):
            ostadio_by_norm[norm(p["professor_name"])] = p

    faculty = []
    for name in OFFICIAL["names"]:
        ostadio = None
        for on, p in ostadio_by_norm.items():
            if soft_eq(name, on):
                ostadio = p
                break
        o_reviews = 0
        if ostadio:
            o_reviews = review_counts.get(norm(ostadio["professor_name"]), 0)
            # also try official name key
            o_reviews = max(o_reviews, review_counts.get(norm(name), 0))

        tg = tg_counts.get(name, 0)
        links = [
            {
                "title": "لیست اعضای هیات‌علمی دانشکده",
                "url": "https://cse.sbu.ac.ir/faculty-list",
                "type": "faculty_list",
            }
        ]
        if name in CSE_BIOS:
            links.append(
                {"title": "پروفایل رسمی CSE", "url": CSE_BIOS[name], "type": "official_bio"}
            )
        if ostadio and ostadio.get("url"):
            links.append(
                {
                    "title": "Ostadio",
                    "url": ostadio["url"],
                    "type": "ostadio",
                    "ostadio_id": ostadio.get("id"),
                    "overall_rating": ostadio.get("overall_rating"),
                }
            )
        links.extend(EXTRA_LINKS.get(name, []))

        status = "has_reviews" if (o_reviews or tg) else ("has_profile_only" if links else "empty")
        if not o_reviews and not tg and any(l.get("type") == "official_bio" for l in links):
            status = "official_bio_only"
        if not o_reviews and not tg and not any(
            l.get("type") in {"official_bio", "ostadio", "lab"} for l in links
        ):
            status = "list_only"

        faculty.append(
            {
                "name": name,
                "is_new_vs_previous_ostadio27": name in OFFICIAL.get("new_vs_previous_27", []),
                "ostadio_id": ostadio.get("id") if ostadio else None,
                "ostadio_name": ostadio.get("professor_name") if ostadio else None,
                "ostadio_url": ostadio.get("url") if ostadio else None,
                "ostadio_overall_rating": ostadio.get("overall_rating") if ostadio else None,
                "ostadio_reviews_count": o_reviews,
                "telegram_reviews_count": tg,
                "other_links": links,
                "status": status,
            }
        )

    zero = [f["name"] for f in faculty if f["ostadio_reviews_count"] == 0 and f["telegram_reviews_count"] == 0]
    zero_reviews_no_bio = [
        f["name"]
        for f in faculty
        if f["ostadio_reviews_count"] == 0
        and f["telegram_reviews_count"] == 0
        and not any(l.get("type") in {"official_bio", "lab"} for l in f["other_links"])
    ]

    roster = {
        "built_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "faculty_count": len(faculty),
        "faculty_page": "https://cse.sbu.ac.ir/faculty-list",
        "ostadio_note": (
            "9 new official faculty names have NO Ostadio profile "
            "(searched university_id=352 ± faculty_id=164 with soft variants)."
        ),
        "telegram_note": (
            f"Loose rematch on asatidebeheshti: "
            f"{TG_SUMMARY.get('cs_matched_reviews')} rows / "
            f"{TG_SUMMARY.get('unique_posts_matched')} unique posts."
        ),
        "summary": {
            "with_ostadio_profile": sum(1 for f in faculty if f["ostadio_id"]),
            "with_ostadio_reviews": sum(1 for f in faculty if f["ostadio_reviews_count"] > 0),
            "with_telegram_matches": sum(1 for f in faculty if f["telegram_reviews_count"] > 0),
            "zero_reviews": zero,
            "zero_reviews_and_no_bio_or_lab": zero_reviews_no_bio,
            "ostadio_reviews_total_matched": sum(f["ostadio_reviews_count"] for f in faculty),
            "telegram_reviews_total": sum(f["telegram_reviews_count"] for f in faculty),
        },
        "faculty": faculty,
        "ostadio_extra_not_on_official_list": OFFICIAL.get("not_on_official_list_but_in_ostadio_cs", []),
    }
    OUT.write_text(json.dumps(roster, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(roster["summary"], ensure_ascii=False, indent=2))
    print("Wrote", OUT)


if __name__ == "__main__":
    main()
