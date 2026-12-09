import json, time, hashlib, urllib.parse, requests
from pathlib import Path
cookies = json.loads(Path("bili_cookies.json").read_text())
s = requests.Session(); s.cookies.update(cookies)
s.headers.update({"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
                  "Referer": "https://space.bilibili.com/3037486"})
MIXIN_TAB = [46,47,18,2,53,8,23,32,15,50,10,31,58,3,45,35,27,43,5,49,33,9,42,19,29,28,14,39,12,38,41,13,37,48,7,16,24,55,40,61,26,17,0,1,60,51,30,4,22,25,54,21,56,59,6,63,57,62,11,36,20,34,44,52]
nav = s.get("https://api.bilibili.com/x/web-interface/nav", timeout=30).json()
wbi = nav['data']['wbi_img']
raw = (wbi['img_url'].rsplit('/',1)[-1].split('.')[0] + wbi['sub_url'].rsplit('/',1)[-1].split('.')[0])
mixin = ''.join(raw[i] for i in MIXIN_TAB)[:32]
def sign(params):
    params = dict(params); params['wts'] = int(time.time())
    q = urllib.parse.urlencode(sorted(params.items()))
    params['w_rid'] = hashlib.md5((q + mixin).encode()).hexdigest()
    return params
all_vids = []
pn = 1
while True:
    p = sign({"mid": 3037486, "pn": pn, "ps": 50, "order": "pubdate"})
    r = s.get("https://api.bilibili.com/x/space/wbi/arc/search", params=p, timeout=30).json()
    if r.get('code') != 0:
        print("arc search error:", r.get('code'), r.get('message')); break
    lst = r['data']['list']['vlist']
    all_vids += lst
    print(f"page {pn}: +{len(lst)} total {len(all_vids)} / count {r['data']['page']['count']}")
    if len(all_vids) >= r['data']['page']['count'] or not lst: break
    pn += 1; time.sleep(1)
json.dump(all_vids, open('space_posts.json', 'w'), ensure_ascii=False, indent=1)
# collection archives
r = s.get("https://api.bilibili.com/x/polymer/web-space/seasons_archives_list",
          params={"mid": 3037486, "season_id": 5279352, "sort_reverse": False, "page_num": 1, "page_size": 200}, timeout=30).json()
arch = (r.get('data') or {}).get('archives') or []
print("collection archives:", len(arch), "code:", r.get('code'))
json.dump(arch, open('collection_posts.json', 'w'), ensure_ascii=False, indent=1)
