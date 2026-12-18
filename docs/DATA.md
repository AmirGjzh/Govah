# داده‌ها و منابع

## خلاصهٔ حجم

| مجموعه | مسیر | تعداد | یادداشت |
|---|---|---:|---|
| اساتید رسمی | `govah_data/faculty_official.json` | 32 | منبع authoritative دانشکده |
| Roster نرمال‌شده | `govah_data/faculty_roster.json` | 32 | برای تطبیق نام‌ها |
| نظرات ترکیبی | `govah_data/combined_reviews/all_cs_reviews.jsonl` | 174 | 132 Ostadio + 42 Telegram |
| آگهی‌های شغلی | `govah_data/jobvision/jobs.jsonl` | 220 | 182 با فیلد `skills`؛ pipeline روی 211 مهارت استخراج کرد |
| gold نظرات | `govah/eval/gold_samples.json` | 40 نظر / 85 واحد جمله‌ای | برچسب دستی/نیمه‌دستی |
| gold مهارت | `govah/eval/skill_gold_samples.json` | 3 آگهی | فقط smoke test |
| Split نظرات | `govah/eval/datasets/` | train 552 (511 silver + 41 gold)، val 20، test 24 | والدهای val/test حذف‌شده از silver |

## منبع ۱: Ostadio

- سایت عمومی `https://ostadio.net/`، دانشکدهٔ مهندسی و علوم کامپیوتر دانشگاه شهید بهشتی (`faculty_id=164`).
- اسکریپت‌ها: `govah_data/ostadio/scrape_ostadio.py` و `search_faculty_extra.py`.
- فایل‌های کلیدی: `professors.json`، `reviews_cs.json`، `professors_all_scraped.json` (فقط دادهٔ خام/کمکی).
- محدودیت: پوشش فقط دانشکدهٔ `faculty_id=164`؛ بعضی نظرات فقط امتیاز دارند بدون متن؛ rate limit رعایت شده؛ بدون لاگین/دور زدن دسترسی.
- جزئیات بیشتر: `govah_data/ostadio/README.md`.

## منبع ۲: Telegram (`@asatidebeheshti`)

- پیش‌نمایش عمومی `https://t.me/s/asatidebeheshti`؛ بدون اکانت/API تلگرام.
- `asatidebeheshti_posts.jsonl`: ۳۷۰۸ پست عمومی در بازهٔ دیده‌شده — **در ریپوی عمومی commit نشده** چون شامل ایمیل/شمارهٔ تماس است؛ برای بازتولید محلی از اسکریپت‌ها استفاده کنید.
- `cs_professor_reviews.jsonl`: ۴۲ ردیف ساخت‌یافته از ۳۲ پست یکتا پس از تطبیق نام با roster.
- اسکریپت فیلتر: `govah_data/telegram/filter_cs_reviews.py`.
- محدودیت: پنجرهٔ زمانی محدود به pagination عمومی؛ مخلوط با آگهی/اطلاعیه؛ تطبیق نام ممکن است خطای false positive/negative داشته باشد.
- جزئیات: `govah_data/telegram/README.md` و `README_cs_reviews.md`.

## منبع ۳: JobVision

- API عمومی فرانت‌اند (`candidateapi.jobvision.ir`)، بدون توکن خصوصی.
- `jobs.jsonl` (۲۲۰ آگهی) + `raw_pages/*.json` (پاسخ خام؛ در ریپوی عمومی commit نشده و gitignored است).
- اسکریپت‌ها: `govah_data/jobvision/scrape_jobvision.py` و `enrich_jobs.py`.
- ۱۸۲ آگهی فیلد `skills` دارند؛ pipeline با CRF/هیوریستیک در مجموع ۲۱۱ آگهی حداقل یک مهارت استخراج کرده است.
- محدودیت: soft-cap ۲۲۰ برای رعایت rate limit؛ برخی آگهی‌های غیر CS (دیجیتال مارکتینگ) هم هستند.
- جزئیات: `govah_data/jobvision/README.md`.

## Schema خلاصه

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
در split، هر `sentence_label` یک واحد ارزیابی است (۸۵ واحد از ۴۰ نظر). شناسهٔ والد (`id` نظر gold) برای grouped split استفاده می‌شود.

### آگهی شغلی (`jobs.jsonl`) — فیلدهای مهم
`id`, `title`, `company`, `categories`, `skills`, `software_requirements`, `requirements_text`, `description_full`, `requirements_raw_for_ie`, `url`, `source_query`, `scraped_at`.

## پروتکل split و جلوگیری از نشت

- `prepare_review_data.py` والدها را بر اساس `sha256(f"{parent_id}:{seed}")` مرتب می‌کند (seed=42) و ۲۰/۲۴ واحد val/test می‌سازد.
- **تمام** متن والدهای val و test (از روی ۴۰ نظر gold) از silver حذف می‌شود تا جمله‌های دیگر همان نظر وارد train نشود.
- `eval/datasets/review_split_manifest.json` شناسه‌های والدها و واحدها را ثبت می‌کند؛ خروجی بین اجراها ثابت است.
- `skill_split_meta.json` تقسیم ۱۴۱ توالی (۹۹/۲۱/۲۱) CRF را ثبت می‌کند.

## بازتولید داده

```bash
cd govah
python -m govah.ml.prepare_review_data   # یا از طریق train
python -m govah.cli.main train
python -m govah.cli.main build
```

اسکریپت‌های scrape نیاز به شبکه دارند و بخشی از مسیر آفلاین نیستند؛ خروجی‌های اسکرپ‌شده در `govah_data/` نگه داشته شده‌اند تا بازتولید مدل‌ها بدون اینترنت ممکن باشد.

## اخلاق، حریم خصوصی و انتشار

- داده‌ها از صفحات عمومی جمع‌آوری شده‌اند؛ با این حال متن نظرات می‌تواند حاوی اطلاعات شخصی یا قضاوت دربارهٔ افراد واقعی باشد.
- **آرشیو خام پست‌های تلگرام** (`govah_data/telegram/asatidebeheshti_posts.jsonl`) شامل ۲۶ ایمیل و ۷۵ شمارهٔ تلفن بود؛ به همین دلیل در `.gitignore` قرار گرفته و در ریپوی عمومی commit نشده است. اسکریپت‌های `filter_cs_reviews.py` و `_merge_cdp_chunks.py` برای بازتولید محلی باقی مانده‌اند؛ نظرات فیلترشدهٔ CS در `cs_professor_reviews.jsonl` و `combined_reviews/` موجود است.
- اگر ریپو عمومی است، در صورت درخواست تیم/دانشگاه آن را خصوصی کنید یا داده‌های خام (`govah_data/ostadio/`، `govah_data/combined_reviews/`، `govah_data/telegram/cs_professor_reviews.jsonl`) را حذف/بی‌نام کنید.
- خروجی سیستم «شواهد» است نه حکم قطعی؛ در UI باید عدم‌قطعیت و تناقض‌ها نمایش داده شود.
- هیچ کلید API یا secretی در ریپو نیست؛ `.env` در `.gitignore` است.
