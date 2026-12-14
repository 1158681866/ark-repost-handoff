# ARK YouTube→Bilibili Repost — Handoff Package

Bilibili account: 「云雾凄凄」 (UID 3037486). Two parallel lines: tutorial queue (170) + other-type master list (52). As of 2026-12-14 morning: tutorials 71/170 published, other-type 47/52 published.

## Authority
`skill/SKILL.md` plus its five detail files (submit-and-finish, scope-and-standing-rules, draft-protocol-and-subtitles, covers, pinned-comments) is the governing doc — read it in full before any production work. It carries every hard rule (audio-track trap, SRT alignment, archive states, cover routes, submit/season/subtitle mechanics, publish window, two-track rule, sequential gate). This README is setup only; the skill decides the work.

## What is in this package
- `skill/` — SKILL.md + five detail files + skill.yaml (the rules; split 2026-12-14, incl. run-budget checkpoint rule and BEY 资讯/更新 proven status).
- `tools/` — all helper scripts (*.py), the tutorial queue (`queue_chronological.json`), state JSONs (collection_posts, space_posts, cover_urls, backlog scans, the 2026-12-09 mods audit with prepared pinned-comment texts for the 3 candidates).
- `goals/` — other-type master list (`others-pending-master-2026-12-04.md`, the 52-item queue) and the new-release watch watermark (`watch_watermark.json`, refreshed 2026-12-14).

## What is NOT in this package (you must set up yourself)
- **Login cookies are NOT included** (session credentials never travel). Run `tools/bili_login.py` and scan the QR code with the account owner's phone to log in; it writes `tools/bili_cookies.json`.
- **faster-whisper model** (~483 MB): download Systran/faster-whisper-small weights to `tools/models/faster-whisper-small/model.bin` before relying on transcription; verify the file exists first.
- **biliup-rs** binary (used for uploads): fetch a release build for your platform; the scripts expect it at `tools/biliup-rs`.
- **yt-dlp, ffmpeg, Python 3 + requests**: install; scripts use `PYTHONPATH=pylib python3 -m yt_dlp --no-check-certificate` for flat playlists.
- **Work dirs** (`work/<youtube_id>/` with downloads/SRTs/covers) are NOT included — they are per-item scratch. Drafts live on Bilibili, not here; re-establish breakpoints from LIVE state (account archive list + draft box), never from old logs alone.

## State as of 2026-12-14 ~09:20 (verify live before acting)
- Tutorials 71/170, other-type 47/52 published. q71 现代A字悬崖基地 (BV1XrCUzDEph) and o47 末日雪地建造挑战赛 (BV1XrCUzDEpg) published this morning, subtitles/collections verified.
- q72 全能雷龙基地 (BV182CUz7EeY) private, awaiting subtitle attach + flip; q73 draft prep in flight.
- o48 创世纪Pt1最佳建筑作品巡览 (BV18yCUzUEfG) private — first 灵感参考 item, UNPROVEN category: attach subtitles and report to LO for review, do NOT flip public. Collection 「方舟生存飞升建造灵感」 season 9800098.
- New-release follow-up items in agreed scope (official, Jukari101 map/mod trailers, BEY follow-up types) draft AND publish directly — no circling, no publish approval (LO, 2026-12-09). New-DLC content fast-tracks separately (LO, 2026-12-11). Only unproven/ambiguous/new-author items wait for LO. Mod trailers/map spotlights get NO collection.
- Publish window: submits only 08:00-24:00 Asia/Shanghai; flips allowed any hour once submitted in-window. Per-publish notification (title + BV link) immediately after flip verification, never gated on subtitle rechecks.
- Pinned comments: mod/skin list and/or chapter timestamps (Chinese titles) when the source has them, combined into one pin; deleting any superseded old UP comment in the same operation. Backfill done 2026-12-13; 126 older 2025 reposts untouched.
- Open: BV17jycz4EMF bilingual subtitle track attached server-side but not displaying (retry at 14:00 sweep); BV1kpCjzCED1 missing middle 9 mod links, repost decision pending LO (already asked, do not re-ask).

## Scheduled jobs to recreate (all Asia/Shanghai, report to the production side chat)
- Production advance every 15 min (one step per run per line; submits 08:00-24:00, >=65s apart, max 3 in flight per line).
- New-release watch every 1 hour (official / BEY / Jukari101).
- 14:00 daily subtitle sweep (re-attach dropped tracks).
