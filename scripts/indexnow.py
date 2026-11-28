# -*- coding: utf-8 -*-
"""새로 생기거나 바뀐 페이지를 IndexNow로 검색엔진에 바로 알림
(Bing·네이버·Yandex·Seznam 등이 서로 공유. Bing 색인은 ChatGPT 검색·Copilot 등 AI 검색에도 쓰임)

  python scripts/indexnow.py --all          # sitemap.xml 전체(첫 등록·수동 재알림)
  python scripts/indexnow.py --since <커밋>  # 그 커밋의 sitemap.xml과 비교해 새 주소·lastmod가 바뀐 주소만
"""
import json, os, re, subprocess, sys, urllib.request, urllib.error
from urllib.parse import urlparse

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = 'https://newyangs007.github.io/food-subsidy/'
KEY = '9ec7581fc1d2b2c9842c2da363b46700'          # 저장소 루트의 <KEY>.txt 와 같아야 함
ENDPOINTS = ['https://api.indexnow.org/indexnow', 'https://searchadvisor.naver.com/indexnow']
PAT = re.compile(r'<loc>(.*?)</loc>\s*<lastmod>(.*?)</lastmod>')


def entries(xml):
    return dict(PAT.findall(xml or ''))


cur = entries(open(os.path.join(R, 'sitemap.xml'), encoding='utf-8').read())
if '--since' in sys.argv:
    ref = sys.argv[sys.argv.index('--since') + 1]
    try:
        old = entries(subprocess.run(['git', 'show', f'{ref}:sitemap.xml'], cwd=R, capture_output=True, text=True, check=True).stdout)
    except Exception as e:
        print('이전 sitemap.xml을 읽지 못해 알림 생략:', e); sys.exit(0)
    urls = [u for u, lm in cur.items() if old.get(u) != lm]
else:
    urls = list(cur)
urls = [u.replace('&amp;', '&') for u in urls]
if not urls:
    print('IndexNow: 바뀐 페이지 없음'); sys.exit(0)

body = json.dumps({'host': urlparse(SITE).netloc, 'key': KEY, 'keyLocation': SITE + KEY + '.txt', 'urlList': urls[:10000]}).encode()
ok = 0
for ep in ENDPOINTS:
    try:
        req = urllib.request.Request(ep, data=body, headers={'Content-Type': 'application/json; charset=utf-8'})
        with urllib.request.urlopen(req, timeout=30) as r:
            print(f'IndexNow {ep}: HTTP {r.status} · {len(urls)}건'); ok += 1
    except urllib.error.HTTPError as e:
        print(f'IndexNow {ep}: HTTP {e.code} {e.read()[:200]!r}')
    except Exception as e:
        print(f'IndexNow {ep}: {e}')
sys.exit(0 if ok else 1)
