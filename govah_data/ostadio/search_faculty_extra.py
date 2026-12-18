# -*- coding: utf-8 -*-
"""Search Ostadio for faculty names missing from professors.json; scrape profiles."""
from __future__ import annotations

import json
import random
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote, unquote, urljoin

import requests
from bs4 import BeautifulSoup

OUT_DIR = Path(__file__).resolve().parent
PROFESSORS_PATH = OUT_DIR / "professors.json"
REVIEWS_PATH = OUT_DIR / "reviews.jsonl"
EXTRA_PROF_PATH = OUT_DIR / "professors_faculty_extra.json"
EXTRA_REV_PATH = OUT_DIR / "reviews_faculty_extra.jsonl"
SEARCH_LOG = OUT_DIR / "faculty_extra_search_log.json"

BASE = "https://ostadio.net"
UNIVERSITY_ID = 352
FACULTY_ID = 164
UNIVERSITY_NAME = "دانشگاه شهید بهشتی"
FACULTY_NAME = "دانشکده مهندسی و علوم کامپیوتر"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; GovahResearchBot/1.0; +educational; public data)",
    "Accept": "text/html,application/xhtml+xml",
    "Accept-Language": "fa-IR,fa;q=0.9,en;q=0.8",
}

NEW_NAMES = [
    "عبدالمعین اسقائی",
    "الهام چشمی خانی خانقاه",
    "سید محمد حسینی",
    "دارا رحمتی",
    "محبوبه ریاحی مدوار",
    "راضیه سالاری فرد",
    "محبوبه صمدی",
    "مهران علیدوست نیا",
    "مائده مشرف دهکردی",
]

# Soft query variants (partial / glued / alternate spacing)
QUERY_VARIANTS = {
    "عبدالمعین اسقائی": ["عبدالمعین اسقائی", "عبدالمعین اسقایی", "اسقائی", "اسقایی"],
    "الهام چشمی خانی خانقاه": [
        "الهام چشمی خانی خانقاه",
        "الهام چشمی",
        "چشمی خانی",
        "خانقاه",
    ],
    "سید محمد حسینی": ["سید محمد حسینی", "سیدمحمد حسینی", "محمد حسینی"],
    "دارا رحمتی": ["دارا رحمتی", "رحمتی"],
    "محبوبه ریاحی مدوار": ["محبوبه ریاحی مدوار", "ریاحی مدوار", "محبوبه ریاحی"],
    "راضیه سالاری فرد": ["راضیه سالاری فرد", "راضیه سالاری‌فرد", "سالاری فرد", "راضیه سالاری"],
    "محبوبه صمدی": ["محبوبه صمدی"],
    "مهران علیدوست نیا": ["مهران علیدوست نیا", "علیدوست نیا", "مهران علیدوست"],
    "مائده مشرف دهکردی": ["مائده مشرف دهکردی", "مشرف دهکردی", "مائده مشرف"],
}


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sleep():
    time.sleep(random.uniform(0.85, 1.5))


def norm_fa(s: str) -> str:
    if not s:
        return ""
    t = s.replace("\u200c", " ").replace("ي", "ی").replace("ك", "ک")
    t = t.replace("ة", "ه").replace("أ", "ا").replace("إ", "ا").replace("ؤ", "و")
    t = re.sub(r"\s+", " ", t).strip()
    return t


def soft_match(query: str, candidate: str) -> bool:
    q, c = norm_fa(query), norm_fa(candidate)
    if not q or not c:
        return False
    if q == c or q in c or c in q:
        return True
    qt, ct = q.split(), c.split()
    if not qt or not ct:
        return False
    if qt[0] == ct[0] and qt[-1] == ct[-1]:
        return True
    # share at least 2 significant tokens
    sig_q = {t for t in qt if len(t) >= 3}
    sig_c = {t for t in ct if len(t) >= 3}
    return len(sig_q & sig_c) >= 2


class Scraper:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update(HEADERS)
        self.blocked = False

    def get(self, url: str) -> requests.Response | None:
        if self.blocked:
            return None
        try:
            r = self.session.get(url, timeout=35, allow_redirects=True)
        except requests.RequestException as e:
            print("REQUEST ERR", url, e)
            sleep()
            return None
        if r.status_code in (401, 403, 429):
            print("BLOCKED/LIMIT", r.status_code, url)
            self.blocked = True
            return None
        ct = r.text.lower()
        if "captcha" in ct and ("challenge" in ct or "recaptcha" in ct):
            print("CAPTCHA", url)
            self.blocked = True
            return None
        sleep()
        return r

    def search(self, q: str, faculty_id: int | None = None) -> list[dict]:
        params = f"type=professor&q={quote(q)}&university_id={UNIVERSITY_ID}"
        if faculty_id is not None:
            params += f"&faculty_id={faculty_id}"
        url = f"{BASE}/search?{params}"
        print(f"  search: {q!r} fid={faculty_id}")
        r = self.get(url)
        if r is None:
            return []
        found = {}
        for m in re.finditer(r'href="([^"]*/professors/(\d+)/[^"]+)"', r.text):
            href = urljoin(BASE, m.group(1).split("?")[0])
            href = re.sub(r"(/professors/\d+/[^/]+)/.*", r"\1", href)
            pid = m.group(2)
            slug = unquote(href.rstrip("/").split("/")[-1])
            found[pid] = {"id": pid, "slug": slug, "url": href.rstrip("/"), "search_q": q}
        # also parse visible names near cards
        soup = BeautifulSoup(r.text, "lxml")
        for a in soup.find_all("a", href=True):
            m = re.search(r"/professors/(\d+)", a["href"])
            if not m:
                continue
            pid = m.group(1)
            text = a.get_text(" ", strip=True)
            if pid in found and text and len(text) < 80 and text not in ("مشاهده پروفایل", "اساتید"):
                found[pid]["list_name"] = text
        return list(found.values())

    def parse_professor(self, meta: dict) -> tuple[dict | None, list[dict]]:
        url = meta["url"]
        r = self.get(url)
        if r is None:
            return None, []
        soup = BeautifulSoup(r.text, "lxml")
        name_el = soup.find("h1")
        name = name_el.get_text(strip=True) if name_el else meta.get("list_name") or meta.get("slug")

        faculty = None
        field = None
        university = UNIVERSITY_NAME
        for span in soup.select("span"):
            label = span.get_text(strip=True)
            sib = span.find_next_sibling()
            if not sib:
                continue
            val = sib.get_text(" ", strip=True)
            if label.startswith("دانشکده"):
                faculty = val
            elif label.startswith("رشته"):
                field = val

        for a in soup.find_all("a", href=True):
            if f"/universities/{UNIVERSITY_ID}" in a["href"]:
                university = a.get_text(strip=True) or university
                break

        overall_rating = None
        m = re.search(r"امتیاز کلی[^0-9]{0,40}(\d+(?:\.\d+)?)", soup.get_text(" ", strip=True))
        if m:
            overall_rating = float(m.group(1))

        courses = []
        for h in soup.find_all(["h3", "h2"]):
            if "دروس" in h.get_text():
                sec = h.find_parent()
                if sec:
                    for li in sec.find_all(["li", "span", "a"]):
                        t = li.get_text(strip=True)
                        if t and 1 < len(t) < 80 and t not in courses and "ثبت نشده" not in t:
                            if not any(x in t for x in ("اقدامات", "برچسب", "نظرات")):
                                courses.append(t)

        professor = {
            "id": meta["id"],
            "professor_name": name,
            "university": university,
            "department_faculty": faculty or FACULTY_NAME,
            "field": field,
            "courses_mentioned": courses[:50],
            "overall_rating": overall_rating,
            "url": url,
            "is_cs_related": True,
            "matched_faculty_name": meta.get("matched_faculty_name"),
            "scraped_at": now_iso(),
        }
        reviews = self.parse_reviews_on_page(soup, professor)
        pages = sorted({int(x) for x in re.findall(r"[?&]page=(\d+)", r.text)})
        max_page = max(pages) if pages else 1
        for p in range(2, min(max_page, 20) + 1):
            if self.blocked:
                break
            pr = self.get(f"{url}?page={p}")
            if pr is None:
                break
            more = self.parse_reviews_on_page(BeautifulSoup(pr.text, "lxml"), professor)
            if not more:
                break
            reviews.extend(more)
        seen = set()
        uniq = []
        for rev in reviews:
            key = (rev.get("date"), rev.get("rating"), (rev.get("review_text") or "")[:80])
            if key in seen:
                continue
            seen.add(key)
            uniq.append(rev)
        return professor, uniq

    def parse_reviews_on_page(self, soup: BeautifulSoup, professor: dict) -> list[dict]:
        out = []
        for item in soup.select(".review-item"):
            date_el = item.select_one(".review-date")
            score_el = item.select_one(".rating-score")
            text_el = item.select_one(".review-text p") or item.select_one(".review-text")
            course_el = item.select_one(".review-course-info")
            name_el = item.select_one(".reviewer-name")
            tags = [t.get_text(strip=True) for t in item.select(".review-tags .tag")]
            course_name = None
            grade = None
            if course_el:
                raw = course_el.get_text(" ", strip=True)
                cm = re.search(r"درس:\s*([^\u2022•|]+)", raw)
                gm = re.search(r"نمره:\s*([0-9.]+)", raw)
                if cm:
                    course_name = cm.group(1).strip()
                if gm:
                    grade = gm.group(1).strip()
            text = text_el.get_text(" ", strip=True) if text_el else ""
            if not text and not score_el:
                continue
            out.append(
                {
                    "professor_id": professor["id"],
                    "professor_name": professor["professor_name"],
                    "university": professor["university"],
                    "department_faculty": professor["department_faculty"],
                    "course_name": course_name,
                    "grade_reported": grade,
                    "rating": float(score_el.get_text(strip=True)) if score_el else None,
                    "review_text": text,
                    "reviewer_name": name_el.get_text(strip=True) if name_el else None,
                    "tags": tags,
                    "date": date_el.get_text(strip=True) if date_el else None,
                    "url": professor["url"],
                    "matched_faculty_name": professor.get("matched_faculty_name"),
                    "scraped_at": now_iso(),
                }
            )
        return out


def main():
    existing = json.loads(PROFESSORS_PATH.read_text(encoding="utf-8"))
    existing_ids = {p["id"] for p in existing}
    existing_names = {norm_fa(p["professor_name"]) for p in existing}

    scraper = Scraper()
    log = {"searches": [], "scraped": [], "not_found": []}
    extra_profs = []
    extra_reviews = []

    # Also soft-search university listing without faculty filter for each new name
    for official in NEW_NAMES:
        if norm_fa(official) in existing_names:
            log["searches"].append({"name": official, "status": "already_in_professors"})
            continue
        variants = QUERY_VARIANTS.get(official, [official])
        candidates = {}
        for q in variants:
            if scraper.blocked:
                break
            for fid in (FACULTY_ID, None):
                hits = scraper.search(q, fid)
                for h in hits:
                    name_guess = h.get("list_name") or unquote(h.get("slug") or "").replace("-", " ")
                    if soft_match(official, name_guess) or soft_match(q, name_guess):
                        h["matched_faculty_name"] = official
                        h["list_name"] = name_guess
                        candidates[h["id"]] = h
                if candidates:
                    break
            if candidates:
                break
        log["searches"].append(
            {
                "name": official,
                "candidate_ids": list(candidates.keys()),
                "candidates": [
                    {"id": c["id"], "slug": c.get("slug"), "list_name": c.get("list_name"), "url": c["url"]}
                    for c in candidates.values()
                ],
            }
        )
        if not candidates:
            log["not_found"].append(official)
            print(f"NOT FOUND: {official}")
            continue

        for meta in candidates.values():
            if meta["id"] in existing_ids or any(p["id"] == meta["id"] for p in extra_profs):
                print(f"SKIP already have id={meta['id']} for {official}")
                continue
            print(f"SCRAPE {meta['id']} {meta.get('list_name')} <- {official}")
            prof, revs = scraper.parse_professor(meta)
            if prof is None:
                continue
            extra_profs.append(prof)
            extra_reviews.extend(revs)
            log["scraped"].append(
                {
                    "faculty_name": official,
                    "ostadio_id": prof["id"],
                    "ostadio_name": prof["professor_name"],
                    "reviews": len(revs),
                    "url": prof["url"],
                }
            )
            print(f"  -> reviews={len(revs)} rating={prof.get('overall_rating')}")

    EXTRA_PROF_PATH.write_text(json.dumps(extra_profs, ensure_ascii=False, indent=2), encoding="utf-8")
    with EXTRA_REV_PATH.open("w", encoding="utf-8") as f:
        for rev in extra_reviews:
            f.write(json.dumps(rev, ensure_ascii=False) + "\n")
    SEARCH_LOG.write_text(json.dumps(log, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        json.dumps(
            {
                "extra_professors": len(extra_profs),
                "extra_reviews": len(extra_reviews),
                "not_found": log["not_found"],
                "blocked": scraper.blocked,
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
