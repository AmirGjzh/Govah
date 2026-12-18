# دست‌به‌دست کردن Govah v0.2.0

سلام! اگه این رو می‌خونی یعنی ریپو رسیده دستت. از اینجا همه‌چیز رو می‌تونی پیدا کنی و راه بندازی. کل پروژه، دادهٔ خام، مدل‌ها، آرتیفکت‌ها و مستندات همه تو ریپو هستن؛ قرار نیست چیزی از بیرون بیاری.

## وضعیت کلی

- split نظرات الان قطعیه (`hashlib.sha256` جاش رو گرفته، دیگه به `PYTHONHASHSEED` وابسته نیست).
- والدهای val و test کامل از silver و train حذف شدن، پس leakage نداریم.
- `eval/run_eval.py` فقط روی test/val واقعی گزارش می‌ده و سه حالت `ml_pure`، `hybrid` و `heuristic` رو جدا حساب می‌کنه.
- آرتیفکت‌ها با مسیر نسبی دوباره ساخته شدن (دیگه خبری از `C:\Users\aliqa\...` نیست).
- آموزش قطعه: دو بار train مستقل زدم، دقیقاً همون متریک‌ها و آرتیفکت‌ها رو داد.
- ۳۶ تست سبزه؛ pipeline با `mode=offline_ml` و `llm_used=false` اجرا می‌شه.

## چیکار می‌کنه؟

- **Step 1:** از نظرات دانشجوها claim جنبه/قطبیت درمیاره، کارت استاد می‌سازه، تناقض/تأیید رو پیدا می‌کنه، assessment hint می‌کشه بیرون و پوشش roster رو گزارش می‌ده.
- **Step 2:** از آگهی‌های JobVision مهارت درمیاره (CRF + fallback هیوریستیک)، نقشهٔ نقش→مهارت می‌سازه و استاد رو به نقش‌ها نزدیک می‌کنه.
- **CLI:** `train`, `build`, `step1`, `step2`, `rank`, `conflicts`, `coverage`, `serve`
- **API (FastAPI):** `/health`, `/step1/professor`, `/step2/role`, `/elective/rank`, `/conflicts`, `/professors`, `/coverage`
- **Eval:** `python eval/run_eval.py` → `eval/eval_report.json` + `artifacts/metrics.json`
- **Baseline:** `eval/baseline_v0.2.0.json`

## چیزایی که هنوز کامل نیستن (رُک و بی‌تعارف)

| موضوع | وضعیت |
|---|---|
| استخراج پیش‌نیازهای غیررسمی درس‌ها از نظرات | اصلاً پیاده نشده (تو پروپوزال بود) |
| چت‌بات / پرسش‌وپاسخ | پیاده نشده |
| ParsBERT / LLM لوکال | پیاده نشده؛ فعلاً عمداً نرفتیم سراغش |
| gold نظرات | فقط ۴۰ نظر / ۸۵ واحد جمله‌ای؛ test=۲۴، val=۲۰ → اعداد ممکنه با چند نمونه کلی جابه‌جا بشن |
| gold مهارت | فقط ۳ آگهی → متریک مهارت عملاً smoke testه |
| CRF مهارت | برچسب‌هاش `B-<skill>` و خیلی پراکنده‌ست؛ test weighted-F1=0.4621، macro-F1=0.2745 |
| ML در برابر heuristic | تو aspect micro-F1 فعلاً heuristic (0.7568) از ml_pure (0.7013) جلوتره؛ احتمالاً چون silver از همون regex ساخته می‌شه و داده کمه |
| ارزیابی span-level مهارت | هنوز نداریم؛ فعلاً set-level روی ۳ آگهیه |
| LLM ابری | کدش پشت `GOVAH_LLM_API_KEY` هست ولی تو مسیر عادی استفاده نمی‌شه |

## چطور اجراش کنم؟

```bash
git clone https://github.com/AmirGjzh/Govah.git
cd Govah
bash scripts/setup.sh
source .venv/bin/activate
bash scripts/verify_handoff.sh   # تست + build + eval
```

اگه دوست داشتی دستی:

```bash
cd govah
python -m pip install -r requirements.txt
python -m govah.cli.main build
python -m pytest -q
python eval/run_eval.py
```

برای train مجدد مدل‌ها هم: `python -m govah.cli.main train` (روی CPU چند ثانیه‌ست).

## چیزایی که باید حواست باشه

1. **gold کوچیکه.** هر تغییر ممکنه چند درصد نوسان الکی بده. تا وقتی gold بزرگ نشده، فقط به اختلاف‌های واضح اعتماد کن.
2. **`gold_all` تو train هم هست.** عدد `gold_all` تو `train_metrics.json` فقط برای دیباگه؛ بهش به‌عنوان تست نگاه نکن.
3. **`train_metrics.json` و `eval_report.json` کمی فرق دارن.** اسکریپت train خروجی خام classifier رو می‌سنجه، ولی `run_eval.py` از claimهای استخراج‌شده پیش‌بینی می‌سازه. **مرجع رسمی `eval_report.json` و baselineه.**
4. **برچسب‌های silver نویزی‌ان.** از regex اومدن و مدل هم همون الگوها رو یاد می‌گیره. برای همین heuristic تو aspect جلوتره ولی تو polarity macro-F1 عقب‌تر.
5. **CRF برچسب زیاد داره.** خیلی از `B-<skill>`ها نمونهٔ کم دارن و F1 صفر می‌گیرن. راه‌حلش تو `ROADMAP.md` هست.
6. **هشدار نسخهٔ pickle:** مدل‌ها با محیط فعلی دوباره train شدن. اگه نسخهٔ وابستگی‌ها رو عوض کردی، یه بار `train` بزن.
7. **مدل‌ها مستقیم تو git هستن** (~۴ مگ). برای این حجم مشکلی نیست؛ اگه بعداً خواستید مدل‌ها رو زیاد عوض کنید، برید سراغ Git LFS یا Releases.
8. **گزارش‌های HTML قدیمی** تو `docs/reports/` هستن ولی اعدادشون مال قبل از رفع split و leakageه؛ با اعداد جدید مقایسه‌شون نکنید.

## تصمیم‌هایی که گرفتیم

| تصمیم | چرا |
|---|---|
| آفلاین و بدون LLM ابری | تأکید استاد؛ اجرای محلی و قابل بازتولید |
| اول مدل کلاسیک | هزینهٔ کم، شفاف، قابل دیباگ؛ gold فعلاً کوچیکه |
| `hashlib.sha256` برای split | `hash()` پایتون بین اجراها عوض می‌شه و متریک‌ها رو بی‌معنی می‌کرد |
| حذف کامل والدهای val/test از silver | که جمله‌های هم‌خانواده نرن تو train |
| گزارش جدا برای `ml_pure` و `hybrid` | معلوم بشه بهبود از مدله یا از قواعد |
| نگه‌داشتن heuristic به‌عنوان fallback | اگه مدل نبود pipeline بخوابه؛ به‌علاوه baseline مقایسه‌ست |
| نسخه `0.2.0` | نسخهٔ آمادهٔ تحویل؛ قبلاً `0.1.0` بود و API یه جای دیگه `0.3.0` نشون می‌داد که یکی شد |

## از کجا ادامه بدیم؟ (به ترتیب پیشنهادی، بدون عجله)

1. **اول gold رو بزرگ کنیم و test رو freeze کنیم.** حدود ۱۲۰–۱۵۰ جملهٔ سخت برای نظرات + ۳۰–۴۰ آگهی برای مهارت‌ها، و ۲۰٪ داده رو دو نفر برچسب بزنن که kappa هم دربیاد.
2. **بعد بریم سراغ بهتر کردن نظرات:** بندشکنی روی ولی/اما/هرچند، مدیریت نفی، قطبیت وابسته به جنبه، و کم‌کردن نویز silver.
3. **موازی باهاش CRF مهارت رو ساده کنیم:** همهٔ برچسب‌ها بشن `B-SKILL / I-SKILL / O` و مهارت canonical رو با alias catalog پیدا کنیم؛ بعدش span-level ارزیابی بگیریم.

جزئیات کامل و معیار تموم‌شدن هر کار تو [`ROADMAP.md`](ROADMAP.md) هست.

## تقسیم کار پیشنهادی

| بخش | کیا؟ | فایل‌های مهم |
|---|---|---|
| زیرساخت، eval، API/CLI، مستندات | مسئول زیرساخت/eval | `Makefile`، `govah/eval/run_eval.py`، `govah/govah/api`، `govah/govah/cli`، `docs/` |
| ABSA نظرات | مسئول بخش نظرات | `govah/govah/ie/claims.py`، `govah/govah/ml/prepare_review_data.py`، `govah/govah/ml/train_review_ie.py` |
| مهارت‌ها | مسئول بخش مهارت‌ها | `govah/govah/ie/skills.py`، `govah/govah/ml/train_skill_crf.py`، `govah/eval/skill_gold_samples.json` |

برچسب‌زنی gold و مرور PRها کار همه‌ست. یکی هم مسئول merge به `main` باشه که کارها از هم نپاشه.

## سؤال‌های رایج

- **`make` ندارم؟** مشکلی نیست؛ `bash scripts/setup.sh` و `bash scripts/verify_handoff.sh` همه‌کار رو می‌کنن.
- **اگه مدل‌ها رو پاک کنم؟** تست‌های مدل skip می‌شن و pipeline می‌ره رو heuristic؛ با `train` برمی‌گرده.
- **داده‌ها از کجا اومدن؟** `govah_data/*/README.md` و `docs/DATA.md`.
- **گزارش HTML قدیمی کجاست؟** `docs/reports/NLP-S-Govah-Report-v5.html` و `docs/reports/govah_proposal.html` (فقط برای سابقه).
