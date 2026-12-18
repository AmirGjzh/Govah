# ارزیابی چطوریه؟

کدش `govah/eval/run_eval.py`ه. خروجی‌ش می‌ره تو `govah/eval/eval_report.json` و یه خلاصه‌ش هم تو `govah/artifacts/metrics.json` ذخیره می‌شه. نسخهٔ یخ‌زدهٔ این نسخه هم `govah/eval/baseline_v0.2.0.json`ه.

## چند تا قانون که یادت باشه

1. **test واقعاً از train جداست.** واحدهای test/val از نظر والد (review) جدا شدن و متن کامل والدهای val/test از silver حذف شده.
2. **روی test تصمیم نگیر.** انتخاب مدل و آستانه فقط روی val انجام بشه؛ test مال گزارش نهاییه.
3. **`gold_all` مرجع نیست.** تو `train_metrics.json` عددش هست، ولی چون ۴۱ واحد gold تو train هم هستن، فقط برای دیباگ خوبه.
4. **ML و heuristic جدا گزارش می‌شن.** سه حالت داریم:
   - `ml_pure`: فقط classifier، با `enrich_with_cues=False`
   - `hybrid`: همون رفتار production، یعنی `enrich_with_cues=True` (اگه مدل کم بگه aspectهای regex هم به همون span اضافه می‌شن، ولی polarity از مدله)
   - `heuristic`: فقط regex
5. **latency** بعد از یه بار warm-up مدل اندازه‌گیری می‌شه (میلی‌ثانیه به‌ازای هر واحد، میانگین).

## split نظرات

تو `govah/eval/datasets/review_split_manifest.json` ثبت شده:

| بخش | تعداد | توضیح |
|---|---:|---|
| gold reviews | 40 | از `gold_samples.json` |
| gold sentence units | 85 | واحدهای ارزیابی |
| train_gold | 41 | ۴۱ واحد از والدهای train |
| train_silver | 511 | silver از نظرهای غیر val/test |
| **train total** | **552** | 511 + 41 |
| **val** | **20** | والداش از silver حذف شدن |
| **test** | **24** | والداش از silver حذف شدن |

تقسیم با `sha256(parent_id:seed)` و `seed=42` انجام می‌شه و ترتیب والدها هم sortedه؛ برای همین به `PYTHONHASHSEED` ربطی نداره. دو بار اجرای `prepare_datasets` هش یکسان داد (`45589f47d6e5f818…`).

## مترها دقیقاً یعنی چی؟

### نظرات (سطح جمله)
هر واحد gold می‌تونه چند aspect داشته باشه:

- **Aspect** (چندانتخابی):
  - `micro_f1`: F1 روی همهٔ خانه‌های ماتریس (معمولاً متر اصلی همینه)
  - `macro_f1`: میانگین F1 روی aspectهایی که support یا prediction دارن
  - `samples_f1`: میانگین F1 هر نمونه
  - `per_aspect`: precision/recall/F1/support برای هر aspect
- **Polarity** (تک‌برچسبی: `positive|negative|neutral|mixed`):
  - `accuracy`
  - `macro_f1`، `weighted_f1` و `per_label`

نحوهٔ تبدیل claimها به پیش‌بینی واحد:
- aspect = مجموعهٔ aspectهای claimهای اون واحد (اگه خالی بود `["other"]`)
- polarity = رأی اکثریت claimها (اگه خالی بود `neutral`)

### مهارت‌ها
- `eval/skill_gold_samples.json` فقط ۳ آگهی داره.
- متریک فعلی set-level precision/recall/F1 روی مجموعهٔ مهارت‌های canonicalه، نه span-level.
- `role_bucket_accuracy`، `role_resolve_accuracy` و `alias_smoke_ok` هم گزارش می‌شن.
- این‌ها فعلاً فقط smoke test هستن؛ برای نتیجه‌گیری علمی کافی نیستن.

### متریک‌های CRF
`train_metrics.json` → `skill_crf.metrics`: weighted/macro F1 روی برچسب‌های BIO (`B-<skill>/I-<skill>/O`) روی ۲۱ توالی test. چون برچسب‌ها خیلی پراکنده‌ان macro-F1 حدود ۰.۲۷ می‌شه و معیار خوبی برای مقایسه نیست؛ بعداً باید جاش span-level روی gold بزرگ‌تر رو بذاریم.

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

### مهارت‌ها

| متریک | مقدار |
|---|---:|
| CRF test weighted-F1 (21 seq, labels `B-<skill>`) | 0.4621 |
| CRF test macro-F1 | 0.2745 |
| CRF val weighted / macro | 0.604 / 0.47 |
| Skill gold (3 jobs) ML/hybrid P/R/F1 | 0.9231 / 1.0 / 0.96 |
| Skill gold heuristic P/R/F1 | 0.9231 / 1.0 / 0.96 |
| Role bucket accuracy | 1.0 |
| Role resolve accuracy | 1.0 |

### وضعیت pipeline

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

## چند نکته که از این عددها درمیاد

- **heuristic تو aspect micro-F1 از ML جلوتره** (0.7568 در برابر 0.7013) ولی تو polarity macro-F1 عقب‌تره (0.4468 در برابر 0.5852). یعنی ML فعلاً بیشتر روی قطبیت ارزش اضافه می‌کنه تا aspect. دلیلش هم احتمالاً اینه که silver از همون regex ساخته می‌شه و مدل روی ۵۵۲ نمونه (که ۵۱۱ تاش silver نویزیه) یاد می‌گیره؛ تازه ۱۲ aspect داریم و جمله‌ها هم چندجنبه‌ای‌ان.
- **فاصلهٔ val و test زیاده** (val ضعیف‌تره) چون نمونه‌ها کوچیکن و val سخت‌تر دراومده. با n=20/24، هر یک نمونه تقریباً ۴–۵ درصد جابه‌جایی می‌ده.
- **مدل train script با eval_report فرق داره:** `train_metrics.json` برای test عدد aspect micro-F1 = 0.6944 و polarity weighted-F1 = 0.6294 می‌ده. این از split نیست (هر دو از همون `review_test.jsonl` می‌خونن)؛ اسکریپت train خروجی خام classifier رو مستقیم با `mlb.transform` می‌سنجه ولی `run_eval.py` از claimهای استخراج‌شده پیش‌بینی می‌سازه (خالی → `["other"]`، polarity رأی اکثریت). **مرجع رسمی `eval_report.json`ه.**
- **Latency** به ماشین و بار سیستم ربط داره؛ فقط برای مقایسهٔ نسبی تو همون اجرا خوبه.

## اگه یه روش جدید امتحان کردی

1. تنظیمات رو روی `val` انجام بده، نه `test`.
2. `python eval/run_eval.py` رو اجرا کن و با baseline مقایسه کن.
3. یه ردیف تو `docs/EXPERIMENTS.md` اضافه کن: تاریخ، commit، روش، متریک‌ها، latency.
4. اگه روش جدید جایگزین production شد، baseline جدید رو با تگ بعدی ذخیره کن.
5. `pytest` باید سبز بمونه.
