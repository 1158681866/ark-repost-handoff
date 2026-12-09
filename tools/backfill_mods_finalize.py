import json, time
import requests
from pathlib import Path

BASE = Path(__file__).resolve().parent
cookies = json.loads((BASE / "bili_cookies.json").read_text())
s = requests.Session(); s.cookies.update(cookies)
s.headers.update({"User-Agent": "Mozilla/5.0", "Referer": "https://www.bilibili.com/"})

items = json.loads((BASE / "backfill_mods_items.json").read_text())
postlog = json.loads((BASE / "backfill_mods_log.json").read_text())

AMBIG = {
 "BV1REkazBE8r": "官方模组聚焦：简介列出 6 个被推荐/展示的模组（带 CurseForge 链接），是「展示清单」而非「本视频使用的模组清单」，是否置顶请 LO 定。",
 "BV1uPkbzHE7e": "原木小屋：源视频置顶评论的结构清单里嵌了 2 条 DLC 皮肤（Frontier Skin、Steampunk Skin，均为 Bob's Tall Tales DLC），没有独立的皮肤清单，是否单独置顶请 LO 定。",
 "BV1zZkszZEkT": "感恩节建造教程：简介正文点名 Circa's RP Deco 与 RR Homedeco 两个模组并说「and more」，随后又称「需要装这两个模组」，清单是否完整不明确，请 LO 定。",
}

# independent re-verification of every pin
recheck = {}
for bv, rec in postlog.items():
    if not rec.get("posted"): continue
    r = s.get("https://api.bilibili.com/x/v2/reply/main",
              params={"oid": rec["aid"], "type": 1, "mode": 3, "ps": 5, "pn": 1}, timeout=30)
    d = r.json().get("data") or {}
    tu = ((d.get("top") or {}).get("upper")) or {}
    recheck[bv] = (tu.get("rpid") == rec.get("rpid"))
    time.sleep(0.4)
print("pin recheck:", sum(recheck.values()), "/", len(recheck), "still pinned")
bad = [b for b, ok in recheck.items() if not ok]
if bad: print("LOST PINS:", bad)

final = []
for a in items:
    bv = a["bvid"]
    rec = {"bvid": bv, "aid": a["aid"], "title": a["title"], "source_id": a["source_id"],
           "pubdate": a["pubdate_str"]}
    if bv in postlog:
        p = postlog[bv]
        rec.update({"list_found": True, "posted": True, "rpid": p.get("rpid"),
                    "pin_verified": bool(p.get("pin_verified")),
                    "pin_recheck": recheck.get(bv), "comment_text": p.get("comment_text")})
    elif bv in AMBIG:
        rec.update({"list_found": "ambiguous", "posted": False, "pin_verified": False,
                    "note": AMBIG[bv]})
    else:
        rec.update({"list_found": False, "posted": False, "pin_verified": False})
    final.append(rec)

(BASE / "backfill_mods_final_log.json").write_text(json.dumps(final, ensure_ascii=False, indent=1))

lines = ["# Mod/Skin 置顶评论回填日志（2026-12-08）", "",
         f"范围：2026-11-28 至 2026-12-07 公开的搬运稿件共 {len(final)} 条（2026-12-08 当天公开的 #20/#21/#22/#23 等由各自发布流程处理，不在此列）。", ""]
n_list = sum(1 for r in final if r["list_found"] is True)
n_amb = sum(1 for r in final if r["list_found"] == "ambiguous")
n_posted = sum(1 for r in final if r.get("posted") and r.get("pin_verified"))
lines += [f"- 查到明确模组/皮肤清单：{n_list} 条", f"- 已发评论并置顶、且复查仍置顶：{n_posted} 条",
          f"- 含糊待 LO 定：{n_amb} 条", f"- 源视频无清单：{len(final)-n_list-n_amb} 条", "", "## 已置顶", ""]
for r in final:
    if r.get("posted"):
        lines.append(f"- {r['title']}｜{r['bvid']}｜源 {r['source_id']}｜评论 rpid {r['rpid']}｜置顶复查 {'✓' if r.get('pin_recheck') else '✗'}")
lines += ["", "## 待 LO 定（含糊）", ""]
for r in final:
    if r["list_found"] == "ambiguous":
        lines.append(f"- {r['title']}｜{r['bvid']}｜源 {r['source_id']}｜{r['note']}")
lines += ["", "## 无清单（未发评论）", ""]
for r in final:
    if r["list_found"] is False:
        lines.append(f"- {r['title']}｜{r['bvid']}｜源 {r['source_id']}")
(BASE / "backfill_mods_final_log.md").write_text("\n".join(lines))
print("final log written:", len(final), "items | lists", n_list, "| posted+verified", n_posted, "| ambiguous", n_amb)
