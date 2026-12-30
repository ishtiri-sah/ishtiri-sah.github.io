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
    'washers':  ['غسالة', 'غسالات', 'أوتوماتيك', 'اوتوماتيك'],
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
        # 2. FAQ schema
        for m in re.finditer(r'<script type="application/ld\+json">(.*?)</script>', s, re.S):
            try:
                d = json.loads(m.group(1))
            except Exception:
                continue
            if d.get('@type') != 'FAQPage':
                continue
            blob = ' '.join(q.get('name', '') + ' ' + (q.get('acceptedAnswer', {}) or {}).get('text', '')
                            for q in d.get('mainEntity', []))
            other = sections_in(blob) - {sec}
            if other:
                faults += 1
                print('  %s: FAQPage names %s' % (p, ','.join(sorted(other))))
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
