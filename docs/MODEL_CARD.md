# Model Card — Govah IE v0.2.0

## مدل ۱: Review Aspect + Polarity Classifier

- **نوع**: TF-IDF (word + char) + LinearSVC (scikit-learn)
- **فایل**: `govah/artifacts/models/review_ie.joblib` (~4.2 MB)
- **کد آموزش**: `govah/govah/ml/train_review_ie.py` (داده از `prepare_review_data.py`)
- **کد استنتاج**: `govah/govah/ie/models/review_clf.py` + `govah/govah/ie/claims.py`
- **دادهٔ آموزش**: ۵۵۲ واحد جمله‌ای = ۵۱۱ واحد silver (از regex بر روی ۱۷۴ نظر منهای والدهای val/test) + ۴۱ واحد gold
- **برچسب‌ها**:
  - aspect (چندانتخابی): `teaching_quality, grading, workload, attendance, exams, projects, materials, behavior, difficulty, recommendation, assessment_contract, other`
  - polarity: `positive, negative, neutral, mixed`
- **استفادهٔ مورد نظر**: استخراج claim از نظرات فارسی دانشجویی در سطح جمله، برای ساخت کارت شواهد استاد و تشخیص تناقض.
- **خروجی خطا / محدودیت‌ها**:
  - دادهٔ gold کوچک (val=20، test=24) → عدم‌قطعیت بالا.
  - برچسب silver نویزی؛ مدل الگوهای regex را بازتولید می‌کند.
  - نفی و جملات مرکب با ولی/اما را به‌خوبی جدا نمی‌کند.
  - heuristic در aspect micro-F1 روی test جلوتر است (0.7568 vs 0.7013)؛ مدل عمدتاً در polarity macro-F1 برتری دارد.
  - روی نظرات با سبک متفاوت از دادهٔ اسکرپ‌شده ممکن است عملکرد افت کند.
- **متریک‌های مرجع (test n=24)**:
  - `ml_pure`: aspect micro-F1 0.7013 / macro 0.6561؛ polarity weighted-F1 0.5907 / macro 0.5852 / acc 0.5833
  - `hybrid`: aspect micro-F1 0.7179 / macro 0.6649؛ polarity همان
- **محیط ساخت**: Python 3.14.4، scikit-learn 1.10.0، joblib 1.6.0 (وابستگی‌های کامل در `govah/requirements.lock`)
- **بازتولید**: `python -m govah.cli.main train` (قطعی؛ دو اجرا متریک یکسان داد)

## مدل ۲: Skill CRF Tagger

- **نوع**: Conditional Random Field (sklearn-crfsuite) با برچسب‌های BIO به‌فرم `B-<skill>` / `I-<skill>` / `O`
- **فایل**: `govah/artifacts/models/skill_crf.joblib` (~160 KB)
- **کد آموزش**: `govah/govah/ml/train_skill_crf.py` + `skill_features.py`
- **کد استنتاج**: `govah/govah/ie/models/skill_tagger.py` + `govah/govah/ie/skills.py`
- **دادهٔ آموزش**: ۱۴۱ توالی (۹۹ train / ۲۱ val / ۲۱ test) با distant supervision از `skills[]` جاب‌ویژن که در متن آگهی align شده‌اند
- **استفادهٔ مورد نظر**: استخراج span مهارت از متن آگهی‌های شغلی؛ سپس canonicalize با alias catalog و تجمیع نقش→مهارت.
- **خروجی خطا / محدودیت‌ها**:
  - برچسب‌های بسیار پراکنده؛ بسیاری از `B-<skill>`ها support کم و F1 صفر دارند.
  - CRF test weighted-F1=0.4621، macro-F1=0.2745 روی ۲۱ توالی.
  - gold مهارت فقط ۳ آگهی → set-level F1=0.96 عملاً smoke test است.
  - فعلاً ارزیابی span-level روی gold بزرگ وجود ندارد.
  - fallback: در نبود مدل یا در حالت heuristic، `extract_skills_heuristic` استفاده می‌شود.
- **محیط ساخت**: همان محیط بالا؛ `python-crfsuite 0.9.12`، `sklearn-crfsuite 0.5.0`.
- **بازتولید**: `python -m govah.cli.main train`

## ملاحظات اخلاقی

- داده‌ها شامل نظرات واقعی دربارهٔ اساتید واقعی است؛ خروجی باید به‌عنوان «شواهد» با ذکر تناقض‌ها و عدم‌قطعیت ارائه شود، نه قضاوت قطعی.
- ریپو و آرتیفکت‌ها نباید بدون سیاست‌گذاری داده عمومی شوند.
- مدل‌ها روی دادهٔ اسکرپ‌شدهٔ محدود (یک دانشکده + یک کانال تلگرام + آگهی‌های ایران) آموزش دیده‌اند و تعمیم آن‌ها به حوزه‌های دیگر ارزیابی نشده است.

## نسخه‌بندی

- نسخهٔ پکیج: `0.2.0`
- Baseline: `govah/eval/baseline_v0.2.0.json`
- آموزش بعدی باید یک ردیف در `docs/EXPERIMENTS.md` و در صورت تغییر production، baseline جدید با تگ جدید داشته باشد.
