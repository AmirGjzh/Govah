# Govah — تحویل نسخهٔ v0.2.0

سیستم استخراج اطلاعات (IE) برای پروژهٔ Govah:

1. **Step 1** — شواهد دربارهٔ استاد/درس از نظرات دانشجویی (Ostadio + Telegram) و تطبیق با لیست رسمی اساتید دانشکده.
2. **Step 2** — هم‌راستایی مهارت‌های شغلی از آگهی‌های JobVision با نقش‌های شغلی.

مسیر پیش‌فرض **کاملاً آفلاین و بدون LLM ابری** است. هستهٔ IE مدل‌های کلاسیک آموزش‌دیده است، نه صرفاً if/else:

- نظرات: `TF-IDF (word+char) + LinearSVC` برای جنبه (aspect) و قطبیت (polarity) در سطح جمله
- آگهی‌ها: `CRF BIO` برای استخراج span مهارت‌ها با distant supervision از `skills[]` جاب‌ویژن

## شروع سریع

پیش‌نیاز: Python >= 3.10 (تست‌شده روی 3.14 در WSL Ubuntu). `make` اختیاری است؛ اسکریپت‌های `scripts/` بدون آن هم کار می‌کنند.

```bash
# از ریشهٔ ریپو (روش پیشنهادی، بدون نیاز به make)
bash scripts/setup.sh          # ساخت .venv و نصب وابستگی‌ها
source .venv/bin/activate
bash scripts/verify_handoff.sh # pytest + build + eval
```

اگر `make` نصب است، معادلش:

```bash
make install && source .venv/bin/activate && make verify
```

یا دستی:

```bash
cd govah
python -m pip install -r requirements.txt
python -m govah.cli.main train    # اختیاری: مدل‌ها از قبل در artifacts/models هستند
python -m govah.cli.main build    # ساخت آرتیفکت‌های precomputed
python -m pytest -q
python eval/run_eval.py
```

## وضعیت فعلی (v0.2.0)

- ۱۷۴ نظر ترکیبی (۱۳۲ Ostadio + ۴۲ Telegram)، ۳۲ استاد در roster رسمی، ۲۲۰ آگهی شغلی
- Pipeline: `mode=offline_ml`، ۹۲۳ claim، ۳۶ کارت استاد، ۲۲۸ جفت تناقض/تأیید، ۲۱۱ آگهی با مهارت، ۱۲ نقش
- Eval روی test واقعی (۲۴ واحد جمله‌ای، والدها کاملاً از train/silver حذف شده):
  - `ml_pure`: aspect micro-F1 = **0.7013**، polarity weighted-F1 = **0.5907**
  - `hybrid`: aspect micro-F1 = **0.7179**، polarity weighted-F1 = **0.5907**
  - `heuristic`: aspect micro-F1 = **0.7568**، polarity weighted-F1 = **0.6078**
- جزئیات و محدودیت‌ها: [`docs/EVAL.md`](docs/EVAL.md) و [`docs/HANDOFF.md`](docs/HANDOFF.md)

> ⚠️ test فقط ۲۴ واحد جمله‌ای و skill gold فقط ۳ آگهی است. اعداد بالا smoke test قابل‌قبول‌اند، نه برآورد پایدار. اولین اولویت تیم، بزرگ‌کردن gold است.

## ساختار ریپو

```text
.
├── Makefile                 # دستورهای یکسان install/test/train/build/eval/verify
├── docs/                    # مستندات تحویل، معماری، داده، ارزیابی، رودمپ
│   ├── reports/             # گزارش HTML و پروپوزال اولیه
│   └── legacy/              # خروجی‌های eval نسخهٔ قدیمی (فقط سابقه)
├── govah/                   # کد پکیج + مدل‌ها + eval + تست‌ها
│   ├── govah/               # کد پایتون (data, ie, ml, online, api, cli)
│   ├── artifacts/           # مدل‌ها و آرتیفکت‌های precomputed
│   ├── eval/                # gold، splitها، run_eval.py، baseline
│   └── tests/
├── govah_data/              # دادهٔ خام و اسکریپت‌های جمع‌آوری
└── scripts/verify_handoff.sh
```

## مستندات

| فایل | محتوا |
|---|---|
| [`docs/HANDOFF.md`](docs/HANDOFF.md) | **از اینجا شروع کنید**: وضعیت، اجرا، باگ‌ها، تصمیم‌ها، مالکیت |
| [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) | معماری، جریان داده، ماژول‌ها، CLI/API |
| [`docs/DATA.md`](docs/DATA.md) | منابع داده، schema، تعداد، ملاحظات اخلاقی، بازتولید |
| [`docs/EVAL.md`](docs/EVAL.md) | پروتکل ارزیابی، split، مترها، baseline |
| [`docs/ROADMAP.md`](docs/ROADMAP.md) | اولویت‌های بعدی با acceptance criteria |
| [`docs/INITIAL_ISSUES.md`](docs/INITIAL_ISSUES.md) | Issueهای آمادهٔ GitHub برای شروع تیم |
| [`docs/EXPERIMENTS.md`](docs/EXPERIMENTS.md) | لاگ آزمایش‌ها (commit، روش، متریک، latency) |
| [`docs/MODEL_CARD.md`](docs/MODEL_CARD.md) | مدل‌ها، دادهٔ آموزش، محدودیت‌ها |
| [`CONTRIBUTING.md`](CONTRIBUTING.md) | گیت‌ورک‌فلو، برنچ‌ها، PR، Issue |

## هشدار داده و انتشار

این ریپو در حال حاضر عمومی است. آرشیو خام پست‌های تلگرام (`asatidebeheshti_posts.jsonl` که شامل ایمیل/شماره تماس بود) در Git قرار داده نشده و در `.gitignore` است؛ فقط نظرات فیلترشده و داده‌های ساخت‌یافته نگه داشته شده‌اند. اگر سیاست دانشگاه/تیم اجازهٔ انتشار عمومی نمی‌دهد، ریپو را خصوصی کنید یا داده‌های خام را حذف کنید. جزئیات در `docs/DATA.md`.
