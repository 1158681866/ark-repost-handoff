# YouTube to Bilibili Reposts

## Confirm the job

- Ask for the YouTube link when missing, and confirm draft test or real submission before upload.

- Outside the standing production flow, draft only is the default: never submit without LO saying to submit in that run, and before any such submit name the exact videos and count and get his confirmation for that exact set. Inside the standing flow, proven categories submit and flip directly once every gate verifies, as the submit and scope sections state.

- When a scope word could point at two sets or two counts, ask one clarifying question instead of assuming the wider set.

- State the evidence level for a claimed API cause up front and do not assert an undocumented parameter cause.

- If a fix is only a hypothesis, say so and test the alternatives in one run.

- When a step is blocked and a clear tested backup route exists, switch to it directly and continue, and do not ask permission to switch.

- Read the account in its Chinese interface, because the English interface can machine translate titles, tags and descriptions.

## Fetch and translate

- Download at the chosen resolution. Container duration and file size are not completeness proof (audio can carry both past a corrupt video stream, q121): before draft upload, assert head/middle/tail frames decode and the muxed video pts_max reaches the source end, per the STREAM-DURATION GATE in `submit-and-finish.md`.

- MULTI-TRACK AUDIO TRAP (hard rule, 2026-12-08 after #48 shipped with the wrong voice): many sources (all LolsAtLance items checked) carry ~20 YouTube auto-dub audio tracks per format family. NEVER fetch audio by a bare itag (140/251) on such a video, because the URL resolves to a DUB track, not the original (#48 Arabic, #40 Japanese). Select the variant explicitly marked "original" / the source language (e.g. `251-20` "English (US) original (default)"), and verify the fetched audio by transcribing head/middle/tail samples against the original captions before muxing. A "Requested format is not available" error is the multi-track warning sign: list formats and pick the original-marked variant, never fall back to a bare itag URL.

- If a download is interrupted, resume it instead of starting again, then verify it. RESUME TRAP (added 2026-12-07, caught on #23): re-running `seg_dl_401.py` while a segment `.part` is mid-download does NOT resume it — `curl -o` truncates the `.part` and re-downloads that segment single-stream (~150KB/s). After a restart, fold any `.part` → `.bin` first, or finish the segment with a parallel sub-range fetch (`curl -C -` / range requests), never a bare re-run of the segment script. SIZE TRAP (added 2026-12-07, caught on #46): `parallel_fetch` preallocates the full file, so file size means nothing — a "complete-size" file at 25% done has no moov atom and empty frame probes. Judge completion ONLY by the state's done-count and by frame decodes at several timestamps; same for audio before muxing.

- RANGE-SIZE CAP vs DEAD URL (hard rule, 2026-12-22/23): when segment downloads return SHORT got=0 / 403 across every segment at once, probe the same URL with 100 KB / 1 MB / 2 MB ranges before retrying, because the two causes need opposite fixes. If small ranges serve but larger ones 403, that format URL caps a single range at about 1 MB (q145 audio: 0-999999 served, 2 MB and 6.3 MB returned 403/0 bytes, while its video served 74 MB ranges): cut segments to sit under the cap (q145: 64 x ~795 KB; q159 audio likewise 768 KB) and relaunch, never re-running the same segment size against the cap. If even the 100 KB probe 403s or returns 0 bytes, the URL itself is dead or expired, not capped: re-extract a fresh format URL and fetch with a fresh URL per chunk or batch instead of shrinking segments or retrying the dead URL (q152 first audio URL all-zero until replaced; q156 video large segments all 403 until 256 segments each took a fresh link; fast-track UmdJDdPQLo4 original URL redirect-403 until per-chunk fresh URLs moved it 123 to 327/387).

- ASSEMBLY-TIMEOUT TRAP (hard rule, 2026-12-24, q167 Z2JW-6_dJ9Q): a bounded download slice can time out DURING chunk assembly, after all chunks downloaded, leaving a partial output file (652/1112 chunks written, parts 652-1111 still on disk) that the chunk script's "output exists and >1MB = downloaded" check would accept as complete on re-run. Never re-run the chunk script against a partial assembled file. Resume assembly: assert the partial size is an exact chunk multiple, append remaining parts in index order asserting each part's size, delete each part as written, assert the final size equals the format total exactly before muxing. Size the slice so assembly (several minutes for multi-GB) fits, or checkpoint before it starts.

- Before transcribing a video with no English captions, probe its audio at the head, middle and tail for speech, about one minute at each point.

- SRT ALIGNMENT CHECK (added 2026-12-08, caught on other-type #25 before it shipped wrong): translation can drift so the Chinese runs up to ~23 sentences ahead of the English (sentences merged while translating) and can duplicate blocks — coordinates then show minutes early. After building the bilingual SRT, verify the EN↔ZH alignment before attaching: sentence counts must match, and numbers / lat-long pairs must sit in the correct cue (spot-check the numbered items). Realign by number anchors if any drift is found; never attach a drifted SRT.

- When the probes find no speech, save the draft with no subtitles and annotate it as music only, and do not download a transcription model or run a full transcription.

- SUBTITLE CONTENT CHECK (LO, 2026-12-05): before attaching any SRT, READ its content. Isolated "（音乐）" cues or sound markers inside a track with real narration are fine. Forbidden is a track with essentially NO real speech, all placeholders and music hallucinations (Willow eQs2EzWtRWA, pure music with a full "（音乐）" track attached). Judge by actual content, never by the mere existence of auto-captions; a no-real-speech verdict ships with no subtitle track, and the item is stuck at the subtitle gate until the verdict is settled.

- When the probes find speech, transcribe it so the video still gets bilingual subtitles.

- Repair zero duration cues by redistributing time from nearby cues.

- Prefer soft subtitles, upload the Chinese SRT as a separate file, and convert Opus audio in MP4 to AAC.

## Check disk space and clean up after a draft verifies

- Before you download a video, check free space in the home directory and confirm it can hold the source download plus the Bilibili copy, and do not start the download when space is short.

- Run only one download process for a video at a time, and confirm no earlier download for the same file is still running before you start one.

- If two downloads collide and corrupt a file, delete the corrupt file and download it cleanly once.

- After a draft verifies, delete both local video copies, the source download and the Bilibili copy, and keep the SRT file, the cover, the config and the logs. A video with no verified draft keeps its local files.

## Draft box cap and interrupted uploads

- Bilibili stores at most 30 drafts in total. Count the drafts before you download or upload a new video, and do not start a new video when the draft box is already full.

- When the draft box is full, tell the user at once that production is paused until a draft is submitted or deleted, because how long an uploaded video is kept without a draft is uncertain.

- If draft add returns code 20100 with the draft count message, keep the local files and the saved upload details, and do not upload the video again. Create the draft later with tools/bili_draft_add_only.py using the saved config plus the biz_id and filename from the completed upload, once the user has freed a slot.

- DRAFT UPLOADS EXPIRE (verified 2026-12-04): the video behind an unsubmitted draft dies within days (all 16 drafts uploaded Nov 19-28 read validate: False on Dec 4, the youngest already dead at 6 days; same-day drafts fine). The shell (title/cover/cid) survives but cannot be submitted. Never stockpile drafts: small batches, submit within a few days, re-validate any draft older than ~5 days before counting on it; a dead draft means full re-download and re-upload, deleting the dead shell first to free its slot (with LO's OK).

- If an upload is interrupted, for example by a runtime restart, resume it from the persisted per-chunk state and checkpointed biz_id and filename after a draft-list check. Start a fresh upload only when no resumable state survives, and verify before saving the draft.

- DOWNLOAD CONCURRENCY / HANG GUARD (hard rule, 2026-12-12 after q63 KISJkMy2sXY stalled ~8 hours): cap concurrent curl streams at 8 per line and give every curl `--connect-timeout 30 --speed-time 90 --speed-limit 1024`, so a dead stream fails in ~90s instead of hanging (q63's 64-way launch left dozens of streams hung until a supervisor run killed the tree and relaunched batched 8 at a time). A prep process whose log/files have not moved in >30 min is dead, not working: kill it, fold partials, relaunch resumable, never leave it "in progress" across runs.

- UPLOAD CHUNK CONCURRENCY (hard rule, 2026-12-11 after #60/#34 stalled ~5 hours): draft chunk uploads at concurrency 16 per line drew repeated HTTP 500s and kept dying mid-upload; 6 in flight per line (12 total) ended the 500s and both uploads finished in one pass. Cap every upload script at 6 per line; if chunk 500s recur, lower further before retrying. Resumable uploads persist per-chunk done state (upload_done.txt / upload_state.json) so a restart resumes instead of restarting from zero.

- Do not report a new cover hosting route as working until its link still serves and renders in the draft list after a soak of at least one hour (the dynamic draw link died within about an hour). Bilibili article image hosting is PROVEN (2026-11-25, 24-hour re-check byte-identical; route in `draft-protocol-and-subtitles.md`); if a Python requests verify stalls on i0.hdslb.com, re-verify with curl before calling the URL dead.

## Package the copy

- Write the title as the house title plus theme plus build tutorial, with no author name or subtitle marker. Exception (LO, 2026-12-05): multi-part videos whose parts would otherwise carry identical titles get a （上）/（下）suffix (first applied to 洞穴地堡 Parts 1-2). When reconciling archives, never map by title alone; match on cid/duration instead (the 2026-12-05 reconcile swapped Cave Bunker Parts 1 and 2 by title).

- Write the description with the original YouTube link first and the fixed server promo after it, and use the fixed tag set plus at most one or two content words.

- Before you save a draft or submit, check the description again and confirm the YouTube link appears exactly once.

- Pinned comments: when the source lists mods or skins, or has chapters, the finish step posts one combined pinned comment and deletes any superseded UP comment in the same operation. Before reposting a supposedly missing comment segment, confirm its absence on spaced re-reads, because the comment list flickers. Open `pinned-comments.md` with `muse.read` for the format, flicker and cleanup rules.

- File the video in its category collection (build collection for tutorials; each other-type category has its own, in the scope detail). Outside the standing production flow, show LO the exact copy before upload.

## Submit and finish

- Open `submit-and-finish.md` with `muse.read` before any submit, subtitle attach, flip or finish script: it holds the endpoints, publish window, sequential gate, state rules, notification rule and run-budget checkpoint.

- In short: private-first submit inside 08:00-24:00 Asia/Shanghai, attach subtitles at state -50, verify every gate, flip proven categories directly, notify LO immediately on the verified flip, and checkpoint long work for the next run instead of timing out.

- RUN-BUDGET CLOCK (hard rule, 2026-12-15, after runs kept timing out at the 3600s budget): record the run start, check elapsed time before any new long operation, start none after about 30 minutes, and close cleanly by about 45 minutes with checkpoint and summary, even mid-item. Finish/verify scripts carry their own bounded wait (about 10 minutes for settle, subtitle or comment listing) and exit resumable, never an open-ended loop. One step per line per run; a run that flips an item ends after that item's notification and checkpoint (a 2026-12-15 run that kept working after two flips swallowed both notifications). Prep is a resumable script file (prep_<youtube_id>.py, own log and checkpoint) run in the FOREGROUND for one bounded slice, never a spawned subagent or detached-and-ended, because detached processes die soon after the run ends and at VM restarts; check the clock before each stage and stop resumable by about 45 minutes even mid-transfer. Wrap every prep/download invocation in an external deadline computed from the run start (for example `timeout --signal=TERM <seconds-to-slice-end> python3 prep_<youtube_id>.py`), never a bare invocation, because the script chains stages internally and supervisor clock checks never fire while it runs (q167/q168 timed out at 3600s on 2026-12-24/25 this way); the deadline exit is the normal resumable slice end, and no prep/upload child may be left running after it. Evidence, checkpoint fields and resume rules are in `submit-and-finish.md`.

## Classify from content

- Judge a tutorial by whether it shows the building process step by step on camera, not by its title alone.

- Do not judge by caption speech alone, because a music only timelapse that builds on camera counts as a tutorial.

- Check description, chapters and captions together, then sample frames to confirm construction is shown.

- Treat a finished build tour with no construction shown as a showcase and skip it.

- Surface a doubtful video before you download it, and do not process backlog items the user will screen until they have screened them.

- There is NO map restriction on other-type follow-ups (LO dropped it on 2026-12-03: "不筛地图了"). Do not screen candidates by map, official or mod. (For reference only: Astraeos is an official paid DLC map and Pyranthos a region inside it; Bjarnheim is a mod map — neither fact filters anything now.)

- Present other-type backlog candidates to LO for review first, and process only the items LO circles. In-scope new-release follow-ups are not backlog candidates and draft directly.

## Paired versions and queue deletions

- Before you download or draft a candidate, search the same author for another version of the same build, and keep only the long tutorial version when a short I Built cut exists.

- When you propose deleting queue items, hand the user the link for every item with the proposal, so each one can be checked before anything is deleted.

- Do not delete first and send links after deletion.

- When a video page fetch is blocked, say the content is unverified and do not claim you verified it.

## Draft and submitted state

- Before you report a video is gone or deleted, check the draft list and the submitted state separately.

- Deleting a draft does not delete a submitted video.

- When you report a video state, name which state you checked.

## Upload and save a draft

- Do not hand a large video file to the cloud browser, because it is blocked from local files.

- Use the verified script route in `draft-protocol-and-subtitles.md` for a draft, and ask the user to scan a fresh QR code when the script needs login.

- Do not reassure the user from the API tid alone, because the new editor uses a different taxonomy and can show vlog even when the API stores tid 65.

- Tell the user an API created draft will likely show vlog in the new editor until the new editor partition field is mapped, and ask the user to check the editor display.

- The single versus network game question is closed (LO, 2026-11-21): the new editor partition picker is a single level and offers only the game partition, so do not ask LO to choose again.

- The new editor stores its partition separately: LO manually set all 5 review drafts to the game partition in the editor, and draft view still shows only tid 65 with no trace of that change. To learn the editor partition field, observe one editor save in the browser on the first draft of a new batch, never by re-saving a finished review draft.

## Scope, watch and standing rules

- Open `scope-and-standing-rules.md` with `muse.read` before classifying, circling, dispatching or publishing any other-type, new-release, new-author or BEY item: it holds the daily watch, fast track, category scope, collections, proven categories and LO's standing rules.

- Open `draft-protocol-and-subtitles.md` with `muse.read` before building a draft or attaching subtitles, `covers.md` before any cover redraw or swap, and `pinned-comments.md` before the finish step of any publish.

## Report counts

- When you report how many published in a day or batch, list the items per line first, count each list, and check the parts sum to the total before sending. Keep tutorials, other-type and fast-track counts separate with their counting basis, and never state a subtotal the list under it contradicts (2026-12-14: other-type 4 stated, 6 listed). Build the list from the live archive list reconciled against notifications actually sent, not run logs alone, as `submit-and-finish.md` states. Re-present items awaiting LO's decision with link and choice in that message, as `scope-and-standing-rules.md` states.

- HARD ARITHMETIC CHECK for any "今天已公开 N 条" line, including inside a per-publish notice (failed twice on 2026-12-19, 8 then 10 stated for real totals 9 then 11): tutorials today = current published q minus the last q published before today; day total = that plus the named non-tutorial items published today. Write both subtractions out and check them before sending; if the start-of-day baseline cannot be verified from sent notifications or the live list, omit the day total rather than estimating it.

## Available connectors

- Use muse.connector_search to find other connectors and muse.skill_search to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with Custom Connectors and MCPs, or build a custom connector.

## Alternatives for better results

- Use the script route, not the browser, for large files; a short clip through the browser only tests the draft flow.

- Pipeline overlap (at most 3 per line in flight) speeds a line without skipping gates or flipping out of order.

## Detail files

- `submit-and-finish.md` in this skill folder: submit, collection, subtitle-attach, flip, notification, gate, window and checkpoint rules. Open it with `muse.read` before any submit or finish step.

- `scope-and-standing-rules.md` in this skill folder: daily new-release watch, new-DLC fast track, category scope, collections, proven categories, new-author bar and LO's standing rules. Open it with `muse.read` before classifying or dispatching other-type, new-release, new-author or BEY work.

- `draft-protocol-and-subtitles.md` in this skill folder: verified draft protocol, cover-hosting route, transcription setup and subtitle attach and verify mechanics. Open it with `muse.read` before building a draft or attaching subtitles.

- `covers.md` in this skill folder: Chinese cover redraw method, refusal fallbacks, published-archive cover swap and cover verification. Open it with `muse.read` before any cover work.

- `pinned-comments.md` in this skill folder: mod/skin and chapter-timestamp pinned comment format, wiring and superseded-comment cleanup. Open it with `muse.read` before the finish step of any publish.
