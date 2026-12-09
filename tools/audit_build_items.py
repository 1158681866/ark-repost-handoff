import json, re, glob
from pathlib import Path
BASE = Path('.')

ITEMS = [
 # (label, bvid, source_id, title)
 ("#40","BV1HikUzwEiZ","ZW16TeTl5HY","失落殖民地全能综合基地"),
 ("#41","BV1kekUzaETE","YpGaBzgLuQc","现代A型全能泰克基地"),
 ("#42","BV1stkUzqEYH","qobIFJpA9I0","水围栏"),
 ("#43","BV1KmkSzkEMt","-ZPKL1oDVsA","哥特式联排别墅"),
 ("#44","BV1JHkSz8EPJ","WmaixVYA1WE","维多利亚科幻中型基地"),
 ("#45","BV1grkSz2ELq","qYFhH7zIuQc","精灵庄园"),
 ("#46","BV1QekfzGEx7","e8H3yn3fWj8","哥特式大教堂"),
 ("#47","BV1gokZzBEch","VTgNZsMU7Jg","失落殖民地前哨基地"),
 ("#48","BV1VmkZzyEBQ","wqpP9qihSaE","悬挂橡果树屋基地"),
 ("#49","BV1kqCFzFEHQ","XWKzSnj3N7M","无畏龙平台鞍基地"),
 ("#50","BV152CazVEo1","-zNIiFXEBmo","精灵传送信标凉亭"),
 ("#51","BV1ZxCvzWEpB","cQ_7_kdaV8E","精灵高塔"),
 ("#52","BV1JFCezWEHW","DI7kXih2JBg","现代基地"),
 ("o18","BV1rikUzcE9n","1J6FkfIKDF0","建造挑战赛·2"),
 ("o19","BV193kUz7EFG","GroKRnnLWvo","建造挑战赛·3"),
 ("o20","BV1LbkSzREK8","fDz-u5Ve1R0","每个玩家都会经历的10个肾上腺素时刻"),
 ("o21","BV1xakDzkEaF","2byYn7NdBTE","Etholdir组织了建造挑战赛"),
 ("o22","BV1ZAkDzhEzi","Z-oeQBR8afI","创世纪20个最佳建家点"),
 ("o23","BV1DqkfzgEq8","66ynimMgRqA","Etholdir组织了孤岛重制版建造挑战赛"),
 ("o24","BV1nJCczhEhw","DdQ2MOk4ViQ","创世纪18个PVE建家点"),
 ("o25","BV1dsCYzjE9B","4SjJvjGvgsw","创世纪26个洞穴"),
 ("o26","BV1LUCezSE4M","SCUGZrnwOPw","Bjarnheim 25个基地点位"),
 ("o27","BV1LRCizWEWH","nBRlNbMxvi8","创世纪50个建家点"),
]
# aids: from backfill all193 + finish files
aids = {}
for r in json.loads(open('backfill_mods_items_all193.json').read()):
    aids[r['bvid']] = r['aid']
for f in glob.glob('finish_*.json'):
    t = open(f, errors='ignore').read()
    for m in re.finditer(r'"aid"\s*:\s*(\d+)', t):
        pass
    # find bv->aid pairs via json parse attempt
    try:
        d = json.loads(t)
    except Exception:
        continue
    def walk(o):
        if isinstance(o, dict):
            if 'bvid' in o and 'aid' in o:
                aids[o['bvid']] = o['aid']
            for v in o.values(): walk(v)
        elif isinstance(o, list):
            for v in o: walk(v)
    walk(d)
out=[]
missing=[]
for label,bv,sid,title in ITEMS:
    aid = aids.get(bv)
    if not aid: missing.append(bv)
    out.append({"label":label,"bvid":bv,"source_id":sid,"title":title,"aid":aid})
Path('audit_items.json').write_text(json.dumps(out, ensure_ascii=False, indent=1))
print("missing aids:", missing)
for r in out: print(r['label'], r['bvid'], r['aid'])
