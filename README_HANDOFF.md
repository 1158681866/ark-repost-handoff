# ARK YouTube→Bilibili Repost — Handoff Package

Bilibili account: 「云雾凄凄」 (UID 3037486). Two parallel lines: tutorial queue (174) + other-type master list (52). As of 2026-12-16 13:35 CST: tutorials 93/174 published, other-type 52/52 cleared (2026-12-14).

## Authority
`skill/SKILL.md` plus its five detail files (submit-and-finish, scope-and-standing-rules, draft-protocol-and-subtitles, covers, pinned-comments) is the governing doc — read it in full before any production work. It carries every hard rule (audio-track trap, SRT alignment, archive states, cover routes, submit/season/subtitle mechanics, publish window, two-track rule, sequential gate, stale-news gate, subtitle-display gate, notify-immediately-after-flip). This README is setup only; the skill decides the work.

## What is in this package
- `skill/` — SKILL.md + five detail files + skill.yaml (the rules; split 2026-12-14; latest rules 2026-12-15 late: flip-then-notify-first before any next item, hold flip until zh subtitle track displays, pending decisions re-reported to LO with links).
- `tools/` — all helper scripts (*.py), the tutorial queue (`queue_chronological.json`, 174 items incl. #171-174 appended 2026-12-14), state JSONs (collection_posts, space_posts, cover_urls, backlog scans, the 2026-12-09 mods audit with prepared pinned-comment texts for the 3 candidates).
- `goals/` — other-type master list (`others-pending-master-2026-12-04.md`, the 52-item queue, cleared) and the roster watch watermark (`watch_watermark.json`, refreshed 2026-12-16).

## What is NOT in this package (you must set up yourself)
- **Login cookies are NOT included** (session credentials never travel). Run `tools/bili_login.py` and scan the QR code with the account owner's phone to log in; it writes `tools/bili_cookies.json`.
- **faster-whisper model** (~483 MB): download Systran/faster-whisper-small weights to `tools/models/faster-whisper-small/model.bin` before relying on transcription; verify the file exists first.
- **biliup-rs** binary (used for uploads): fetch a release build for your platform; the scripts expect it at `tools/biliup-rs`.
- **yt-dlp, ffmpeg, Python 3 + requests**: install; scripts use `PYTHONPATH=pylib python3 -m yt_dlp --no-check-certificate` for flat playlists.
- **Work dirs** (`work/<youtube_id>/` with downloads/SRTs/covers) are NOT included — they are per-item scratch. Drafts live on Bilibili, not here; re-establish breakpoints from LIVE state (account archive list + draft box), never from old logs alone.

## State as of 2026-12-16 ~13:35 CST (verify live before acting)
- Tutorials 93/174 published (q93 创世纪简易海洋前哨站 BV1Mrm2zmEGx, 2026-12-16 13:35); q94 prep is next. Other-type master list cleared 52/52 on 2026-12-14; it restarts only if monitoring appends new approved other-type items.
- Roster-author monitoring ON since 2026-12-14: hourly watch over all 18 roster channels (tutorial roster + TheOutcasts/Kviden/Veno + Ark: Survival Guide + Frodo the Dodo + Survivetheark/Jukari101/BEY) against per-channel watermarks. New tutorials append to queue tail; new-DLC （龙之国度） items from any roster author fast-track; ambiguous finds go to LO with links first.
- All current categories proven （灵感参考 2026-12-14; BEY 生物排行 + 资讯/更新 2026-12-13): in-scope follow-ups draft AND publish directly — no circling, no publish approval (LO, 2026-12-09). Only new authors / new categories / ambiguous cases wait for LO. Mod trailers/map spotlights get NO collection; 攻略-category items go to 「方舟生存飞升攻略」 season 9789933.
- Stale-news gate (2026-12-14): 资讯/预告/揭晓 items re-checked for timeliness at submit; if the event already happened, hold and report to LO. o52 龙之国度最终预告解析 (BV1V4C9ziEnb) was taken down same-day for this; it is only-self-visible and full deletion still needs LO's SMS verification in the creator centre — never re-publish it.
- Ruled DO NOT PUBLISH (LO, 2026-12-15): ImSammieeee 龙之国度开场过场 (mOdV2fHnUz4) and Veno 趣味挑战 x2 (Ae1ZM4xVkUg, EDU53gsAS8w) — never draft/queue/re-report. Cancelled/deleted, never re-dispatch: Survivetheark OSDfokjc-DA Dragontopia Launch Trailer.
- Publish window: submits only 08:00-24:00 Asia/Shanghai; flips allowed any hour once submitted in-window. Per-publish notification (title + BV link) immediately after flip verification, before starting the next item, never gated on subtitle rechecks. Subtitle gate: hold the flip until the zh track actually displays (LO, 2026-12-15).
- Pinned comments: mod/skin list and/or chapter timestamps (Chinese titles) when the source has them, combined into one pin; deleting any superseded old UP comment in the same operation. Backfill done 2026-12-13; 126 older 2025 reposts untouched.
- Open: BV17jycz4EMF （龙之国度维京新手基地） and BV14KCdzZEAq （龙之国度新元素矿脉攻略） bilingual subtitle tracks attached server-side but still not listing reliably — re-attach/recheck at each 14:00 sweep, do not report fixed until zh displays. Frodo Dragontopia follow-up backlog (9 new-creature guides + element-vein/alchemy/potion guides) cleared 2026-12-15 into the 攻略 collection.

## Scheduled jobs to recreate (all Asia/Shanghai, report to the production side chat)
- Production advance every 15 min (one step per run per line; submits 08:00-24:00, >=65s apart, max 3 in flight per line).
- Roster/new-release watch every 1 hour (all 18 roster channels vs watermark; drafts/queue-appends only, never submits).
- 14:00 daily subtitle sweep (re-attach dropped tracks; keep retrying BV17jycz4EMF and BV14KCdzZEAq until zh lists).
