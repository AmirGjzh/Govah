# چطور با هم کار کنیم؟

خیلی ساده: `main` همیشه باید تمیز و قابل اجرا باشه. مستقیم روش commit نکن، هر کاری داری تو یه برنچ جدا انجام بده و PR بده. هر PR حداقل یه نفر رو ببینه و CI سبز بشه بعد merge بشه. یکی از بچه‌ها هم مسئول merge نهایی باشه که شاخه‌ها از هم دور نشن.

تصمیم‌های مهم رو تو Issue یا تو `docs/` بنویس تا بعداً معلوم باشه چرا این‌طوری کردیم. اگه مدل یا داده رو تغییر دادی، حتماً eval روی همون test ثابت رو بگیر و نتیجه رو تو `docs/EXPERIMENTS.md` ثبت کن.

## اسم برنچ‌ها

```text
feat/...    قابلیت جدید، مثلاً feat/negation
fix/...     رفع باگ، مثلاً fix/split
exp/...     آزمایش مدل یا ویژگی، مثلاً exp/clause-splitting
docs/...    مستندات
infra/...   CI، Makefile، اسکریپت‌ها
```

## چرخهٔ کار

```bash
git checkout main
git pull --ff-only
git checkout -b feat/short-name
# ... تغییرات ...
python -m pytest -q
cd govah && python eval/run_eval.py
git add -A && git commit -m "feat: توضیح کوتاه"
git push -u origin feat/short-name
```

بعد تو GitHub یه PR باز کن و چک‌لیستش رو پر کن. بعد از approve و سبز شدن CI، squash merge کن و برنچ رو پاک کن.

## چک‌لیست PR

- [ ] `pytest` سبزه
- [ ] اگه مدل/ویژگی عوض شده: `eval/run_eval.py` اجرا شده و متریک‌های قبل/بعد تو توضیح PR هست
- [ ] اگه مدل یا split عوض شده: `docs/EXPERIMENTS.md` به‌روزه
- [ ] اگه داده یا API عوض شده: `docs/DATA.md` یا `docs/ARCHITECTURE.md` به‌روزه
- [ ] مسیر مطلق، secret یا فایل زائد (`__pycache__`، `.pytest_cache`، `.venv`) اضافه نشده
- [ ] برنچ با `main` همگامه

## Issueها

برچسب‌ها: `data`, `review-ie`, `skill-ie`, `eval`, `infra`, `docs`, `bug`, `good-first-issue`.

هر Issue بهتره سه چیز داشته باشه: مسئله چیه، خروجی مورد انتظار چیه، از کجا بفهمیم تموم شده. کارهای `docs/ROADMAP.md` دقیقاً همین‌طوری نوشته شدن؛ می‌تونی مستقیم ازشون Issue بسازی.

## CI

`.github/workflows/ci.yml` روی هر push و PR این‌ها رو اجرا می‌کنه: نصب وابستگی‌ها، `pytest -q`، یه build کوچیک با `--job-limit 10`، و `eval/run_eval.py`.

## تقسیم کار

تو `docs/HANDOFF.md` نوشته شده کدوم بخش دست کیه. قبل از دست‌زدن به بخش بقیه، تو Issue هماهنگ کن.

## ویندوز یا WSL؟

پیشنهاد ما WSL اوبونتو یا لینوکس/مک‌ئه. اگه native ویندوز کار می‌کنی، تو PowerShell از `python` استفاده کن؛ `make` شاید نباشه ولی `scripts/setup.sh` و `scripts/verify_handoff.sh` تو Git Bash/WSL کار می‌کنن. تو کد هم با `pathlib` کار کن و مسیر مطلق hardcode نکن.
