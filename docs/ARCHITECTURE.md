# معماری پروژه

## کل ماجرا تو یه نگاه

```text
govah_data/ (همه‌ش داخل ریپوئه)
  ├─ ostadio/ + telegram/ ──► combined_reviews/all_cs_reviews.jsonl (174)
  ├─ faculty_official.json ──► faculty_roster.json (32)
  └─ jobvision/jobs.jsonl (220) + raw_pages/ (پاسخ خام)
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

## هر فایل چیکار می‌کنه؟

| مسیر | کارش |
|---|---|
| `govah/govah/paths.py` | مسیرهای پروژه + `rel_to_project` برای اینکه مسیرها نسبی ذخیره بشن |
| `govah/govah/data/loaders.py` | خوندن نظرات ترکیبی، roster و آگهی‌ها |
| `govah/govah/ie/names.py` | نرمال‌سازی فارسی و fuzzy matching اسم استادها |
| `govah/govah/ie/schema.py` | dataclassهای `ReviewClaim` و بقیه ساختارها |
| `govah/govah/ie/claims.py` | استخراج claim: `extract_claims_ml` (+ `enrich_with_cues`)، `extract_claims_heuristic`، `extract_claims` (انتخاب مسیر)، assessment cues و LLM اختیاری |
| `govah/govah/ie/cards.py` | ساخت کارت استاد + پیدا کردن تناقض/تأیید |
| `govah/govah/ie/skills.py` | alias catalog، استخراج مهارت (ML/heuristic)، نقشهٔ نقش‌ها، `resolve_role_query` و `role_bucket` |
| `govah/govah/ie/pipeline.py` | اجرای کامل build و نوشتن آرتیفکت‌ها + `pipeline_summary.json` |
| `govah/govah/ie/models/review_clf.py` | wrapper مدل TF-IDF + LinearSVC (پیش‌بینی در سطح جمله) |
| `govah/govah/ie/models/skill_tagger.py` | wrapper مدل CRF |
| `govah/govah/ml/prepare_review_data.py` | ساخت silver و split قطعی با sha256؛ خروجی تو `eval/datasets/` |
| `govah/govah/ml/train_review_ie.py` | train مدل نظرات + گزارش متریک روی val/test |
| `govah/govah/ml/train_skill_crf.py` | train مدل CRF مهارت + گزارش متریک |
| `govah/govah/ml/train_all.py` | اجرای هر دو train |
| `govah/govah/ml/skill_features.py` | ویژگی‌های توکن برای CRF |
| `govah/govah/online/query.py` | `GovahIndex`: بارگذاری آرتیفکت‌ها و جواب دادن به step1/step2/rank/conflicts/coverage |
| `govah/govah/api/app.py` | FastAPI endpoints |
| `govah/govah/cli/main.py` | CLI با Typer |
| `govah/eval/run_eval.py` | ارزیابی مستقل روی test/val و skill gold |

## Step 1 (نظرات) چطور کار می‌کنه؟

1. `load_combined_reviews` نظرات ترکیبی (۱۷۴ ردیف) رو می‌خونه.
2. تو `build`، برای هر نظر `extract_claims` صدا زده می‌شه:
   - پیش‌فرض: `extract_claims_ml` با `enrich_with_cues=True` (حالت hybrid) — مدل aspect و polarity رو پیش‌بینی می‌کنه و اگه مدل جنبه‌ای رو جا انداخت، aspectهای regex به همون span اضافه می‌شن؛ ولی polarity از خود مدل میاد.
   - `enrich_with_cues=False` همون `ml_pure`ه.
   - اگه مدل نبود یا `--no-ml` دادیم، می‌ره سراغ `extract_claims_heuristic`.
3. `cards.py` claimها رو به کارت استاد تبدیل می‌کنه و جفت‌های support/contradict رو درمی‌آره.
4. `GovahIndex` کارت‌ها، claimها و conflicts رو برای query و API سرو می‌کنه.

## Step 2 (مهارت‌ها) چطور کار می‌کنه؟

1. `load_jobs` آگهی‌های JobVision رو می‌خونه (`jobs.jsonl`، ۲۲۰ تا).
2. `extract_skills_from_job(job, prefer_ml=True)` مدل CRF رو روی متن آگهی اجرا می‌کنه و اگه مدل نبود می‌ره سراغ heuristic.
3. `role_skill_index` مهارت‌ها رو بر اساس نقش (backend, frontend, ml, data, devops, ...) وزن‌دهی می‌کنه؛ `resolve_role_query` هم اسم فارسی/انگلیسی نقش رو resolve می‌کنه.
4. `elective_rank_stub` هنوز یه stub اولیه‌ست برای رتبه‌بندی درس‌های انتخابی.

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

| Endpoint | کارش |
|---|---|
| `GET /health` | وضعیت و شمارش‌ها |
| `GET /step1/professor?q=` | کارت شواهد استاد |
| `GET /step2/role?q=` | مهارت‌های نقش |
| `GET /elective/rank?role=` | رتبه‌بندی stub |
| `GET /conflicts?q=` | لیست تناقض/تأییدها |
| `GET /professors` | لیست استادها |
| `GET /coverage` | پوشش roster |

## مسیرها و آرتیفکت‌ها

- هر مسیری که تو JSONها ذخیره می‌شه **نسبی به `govah/`**ه (مثل `artifacts/models/review_ie.joblib`) و با `paths.rel_to_project` ساخته می‌شه.
- خروجی‌های قدیمی تو `docs/legacy/` و `docs/reports/` نگه داشته شدن و کد اصلاً نمی‌خونتشون.

## وابستگی بیرونی

تو مسیر عادی هیچ فراخوانی شبکه‌ای نداریم. LLM فقط وقتی فعال می‌شه که `--llm` بدی و `GOVAH_LLM_API_KEY` یا `OPENAI_API_KEY` ست شده باشه؛ تو eval و pipeline فعلی `llm_used=false`ه.
