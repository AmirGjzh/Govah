# Jobvision — آگهی‌های شغلی مرتبط با کامپیوتر / IT

## منبع
- سایت: https://jobvision.ir/
- API عمومی همان که فرانت‌اند سایت صدا می‌زند (بدون توکن خصوصی):
  - لیست: `POST https://candidateapi.jobvision.ir/api/v1/JobPost/list`
  - جزئیات: `GET https://candidateapi.jobvision.ir/api/v1/JobPost/Detail?jobPostId=...`
  - دسته‌ها: `GET https://candidateapi.jobvision.ir/api/v1/Basedata/GetListOfJobCategories`

## چه چیزی جمع شد
| فایل | محتوا |
|------|--------|
| `jobs.jsonl` | آگهی‌های ساخت‌یافته + متن خام برای IE |
| `jobs_summary.json` | خلاصه آمار و توزیع دسته/سطح |
| `raw_pages/*.json` | پاسخ خام Detail برای هر آگهی — به‌دلیل حجم، در ریپوی عمومی commit نشده و gitignored است؛ با اسکریپت‌ها قابل بازتولید است |
| `scrape_jobvision.py` / `enrich_jobs.py` | اسکریپت‌ها |

## آمار (آخرین اجرا)
- **آگهی‌ها:** 220 (یکتا بر اساس id)
- **شرکت‌های یکتا:** ~193
- با حقوق نمایش‌داده‌شده: بخشی از آگهی‌ها
- با skills استخراج‌شده از `softwareRequirements`: اکثر آگهی‌ها
- همه با `description_full` و/یا `requirements_text` / `requirements_raw_for_ie`
- بلاک/کپچا: خیر

### پوشش دسته‌ها (نمونه)
- توسعه نرم‌افزار و برنامه‌نویسی (`developer`)
- شبکه / DevOps / پشتیبانی (`network`)
- علوم داده / هوش مصنوعی (`data-science`)
- تست نرم‌افزار (`software-qa`)
- UI/UX، مدیر محصول، طراحی بازی، دیجیتال مارکتینگ
- به‌علاوه جستجوی کلیدواژه‌ای: backend, frontend, fullstack, devops, android, ios, react, python, امنیت، …

## فیلدهای ساخت‌یافته
`id`, `title`, `company`, `location`, `seniority`, `employment_type`, `salary`, `categories`, `skills`, `software_requirements`, `requirements_text`, `description_excerpt`, `description_full`, `requirements_raw_for_ie`, `url`, `source_query`, `scraped_at`

## محدودیت‌ها
- soft-cap حدود 220 آگهی برای احترام به rate limit (هدف اولیه 80–150+ بود).
- بعضی آگهی‌های دیجیتال‌مارکتینگ/محتوا ممکن است مهارت CS کمتری بخواهند؛ برای عرض پوشش نگه داشته شدند.
- فیلتر `jobCategoryUrlTitle` فقط با slugهای معتبر سایت کار می‌کند (مثلاً `developer` نه `software`).
- Rate limit: حدود 0.6–1.3 ثانیه بین درخواست‌ها.

## روش
فقط endpointهای عمومی front-end؛ بدون لاگین، بدون credential، بدون دور زدن دسترسی.
