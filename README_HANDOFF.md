# ARK YouTube→Bilibili Repost — Handoff Package

Bilibili account: 「云雾凄凄」 (UID 3037486). Tutorial queue (175) + other-type master list (52), both cleared. As of 2026-12-31: tutorials 175/175 cleared 2026-12-26 (q175 雪地庄园 BV12PSLzbEHX), other-type 52/52 cleared, nothing in flight; only roster-monitoring follow-up / fast-track remains.

## Authority
`skill/SKILL.md` plus its five detail files (submit-and-finish, scope-and-standing-rules, draft-protocol-and-subtitles, covers, pinned-comments) is the governing doc — read it in full before any production work. It carries every hard rule (audio-track trap, SRT alignment, archive states, cover routes, submit/season/subtitle mechanics, publish window, two-track rule, sequential gate, stale-news gate, subtitle-display gate, notify-immediately-after-flip, rolling pinned-comment recheck, single-writer flock claim, far-range-capped URL probe). This README is setup only; the skill decides the work.

## What is in this package
- `skill/` — SKILL.md + five detail files + skill.yaml (the rules; split 2026-12-14; refreshed 2026-12-31, incl. the single-writer flock claim + far-range-capped URL rules (2026-12-31) and the rolling pinned-comment recheck rule (2026-12-28); earlier: subtitle content-rejection bisect + English CTA line pre-drop, flip-then-notify-first, hold flip until zh subtitle track displays, pending decisions re-reported to LO with links).
- `tools/` — all helper scripts (*.py, refreshed 2026-12-31), the tutorial queue (`queue_chronological.json`, 175 items, cleared), state JSONs (collection_posts, space_posts, cover_urls, backlog scans, the 2026-12-09 mods audit, backfill_mods_final_log).
- `goals/` — other-type master list (`others-pending-master-2026-12-04.md`, the 52-item queue, cleared), the roster watch watermark (`watch_watermark.json`, refreshed 2026-12-31), and rolling pinned-comment recheck state (`pin_rolling_recheck.json`, refreshed 2026-12-31).

## What is NOT in this package (you must set up yourself)
- **Login cookies are NOT included** (session credentials never travel). Run `tools/bili_login.py` and scan the QR code with the account owner's phone to log in; it writes `tools/bili_cookies.json`.
- **faster-whisper model** (~483 MB): download Systran/faster-whisper-small weights to `tools/models/faster-whisper-small/model.bin` before relying on transcription; verify the file exists first.
- **biliup-rs** binary (used for uploads): fetch a release build for your platform; the scripts expect it at `tools/biliup-rs`.
- **yt-dlp, ffmpeg, Python 3 + requests**: install; scripts use `PYTHONPATH=pylib python3 -m yt_dlp --no-check-certificate` for flat playlists.
- **Work dirs** (`work/<youtube_id>/` with downloads/SRTs/covers) are NOT included — they are per-item scratch. Drafts live on Bilibili, not here; re-establish breakpoints from LIVE state (account archive list + draft box), never from old logs alone.

## State as of 2026-12-31 (verify live before acting)
- Tutorials 175/175 cleared 2026-12-26 (q175 雪地庄园 BV12PSLzbEHX). Other-type 52/52 cleared. Draft box empty. No owed pinned-comment recheck open: owed rechecks fully closed 2026-12-28 (tutorial q106–q175, other-type o1–o51, follow-up/fast-track; eight pins actually added/merged).
- Rolling pinned-comment recheck (LO, 2026-12-28): in idle rounds with no owed recheck open, recheck one published archive's pinned comment every 2 hours, oldest last-recheck first (~227 archives, ~19-day cycle; state in `goals/pin_rolling_recheck.json`); silent when unchanged, report only pin additions/merges with link; skip on YouTube rate limits. See pinned-comments.md.
- Roster-author monitoring hourly + production advance HOURLY since 2026-12-30 (LO: 15 min was too fast, changed to every 1 hour; both start at :17, so the single-writer flock claim in SKILL.md prevents concurrent writes to the same video). Hourly watch over all roster authors (tutorial roster + TheOutcasts/Kviden/Veno + Ark: Survival Guide + Frodo the Dodo + Survivetheark/Jukari101/BEY) against per-channel watermarks. New tutorials append to queue tail; new-DLC items from any roster author fast-track within approved categories; ambiguous finds go to LO with links first. No new authors (LO, 2026-12-20).
- Latest publishes: BEY 龙之国度战利品表变更 BV1Rf21zpEAU (2026-12-30, standalone); Etholdir 龙之国度巨龙庄园建造教程 BV1WP2Sz2E43 (2026-12-31 08:44, tutorial collection 5279352, bilingual subtitles + chapter/material pin verified); TheOutcasts 让AI完全操控方舟 BV1sH2UzLETj (2026-12-31 10:38, standalone; LO per-item fast-track approval, not a category precedent). Drafts deleted, nothing in flight.
- All current categories proven （灵感参考 2026-12-14; BEY 生物排行 + 资讯/更新 2026-12-13): in-scope follow-ups draft AND publish directly — no circling, no publish approval (LO, 2026-12-09). Only new categories / ambiguous cases wait for LO. Mod trailers/map spotlights get NO collection; 攻略-category items go to 「方舟生存飞升攻略」 season 9789933.
- Stale-news gate (2026-12-14): 资讯/预告/揭晓 items re-checked for timeliness at submit; if the event already happened, hold and report to LO. o52 龙之国度最终预告解析 (BV1V4C9ziEnb) and old q121 (BV1jZUjzEE5g) are only-self-visible, full deletion still needs LO's SMS verification — never re-publish either.
- Ruled DO NOT PUBLISH (never draft/queue/re-report): ImSammieeee mOdV2fHnUz4; Veno Ae1ZM4xVkUg, EDU53gsAS8w, h8C81Le64ow; TheOutcasts JWNCfHi8-OE, HZdV4V60aNA, zfcqKAIjj7w; Frodo n6awliXqixo. Cancelled/deleted, never re-dispatch: Survivetheark OSDfokjc-DA Dragontopia Launch Trailer.
- Publish window: submits only 08:00-24:00 Asia/Shanghai; flips allowed any hour once submitted in-window. Per-publish notification (title + BV link) immediately after flip verification, before starting the next item, never gated on subtitle rechecks. Subtitle gate: hold the flip until the zh track actually displays (LO, 2026-12-15).
- Pinned comments: mod/skin list and/or chapter timestamps (Chinese titles) when the source has them, combined into one pin; deleting any superseded old UP comment in the same operation.
- Subtitle content-rejection (solved 2026-12-17): attach code 0 never meant acceptance; triggers were English outro CTA lines. Prevention in skill: drop English CTA/member/Discord/comment-guidance and like/support/channel lines before attach; a code-0 track with 0 zh hits on 8+ spaced reads is presumed content-rejected — bisect, never re-attach unchanged.

## Scheduled jobs to recreate (all Asia/Shanghai, report to the production side chat)
- Production advance every 1 hour (since 2026-12-30) (one step per run per line; submits 08:00-24:00, >=65s apart, max 3 in flight per line; idle rounds: owed pin recheck first, else rolling pin recheck every 2h).
- Roster/new-release watch every 1 hour (all roster channels vs watermark; drafts/queue-appends only, never submits).
- 14:00 daily subtitle sweep (re-attach dropped tracks; a track that will not list is presumed content-rejected — bisect, do not re-attach unchanged).
