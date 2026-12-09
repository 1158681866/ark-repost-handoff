# ARK YouTube→Bilibili Repost — Handoff Package

Bilibili account: 「云雾凄凄」 (UID 3037486). Two parallel lines: tutorial queue (170) + other-type master list (52). As of 2026-12-09 night: tutorials 52/170 published, other-type 27/52 published.

## Authority
`skill/youtube_to_bilibili_repost/SKILL.md` is the governing doc — read it in full before any production work. It carries every hard rule (audio-track trap, SRT alignment, archive states, cover routes, submit/season/subtitle mechanics, publish window, two-track rule, sequential gate). This README is setup only; the skill decides the work.

## What is in this package
- `skill/` — SKILL.md + skill.yaml (the rules).
- `tools/` — all helper scripts (*.py), the tutorial queue (`queue_chronological.json`), state JSONs (collection_posts, space_posts, cover_urls, backlog scans, the 2026-12-09 mods audit with prepared pinned-comment texts for the 3 candidates).
- `goals/` — other-type master list (`others-pending-master-2026-12-04.md`, the 52-item queue) and the new-release watch watermark (`watch_watermark.json`, as of 2026-12-09).

## What is NOT in this package (you must set up yourself)
- **Login cookies are NOT included** (session credentials never travel). Run `tools/bili_login.py` and scan the QR code with the account owner's phone to log in; it writes `tools/bili_cookies.json`.
- **faster-whisper model** (~483 MB): download Systran/faster-whisper-small weights to `tools/models/faster-whisper-small/model.bin` before relying on transcription; verify the file exists first.
- **biliup-rs** binary (used for uploads): fetch a release build for your platform; the scripts expect it at `tools/biliup-rs`.
- **yt-dlp, ffmpeg, Python 3 + requests**: install; scripts use `PYTHONPATH=pylib python3 -m yt_dlp --no-check-certificate` for flat playlists.
- **Work dirs** (`work/<youtube_id>/` with downloads/SRTs/covers) are NOT included — they are per-item scratch. Drafts live on Bilibili, not here; re-establish breakpoints from LIVE state (account archive list + draft box), never from old logs alone.

## State as of 2026-12-09 ~23:50 (verify live before acting)
- Tutorial #53 (Etholdir kzH5ttcNpr4 简约中世纪小屋): verified draft 4240954, staged for submit.
- Tutorial #54 (Etholdir uXgFIArk-rM 精灵桥) + other-type #28 (Etholdir e2ORsf_2JBc Bjarnheim 30个建家点) + 3 new-release candidates (Jukari101 Cliffans s7njP2ajHuk; BEY 20 Mods R7tStYNoze4; BEY Dragontopia nU-zwwVq_a0): prep to verified drafts was running overnight; #28's first prep agent died mid-download but the 6.8 GB download survived and a resume agent was dispatched.
- New-release follow-up items in agreed scope (official, Jukari101 map/mod trailers, BEY follow-up types) draft AND publish directly — no circling, no publish approval (LO, 2026-12-09). Only unproven/ambiguous/new-author items wait for LO. Mod trailers/map spotlights get NO collection.
- Publish window: submits only 08:00–24:00 Asia/Shanghai (no submits after ~23:20, pubdate lands ~20–40 min after submit); flips allowed any hour once submitted in-window. Per-publish notification (title + BV link) immediately after flip verification, never gated on subtitle rechecks.
- Mod/skin pinned comments: when a source lists mods/skins, post the list as a pinned comment at publish time. 2026-12-08 backfill done (65 checked, 25 posted); 126 older 2025 reposts are NOT to be touched (LO: 老的先不动).

## Scheduled jobs to recreate (all Asia/Shanghai, report to the production side chat)
- 08:05 daily advance (both lines, up to 3 items/line, retry 1 on failure) — includes STEP 1b: pick up verified in-scope follow-up drafts and publish them.
- 09:35 + 21:00 daily new-release watch (official / Jukari101 / BEY).
- 14:00 daily midday check (idle-line recovery + subtitle sweep of last-7-days publishes, re-attach dropped tracks).
- 18:30 daily evening push (submit+publish staged drafts, or prep if none staged).
- 21:30 daily night prep (draft-only prep for idle lines, no submits).
