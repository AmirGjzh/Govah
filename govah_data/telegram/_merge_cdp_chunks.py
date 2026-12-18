import json
import os
import re
from pathlib import Path
from datetime import datetime, timezone

# Optional helper script for merging browser-fetch chunks captured in Cursor logs.
# Point GOVAH_BROWSER_LOG_DIR at the folder containing cdp-response-Runtime.evaluate-*.json.
log_dir = Path(os.environ.get("GOVAH_BROWSER_LOG_DIR", "browser-logs"))
out_dir = Path(__file__).resolve().parent
out_dir.mkdir(parents=True, exist_ok=True)

candidates = sorted(
    log_dir.glob("cdp-response-Runtime.evaluate-*.json"),
    key=lambda p: p.stat().st_mtime,
)
chunks = {}
for p in candidates:
    try:
        raw = json.loads(p.read_text(encoding="utf-8"))
        val = raw.get("result", {}).get("value")
        if not isinstance(val, str):
            continue
        obj = json.loads(val)
        if (
            isinstance(obj, dict)
            and "i" in obj
            and "d" in obj
            and isinstance(obj["d"], list)
        ):
            chunks[obj["i"]] = obj
    except Exception:
        pass

print("chunk indices found:", sorted(chunks.keys()))
print("chunk sizes:", {k: len(v["d"]) for k, v in sorted(chunks.items())})
if chunks:
    print("expected total n:", next(iter(chunks.values()))["n"])

posts = {}
for i in sorted(chunks):
    for post in chunks[i]["d"]:
        posts[str(post["id"])] = post

print("unique posts:", len(posts))

scraped_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
out_path = out_dir / "asatidebeheshti_posts.jsonl"
review_re = re.compile(
    r"دانشکده\s|نمره\s*به\s*استاد|شیوه\s*تدریس|حضور\s*و\s*غیاب|"
    r"#مهندسی|#مدیریت|#کامپیوتر|#برق|#عمران|#ریاضی|#شیمی|#فیزیک|#حقوق|#روان"
)

reviewish = 0
with out_path.open("w", encoding="utf-8") as f:
    for pid in sorted(posts, key=lambda x: int(x)):
        p = posts[pid]
        text = p.get("text") or ""
        if review_re.search(text):
            reviewish += 1
        rec = {
            "date": p.get("date"),
            "text": text,
            "url": p.get("url") or f"https://t.me/asatidebeheshti/{pid}",
            "scraped_at": scraped_at,
            "message_id": int(pid),
        }
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")

ids = [int(i) for i in posts]
summary = {
    "channel": "asatidebeheshti",
    "channel_title": "اساتید بهشتی",
    "channel_url": "https://t.me/asatidebeheshti",
    "public_preview": "https://t.me/s/asatidebeheshti",
    "access": "public_preview_no_login",
    "subscribers_approx": "19.4K",
    "posts_saved": len(posts),
    "reviewish_heuristic": reviewish,
    "message_id_min": min(ids) if ids else None,
    "message_id_max": max(ids) if ids else None,
    "scraped_at": scraped_at,
    "limitations": [
        "Public web preview only; not full Telegram API history",
        "Shell/curl SSL to t.me blocked on this machine; scrape used browser fetch",
        "Channel mixes ads/announcements with professor reviews",
        "Older history beyond scraped range not included; full archive needs user Telegram export or MTProto API with user account",
        "Related guide channel @SBUrahnama mainly hosts submission forms; reviews published on @asatidebeheshti",
    ],
    "alternatives_for_full_archive": [
        "Telegram Desktop: export chat history for @asatidebeheshti",
        "Telethon/Pyrogram with user account (API id/hash from my.telegram.org)",
    ],
    "output_file": "govah_data/telegram/asatidebeheshti_posts.jsonl",
}
(out_dir / "summary.json").write_text(
    json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
)
readme = f"""# Telegram: اساتید بهشتی (@asatidebeheshti)

## Access
- **Public preview works without login:** https://t.me/s/asatidebeheshti
- Channel page: https://t.me/asatidebeheshti (~19.4K subscribers)
- No Telegram account/API key was used for this scrape

## Saved
- File: `asatidebeheshti_posts.jsonl`
- Posts: **{len(posts)}**
- Heuristic professor-review-like posts: **{reviewish}**
- Message ID range: {min(ids) if ids else None} – {max(ids) if ids else None}
- Fields: `date`, `text`, `url`, `scraped_at` (+ `message_id`)
- Scraped at: {scraped_at}

## Limits
- Recent/history window via public `/s/` preview pagination only (not full channel since day one).
- Local curl/Python SSL to t.me failed; scrape ran inside the Cursor browser.
- Feed mixes ads, university notices, and student professor reviews.
- For a complete archive: export from Telegram Desktop, or use Telethon/Pyrogram with your account.

## Related
- Guide/forms channel: https://t.me/s/SBUrahnama (mostly submission instructions; reviews go on asatidebeheshti)
- Ostadio + JobVision already scraped elsewhere under `govah_data/` — not redone here.
"""
(out_dir / "README.md").write_text(readme, encoding="utf-8")
print(json.dumps(summary, ensure_ascii=False, indent=2))
print("file size bytes", out_path.stat().st_size)
