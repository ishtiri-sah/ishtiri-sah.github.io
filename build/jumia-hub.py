#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The Jumia family's front page: one card per category page that exists.

    python3 build/jumia-hub.py [--apply]
"""
import html, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
APPLY = '--apply' in sys.argv
REL = re.compile(r'(href|src)="(?!https?:|/|#|mailto:|tel:)([^"]+)"')
pages = json.load(open('build/data/jumia-pages.json', encoding='utf-8'))
t = open('c01.html', encoding='utf-8').read()
head = REL.sub(lambda m: '%s="/%s"' % (m.group(1), m.group(2)), t[:t.find('<article class="post">')])
tail = t[t.find('</article>'):]
tail = REL.sub(lambda m: '%s="/%s"' % (m.group(1), m.group(2)), tail[tail.find('<footer'):])
title = 'جوميا: أسعار ملابس وأحذية الشتا اللي بنقيسها'
desc = 'صفحات أسعار جوميا على اشتري صح: كل قسم بلينكات مباشرة للمنتجات والأسعار بتاريخ قراءتها.'
head = re.sub(r'<title>.*?</title>', '<title>%s | اشتري صح</title>' % title, head, count=1, flags=re.S)
head = re.sub(r'(<meta name="description" content=")[^"]*(")',
              lambda m: m.group(1) + html.escape(desc, quote=True) + m.group(2), head, count=1)
head = re.sub(r'(<link rel="canonical" href=")[^"]*(")',
              lambda m: m.group(1) + 'https://ishtiri-sah.github.io/jumia/' + m.group(2), head, count=1)
head = re.sub(r'<script type="application/ld\+json">.*?</script>', '', head, flags=re.S)
head = head.replace('</head>', '<script type="application/ld+json">%s</script></head>' % json.dumps({
    "@context": "https://schema.org", "@type": "CollectionPage", "name": title, "description": desc,
    "url": "https://ishtiri-sah.github.io/jumia/",
    "isPartOf": {"@type": "WebSite", "name": "اشتري صح", "url": "https://ishtiri-sah.github.io/"},
    "hasPart": [{"@type": "WebPage", "name": p['title'], "url": p['url']} for p in pages]}, ensure_ascii=False))
cards = ''.join(
    '<article class="card"><a href="/%s"><h3>%s</h3></a>'
    '<p>%s</p><p class="note">الأسعار مقروءة %s.</p></article>'
    % (p['path'], html.escape(p['title']), html.escape(p['description']), p['read_ar']) for p in pages)
body = ('<article class="post"><span class="meta"><a href="/index.html">الرئيسية</a> / جوميا</span>'
        '<h1>%s</h1>'
        '<div class="meta">بقلم محمود صلاح</div>'
        '<div class="verdict"><p>الصفحات دي بتقيس أسعار المنتجات على جوميا بنفس طريقة باقي الموقع: '
        'سعر مقروء من صفحة المنتج بتاريخه، ولينك مباشر للمنتج. كل لينك هنا لينك عمولة: إحنا بناخد نسبة '
        'لو اشتريت منه، والسعر اللي بتدفعه هو سعر جوميا نفسه.</p></div>'
        '%s'
        '<p><a href="/prices/">شوف كمان: أسعار المنتجات في مصر</a></p></article>') % (title, cards)
out = head + body + tail
print('jumia/index.html: %d bytes' % len(out))
if APPLY:
    open('jumia/index.html', 'w', encoding='utf-8').write(out)
