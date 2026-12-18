# ارزیابی (Evaluation)

مرجع رسمی اعداد: `govah/eval/eval_report.json` و نسخهٔ یخ‌زده در `govah/eval/baseline_v0.2.0.json`.
کد: `govah/eval/run_eval.py`.

## اصول

1. **تست واقعی جدا از train است.** واحدهای test/val از نظر والد (review) جدا شده‌اند و متن کامل والدهای val/test از silver حذف شده است.
2. **هیچ تصمیمی روی test گرفته نمی‌شود.** انتخاب مدل/آستانه باید روی val باشد؛ test فقط برای گزارش نهایی.
3. **`gold_all` مرجع نیست.** در `train_metrics.json` عدد gold_all هست ولی چون ۴۱ واحد gold در train هم هستند، فقط diagnostic است.
4. **ML و heuristic جدا گزارش می‌شوند.** سه حالت:
   - `ml_pure`: فقط classifier؛ `enrich_with_cues=False`
   - `hybrid`: رفتار production؛ `enrich_with_cues=True` (aspectهای regex در صورت کم‌گفتن مدل اضافه می‌شوند، قطبیت از مدل)
   - `heuristic`: فقط regex
5. **latency** بعد از warm-up مدل اندازه‌گیری می‌شود (میلی‌ثانیه بر واحد، میانگین).

## Split نظرات

`govah/eval/datasets/review_split_manifest.json`:

| بخش | تعداد | توضیح |
|---|---:|---|
| gold reviews | 40 | `gold_samples.json` |
| gold sentence units | 85 | واحدهای ارزیابی |
| train_gold | 41 | ۴۱ واحد از والدهای train |
| train_silver | 511 | silver از نظرات غیر val/test |
| **train total** | **552** | 511 + 41 |
| **val** | **20** | والدها از silver حذف |
| **test** | **24** | والدها از silver حذف |

تقسیم با `sha256(parent_id:seed)` و `seed=42` انجام می‌شود؛ ترتیب والدها sorted است؛ خروجی مستقل از `PYTHONHASHSEED` و بین اجراها یکسان است (تست‌شده: دو بار اجرای `prepare_datasets` هش یکسان `45589f47d6e5f818…` داد).

## مترها

### Review (سطح جمله)
هر واحد gold می‌تواند چند aspect داشته باشد:

- **Aspect**: multi-label
  - `micro_f1`: F1 روی همهٔ خانه‌های ماتریس (اغلب متر اصلی)
  - `macro_f1`: میانگین F1 روی aspectهایی که support یا prediction دارند
  - `samples_f1`: میانگین F1 هر نمونه
  - `per_aspect`: precision/recall/F1/support برای هر aspect
- **Polarity**: تک‌برچسبی (`positive|negative|neutral|mixed`)
  - `accuracy`
  - `macro_f1`, `weighted_f1`, `per_label` (precision/recall/F1/support)

تبدیل خروجی claimها به پیش‌بینی واحد:
- aspect = مجموعهٔ aspectهای claimهای آن واحد (اگر خالی باشد `["other"]`)
- polarity = رای اکثریت claimها (اگر خالی باشد `neutral`)

### Skill
- `eval/skill_gold_samples.json` فقط ۳ آگهی دارد.
- متریک فعلی set-level precision/recall/F1 روی مجموعهٔ مهارت‌های canonical است، نه span-level.
- `role_bucket_accuracy`، `role_resolve_accuracy`، `alias_smoke_ok` هم گزارش می‌شوند.
- **این متریک‌ها smoke test هستند و برای نتیجه‌گیری علمی کافی نیستند.**

### Train metrics (CRF)
`train_metrics.json` → `skill_crf.metrics`: weighted/macro F1 روی برچسب‌های BIO `B-<skill>/I-<skill>/O` روی ۲۱ توالی test. به‌دلیل پراکندگی برچسب‌ها macro-F1 ≈ 0.27 است و معیار خوبی برای مقایسهٔ مدل‌ها نیست؛ ارزیابی span-level روی gold بزرگ‌تر جایگزین آن شود.

## Baseline v0.2.0

از `govah/eval/eval_report.json` (مدل‌های v0.2.0، `mode=offline_ml`، `llm_used=false`):

### Test (n=24)

| حالت | Aspect micro-F1 | Aspect macro-F1 | Aspect samples-F1 | Polarity acc | Polarity macro-F1 | Polarity weighted-F1 | Latency (ms/unit) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `ml_pure` | 0.7013 | 0.6561 | 0.6815 | 0.5833 | 0.5852 | 0.5907 | ~3.6 |
| `hybrid` | 0.7179 | 0.6649 | 0.6954 | 0.5833 | 0.5852 | 0.5907 | ~3.4 |
| `heuristic` | 0.7568 | 0.6857 | 0.7454 | 0.5833 | 0.4468 | 0.6078 | ~0.19 |

### Validation (n=20)

| حالت | Aspect micro-F1 | Aspect macro-F1 | Aspect samples-F1 | Polarity acc | Polarity macro-F1 | Polarity weighted-F1 |
|---|---:|---:|---:|---:|---:|---:|
| `ml_pure` | 0.5357 | 0.5038 | 0.5233 | 0.5 | 0.3399 | 0.5471 |
| `hybrid` | 0.5263 | 0.4955 | 0.52 | 0.5 | 0.3399 | 0.5471 |
| `heuristic` | 0.5357 | 0.5038 | 0.525 | 0.45 | 0.3595 | 0.5224 |

### Skill

| متریک | مقدار |
|---|---:|
| CRF test weighted-F1 (21 seq, labels `B-<skill>`) | 0.4621 |
| CRF test macro-F1 | 0.2745 |
| CRF val weighted / macro | 0.604 / 0.47 |
| Skill gold (3 jobs) ML/hybrid P/R/F1 | 0.9231 / 1.0 / 0.96 |
| Skill gold heuristic P/R/F1 | 0.9231 / 1.0 / 0.96 |
| Role bucket accuracy | 1.0 |
| Role resolve accuracy | 1.0 |

### Pipeline sanity

| متریک | مقدار |
|---|---:|
| mode / llm_used | `offline_ml` / `false` |
| reviews | 174 |
| claims | 923 (همه `ml_tfidf`) |
| professor cards | 36 |
| conflicts | 228 (134 contradict، 94 support) |
| jobs / jobs with skills | 220 / 211 |
| roles | 12 |
| cards with assessment hints | 20 |
| reviews with assessment cues | 33 |
| coverage: faculty / with reviews / thin / zero | 32 / 31 / 8 / 1 (`عبدالمعین اسقائی`) |

## تفسیر و هشدارها

- **heuristic در aspect micro-F1 از ML جلوتر است** (0.7568 vs 0.7013) ولی در polarity macro-F1 عقب‌تر (0.4468 vs 0.5852). یعنی ML فعلاً عمدتاً روی قطبیت ارزش افزوده دارد، نه aspect. علت محتمل: silver labels از همان regex ساخته می‌شوند و مدل روی ۵۵۲ نمونه (که ۵۱۱ تای آن silver نویزی است) یاد می‌گیرد؛ همچنین ۱۲ aspect و جمله‌های چندجنبه‌ای.
- **فاصلهٔ val و test زیاد است** (val ضعیف‌تر): نمونه‌ها کوچک‌اند و ترکیب val سخت‌تر است. با n=20/24 هر تغییر ۱ نمونه ≈ ۴–۵ درصد جابه‌جایی می‌دهد.
- **مدل train script vs eval_report**: `train_metrics.json` برای test عدد aspect micro-F1 0.6944 و polarity weighted-F1 0.6294 می‌دهد. این تفاوت از split نیست (هر دو از یک `review_test.jsonl` می‌خوانند)؛ train script خروجی خام classifier را مستقیم با `mlb.transform` می‌سنجد، در حالی که `run_eval.py` claimهای استخراج‌شده را به پیش‌بینی واحد نگاشت می‌کند (خالی → `["other"]`، polarity رأی اکثریت). **مرجع واحد: `eval_report.json`**.
- **Latency**: وابسته به ماشین و بار سیستم است؛ فقط برای مقایسهٔ نسبی در همان اجرا مفید است.

## افزودن روش جدید (چک‌لیست)

1. روی `val` تنظیم/انتخاب کن، نه `test`.
2. `python eval/run_eval.py` را اجرا کن و `eval_report.json` را با baseline مقایسه کن.
3. ردیف جدید در `docs/EXPERIMENTS.md` اضافه کن: date، commit، روش، متریک‌ها، latency.
4. اگر روش جدید جایگزین production شد، `notebook`/اسکریپت را commit کن و `baseline` جدید را با تگ بعدی ذخیره کن.
5. تست‌های `pytest` باید سبز بمانند.
