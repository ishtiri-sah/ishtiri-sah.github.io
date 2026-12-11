# -*- coding: utf-8 -*-
"""Build pages for ishtiri-sah from the live templates (c01 comparison, p01 guide).

Every page reuses the real head/header/footer of the live site so the design
cannot drift. Content comes from build/content_*.py modules.
"""
import re, os, json, glob

import os as _os; ROOT = _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
import html as html_mod
import content_seo
import content_keyword
import content_live_schema
import content_live_dates

SITE = 'https://ishtiri-sah.github.io'

C1 = open(os.path.join(ROOT, 'c01.html'), encoding='utf-8').read()
P1 = open(os.path.join(ROOT, 'p01.html'), encoding='utf-8').read()


def split_tpl(tpl):
    i = tpl.index('<div class="wrap"><div class="pagegrid">')
    head = tpl[:i]
    j = tpl.index('<footer class="f">')
    foot = tpl[j:]
    return head, foot


HEAD, FOOT = split_tpl(C1)


def esc(s):
    return (s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
             .replace('"', '&quot;'))


def head(title, desc, url, ogimg, headline, pubdate, moddate, crumbs, artdesc=None):
    h = HEAD
    h = re.sub(r'<title>.*?</title>', '<title>' + esc(title) + '</title>', h, count=1, flags=re.S)
    h = re.sub(r'<meta name="description" content="[^"]*">',
               '<meta name="description" content="' + esc(desc) + '">', h, count=1)
    h = re.sub(r'<link rel="canonical" href="[^"]*">',
               '<link rel="canonical" href="' + url + '">', h, count=1)
    h = re.sub(r'<meta property="og:title" content="[^"]*">',
               '<meta property="og:title" content="' + esc(title) + '">', h, count=1)
    h = re.sub(r'<meta property="og:description" content="[^"]*">',
               '<meta property="og:description" content="' + esc(desc) + '">', h, count=1)
    h = re.sub(r'<meta property="og:url" content="[^"]*">',
               '<meta property="og:url" content="' + url + '">', h, count=1)
    h = re.sub(r'<meta property="og:image" content="[^"]*">',
               '<meta property="og:image" content="' + ogimg + '">', h, count=1)
    h = re.sub(r'<meta name="twitter:title" content="[^"]*">',
               '<meta name="twitter:title" content="' + esc(title) + '">', h, count=1)
    h = re.sub(r'<meta name="twitter:description" content="[^"]*">',
               '<meta name="twitter:description" content="' + esc(desc) + '">', h, count=1)
    h = re.sub(r'<meta name="twitter:image" content="[^"]*">',
               '<meta name="twitter:image" content="' + ogimg + '">', h, count=1)

    art = {
        "@context": "https://schema.org", "@type": "Article",
        "headline": headline, "description": (artdesc or desc), "inLanguage": "ar",
        "datePublished": pubdate, "dateModified": moddate,
        "mainEntityOfPage": {"@type": "WebPage", "@id": url},
        "image": [ogimg],
        "author": {"@type": "Organization", "name": "اشتري صح", "url": SITE + "/"},
        "publisher": {"@type": "Organization", "name": "اشتري صح",
                      "logo": {"@type": "ImageObject", "url": SITE + "/img/brand-mark.png"}},
    }
    bc = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n, "item": u}
        for i, (n, u) in enumerate(crumbs)]}
    blocks = ['<script type="application/ld+json">' + json.dumps(art, ensure_ascii=False) + '</script>',
              '<script type="application/ld+json">' + json.dumps(bc, ensure_ascii=False) + '</script>']
    h = h[:h.index('<header class="top">')]
    parts = re.split(r'<script type="application/ld\+json">.*?</script>', h, flags=re.S)
    assert len(parts) == 3, len(parts)
    h = parts[0] + blocks[0] + parts[1] + blocks[1] + parts[2]
    return h


NAVCUR = {
    'home': 'أجهزة منزلية', 'kitchen': 'أجهزة المطبخ', 'heating': 'التدفئة والسخانات',
    'phones': 'موبايلات', 'comps': 'مقارنات', 'care': 'العناية الشخصية',
}


def header(navcur):
    """Header + nav bar, taken from the live page with the current-section label set."""
    i = HEAD.index('<header class="top">')
    hdr = HEAD[i:]
    hdr = re.sub(r'<span class="navcur">.*?</span>',
                 '<span class="navcur">' + navcur + '</span>', hdr, count=1, flags=re.S)
    return hdr


def _seo(meta):
    """Search-intent overrides from content_seo (single source, applied at build time)."""
    o = content_seo.SEO.get(meta['slug'])
    if not o:
        return meta['title'], meta['desc'], meta['h1']
    t, d, h = o
    return t + ' | اشتري صح', d, (h or meta['h1'])


def _faq_block(meta, body):
    """Insert the page's extra FAQ block before the author card, if it has one."""
    pairs = content_seo.FAQ.get(meta['slug'])
    if not pairs or 'الأسئلة الشائعة' in body:
        return body
    block = '<h2>الأسئلة الشائعة</h2>\n' + ''.join('<p><b>%s</b> %s</p>\n' % (q, a) for q, a in pairs)
    for anchor in ('<div class="author">', '<aside', '<div class="related">'):
        if anchor in body:
            return body.replace(anchor, block + anchor, 1)
    return body



def _kw_block(slug, body):
    """Search-intent section + question, from content_keyword. The section sits just
    before the FAQ and the question joins the visible FAQ list, so the FAQPage schema
    generated from that list includes it automatically."""
    e = content_keyword.KW.get(slug)
    if not e:
        return body
    sec = '<h2>%s</h2>\n%s\n' % (e['h2'], e['html'])
    qa = '<p><b>%s</b> %s</p>\n' % e['faq']
    i = body.find('<h2>الأسئلة الشائعة</h2>')
    if i > 0:
        j = body.find('<h2', i + 10)
        k = body.find('<div class="related"', i)
        a = body.find('<div class="author">', i)
        end = min([x for x in (j, k, a) if x > 0] or [len(body)])
        body = body[:end] + qa + body[end:]
        return body[:i] + sec + body[i:]
    a = body.find('<div class="author">')
    if a > 0:
        return body[:a] + sec + '<h2>الأسئلة الشائعة</h2>\n' + qa + body[a:]
    return body + sec + qa



def _price_link(slug, body):
    """Pointer from a guide or comparison to the price pages of the same category."""
    e = content_keyword.PRICE_LINK.get(slug)
    if not e or ('href="%s"' % e[0]) in body:
        return body
    line = '<p>وعندنا في قسم الأسعار: <a href="%s">%s</a>، والسعر مكتوب بتاريخه مش تقدير.</p>\n' % e
    k = body.rfind('</article>')
    if k < 0:
        k = body.find('<div class="author">')
    return body[:k] + line + body[k:] if k > 0 else body + line


def _structured(body, html, slug=''):
    """FAQPage + ItemList(Product) inserted before </body>.

    Pages listed in content_live_schema replay the exact blocks that are live, so a
    rebuild cannot change a page's schema. Everything else derives the blocks from
    what the page actually shows.
    """
    import json as _json
    live = content_live_schema.LIVE_EXTRA_LD.get(slug)
    if live:
        # A page whose schema is replayed verbatim from live still has to carry any
        # question added to its visible FAQ by content_keyword, so the two never disagree.
        e = content_keyword.KW.get(slug)
        if e:
            want = [e['faq']] + ([e['faq2']] if e.get('faq2') else [])
            out = []
            for x in live:
                try:
                    d = _json.loads(x)
                except Exception:
                    out.append(x)
                    continue
                if isinstance(d, dict) and d.get("@type") == "FAQPage":
                    have = {q.get("name") for q in d.get("mainEntity", [])}
                    for q, a in want:
                        if q not in have:
                            d.setdefault("mainEntity", []).append(
                                {"@type": "Question", "name": q,
                                 "acceptedAnswer": {"@type": "Answer", "text": a}})
                out.append(_json.dumps(d, ensure_ascii=False))
            live = out
        ld = ''.join('<script type="application/ld+json">' + x + '</script>\n' for x in live)
        return html.replace('</body>', ld + '</body>', 1)
    if '"@type": "FAQPage"' in body:
        return html
    blocks = []
    i = body.find('<h2>الأسئلة الشائعة</h2>')
    if i > 0:
        j = body.find('<h2', i + 10)
        k = body.find('<div class="related"', i)
        a = body.find('<div class="author">', i)   # the author card is not a question
        end = min([x for x in (j, k, a) if x > 0] or [len(body)])
        pairs = []
        for m in re.finditer(r'<p><b>(.+?)</b>(.*?)</p>', body[i:end], re.S):
            q = html_mod.unescape(re.sub(r'<[^>]+>', '', m.group(1))).strip()
            a = html_mod.unescape(re.sub(r'<[^>]+>', '', m.group(2))).strip()
            if q and a and len(a) > 20:
                pairs.append((q, a))
        if pairs:
            blocks.append({"@context": "https://schema.org", "@type": "FAQPage",
                           "mainEntity": [{"@type": "Question", "name": q,
                                           "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in pairs]})
    prods = []
    for m in re.finditer(r'<section class="model">(.*?)</section>', body, re.S):
        blk = m.group(1)
        b = re.search(r'<div class="tile"[^>]*>(.*?)</div>', blk, re.S)
        n = re.search(r'<h3>(.*?)</h3>', blk, re.S)
        if n:
            nm = html_mod.unescape(re.sub(r'<[^>]+>', '', n.group(1))).strip()
            br = html_mod.unescape(re.sub(r'<[^>]+>', '', b.group(1))).strip() if b else ''
            prods.append((br, nm))
    if len(prods) >= 2:
        blocks.append({"@context": "https://schema.org", "@type": "ItemList",
                       "itemListElement": [{"@type": "ListItem", "position": i + 1,
                                            "item": {"@type": "Product", "name": n,
                                                     **({"brand": {"@type": "Brand", "name": b}} if b else {})}}
                                           for i, (b, n) in enumerate(prods)]})
    if not blocks:
        return html
    ld = ''.join('<script type="application/ld+json">' + _json.dumps(x, ensure_ascii=False) + '</script>\n' for x in blocks)
    return html.replace('</body>', ld + '</body>', 1)


import content_nowrap
import content_skip


def _nw_h1(h1, slug=''):
    """Keep multi-word Latin model names and number+unit pairs on one line in the H1.

    Only for the pages that were authored that way; other pages keep their plain H1
    so a rebuild reproduces them exactly.
    """
    if slug not in H1_NOWRAP:
        return h1
    h1 = re.sub(r'\b(G20 (?:Max|Lite)|AROE (?:6R395C|6R253H))\b',
                r'<span style="white-space:nowrap">\1</span>', h1)
    h1 = re.sub(r'(\d+ (?:لتر|واط|سم|كجم|دقيقة|سنة|سنين|فولت|هرتز|باسكال|حصان))',
                r'<span style="white-space:nowrap">\1</span>', h1)
    return h1


def _nw_body(body, phrases):
    """Wrap the given phrases in a nowrap span, in text nodes only."""
    if not phrases:
        return body
    pat = re.compile('(' + '|'.join(re.escape(p) for p in sorted(phrases, key=len, reverse=True)) + ')')
    parts = re.split(r'(<[^>]+>)', body)
    for i, p in enumerate(parts):
        if not p or p.startswith('<'):
            continue
        parts[i] = pat.sub(lambda m: '<span style="white-space:nowrap">' + m.group(1) + '</span>', p)
    return ''.join(parts)


AR_MONTHS = {1: 'يناير', 2: 'فبراير', 3: 'مارس', 4: 'أبريل', 5: 'مايو', 6: 'يونيو',
             7: 'يوليو', 8: 'أغسطس', 9: 'سبتمبر', 10: 'أكتوبر', 11: 'نوفمبر', 12: 'ديسمبر'}


def _ar_date(iso):
    y, m, d = iso.split('-')
    return '%d %s %s' % (int(d), AR_MONTHS[int(m)], y)


def _fix_dates(body, slug):
    """Show the page's live publish/update dates, not the date the module was written.

    The live pages were re-stamped from git history after the modules were written, so a
    rebuild would otherwise roll a page's visible date back.
    """
    live = content_live_dates.LIVE.get(slug) or {}
    pub, mod = live.get('pub'), live.get('mod')
    if not pub or not mod:
        return body
    body = re.sub(r'(نُشر )([^<]*?)(?=</div>)', lambda m: m.group(1) + _ar_date(pub), body, count=1)
    body = re.sub(r'(آخر تحديث)(:? )([^<]*?)(?=</)', lambda m: m.group(1) + m.group(2) + _ar_date(mod), body)
    return body


def page(meta, body):
    """meta: dict from page definition; body: full article html."""
    title, desc, h1 = _seo(meta)
    body = _faq_block(meta, body)
    body = _kw_block(meta['slug'], body)
    body = _price_link(meta['slug'], body)
    if h1 != meta['h1']:
        body = re.sub(r'<h1>.*?</h1>', lambda m: '<h1>' + h1 + '</h1>', body, count=1, flags=re.S)
    body = _nw_body(body, content_nowrap.NOWRAP.get(meta['slug']))
    body = _fix_dates(body, meta['slug'])
    live = content_live_dates.LIVE.get(meta['slug']) or {}
    pub = live.get('pub', meta['pub'])
    mod = live.get('mod', meta['mod'])
    h = head(title, desc, SITE + '/' + meta['slug'], SITE + '/og-' + meta['ogkey'] + '.png',
             live.get('headline', h1), pub, mod, meta['crumbs'], artdesc=live.get('desc', meta['desc']))
    html = (h + header(meta['navcur']) + '<div class="wrap"><div class="pagegrid">'
            + body + '</div>' + related_block(meta) + '</div>\n' + FOOT)
    return _structured(body, html, meta['slug'])


def model_card(m):
    specs = ''.join('<div><b>%s</b>%s</div>' % (esc(k), esc(v)) for k, v in m['specs'])
    pros = ''.join('<li>%s</li>' % p for p in m['pros'])
    cons = ''.join('<li>%s</li>' % c for c in m['cons'])
    marks = ''.join('<div class="mrow"><span>%s</span><span class="mk %s">%s</span></div>'
                    % (esc(k), cls, txt) for k, cls, txt in m['marks'])
    return ('<section class="model">\n'
            '<div class="model-h"><div class="tile" style="background:linear-gradient(160deg,%s)">%s</div>'
            '<div><h3>%s</h3></div></div>\n'
            '<p class="pick"><span class="pick-lab">%s</span><b>%s</b></p>'
            '<div class="buy"><a href="%s" target="_blank" rel="sponsored nofollow noopener">متاح على أمازون مصر</a>'
            '<span>نتيجة البحث على أمازون مصر</span></div>'
            '<p class="why">%s</p><div class="specstrip">%s</div>\n'
            '<div class="pc">\n<div class="pros"><h4>مميزات</h4><ul>%s</ul></div>\n'
            '<div class="cons"><h4>عيوب</h4><ul>%s</ul></div>\n</div>\n'
            '<div class="fit">\n<div class="yes"><b>يناسبك لو:</b> %s</div>\n'
            '<div class="no"><b>مش مناسب لو:</b> %s</div>\n</div>\n'
            '<div class="marks">%s</div><p class="scorenote">العلامة نسبية بين الموديلات اللي في المقارنة دي، '
            'من الأرقام اللي الشركات نشرتها. والشرطة (—) معناها إن الشركة مش ناشرة رقم.</p>\n\n</section>\n'
            % (m['tile'], m['brand'], m['name'], m['label'], m['verdict'], m['buy'], m['why'],
               specs, pros, cons, m['yes'], m['no'], marks))


def table(cols, rows):
    th = ''.join('<th>%s</th>' % esc(c) for c in cols)
    tr = ''
    for r in rows:
        tr += '<tr>' + ''.join('<td data-label="%s">%s</td>' % (esc(cols[i]), esc(v))
                               for i, v in enumerate(r)) + '</tr>'
    return ('<div class="tw"><table class="cmp"><thead><tr>' + th + '</tr></thead><tbody>'
            + tr + '</tbody></table></div>')


SIDEBAR_GUIDES = [
    ('p20.html', 'أفضل دفاية في مصر: زيت ولا سيراميك ولا هالوجين'),
    ('p21.html', 'سخان مياه كهربائي: السعة والقدرة والاستهلاك'),
    ('p22.html', 'إزاي تدفّي أوضة من غير ما تزود فاتورة الكهرباء'),
    ('p01.html', 'إزاي تختار قلاية هوائية في مصر من غير ما تندم'),
    ('p11.html', 'إزاي تختار موبايل في مصر: دليل بالفئات السعرية'),
]

SIDEBAR_LATEST = [
    ('c30.html', 'دفايات في مصر: سيراميك وزيت وهالوجين ومروحة وكونفيكتور'),
    ('c40.html', 'دفايات زيت ديلونجي: 7 ريشة ولا 9 ريشة ولا الرقمي'),
    ('c41.html', 'سخانات مياه كهربائية 50 لتر: تورنيدو وأريستون وفريش'),
    ('p05.html', 'أفضل غلاية مياه كهربائية في مصر: الخامة والأمان'),
    ('p09.html', 'سيشوار: إيه اللي بيفرق فعلا وإيه الكلام التسويقي؟'),
]


def aside_block():
    g = ''.join('<li><a href="%s">%s</a></li>' % (u, t) for u, t in SIDEBAR_GUIDES)
    l = ''.join('<li><a href="%s">%s</a></li>' % (u, t) for u, t in SIDEBAR_LATEST)
    return ('<aside class="side"><div class="box"><h4>أدلة مختارة</h4><ol>' + g + '</ol></div>'
            '<div class="box"><h4>أحدث المقالات</h4><ol>' + l + '</ol></div>'
            '<div class="box"><h4>عن الموقع</h4><p>اشتري صح موقع بيكتب أدلة شراء بالمصري: '
            'إيه اللي يفرق، ومين يناسبه، وإيه الغلطات اللي بتتعمل قبل ما تدفع. '
            '<a href="about.html">اقرا أكتر</a></p></div></aside>')


def related_block(meta):
    cards = ''
    for slug, lab, title, blurb in meta['related']:
        cards += ('<article class="card"><div class="b"><span class="lab">%s</span>'
                  '<h3><a href="%s">%s</a></h3><p>%s</p></div></article>'
                  % (lab, slug, title, blurb))
    return ('<div class="related"><h2 class="sec">اقرا كمان</h2><div class="grid">'
            + cards + '</div></div>')
