import json, sys, time
import requests
from pathlib import Path

BASE = Path(__file__).resolve().parent
cookies = json.loads((BASE / "bili_cookies.json").read_text())
CSRF = cookies["bili_jct"]
MY_MID = 3037486
s = requests.Session(); s.cookies.update(cookies)
s.headers.update({"User-Agent": "Mozilla/5.0", "Referer": "https://www.bilibili.com/"})

HEADER = "原视频使用的模组/皮肤清单（来自原作者）："

ITEMS = [
    {
        "bvid": "BV1REkazBE8r", "aid": 117731814874477,
        "title": "方舟生存飞升 跨平台模组聚焦 2026年11月30日-12月4日",
        "source_id": "LAq1jfZTIjc",
        "comment_text": HEADER + "\n" + "\n\n".join([
            "Versatile Skin - Decorative Box by 2977047382\nhttps://curseforge.com/ark-survival-ascended/mods/versatile-decorative-box-premium-edition",
            "Farazi Prefabs - Modern Living by FaraziMods\nhttps://www.curseforge.com/ark-survival-ascended/mods/farazi-prefabs-modern-living",
            "Korean Architecture by Cho_Miles\nhttps://www.curseforge.com/ark-survival-ascended/mods/korean-architecture",
            "Golden Dino Statue by MotoKawauso\nhttps://www.curseforge.com/ark-survival-ascended/mods/golden-dino-statue",
            "Fera’s TLCs: Carnotaurus by Fera_Spielt\nhttps://www.curseforge.com/ark-survival-ascended/mods/feras-tlcs-carnotaurus",
            "MH Cottage Livingroom by MoxxyHaven\nhttps://www.curseforge.com/ark-survival-ascended/mods/mh-cottage-livingroom",
        ]),
    },
    {
        "bvid": "BV1uPkbzHE7e", "aid": 117729650548316,
        "title": "方舟生存飞升 原木小屋建造教程",
        "source_id": "Zu2E9kQDFDg",
        "comment_text": HEADER + "\n- Frontier Skin (Bob Tall Tales DLC)\n- Steampunk Skin (Bob Tall Tales DLC)",
    },
    {
        "bvid": "BV1zZkszZEkT", "aid": 117727654057458,
        "title": "方舟生存飞升 感恩节建造教程",
        "source_id": "o8ab2LrkMg0",
        "comment_text": HEADER + "\n- Circa's RP Deco\n- RR Homedeco\n（原作者说明：本建筑由这两个模组制作完成，原文另提到「and more」；要用同款模板或相同装饰，需要安装的就是这两个模组，建筑与墙体本身均为原版。）",
    },
]

RISK_CODES = {-412, -509, -503, 12015}
log_path = BASE / "backfill_mods_closeout_log.json"
log = json.loads(log_path.read_text()) if log_path.exists() else {}

def reply_main(aid):
    r = s.get("https://api.bilibili.com/x/v2/reply/main",
              params={"oid": aid, "type": 1, "mode": 3, "ps": 20, "pn": 1}, timeout=30)
    return r.json()

def save():
    log_path.write_text(json.dumps(log, ensure_ascii=False, indent=1))

for i, p in enumerate(ITEMS):
    bv = p["bvid"]
    if log.get(bv, {}).get("pin_verified"):
        print("ALREADY DONE", bv); continue
    aid = p["aid"]
    rec = {"bvid": bv, "aid": aid, "title": p["title"], "source_id": p["source_id"],
           "list_found": True, "comment_text": p["comment_text"]}
    # pre-check
    j = reply_main(aid)
    d = j.get("data") or {}
    top_upper = ((d.get("top") or {}).get("upper")) or None
    if top_upper:
        rec.update({"posted": False, "skipped": "already_has_pinned_comment",
                    "existing_pin_rpid": top_upper.get("rpid"),
                    "existing_pin_mid": top_upper.get("mid")})
        log[bv] = rec; save(); print("SKIP pinned-exists", bv); continue
    mine = [rp for rp in (d.get("replies") or []) if rp.get("mid") == MY_MID
            and "模组/皮肤清单" in ((rp.get("content") or {}).get("message") or "")]
    if mine:
        rec.update({"posted": False, "skipped": "already_posted_unpinned", "rpid": mine[0].get("rpid")})
        log[bv] = rec; save(); print("SKIP already-posted", bv); continue
    # post
    r = s.post("https://api.bilibili.com/x/v2/reply/add",
               data={"oid": aid, "type": 1, "message": p["comment_text"], "plat": 1, "csrf": CSRF},
               timeout=30)
    j = r.json()
    if j.get("code") in RISK_CODES or "频繁" in (j.get("message") or "") or "过快" in (j.get("message") or ""):
        rec.update({"posted": False, "risk_stop": j})
        log[bv] = rec; save(); print("RISK STOP", bv, j); sys.exit(2)
    if j.get("code") != 0:
        rec.update({"posted": False, "post_error": j})
        log[bv] = rec; save(); print("POST FAIL", bv, j.get("code"), j.get("message")); continue
    rpid = (j.get("data") or {}).get("rpid")
    rec.update({"posted": True, "rpid": rpid})
    time.sleep(3)
    # pin
    r = s.post("https://api.bilibili.com/x/v2/reply/top",
               data={"oid": aid, "type": 1, "rpid": rpid, "action": 1, "csrf": CSRF}, timeout=30)
    j = r.json()
    rec["pin_response"] = {"code": j.get("code"), "message": j.get("message")}
    time.sleep(3)
    # verify on reload
    j = reply_main(aid)
    d = j.get("data") or {}
    tu = ((d.get("top") or {}).get("upper")) or {}
    ok = tu.get("rpid") == rpid
    rec["pin_verified"] = bool(ok)
    if ok:
        rec["verified_message"] = ((tu.get("content") or {}).get("message") or "")[:80]
    log[bv] = rec; save()
    print(("OK  " if ok else "PIN-UNVERIFIED "), bv, "rpid", rpid, "pin_code", rec["pin_response"]["code"])
    if i < len(ITEMS) - 1:
        time.sleep(25)
print("done")
