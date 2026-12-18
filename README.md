# Govah

یه سیستم ساده و آفلاین برای پروژهٔ Govah: از نظرات دانشجوها دربارهٔ استادها شواهد درمیاره (Step 1) و از آگهی‌های JobVision مهارت‌های هر نقش رو می‌کشه بیرون (Step 2).

همه‌چیز اینجاست: کد، دادهٔ خام، مدل‌های trainشده، آرتیفکت‌ها، تست‌ها و مستندات. هیچ چیزی قرار نیست از جای دیگه‌ای بیارید یا مدلی دانلود کنید. مسیر پیش‌فرض هم کاملاً آفلاینه و به LLM ابری کاری نداره.

خود IE با مدل کلاسیک آموزش‌دیده انجام می‌شه، نه صرفاً if/else:

- نظرات: `TF-IDF (word+char) + LinearSVC` برای detecting جنبه (aspect) و قطبیت (polarity) در سطح جمله
- آگهی‌ها: `CRF BIO` برای پیدا کردن span مهارت‌ها (با distant supervision از فیلد `skills` جاب‌ویژن)
- هیوریستیک فقط برای ساختن برچسب نقره‌ای و fallback استفاده می‌شه
- یه مسیر LLM ابری هم ته کد هست (`build --llm` + کلید) ولی تو مسیر عادی اصلاً استفاده نمی‌شه

## سریع راهش بنداز

فرض بر اینه که Python >= 3.10 داری (ما با 3.14 تو WSL تست کردیم). `make` هم لازم نیست؛ اسکریپت‌ها همه‌کار رو خودشون می‌کنن.

```bash
# از ریشهٔ ریپو
bash scripts/setup.sh           # می‌سازه .venv و وابستگی‌ها رو نصب می‌کنه
source .venv/bin/activate
bash scripts/verify_handoff.sh  # تست + build + eval
```

اگه `make` داری، اینم همون کار رو می‌کنه:

```bash
make install && source .venv/bin/activate && make verify
```

یا اینکه دستی:

```bash
cd govah
python -m pip install -r requirements.txt
python -m govah.cli.main train    # اگه خواستی مدل‌ها رو از نو train کنی
python -m govah.cli.main build    # ساختن آرتیفکت‌های precomputed
python -m pytest -q
python eval/run_eval.py
```

## الان کجاییم؟

- داده‌ها: ۱۷۴ نظر ترکیبی (۱۳۲ تا از Ostadio، ۴۲ تا از تلگرام)، ۳۲ استاد تو roster رسمی، ۲۲۰ آگهی شغلی
- خروجی pipeline: `mode=offline_ml`، ۹۲۳ claim، ۳۶ کارت استاد، ۲۲۸ جفت تناقض/تأیید، ۲۱۱ آگهی با مهارت، ۱۲ نقش
- Eval روی test واقعی (۲۴ واحد جمله‌ای که والداشون کاملاً از train/silver حذف شدن):
  - `ml_pure`: aspect micro-F1 = **0.7013**، polarity weighted-F1 = **0.5907**
  - `hybrid`: aspect micro-F1 = **0.7179**، polarity weighted-F1 = **0.5907**
  - `heuristic`: aspect micro-F1 = **0.7568**، polarity weighted-F1 = **0.6078**
- جزئیات و این‌که چرا heuristic تو aspect جلوتره: [`docs/EVAL.md`](docs/EVAL.md) و [`docs/HANDOFF.md`](docs/HANDOFF.md)

> یه نکته: test فعلاً ۲۴ واحد جمله‌ای و skill gold فقط ۳ آگهیه. این اعداد برای شروع و مقایسهٔ نسبی خوبن، ولی برای تصمیم‌گیری جدی کافی نیستن. اولین کاری که تیم باید بکنه بزرگ‌تر کردن goldه.

## تو ریپو چی هست؟

```text
.
├── Makefile                 # دستورهای install/test/train/build/eval/verify
├── docs/                    # همهٔ مستندات؛ از docs/HANDOFF.md شروع کنید
│   ├── reports/             # گزارش HTML و پروپوزال اولیه
│   └── legacy/              # خروجی‌های eval قدیمی (فقط برای سابقه)
├── govah/                   # خود پروژهٔ پایتون
│   ├── govah/               # کد (data, ie, ml, online, api, cli)
│   ├── artifacts/           # مدل‌ها + آرتیفکت‌های precomputed + metrics
│   ├── eval/                # gold، splitها، run_eval.py، baseline و ...
│   └── tests/
├── govah_data/              # دادهٔ خام + اسکریپت‌های scrap (همه‌ش داخل ریپوئه)
└── scripts/                 # setup.sh و verify_handoff.sh
```

## مستندات

| فایل | چیه؟ |
|---|---|
| [`docs/HANDOFF.md`](docs/HANDOFF.md) | **اول این رو بخون**: وضعیت، نحوهٔ اجرا، چیزهای ناقص، تصمیم‌ها، کارهای بعدی |
| [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) | معماری، جریان داده، ماژول‌ها، CLI و API |
| [`docs/DATA.md`](docs/DATA.md) | داده‌ها از کجا اومدن، چند تاست، چطور دوباره ساخته می‌شن |
| [`docs/EVAL.md`](docs/EVAL.md) | دقیقاً چطور ارزیابی می‌کنیم و هر عدد یعنی چی |
| [`docs/ROADMAP.md`](docs/ROADMAP.md) | کارهای بعدی به ترتیب اولویت، با معیار تموم‌شدن |
| [`docs/EXPERIMENTS.md`](docs/EXPERIMENTS.md) | لاگ آزمایش‌ها (commit، روش، متریک، latency) |
| [`docs/MODEL_CARD.md`](docs/MODEL_CARD.md) | مدل‌ها، دادهٔ train، محدودیت‌ها |
| [`docs/INITIAL_ISSUES.md`](docs/INITIAL_ISSUES.md) | Issueهای آماده برای اینکه سریع بندازید تو GitHub |
| [`docs/HANDOFF_MESSAGE.md`](docs/HANDOFF_MESSAGE.md) | همون متن خودمونی تحویل به بچه‌های تیم |

همهٔ دادهٔ خام (پست‌های تلگرام، آگهی‌های JobVision، صفحه‌های خام و ...) هم تو `govah_data/` هست؛ لازم نیست از جایی دانلودش کنید.
