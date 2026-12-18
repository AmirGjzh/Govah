# -*- coding: utf-8 -*-
"""
Respectful public scraper for Ostadio SBU Computer faculty professors + reviews.
Rate-limited; saves incrementally; UTF-8 JSON.
"""
from __future__ import annotations

import json
import re
import time
import random
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin, unquote

import requests
from bs4 import BeautifulSoup

OUT_DIR = Path(__file__).resolve().parent
PROFESSORS_PATH = OUT_DIR / "professors.json"
REVIEWS_PATH = OUT_DIR / "reviews.jsonl"
PROGRESS_PATH = OUT_DIR / "_progress.json"

BASE = "https://ostadio.net"
UNIVERSITY_ID = 352
FACULTY_ID = 164  # دانشکده مهندسی و علوم کامپیوتر
UNIVERSITY_NAME = "دانشگاه شهید بهشتی"
FACULTY_NAME = "دانشکده مهندسی و علوم کامپیوتر"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; GovahResearchBot/1.0; +educational; public data collection)",
    "Accept": "text/html,application/xhtml+xml",
    "Accept-Language": "fa-IR,fa;q=0.9,en;q=0.8",
}

CS_HINTS = (
    "کامپیوتر",
    "رایانه",
    "نرم‌افزار",
    "نرم افزار",
    "علوم کامپیوتر",
    "مهندسی کامپیوتر",
    "computer",
    "software",
)


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sleep():
    time.sleep(random.uniform(0.7, 1.4))


def load_progress() -> dict:
    if PROGRESS_PATH.exists():
        return json.loads(PROGRESS_PATH.read_text(encoding="utf-8"))
    return {"done_professor_ids": [], "listing_pages_done": 0}


def save_progress(p: dict):
    PROGRESS_PATH.write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding="utf-8")


def append_review(obj: dict):
    with REVIEWS_PATH.open("a", encoding="utf-8") as f:
        f.write(json.dumps(obj, ensure_ascii=False) + "\n")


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
            print("CAPTCHA detected", url)
            self.blocked = True
            return None
        sleep()
        return r

    def list_cs_professors(self) -> list[dict]:
        """Paginate faculty_id=164 listing for SBU."""
        professors = {}
        page = 1
        empty_streak = 0
        while page <= 80 and not self.blocked:
            url = (
                f"{BASE}/search?type=professor&university_id={UNIVERSITY_ID}"
                f"&faculty_id={FACULTY_ID}&page={page}"
            )
            print(f"[list] page {page}: {url}")
            r = self.get(url)
            if r is None:
                break
            soup = BeautifulSoup(r.text, "lxml")
            found = 0
            for a in soup.find_all("a", href=True):
                m = re.search(r"/professors/(\d+)(?:/([^/?#]+))?", a["href"])
                if not m:
                    continue
                pid = m.group(1)
                slug = unquote(m.group(2) or "")
                text = a.get_text(" ", strip=True)
                if not text or text in ("مشاهده پروفایل", "اساتید") or len(text) > 120:
                    # still keep id if href is profile-like
                    if pid in professors:
                        continue
                    href = urljoin(BASE, a["href"].split("?")[0])
                    if re.search(r"/professors/\d+", href):
                        professors.setdefault(
                            pid,
                            {
                                "id": pid,
                                "slug": slug,
                                "list_name": None,
                                "url": href.rstrip("/"),
                            },
                        )
                    continue
                # Prefer cards that mention بهشتی
                href = urljoin(BASE, a["href"].split("?")[0]).rstrip("/")
                # Normalize URL without trailing name duplication
                href = re.sub(r"(/professors/\d+/[^/]+)/.*", r"\1", href)
                if pid not in professors or (text and not professors[pid].get("list_name")):
                    professors[pid] = {
                        "id": pid,
                        "slug": slug or professors.get(pid, {}).get("slug"),
                        "list_name": text,
                        "url": href,
                    }
                    found += 1
            # Also extract from raw hrefs to not miss cards
            for m in re.finditer(r'href="([^"]*/professors/(\d+)/[^"]+)"', r.text):
                href = urljoin(BASE, m.group(1).split("?")[0])
                href = re.sub(r"(/professors/\d+/[^/]+)/.*", r"\1", href)
                pid = m.group(2)
                slug = unquote(href.rstrip("/").split("/")[-1])
                professors.setdefault(
                    pid, {"id": pid, "slug": slug, "list_name": None, "url": href.rstrip("/")}
                )

            print(f"  page links cumulative={len(professors)} page_hits~{found}")
            # Stop if page has no SBU-named cards and no new ids — check if page param ignored
            page_ids = set(re.findall(r"/professors/(\d+)", r.text))
            if not page_ids:
                empty_streak += 1
                if empty_streak >= 2:
                    break
            else:
                empty_streak = 0

            # Detect last page via pagination
            pages = [int(x) for x in re.findall(r"[?&]page=(\d+)", r.text)]
            max_page = max(pages) if pages else page
            if page >= max_page and page > 1:
                # still try one more if we got results
                if page > max_page:
                    break
            # Safety: if page 2 returns same as page 1 ids only, stop after checking
            if page >= 40:
                break
            page += 1

        return list(professors.values())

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

        # university link
        for a in soup.find_all("a", href=True):
            if f"/universities/{UNIVERSITY_ID}" in a["href"]:
                university = a.get_text(strip=True) or university
                break

        # overall rating if present
        overall_rating = None
        rs = soup.select_one(".rating-score")
        # first rating-score might be a review; look near header
        header = soup.select_one("h1")
        if header:
            parent = header.find_parent()
            if parent:
                scores = parent.select(".rating-score, [class*=overall]")
                # fallback: keywords meta
        # try meta keywords / page text for average
        m = re.search(r"امتیاز کلی[^0-9]{0,40}(\d+(?:\.\d+)?)", soup.get_text(" ", strip=True))
        if m:
            overall_rating = float(m.group(1))

        # courses taught section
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

        # CS relevance check
        blob = " ".join(
            filter(
                None,
                [
                    name,
                    faculty,
                    field,
                    " ".join(courses),
                    soup.get_text(" ", strip=True)[:2000],
                ],
            )
        )
        is_cs = any(h in blob for h in CS_HINTS) or (faculty and "کامپیوتر" in faculty)
        # Since we filtered by faculty_id=164, trust listing; still record flag
        if FACULTY_ID == 164:
            is_cs = True

        professor = {
            "id": meta["id"],
            "professor_name": name,
            "university": university,
            "department_faculty": faculty or FACULTY_NAME,
            "field": field,
            "courses_mentioned": courses[:50],
            "overall_rating": overall_rating,
            "url": url,
            "is_cs_related": is_cs,
            "scraped_at": now_iso(),
        }

        reviews = self.parse_reviews_on_page(soup, professor)
        # pagination for reviews
        pages = sorted({int(x) for x in re.findall(r"[?&]page=(\d+)", r.text)})
        max_page = max(pages) if pages else 1
        # also from "N نظر"
        for p in range(2, min(max_page, 30) + 1):
            if self.blocked:
                break
            pr = self.get(f"{url}?page={p}")
            if pr is None:
                break
            psoup = BeautifulSoup(pr.text, "lxml")
            more = self.parse_reviews_on_page(psoup, professor)
            if not more:
                break
            reviews.extend(more)

        # dedupe reviews by (date, rating, text prefix)
        seen = set()
        uniq = []
        for rev in reviews:
            key = (
                rev.get("date"),
                rev.get("rating"),
                (rev.get("review_text") or "")[:80],
            )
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

            # review id from report button if present
            review_id = None
            m = re.search(r"reviewId:\s*(\d+)", str(item))
            if m:
                review_id = m.group(1)

            text = text_el.get_text(" ", strip=True) if text_el else ""
            # skip empty rating-only if literally empty — still keep if rating exists
            if not text and not score_el:
                continue

            out.append(
                {
                    "review_id": review_id,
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
                    "scraped_at": now_iso(),
                }
            )
        return out


def main():
    print("Starting Ostadio scrape", now_iso())
    progress = load_progress()
    scraper = Scraper()

    # Incremental: if professors already saved, reuse
    if PROFESSORS_PATH.exists() and progress.get("listing_complete"):
        professors_meta = json.loads(PROFESSORS_PATH.read_text(encoding="utf-8"))
        # convert to meta list for remaining
        metas = [
            {"id": p["id"], "slug": p.get("slug"), "list_name": p.get("professor_name"), "url": p["url"]}
            for p in professors_meta
        ]
        print(f"Resuming with {len(metas)} professors from disk")
    else:
        metas = scraper.list_cs_professors()
        print(f"Listed {len(metas)} professor profile URLs")
        # Save skeleton
        skeleton = [
            {
                "id": m["id"],
                "professor_name": m.get("list_name"),
                "university": UNIVERSITY_NAME,
                "department_faculty": FACULTY_NAME,
                "url": m["url"],
                "scraped_at": now_iso(),
                "partial": True,
            }
            for m in metas
        ]
        PROFESSORS_PATH.write_text(
            json.dumps(skeleton, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        progress["listing_complete"] = True
        progress["listed_count"] = len(metas)
        save_progress(progress)

    done = set(progress.get("done_professor_ids") or [])
    professors_full = []
    if PROFESSORS_PATH.exists():
        existing = json.loads(PROFESSORS_PATH.read_text(encoding="utf-8"))
        professors_full = [p for p in existing if not p.get("partial")]

    review_count_before = 0
    if REVIEWS_PATH.exists():
        review_count_before = sum(1 for _ in REVIEWS_PATH.open(encoding="utf-8"))

    for i, meta in enumerate(metas, 1):
        if scraper.blocked:
            print("Stopping due to block/captcha")
            break
        if meta["id"] in done:
            continue
        print(f"[{i}/{len(metas)}] professor {meta['id']} {meta.get('list_name') or meta.get('slug')}")
        prof, reviews = scraper.parse_professor(meta)
        if prof is None:
            continue
        professors_full = [p for p in professors_full if p.get("id") != prof["id"]]
        professors_full.append(prof)
        for rev in reviews:
            append_review(rev)
        done.add(meta["id"])
        progress["done_professor_ids"] = sorted(done, key=lambda x: int(x))
        progress["professors_done"] = len(done)
        progress["reviews_written_approx"] = review_count_before + sum(
            1 for _ in REVIEWS_PATH.open(encoding="utf-8")
        ) - review_count_before if REVIEWS_PATH.exists() else len(reviews)
        save_progress(progress)
        PROFESSORS_PATH.write_text(
            json.dumps(professors_full, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print(f"  -> reviews {len(reviews)} | total professors saved {len(professors_full)}")

    # Final merge: keep any partials not scraped if blocked
    final = professors_full
    PROFESSORS_PATH.write_text(json.dumps(final, ensure_ascii=False, indent=2), encoding="utf-8")
    n_reviews = sum(1 for _ in REVIEWS_PATH.open(encoding="utf-8")) if REVIEWS_PATH.exists() else 0
    print(f"DONE professors={len(final)} reviews={n_reviews} blocked={scraper.blocked}")


if __name__ == "__main__":
    main()
