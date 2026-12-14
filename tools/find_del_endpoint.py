import json, re, sys
from pathlib import Path
import requests
BASE = Path('.')
cookies = json.loads((BASE / 'bili_cookies.json').read_text())
s = requests.Session(); s.cookies.update(cookies)
s.headers.update({'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36', 'Referer': 'https://member.bilibili.com/'})
html = s.get('https://member.bilibili.com/platform/upload-manager/ep', timeout=30).text
print('page len', len(html))
scripts = re.findall(r'<script[^>]+src=["\']([^"\']+)["\']', html)
print('scripts:', len(scripts))
for src in scripts:
    url = src if src.startswith('http') else ('https:' + src if src.startswith('//') else 'https://member.bilibili.com' + src)
    try:
        js = s.get(url, timeout=60).text
    except Exception as e:
        print('fetch fail', url, e); continue
    # find delete-ish endpoint strings
    for m in re.finditer(r'["\'`](/[A-Za-z0-9/_\-.]*?(?:del|delete)[A-Za-z0-9/_\-.]*?)["\'`]', js):
        print(url.split('/')[-1], '->', m.group(1))
    for m in re.finditer(r'["\'`](https?://member\.bilibili\.com[^"\'`]*?)["\'`]', js):
        if 'del' in m.group(1):
            print(url.split('/')[-1], '->', m.group(1))
print('done')
