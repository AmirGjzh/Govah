# راهنمای مشارکت (Git workflow)

## اصول

- `main` همیشه سبز و قابل تحویل است. تغییر مستقیم روی `main` ممنوع؛ همه‌چیز با PR.
- هر PR حداقل یک reviewer (پیشنهاد: امیر مسئول merge).
- تصمیم‌های فنی مهم در Issue یا `docs/` ثبت شوند، نه فقط در تلگرام.
- داده یا خروجی مدل جدید حتماً با eval روی test ثابت گزارش شود (`docs/EXPERIMENTS.md`).
- هیچ‌کس هم‌زمان روی دو بخش نامرتبط PR بزرگ نمی‌دهد؛ PRها کوچک و متمرکز باشند.

## نام‌گذاری برنچ

```text
feat/<موضوع>      # قابلیت جدید، مثال: feat/negation-handling
fix/<موضوع>       # رفع باگ، مثال: fix/split-determinism
exp/<موضوع>       # آزمایش مدل/ویژگی، مثال: exp/clause-splitting
docs/<موضوع>      # مستندات
infra/<موضوع>     # CI، Makefile، اسکریپت‌ها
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

بعد در GitHub یک PR باز کنید و چک‌لیست PR را پر کنید. بعد از approve و سبز شدن CI، Squash merge کنید و برنچ را حذف کنید.

## چک‌لیست PR

- [ ] تست‌ها سبز است (`python -m pytest -q`).
- [ ] اگر مدل/ویژگی تغییر کرده: `eval/run_eval.py` اجرا شده و متریک‌ها قبل/بعد در توضیح PR آمده.
- [ ] اگر مدل یا split تغییر کرده: `docs/EXPERIMENTS.md` به‌روز شده.
- [ ] اگر داده یا API تغییر کرده: `docs/DATA.md` / `docs/ARCHITECTURE.md` به‌روز شده.
- [ ] مسیر مطلق، secret یا فایل زائد (`__pycache__`، `.pytest_cache`، `.venv`) اضافه نشده.
- [ ] سازگاری با `main` وجود دارد (branch را rebase/merge کنید).

## Issueها و برچسب‌ها

برچسب‌ها: `data`, `review-ie`, `skill-ie`, `eval`, `infra`, `docs`, `bug`, `good-first-issue`.

هر Issue بهتر است داشته باشد: توضیح مسئله، ورودی/خروجی مورد انتظار، معیار پذیرش (acceptance criteria). تسک‌های `docs/ROADMAP.md` می‌توانند مستقیم به Issue تبدیل شوند.

## کامیت‌ها

- پیام کوتاه و انگلیسی یا فارسی، ترجیحاً Conventional Commits: `feat:`, `fix:`, `docs:`, `test:`, `chore:`, `refactor:`.
- هر کامیت یک تغییر منطقی؛ از کامیت‌های غول‌آسا پرهیز کنید.

## CI

`.github/workflows/ci.yml` روی هر push/PR اجرا می‌شود:
- نصب وابستگی‌ها
- `pytest -q`
- یک build کوچک با `--job-limit 10` برای اطمینان از سالم بودن pipeline

## مالکیت بخش‌ها

جدول مالکیت در `docs/HANDOFF.md` آمده است. قبل از تغییر بخش متعلق به نفر دیگر، در Issue هماهنگ کنید.

## اجرا روی Windows / WSL

- مسیر پیشنهادی: WSL Ubuntu یا Linux/macOS.
- اگر روی Windows native اجرا می‌کنید، در PowerShell از `python` استفاده کنید و دستور `make` ممکن است نیاز به Git Bash/WSL داشته باشد.
- مسیرهای داخل کد با `pathlib` و نسبت به ریشهٔ `govah/` هستند؛ مسیر مطلق hardcode نکنید.
