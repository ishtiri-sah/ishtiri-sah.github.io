# -*- coding: utf-8 -*-
"""Add FAQPage + ItemList(Product) structured data to existing pages.

Products carry brand and name only: we do not publish prices, so no `offers` node.
"""
import glob, html, json, os, re

import os as _os; ROOT = _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
BASE = 'https://ishtiri-sah.github.io/'
strip = lambda t: html.unescape(re.sub(r'<[^>]+>', '', t)).strip()


def faq_pairs(s):
    i = s.find('<h2>الأسئلة الشائعة</h2>')
    if i < 0:
        return []
    j = s.find('<h2', i + 10)
    k = s.find('<div class="related"', i)
    end = min([x for x in (j, k) if x > 0] or [len(s)])
    block = s[i:end]
    pairs = []
    for m in re.finditer(r'<p><b>(.+?)</b>(.*?)</p>', block, re.S):
        q, a = strip(m.group(1)), strip(m.group(2))
        if q and a and len(a) > 20:
            pairs.append((q, a))
    return pairs


def products(s):
    out = []
    for m in re.finditer(r'<section class="model">(.*?)</section>', s, re.S):
        blk = m.group(1)
        b = re.search(r'<div class="tile"[^>]*>(.*?)</div>', blk, re.S)
        n = re.search(r'<h3>(.*?)</h3>', blk, re.S)
        if n:
            out.append((strip(b.group(1)) if b else '', strip(n.group(1))))
    return out


def run():
    stats = {'faq': 0, 'itemlist': 0, 'skipped': 0}
    for p in sorted(glob.glob(os.path.join(ROOT, '*.html'))):
        name = os.path.basename(p)
        if name in ('404.html', 'index.html', 'comps.html', 'about.html', 'privacy.html',
                    'credits.html', 'corrections.html', 'methodology.html'):
            continue
        s = open(p, encoding='utf-8').read()
        has_faq = '"@type": "FAQPage"' in s
        has_list = '"@type": "ItemList"' in s
        if has_faq and has_list:
            stats['skipped'] += 1
            continue
        blocks = []
        if not has_faq:
            pairs = faq_pairs(s)
            if pairs:
                blocks.append({"@context": "https://schema.org", "@type": "FAQPage",
                               "mainEntity": [{"@type": "Question", "name": q,
                                               "acceptedAnswer": {"@type": "Answer", "text": a}}
                                              for q, a in pairs]})
                stats['faq'] += 1
        if not has_list and name.startswith('c'):
            prods = products(s)
            if len(prods) >= 2:
                blocks.append({"@context": "https://schema.org", "@type": "ItemList",
                               "itemListElement": [
                                   {"@type": "ListItem", "position": i + 1,
                                    "item": {"@type": "Product", "name": n,
                                             **({"brand": {"@type": "Brand", "name": b}} if b else {})}}
                                   for i, (b, n) in enumerate(prods)]})
                stats['itemlist'] += 1
        if not blocks:
            continue
        ld = ''.join('<script type="application/ld+json">' + json.dumps(b, ensure_ascii=False) + '</script>\n' for b in blocks)
        s = s.replace('</body>', ld + '</body>', 1)
        open(p, 'w', encoding='utf-8').write(s)
    print(stats)


if __name__ == '__main__':
    run()
