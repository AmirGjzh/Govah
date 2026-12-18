# لاگ آزمایش‌ها

هر آزمایش جدید یک ردیف اضافه کند: تاریخ | commit | روش | Aspect micro-F1 (test) | Aspect macro-F1 | Polarity weighted-F1 | Polarity macro-F1 | Polarity acc | Latency ms/unit | توضیح.

مرجع همهٔ اعداد: `govah/eval/run_eval.py` روی test ثابت (`n=24`) مگر خلاف آن ذکر شود.

## Baseline رسمی

| تاریخ | commit | روش | Asp micro-F1 | Asp macro-F1 | Pol weighted-F1 | Pol macro-F1 | Pol acc | Latency | توضیح |
|---|---|---|---:|---:|---:|---:|---:|---:|---|
| 2026-12-18 | `v0.2.0` (رجوع به baseline) | `ml_pure` | 0.7013 | 0.6561 | 0.5907 | 0.5852 | 0.5833 | ~3.6 ms | TF-IDF + LinearSVC، بدون cue enrichment |
| 2026-12-18 | `v0.2.0` | `hybrid` | 0.7179 | 0.6649 | 0.5907 | 0.5852 | 0.5833 | ~3.4 ms | تولید: ML + aspect cue regex |
| 2026-12-18 | `v0.2.0` | `heuristic` | 0.7568 | 0.6857 | 0.6078 | 0.4468 | 0.5833 | ~0.19 ms | فقط regex |

## Skill (smoke test، ۳ آگهی gold)

| تاریخ | روش | Set P | Set R | Set F1 | توضیح |
|---|---|---:|---:|---:|---|
| 2026-12-18 | CRF + heuristic (v0.2.0) | 0.9231 | 1.0 | 0.96 | روی ۳ آگهی؛ قابل استناد نیست |
| 2026-12-18 | heuristic (v0.2.0) | 0.9231 | 1.0 | 0.96 | همان ۳ آگهی |

CRF test روی ۲۱ توالی (برچسب‌های `B-<skill>`): weighted-F1=0.4621، macro-F1=0.2745.

## سابقهٔ نسخهٔ قدیمی (قبل از رفع split و leakage)

این اعداد در `docs/legacy/eval_out.json` و `docs/reports/NLP-S-Govah-Report-v5.html` هستند و **نباید** با baseline جدید مقایسه مستقیم شوند، چون split با `hash()` تصادفی بود، والدهای val از silver حذف نمی‌شدند و معیار gold_all با train هم‌پوشانی داشت:

- Review test aspect micro-F1 ≈ 0.697، polarity accuracy ≈ 0.52
- `gold_all` polarity accuracy ≈ 0.7647 (leaked) در برابر heuristic ≈ 0.6118
- Skill CRF test weighted-F1 ≈ 0.4621، macro-F1 ≈ 0.2745
- Pipeline: 174 reviews، 923 claims، 36 cards، 227 conflicts، 220 jobs، 12 roles

## قالب افزودن آزمایش

```markdown
| 2026-12-?? | `<short-sha>` | `ml_v2_negation` | 0.xxxx | 0.xxxx | 0.xxxx | 0.xxxx | 0.xxxx | x.x ms | توضیح کوتاه |
```

قبل از ثبت:
1. `python -m pytest -q`
2. `python eval/run_eval.py`
3. مطمئن شو split/test تغییر نکرده (`git diff govah/eval/datasets/review_split_manifest.json` خالی باشد).
4. اگر روی val تنظیم کرده‌ای، در توضیح بنویس.
