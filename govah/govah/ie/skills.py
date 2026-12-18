from __future__ import annotations

import math
import re
from collections import Counter, defaultdict
from typing import Iterable

from govah.ie.schema import SkillMention

# Canonical skill → aliases (fa/en, common job-ad variants)
ALIAS_CATALOG: dict[str, list[str]] = {
    "python": ["python", "پایتون", "py", "django rest", "flask"],
    "java": ["java", "جاوا"],
    "javascript": ["javascript", "js", "جاوااسکریپت", "جاوا اسکریپت", "es6"],
    "typescript": ["typescript", "ts"],
    "c++": ["c++", "cpp", "سی پلاس پلاس", "c/c++"],
    "c#": ["c#", "csharp", "سی شارپ"],
    "go": ["golang", "go lang", "گولنگ"],
    "rust": ["rust"],
    "php": ["php", "laravel"],
    "sql": [
        "sql",
        "mysql",
        "postgresql",
        "postgres",
        "microsoft sql server",
        "sql server",
        "oracle",
        "پایگاه داده",
    ],
    "mongodb": ["mongodb", "mongo"],
    "redis": ["redis"],
    "docker": ["docker", "داکر", "container"],
    "kubernetes": ["kubernetes", "k8s", "کوبرنتیز", "کوبرنتیس"],
    "git": ["git", "گیت", "github", "gitlab"],
    "linux": ["linux", "لینوکس", "bash", "shell"],
    "react": ["react", "reactjs", "ریکت", "next.js", "nextjs"],
    "vue": ["vue", "vuejs", "nuxt"],
    "angular": ["angular"],
    "nodejs": ["node", "nodejs", "node.js", "express"],
    "django": ["django"],
    "fastapi": ["fastapi", "fast api"],
    "spring": ["spring", "spring boot", "springboot"],
    ".net": [".net", ".net core", "dotnet", "asp.net", "aspnet"],
    "machine_learning": [
        "machine learning",
        "ml",
        "یادگیری ماشین",
        "ماشین لرنینگ",
        "deep learning",
        "یادگیری عمیق",
        "pytorch",
        "tensorflow",
        "scikit",
        "sklearn",
    ],
    "nlp": ["nlp", "پردازش زبان", "natural language", "transformers", "llm"],
    "computer_vision": [
        "computer vision",
        "opencv",
        "بینایی ماشین",
        "بینایی کامپیوتر",
    ],
    "data_science": [
        "data science",
        "علم داده",
        "دیتاساینس",
        "data analysis",
        "pandas",
        "numpy",
        "power bi",
        "tableau",
    ],
    "algorithms": ["algorithms", "الگوریتم", "ساختمان داده", "data structures"],
    "networks": ["networking", "شبکه", "network", "ccna", "tcp/ip"],
    "security": [
        "security",
        "امنیت",
        "cyber",
        "pentest",
        "owasp",
        "appsec",
    ],
    "devops": ["devops", "ci/cd", "jenkins", "gitlab ci", "terraform", "ansible", "site reliability"],
    "cloud": ["aws", "azure", "gcp", "cloud", "ابر"],
    "kafka": ["kafka", "apache kafka"],
    "android": ["android", "اندروید", "kotlin"],
    "ios": ["ios", "swift"],
    "flutter": ["flutter", "فلاتر", "dart"],
    "ui_ux": ["ui/ux", "ui ux", "figma", "adobe xd", "طراحی رابط", "user experience"],
    "matlab": ["matlab", "متلب"],
    "elasticsearch": ["elasticsearch", "elastic"],
    "graphql": ["graphql"],
    "microservices": ["microservices", "microservice", "میکروسرویس"],
    "rabbitmq": ["rabbitmq", "amqp"],
    "spark": ["spark", "apache spark", "pyspark"],
    "hadoop": ["hadoop"],
    "selenium": ["selenium", "cypress", "playwright"],
}

ROLE_ALIASES: dict[str, list[str]] = {
    "backend": [
        "backend",
        "back-end",
        "back end",
        "بک‌اند",
        "بک اند",
        "بکند",
        "server side",
        "api developer",
        "توسعه دهنده بک",
    ],
    "frontend": [
        "frontend",
        "front-end",
        "front end",
        "فرانت",
        "فرانت‌اند",
        "ui developer",
        "توسعه دهنده فرانت",
    ],
    "fullstack": [
        "fullstack",
        "full-stack",
        "full stack",
        "فول استک",
        "فول‌استک",
    ],
    "mobile": ["android", "ios", "mobile", "موبایل", "flutter", "react native"],
    "data": [
        "data scientist",
        "data science",
        "data analyst",
        "علم داده",
        "دیتا",
        "bi ",
        "business intelligence",
        "تحلیلگر داده",
    ],
    "ml": [
        "machine learning",
        "ml engineer",
        "deep learning",
        "یادگیری ماشین",
        "ai engineer",
        "هوش مصنوعی",
        "artificial intelligence",
    ],
    "devops": ["devops", "sre", "platform", "site reliability", "infra", "زیرساخت"],
    "qa": ["qa", "test", "تست نرم", "quality assurance", "automation test", "تستر"],
    "security": ["security", "امنیت", "soc", "appsec", "cyber"],
    "embedded": ["embedded", "firmware", "نهفته", "iot", "ریزپردازنده"],
    "product": ["product manager", "product owner", "مدیر محصول", "محصول"],
    "ui_ux": ["ui", "ux", "طراح رابط", "product designer", "طراح محصول"],
}

# Soft skill-level tags sometimes attached in JobVision: "Python (پیشرفته)"
_LEVEL_RE = re.compile(
    r"\((?:مقدماتی|متوسط|پیشرفته|junior|mid|senior|advanced|beginner)\)",
    re.I,
)


def _norm_skill(raw: str) -> str:
    s = (raw or "").strip()
    s = _LEVEL_RE.sub("", s)
    s = re.sub(r"\([^)]*\)", "", s).strip()
    return s.lower()


def build_alias_index(catalog: dict[str, list[str]] | None = None) -> dict[str, str]:
    catalog = catalog or ALIAS_CATALOG
    index: dict[str, str] = {}
    for canonical, aliases in catalog.items():
        index[canonical.lower()] = canonical
        for a in aliases:
            index[a.lower()] = canonical
    return index


def canonicalize_skill(raw: str, alias_index: dict[str, str] | None = None) -> str:
    alias_index = alias_index or build_alias_index()
    n = _norm_skill(raw)
    if n in alias_index:
        return alias_index[n]
    # prefer longer alias matches
    for key, canon in sorted(alias_index.items(), key=lambda x: -len(x[0])):
        if len(key) >= 3 and key in n:
            return canon
    return n or raw.strip()


def _job_text_blob(job: dict) -> str:
    parts = [
        str(job.get("title") or ""),
        str(job.get("description_excerpt") or ""),
        str(job.get("description_full") or ""),
        str(job.get("requirements") or ""),
        str(job.get("requirements_text") or ""),
        str(job.get("requirements_raw_for_ie") or ""),
        " ".join(str(x) for x in (job.get("software_requirements") or [])),
        " ".join(str(x) for x in (job.get("skills") or [])),
        " ".join(str(x) for x in (job.get("categories") or [])),
    ]
    return " ".join(parts).lower()


def extract_skills_heuristic(job: dict, alias_index: dict[str, str] | None = None) -> list[SkillMention]:
    """Dictionary / alias scan (weak IE / fallback)."""
    alias_index = alias_index or build_alias_index()
    mentions: list[SkillMention] = []
    seen: set[str] = set()
    for raw in job.get("skills") or []:
        canon = canonicalize_skill(raw, alias_index)
        if not canon or canon in seen:
            continue
        # drop ultra-short noise tokens that aren't catalogued
        if len(canon) < 2:
            continue
        seen.add(canon)
        mentions.append(
            SkillMention(
                canonical=canon,
                raw=str(raw),
                aliases=ALIAS_CATALOG.get(canon, []),
                job_id=job.get("id"),
                job_title=job.get("title"),
            )
        )
    blob = _job_text_blob(job)
    # scan catalog aliases in body (word-ish boundary for latin; substring for fa)
    # skip ultra-short / ambiguous aliases in free text (they remain OK via skills[] field)
    _TEXT_SKIP = {"ml", "bi ", "ai", "qa", "go", "ts", "js", "py", "ui", "ux"}
    for key, canon in sorted(alias_index.items(), key=lambda x: -len(x[0])):
        if len(key) < 3 or canon in seen or key in _TEXT_SKIP:
            continue
        if re.search(r"[\u0600-\u06FF]", key):
            hit = key in blob
        else:
            hit = bool(re.search(rf"(?<![a-z0-9+.#]){re.escape(key)}(?![a-z0-9+.#])", blob))
        if hit:
            seen.add(canon)
            mentions.append(
                SkillMention(
                    canonical=canon,
                    raw=key,
                    aliases=ALIAS_CATALOG.get(canon, []),
                    job_id=job.get("id"),
                    job_title=job.get("title"),
                )
            )
    return mentions


def extract_skills_ml(job: dict, alias_index: dict[str, str] | None = None) -> list[SkillMention] | None:
    """BIO CRF spans + structured skills[] + catalog text scan (union for recall)."""
    try:
        from govah.ie.models.skill_tagger import get_cached_skill_crf_model
    except Exception:
        return None
    model = get_cached_skill_crf_model()
    if model is None:
        return None

    alias_index = alias_index or build_alias_index()
    # Start from heuristic (skills field + alias scan), then add CRF-only finds.
    mentions = extract_skills_heuristic(job, alias_index=alias_index)
    seen = {m.canonical for m in mentions}

    blob = _job_text_blob(job)
    for span in model.extract_spans(blob):
        canon = canonicalize_skill(span.canonical, alias_index)
        if not canon or canon in seen or len(canon) < 2:
            continue
        seen.add(canon)
        mentions.append(
            SkillMention(
                canonical=canon,
                raw=span.raw,
                aliases=ALIAS_CATALOG.get(canon, []),
                job_id=job.get("id"),
                job_title=job.get("title"),
            )
        )
    return mentions


def extract_skills_from_job(
    job: dict,
    alias_index: dict[str, str] | None = None,
    prefer_ml: bool = True,
) -> list[SkillMention]:
    """Default: CRF skill tagger if trained model exists, else dictionary heuristics."""
    if prefer_ml:
        ml = extract_skills_ml(job, alias_index=alias_index)
        if ml is not None:
            return ml
    return extract_skills_heuristic(job, alias_index=alias_index)


def role_bucket(title: str) -> str:
    t = (title or "").lower().replace("\u200c", " ")
    scored: list[tuple[int, str]] = []
    for bucket, keys in ROLE_ALIASES.items():
        for k in keys:
            if k.lower() in t:
                scored.append((len(k), bucket))
                break
    if scored:
        scored.sort(reverse=True)
        return scored[0][1]
    return "other"


def resolve_role_query(query: str, available_roles: Iterable[str]) -> str | None:
    """Map free-text role query to a bucket present in the index."""
    roles = set(available_roles)
    nq = (query or "").strip().lower().replace("\u200c", " ")
    if not nq:
        return None
    if nq in roles:
        return nq
    for role in roles:
        if nq in role or role in nq:
            return role
    for bucket, keys in ROLE_ALIASES.items():
        if bucket not in roles:
            continue
        if any(k.lower() in nq or nq in k.lower() for k in keys):
            return bucket
        if nq == bucket:
            return bucket
    short = {
        "بک": "backend",
        "فرانت": "frontend",
        "دیتا": "data",
        "یادگیری": "ml",
        "هوش": "ml",
        "امنیت": "security",
        "موبایل": "mobile",
        "تست": "qa",
        "محصول": "product",
        "فول": "fullstack",
        "دواپس": "devops",
    }
    for k, v in short.items():
        if k in nq and v in roles:
            return v
    return None


def build_role_skill_index(jobs: Iterable[dict]) -> dict:
    """Aggregate skills by role with TF and document-frequency weights."""
    alias_index = build_alias_index()
    role_skills: dict[str, Counter] = defaultdict(Counter)
    role_jobs: dict[str, int] = Counter()
    skill_jobs: Counter = Counter()
    skill_roles: dict[str, set[str]] = defaultdict(set)
    skill_co: Counter = Counter()  # (a,b) co-occurrence within jobs
    jobs_with_skills = 0
    n_jobs = 0
    skill_from_field = 0
    skill_from_text = 0

    for job in jobs:
        n_jobs += 1
        role = role_bucket(job.get("title") or "")
        role_jobs[role] += 1
        field_skills = {canonicalize_skill(s, alias_index) for s in (job.get("skills") or [])}
        seen_in_job: set[str] = set()
        mentions = extract_skills_from_job(job, alias_index)
        if mentions:
            jobs_with_skills += 1
        for m in mentions:
            role_skills[role][m.canonical] += 1
            if m.canonical not in seen_in_job:
                skill_jobs[m.canonical] += 1
                skill_roles[m.canonical].add(role)
                seen_in_job.add(m.canonical)
            if m.canonical in field_skills or any(
                canonicalize_skill(m.raw, alias_index) == m.canonical for _ in [0]
            ):
                if m.raw in [str(x) for x in (job.get("skills") or [])] or m.canonical in {
                    canonicalize_skill(x, alias_index) for x in (job.get("skills") or [])
                }:
                    skill_from_field += 1
                else:
                    skill_from_text += 1
            else:
                skill_from_text += 1
        # pairwise co-occurrence
        ordered = sorted(seen_in_job)
        for i, a in enumerate(ordered):
            for b in ordered[i + 1 :]:
                skill_co[(a, b)] += 1

    roles_out = {}
    for role in sorted(role_jobs.keys()):
        skills_ranked = []
        for skill, count in role_skills[role].most_common(60):
            df = skill_jobs[skill] or 1
            weight = round(count * math.log(1 + n_jobs / df), 3)
            # role specificity: rarer across roles → higher
            n_roles = len(skill_roles.get(skill, []))
            specificity = round(1.0 / max(1, n_roles), 3)
            skills_ranked.append(
                {
                    "skill": skill,
                    "count": count,
                    "weight": weight,
                    "n_roles": n_roles,
                    "specificity": specificity,
                    "role_score": round(weight * (0.7 + 0.3 * specificity), 3),
                }
            )
        skills_ranked.sort(key=lambda x: (-x["role_score"], -x["count"], x["skill"]))
        roles_out[role] = {
            "n_jobs": role_jobs[role],
            "skills": skills_ranked[:40],
            "top_skill_names": [s["skill"] for s in skills_ranked[:12]],
        }

    top_pairs = [
        {"a": a, "b": b, "count": c}
        for (a, b), c in skill_co.most_common(40)
    ]

    return {
        "alias_catalog": ALIAS_CATALOG,
        "role_aliases": ROLE_ALIASES,
        "n_jobs": n_jobs,
        "n_jobs_with_skills": jobs_with_skills,
        "skill_mention_stats": {
            "from_skills_field_approx": skill_from_field,
            "from_text_scan_approx": skill_from_text,
        },
        "roles": roles_out,
        "global_skills": [
            {
                "skill": s,
                "count": c,
                "idf": round(math.log(1 + n_jobs / c), 3),
                "roles": sorted(skill_roles.get(s, [])),
            }
            for s, c in skill_jobs.most_common(100)
        ],
        "skill_cooccurrence_top": top_pairs,
    }


def match_professor_to_role(
    card: dict,
    role: str,
    role_index: dict,
    course_skill_hints: dict[str, list[str]],
) -> dict:
    """Ranking/matching signal between one professor card and a role profile."""
    roles = role_index.get("roles") or {}
    info = roles.get(role) or {}
    role_skills = [s["skill"] for s in info.get("skills", [])[:20]]
    skill_weights = {s["skill"]: float(s.get("role_score") or s.get("weight") or 1) for s in info.get("skills", [])[:20]}

    score = 0.0
    overlaps: list[str] = []
    course_hits: list[str] = []
    reasons: list[str] = []

    def _norm(s: str) -> str:
        return re.sub(r"\s+", " ", (s or "").replace("\u200c", " ")).strip().lower()

    for course in card.get("courses") or []:
        cn = _norm(course)
        for theme, hinted in course_skill_hints.items():
            if _norm(theme)[:4] in cn or _norm(theme) in cn:
                hit = [s for s in hinted if s in role_skills]
                if hit:
                    w = sum(skill_weights.get(s, 1.0) for s in hit)
                    score += 1.0 + 0.25 * w
                    overlaps.extend(hit)
                    course_hits.append(course)
                    reasons.append(f"{course} ~ {','.join(hit)}")

    pol = card.get("polarity_counts") or {}
    score += 0.1 * pol.get("positive", 0) - 0.05 * pol.get("negative", 0)
    score -= 0.12 * int(card.get("contradict_pairs") or 0)
    hints = card.get("assessment_hints") or {}
    if hints.get("workload_level") == "heavy" and role in {"backend", "fullstack", "ml", "devops"}:
        score += 0.25
        reasons.append("workload_heavy_signal")
    if hints.get("project_heavy") and role in {"backend", "fullstack", "mobile", "ml"}:
        score += 0.2
        reasons.append("project_heavy_signal")

    # coverage penalty: thin evidence is less trustworthy for ranking
    tier = card.get("coverage_tier") or "unknown"
    if tier == "thin":
        score *= 0.75
        reasons.append("thin_coverage_penalty")
    elif tier == "none":
        score = 0.0
        reasons.append("no_reviews")

    return {
        "professor": card.get("professor"),
        "role": role,
        "score": round(score, 3),
        "overlapping_skills": sorted(set(overlaps)),
        "course_hits": sorted(set(course_hits)),
        "reasons": reasons[:8],
    }
