# Telegram: اساتید بهشتی (@asatidebeheshti)

> **Note:** the raw archive `asatidebeheshti_posts.jsonl` (3,708 posts, contains contact info such as emails / phone numbers in ads) is gitignored and **not committed** to the public repo. Only the filtered CS review rows (`cs_professor_reviews.jsonl` → `../combined_reviews/`) are included. To regenerate the archive locally, use the scraper/browser instructions below.

## Access
- **Public preview works without login:** https://t.me/s/asatidebeheshti
- Channel page: https://t.me/asatidebeheshti (~19.4K subscribers)
- No Telegram account/API key was used for this scrape

## Saved
- File: `asatidebeheshti_posts.jsonl`
- Posts: **3708**
- Heuristic professor-review-like posts: **1492**
- Message ID range: 11101 – 17377
- Fields: `date`, `text`, `url`, `scraped_at` (+ `message_id`)
- Scraped at: 2026-11-06T07:57:49Z

## Limits
- Recent/history window via public `/s/` preview pagination only (not full channel since day one).
- Local curl/Python SSL to t.me failed; scrape ran inside the Cursor browser.
- Feed mixes ads, university notices, and student professor reviews.
- For a complete archive: export from Telegram Desktop, or use Telethon/Pyrogram with your account.

## Related
- Guide/forms channel: https://t.me/s/SBUrahnama (mostly submission instructions; reviews go on asatidebeheshti)
- Ostadio + JobVision already scraped elsewhere under `govah_data/` — not redone here.
