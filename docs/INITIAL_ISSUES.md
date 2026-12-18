# Issueهای اولیهٔ پیشنهادی برای GitHub

این فایل برای کپی‌کردن به Issue board است. بعد از ساخت ریپو در GitHub، این‌ها را با برچسب‌های مشخص بسازید و به milestoneها وصل کنید.

پیشنهاد milestoneها:
- `v0.2.0-handoff` (بستهٔ تحویل فعلی)
- `v0.3.0-review-ie`
- `v0.3.0-skill-ie`
- `v0.4.0-final`

برچسب‌ها: `data`, `review-ie`, `skill-ie`, `eval`, `infra`, `docs`, `bug`, `good-first-issue`.

---

## 1. [data] بزرگ‌کردن gold نظرات به ۱۲۰–۱۵۰ جملهٔ سخت
**Labels:** `data`, `review-ie`
**Milestone:** `v0.3.0-review-ie`
**Owner پیشنهادی:** نیما + پارسا

**توضیح:** gold فعلی ۴۰ نظر / ۸۵ واحد جمله‌ای است (test=24، val=20) و برای تصمیم‌گیری آماری کافی نیست. نمونه‌های سخت (چندجنبه‌ای، نفی، جنبهٔ ضمنی، بدون cue، جملات مرکب با ولی/اما) اضافه شوند. ۲۰٪ داده دو برچسب‌زن داشته باشد و Cohen's kappa گزارش شود. test در `eval/test_ids.json` freeze شود.

**Acceptance criteria:**
- [ ] test حداقل ۸۰ واحد جمله‌ای
- [ ] val حداقل ۴۰ واحد
- [ ] kappa روی ۲۰٪ داده گزارش شده
- [ ] `review_split_manifest.json` بازتولید و commit شده
- [ ] baseline جدید ثبت و در `docs/EXPERIMENTS.md` اضافه شده

---

## 2. [eval] ارزیابی span-level مهارت‌ها
**Labels:** `eval`, `skill-ie`
**Milestone:** `v0.3.0-skill-ie`
**Owner پیشنهادی:** امیر + پارسا

**توضیح:** ارزیابی فعلی skills روی ۳ آگهی و set-level است. متریک span-level (مرز span + مهارت canonical) روی gold بزرگ‌تر اضافه شود.

**Acceptance criteria:**
- [ ] `eval_report.json` شامل `skills_gold.span_metrics` (P/R/F1) باشد
- [ ] gold مهارت حداقل ۲۰ آگهی داشته باشد (Issue ۸)
- [ ] تست واحد برای محاسبهٔ span match اضافه شود

---

## 3. [infra] فعال‌سازی محافظت از main و CI اجباری
**Labels:** `infra`
**Milestone:** `v0.2.0-handoff`
**Owner پیشنهادی:** امیر

**توضیح:** ریپوی GitHub خصوصی با branch protection روی `main`، حداقل یک reviewer، و اجرای CI روی PRها.

**Acceptance criteria:**
- [ ] `main` محافظت‌شده و merge مستقیم غیرفعال باشد
- [ ] CI (`.github/workflows/ci.yml`) روی PR اجرا و اجباری شود
- [ ] یک PR آزمایشی بدون CI سبز قابل merge نباشد
- [ ] collaboratorها به ریپو اضافه شده باشند

---

## 4. [review-ie] بندشکنی جمله بر اساس ولی/اما/هرچند/اگرچه
**Labels:** `review-ie`
**Milestone:** `v0.3.0-review-ie`
**Owner پیشنهادی:** نیما

**توضیح:** «تمرین زیاد بود ولی امتحان ساده بود» باید دو claim با aspect/polarity جدا بسازد. الآن یک جملهٔ مرکب با یک قطبیت/threshold می‌شود.

**Acceptance criteria:**
- [ ] حداقل ۳ تست واحد جدید برای جملات مرکب
- [ ] `ml_pure` aspect micro-F1 روی test ≥ 0.74 (از 0.7013)
- [ ] ردیف قبل/بعد در `docs/EXPERIMENTS.md`

---

## 5. [review-ie] مدیریت نفی و استثنا
**Labels:** `review-ie`
**Milestone:** `v0.3.0-review-ie`
**Owner پیشنهادی:** نیما

**توضیح:** الگوهای «بد نیست»، «سخت‌گیر نیست»، «توصیه نمی‌کنم»، «نمره کم نمی‌ده» و ترکیب‌های نفی/استثنا. regex فعلی گول می‌خورد.

**Acceptance criteria:**
- [ ] حداقل ۸ تست واحد
- [ ] polarity weighted-F1 روی test ≥ 0.65 (از 0.5907)
- [ ] polarity macro-F1 روی test ≥ 0.62 (از 0.5852)

---

## 6. [review-ie] مدل قطبیت وابسته به جنبه
**Labels:** `review-ie`
**Milestone:** `v0.3.0-review-ie`
**Owner پیشنهادی:** نیما

**توضیح:** یک classifier مشترک برای همهٔ جنبه‌ها باعث قاطی‌شدن معانی می‌شود («سخت» برای درس vs «سخت‌گیر» برای نمره). یا classifier جدا به ازای جنبه، یا feature جفت aspect-polarity.

**Acceptance criteria:**
- [ ] گزارش per-aspect polarity در eval
- [ ] polarity macro-F1 روی test ≥ 0.65
- [ ] افت aspect micro-F1 نداشته باشد
- [ ] latency گزارش شود

---

## 7. [skill-ie] ساده‌سازی CRF به B-SKILL/I-SKILL/O + Entity Linking
**Labels:** `skill-ie`
**Milestone:** `v0.3.0-skill-ie`
**Owner پیشنهادی:** پارسا

**توضیح:** برچسب‌های `B-python`، `B-sql`، ... پراکنده‌اند و F1 صفر زیاد دارند. برچسب‌ها به ۳ حالت کاهش یابند و نگاشت به مهارت canonical با alias catalog انجام شود.

**Acceptance criteria:**
- [ ] تعداد برچسب‌های CRF = ۳
- [ ] span-level F1 روی gold ≥ 0.55 (پس از Issue ۸)
- [ ] `pytest` سبز و مدل در همان مسیر artifact ذخیره شود
- [ ] ردیف جدید در `docs/EXPERIMENTS.md`

---

## 8. [data] gold مهارت‌ها: ۳۰–۴۰ آگهی با span مهارت
**Labels:** `data`, `skill-ie`
**Milestone:** `v0.3.0-skill-ie`
**Owner پیشنهادی:** پارسا

**توضیح:** gold فعلی ۳ آگهی است. حداقل ۳۰–۴۰ آگهی متنوع از `jobs.jsonl` با span کاراکتری/توکنی مهارت‌ها برچسب شوند.

**Acceptance criteria:**
- [ ] حداقل ۳۰ آگهی gold
- [ ] ۲۰٪ داده توسط دو نفر برچسب و توافق گزارش شود
- [ ] فرمت gold در `eval/skill_gold_samples.json` مستند شود

---

## 9. [review-ie] استخراج پیش‌نیازهای غیررسمی دروس
**Labels:** `review-ie`, `data`
**Milestone:** `v0.4.0-final`
**Owner پیشنهادی:** نیما

**توضیح:** این بخش در پروپوزال بود ولی پیاده نشده. الگوهای «برای این درس باید X بلد باشی»، «پیش‌نیازش Y است»، «بدون پیش‌زمینه هم می‌شود».

**Acceptance criteria:**
- [ ] حداقل ۱۵ نمونهٔ برچسب‌خورده
- [ ] دقت ≥ 0.7 روی نمونهٔ دستی
- [ ] خروجی در کارت استاد/درس نمایش داده شود

---

## 10. [docs/product] چت‌بات/Q&A محلی و بسته‌بندی نهایی
**Labels:** `docs`, `infra`
**Milestone:** `v0.4.0-final`
**Owner پیشنهادی:** امیر

**توضیح:** Q&A روی `GovahIndex` بدون LLM ابری (retrieval + قالب‌بندی پاسخ با ارجاع به شواهد)، دموی محلی، Release نهایی با checksum، و جلسهٔ تحویل.

**Acceptance criteria:**
- [ ] خروجی Q&A به claim/card ارجاع می‌دهد
- [ ] تست + دموی محلی
- [ ] تگ نهایی و Release با checksum
- [ ] هر سه نفر `bash scripts/verify_handoff.sh` را روی ماشین خود اجرا کرده‌اند

---

## نمونهٔ دستور با `gh` (بعد از نصب و `gh auth login`)

```bash
# در ریشهٔ ریپو
gh repo create govah --private --source=. --remote=origin --push
gh label create review-ie --color 1d76db --description "Review ABSA"
gh label create skill-ie --color 0e8a16 --description "Skill extraction"
gh label create eval --color d93f0b --description "Evaluation"
gh label create data --color fbca04 --description "Datasets and annotation"
gh label create infra --color 5319e7 --description "CI, repo, tooling"
gh label create docs --color cccccc --description "Documentation"
# سپس Issueها را از همین فایل با gh issue create بسازید.
```
