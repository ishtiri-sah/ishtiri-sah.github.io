#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A page must not wear another section's clothes.

Titles, meta tags and FAQ schema are copied around this repo by hand, so a washers page can end up
with a phones title and a phones FAQPage, and Google then reads the page as something it is not.
The sibling block is generated from the page's directory, so a list page sitting in the prices root
gets the phones' neighbours.

This gate reads every page and fails when:
  1. twitter:title or og:title names a section the page's own h1 does not,
  2. an FAQPage question or answer names another section,
  3. a sibling link points at a page in another section.
"""
import glob, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

SECTIONS = {
    'washers':  ['غسالة', 'غسالات'],
    'mobiles':  ['موبايل', 'موبايلات', 'هاتف', 'تليفون'],
    'laptops':  ['لابتوب', 'لابتوبات', 'لاب توب'],
    'fridges':  ['ثلاجة', 'ثلاجات', 'تلاجة', 'ديب فريزر', 'فريزر'],
    'heaters':  ['سخان', 'سخانات', 'سخانة'],
    'tvs':      ['تليفزيون', 'تلفزيون', 'شاشة تليفزيون'],
    'blenders': ['خلاط', 'خلاطات'],
    'vacuums':  ['مكنسة', 'مكانس'],
    'printers': ['طابعة', 'طابعات'],
    'routers':  ['راوتر', 'راوترات'],
    'watches':  ['ساعة يد', 'ساعات ذكية', 'ساعة ذكية'],
    'irons':    ['مكواة', 'مكوات'],
    'airfryer': ['قلاية', 'قلايات', 'إير فراير'],
    'audio':    ['سماعة', 'سماعات', 'إيربودز'],
}

def text_of(s, pat, flags=re.S):
    m = re.search(pat, s, flags)
    return m.group(1).strip() if m else ''

def sections_in(t):
    t = t or ''
    found = {k for k, words in SECTIONS.items() if any(w in t for w in words)}
    # "من الموبايل" on a printer or a watch page is a phone being mentioned, not a phones page
    if 'mobiles' in found and not re.search(r'(?<!ال)موبايل', t):
        found.discard('mobiles')
    return found

def page_section(path, s):
    h1 = re.sub('<[^>]+>', '', text_of(s, r'<h1[^>]*>(.*?)</h1>'))
    secs = sections_in(h1)
    if len(secs) == 1:
        return secs.pop()
    return None


INTERNAL = ('https://ishtiri-sah.github.io/', 'http://ishtiri-sah.github.io/')

def _walk(node):
    if isinstance(node, dict):
        for v in node.values():
            for x in _walk(v):
                yield x
    elif isinstance(node, list):
        for v in node:
            for x in _walk(v):
                yield x
    elif isinstance(node, str):
        yield node

def structured_offenders(d, sec, page, cache):
    """Names and urls inside a structured-data block that belong to another section."""
    out = []
    for v in _walk(d):
        v = v.strip()
        if not v:
            continue
        if v.startswith(INTERNAL):
            rel = v.split('ishtiri-sah.github.io/', 1)[1]
        elif v.startswith('/'):
            rel = v.lstrip('/')
        elif v.startswith('http'):
            continue  # a shop's own page says nothing about our sections
        else:
            other = sections_in(v) - {sec}
            if other:
                out.append((','.join(sorted(other)), repr(v[:40])))
            continue
        target = rel if rel.endswith('.html') else (rel.rstrip('/') + '/index.html')
        if not os.path.exists(target):
            continue
        if target not in cache:
            cache[target] = page_section(target, open(target, encoding='utf-8', errors='ignore').read())
        tsec = cache[target]
        if tsec and tsec != sec:
            out.append((tsec, 'url ' + rel[:50]))
    return out

def main():
    faults = 0
    checked = 0
    pages = sorted(glob.glob('prices/**/*.html', recursive=True)) + sorted(glob.glob('c*.html'))
    cache = {}
    for p in pages:
        s = open(p, encoding='utf-8', errors='ignore').read()
        sec = page_section(p, s)
        if not sec:
            continue
        checked += 1
        # 1. titles
        for attr in ('twitter:title', 'og:title'):
            m = re.search(r'<meta (?:name|property)="%s" content="([^"]*)"' % re.escape(attr), s)
            if not m:
                continue
            other = sections_in(m.group(1)) - {sec}
            if other:
                faults += 1
                print('  %s: %s names %s' % (p, attr, ','.join(sorted(other))))
        # 2. every structured-data block: a name or a url that belongs to another section
        for m in re.finditer(r'<script type="application/ld\+json">(.*?)</script>', s, re.S):
            try:
                d = json.loads(m.group(1))
            except Exception:
                continue
            kind = d.get('@type', 'ld+json')
            # a category hub lists every sub-section on purpose: its ItemList is not a claim
            # that the page is about one of them
            if kind == 'ItemList' and (os.path.basename(p).startswith('cat-') or p.endswith('index.html')):
                continue
            for bad, what in structured_offenders(d, sec, p, cache):
                faults += 1
                print('  %s: %s %s names %s' % (p, kind, what, bad))
        # 3. sibling links
        m = re.search(r'<!--siblings-->(.*?)<!--/siblings-->', s, re.S)
        if m:
            for href in re.findall(r'href="([^"#]+)"', m.group(1)):
                if href.endswith('index.html'):
                    continue
                target = os.path.normpath(os.path.join(os.path.dirname(p), href))
                if target not in cache:
                    cache[target] = page_section(target, open(target, encoding='utf-8', errors='ignore').read()) \
                        if os.path.exists(target) else None
                tsec = cache[target]
                if tsec and tsec != sec:
                    faults += 1
                    print('  %s: sibling link to %s (%s)' % (p, target, tsec))
                    break
    print('page topic: %d page(s) checked · %d fault(s)' % (checked, faults))
    return 1 if faults else 0

if __name__ == '__main__':
    sys.exit(main())
