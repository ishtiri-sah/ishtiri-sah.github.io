#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""صفحات «اختيارات أمازون»: سطح أمازون نضيف ومتوافق.

main، 27 ديسمبر 2026: حساب أمازون بيموت من غير كليكات، ولينك أمازون مش مسموح جنب سعر متجر تاني
(قرار المستخدم: «نفذ ٢»). فالسطح الصح هو صفحة لكل فئة فيها منتجات أمازون بلينكاتها، **من غير أي
سعر خالص** — لا سعر أمازون ولا سعر متجر تاني. كده مفيش مقارنة أصلًا، والبند اللي منعنا مش واقف
في الطريق.

المصدر الوحيد: build/data/amazon-picks.json. الأسماء والـASINs جاية من قراية على amazon.eg نفسها
(build/verified-asins.json وbuild/data/asin-audit-2026-12-21.json) — أمازون مقفولة على المنصة
دلوقتي، فمفيش قراية جديدة، والـASIN اللي حالته unverified بيتحط لينك بحث مش لينك منتج.

    python3 build/amazon-picks.py [--apply]
"""
import html
import importlib.util
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
APPLY = '--apply' in sys.argv
DATA = 'build/data/amazon-picks.json'
TAG = 'ishtirisah-21'
BASE = 'https://ishtiri-sah.github.io/'


def _jumia():
    spec = importlib.util.spec_from_file_location('jumia_page', os.path.join(ROOT, 'build', 'jumia-page.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def link_for(item):
    if item.get('link') == 'dp':
        return 'https://www.amazon.eg/dp/%s?tag=%s' % (item['asin'], TAG)
    import urllib.parse
    return 'https://www.amazon.eg/s?k=%s&tag=%s' % (urllib.parse.quote(item['name']), TAG)


def cards(items):
    out = []
    for it in items:
        label = 'صفحة المنتج على أمازون' if it.get('link') == 'dp' else 'بحث عن الموديل على أمازون'
        out.append(
            '<div class="speccard"><div class="sc-top"><span class="sc-lab">%s</span></div>'
            '<h3>%s</h3><p>%s</p>'
            '<p><a class="pbtn" href="%s" target="_blank" rel="sponsored nofollow noopener">%s</a></p>'
            '</div>' % (html.escape(it.get('note', '')), html.escape(it['name']),
                        'اللينك بيفتح أمازون، والسعر والتوفر هناك.', link_for(it), label))
    return '\n'.join(out)


def build(page):
    j = _jumia()
    head, tail = j.shell()
    url = BASE + page['path']
    desc = page['intro'][:150]
    head = re.sub(r'<title>.*?</title>', '<title>%s | اشتري صح</title>' % html.escape(page['title']),
                  head, count=1, flags=re.S)
    head = re.sub(r'(<meta name="description" content=")[^"]*(")',
                  lambda m: m.group(1) + html.escape(desc, quote=True) + m.group(2), head, count=1)
    head = re.sub(r'(<link rel="canonical" href=")[^"]*(")', lambda m: m.group(1) + url + m.group(2),
                  head, count=1)
    # the shell's own og:/twitter: tags describe the page it was cut from (a comparison of air
    # fryers, with their prices): every one of them is replaced, not just the description
    head = re.sub(r'<meta (?:property="og:[^"]*"|name="twitter:[^"]*")[^>]*>', '', head)
    head = re.sub(r'<script type="application/ld\+json">.*?</script>', '', head, flags=re.S)
    head = head.replace('</head>',
        '<meta property="og:type" content="article">'
        '<meta property="og:title" content="%s">'
        '<meta property="og:description" content="%s">'
        '<meta property="og:url" content="%s">'
        '<meta name="twitter:card" content="summary">'
        '<meta name="twitter:title" content="%s">'
        '</head>' % (html.escape(page['title'], quote=True), html.escape(desc, quote=True),
                     url, html.escape(page['title'], quote=True)), 1)
    ld = {'@context': 'https://schema.org', '@type': 'Article', 'headline': page['title'],
          'description': desc, 'author': {'@type': 'Person', 'name': 'محمود صلاح'},
          'publisher': {'@type': 'Organization', 'name': 'اشتري صح'},
          'mainEntityOfPage': url}
    head = head.replace('</head>', '<script type="application/ld+json">%s</script></head>'
                        % json.dumps(ld, ensure_ascii=False))

    others = [p for p in _pages() if p['path'] != page['path']]
    nav = ' · '.join('<a href="/%s">%s</a>' % (p['path'], html.escape(p['h1'].split(':')[0])) for p in others)
    body = ('<article class="post"><h1>%s</h1>'
            '<p class="meta">بقلم محمود صلاح</p>'
            '<p>%s</p>'
            '<div class="grid">%s</div>'
            '<div class="sec-h"><h2>ليه مفيش سعر على الصفحة دي</h2></div>'
            '<p>سعر أي منتج على أمازون بيتغيّر، وإحنا مش بنقرا أسعار أمازون ولا بنعرضها. عشان كده '
            'الصفحة دي بتوريك الموديلات ولينك كل واحد على أمازون، والسعر والتوفر بتشوفهم هناك على '
            'طول. أي سعر على الموقع في مكان تاني دايمًا من متجر مكتوب باسمه وتاريخ قراءته.</p>'
            '<p class="aff-disc">لو اشتريت من لينك أمازون على الصفحة دي بناخد عمولة، '
            'والسعر وتوفره على أمازون نفسه.</p>'
            '<div class="disc">As an Amazon Associate I earn from qualifying purchases.<br>'
            '<span class="disc-ar">كشريك في برنامج أمازون، بنكسب عمولة من المشتريات اللي بتتم عن '
            'طريق روابطنا، من غير أي زيادة في السعر اللي بتدفعه.</span></div>'
            '<div class="pstrip">%s · <a href="/prices/">قسم الأسعار</a> · '
            '<a href="/methodology.html">منهجية العمل</a></div></article>'
            % (html.escape(page['h1']), html.escape(page['intro']), cards(page['items']), nav))
    return head + body + tail


def _pages():
    return json.load(open(DATA, encoding='utf-8'))['pages']


def main():
    pages = _pages()
    written = 0
    for page in pages:
        out = build(page)
        path = page['path']
        old = open(path, encoding='utf-8').read() if os.path.exists(path) else None
        if out != old:
            written += 1
            if APPLY:
                os.makedirs(os.path.dirname(path), exist_ok=True)
                open(path, 'w', encoding='utf-8').write(out)
    print('amazon picks: %d page(s) %s' % (written, 'written' if APPLY else 'to write'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
