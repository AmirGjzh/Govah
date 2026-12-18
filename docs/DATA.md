# داده‌ها

همهٔ داده‌های خام و ساخته‌شده داخل ریپو هستن؛ لازم نیست چیزی رو از جای دیگه‌ای بیارید. اینجا فقط نوشتم هر کدوم چیه و چطور دوباره ساخته می‌شن.

## خلاصهٔ حجم

| مجموعه | مسیر | تعداد | توضیح |
|---|---|---:|---|
| اساتید رسمی | `govah_data/faculty_official.json` | 32 | لیست authoritative دانشکده |
| Roster نرمال‌شده | `govah_data/faculty_roster.json` | 32 | برای تطبیق اسم‌ها |
| نظرات ترکیبی | `govah_data/combined_reviews/all_cs_reviews.jsonl` | 174 | 132 تا Ostadio + 42 تا Telegram |
| آگهی‌های شغلی | `govah_data/jobvision/jobs.jsonl` | 220 | 182 تا فیلد `skills` دارن؛ pipeline روی 211 تا مهارت پیدا کرده |
| پست‌های خام تلگرام | `govah_data/telegram/asatidebeheshti_posts.jsonl` | 3708 | همهٔ پست‌های ذخیره‌شده از کانال |
| پاسخ‌های خام JobVision | `govah_data/jobvision/raw_pages/*.json` | ~220 | پاسخ خام Detail هر آگهی |
| gold نظرات | `govah/eval/gold_samples.json` | 40 نظر / 85 واحد جمله‌ای | برچسب دستی/نیمه‌دستی |
| gold مهارت | `govah/eval/skill_gold_samples.json` | 3 آگهی | فعلاً فقط smoke test |
| Split نظرات | `govah/eval/datasets/` | train 552 (511 silver + 41 gold)، val 20، test 24 | والدهای val/test از silver حذف شدن |

## منبع ۱: Ostadio

- سایت عمومی `https://ostadio.net/`، دانشکدهٔ مهندسی و علوم کامپیوتر دانشگاه شهید بهشتی (`faculty_id=164`).
- اسکریپت‌ها: `govah_data/ostadio/scrape_ostadio.py` و `search_faculty_extra.py`.
- فایل‌های مهم: `professors.json`، `reviews_cs.json`، `professors_all_scraped.json` (خام/کمکی).
- محدودیت‌ها: فقط دانشکدهٔ `faculty_id=164`؛ بعضی نظرها فقط امتیاز دارن بدون متن؛ rate limit رعایت شده؛ بدون لاگین و بدون دور زدن دسترسی.
- بیشتر: `govah_data/ostadio/README.md`.

## منبع ۲: Telegram (`@asatidebeheshti`)

- پیش‌نمایش عمومی `https://t.me/s/asatidebeheshti`؛ بدون اکانت/API تلگرام.
- `asatidebeheshti_posts.jsonl`: ۳۷۰۸ پست عمومی که ذخیره شدن.
- `cs_professor_reviews.jsonl`: ۴۲ ردیف ساخت‌یافته از ۳۲ پست یکتا بعد از تطبیق اسم با roster.
- اسکریپت فیلتر: `govah_data/telegram/filter_cs_reviews.py`.
- محدودیت‌ها: پنجرهٔ زمانی محدود به همون pagination عمومی؛ مخلوط با آگهی و اطلاعیه؛ تطبیق اسم ممکنه false positive/negative داشته باشه.
- بیشتر: `govah_data/telegram/README.md` و `README_cs_reviews.md`.

## منبع ۳: JobVision

- API عمومی فرانت‌اند (`candidateapi.jobvision.ir`)، بدون توکن خصوصی.
- `jobs.jsonl` (۲۲۰ آگهی) + `raw_pages/*.json` (پاسخ خام).
- اسکریپت‌ها: `govah_data/jobvision/scrape_jobvision.py` و `enrich_jobs.py`.
- ۱۸۲ آگهی فیلد `skills` دارن؛ pipeline با CRF/هیوریستیک در کل ۲۱۱ آگهی حداقل یه مهارت پیدا کرده.
- محدودیت‌ها: soft-cap ۲۲۰ برای رعایت rate limit؛ بعضی آگهی‌های غیر CS (دیجیتال مارکتینگ) هم توشون هست.
- بیشتر: `govah_data/jobvision/README.md`.

## ساختار داده‌ها

### نظر ترکیبی (`all_cs_reviews.jsonl`)
```json
{
  "source": "ostadio | telegram",
  "professor_name_matched": "نام استاد",
  "confidence": 1.0,
  "date": "...",
  "text": "متن نظر",
  "url": "...",
  "message_id": "...",
  "rating": 4.0,
  "course_info": "...",
  "professor_id": "..."
}
```

### واحد gold جمله‌ای (`gold_samples.json`)
```json
{
  "id": "g1",
  "text": "نظر کامل",
  "gold_aspects": ["grading", "recommendation"],
  "gold_polarity_any": ["negative"],
  "sentence_labels": [
    {"text": "جمله", "aspects": ["grading"], "polarity": "negative"}
  ]
}
```
تو split، هر `sentence_label` یه واحد ارزیابیه (۸۵ واحد از ۴۰ نظر). شناسهٔ والد (`id` نظر gold) برای grouped split استفاده می‌شه.

### آگهی شغلی (`jobs.jsonl`) — فیلدهای مهم
`id`, `title`, `company`, `categories`, `skills`, `software_requirements`, `requirements_text`, `description_full`, `requirements_raw_for_ie`, `url`, `source_query`, `scraped_at`.

## split چطور ساخته می‌شه و چرا leakage نداریم؟

- `prepare_review_data.py` والدها رو بر اساس `sha256(f"{parent_id}:{seed}")` مرتب می‌کنه (seed=42) و ۲۰ واحد val و ۲۴ واحد test می‌سازه.
- متن کامل همهٔ والدهای val و test (از روی ۴۰ نظر gold) از silver حذف می‌شه که جمله‌های دیگهٔ همون نظر نرن تو train.
- `eval/datasets/review_split_manifest.json` شناسه‌ها رو ثبت می‌کنه؛ خروجی بین اجراها ثابته.
- `skill_split_meta.json` هم split ۱۴۱ توالی CRF رو نگه می‌داره (۹۹/۲۱/۲۱).

## اگه خواستی داده رو از نو بسازی

```bash
cd govah
python -m govah.ml.prepare_review_data   # یا از طریق train
python -m govah.cli.main train
python -m govah.cli.main build
```

اسکریپت‌های scrape به اینترنت نیاز دارن و جزو مسیر آفلاین نیستن؛ خروجی‌هاشون از قبل تو `govah_data/` هست که بشه بدون اینترنت مدل‌ها رو ساخت و تست کرد.
