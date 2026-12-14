import json, re
from pathlib import Path
from urllib.parse import unquote
import requests
cookies = json.loads(Path('bili_cookies.json').read_text())
s = requests.Session(); s.cookies.update(cookies)
s.headers.update({'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36', 'Referer': 'https://member.bilibili.com/'})
html = s.get('https://member.bilibili.com/platform/upload-manager/ep', timeout=30).text
m = re.search(r'"content":"((?:[^"\\]|\\.)*)"', html)
inner = unquote(m.group(1)) if m else html
print('inner len', len(inner))
scripts = re.findall(r'<script[^>]+src=["\']([^"\']+)["\']', inner)
print('scripts:', scripts[:10])
for src in scripts:
    url = src if src.startswith('http') else ('https:' + src if src.startswith('//') else 'https://member.bilibili.com' + src)
    try:
        js = s.get(url, timeout=60).text
    except Exception as e:
        print('fetch fail', url, e); continue
    print(url.split('/')[-1], 'len', len(js))
    for pat in [r'["\'`](/[A-Za-z0-9/_\-.]*?(?:del|delete)[A-Za-z0-9/_\-.]*?)["\'`]', r'["\'`](https?://[a-z0-9.\-]*bilibili\.com[^"\'`]*?(?:del|delete)[^"\'`]*?)["\'`]', r'["\'`]([^"\'`]*?archive[^"\'`]*?)["\'`]']:
        for mm in re.finditer(pat, js):
            print('   ', mm.group(1)[:160])
