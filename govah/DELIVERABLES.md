# گزارش تحویل Govah (v0.2.0)

مستندات کامل تحویل در `../docs/` است؛ از `../docs/HANDOFF.md` شروع کنید.

## هسته IE (نسخه فعلی)

مسیر پیش‌فرض if/else خالص نیست:

| بخش | مدل | مسیر آرتیفکت |
|---|---|---|
| Review aspect + polarity | TF-IDF (word+char) + LinearSVC | `artifacts/models/review_ie.joblib` |
| Job skill spans | CRF BIO (distant supervision) | `artifacts/models/skill_crf.joblib` |
| متریک آموزش | held-out F1/acc | `artifacts/models/train_metrics.json` |

هیوریستیک فقط برای برچسب نقره‌ای / fallback است. LLM ابری در مسیر پیش‌فرض استفاده نمی‌شود.

### متریک‌های کلیدی (baseline v0.2.0، test واقعی با n=24)

- `ml_pure`: aspect micro-F1 = 0.7013، polarity weighted-F1 = 0.5907، polarity macro-F1 = 0.5852
- `hybrid` (تولید): aspect micro-F1 = 0.7179، polarity weighted-F1 = 0.5907
- `heuristic`: aspect micro-F1 = 0.7568، polarity weighted-F1 = 0.6078، polarity macro-F1 = 0.4468
- Skill CRF test weighted-F1 = 0.4621، macro-F1 = 0.2745 (۲۱ توالی)
- Skill gold: فقط ۳ آگهی → P=0.9231، R=1.0، F1=0.96 (smoke test)
- ۳۶ تست پاس؛ pipeline mode = `offline_ml`؛ `llm_used=false`

> ⚠️ اعداد gold_all قبلی (مثل polarity accuracy ≈ 0.76) به‌دلیل نشت داده معتبر نیستند و از گزارش‌های رسمی حذف شدند. تفاوت heuristic و ML و دلیل آن در `../docs/EVAL.md` توضیح داده شده است.

## داده و طلا

- `eval/gold_samples.json`: ۴۰ نظر با برچسب جمله (۸۵ واحد)
- `eval/datasets/`: train 552 (511 silver + 41 gold)، val 20، test 24 + `review_split_manifest.json`
- Roster ۳۲ نفره؛ ۱۷۴ نظر ترکیبی؛ ۲۲۰ آگهی؛ ۲۱۱ آگهی با مهارت

## اجرا

```bash
# از ریشهٔ ریپو
bash scripts/setup.sh && source .venv/bin/activate && bash scripts/verify_handoff.sh
```

یا:

```bash
cd govah
python -m govah.cli.main train
python -m govah.cli.main build
python -m pytest -q
python eval/run_eval.py
```

گزارش‌های HTML قدیمی: `../docs/reports/` (صرفاً سابقه؛ اعداد قدیمی با eval جدید یکسان نیستند).
