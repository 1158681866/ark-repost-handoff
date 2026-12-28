#!/usr/bin/env python3
"""Attach an SRT variant to an archive and spaced-check zh listing.
Usage: subtitle_bisect.py <bvid> <srt_path> [checks]
Root cause 2026-12-17: BV17/BV14 tracks were REJECTED (已退回 字幕包含敏感信息),
not a landing bug. Bisect variants to find trigger cues."""
import json, re, sys, time
from pathlib import Path
import requests
BASE=Path(__file__).resolve().parent
cookies=json.loads((BASE/'bili_cookies.json').read_text())
CSRF=cookies['bili_jct']
s=requests.Session(); s.cookies.update(cookies)
s.headers.update({'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126 Safari/537.36'})

def parse_srt(path):
    text=Path(path).read_text(encoding='utf-8-sig')
    body=[]
    for b in re.split(r'\n\s*\n',text.strip()):
        lines=[l for l in b.strip().splitlines() if l.strip()]
        if len(lines)<2: continue
        m=re.match(r'(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)',lines[1])
        if not m: continue
        g=[int(x) for x in m.groups()]
        start=g[0]*3600+g[1]*60+g[2]+g[3]/1000
        end=g[4]*3600+g[5]*60+g[6]+g[7]/1000
        content='\n'.join(lines[2:]).strip() or ' '
        body.append({'from':round(start,3),'to':round(end,3),'location':2,'content':content})
    return {'font_size':0.4,'font_color':'#FFFFFF','background_alpha':0.5,'background_color':'#000000','Stroke':'none','body':body}

def main():
    bvid,srt=sys.argv[1],sys.argv[2]
    checks=int(sys.argv[3]) if len(sys.argv)>3 else 6
    d=s.get('https://api.bilibili.com/x/web-interface/view',params={'bvid':bvid},timeout=30).json()['data']
    aid,cid=d['aid'],d['cid']
    payload=parse_srt(srt)
    dur=d.get('duration')
    if dur:
        for c in payload['body']:
            if c['to']>dur-0.05: c['to']=round(dur-0.05,3)
            if c['from']>dur-0.1: c['from']=round(dur-0.1,3)
    print(bvid,'aid',aid,'cid',cid,'cues',len(payload['body']),flush=True)
    form={'lan':'zh','submit':'true','csrf':CSRF,'sign':'false','bvid':bvid,'type':'1','oid':str(cid),
          'data':json.dumps(payload,ensure_ascii=False)}
    headers={'Origin':'https://account.bilibili.com','Referer':f'https://account.bilibili.com/subtitle/edit/#/editor?bvid={bvid}&cid={cid}'}
    r=s.post('https://api.bilibili.com/x/v2/dm/subtitle/draft/save',data=form,headers=headers,timeout=90)
    print('attach',r.status_code,r.text[:300],flush=True)
    hits=0
    for i in range(checks):
        time.sleep(20)
        j=s.get('https://api.bilibili.com/x/player/v2',params={'aid':aid,'cid':cid},timeout=30).json()
        subs=((j.get('data') or {}).get('subtitle') or {}).get('subtitles') or []
        lans=[x.get('lan') for x in subs]
        zh=[l for l in lans if l and l.startswith('zh') and 'ai' not in l]
        hits+=bool(zh)
        print(f'check {i+1}/{checks} lans={lans}',flush=True)
    print('RESULT zh_hits',hits,'/',checks,flush=True)
if __name__=='__main__': main()
