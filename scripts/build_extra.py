# -*- coding: utf-8 -*-
"""검색·AI 검색 노출 보강 — build_pages.py(지역 페이지·사이트맵·RSS) 다음에 실행

  products/index.html  보조금 대상 인증 제품 전체 목록(글자로 된 정적 페이지) — '음식물처리기 보조금 대상 제품' 검색용
  llms.txt             ChatGPT·Claude·Perplexity 등 AI가 사이트를 한 번에 파악하도록 정리한 요약
  robots.txt           모든 검색엔진·AI 검색 크롤러 허용 + 사이트맵 위치
  sitemap.xml          products/ 주소 추가

scripts/build_html.py 가 build_pages.run() 다음에 호출합니다.
"""
import os, re
import build_pages as bp
from build_pages import E, J, SITE, NAME, KST, R, url, status, amount, period
from datetime import datetime


def products_page(today, year):
    P = J('products', {}) or {}
    C = J('coupang', {}) or {}
    items = [p for p in P.get('items', []) if year in (p.get('years') or [year])] or P.get('items', [])
    lists = P.get('lists', {})
    deals = {}
    for d in C.get('items', []):
        if d.get('pid') and re.match(r'^https://(link\.coupang\.com|coupa\.ng)/', d.get('url', '')):
            deals.setdefault(d['pid'], d)
    rows = ''
    for p in sorted(items, key=lambda p: (p.get('brand', ''), p.get('model', ''))):
        d = deals.get(p.get('id'))
        buy = f'<a href="{E(d["url"])}" target="_blank" rel="sponsored nofollow noopener">쿠팡 ↗</a>' if d else ''
        rows += (f'<tr><td><b>{E(p.get("brand"))}</b><br>{E(p.get("model"))}</td><td>{E(p.get("method"))}</td><td>{E(p.get("cert"))}</td>'
                 f'<td>{E(p.get("maker"))}<br><span style="color:#64748B">{E(p.get("phone"))}</span><br><span style="color:#94A3B8;font-size:12px">{E((lists.get(p.get("list")) or {}).get("name", ""))}</span></td><td>{buy}</td></tr>')
    brands = sorted({p.get('brand') for p in items if p.get('brand')})
    title = f'음식물처리기 보조금 대상 제품 {year} — 인증 모델 {len(items)}개 목록'
    desc = (f'{year}년 지자체 음식물처리기 보조금 대상이 되는 인증 제품 {len(items)}개 모델({len(brands)}개 브랜드: '
            f'{", ".join(brands[:10])}{" 등" if len(brands) > 10 else ""}). 지자체 공고에 첨부된 인증제품 목록 기준.')
    body = (f'<h1>음식물처리기 보조금 대상 인증 제품 ({year}년)</h1><p class="lead">{E(desc)}</p>'
            '<section class="card"><h2>보조금 대상이 되는 조건</h2><ul class="ck">'
            '<li><b>품질인증 1개 이상</b> — 단체표준 · 환경표지 · K마크 · Q마크</li>'
            '<li><b>KC 안전인증</b> — 전기용품 의무 인증</li>'
            '<li><b>가정용 소형감량기</b> — 처리용량 약 1~5kg/일, 건조·분쇄 또는 미생물 발효 방식</li>'
            '<li><b>제외</b> — 주방용 오물분쇄기(디스포저), 렌탈·중고·증여, 필터 등 부속품</li></ul>'
            '<p class="disc">지자체마다 공고에 첨부하는 인증제품 목록이 다릅니다. 구매 전 거주지 공고의 목록에서 모델명을 꼭 확인하세요.</p></section>'
            f'<section class="card"><h2>인증 제품 {len(items)}개</h2><div style="overflow-x:auto"><table class="pt">'
            f'<tr><th>브랜드·모델</th><th>방식</th><th>품질인증</th><th>제조사·연락처·목록 기준</th><th></th></tr>{rows}</table></div>'
            + (f'<p class="disc">{E(C.get("disclosure") or "이 페이지의 쿠팡 링크는 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.")}</p>' if deals else '')
            + '<p class="disc">직접 확인: <a href="https://www.greenproduct.go.kr/" target="_blank" rel="noopener">환경표지 인증 조회(초록누리)</a> · '
              '<a href="https://www.safetykorea.kr/" target="_blank" rel="noopener">KC 안전인증 조회(제품안전정보센터)</a></p></section>'
            + bp.STEPS
            + f'<a class="btn g" href="../r/">지역별 보조금 보기</a><a class="btn l" href="../">지도에서 전국 현황 보기</a>'
            + '<style>table.pt th{width:auto}table.pt td,table.pt th{font-size:13.5px}</style>')
    canon = url('products')
    ld = {'@context': 'https://schema.org', '@type': 'ItemList', 'name': title, 'numberOfItems': len(items),
          'itemListElement': [{'@type': 'ListItem', 'position': i + 1, 'name': f"{p.get('brand')} {p.get('model')}"} for i, p in enumerate(items)]}
    os.makedirs(os.path.join(R, 'products'), exist_ok=True)
    open(os.path.join(R, 'products', 'index.html'), 'w', encoding='utf-8').write(
        bp.page(1, title, desc, canon, body, [(NAME, SITE), ('보조금 대상 제품', canon)], ld_extra=[ld]))
    return canon


def llms_txt(today, year):
    D = J('data', {}) or {}
    items = [e for e in D.get('items', []) if e.get('year') == year]
    sido_full = dict(D.get('sido') or [])
    open_ = sorted([e for e in items if status(e, today) in ('on', 'soon')], key=lambda e: e.get('end') or '9999')
    regs = sorted({(e['sido'], e['sigungu']) for e in items}, key=lambda x: (([k for k, _ in D.get('sido', [])] + [x[0]]).index(x[0]), x[1]))
    L = [f'# {NAME}', '',
         '> 전국 시·도·시군구의 음식물처리기(가정용 소형감량기·음식물류 폐기물 감량기) 구매 보조금 공고를 모은 사이트입니다. '
         '지자체 누리집 게시글과 대조한 공고만 싣고, 전국 230개 기초지자체를 2시간마다 자동 점검합니다. '
         '정부 공식 사이트가 아니므로 지원 여부·금액·서류의 최종 확인은 각 지자체 공고문으로 해야 합니다.', '',
         f'기준일: {today}', '',
         '## 주요 페이지',
         f'- [전국 보조금 지도]({SITE}): 지도·지역 검색 화면',
         f'- [지역별 보조금 모음]({url("r")}): 시·도/시·군·구별 공고 페이지',
         f'- [보조금 대상 인증 제품]({url("products")}): 지자체 공고 첨부 인증제품 목록',
         f'- [새 공고 RSS]({SITE}rss.xml)',
         f'- [공고 원본 데이터 data.json]({SITE}data.json)', '',
         f'## {year}년 접수 중·접수 예정 공고 ({len(open_)}건)']
    L += [f'- [{e["sido"]} {e["sigungu"]}]({url("r", e["sido"], e["sigungu"])}): {amount(e)}, 신청기간 {period(e)}' for e in open_] or ['- 현재 접수 중인 공고 없음']
    L += ['', f'## {year}년 공고가 확인된 지역 ({len(regs)}곳)']
    L += [f'- [{sido_full.get(s, s)} {g}]({url("r", s, g)})' for s, g in regs]
    L += ['', '## 보조금 대상 제품 조건',
          '- 품질인증(단체표준·환경표지·K마크·Q마크 중 1개 이상) + KC 안전인증을 받은 가정용 소형감량기',
          '- 디스포저(주방용 오물분쇄기), 렌탈·중고·증여 제품은 제외',
          "- '선정 후 구매' 지역은 먼저 구매하면 지원받지 못함 — 공고의 구매 인정일 확인 필요"]
    open(os.path.join(R, 'llms.txt'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')


ROBOTS = """# 모든 검색엔진·AI 검색 크롤러 허용
User-agent: *
Allow: /

# AI 검색·답변 서비스(명시적 허용)
User-agent: GPTBot
User-agent: OAI-SearchBot
User-agent: ChatGPT-User
User-agent: ClaudeBot
User-agent: Claude-SearchBot
User-agent: Claude-User
User-agent: PerplexityBot
User-agent: Perplexity-User
User-agent: Google-Extended
User-agent: Applebot-Extended
User-agent: Bingbot
User-agent: Yeti
User-agent: Daumoa
Allow: /

Sitemap: {SITE}sitemap.xml
"""


def run():
    today = datetime.now(KST).strftime('%Y-%m-%d')
    D = J('data', {}) or {}
    year = max([e['year'] for e in D.get('items', [])] or [int(today[:4])])
    canon = products_page(today, year)
    llms_txt(today, year)
    open(os.path.join(R, 'robots.txt'), 'w', encoding='utf-8').write(ROBOTS.replace('{SITE}', SITE))
    sp = os.path.join(R, 'sitemap.xml')
    sm = open(sp, encoding='utf-8').read()
    if canon not in sm:
        sm = sm.replace('</urlset>', f'  <url><loc>{E(canon)}</loc><lastmod>{today}</lastmod></url>\n</urlset>')
        open(sp, 'w', encoding='utf-8').write(sm)
    print('products/ · llms.txt · robots.txt')


if __name__ == '__main__':
    run()
