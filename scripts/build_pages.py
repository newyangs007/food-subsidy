# -*- coding: utf-8 -*-
"""검색 노출용 정적 페이지 생성 — 지역별 보조금 페이지 · 사이트맵 · RSS

메인 화면은 자바스크립트로 그려지기 때문에 검색 로봇(특히 네이버)이 내용을 거의 읽지 못합니다.
그래서 공고가 있는 시·도와 시·군·구마다 글자로 된 HTML 페이지를 따로 만듭니다.

  r/index.html                 전국 지역별 목록
  r/<시도>/index.html           시·도 페이지 (예: r/서울/)
  r/<시도>/<시군구>/index.html   시·군·구 페이지 (예: r/서울/강남구/)
  sitemap.xml, rss.xml

scripts/build_html.py 가 index.html 을 만들 때 함께 실행되므로 2시간 자동 점검마다 새로 만들어집니다.
"""
import html, json, os, re, shutil, urllib.parse
from datetime import datetime, timezone, timedelta, date

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KST = timezone(timedelta(hours=9))
SITE = 'https://newyangs007.github.io/food-subsidy/'
NAME = '전국 음식물처리기 보조금 대동여지도'
OUT = os.path.join(R, 'r')
E = lambda s: html.escape(str(s if s is not None else ''), quote=True)


def J(n, default=None):
    try:
        return json.load(open(os.path.join(R, n + '.json'), encoding='utf-8'))
    except Exception:
        return default


def url(*parts):
    """사이트 기준 절대 주소(한글은 퍼센트 인코딩)"""
    p = '/'.join(urllib.parse.quote(x) for x in parts if x)
    return SITE + (p + '/' if p else '')


def HOME(depth):
    """사이트 첫 화면으로 가는 상대 주소 (depth = 사이트 루트에서 몇 단계 아래인지: r/=1, r/시도/=2, r/시도/시군구/=3)"""
    return '../' * depth


def rel(depth, *parts):
    """지역 페이지(r/...)로 가는 상대 주소"""
    p = '/'.join(urllib.parse.quote(x) for x in ('r',) + parts if x)
    return HOME(depth) + p + '/'


# ── 공고 상태 (src/app.js status() 와 같은 규칙) ──
def days(a, b):
    return (date.fromisoformat(b) - date.fromisoformat(a)).days


def status(e, today):
    if e.get('closed'):
        return 'off'
    if e.get('start') and e['start'] > today:
        return 'soon'
    if e.get('end') and e['end'] < today:
        return 'off'
    if not e.get('end') and e.get('start') and days(e['start'], today) > 60:
        return 'off'
    return 'on'


ST = {'on': ('접수 중', '#059669'), 'soon': ('접수 예정', '#D97706'), 'off': ('마감', '#64748B')}


def ko_date(s):
    if not s:
        return ''
    y, m, d = s[:10].split('-')
    return f'{int(y)}.{int(m)}.{int(d)}.'


def period(e):
    s, t = e.get('start'), e.get('end')
    if s and t:
        return f'{ko_date(s)} ~ {ko_date(t)}'
    if s:
        return f'{ko_date(s)}부터 (예산 소진 시 마감)'
    return '공고문 확인'


def amount(e):
    if e.get('max') is None:
        return '공고문 확인'
    a = f"최대 {e['max']:g}만원"
    return f"구매가의 {e['rate']}% · {a}" if e.get('rate') else a


CSS = """
*{box-sizing:border-box}body{margin:0;font-family:"Noto Sans KR",-apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo","Malgun Gothic",sans-serif;color:#0F172A;background:#F6F7F9;line-height:1.65;-webkit-text-size-adjust:100%}
a{color:#0F172A}.w{max-width:860px;margin:0 auto;padding:18px 16px 40px}
.top{display:flex;align-items:center;gap:8px;font-weight:800;text-decoration:none;font-size:15px;margin-bottom:10px}
.top i{width:26px;height:26px;border-radius:8px;background:#E11D48;display:grid;place-items:center;color:#fff;font-style:normal;font-size:13px}
.bc{font-size:12.5px;color:#64748B;margin:0 0 6px}.bc a{color:#64748B}
h1{font-size:25px;line-height:1.35;margin:4px 0 6px;letter-spacing:-.02em}h2{font-size:18px;margin:0 0 10px;letter-spacing:-.01em}h3{font-size:15.5px;margin:0 0 8px}
.lead{color:#334155;margin:0 0 16px;font-size:15px}
.card{background:#fff;border:1px solid #E2E8F0;border-radius:14px;padding:16px;margin:0 0 14px}
.st{display:inline-block;font-size:12px;font-weight:800;color:#fff;border-radius:6px;padding:2px 8px;vertical-align:2px;margin-right:6px}
table{width:100%;border-collapse:collapse;font-size:14.5px}th,td{text-align:left;vertical-align:top;padding:8px 6px;border-top:1px solid #EEF2F6}th{width:96px;color:#475569;font-weight:700;white-space:nowrap}
tr:first-child th,tr:first-child td{border-top:0}
.btn{display:inline-block;background:#E11D48;color:#fff;text-decoration:none;font-weight:700;border-radius:10px;padding:9px 14px;font-size:14px;margin:4px 6px 0 0}.btn.g{background:#0F172A}.btn.l{background:#fff;color:#0F172A;border:1px solid #CBD5E1}
ul.ck{margin:0;padding-left:18px}ul.ck li{margin:3px 0}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:8px}
.grid a{display:block;background:#fff;border:1px solid #E2E8F0;border-radius:10px;padding:9px 11px;text-decoration:none;font-size:14px}.grid a b{display:block}.grid a span{font-size:12px;color:#64748B}
.grid a.on{border-color:#059669}.grid a.on span{color:#059669;font-weight:700}
.pr{display:grid;grid-template-columns:repeat(auto-fill,minmax(160px,1fr));gap:10px}
.pr a{display:flex;flex-direction:column;background:#fff;border:1px solid #E2E8F0;border-radius:12px;text-decoration:none;overflow:hidden}
.pr img{width:100%;aspect-ratio:1/1;object-fit:contain;background:#F8FAFC}.pr div{padding:8px 10px 10px;font-size:13px}.pr b{display:block;font-size:15px;margin-top:3px}
.disc{font-size:12px;color:#64748B;margin:8px 0 0}
details{border-top:1px solid #EEF2F6;padding:10px 0}details:first-of-type{border-top:0}summary{font-weight:700;cursor:pointer}details p{margin:6px 0 0;color:#334155}
footer{font-size:12px;color:#64748B;margin-top:20px}
@media(max-width:600px){h1{font-size:21px}th{width:78px}}
"""


def page(depth, title, desc, canon, body, crumbs, ld_extra=(), og_type='article'):
    bl = {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': i + 1, 'name': n, 'item': u} for i, (n, u) in enumerate(crumbs)]}
    lds = ''.join('<script type="application/ld+json">' + json.dumps(x, ensure_ascii=False).replace('</', '<\\/') + '</script>\n'
                  for x in [bl, *ld_extra])
    bc = ' › '.join(f'<a href="{E(HOME(depth) + u[len(SITE):]) if u.startswith(SITE) else E(u)}">{E(n)}</a>' if i < len(crumbs) - 1 else E(n)
                    for i, (n, u) in enumerate(crumbs))
    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(title)}</title>
<meta name="description" content="{E(desc)}">
<link rel="canonical" href="{E(canon)}">
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="{E(NAME)}">
<meta property="og:locale" content="ko_KR">
<meta property="og:title" content="{E(title)}">
<meta property="og:description" content="{E(desc)}">
<meta property="og:url" content="{E(canon)}">
<meta property="og:image" content="{SITE}og.png">
<meta name="twitter:card" content="summary_large_image">
<link rel="alternate" type="application/rss+xml" title="{E(NAME)} 새 공고" href="{SITE}rss.xml">
<style>{CSS}</style>
{lds}</head>
<body><div class="w">
<a class="top" href="{HOME(depth)}"><i>◎</i>{E(NAME)}</a>
<nav class="bc" aria-label="위치">{bc}</nav>
{body}
<footer>이 사이트는 정부 공식 사이트가 아닙니다. 지원 여부·금액·서류는 반드시 해당 지자체 공고문과 담당 부서에서 최종 확인하세요. 지자체 예산이 소진되면 접수가 조기 마감될 수 있습니다.<br>
페이지 갱신 {E(datetime.now(KST).strftime('%Y-%m-%d %H:%M'))} (KST) · 2시간마다 자동 점검 · <a href="{HOME(depth)}">지도에서 전국 현황 보기</a> · <a href="{rel(depth)}">지역별 목록</a><br>운영 Jake · <a href="/about.html">운영자 소개</a> · <a href="/contact.html">문의</a> · <a href="/privacy.html">전체 개인정보처리방침</a></footer>
</div></body></html>
"""


def products_block(depth, coupang, n=4):
    it = [x for x in (coupang or {}).get('items', []) if re.match(r'^https://(link\.coupang\.com|coupa\.ng)/', x.get('url', ''))][:n]
    if not it:
        return ''
    cards = ''.join(
        f'<a href="{E(x["url"])}" target="_blank" rel="sponsored nofollow noopener">'
        + (f'<img src="{E(x["image"])}" alt="{E(x["brand"] + " " + x["model"])}" loading="lazy" referrerpolicy="no-referrer">' if re.match(r'^https://[a-z0-9.-]*coupangcdn\.com/', x.get('image', '')) else '')
        + f'<div>{E(x["brand"])} · {E(x.get("cert", ""))}<b>{(format(int(x["price"]), ",") + "원") if x.get("price") else "가격 확인"}</b>{E(x["name"][:40])}</div></a>'
        for x in it)
    return f"""<section class="card"><h2>쿠팡에서 잘 팔리는 보조금 대상 제품</h2>
<p style="margin:0 0 10px;font-size:13.5px;color:#475569">지자체 인증 목록(환경표지·K마크·Q마크 등)에 있는 모델 중 쿠팡에서 많이 팔리는 제품입니다. 지역마다 인정 목록이 다를 수 있으니 공고문의 인증제품 목록을 꼭 확인하세요.</p>
<div class="pr">{cards}</div>
<p class="disc">{E((coupang or {}).get('disclosure') or '이 영역은 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.')}</p>
<a class="btn l" href="{HOME(depth)}#products">인증 제품 전체 목록 보기</a></section>"""


STEPS = """<section class="card"><h2>신청 전 꼭 확인할 4가지</h2><ul class="ck">
<li><b>공고 확인</b> — 내 주소지 시·군·구 공고의 신청기간과 예산 소진 여부를 먼저 확인하세요.</li>
<li><b>구매 순서</b> — '선정 후 구매' 지역은 먼저 사면 지원받지 못합니다. 공고의 구매 인정일을 확인하세요.</li>
<li><b>인증 제품</b> — 품질인증(단체표준·환경표지·K마크·Q마크) + KC 안전인증 제품만 해당되며, 디스포저(하수구 배출형)·렌탈·중고는 제외됩니다.</li>
<li><b>서류·사후관리</b> — 신청서·주민등록등본·영수증·설치사진·통장사본 등이 필요하고, 일부 지역은 사용실적 제출과 2년 내 처분 시 환수 조건이 있습니다.</li></ul></section>"""


def entry_card(e, today, full):
    s = status(e, today)
    lab, col = ST[s]
    rows = [('지원금', amount(e)), ('신청기간', period(e))]
    if e.get('round'):
        rows.append(('구분', e['round']))
    if e.get('target'):
        rows.append(('지원 대상', e['target']))
    if e.get('docs'):
        rows.append(('제출 서류', e['docs']))
    if e.get('how'):
        rows.append(('신청 방법', e['how']))
    tel = re.sub(r'[^0-9]', '', e.get('phone') or '')
    contact = ' '.join(x for x in [e.get('dept') or '', (f'<a href="tel:{tel}">{E(e["phone"])}</a>' if tel else '')] if x)
    if contact:
        rows.append(('문의', contact))
    if e.get('notice'):
        rows.append(('공고', e['notice'] + (f' (게시 {ko_date(e["posted"])})' if e.get('posted') else '')))
    tr = ''.join(f'<tr><th>{E(k)}</th><td>{v if k == "문의" else E(v)}</td></tr>' for k, v in rows)
    btns = ''
    if e.get('url'):
        btns += f'<a class="btn" href="{E(e["url"])}" target="_blank" rel="noopener">{E(e.get("url_kind") or "공고문")} 원문 보기</a>'
    if e.get('home'):
        btns += f'<a class="btn l" href="{E(e["home"])}" target="_blank" rel="noopener">{E(full)} 누리집</a>'
    return f'<section class="card"><h2><span class="st" style="background:{col}">{lab}</span>{E(e["year"])}년 {E(e.get("round") or "음식물처리기 구매 지원")}</h2><table>{tr}</table><div style="margin-top:8px">{btns}</div></section>'


def run():
    D = J('data', {}) or {}
    items = D.get('items') or []
    sido_full = dict(D.get('sido') or [])
    coupang = J('coupang', {})
    now = datetime.now(KST)
    today = now.strftime('%Y-%m-%d')
    year = max([e['year'] for e in items] or [now.year])

    by = {}
    for e in items:
        by.setdefault(e['sido'], {}).setdefault(e['sigungu'], []).append(e)
    for s in by:
        for g in by[s]:
            by[s][g].sort(key=lambda e: (-e['year'], {'on': 0, 'soon': 1, 'off': 2}[status(e, today)], e.get('start') or ''), reverse=False)

    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    pages = []   # (abs_url, lastmod)

    def lastmod(es):
        return max([(e.get('verified_at') or e.get('posted') or today)[:10] for e in es] + ['2026-01-01'])

    def write(parts, text):
        d = os.path.join(OUT, *parts)
        os.makedirs(d, exist_ok=True)
        open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write(text)

    sido_order = [s for s, _ in (D.get('sido') or [])]
    home_crumb = (NAME, SITE)
    list_crumb = ('지역별 보조금', url('r'))

    # ── 시·군·구 페이지 ──
    for s in sido_order:
        for g, es in sorted((by.get(s) or {}).items()):
            full = f'{s} {g}'
            cur = [e for e in es if e['year'] == max(x['year'] for x in es)]
            e0 = sorted(cur, key=lambda e: {'on': 0, 'soon': 1, 'off': 2}[status(e, today)])[0]
            st0 = ST[status(e0, today)][0]
            y0 = e0['year']
            title = f'{full} 음식물처리기 보조금 {y0} — 지원금·신청기간·신청방법'
            desc = (f'{full} {y0}년 음식물처리기(가정용 소형감량기) 구매 보조금: {amount(e0)}, 신청기간 {period(e0)} ({st0}). '
                    f'지원 대상·제출 서류·신청 방법·담당 부서 전화번호와 공고 원문 링크를 정리했습니다.')[:155]
            lead = (f'{E(full)}의 {y0}년 음식물처리기 구매 보조금은 <b>{E(amount(e0))}</b>이고, '
                    f'신청기간은 <b>{E(period(e0))}</b>입니다. 현재 상태: <b>{E(st0)}</b> ({E(ko_date(today))} 기준).'
                    + (' 다음 공고(보통 1~3월)가 나오면 이 페이지에 자동으로 반영됩니다.' if status(e0, today) == 'off' else ''))
            others = sorted((by.get(s) or {}).keys())
            near = ''.join(
                f'<a href="{rel(3, s, x)}" class="{"on" if any(status(z, today) == "on" for z in by[s][x]) else ""}"><b>{E(x)}</b><span>{E("접수 중" if any(status(z, today) == "on" for z in by[s][x]) else "공고 정보")}</span></a>'
                for x in others if x != g)
            faq = [
                (f'{full} 음식물처리기 보조금은 얼마인가요?', f'{y0}년 공고 기준 {amount(e0)}입니다. 정확한 금액과 산정 방식은 공고문에서 확인하세요.'),
                (f'{full} 음식물처리기 보조금 신청기간은 언제인가요?', f'{period(e0)}입니다. 예산이 소진되면 조기 마감될 수 있습니다. ({ko_date(today)} 기준 {st0})'),
                (f'{full}에서는 어떤 음식물처리기를 사야 지원받을 수 있나요?', '환경표지·K마크·Q마크·단체표준 등 품질인증과 KC 안전인증을 받은 가정용 감량기여야 하며, 지자체가 공고에 첨부한 인증제품 목록에 있어야 합니다. 디스포저·렌탈·중고는 제외됩니다.'),
                (f'{full} 음식물처리기 보조금은 어디에 신청하나요?', (e0.get('how') or '공고문에 안내된 방법으로 신청합니다.') + (f' 문의: {e0.get("dept", "")} {e0.get("phone", "")}'.rstrip() if e0.get('phone') else '')),
            ]
            faq_ld = {'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [
                {'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in faq]}
            faq_html = ''.join(f'<details{" open" if i == 0 else ""}><summary>{E(q)}</summary><p>{E(a)}</p></details>' for i, (q, a) in enumerate(faq))
            body = (f'<h1>{E(full)} 음식물처리기 보조금 ({y0}년)</h1><p class="lead">{lead}</p>'
                    + ''.join(entry_card(e, today, g) for e in es)
                    + f'<a class="btn g" href="{HOME(3)}?r={urllib.parse.quote(s + "|" + g)}#subsidy">지도에서 {E(g)} 실시간 현황 보기</a><div style="height:14px"></div>'
                    + STEPS + products_block(3, coupang)
                    + f'<section class="card"><h2>자주 묻는 질문</h2>{faq_html}</section>'
                    + (f'<section class="card"><h2>{E(sido_full.get(s, s))} 다른 지역 보조금</h2><div class="grid">{near}</div></section>' if near else ''))
            canon = url('r', s, g)
            write([s, g], page(3, title, desc, canon, body,
                               [home_crumb, list_crumb, (sido_full.get(s, s), url('r', s)), (g, canon)], [faq_ld]))
            pages.append((canon, lastmod(es)))

    # ── 시·도 페이지 ──
    for s in sido_order:
        gs = by.get(s)
        if not gs:
            continue
        on = [g for g in gs if any(status(e, today) == 'on' for e in gs[g])]
        y0 = max(e['year'] for g in gs for e in gs[g])
        title = f'{sido_full.get(s, s)} 음식물처리기 보조금 {y0} — 시·군·구별 지원금·신청기간'
        desc = f'{sido_full.get(s, s)} {len(gs)}개 시·군·구의 {y0}년 음식물처리기 구매 보조금 공고(지원금·신청기간·신청방법)를 한곳에 모았습니다. 현재 접수 중 {len(on)}곳.'
        rows = ''.join(
            f'<tr><th><a href="{rel(2, s, g)}">{E(g)}</a></th><td>{E(amount(es[0]))}<br><span style="font-size:13px;color:#64748B">{E(period(es[0]))}</span></td><td><span class="st" style="background:{ST[status(es[0], today)][1]}">{ST[status(es[0], today)][0]}</span></td></tr>'
            for g, es in sorted(gs.items(), key=lambda kv: ({'on': 0, 'soon': 1, 'off': 2}[status(kv[1][0], today)], kv[0])))
        body = (f'<h1>{E(sido_full.get(s, s))} 음식물처리기 보조금 ({y0}년)</h1>'
                f'<p class="lead">{E(sido_full.get(s, s))}에서 음식물처리기 구매 보조금 공고를 낸 시·군·구 {len(gs)}곳입니다. 현재 접수 중 <b>{len(on)}곳</b> ({E(ko_date(today))} 기준). 지역을 누르면 지원 대상·서류·신청 방법·전화번호를 볼 수 있습니다.</p>'
                f'<section class="card"><table>{rows}</table></section>'
                f'<a class="btn g" href="{HOME(2)}?r={urllib.parse.quote(s)}#subsidy">지도에서 {E(s)} 현황 보기</a><div style="height:14px"></div>'
                + STEPS + products_block(2, coupang))
        canon = url('r', s)
        write([s], page(2, title, desc, canon, body, [home_crumb, list_crumb, (sido_full.get(s, s), canon)]))
        pages.append((canon, max(lastmod(es) for es in gs.values())))

    # ── 전국 지역별 목록 ──
    blocks = ''
    for s in sido_order:
        gs = by.get(s)
        if not gs:
            continue
        links = ''.join(f'<a href="{rel(1, s, g)}" class="{"on" if any(status(e, today) == "on" for e in es) else ""}"><b>{E(g)}</b><span>{E("접수 중" if any(status(e, today) == "on" for e in es) else amount(es[0]))}</span></a>'
                        for g, es in sorted(gs.items()))
        blocks += f'<section class="card"><h2><a href="{rel(1, s)}">{E(sido_full.get(s, s))}</a> <span style="font-size:13px;color:#64748B;font-weight:500">{len(gs)}곳</span></h2><div class="grid">{links}</div></section>'
    n_on = sum(1 for s in by for g in by[s] if any(status(e, today) == 'on' for e in by[s][g]))
    title = f'음식물처리기 보조금 {year} 지역별 모음 — 전국 시·군·구 지원금·신청기간'
    desc = f'전국 {sum(len(v) for v in by.values())}개 시·군·구의 {year}년 음식물처리기(가정용 소형감량기) 구매 보조금 공고를 지역별로 정리했습니다. 현재 접수 중 {n_on}곳.'
    body = (f'<h1>음식물처리기 보조금 지역별 모음 ({year}년)</h1><p class="lead">지자체 누리집 공고로 확인한 전국 시·군·구 음식물처리기 구매 보조금입니다. 현재 접수 중 <b>{n_on}곳</b> ({E(ko_date(today))} 기준).</p>'
            + blocks + STEPS)
    canon = url('r')
    open(os.path.join(OUT, 'index.html'), 'w', encoding='utf-8').write(page(1, title, desc, canon, body, [home_crumb, ('지역별 보조금', canon)], og_type='website'))
    pages.insert(0, (canon, today))

    # ── 사이트맵 ──
    sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
          f'  <url><loc>{SITE}</loc><lastmod>{today}</lastmod><changefreq>daily</changefreq><priority>1.0</priority></url>']
    for u, lm in pages:
        sm.append(f'  <url><loc>{E(u)}</loc><lastmod>{lm}</lastmod></url>')
    sm.append('</urlset>')
    open(os.path.join(R, 'sitemap.xml'), 'w', encoding='utf-8').write('\n'.join(sm) + '\n')

    # ── RSS (최근 게시된 공고 30건 → 지역 페이지) ──
    recent = sorted([e for e in items if e.get('posted')], key=lambda e: e['posted'], reverse=True)[:30]
    def rfc(d):
        return datetime.fromisoformat(d[:10]).replace(hour=9, tzinfo=KST).strftime('%a, %d %b %Y %H:%M:%S +0900')
    rss_items = ''.join(
        f'<item><title>{E(e["sido"] + " " + e["sigungu"] + " 음식물처리기 보조금 " + str(e["year"]) + (" " + e["round"] if e.get("round") else ""))}</title>'
        f'<link>{E(url("r", e["sido"], e["sigungu"]))}</link><guid isPermaLink="false">{E(e["id"] + "-" + e["posted"])}</guid>'
        f'<pubDate>{rfc(e["posted"])}</pubDate><description>{E(amount(e) + " · 신청기간 " + period(e))}</description></item>'
        for e in recent)
    rss = (f'<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel><title>{E(NAME)}</title><link>{SITE}</link>'
           f'<description>전국 지자체 음식물처리기 보조금 새 공고</description><language>ko</language>'
           f'<lastBuildDate>{now.strftime("%a, %d %b %Y %H:%M:%S +0900")}</lastBuildDate>{rss_items}</channel></rss>\n')
    open(os.path.join(R, 'rss.xml'), 'w', encoding='utf-8').write(rss)

    # ── 메인(index.html)에 넣을 지역 바로가기(검색 로봇이 따라갈 수 있는 일반 링크) ──
    frag = ''
    for s in sido_order:
        gs = by.get(s)
        if not gs:
            continue
        frag += (f'<div class="rl-g"><a class="rl-s" href="r/{urllib.parse.quote(s)}/">{E(sido_full.get(s, s))}</a>'
                 + ''.join(f'<a href="r/{urllib.parse.quote(s)}/{urllib.parse.quote(g)}/">{E(g)}</a>' for g in sorted(gs)) + '</div>')
    # 지금 접수 중·접수 예정인 지역을 글자로 요약(검색 로봇·AI가 메인에서 바로 읽을 수 있게)
    def cur0(es):
        y = max(x['year'] for x in es)
        return sorted([e for e in es if e['year'] == y], key=lambda e: {'on': 0, 'soon': 1, 'off': 2}[status(e, today)])[0]
    live = [(s, g, cur0(es)) for s in sido_order for g, es in sorted((by.get(s) or {}).items())]
    on_l = [x for x in live if status(x[2], today) == 'on']
    soon_l = [x for x in live if status(x[2], today) == 'soon']
    def li(s, g, e):
        return (f'<li><a href="r/{urllib.parse.quote(s)}/{urllib.parse.quote(g)}/">{E(s)} {E(g)}</a> — '
                f'{E(amount(e))} · 신청기간 {E(period(e))}</li>')
    summ = (f'<div class="rl-sum"><p><b>{E(ko_date(today))} 기준</b> 음식물처리기 보조금 접수 중 {len(on_l)}곳'
            + (f' · 접수 예정 {len(soon_l)}곳' if soon_l else '') + '</p>')
    if on_l:
        summ += '<h3>지금 접수 중</h3><ul>' + ''.join(li(*x) for x in on_l) + '</ul>'
    if soon_l:
        summ += '<h3>접수 예정</h3><ul>' + ''.join(li(*x) for x in soon_l) + '</ul>'
    if not on_l and not soon_l:
        summ += '<p>현재 접수 중인 공고가 없습니다. 지자체 공고는 보통 1~3월에 새로 나옵니다.</p>'
    summ += '</div>'
    frag = summ + frag

    print(f'지역 페이지 {len(pages)}개 · sitemap.xml · rss.xml')
    return {'links': frag, 'year': year, 'n_on': n_on, 'n_reg': sum(len(v) for v in by.values())}


if __name__ == '__main__':
    run()
