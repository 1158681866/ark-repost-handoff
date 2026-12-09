#!/usr/bin/env python3
"""Add the 15 privately-submitted archives to season 5279352 via the
creator-center season episodes/add endpoint (x2/creative/web/season family).

Modes:
  python3 fix_season.py test   -> only #9 (aid 117693411891619), then verify
  python3 fix_season.py batch  -> the other 14 aids, paced >=10s, verify each

Verification reads: season/aid?id=<aid> (member-side, works for self-only
archives) + section epCount. Results appended to fix_20261129_log.json.
Hard-stops on HTTP 429 / codes -412,-509 / rate-limit code 21070 / risk words.
"""
import json, sys, time
from pathlib import Path
import requests

BASE = Path(__file__).resolve().parent
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
      "Referer": "https://member.bilibili.com/platform/upload-manager/ep", "Origin": "https://member.bilibili.com"}
cookies = json.loads((BASE / "bili_cookies.json").read_text())
CSRF = cookies["bili_jct"]
SEASON_ID = 5279352
SECTION_ID = 5869634
LOG_PATH = BASE / "fix_20261129_log.json"

# queue -> (aid, cid, title)  [cid/title from x/web/archives probe 2026-11-29]
ITEMS = {
    1: (117693361494705, 43826349624, "方舟生存飞升 孤岛基地建造教程"),
    2: (117693378204980, 43827071756, "方舟生存飞升 温室建造教程"),
    3: (117693378338782, 43751637410, "方舟生存飞升 万圣节鬼屋建造教程"),
    4: (117693394984747, 43827987171, "方舟生存飞升 A字形新手基地建造教程"),
    5: (117693395049076, 43828972526, "方舟生存飞升 钓鱼小屋建造教程"),
    6: (117693394982332, 43829626472, "方舟生存飞升 森林小屋建造教程"),
    7: (117693411760138, 43830284141, "方舟生存飞升 日式建筑建造教程"),
    8: (117693411761751, 43831002916, "方舟生存飞升 阿兹特克神庙基地建造教程"),
    9: (117693411891619, 43752751523, "方舟生存飞升 悬崖石制一体基地建造教程"),
    10: (117693428604363, 43831921905, "方舟生存飞升 中世纪庄园建造教程"),
    11: (117693445380120, 43751640242, "方舟生存飞升 PVE基地建造教程"),
    13: (117693445314657, 43832577901, "方舟生存飞升 林间小屋建造教程"),
    14: (117693445312938, 43833426830, "方舟生存飞升 简易酒馆建造教程"),
    16: (117693445313016, 43845421771, "方舟生存飞升 单人一体基地建造教程"),
    17: (117693462091077, 43845945047, "方舟生存飞升 希腊基地建造教程"),
}

s = requests.Session(); s.cookies.update(cookies); s.headers.update(UA)


class RiskStop(Exception):
    pass


def check_risk(resp, where):
    if resp.status_code == 429:
        raise RiskStop(f"{where}: HTTP 429")
    try:
        j = resp.json()
    except Exception:
        return None
    code = j.get("code")
    msg = str(j.get("message") or "")
    if code in (-412, -509, 21070):
        raise RiskStop(f"{where}: risk code {code}: {msg}")
    for kw in ("频繁", "风控", "风险", "验证码"):
        if kw in msg:
            raise RiskStop(f"{where}: risk keyword: {msg}")
    return j


def load_log():
    if LOG_PATH.exists():
        return json.loads(LOG_PATH.read_text())
    return {"season": {}, "subtitle": {}, "notes": []}


def save_log(log):
    LOG_PATH.write_text(json.dumps(log, ensure_ascii=False, indent=1))


def season_of(aid):
    """Member-side membership read. Returns (season_id or None, raw snippet)."""
    r = s.get("https://member.bilibili.com/x2/creative/web/season/aid",
              params={"id": aid}, timeout=30)
    j = check_risk(r, f"season/aid {aid}")
    if j is None:
        return None, r.text[:200]
    if j.get("code") != 0:
        return None, f"code={j.get('code')} msg={j.get('message')}"
    data = j.get("data") or {}
    season = data.get("season") or data
    return season.get("id"), f"season_id={season.get('id')} title={season.get('title')}"


def ep_count():
    r = s.get("https://member.bilibili.com/x2/creative/web/seasons",
              params={"pn": 1, "ps": 30, "draft": 1, "source": 0}, timeout=30)
    j = check_risk(r, "seasons list")
    for item in (j.get("data") or {}).get("seasons") or []:
        if (item.get("season") or {}).get("id") == SEASON_ID:
            for sec in (item.get("sections") or {}).get("sections") or []:
                if sec.get("id") == SECTION_ID:
                    return sec.get("epCount")
    return None


def add_episode(aid, cid, title):
    payload = {"sectionId": SECTION_ID,
               "episodes": [{"title": title, "aid": aid, "cid": cid,
                             "charging_pay": 0, "member_first": 0, "limited_free": False}]}
    r = s.post("https://member.bilibili.com/x2/creative/web/season/section/episodes/add",
               params={"csrf": CSRF}, json=payload, timeout=60)
    j = check_risk(r, f"episodes/add {aid}")
    return r.status_code, (j if j is not None else r.text[:300])


def do_one(log, qno):
    aid, cid, title = ITEMS[qno]
    before, ev0 = season_of(aid)
    rec = {"queue": qno, "aid": aid, "cid": cid, "season_before": before, "season_before_ev": ev0}
    if before == SEASON_ID:
        rec["action"] = "already_member"
        rec["verified"] = True
        log["season"][str(qno)] = rec
        save_log(log)
        print(f"[q{qno}] already in season, skipping", flush=True)
        return rec
    http, resp = add_episode(aid, cid, title)
    rec["add_http"] = http
    rec["add_resp"] = resp if isinstance(resp, str) else {"code": resp.get("code"), "message": resp.get("message")}
    print(f"[q{qno}] episodes/add -> http={http} resp={rec['add_resp']}", flush=True)
    time.sleep(3)
    after, ev1 = season_of(aid)
    rec["season_after"] = after
    rec["season_after_ev"] = ev1
    rec["verified"] = (after == SEASON_ID)
    log["season"][str(qno)] = rec
    save_log(log)
    print(f"[q{qno}] verify season/aid -> {after} ({ev1}) verified={rec['verified']}", flush=True)
    return rec


def main():
    mode = sys.argv[1]
    log = load_log()
    log.setdefault("season", {})
    base_count = ep_count()
    log["season_ep_count_start"] = base_count
    print("section epCount at start:", base_count, flush=True)
    try:
        if mode == "test":
            do_one(log, 9)
        elif mode == "batch":
            for i, qno in enumerate([1, 2, 3, 4, 5, 6, 7, 8, 10, 11, 13, 14, 16, 17]):
                do_one(log, qno)
                if i < 13:
                    time.sleep(10)
        else:
            print("unknown mode"); return
    except RiskStop as e:
        log.setdefault("notes", []).append(f"RISK STOP: {e}")
        save_log(log)
        print("RISK STOP:", e, flush=True)
        sys.exit(3)
    log["season_ep_count_end"] = ep_count()
    save_log(log)
    print("section epCount at end:", log["season_ep_count_end"], flush=True)
    print("DONE", mode, flush=True)


if __name__ == "__main__":
    main()
