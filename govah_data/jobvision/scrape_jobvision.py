# -*- coding: utf-8 -*-
"""
Respectful public scraper for Jobvision IT/CS-related job posts.
Uses the same public candidate API the website calls (no auth tokens).
Rate-limited; incremental JSONL; UTF-8.
"""
from __future__ import annotations

import json
import random
import re
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

OUT_DIR = Path(__file__).resolve().parent
JOBS_PATH = OUT_DIR / "jobs.jsonl"
SUMMARY_PATH = OUT_DIR / "jobs_summary.json"
PROGRESS_PATH = OUT_DIR / "_progress.json"
RAW_DIR = OUT_DIR / "raw_pages"
RAW_DIR.mkdir(exist_ok=True)

LIST_URL = "https://candidateapi.jobvision.ir/api/v1/JobPost/list"
DETAIL_URL = "https://candidateapi.jobvision.ir/api/v1/JobPost/Detail"

# Broad CS/IT categories (public urlTitle values)
IT_CATEGORIES = [
    ("developer", "توسعه نرم افزار و برنامه نویسی"),
    ("software-qa", "تست نرم افزار"),
    ("network", "شبکه / DevOps / پشتیبانی"),
    ("data-science", "علوم داده / هوش مصنوعی"),
    ("product-manager", "مدیر محصول"),
    ("ui-ux", "UI/UX"),
    ("digital-marketing", "دیجیتال مارکتینگ و سئو"),  # often needs tech/CS skills
    ("game", "طراحی بازی"),
]

# Extra keyword sweeps for breadth
KEYWORDS = [
    "backend",
    "frontend",
    "fullstack",
    "full stack",
    "devops",
    "android",
    "ios",
    "react",
    "python",
    "java",
    "امنیت اطلاعات",
    "سایبر",
    "مهندس نرم افزار",
    "برنامه نویس",
    "علم داده",
    "یادگیری ماشین",
    "هوش مصنوعی",
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; GovahResearchBot/1.0; +educational; public data collection)",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "fa-IR,fa;q=0.9,en;q=0.8",
    "Origin": "https://jobvision.ir",
    "Referer": "https://jobvision.ir/",
    "Content-Type": "application/json",
}

TARGET_MIN = 120
TARGET_MAX = 220  # stop soft-cap to stay polite
PAGE_SIZE = 20


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sleep():
    time.sleep(random.uniform(0.6, 1.3))


def load_progress() -> dict:
    if PROGRESS_PATH.exists():
        return json.loads(PROGRESS_PATH.read_text(encoding="utf-8"))
    return {"seen_ids": [], "queries_done": []}


def save_progress(p: dict):
    PROGRESS_PATH.write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding="utf-8")


def load_seen_from_jsonl() -> set[str]:
    seen = set()
    if JOBS_PATH.exists():
        with JOBS_PATH.open(encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    obj = json.loads(line)
                    if obj.get("id") is not None:
                        seen.add(str(obj["id"]))
                except json.JSONDecodeError:
                    continue
    return seen


def append_job(obj: dict):
    with JOBS_PATH.open("a", encoding="utf-8") as f:
        f.write(json.dumps(obj, ensure_ascii=False) + "\n")


def strip_html(html: str | None) -> str:
    if not html:
        return ""
    text = re.sub(r"<br\s*/?>", "\n", html, flags=re.I)
    text = re.sub(r"</p>", "\n", text, flags=re.I)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"&nbsp;", " ", text)
    text = re.sub(r"&amp;", "&", text)
    text = re.sub(r"&lt;", "<", text)
    text = re.sub(r"&gt;", ">", text)
    text = re.sub(r"\s+\n", "\n", text)
    text = re.sub(r"[ \t]+", " ", text)
    return text.strip()


class JobvisionScraper:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update(HEADERS)
        self.blocked = False

    def request(self, method: str, url: str, **kwargs) -> dict | None:
        if self.blocked:
            return None
        try:
            r = self.session.request(method, url, timeout=40, **kwargs)
        except requests.RequestException as e:
            print("REQ ERR", e)
            sleep()
            return None
        if r.status_code in (401, 403, 429):
            print("BLOCKED", r.status_code, url)
            self.blocked = True
            return None
        if "captcha" in r.text.lower() and "challenge" in r.text.lower():
            print("CAPTCHA", url)
            self.blocked = True
            return None
        sleep()
        try:
            return r.json()
        except Exception:
            print("NON-JSON", r.status_code, url, r.text[:120])
            return None

    def list_jobs(self, body: dict) -> tuple[list[dict], int]:
        data = self.request("POST", LIST_URL, json=body)
        if not data or not data.get("isSuccess"):
            return [], 0
        d = data.get("data") or {}
        return d.get("jobPosts") or [], int(d.get("jobPostCount") or 0)

    def get_detail(self, job_id: int | str) -> dict | None:
        data = self.request("GET", DETAIL_URL, params={"jobPostId": job_id})
        if not data or not data.get("isSuccess"):
            return None
        return data.get("data")

    def normalize(self, post: dict, detail: dict | None, source_query: str) -> dict:
        company = post.get("company") or {}
        location = post.get("location") or {}
        city = (location.get("city") or {})
        province = (location.get("province") or {})
        salary = post.get("salary") or {}
        props = post.get("properties") or {}
        work_type = post.get("workType") or {}
        seniority = post.get("seniorityLevel") or {}
        cats = post.get("jobCategories") or []

        # Detail fields for requirements / description
        description_html = None
        requirements_parts: list[str] = []
        skills = []
        software_requirements = []
        if detail:
            description_html = (
                detail.get("description")
                or detail.get("jobDescription")
                or detail.get("descriptionHtml")
            )
            for key in (
                "requirements",
                "jobRequirements",
                "requirement",
                "specificRequirements",
                "requiredKnowledge",
            ):
                val = detail.get(key)
                if isinstance(val, str) and val.strip():
                    requirements_parts.append(strip_html(val))
                elif isinstance(val, list):
                    for item in val:
                        if isinstance(item, dict):
                            requirements_parts.append(
                                item.get("titleFa")
                                or item.get("title")
                                or item.get("titleEn")
                                or json.dumps(item, ensure_ascii=False)
                            )
                        elif isinstance(item, str):
                            requirements_parts.append(item)

            # softwareRequirements: [{software:{titleFa}, skill:{titleFa}}]
            for item in detail.get("softwareRequirements") or []:
                if not isinstance(item, dict):
                    continue
                soft = item.get("software") or {}
                skill = item.get("skill") or {}
                name = soft.get("titleFa") or soft.get("titleEn") or soft.get("title")
                level = skill.get("titleFa") or skill.get("titleEn")
                if name:
                    software_requirements.append(
                        {"name": name, "level": level}
                    )
                    skills.append(f"{name}" + (f" ({level})" if level else ""))

            for key in ("skills", "skillList", "requiredSkills", "softwareSkills"):
                val = detail.get(key)
                if isinstance(val, list):
                    for s in val:
                        if isinstance(s, dict):
                            skills.append(
                                s.get("titleFa") or s.get("title") or s.get("name")
                            )
                        elif isinstance(s, str):
                            skills.append(s)

            # academic / language as extra requirement text
            for key in ("academicRequirements", "languageRequirements", "requiredAcademicHistory"):
                val = detail.get(key)
                if isinstance(val, list) and val:
                    bits = []
                    for item in val:
                        if isinstance(item, dict):
                            bits.append(
                                item.get("titleFa")
                                or item.get("title")
                                or item.get("titleEn")
                                or json.dumps(item, ensure_ascii=False)
                            )
                        else:
                            bits.append(str(item))
                    if bits:
                        requirements_parts.append(f"{key}: " + " | ".join(bits))
                elif isinstance(val, str) and val.strip():
                    requirements_parts.append(f"{key}: {strip_html(val)}")

        desc_text = strip_html(description_html) if isinstance(description_html, str) else ""
        req_text = "\n".join([p for p in requirements_parts if p]).strip()
        # If detail stores rich text objects
        if detail and not desc_text:
            for k, v in detail.items():
                if isinstance(v, str) and ("شرح" in k or "description" in k.lower()) and len(v) > 40:
                    desc_text = strip_html(v)
                    break

        job_id = post.get("id")
        title = post.get("title") or ""
        # Build public URL pattern used by site
        slug = re.sub(r"\s+", "-", title.strip())[:80]
        url = f"https://jobvision.ir/jobs/{job_id}"

        loc_parts = [
            province.get("titleFa") or province.get("title"),
            city.get("titleFa") or city.get("title"),
        ]
        location_str = "، ".join([p for p in loc_parts if p])

        return {
            "id": job_id,
            "title": title,
            "company": company.get("nameFa") or company.get("nameEn") or company.get("name"),
            "company_id": company.get("id"),
            "location": location_str or None,
            "is_remote": props.get("isRemote"),
            "seniority": seniority.get("titleFa") or seniority.get("titleEn"),
            "employment_type": work_type.get("titleFa") or work_type.get("titleEn"),
            "salary": salary.get("titleFa") or salary.get("titleEn"),
            "salary_min": salary.get("min"),
            "salary_max": salary.get("max"),
            "categories": [
                {
                    "id": c.get("id"),
                    "title_fa": c.get("titleFa"),
                    "title_en": c.get("titleEn"),
                }
                for c in cats
            ],
            "skills": [s for s in skills if s],
            "software_requirements": software_requirements,
            "requirements_text": req_text or None,
            "description_excerpt": (desc_text[:1200] if desc_text else None),
            "description_full": desc_text or None,
            "description_raw_html": description_html if isinstance(description_html, str) else None,
            "experience_years": props.get("requiredRelatedExperienceYears"),
            "industry": (post.get("industry") or {}).get("titleFa"),
            "activation_date": ((post.get("activationTime") or {}).get("date")),
            "url": url,
            "source_query": source_query,
            "scraped_at": now_iso(),
            "raw_list_properties": props,
        }


def collect_query(scraper: JobvisionScraper, body_base: dict, query_key: str, seen: set[str], progress: dict, max_pages: int = 8):
    collected = 0
    for page in range(1, max_pages + 1):
        if scraper.blocked or len(seen) >= TARGET_MAX:
            break
        body = dict(body_base)
        body.update({"page": page, "pageSize": PAGE_SIZE})
        print(f"[list] {query_key} page={page}")
        posts, total = scraper.list_jobs(body)
        print(f"  got {len(posts)} / total≈{total} | unique so far {len(seen)}")
        if not posts:
            break
        for post in posts:
            if scraper.blocked or len(seen) >= TARGET_MAX:
                break
            jid = str(post.get("id"))
            if jid in seen:
                continue
            detail = scraper.get_detail(jid)
            # save raw detail for IE later (optional small file)
            if detail:
                raw_path = RAW_DIR / f"{jid}.json"
                if not raw_path.exists():
                    raw_path.write_text(
                        json.dumps(detail, ensure_ascii=False), encoding="utf-8"
                    )
            obj = scraper.normalize(post, detail, query_key)
            append_job(obj)
            seen.add(jid)
            collected += 1
            progress["seen_ids"] = sorted(seen, key=lambda x: int(x) if x.isdigit() else x)
            progress["jobs_count"] = len(seen)
            save_progress(progress)
            if len(seen) >= TARGET_MIN and collected >= 25 and page >= 2:
                # allow moving to next category for diversity after soft threshold per query
                pass
        if len(posts) < PAGE_SIZE:
            break
        # diversity: don't pull huge from one category if we already have enough overall
        if len(seen) >= TARGET_MAX:
            break
    return collected


def main():
    print("Starting Jobvision scrape", now_iso())
    progress = load_progress()
    seen = load_seen_from_jsonl() | set(map(str, progress.get("seen_ids") or []))
    scraper = JobvisionScraper()
    queries_done = set(progress.get("queries_done") or [])

    # Category sweeps
    for slug, label in IT_CATEGORIES:
        if scraper.blocked or len(seen) >= TARGET_MAX:
            break
        qkey = f"category:{slug}"
        if qkey in queries_done and len(seen) >= TARGET_MIN:
            continue
        n = collect_query(
            scraper,
            {"jobCategoryUrlTitle": slug},
            qkey,
            seen,
            progress,
            max_pages=6 if slug in ("developer", "network", "data-science") else 3,
        )
        queries_done.add(qkey)
        progress["queries_done"] = sorted(queries_done)
        save_progress(progress)
        print(f"  category {slug} new≈{n}")

    # Keyword sweeps for more breadth
    for kw in KEYWORDS:
        if scraper.blocked or len(seen) >= TARGET_MAX:
            break
        qkey = f"keyword:{kw}"
        if qkey in queries_done:
            continue
        n = collect_query(
            scraper,
            {"keyword": kw},
            qkey,
            seen,
            progress,
            max_pages=3,
        )
        queries_done.add(qkey)
        progress["queries_done"] = sorted(queries_done)
        save_progress(progress)
        print(f"  keyword {kw} new≈{n}")

    # Summary
    jobs = []
    if JOBS_PATH.exists():
        with JOBS_PATH.open(encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    try:
                        jobs.append(json.loads(line))
                    except json.JSONDecodeError:
                        pass
    # dedupe file by id (keep last)
    by_id = {}
    for j in jobs:
        by_id[str(j.get("id"))] = j
    jobs = list(by_id.values())
    # rewrite deduped
    with JOBS_PATH.open("w", encoding="utf-8") as f:
        for j in jobs:
            f.write(json.dumps(j, ensure_ascii=False) + "\n")

    cats = {}
    seniors = {}
    companies = set()
    with_salary = 0
    with_desc = 0
    for j in jobs:
        for c in j.get("categories") or []:
            t = c.get("title_fa") or c.get("title_en") or "?"
            cats[t] = cats.get(t, 0) + 1
        s = j.get("seniority") or "?"
        seniors[s] = seniors.get(s, 0) + 1
        if j.get("company"):
            companies.add(j["company"])
        if j.get("salary"):
            with_salary += 1
        if j.get("description_full") or j.get("requirements_text"):
            with_desc += 1

    summary = {
        "scraped_at": now_iso(),
        "jobs_count": len(jobs),
        "unique_companies": len(companies),
        "with_salary": with_salary,
        "with_description_or_requirements": with_desc,
        "categories_top": sorted(cats.items(), key=lambda x: -x[1])[:20],
        "seniority_counts": seniors,
        "blocked": scraper.blocked,
        "target_min": TARGET_MIN,
        "queries_done": sorted(queries_done),
        "sample_titles": [j.get("title") for j in jobs[:8]],
    }
    SUMMARY_PATH.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print("DONE", json.dumps(summary, ensure_ascii=False, indent=2)[:800])


if __name__ == "__main__":
    main()
