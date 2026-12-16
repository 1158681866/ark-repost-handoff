# Draft protocol and subtitles

## Verified draft protocol

- Login uses the QR flow in tools/bili_login.py, with cookies in tools/bili_cookies.json.

- PREP MUST SAVE draft_id.txt (hard rule, added 2026-12-11 after the o31 finish script crashed on a missing file): every draft-prep run writes the verified draft id into work/<yt_id>/draft_id.txt, because the finish scripts read DID from that file. A prep result JSON alone is not enough.

- Upload must use web profile ugcfx/bup or the video never registers. Working script is tools/bili_ugcfx_draft.py.

- Draft save posts to the draft add endpoint with csrf in the query, not the body, with tid 65, season_id 5279352, cid equal to the preupload biz_id, and the cover rehosted through the article-bucket route (the author original thumbnail, or its Chinese redraw, uploaded that way — never the raw YouTube thumbnail URL).

- Verify with the draft list endpoint. A good draft has validate true.

- Draft add can ReadTimeout after a successful upload. Check draft list first, and if absent, retry draft add alone with the same biz_id and filename using tools/bili_draft_add_only.py.

- Cover swap on an existing draft: the member cover/up endpoint rejects plain-cookie script calls, and the cloud browser cannot do it either (file handoff to the editor cover control never registers). The dynamic draw upload route is DEAD for covers, twice confirmed: upload_bfs returns code 0 with an hdslb new_dyn URL that serves the image at first (on 2026-11-24 it fetched 200 with byte-identical content at swap time) but the object is transient — within about an hour it returns 404 NoSuchKey, leaving the draft with a broken cover (same outcome as 2026-11-21). Do not use it for draft covers, in either http or https form. The 专栏 upcover endpoint (x/article/creative/article/upcover) lands in the same new_dyn bucket and is equally transient. WORKING ROUTE (found 2026-11-24): POST https://api.bilibili.com/x/upload/web/image with multipart field "file" and form fields bucket=article + csrf (plain script cookies) returns data.location, a true bfs/article URL — the bucket that hosts published article images. The test URL survived an 80-minute soak with byte-identical content (both new_dyn candidates died inside that window), and draft 4161785 was swapped to it via draft/update with title/tid/season verified unchanged. The route is proven (24-hour re-check passed 2026-11-25; see the draft-box section). Fallback remains the user swapping in their own browser editor.

- Transcription uses faster-whisper, venv tools/whisper_venv, model tools/models/faster-whisper-small, and helper transcribe_chunks.py.

- TRANSCRIPTION MODEL CHECK (2026-12-05): tools/models/faster-whisper-small/model.bin was missing — only config/tokenizer files were present, the weights download had never completed — so transcription silently failed until the weights were fetched. Verify model.bin exists (about 483 MB) before relying on transcription; if absent, download it from HuggingFace Systran/faster-whisper-small (curl works when the hub client stalls). Also: faster-whisper 1.2.1's file-path decode fails against the installed PyAV (decode_audio passes an unsupported metadata_errors kwarg) — decode the audio to PCM with ffmpeg first and pass a numpy array to transcribe, not a file path.

## Subtitles on drafts (verified 2026-11-20)

- draft/add does NOT carry subtitles: the payload subtitle field is only open and lan config. The bilingual SRT must be attached as a separate step, or the draft has no subtitles.

- The CC subtitle API returns -400 for unsubmitted drafts. It needs a real archive aid/bvid, so it only works after submission.

- The editor route does NOT persist subtitles on a draft (verified 2026-11-20 by Muse, and LO tested it himself on 2026-11-21 and confirmed). In the draft edit page the upload confirms and shows uploaded Chinese subtitles in-session, but after saving the draft and reopening it the subtitle is gone. Subtitles can only be attached durably at submit time (upload in the same editor session, then submit) or after submission via the dm/subtitle draft/save API with the real bvid/aid/cid. Tell LO the review drafts carry no subtitles and that subtitles are handled at or after submission.

- Attach subtitles after submission with POST api.bilibili.com/x/v2/dm/subtitle/draft/save using the full payload shape from the difyz9 Go SDK, and include bvid in the form.

- Put location 2 on each BCC item, not sid, and use lan zh, which the server accepts and normalizes to zh-Hans.

- FINISH-SCRIPT SUBTITLE VERIFY (hard rule, added 2026-12-12 after q61): every finish script's pre-flip subtitle check must ALSO query x/web-interface/view and accept a manual zh track (lan zh, type 0) there as attached — player/v2 alone missed q61's attached track on 10 spaced reads while view listed it, and the script then died re-attaching WITHOUT the duration clamp (79014). Any re-attach in a finish script must pass clamp_end=DURATION-0.05 exactly like the first clamped save. Check both wirings before running a generated finish script. Qualification (LO, 2026-12-15, 「继续停闸，等字幕显示再发」): view presence proves attachment only. When viewer-facing display is the blocker and spaced player/v2 reads do not list zh, hold the flip under the subtitle display gate in `submit-and-finish.md` instead of treating the view listing as a flip pass.
- Verify the track with x/player/v2, because x/v2/dm/subtitle/draft/list does not return it. On a self-only archive the player/v2 subtitle list flickers between reads (observed 2026-12-03 on queue #9: consecutive reads alternated between only ai-zh and the attached zh track), so re-read at least twice before concluding a track is missing. If it stays absent from player/v2 but the view list shows it attached, do not blindly re-attach: hold the flip under the subtitle display gate in `submit-and-finish.md` and retry display at the next sweep. Re-attach with tools/fix_subtitle.py only when neither list shows the track, then verify again after a short wait.

- Attach subtitles at state -50 (private, pre-flip) or state 0 (public). States -1, -30 and -60 refuse attaches with 79022; keep the SRT, wait for the archive to settle to -50, then attach and verify with spaced player/v2 and view reads.

- Working script is tools/fix_subtitle.py.

- SUBTITLE TRACK DELETE (verified 2026-12-05, used to remove the junk track from 圣诞工坊 BV1g6kbzoE9v): POST https://api.bilibili.com/x/v2/dm/subtitle/del with {subtitle_id, oid: <cid>, csrf}; take subtitle_id from the x/web-interface/view subtitle list (the lan "zh", type 0 entry). Returns code 0; verify with spaced player/v2 reads. The draft/delete variants are 404 — do not waste time on them.

- #12 万圣节基地 (WPBJocFTGSA, Chasun_) is a NO-SUBTITLE video (content verdict 2026-12-05): its 235 caption cues are the background song's lyrics, zero build narration. Its SRTs are void; it ships as a music-only tutorial. By contrast #28 姜饼小屋 (_JyPgAUN97I, Willow) DOES have real intermittent narration despite ~39% placeholder cues — it gets a subtitle track.

- The editor rejects any single cue whose total text is too long. For bilingual cues keep the combined length at or under 90 characters: run tools/fix_subtitle_lengths.py (CAP=90) to split long cues by time into full_bilingual_bili.srt, and upload that file instead of the raw full_bilingual.srt. CLI SHAPE (hard rule, added 2026-12-07 after a caught mistake): `fix_subtitle_lengths.py <src_srt> <dst_srt>` — CAP=90 is hardcoded inside the script, never pass a number as the second argument (passing `90` writes a file literally named `90` instead of the SRT).

