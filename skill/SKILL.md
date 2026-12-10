# YouTube to Bilibili Reposts

## Confirm the job

- Ask for the YouTube link when missing, and confirm draft test or real submission before upload.

- Draft only is the default, and never submit without the user saying to submit in that run.

- Before any irreversible submit, name the exact videos and count and get LO confirmation for that exact set.

- When a scope word could point at two sets or two counts, ask one clarifying question instead of assuming the wider set.

- State the evidence level for a claimed API cause up front and do not assert an undocumented parameter cause.

- If a fix is only a hypothesis, say so and test the alternatives in one run.

- When a step is blocked and a clear tested backup route exists, switch to it directly and continue, and do not ask permission to switch.

- Read the account in its Chinese interface, because the English interface can machine translate titles, tags and descriptions.

## Fetch and translate

- Download at the chosen resolution, and verify by resolution, duration and size.

- MULTI-TRACK AUDIO TRAP (hard rule, added 2026-12-08 after #48 shipped with the wrong voice and LO caught it): many source videos (all LolsAtLance items checked so far) carry ~20 YouTube auto-dub audio tracks per format family. NEVER fetch audio by a bare itag (140/251) on such a video — the URL resolves to a DUB track (the first-listed one), not the original: #48 (wqpP9qihSaE) shipped with the ARABIC dub and #40 (ZW16TeTl5HY) with the JAPANESE dub this way. Always select the format variant explicitly marked "original" / the source language (e.g. `251-20` "English (US) original (default)"), and verify the fetched audio before muxing by transcribing head/middle/tail samples and matching them against the original captions. If the yt-dlp format request errors with "Requested format is not available", that is the warning sign of a multi-track video — list the formats and pick the original-marked variant; never fall back to a bare itag URL.

- If a download is interrupted, resume it instead of starting again, then verify it. RESUME TRAP (added 2026-12-07, caught on #23): re-running `seg_dl_401.py` while a segment `.part` is mid-download does NOT resume it — `curl -o` truncates the `.part` and re-downloads that segment single-stream (~150KB/s). After a restart, fold any `.part` → `.bin` first, or finish the segment with a parallel sub-range fetch (`curl -C -` / range requests), never a bare re-run of the segment script. SIZE TRAP (added 2026-12-07, caught on #46): `parallel_fetch` preallocates the full file, so file size means nothing — a "complete-size" file at 25% done has no moov atom and empty frame probes. Judge completion ONLY by the state's done-count and by frame decodes at several timestamps; same for audio before muxing. AUDIO-TRACK TRAP (added 2026-12-08, caught by LO on #48 — the published copy carried a wrong-voice dub): many source videos carry ~21 YouTube auto-dub audio tracks per format family. A BARE itag URL (plain 140/251, or itag-0) can resolve to a DUB track, not the author's original voice. ALWAYS list audio formats first and download ONLY the variant explicitly marked "original" (e.g. 140-20 "English (US) original (default)"); before muxing, transcribe a sample of the fetched audio and confirm it is the author's real English narration matching the source captions. A failed first audio fetch must never silently fall back to an unmarked URL — re-list formats and pick the original variant explicitly.

- Before transcribing a video with no English captions, probe its audio at the head, middle and tail for speech, about one minute at each point.
- SRT ALIGNMENT CHECK (added 2026-12-08, caught on other-type #25 before it shipped wrong): translation can drift so the Chinese runs up to ~23 sentences ahead of the English (sentences merged while translating) and can duplicate blocks — coordinates then show minutes early. After building the bilingual SRT, verify the EN↔ZH alignment before attaching: sentence counts must match, and numbers / lat-long pairs must sit in the correct cue (spot-check the numbered items). Realign by number anchors if any drift is found; never attach a drifted SRT.

- When the probes find no speech, save the draft with no subtitles and annotate it as music only, and do not download a transcription model or run a full transcription.

- SUBTITLE CONTENT CHECK (LO, 2026-12-05): before attaching any SRT, READ its content. Music segments getting transcribed is fine — isolated "（音乐）" cues or sound markers inside a track with real narration are acceptable and do not block the item. What is forbidden is attaching a track with essentially NO real speech: all placeholders and music hallucinations (Willow's Santa's Workshop speed build eQs2EzWtRWA — pure music, hallucinated auto-captions, yet a full "（音乐）" track was attached; that is the failure). Judge by the subtitle's actual content, never by the mere existence of auto-captions; a no-real-speech verdict means the video ships with no subtitle track, and the item is stuck at the subtitle gate until the verdict is settled.

- When the probes find speech, transcribe it so the video still gets bilingual subtitles.

- Repair zero duration cues by redistributing time from nearby cues.

- Prefer soft subtitles, upload the Chinese SRT as a separate file, and convert Opus audio in MP4 to AAC.

## Check disk space and clean up after a draft verifies

- Before you download a video, check free space in the home directory and confirm it can hold the source download plus the Bilibili copy, and do not start the download when space is short.

- Run only one download process for a video at a time, and confirm no earlier download for the same file is still running before you start one.

- If two downloads collide and corrupt a file, delete the corrupt file and download it cleanly once.

- After a draft verifies, delete both local video copies, the source download and the Bilibili copy, and keep the SRT file, the cover, the config and the logs.

- Delete local copies only after the draft verifies, so a video with no draft keeps its local files.

## Draft box cap and interrupted uploads

- Bilibili stores at most 30 drafts in total. Count the drafts before you download or upload a new video, and do not start a new video when the draft box is already full.

- When the draft box is full, tell the user at once that production is paused until a draft is submitted or deleted, because how long an uploaded video is kept without a draft is uncertain.

- If draft add returns code 20100 with the draft count message, keep the local files and the saved upload details, and do not upload the video again. Create the draft later with tools/bili_draft_add_only.py using the saved config plus the biz_id and filename from the completed upload, once the user has freed a slot.

- DRAFT UPLOADS EXPIRE (verified 2026-12-04): the video file behind an unsubmitted draft dies within days — on 2026-12-04 all 16 drafts uploaded Nov 19–28 read validate: False (the youngest, uploaded Nov 28, was already dead at 6 days old) while same-day drafts validated fine. The draft shell (title/cover/cid) survives but cannot be submitted. Consequence: never stockpile drafts — produce in small batches and submit within a few days of drafting; re-validate any draft older than ~5 days before counting on it; a dead draft means a full re-download + re-upload, deleting the dead shell first to free its slot (with LO's OK).

- If an upload is interrupted, for example by a runtime restart, start a fresh detached upload instead of assuming the partial upload can resume, then verify the new upload before saving the draft.

- Do not report a new cover hosting route as working until its link still serves the image and still renders in the draft list after a soak of at least one hour. A link that works at swap time is not proof, because the dynamic draw link did exactly that and then died within about an hour.

- Bilibili article image hosting is PROVEN as of 2026-11-25: the test URL passed a 24-hour re-check (HTTP 200, exact 774,638 bytes, md5-identical) with draft 4161785's stored cover, title, tid and season unchanged, and all 19 remaining redrawn covers were then rolled out through the same route (POST /x/upload/web/image, bucket=article), each verified byte-identical on fetch and confirmed stored via draft/view with title/tid/season unchanged. Note: verifying the uploaded URLs with Python requests timed out on i0.hdslb.com in that run while curl fetched them fine — re-verify with curl if a requests fetch stalls, rather than treating the URL as dead.

## Package the copy

- Write the title as the house title plus theme plus build tutorial, with no author name or subtitle marker. Exception (LO, 2026-12-05): multi-part videos whose parts would otherwise carry identical titles get a （上）/（下）suffix to distinguish them (first applied to 洞穴地堡 Parts 1–2). When reconciling or auditing archives, never map by title alone — identical titles across parts will mislabel them; match on cid/duration instead (the 2026-12-05 reconcile initially swapped Cave Bunker Parts 1 and 2 this way).

- Write the description with the original YouTube link first and the fixed server promo after it, and use the fixed tag set plus at most one or two content words.

- Before you save a draft or submit, check the description again and confirm the YouTube link appears exactly once.

- MOD/SKIN PINNED COMMENT (LO, 2026-12-08): when the source video lists the mods or skins it uses (in its YouTube description or its own pinned comment), that list must travel with the repost as a PINNED COMMENT on the Bilibili archive: after the item is public, post the list as a comment under LO's account (names as in the original, with the original links — Steam Workshop etc. — kept), pin it （置顶）, and verify the pin is in effect (the comment shows as the pinned/top comment on the archive). Applies to every new publish AND as a one-time backfill over all already-published items (LO, 2026-12-08: "今后的都加，已发的也补上"). Items whose source lists no mods/skins get no comment. Do not invent entries — only what the source itself lists. SCRIPT WIRING (added 2026-12-08 after #48 shipped without it): this step must be IN the finish script itself, not a manual add-on — check the finish script contains the mod-comment step before running it; if it does not, add it or do the step manually right after the flip and say so in the report. TEMPLATE TRAP (same day, #47): a finish script copied from a previous item's template can carry a hardcoded stale draft_id/work-dir path — verify the draft path points at the CURRENT item before the first run.

- File the video in the build collection, and show the user the exact copy before upload.

## Submit, collect and attach subtitles

- Submit with POST member.bilibili.com/x/vu/web/add, because the old x/vupre/web/archive/add endpoint returns 404.

- Submitting does not consume the draft, so delete the draft only after the submitted archive verifies as private.

- Strip the leading source URL line from the payload description, because the submit endpoint prepends the source URL to the stored description.

- Include season membership at submit time, and if it was omitted add the video right after submit with POST member.bilibili.com/x2/creative/web/season/section/episodes/add using sectionId 5869634 and episodes carrying title, aid, cid, charging_pay 0, member_first 0 and limited_free false.

- Verify collection membership with a per-aid GET to x2/creative/web/season/aid, which returns season 5279352 for a member.

- Pause at least 60 seconds between submissions, because code 21070 means the submit rate limit was hit.

- A draft whose cover is still the raw YouTube thumbnail URL will be rejected at submit with code 21008 "封面必须由页面进行上传" (hit on the 2026-12-05 official mod-spotlight submit). Rehost every cover through the article-bucket route (x/upload/web/image, bucket=article) at DRAFT time, so drafts are born submit-ready — the daily watch's official drafts included.

- The proven batch pattern is private-first: submit with is_only_self 1, run the fix-ups (collection add, subtitle attach, description check) and verify them. Two tracks after verification (LO, 2026-12-04): (a) items whose flow is already proven (tutorials, and any category already run through once) are flipped to public directly as the flow's final step — "都搞好后就可以发布了", no per-batch approval; (b) anything not yet proven — first item of a category, a new author, an ambiguous classification, any improvised case — stays private and is flagged for LO's review, and flips only on his word. When in doubt, treat the case as unproven.

- PUBLISH-TIME WINDOW (LO, 2026-12-05; EXTENDED by LO on 2026-12-08: "时间推长，改成早8到晚12"): a video may only go PUBLIC between 08:00 and 24:00 Asia/Shanghai — never after midnight (nobody watches a midnight release). CRITICAL MECHANIC (verified 2026-12-05): Bilibili keeps the PRIVATE SUBMIT time as the video's 发布时间 (pubdate) even after a later flip to public — the 15 review videos were submitted privately 2026-11-28 and flipped 2026-12-03, and their pubdate still reads 11-28. So the window binds the SUBMIT as well: outside 08:00–24:00, DRAFTS ONLY — no submits at all, private included (a 03:19 private submit of 原木小屋 is what drew LO's objection). PUBDATE CORRECTION (verified 2026-12-07 on other-type #18/#19): pubdate is the moment the archive settles to -50 (passes review), NOT the submit time — #18 submitted 10:15, pubdate 10:47; #19 submitted 11:22, pubdate 11:44; both match their -50 transition within a minute. Consequence: the pubdate lands ~20–40 min after the submit, so do not submit in the last ~40 min of the window if the pubdate must stay inside it. Uploading, transcoding and drafting stay unrestricted; the SUBMIT must happen inside the window. FLIP CLARIFICATION (LO, 2026-12-06: "私密直接转就行了，发布才是决定时间"): flipping an already-submitted private archive to public does NOT change its pubdate — the submit stamp decides the 发布时间 — so a private archive that was submitted inside the window may be flipped directly at any hour; do not hold a finished private item hostage to the window just for the flip (first applied to #38 金色宝塔， submitted 2026-12-05 15:24, flipped 2026-12-06 02:47, pubdate reads 2026-12-05 15:45). EXCEPTION: official ARK channel videos (Survivetheark news/trailers) are exempt — foreign timezone, judge by the release's timeliness, not the clock. They also bypass BOTH queues entirely (LO, 2026-12-05): a time-sensitive official new release never waits behind the backlog — draft on detection, LO reviews the draft, and on his approval it publishes immediately, window and queue position notwithstanding. Once the backlog is cleared and production settles into new-release follow-up, revisit the window against actual view statistics; during the catch-up phase the window is fixed.

- SEQUENTIAL GATE (LO, 2026-12-04, hard rule): publishing runs strictly one item at a time, in order. An item is not done until EVERY step verifies — collection membership, subtitles attached AND listed, description clean, flip public verified. If any step of the current item is stuck, the line waits: never publish the next item past an unresolved failure, and never let a run's "ok" rest on a subset of steps (on 2026-12-04 a run flipped 14 items public while 11 subtitle attaches had failed with 79022 during the review window; the misses were only caught afterwards). Note the related timing trap: the subtitle attach endpoint returns 79022 "当前视频不存在" while a稿件 is still 审核中 (state -1) — treat a 79022 as a stuck gate, not a skip. STATE -50 IS ATTACHABLE (hard rule, corrected 2026-12-06): a privately submitted archive sits at state -50 and NEVER reaches state 0 before the flip — waiting for state 0 pre-flip is a futile loop that stalled queue #38 金色宝塔 for ~11 hours. Attach + flip at -50 is the proven route (verified 2026-12-05 on 洞穴地堡（下）, 原木小屋 and other-type #11–#13, and 2026-12-06 on #38: save code 0 at -50, zh track listed on spaced player/v2 reads by aid+cid). Only state -1 is the in-review trap; do not confuse the two. STATES -30 （审核中） AND -60 （转码中） ALSO REFUSE ATTACHES (verified 2026-12-06 on other-type #15, BV1HDCMzpEDt): a freshly submitted archive can sit at -30 → -60 while Bilibili transcodes/reviews, and the subtitle save returns 79022 in those states too — 10 spaced attempts over ~10 min all failed while the archive was still processing. Attachable states are -50 (private, pre-flip) and 0 (public); if a submit lands at -30/-60, wait for processing to settle (poll state every few minutes), then attach — do not treat repeated 79022 at -30/-60 as a hard failure, and do not flip-and-forget: the item is not done until the zh track attaches AND lists. Two more verified attach facts (2026-12-04 re-attach run, 11/11 succeeded post-approval): if the save returns 79014 "字幕时间点超过视频时间长度", the SRT's final cue overshoots the Bilibili duration — clamp only that cue's end to duration−0.05s in the payload (leave the local SRT untouched); and after a successful save the manual zh track can take up to ~4 minutes to appear in player/v2, with some reads showing only ai-zh or an empty list in between — wait and re-read before judging an attach failed. The listing flicker is heavy (audit 2026-12-05: 13 of 36 reads across 12 subtitled videos showed only ai-zh or empty), and one track that verified on attach day was found missing the next day (BV1n3kpzpE8S) — so a single post-attach verification is not durable proof: re-read subtitle tracks on a later pass (next production session) for recently published items. GATE RELAXATION (LO, 2026-12-07: "顺序闸门其实主要还是怕你着急出错，在保证不出问题的情况下你可以放宽"): the gate's purpose is error prevention, not idle waiting — pipeline overlap is allowed. The next item in a line may be prepped AND privately submitted while the current item's archive is still settling (-30/-60/-1), provided ALL of these hold: (1) every item still passes every one of its own gates, individually verified — no gate is ever skipped or assumed; (2) flips to public happen strictly in queue order — an item flips only after every earlier item in its line is fully public and verified AND its own gates are green; (3) at most 3 items per line in flight (submitted, awaiting settle) at once; (4) a stuck gate still halts all flips past it — never flip a later item over an unresolved earlier failure, and the stuck item gets reported at once; (5) shared-account hygiene is unchanged (≥65s between submits across lines, draft box well under 30). The moment anything looks off (a gate that won't verify, a state that won't settle, any account risk signal), revert that line to strict one-at-a-time until it is clean again. ORDER FLEXIBILITY (LO, 2026-12-07: "顺序不用卡的很死，两个视频时间差不太多的情况下可以不分先后顺序"): chronological order is the default, not a straitjacket — items whose ORIGINAL publication dates are close (working bound: within 7 days of each other) may swap publish/flip order when it keeps the line moving (e.g. the earlier item is a huge file still in transit while the later one is fully ready and verified). Items weeks or months apart keep strict order. This flexibility never overrides the two-track review rule (unproven items still wait for LO's review regardless of dates) and never skips any per-item gate. STATE-CHECK RULE (hard rule, added 2026-12-07 after a misreport): before claiming an item "hasn't been submitted/published yet", check the run's own records — `tools/finish_*.out` and `tools/finish_*_log.json` (which carry the BV, submit and flip results) and the live archive state — NOT just the work dir. A work dir's files stop changing once the draft is built (e.g. #42's dir last changed at draft time 11:42 while the item had already gone public at 11:52), so reading the work dir alone produces a false "not submitted" verdict. A status claim is only as good as the newest record checked. FLICKER RULE for music-only items (added 2026-12-07): a music-only item ships with NO manual subtitle track, and the player/v2 list can briefly show phantom foreign manual tracks (once seen: zh-CN + en-US carrying unrelated children's-story content — a Bilibili-side cross-read glitch, gone on the next 26 spaced reads, view list always empty). Never judge manual_subtitle_present from a single player/v2 read: require spaced reads — an appearance in at most 1 of several reads, with the x/web-interface/view subtitle list empty, counts as flicker, not a real track, and must not block the flip or the cleanup.

- Re-check the two-track classification immediately before each flip to public, not only at batch start.

- If a new rule from LO arrives while a batch is running, stop before the next flip, re-sort the remaining items under the new rule, and flag any already-flipped items to LO at once.

- Do not flip a first-of-category, new-author or ambiguous item on a batch-start decision made before the rule was set.

- Send LO a per-publish notification with the title and the link after each flip to public.

- Send the publish notification from the public state alone, and do not wait for subtitle verification to finish before you send it. HARD RULE (strengthened 2026-12-08 after the THIRD late/missed notification — #42, #44, #46/#47): the notification step runs IMMEDIATELY after flip verification and BEFORE any subtitle recheck begins; no finish script may condition, delay or gate the notification on subtitle-listing results, and a subtitle-list flicker or a stuck subtitle recheck must never swallow or postpone the notification. If a run ends without the notification sent, the run is INCOMPLETE — the missing notification is itself a failure to fix and report, not a silent skip. Subtitle rechecks are a separate follow-up that can run after the notification, and a stuck subtitle step is reported as a separate line alongside the publish notice, never instead of it.

- Treat subtitle listing as a separate follow up check after the notification, and recheck it on spaced reads because the player list can flicker.

- When subtitle verification stays stuck after a public flip, report the publish and the stuck subtitle step as two separate results in the same update.

- ANON-PAGE 412 IS NOT A FAILED FLIP (hard rule, added 2026-12-09 after q51): the anonymous www.bilibili.com video page returns HTTP 412 (risk page) from this VM, so the anon-page title check reads public_visible=False even when the flip succeeded (q49 and q51 both). A flip verify must NEVER fail on the anon-page check alone: when the anon page 412s, confirm publicity through the logged-in session view (GET x/web-interface/view with session cookies: code 0, pubdate present, title matches, zh track in the subtitle list) plus the archive list (state 0, is_only_self 0) and season check — those three together are the proof, and the notification goes out immediately on them. Finish scripts must implement this fallback instead of failing the flip step.

- After a production batch or line finishes, dispatch the next round for that line immediately without waiting for a user prompt, while respecting the sequential gate, the publish window, the draft cap and the two-track rule. If the next item is not ready or is blocked, report the stuck reason and the exact step that must clear before the line can advance.

- Archive edits use POST member.bilibili.com/x/vu/web/edit with the full mirrored payload, and the payload MUST include the videos array with each part's cid and upload filename or it returns code 21011 （分P不能为空）. Keep is_only_self and season_id in the edit payload and re-verify both after the edit (verified 2026-12-01 fixing queue #1's duplicated description link).

## Classify from content

- Judge a tutorial by whether it shows the building process step by step on camera, not by its title alone.

- Do not judge by caption speech alone, because a music only timelapse that builds on camera counts as a tutorial.

- Check description, chapters and captions together, then sample frames to confirm construction is shown.

- Treat a finished build tour with no construction shown as a showcase and skip it.

- Surface a doubtful video before you download it, and do not process backlog items the user will screen until they have screened them.

- There is NO map restriction on other-type follow-ups (LO dropped it on 2026-12-03: "不筛地图了"). Do not screen candidates by map, official or mod. (For reference only: Astraeos is an official paid DLC map and Pyranthos a region inside it; Bjarnheim is a mod map — neither fact filters anything now.)

- Present other-type candidates to LO for review first, and process only the items LO circles.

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

- Use the verified script route below for a draft, and ask the user to scan a fresh QR code when the script needs login.

- Do not reassure the user from the API tid alone, because the new editor uses a different taxonomy and can show vlog even when the API stores tid 65.

- Tell the user an API created draft will likely show vlog in the new editor until the new editor partition field is mapped, and ask the user to check the editor display.

- The single versus network game question is closed (LO, 2026-11-21): the new editor partition picker is a single level and offers only the game partition, so do not ask LO to choose again.

- The new editor stores its partition separately: LO manually set all 5 review drafts to the game partition in the editor, and draft view still shows only tid 65 with no trace of that change. To learn the editor partition field, observe one editor save in the browser on the first draft of a new batch, never by re-saving a finished review draft.

## Available connectors

- Use muse.connector_search to find other connectors and muse.skill_search to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with Custom Connectors and MCPs, or build a custom connector.

## Alternatives for better results

- Offer a short clip as a stand-in when the full video cannot be handed to the browser, and use it only to test the draft flow.

- Batch several videos in one posting session when the account posts in batches.

## Verified draft protocol

- Login uses the QR flow in tools/bili_login.py, with cookies in tools/bili_cookies.json.

- Upload must use web profile ugcfx/bup or the video never registers. Working script is tools/bili_ugcfx_draft.py.

- Draft save posts to the draft add endpoint with csrf in the query, not the body, with tid 65, season_id 5279352, cid equal to the preupload biz_id, and the author original thumbnail as cover.

- Verify with the draft list endpoint. A good draft has validate true.

- Draft add can ReadTimeout after a successful upload. Check draft list first, and if absent, retry draft add alone with the same biz_id and filename using tools/bili_draft_add_only.py.

- Cover swap on an existing draft: the member cover/up endpoint rejects plain-cookie script calls, and the cloud browser cannot do it either (file handoff to the editor cover control never registers). The dynamic draw upload route is DEAD for covers, twice confirmed: upload_bfs returns code 0 with an hdslb new_dyn URL that serves the image at first (on 2026-11-24 it fetched 200 with byte-identical content at swap time) but the object is transient — within about an hour it returns 404 NoSuchKey, leaving the draft with a broken cover (same outcome as 2026-11-21). Do not use it for draft covers, in either http or https form. The 专栏 upcover endpoint (x/article/creative/article/upcover) lands in the same new_dyn bucket and is equally transient. WORKING ROUTE (found 2026-11-24): POST https://api.bilibili.com/x/upload/web/image with multipart field "file" and form fields bucket=article + csrf (plain script cookies) returns data.location, a true bfs/article URL — the bucket that hosts published article images. The test URL survived an 80-minute soak with byte-identical content (both new_dyn candidates died inside that window), and draft 4161785 was swapped to it via draft/update with title/tid/season verified unchanged. A 24-hour re-check is scheduled (cron cover-article-url-24h-check, 2026-11-25 evening) before the remaining 19 covers roll out through the same route; treat the route as proven only after that check passes and LO sees the thumbnail render in his draft list. Fallback remains the user swapping in their own browser editor. Full redraw method is in the Covers section below.

- Transcription uses faster-whisper, venv tools/whisper_venv, model tools/models/faster-whisper-small, and helper transcribe_chunks.py.

- TRANSCRIPTION MODEL CHECK (2026-12-05): tools/models/faster-whisper-small/model.bin was missing — only config/tokenizer files were present, the weights download had never completed — so transcription silently failed until the weights were fetched. Verify model.bin exists (about 483 MB) before relying on transcription; if absent, download it from HuggingFace Systran/faster-whisper-small (curl works when the hub client stalls). Also: faster-whisper 1.2.1's file-path decode fails against the installed PyAV (decode_audio passes an unsupported metadata_errors kwarg) — decode the audio to PCM with ffmpeg first and pass a numpy array to transcribe, not a file path.

## Subtitles on drafts (verified 2026-11-20)

- draft/add does NOT carry subtitles: the payload subtitle field is only open and lan config. The bilingual SRT must be attached as a separate step, or the draft has no subtitles.

- The CC subtitle API returns -400 for unsubmitted drafts. It needs a real archive aid/bvid, so it only works after submission.

- The editor route does NOT persist subtitles on a draft (verified 2026-11-20 by Muse, and LO tested it himself on 2026-11-21 and confirmed). In the draft edit page the upload confirms and shows uploaded Chinese subtitles in-session, but after saving the draft and reopening it the subtitle is gone. Subtitles can only be attached durably at submit time (upload in the same editor session, then submit) or after submission via the dm/subtitle draft/save API with the real bvid/aid/cid. Tell LO the review drafts carry no subtitles and that subtitles are handled at or after submission.

- Attach subtitles after submission with POST api.bilibili.com/x/v2/dm/subtitle/draft/save using the full payload shape from the difyz9 Go SDK, and include bvid in the form.

- Put location 2 on each BCC item, not sid, and use lan zh, which the server accepts and normalizes to zh-Hans.

- Verify the track with x/player/v2, because x/v2/dm/subtitle/draft/list does not return it. On a self-only archive the player/v2 subtitle list flickers between reads (observed 2026-12-03 on queue #9: consecutive reads alternated between only ai-zh and the attached zh track), so re-read at least twice before concluding a track is missing; if it stays absent, re-attach with tools/fix_subtitle.py and verify again after a short wait.

- Attach subtitles only after the archive has passed review and is visible, because attaching while under review returns video does not exist.

- When an attach fails with video does not exist during review, keep the SRT file, test one attach after review passes, then attach the rest and verify each with x/player/v2.

- Working script is tools/fix_subtitle.py.

- SUBTITLE TRACK DELETE (verified 2026-12-05, used to remove the junk track from 圣诞工坊 BV1g6kbzoE9v): POST https://api.bilibili.com/x/v2/dm/subtitle/del with {subtitle_id, oid: <cid>, csrf}; take subtitle_id from the x/web-interface/view subtitle list (the lan "zh", type 0 entry). Returns code 0; verify with spaced player/v2 reads. The draft/delete variants are 404 — do not waste time on them.

- #12 万圣节基地 (WPBJocFTGSA, Chasun_) is a NO-SUBTITLE video (content verdict 2026-12-05): its 235 caption cues are the background song's lyrics, zero build narration. Its SRTs are void; it ships as a music-only tutorial. By contrast #28 姜饼小屋 (_JyPgAUN97I, Willow) DOES have real intermittent narration despite ~39% placeholder cues — it gets a subtitle track.

- The editor rejects any single cue whose total text is too long. For bilingual cues keep the combined length at or under 90 characters: run tools/fix_subtitle_lengths.py (CAP=90) to split long cues by time into full_bilingual_bili.srt, and upload that file instead of the raw full_bilingual.srt. CLI SHAPE (hard rule, added 2026-12-07 after a caught mistake): `fix_subtitle_lengths.py <src_srt> <dst_srt>` — CAP=90 is hardcoded inside the script, never pass a number as the second argument (passing `90` writes a file literally named `90` instead of the SRT).

## Covers: redraw English text into Chinese

- Get the original: download the maxresdefault thumbnail for the video id to the covers folder and view it first; note every text element, its position, colours and lettering style.

- Choose the Chinese text: translate directly where a direct translation fits and keep it as short as the original; use the established Chinese name for a creature or proper noun instead of a literal coinage; mirror the original word split when different words carry different colours, so the colour blocks survive.

- Redraw with media.generate_image: pass the original file as the canvas and instruct it to replace the exact English text with the exact Chinese text in the same lettering style, colours, size and position, with everything else in the image exactly unchanged. Save the result as a zh_ file in the covers folder.

- If the redraw tool refuses the request, rephrase the prompt once in plainer wording and retry it, because a rephrased retry succeeded after two refusals on one draft.

- If the retry also refuses, try the crop-and-transplant fallback (proven 2026-11-26 on the last two refused covers): crop only the text region and send the crop alone to the tool — content elsewhere in the image (e.g. classical statues) can be the refusal trigger and stays out of the crop — then transplant only the changed letter pixels back onto the pristine original with a difference mask (keep edited pixels only where they differ significantly, feather the edge). On smooth backgrounds (sky) a strict difference mask can leave contour seams; then use low-frequency colour correction against the original background plus a feathered whole-region transplant instead. A fully local fallback also works when no image tool is available (proven 2026-12-10 on the Cliffans cover, whose redraw tool refused twice): deviation-mask diffusion inpainting removes the English lines — mask pixels that deviate from a heavily blurred background, because the letters' dark outlines leave ghosts under a brightness threshold alone — then typeset the Chinese in Noto Serif CJK SC Bold (index 2), right-aligned to the original text edges; script tools/cover_fix_cliffans.py, output covers/zh_<youtube_id>.jpg. If every method fails, leave the draft on the author original thumbnail, tell the user openly that the redraw is missing, and continue with the next queue item instead of blocking the draft.

- Verify the redraw yourself before presenting it: every Chinese character correct and complete, lettering style and colours matching, and the building, characters and logos not drifted. Watch for artifacts where the original had punctuation. An apostrophe once survived as a stray dash. Name any flaw you find when you present the image.

- Deliver a redrawn cover by handing the user the zh_ files, batched, each labelled with the draft it belongs to; the user swaps them in their own editor (cover settings, upload cover, crop full frame, confirm, save draft), about half a minute each. Drafts are created with the author original cover, and the redraw swap never blocks draft review.

- Verify any cover change the way the user sees it: the draft list thumbnail must actually render the new image. draft/view returning the expected cover field is not enough. A stored URL can still be a broken image, which is exactly how the new_dyn failure hid until the user saw his draft list. Confirm title, tid and season_id are unchanged after a cover-only update.

## Daily new-release watch

- yt-dlp flat-playlist entries carry no timestamp or upload_date — fetch the newest entries' upload_date per video (single-video -J) or read it from the title; never treat a flat list as dated.
- The watermark lives in goals/ark-build-tutorial-repost-backlog/hidden_files/watch_watermark.json; update it only after the day's finds are fully handled (draft verified, or reported).
- New-release follow-up items already inside the agreed scope go straight to draft AND straight to publish, no circling and no publish approval (LO, 2026-12-09: 「这些还需要我确定？不是本来就在内吗」 then 「这些为什么还要再让我定发不发？」): official Survivetheark releases, Jukari101 map/mod trailers, and BEYPlaysGames new-release-follow-up types — all draft directly (no collection, direct descriptive title), the draft is reported to LO as a notification only, and the item publishes directly once the full flow verifies, with the usual per-publish notification (title + BV link). BEY backlog-type uploads still append to the master list at their chronological position and join the queue. Only genuinely new authors, new categories, or ambiguous cases wait for LO.

## Standing rules from LO

- Sources are multiple authors, not only Etholdir. Post only ARK Survival Ascended videos.

- The main queue stays tutorial only: for building content in the main queue, post only tutorials judged by the build process shown on camera.

- Other-type follow-ups are allowed only in the categories LO reopened on 2026-12-03: base-location roundups, build competitions and challenges, and inspiration references, plus official news and trailers for new releases only.

- Every other-type BACKLOG candidate goes to LO for review before any processing, and only items LO circles are processed. New-release follow-up items already in the agreed scope are NOT backlog candidates — they draft directly (LO, 2026-12-09).

- Official news and trailers follow new releases only, and old ones are not backfilled. The new-release clock starts 2026-12-03 (LO): only releases from that date onward are followed; anything released earlier — including the official trailers the 2026-11-20 scan found — is out, no exceptions.

- Map spotlights and mod-map/mod trailers are also new-release follow-up only (LO, 2026-12-03), with the same 2026-12-03 start date: wait for new ones and follow those; do not backfill old ones.

- The from-today rule applies ONLY to those two new-release categories. The 39-item follow-up pool （建家点推荐、建造比赛、灵感参考） and the main tutorial queue are backlog work and are unaffected by it.

- The remaining other-type sub-types stay parked unless LO names them: tips and finished-build showcases.

- Follow-up categories have no map restriction at all (LO dropped the official-map rule on 2026-12-03).

- BEYPlaysGames: all of his video types may be considered for the candidate pool; his new-release follow-up types draft directly without circling and publish directly once the full flow verifies, no publish approval (LO, 2026-12-09), while backlog-type candidates still go through the review-first flow. BEY-specific rulings (LO, 2026-12-03/04): survival-gameplay videos are out (entertainment stays); his map spotlights, single-creature/TLC spotlights, mod roundups, rankings/misc and guides/tips are ALL new-release follow-up only (the "等" in his ruling sweeps every remaining type in) — none of their backlog items are processed; his news/updates, loot-farming and creature-roundup backlog items count only from 2026-11 onward. Only 7 BEY items remain in the backlog master list: creature roundups 3, news/updates 3, entertainment 1 (plus his 3 base-location roundups counted under 建家点推荐）.

- Ralkius build-template contest entries are not wanted (LO, 2026-12-03); keep that series out of every pool.

- Other-type publishing order: publish in the master list's chronological order — original publication date, oldest first, across all categories and authors (BEY's items sit inside the same list at their date positions, never as a separate batch). The master list itself does not need to be sent to LO. QUEUE SPLIT (LO, 2026-12-05, supersedes the 2026-12-04 interleave rule): tutorials and other-type videos NO LONGER interleave — the tutorial queue (170) and the other-type queue (the 51-item master list) are two separate queues, each advancing in its own chronological order. Production lines are scoped to one queue; do not pull items from the other queue into a line's run.

- Other-type videos (roundups, challenges, inspiration, extras) do NOT use the tutorial title format or the build-tutorial collection (LO, 2026-12-03): title them in the direct descriptive style of LO's historical other-type posts, and file each category in its OWN collection — never one catch-all collection. Collection names (LO, 2026-12-03): base-location roundups → 「方舟生存飞升建家点推荐」 (use 推荐， not 盘点）; build competitions/challenges → 「方舟生存飞升建造比赛」 (use 建造比赛， not 挑战赛）; inspiration references → 「方舟生存飞升建造灵感」; the 4 番外 extras → 「方舟生存飞升建造番外」; BEY-style fun/listicle videos → 「方舟生存飞升趣味视频」 (LO, 2026-12-07 — the label 娱乐 is dropped; season_id 9747550, default section 10938685; created via POST /x2/creative/web/season/add, which requires a BFS cover URL in the form or it returns -400). Official news and map spotlights get no collection for now (low volume, post them standalone).

- The inspiration-reference vs showcase line (LO, 2026-12-03): a video touring MULTIPLE finished builds counts as an inspiration reference and may enter the follow-up pool; a video showcasing a SINGLE finished build is a showcase and stays out.

- New authors found by monitoring are reported to LO first and added to the roster only on his nod (LO, 2026-12-03); never expand the author roster on your own.

- Official new releases (news, trailers, map spotlights) are time-sensitive: skip the candidate-review step and make the draft directly; LO reviews the draft instead (LO, 2026-12-03).

- Other-type videos use the same production standard as tutorials: bilingual soft subtitles when there is speech, and Chinese redraws for English-text thumbnails (LO, 2026-12-03).

- Present candidate lists and map names to LO in Chinese map names （星耀 Astraeos, 创世纪 Genesis, 灭绝 Extinction, 畸变 Aberration, 焦土 Scorched Earth, 孤岛 The Island, 仙境 Ragnarok, 瓦尔盖罗 Valguero, 水晶岛 Crystal Isles, 迷失岛 Lost Island, 维京湾 Fjordur, 失落殖民地 Lost Colony, 中心岛 The Center), not English ones.

- When an author posts a long Build Tutorial and a short I Built cut of one build, keep only the tutorial version.

- In the main tutorial queue, series episodes, co-builds, build events and versus videos are never wanted.

- Build competition and challenge videos enter only the separate other-type review pool, and are processed only when LO circles them.

- Off-format items go in a separate extra category, not the main queue.

- Publish the backlog in the original videos chronological order, oldest first.

- Resolution is always the highest available. If it exceeds the upload size limit, step down with 1080p as the floor. If 1080p still exceeds the limit, split the video into parts.

- Covers use the author original YouTube thumbnail. Only when it is unsuitable, extract a frame instead.

- If the original thumbnail carries English text, redraw it into Chinese (LO asked 2026-11-21 and approved the results the same day): translate directly where a direct translation fits, keep the original lettering style, colours and layout, and leave official game logos and other artwork untouched. A logo is art, not text. Text-free thumbnails stay as they are. Redrawn covers live in the covers folder. The full redraw method is in the Covers section (LO asked on 2026-11-22 for one single repost skill, so the short-lived separate cover skill was merged in here).

- Partition (closed 2026-11-21): the editor offers only the game partition; the API payload keeps tid 65. Re-verify tid and season_id on every draft via draft view, together with the editor display.

- Videos without English captions are probed for speech first, and only transcribed with Whisper when speech is found.

- Every draft must be in the build collection, with season_id 5279352 in the payload, verified via draft view.

- Build category videos get no Chinese dubbing. Subtitles are bilingual soft subtitles, never burned in, with one bilingual SRT per video, Chinese line first and English line second.
