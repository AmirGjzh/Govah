# Govah

یه سیستم ساده برای پروژهٔ Govah که آفلاین کار می‌کنه (به LLM ابری نیاز نداره):

1. **Step 1** — از نظرهای دانشجوها دربارهٔ استادهای کامپیوتر (Ostadio + تلگرام) شواهد درمیاره و با roster رسمی دانشکده تطبیق می‌ده
2. **Step 2** — از آگهی‌های JobVision مهارت‌های هر نقش رو درمیاره و استاد رو به نقش‌ها نزدیک می‌کنه

**هستهٔ IE با مدل supervised آموزش‌دیده انجام می‌شه، نه if/else خالی:**

- نظرات: `TF-IDF (word+char) + LinearSVC` برای تشخیص aspect و polarity در سطح جمله (برچسب‌های silver + gold)
- آگهی‌ها: `CRF BIO` برای span مهارت‌ها (distant supervision از `skills[]` جاب‌ویژن)
- هیوریستیک فقط برای ساختن برچسب silver و fallback وقتی مدل نیست استفاده می‌شه
- یه مسیر LLM ابری هم پشت `build --llm` + API key هست، ولی تو مسیر عادی استفاده نمی‌شه

> نسخهٔ پکیج: `0.2.0`. مستندات تحویل تو `../docs/`ه؛ از `../docs/HANDOFF.md` شروع کن.

## ساختار

```
govah/                 # ریشهٔ پروژهٔ پایتون
  govah/               # پکیج: data, ie, ml, online, api, cli
  artifacts/           # models/ + precomputed/ + metrics.json
  eval/                # gold_samples.json, skill_gold_samples.json, datasets/, run_eval.py, baseline_v0.2.0.json
  tests/               # تست‌های pytest (۳۶ تا)
  requirements.txt     # وابستگی‌های اصلی + تست
  requirements.lock    # نسخه‌های تست‌شده (snapshot محیط تحویل)
../govah_data/         # دادهٔ خام + اسکریپت‌های جمع‌آوری
../docs/               # مستندات تحویل: معماری، داده، eval، رودمپ
```

## راه‌اندازی

```bash
# از ریشهٔ ریپو (بدون نیاز به make)
bash scripts/setup.sh
source .venv/bin/activate
```

یا دستی:

```bash
cd govah
python -m pip install -r requirements.txt
```

## train مدل‌ها (روی CPU، قطعی)

```bash
python -m govah.cli.main train
# یا: python -m govah.ml.train_all
```

خروجی‌ها:

- `artifacts/models/review_ie.joblib`
- `artifacts/models/skill_crf.joblib`
- `artifacts/models/train_metrics.json`
- `eval/datasets/*` (train/val/test/silver + `review_split_manifest.json`)

## build (پیش‌فرض با مدل‌های trainشده)

```bash
python -m govah.cli.main build
# فقط هیوریستیک:
python -m govah.cli.main build --no-ml
# تست سریع با ۱۰ آگهی:
python -m govah.cli.main build --job-limit 10
```

## CLI

```bash
python -m govah.cli.main step1 "قوامی"
python -m govah.cli.main step2 "بک"
python -m govah.cli.main conflicts "ناوی"
python -m govah.cli.main rank backend
python -m govah.cli.main coverage
python -m govah.cli.main serve
```

## تست و eval

```bash
python -m pytest -q
python eval/run_eval.py
```

تست‌های مربوط به مدل فقط وقتی artifactها نباشن skip می‌شن. بعد از یه بار `train` محلی، همه‌چیز آفلاین کار می‌کنه.

Eval سه حالت `ml_pure`، `hybrid` و `heuristic` رو جدا روی test واقعی (`eval/datasets/review_test.jsonl`) گزارش می‌ده و `eval/eval_report.json` + `artifacts/metrics.json` رو می‌سازه. تعریف متریک‌ها و عددهای baseline تو `../docs/EVAL.md`ه و وضعیت/کارهای بعدی تو `../docs/HANDOFF.md` و `../docs/ROADMAP.md`.

## چرا فقط هیوریستیک نه؟

لیست cueهای regex IE ضعیفیه: روی کلمه‌ها بدون یادگیری مرز تصمیم گیر می‌کنه، paraphrase رو از دست می‌ده و claimهای neutral الکی زیاد می‌سازه. مسیر ML از silver + gold یاد می‌گیره و با F1/accuracy روی test واقعی سنجیده می‌شه. البته تو test کوچیک فعلی heuristic تو aspect micro-F1 هنوز جلوتره (0.7568 در برابر 0.7013) ولی تو polarity macro-F1 عقب‌تره (0.4468 در برابر 0.5852)؛ برای همین اولین اولویت تیم بزرگ‌کردن goldه (ببین `../docs/ROADMAP.md`).
