# معماری Govah

## نمای کلی

```text
govah_data/ (خام)
  ├─ ostadio/ + telegram/ ──► combined_reviews/all_cs_reviews.jsonl (174)
  ├─ faculty_official.json ──► faculty_roster.json (32)
  └─ jobvision/jobs.jsonl (220)
            │
            ▼
  ml/prepare_review_data.py ──► eval/datasets/review_{train,val,test,gold_all,silver}.jsonl
            │                     + review_split_manifest.json
            ▼
  ml/train_review_ie.py  ──► artifacts/models/review_ie.joblib
  ml/train_skill_crf.py  ──► artifacts/models/skill_crf.joblib
            │                     artifacts/models/train_metrics.json
            ▼
  ie/pipeline.py (build)
    ├─ ie/claims.py   ──► artifacts/precomputed/review_claims.jsonl (923)
    ├─ ie/cards.py    ──► artifacts/precomputed/professor_cards.json (36)
    ├─ ie/skills.py   ──► artifacts/precomputed/job_skills.json (211 jobs with skills)
    │                     + role_skill_index.json (12 roles)
    │                     + skill_aliases.json
    ├─ conflicts      ──► artifacts/precomputed/claim_conflicts.json (228 pairs)
    └─ coverage       ──► artifacts/precomputed/roster_coverage.json
            │
            ├──► online/query.py (GovahIndex) ──► CLI (cli/main.py) و API (api/app.py)
            └──► eval/run_eval.py ──► eval/eval_report.json + artifacts/metrics.json
```

## ماژول‌ها

| مسیر | نقش |
|---|---|
| `govah/govah/paths.py` | مسیرهای پروژه، `rel_to_project` برای ذخیرهٔ مسیرهای نسبی |
| `govah/govah/data/loaders.py` | خواندن نظرات ترکیبی، roster، آگهی‌ها |
| `govah/govah/ie/names.py` | نرمال‌سازی فارسی، fuzzy matching نام استاد |
| `govah/govah/ie/schema.py` | dataclassهای ReviewClaim و ساختارها |
| `govah/govah/ie/claims.py` | استخراج claim: `extract_claims_ml` (+ `enrich_with_cues`)، `extract_claims_heuristic`، `extract_claims` (انتخاب مسیر)، assessment cues، LLM اختیاری |
| `govah/govah/ie/cards.py` | ساخت کارت استاد و تشخیص تناقض/تأیید |
| `govah/govah/ie/skills.py` | alias catalog، استخراج مهارت (ML/heuristic)، نقشهٔ نقش‌ها، `resolve_role_query`, `role_bucket` |
| `govah/govah/ie/pipeline.py` | اجرای کامل build و نوشتن آرتیفکت‌ها؛ به‌روزرسانی `pipeline_summary.json` |
| `govah/govah/ie/models/review_clf.py` | wrapper مدل TF-IDF + LinearSVC (predict در سطح جمله) |
| `govah/govah/ie/models/skill_tagger.py` | wrapper مدل CRF |
| `govah/govah/ml/prepare_review_data.py` | ساخت silver و split قطعی (sha256)؛ خروجی‌ها در `eval/datasets/` |
| `govah/govah/ml/train_review_ie.py` | آموزش مدل نظرات + گزارش متریک روی val/test |
| `govah/govah/ml/train_skill_crf.py` | آموزش CRF BIO مهارت + گزارش متریک |
| `govah/govah/ml/train_all.py` | اجرای هر دو train |
| `govah/govah/ml/skill_features.py` | ویژگی‌های توکن برای CRF |
| `govah/govah/online/query.py` | `GovahIndex`: بارگذاری آرتیفکت‌ها، پاسخ به step1/step2/rank/conflicts/coverage |
| `govah/govah/api/app.py` | FastAPI endpoints |
| `govah/govah/cli/main.py` | CLI با Typer |
| `govah/eval/run_eval.py` | ارزیابی مستقل روی test/val و skill gold |

## جریان Step 1 (نظرات)

1. `load_combined_reviews` نظرات ترکیبی (۱۷۴ ردیف) را می‌خواند.
2. در `build`، برای هر نظر `extract_claims` صدا زده می‌شود:
   - پیش‌فرض: `extract_claims_ml` با `enrich_with_cues=True` (حالت hybrid) — مدل جنبه/قطبیت را پیش‌بینی می‌کند و در صورت کم‌گفتن مدل، aspectهای regex به همان span اضافه می‌شوند؛ قطبیت از مدل می‌آید.
   - `enrich_with_cues=False` = `ml_pure`.
   - fallback: `extract_claims_heuristic`.
3. `cards.py` claimها را به کارت استاد تجمیع می‌کند و جفت‌های support/contradict را می‌سازد.
4. `GovahIndex` کارت‌ها، claimها و conflicts را برای query/API سرو می‌کند.

## جریان Step 2 (مهارت‌ها)

1. `load_jobs` آگهی‌های JobVision را می‌خواند (`jobs.jsonl`، ۲۲۰ مورد).
2. `extract_skills_from_job(job, prefer_ml=True)` مدل CRF را روی متن آگهی اجرا می‌کند و در نبود مدل به heuristic برمی‌گردد.
3. `role_skill_index` مهارت‌ها را بر اساس نقش (backend, frontend, ml, data, devops, ...) وزن‌دهی می‌کند؛ `resolve_role_query` نام‌های فارسی/انگلیسی نقش را resolve می‌کند.
4. `elective_rank_stub` فعلاً یک stub اولیه برای رتبه‌بندی درس‌های انتخابی است.

## CLI

```bash
python -m govah.cli.main train
python -m govah.cli.main build [--no-ml] [--llm] [--job-limit N]
python -m govah.cli.main step1 "قوامی"
python -m govah.cli.main step2 "بک"
python -m govah.cli.main rank backend
python -m govah.cli.main conflicts [استاد]
python -m govah.cli.main coverage
python -m govah.cli.main serve [--host 127.0.0.1 --port 8000]
```

## API (FastAPI)

| Endpoint | توضیح |
|---|---|
| `GET /health` | وضعیت و شمارش‌ها |
| `GET /step1/professor?q=` | کارت شواهد استاد |
| `GET /step2/role?q=` | مهارت‌های نقش |
| `GET /elective/rank?role=` | رتبه‌بندی stub |
| `GET /conflicts?q=` | فهرست تناقض/تأییدها |
| `GET /professors` | فهرست استادها |
| `GET /coverage` | پوشش roster |

## آرتیفکت‌ها و مسیرها

- همهٔ مسیرهای ذخیره‌شده در JSONها **نسبی به `govah/`** هستند (مثل `artifacts/models/review_ie.joblib`) و با `paths.rel_to_project` ساخته می‌شوند.
- خروجی‌های قدیمی در `docs/legacy/` و `docs/reports/` نگه داشته شده‌اند و توسط کد خوانده نمی‌شوند.

## وابستگی‌های بیرونی

هیچ فراخوانی شبکه‌ای در مسیر پیش‌فرض نیست. LLM فقط وقتی فعال می‌شود که `--llm` داده شود و کلید `GOVAH_LLM_API_KEY` یا `OPENAI_API_KEY` وجود داشته باشد؛ در eval و pipeline فعلی `llm_used=false` است.
