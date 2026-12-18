# CS professor reviews from Telegram (`asatidebeheshti`)

## What
Filtered student-review-like posts mentioning Shahid Beheshti CS faculty (from `faculty_official.json`, **32** names) with **loose** Persian matching: partial names (first+last, first+middle), distinctive surnames, space/ZWNJ-insensitive and glued forms.

## Outputs
- `cs_professor_reviews.jsonl` — **42** structured rows (32 unique posts; multi-professor posts emit multiple rows)
- `cs_professor_reviews_summary.json` — counts + unmatched CS-context samples
- `../combined_reviews/` — merge with Ostadio CS reviews

## Counts per professor

| Professor | Telegram reviews |
|---|---:|
| حمیدرضا مهدیانی | 5 |
| رامک قوامی زاده میبدی | 5 |
| صادق علی اکبری | 4 |
| الهام چشمی خانی خانقاه | 3 |
| دارا رحمتی | 3 |
| مجتبی وحیدی اصل | 3 |
| محبوبه صمدی | 3 |
| راضیه سالاری فرد | 2 |
| یاسر شکفته | 2 |
| اسلام ناظمی | 1 |
| حسن حقیقی | 1 |
| سید حسین عطارزاده نیاکی | 1 |
| سید محمد حسینی | 1 |
| علیرضا طالب پور | 1 |
| فرشاد صفایی سمنانی | 1 |
| مائده مشرف دهکردی | 1 |
| محبوبه ریاحی مدوار | 1 |
| مقصود عباسپور | 1 |
| منیره عبدوس | 1 |
| مهران علیدوست نیا | 1 |
| کیوان ناوی | 1 |
| آرمین سلیمی بدر | 0 |
| احمدعلی آبین | 0 |
| حامد ملک | 0 |
| عبدالمعین اسقائی | 0 |
| علی جهانیان | 0 |
| علیرضا شاملی سندی | 0 |
| فریدون شمس علیئی | 0 |
| قاسم جابری پور | 0 |
| محسن ابراهیمی مقدم | 0 |
| محمود نشاطی | 0 |
| مهرنوش شمس فرد | 0 |

**Total matched rows:** 42 from 1257 review-like / 3708 posts (was 21 under strict matching).

## Fields
`professor_name_matched`, `confidence`, `match_kind`, `date`, `text`, `url`, `message_id`, `source=telegram`

## Regenerate
```bash
python filter_cs_reviews.py
```
