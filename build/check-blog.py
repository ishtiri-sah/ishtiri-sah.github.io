#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate: the blog obeys the rules the rest of the site obeys.

Main, 1 Jan 2027, on moving the twelve articles into /blog/: self-canonical, clean Article
JSON-LD, a description of 120-160, a title that matches the content, exactly one H1, a link to the
article's section, and the section linking back. And the site's own standing rule: no price without
the date it was read. A store name or an Amazon link is a fault, not a style choice.

    python3 build/check-blog.py
"""
import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
SITE = 'https://ishtiri-sah.github.io'
SRC = 'build/data/blog-posts.json'
STORES = ['أمازون', 'amazon', 'نون', 'جوميا', 'رنين', 'بي تك', 'كارفور', 'btech']
faults = []


def strip(s):
    return re.sub(r'<[^>]+>', '', s)


def main():
    data = json.load(open(SRC, encoding='utf-8'))
    if len(data) != 12:
        faults.append('posts in source: %d (expected 12)' % len(data))
    slugs = []
    for p in data:
        section = p['link'].replace(SITE, '').strip('/').split('/')[-1]
        slugs.append(section)
        path = 'blog/%s.html' % section
        if not os.path.exists(path):
            faults.append('%s: missing' % path)
            continue
        s = open(path, encoding='utf-8').read()
        title = re.search(r'<title>(.*?)</title>', s, re.S)
        title = title.group(1).strip() if title else ''
        desc = re.search(r'<meta name="description" content="([^"]*)"', s)
        desc = html.unescape(desc.group(1)).strip() if desc else ''
        canon = re.search(r'<link rel="canonical" href="([^"]*)"', s)
        canon = canon.group(1).strip() if canon else ''
        h1s = re.findall(r'<h1[^>]*>(.*?)</h1>', s, re.S)
        if len(h1s) != 1:
            faults.append('%s: %d h1 elements' % (path, len(h1s)))
        elif strip(h1s[0]).strip() != p['title'].strip():
            faults.append('%s: h1 does not match the article title' % path)
        if not title.startswith(p['title'].strip()):
            faults.append('%s: title tag does not start with the article title' % path)
        if not (120 <= len(desc) <= 160):
            faults.append('%s: description is %d chars' % (path, len(desc)))
        if canon != '%s/blog/%s.html' % (SITE, section):
            faults.append('%s: canonical is %s' % (path, canon or 'missing'))
        if '..%s' % p['link'].replace(SITE, '') not in s:
            faults.append('%s: does not link to its section' % path)
        blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', s, re.S)
        types = []
        for b in blocks:
            try:
                o = json.loads(b)
            except ValueError:
                faults.append('%s: json-ld does not parse' % path)
                continue
            types.append(o.get('@type'))
            if o.get('@type') == 'Article':
                if o.get('headline', '').strip() != p['title'].strip():
                    faults.append('%s: Article headline does not match' % path)
                if not o.get('author') or not o.get('datePublished'):
                    faults.append('%s: Article missing author or datePublished' % path)
        if 'Article' not in types:
            faults.append('%s: no Article json-ld' % path)
        if 'BreadcrumbList' not in types:
            faults.append('%s: no breadcrumb json-ld' % path)
        # every price carries the date it was read
        for li in re.findall(r'<li>(.*?)</li>', s, re.S):
            if re.search(r'\d[\d,]{2,}\s*جنيه', li) and not re.search(r'(مقروء|اتقرأ|قراية|بتاريخ)', li):
                faults.append('%s: a price without a read date: %s' % (path, strip(li)[:60]))
        low = s.lower()
        for w in STORES:
            if w in low:
                faults.append('%s: store name in the page: %s' % (path, w))
        if 'amazon' in low and 'amazon' not in [x.lower() for x in STORES]:
            pass

    idx = open('blog/index.html', encoding='utf-8').read()
    if '<link rel="canonical" href="%s/blog/">' % SITE not in idx:
        faults.append('blog/index.html: not self-canonical')
    for slug in slugs:
        if 'href="%s.html"' % slug not in idx:
            faults.append('blog/index.html: does not list %s' % slug)
    for slug in slugs:
        sec = 'prices/%s/index.html' % slug
        if os.path.exists(sec):
            s = open(sec, encoding='utf-8').read()
            if '<!--blog:start-->' not in s:
                faults.append('%s: no «من المدونة» block' % sec)
            elif 'href="/blog/%s.html"' % slug not in s:
                faults.append('%s: block does not link its article' % sec)

    if os.path.exists('sitemap-all.xml'):
        sm = open('sitemap-all.xml', encoding='utf-8').read()
        for slug in slugs:
            if '%s/blog/%s.html' % (SITE, slug) not in sm:
                faults.append('sitemap-all.xml: missing /blog/%s.html' % slug)
        if '%s/blog/' % SITE not in sm:
            faults.append('sitemap-all.xml: missing /blog/')

    for f in faults[:25]:
        print(f)
    print('blog: %d posts checked · %d faults' % (len(slugs), len(faults)))
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
