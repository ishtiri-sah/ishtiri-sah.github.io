# -*- coding: utf-8 -*-
"""Build pages for ishtiri-sah from the live templates (c01 comparison, p01 guide).

Every page reuses the real head/header/footer of the live site so the design
cannot drift. Content comes from build/content_*.py modules.
"""
import re, os, json, glob

ROOT = '/tmp/site'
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


def head(title, desc, url, ogimg, headline, pubdate, moddate, crumbs):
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
        "headline": headline, "description": desc, "inLanguage": "ar",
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


def page(meta, body):
    """meta: dict from page definition; body: full article html."""
    h = head(meta['title'], meta['desc'], SITE + '/' + meta['slug'], SITE + '/og-' + meta['ogkey'] + '.png',
             meta['h1'], meta['pub'], meta['mod'], meta['crumbs'])
    return (h + header(meta['navcur']) + '<div class="wrap"><div class="pagegrid">'
            + body + '</div>' + related_block(meta) + '</div>\n' + FOOT)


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
