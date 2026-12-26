#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The Jumia pages: their own family, their own links, nothing from the price pages but the footer.

main, 26 Dec: JForce pays 7% on fashion and shoes, 4% on kids' clothes, 1% on mobiles - so the
Jumia track lives in the categories the price site does not cover, and never on the same page as an
Amazon link (the user's rule from 8 Dec).

Every link on these pages is a generated JForce link (jmia.io/...), never a raw jumia.com.eg URL:
a raw link earns nothing. Every price carries the day it was read, and no title carries a number.

    python3 build/jumia-page.py [--apply]
"""
import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
APPLY = '--apply' in sys.argv
DATA = os.path.join(ROOT, 'build', 'data', 'jumia-pages.json')
SHELL = 'c01.html'
REL = re.compile(r'(href|src)="(?!https?:|/|#|mailto:|tel:)([^"]+)"')


def shell():
    t = open(SHELL, encoding='utf-8').read()
    head = t[:t.find('<article class="post">')]
    tail = t[t.find('</article>'):]
    tail = tail[tail.find('<footer'):] if '<footer' in tail else tail
    # the page sits one directory down: every relative link has to become root-absolute
    return REL.sub(lambda m: '%s="/%s"' % (m.group(1), m.group(2)), head), REL.sub(
        lambda m: '%s="/%s"' % (m.group(1), m.group(2)), tail)


def build(page, siblings=()):
    head, tail = shell()
    title = page['title']
    head = re.sub(r'<title>.*?</title>', '<title>%s | اشتري صح</title>' % html.escape(title), head, count=1, flags=re.S)
    head = re.sub(r'(<meta name="description" content=")[^"]*(")',
                  lambda m: m.group(1) + html.escape(page['description'], quote=True) + m.group(2), head, count=1)
    head = re.sub(r'(<link rel="canonical" href=")[^"]*(")',
                  lambda m: m.group(1) + page['url'] + m.group(2), head, count=1)
    head = re.sub(r'<script type="application/ld\+json">.*?</script>', '', head, flags=re.S)
    head = head.replace('</head>', json.dumps({
        "@context": "https://schema.org", "@type": "Article",
        "headline": title, "description": page['description'],
        "datePublished": page['read_iso'], "dateModified": page['read_iso'],
        "author": {"@type": "Person", "name": "محمود صلاح"},
        "publisher": {"@type": "Organization", "name": "اشتري صح"},
        "mainEntityOfPage": page['url']}, ensure_ascii=False) .join(
        ['<script type="application/ld+json">', '</script></head>']))

    cards = []
    for p in page['products']:
        cards.append(
            '<div class="speccard"><div class="sc-top"><span class="sc-lab">%s</span></div>'
            '<h3>%s</h3><p><b>%s جنيه</b> — مقروء %s.</p>'
            '<p><a class="buy" href="%s" target="_blank" rel="sponsored nofollow noopener">شوف السعر على جوميا</a></p>'
            '<p class="note">%s</p></div>'
            % (html.escape(p['lab']), html.escape(p['name']), p['price'], page['read_ar'],
               p['link'], html.escape(p['note'])))

    body = ('<article class="post">'
            '<span class="meta"><a href="/index.html">الرئيسية</a> / جوميا</span>'
            '<h1>%s</h1>'
            '<div class="meta">بقلم محمود صلاح · الأسعار مقروءة %s</div>'
            '<div class="verdict"><p>%s</p></div>'
            '%s'
            '<p class="note">الأسعار بتتغير. الأرقام فوق مقروءة من جوميا يوم %s، واللينك بيوديك على صفحة '
            'المنتج عند جوميا عشان تشوف السعر النهاردة. إحنا بناخد عمولة لو اشتريت من اللينك، والسعر '
            'وتوفره على جوميا نفسه.</p>'
            '@@NAV@@'
            '<p><a href="/prices/">شوف كمان: أسعار المنتجات في مصر</a></p>'
            '</article>') % (html.escape(title), page['read_ar'], page['intro'], ''.join(cards), page['read_ar'])
    sib = ''.join('<li><a href="/%s">%s</a></li>' % (q['path'], html.escape(q['title'])) for q in siblings if q['path'] != page['path'])
    nav = ('<h2>باقي أقسام جوميا</h2><ul class="jumia-sib">%s<li><a href="/jumia/">كل صفحات جوميا</a></li></ul>' % sib) if sib else ''
    return head + body.replace('@@NAV@@', nav) + tail


def main():
    pages = json.load(open(DATA, encoding='utf-8'))
    for page in pages:
        out = build(page, pages)
        path = os.path.join(ROOT, page['path'])
        os.makedirs(os.path.dirname(path), exist_ok=True)
        print('%s: %d bytes' % (page['path'], len(out)))
        if APPLY:
            open(path, 'w', encoding='utf-8').write(out)
    print('jumia pages: %d written%s' % (len(pages), '' if APPLY else ' (dry run)'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
