# -*- coding: utf-8 -*-
import json
import re
from datetime import datetime, timezone
from html import unescape
from pathlib import Path

base = Path(__file__).resolve().parent


def strip_html(html):
    if not html:
        return ""
    text = re.sub(r"<br\s*/?>", "\n", html, flags=re.I)
    text = re.sub(r"</p>", "\n", text, flags=re.I)
    text = re.sub(r"<[^>]+>", " ", text)
    text = unescape(text)
    text = re.sub(r"\s+\n", "\n", text)
    text = re.sub(r"[ \t]+", " ", text)
    return text.strip()


jobs = []
for line in (base / "jobs.jsonl").read_text(encoding="utf-8").splitlines():
    if line.strip():
        jobs.append(json.loads(line))

enriched = 0
for j in jobs:
    raw_path = base / "raw_pages" / f"{j['id']}.json"
    if not raw_path.exists():
        continue
    detail = json.loads(raw_path.read_text(encoding="utf-8"))
    skills = []
    software = []
    for item in detail.get("softwareRequirements") or []:
        if not isinstance(item, dict):
            continue
        soft = item.get("software") or {}
        skill = item.get("skill") or {}
        name = soft.get("titleFa") or soft.get("titleEn") or soft.get("title")
        level = skill.get("titleFa") or skill.get("titleEn")
        if name:
            software.append({"name": name, "level": level})
            skills.append(f"{name}" + (f" ({level})" if level else ""))
    req_parts = []
    for key in ("requiredKnowledge", "requirements", "jobRequirements"):
        val = detail.get(key)
        if isinstance(val, str) and val.strip():
            req_parts.append(strip_html(val))
        elif isinstance(val, list):
            for it in val:
                if isinstance(it, dict):
                    req_parts.append(
                        it.get("titleFa") or it.get("title") or it.get("titleEn") or ""
                    )
                elif isinstance(it, str):
                    req_parts.append(it)
    for key in ("academicRequirements", "languageRequirements", "requiredAcademicHistory"):
        val = detail.get(key)
        if isinstance(val, list) and val:
            bits = []
            for it in val:
                if isinstance(it, dict):
                    bits.append(
                        it.get("titleFa")
                        or it.get("title")
                        or it.get("titleEn")
                        or json.dumps(it, ensure_ascii=False)
                    )
                else:
                    bits.append(str(it))
            if bits:
                req_parts.append(key + ": " + " | ".join(bits))
    desc = strip_html(detail.get("description") or "")
    if desc:
        j["description_full"] = desc
        j["description_excerpt"] = desc[:1200]
        j["description_raw_html"] = detail.get("description")
    if software:
        j["software_requirements"] = software
    if skills:
        j["skills"] = skills
    req = "\n".join([p for p in req_parts if p]).strip()
    if req:
        j["requirements_text"] = req
    j["requirements_raw_for_ie"] = "\n\n".join(
        [
            x
            for x in [
                req,
                ("Skills: " + ", ".join(skills)) if skills else "",
                desc,
            ]
            if x
        ]
    )
    enriched += 1

with (base / "jobs.jsonl").open("w", encoding="utf-8") as f:
    for j in jobs:
        f.write(json.dumps(j, ensure_ascii=False) + "\n")

cats = {}
seniors = {}
companies = set()
with_salary = 0
with_skills = 0
with_req = 0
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
    if j.get("skills"):
        with_skills += 1
    if j.get("requirements_text") or j.get("description_full"):
        with_req += 1

summary = {
    "scraped_at": jobs[0].get("scraped_at") if jobs else None,
    "enriched_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    "jobs_count": len(jobs),
    "unique_companies": len(companies),
    "with_salary": with_salary,
    "with_skills": with_skills,
    "with_description_or_requirements": with_req,
    "categories_top": sorted(cats.items(), key=lambda x: -x[1])[:20],
    "seniority_counts": seniors,
    "sample_titles": [j.get("title") for j in jobs[:10]],
}
(base / "jobs_summary.json").write_text(
    json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
)
print("enriched", enriched, "with_skills", with_skills)
print("sample skills", (jobs[0].get("skills") or [])[:8])
