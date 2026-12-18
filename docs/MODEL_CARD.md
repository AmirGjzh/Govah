# Model Card — Govah IE v0.2.0

## مدل ۱: تشخیص جنبه و قطبیت نظرات

- **نوع:** TF-IDF (word + char) + LinearSVC (scikit-learn)
- **فایل:** `govah/artifacts/models/review_ie.joblib` (~۴.۲ مگ)
- **کد آموزش:** `govah/govah/ml/train_review_ie.py` (داده از `prepare_review_data.py` میاد)
- **کد استنتاج:** `govah/govah/ie/models/review_clf.py` + `govah/govah/ie/claims.py`
- **دادهٔ آموزش:** ۵۵۲ واحد جمله‌ای = ۵۱۱ واحد silver (regex روی ۱۷۴ نظر، بعد از حذف والدهای val/test) + ۴۱ واحد gold
- **برچسب‌ها:**
  - aspect (چندانتخابی): `teaching_quality, grading, workload, attendance, exams, projects, materials, behavior, difficulty, recommendation, assessment_contract, other`
  - polarity: `positive, negative, neutral, mixed`
- **به چه دردی می‌خوره؟** استخراج claim از نظرات فارسی دانشجویی در سطح جمله، برای ساختن کارت شواهد استاد و پیدا کردن تناقض‌ها.
- **محدودیت‌هاش:**
  - gold خیلی کوچیکه (val=20، test=24) → عدم‌قطعیتش بالاست.
  - برچسب silver نویزیه؛ مدل عملاً الگوهای regex رو بازتولید می‌کنه.
  - نفی و جمله‌های مرکب با ولی/اما رو خوب از هم جدا نمی‌کنه.
  - heuristic تو aspect micro-F1 روی test جلوتره (0.7568 در برابر 0.7013)؛ مدل بیشتر تو polarity macro-F1 برتری داره.
  - اگه نظرات سبک متفاوتی از دادهٔ اسکرپ‌شده داشته باشن، ممکنه افت کنه.
- **متریک‌های مرجع (test n=24):**
  - `ml_pure`: aspect micro-F1 0.7013 / macro 0.6561؛ polarity weighted-F1 0.5907 / macro 0.5852 / acc 0.5833
  - `hybrid`: aspect micro-F1 0.7179 / macro 0.6649؛ polarity همون قبلیه
- **محیط ساخت:** Python 3.14.4، scikit-learn 1.10.0، joblib 1.6.0 (نسخه‌های کامل تو `govah/requirements.lock`)
- **بازتولید:** `python -m govah.cli.main train` (قطعی؛ دو بار اجرا متریک یکسان داد)

## مدل ۲: تگر مهارت با CRF

- **نوع:** Conditional Random Field (sklearn-crfsuite) با برچسب‌های BIO به شکل `B-<skill>` / `I-<skill>` / `O`
- **فایل:** `govah/artifacts/models/skill_crf.joblib` (~۱۶۰ کیلوبایت)
- **کد آموزش:** `govah/govah/ml/train_skill_crf.py` + `skill_features.py`
- **کد استنتاج:** `govah/govah/ie/models/skill_tagger.py` + `govah/govah/ie/skills.py`
- **دادهٔ آموزش:** ۱۴۱ توالی (۹۹ train / ۲۱ val / ۲۱ test) با distant supervision از `skills[]` جاب‌ویژن که تو متن آگهی align شدن
- **به چه دردی می‌خوره؟** استخراج span مهارت از متن آگهی‌های شغلی؛ بعدش canonicalize با alias catalog و تجمیع نقش→مهارت.
- **محدودیت‌هاش:**
  - برچسب‌ها خیلی پراکنده‌ان؛ خیلی از `B-<skill>`ها support کم و F1 صفر دارن.
  - CRF روی test: weighted-F1=0.4621، macro-F1=0.2745 روی ۲۱ توالی.
  - gold مهارت فقط ۳ آگهیه → set-level F1=0.96 عملاً یه smoke testه.
  - هنوز ارزیابی span-level روی gold بزرگ نداریم.
  - fallback: اگه مدل نبود یا حالت heuristic بود، `extract_skills_heuristic` استفاده می‌شه.
- **محیط ساخت:** همون محیط بالا؛ `python-crfsuite 0.9.12`، `sklearn-crfsuite 0.5.0`.
- **بازتولید:** `python -m govah.cli.main train`

## چند نکتهٔ اخلاقی

- داده‌ها نظرهای واقعی دربارهٔ استادهای واقعی‌ان؛ خروجی باید به‌عنوان «شواهد» با ذکر تناقض‌ها و عدم‌قطعیت ارائه بشه، نه قضاوت قطعی.
- مدل‌ها روی دادهٔ اسکرپ‌شدهٔ محدود (یه دانشکده + یه کانال تلگرام + آگهی‌های ایران) آموزش دیدن و تعمیمشون به حوزه‌های دیگه ارزیابی نشده.

## نسخه‌بندی

- نسخهٔ پکیج: `0.2.0`
- Baseline: `govah/eval/baseline_v0.2.0.json`
- آموزش بعدی باید یه ردیف تو `docs/EXPERIMENTS.md` داشته باشه و اگه production عوض شد، baseline جدید با تگ جدید ثبت بشه.
