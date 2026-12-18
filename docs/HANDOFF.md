# Handoff — Govah v0.2.0

تاریخ تحویل: 2026-12-18
تگ پیشنهادی: `v0.2.0-handoff`

## وضعیت کلی

نسخهٔ قابل تحویل و قابل بازتولید آماده است:

- split نظرات قطعی و بدون وابستگی به `PYTHONHASHSEED` شد (`hashlib.sha256`).
- والدهای val و test به‌طور کامل از silver و train حذف شدند (leakage fix).
- `eval/run_eval.py` فقط روی test/val واقعی گزارش می‌دهد و سه حالت `ml_pure`، `hybrid`، `heuristic` را جدا می‌کند.
- آرتیفکت‌ها با مسیرهای نسبی و بدون مسیر مطلق ویندوز بازتولید شدند.
- مدل‌ها با دو بار اجرای مستقل train دقیقاً همان متریک‌ها و آرتیفکت‌ها را دادند.
- ۳۶ تست پاس است؛ pipeline در `mode=offline_ml` و `llm_used=false` اجرا می‌شود.

## چه چیزهایی کار می‌کند

- **Step 1**: استخراج claimهای جنبه/قطبیت از نظرات، کارت استاد، تشخیص تناقض/تأیید، assessment hints، پوشش roster.
- **Step 2**: استخراج مهارت از آگهی‌های JobVision (CRF + heuristic fallback)، نقشهٔ نقش→مهارت، تطبیق استاد با نقش.
- **CLI**: `train`, `build`, `step1`, `step2`, `rank`, `conflicts`, `coverage`, `serve`.
- **API (FastAPI)**: `/health`, `/step1/professor`, `/step2/role`, `/elective/rank`, `/conflicts`, `/professors`, `/coverage`.
- **Eval**: `python eval/run_eval.py` → `eval/eval_report.json` + `artifacts/metrics.json`.
- **Baseline**: `eval/baseline_v0.2.0.json` (خروجی یخ‌زدهٔ همین نسخه).

## چه چیزهایی کار نمی‌کند / ناقص است

| مورد | وضعیت |
|---|---|
| استخراج پیش‌نیازهای غیررسمی دروس از نظرات | **پیاده نشده** (در پروپوزال بود) |
| چت‌بات / پرسش‌وپاسخ | **پیاده نشده** |
| ParsBERT / LLM لوکال | **پیاده نشده** (اختیاری؛ بعد از تثبیت داده و baseline) |
| gold نظرات | فقط ۴۰ نظر / ۸۵ واحد جمله‌ای؛ test=۲۴، val=۲۰ → اعداد پرنوسان |
| gold مهارت | فقط ۳ آگهی → متریک مهارت smoke test است |
| CRF با برچسب‌های `B-<skill>` | تعداد label زیاد و پراکنده؛ روی test weighted-F1=0.4621، macro-F1=0.2745 |
| ML در برابر heuristic | روی aspect micro-F1، heuristic (0.7568) از ml_pure (0.7013) بهتر است؛ دلیل احتمالی: نویز برچسب silver و دادهٔ کم |
| ارزیابی span-level مهارت | فعلاً set-level روی ۳ نمونه است، نه span-level روی gold بزرگ |
| مسیرهای حساس/خصوصی | آرشیو خام تلگرام (PII) در `.gitignore` است و commit نشده؛ در صورت حساسیت، ریپو را خصوصی کنید |
| LLM ابری اختیاری | کد آن پشت `GOVAH_LLM_API_KEY` هست ولی در مسیر پیش‌فرض استفاده نمی‌شود |

## نحوهٔ اجرا (از clone تمیز)

```bash
git clone <repo-url> govah && cd govah
bash scripts/setup.sh
source .venv/bin/activate
bash scripts/verify_handoff.sh   # pytest + build + eval
```

اگر `make` نصب است: `make install && source .venv/bin/activate && make verify`.

اجرای دستی معادل:

```bash
cd govah
python -m pip install -r requirements.txt
python -m govah.cli.main build
python -m pytest -q
python eval/run_eval.py
```

برای آموزش مجدد مدل‌ها: `python -m govah.cli.main train` (حدود چند ثانیه روی CPU).

## باگ‌ها و محدودیت‌های شناخته‌شده

1. **دادهٔ gold کوچک است**: هر تغییر مدل ممکن است چند درصد جابه‌جایی تصادفی ایجاد کند. تا بزرگ‌شدن gold، تصمیم‌گیری فقط بر پایهٔ اختلاف‌های بزرگ.
2. **`gold_all` در train است**: متریک `gold_all` در `train_metrics.json` فقط diagnostic است و نباید در گزارش به‌عنوان تست استفاده شود.
3. **اختلاف جزئی `train_metrics.json` و `eval_report.json`**: اسکریپت train متریک درون‌آموزشی خودش را دارد؛ مرجع رسمی `eval_report.json` / `baseline_v0.2.0.json` است.
4. **برچسب‌های silver نویز دارند**: silver از regex ساخته می‌شود؛ مدل ML روی همان توزیع آموزش می‌بیند. heuristic در aspect micro-F1 جلوتر است ولی در polarity macro-F1 عقب‌تر.
5. **CRF برچسب‌های پراکنده دارد**: بسیاری از `B-<skill>`ها support کم دارند و F1 صفر می‌گیرند. راه‌حل پیشنهادی در `ROADMAP.md` صریح آمده.
6. **Stale pickle warning**: مدل‌ها با scikit-learn 1.9 ساخته شده بودند و زیر 1.10 هشدار `InconsistentVersionWarning` می‌دهند؛ در نسخهٔ v0.2.0 مدل‌ها با محیط فعلی بازتولید شدند. اگر وابستگی‌ها را عوض کردید، دوباره `train` بزنید.
7. **مدل‌ها در git هستند** (~۴MB): برای این حجم مشکلی نیست؛ اگر قرار شد مدل‌ها را مکرر عوض کنید، به Git LFS یا Releases منتقل شوند.
8. **`govah_data/jobvision/raw_pages/` و فایل‌های دادهٔ خام ممکن است بزرگ باشند**؛ در clone تیمی مشکلی نیست ولی برای انتشار عمومی حذف/بی‌نام شوند.

## تصمیم‌های گرفته‌شده و دلیل‌ها

| تصمیم | دلیل |
|---|---|
| Offline و بدون LLM ابری | تأکید استاد؛ اجرای محلی و قابل بازتولید |
| شروع با مدل‌های کلاسیک | هزینهٔ محاسباتی کم، شفاف، قابل debug؛ دادهٔ gold فعلاً کوچک است |
| `hashlib.sha256` برای split | `hash()` پایتون بین اجراها salted است و متریک‌ها را غیرقابل مقایسه می‌کرد |
| حذف کامل والدهای val/test از silver | جلوگیری از نشت جمله‌های هم‌خانواده به train |
| گزارش جدا برای `ml_pure` و `hybrid` | مشخص‌شدن سهم مدل در برابر قواعد هیوریستیک |
| نگه‌داشتن heuristic به‌عنوان fallback | اگر مدل موجود نباشد pipeline از کار نیفتد؛ همچنین baseline مقایسه |
| `v0.2.0` | نسخهٔ قابل تحویل (نسخهٔ اولیه `0.1.0` بود؛ API قبلاً `0.3.0` نمایش می‌داد که یکدست شد) |

## سه اولویت بعدی

1. **بزرگ‌کردن gold و freeze کردن test** (۱۲۰–۱۵۰ جملهٔ سخت + ۳۰–۴۰ آگهی، دو نفر برچسب‌زن برای kappa). معیار: test حداقل ۸۰ جمله و ۲۰ آگهی با IAA گزارش‌شده.
2. **بهبود Review ABSA**: بندشکنی روی ولی/اما/هرچند، مدیریت نفی، مدل قطبیت به‌ازای جنبه یا با feature جنبه، آستانه روی val. معیار: ml_pure aspect micro-F1 ≥ 0.78 و polarity weighted-F1 ≥ 0.68 روی همان test ثابت.
3. **ساده‌سازی CRF مهارت**: برچسب‌ها به `B-SKILL / I-SKILL / O` + Entity Linking با alias catalog؛ ارزیابی span-level. معیار: span-level F1 ≥ 0.55 روی ۳۰+ آگهی gold و کاهش تعداد label به ۳.

جزئیات و acceptance criteria کامل در [`ROADMAP.md`](ROADMAP.md).

## تقسیم مالکیت پیشنهادی

| بخش | مالک پیشنهادی | فایل‌های کلیدی |
|---|---|---|
| زیرساخت، eval harness، API/CLI، گزارش نهایی | امیر | `Makefile`, `govah/eval/run_eval.py`, `govah/govah/api`, `govah/govah/cli`, `docs/` |
| ABSA نظرات (preprocessing، نفی، قطبیت) | نیما | `govah/govah/ie/claims.py`, `govah/govah/ml/prepare_review_data.py`, `govah/govah/ml/train_review_ie.py` |
| استخراج مهارت (CRF، Entity Linking، gold آگهی) | پارسا | `govah/govah/ie/skills.py`, `govah/govah/ml/train_skill_crf.py`, `govah/eval/skill_gold_samples.json` |

کار مشترک: برچسب‌گذاری gold و مرور PRها. یک نفر (پیشنهاد: امیر) مسئول merge به `main` باشد.

## پرسش‌های متداول

- **چرا `make` با `python3` کار می‌کند؟** Makefile از `PYTHON ?= python3` استفاده می‌کند؛ بعد از `source .venv/bin/activate` همان `python3` داخل venv است.
- **اگر مدل‌ها را پاک کنم چه می‌شود؟** تست‌های مدل skip می‌شوند و pipeline به heuristic برمی‌گردد؛ برای برگشت، `train` را اجرا کنید.
- **داده از کجا آمده؟** `govah_data/*/README.md` و `docs/DATA.md`.
- **گزارش HTML قدیمی کجاست؟** `docs/reports/NLP-S-Govah-Report-v5.html` و `docs/reports/govah_proposal.html` (صرفاً سابقه؛ اعداد قدیمی آن با eval جدید یکسان نیست).
