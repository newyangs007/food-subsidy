# -*- coding: utf-8 -*-
"""JSON 데이터와 app.js를 index.html 한 파일에 내장하고, 최종 업데이트 시각을 주석·메타·화면에 기록"""
import json, os
from datetime import datetime, timezone, timedelta
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KST = timezone(timedelta(hours=9))
def J(n):
    try: return json.load(open(os.path.join(R, n + '.json'), encoding='utf-8'))
    except Exception: return None
emb = {k: J(k) for k in ['data', 'products', 'candidates', 'geo', 'regions', 'keywords', 'coverage', 'bestshops', 'link_check', 'site_check', 'gov_posts', 'coupang']}
if emb['regions']: emb['regions'] = {k: v for k, v in emb['regions'].items() if k != 'poly'}
now = datetime.now(KST).strftime('%Y-%m-%d %H:%M')
ver = (emb['data'] or {}).get('updated_at', '')[:16].replace('T', ' ')
col = ((emb['coverage'] or {}).get('updated_at') or '')[:16].replace('T', ' ') or '첫 실행 대기'
t = open(os.path.join(R, 'src/index.template.html'), encoding='utf-8').read()
app = open(os.path.join(R, 'src/app.js'), encoding='utf-8').read()
js = json.dumps(emb, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
comment = (f"<!--\n  전국 음식물처리기 보조금 대동여지도\n  최종 업데이트(페이지 생성): {now} KST\n  공고 데이터 검증: {ver} KST\n"
           f"  자동 점검(2시간 주기): {col}\n  점검 대상: 전국 {(emb['regions'] or {}).get('count','')}개 기초지자체 × 연관검색어 사전(keywords.json)\n-->")
t = t.replace('<!DOCTYPE html>\n', '<!DOCTYPE html>\n' + comment + '\n', 1)
t = t.replace('<meta charset="utf-8">', f'<meta charset="utf-8">\n<meta name="last-updated" content="{now} KST">', 1)
t = t.replace('/*__LASTUPD__*/', f'{now} (KST)')
t = t.replace('/*__APP__*/', '<script>\n' + app + '\n</script>')
t = t.replace('/*__EMBED__*/', js)
# 검색 노출: 지역별 정적 페이지·사이트맵·RSS 생성 후, 메인에 지역 링크·연도·설명·구조화 데이터 반영
import sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_pages
pg = build_pages.run()
import build_extra; build_extra.run()   # 인증 제품 페이지·llms.txt·robots.txt (AI 검색용)
desc = (f"전국 {pg['n_reg']}개 시·군·구의 {pg['year']}년 음식물처리기(가정용 소형감량기) 구매 보조금 공고를 지도와 지역 검색으로 찾습니다. "
        f"현재 접수 중 {pg['n_on']}곳 · 지원금·신청기간·대상·서류·전화번호·공고 원문 링크 제공.")
FAQ = [
    ('음식물처리기 보조금은 얼마나 받을 수 있나요?', '지자체마다 다르며 보통 구매가의 30~80%, 최대 20만~70만원 수준입니다. 거주 지역 공고문의 지원 비율과 상한액을 확인하세요.'),
    ('어떤 음식물처리기가 보조금 대상인가요?', '환경표지·K마크·Q마크·단체표준 등 품질인증과 KC 안전인증을 받은 가정용 감량기로, 지자체가 공고에 첨부한 인증제품 목록에 있어야 합니다. 디스포저·렌탈·중고는 제외됩니다.'),
    ('음식물처리기를 먼저 사도 보조금을 받을 수 있나요?', "'선정 후 구매' 방식인 지역은 먼저 사면 지원받지 못합니다. 공고문의 구매 인정일과 신청 순서를 꼭 확인하세요."),
    ('음식물처리기 보조금 공고는 언제 나오나요?', '대부분 1~3월에 그해 사업 공고가 나오고, 예산이 남은 지역은 하반기에 추가 모집을 합니다. 예산이 소진되면 기간 중이라도 조기 마감됩니다.'),
    ('보조금 신청에 필요한 서류는 무엇인가요?', '보통 신청서, 주민등록등본, 구매 영수증, 설치 사진, 통장 사본이 필요합니다. 일부 지역은 사용 실적 제출과 2년 내 처분 시 환수 조건이 있으니 공고문을 확인하세요.'),
]
import html as _h
faq_html = ''.join(f'<details{" open" if i == 0 else ""}><summary>{_h.escape(q)}</summary><p>{_h.escape(a)}</p></details>' for i, (q, a) in enumerate(FAQ))
ld = [{'@context': 'https://schema.org', '@type': 'WebSite', 'name': '전국 음식물처리기 보조금 대동여지도',
       'url': build_pages.SITE, 'inLanguage': 'ko-KR', 'description': desc},
      {'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [
        {'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in FAQ]}]
t = t.replace('/*__YEAR__*/', str(pg['year'])).replace('/*__DESC__*/', desc.replace('"', '&quot;'))
t = t.replace('/*__LD__*/', json.dumps(ld, ensure_ascii=False).replace('</', '<\\/'))
t = t.replace('/*__RLINKS__*/', pg['links']).replace('/*__FAQ__*/', faq_html)
open(os.path.join(R, 'index.html'), 'w', encoding='utf-8').write(t)
print('index.html', os.path.getsize(os.path.join(R, 'index.html')), now)
