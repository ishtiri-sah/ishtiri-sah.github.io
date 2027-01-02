#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Write search-index.json from every page on the site.

Replaces build/search-index.py, which derived the file from a `var idx=[...]` array
inside index.html. The home page no longer carries that array, so the old script exits
with "search index not found" and the JSON stopped tracking the site.

This script builds the file from scratch every run, so a deleted page leaves the index
and a retitled page carries its new title. Output is written only when it actually
changed, so re-running on an unchanged site is a no-op.

Entry shape, matching what search.js reads:
    {"t": title, "u": url, "k": searchable text, "a": aliases}
search.js matches on `t + ' ' + k` after normalising hamza/ya/ta-marbuta, so the brand
aliases go into `k` as well as `a` — otherwise a Latin or differently spelled brand
would never match.

    python3 build/build-search-index.py
"""
import glob
import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'search-index.json')
BASE = 'https://ishtiri-sah.github.io/'

# Brand spellings people actually type. The key is what our titles use; the values are
# added to the searchable text so a different spelling still finds the page.
BRANDS = {
    'انفنيكس': ['إنفينكس', 'انفنكس', 'انفينيكس', 'Infinix'],
    'تكنو': ['Tecno', 'تكنو', 'تيك نو'],
    'أوبو': ['Oppo', 'اوبو', 'أوبو', 'اوبو'],
    'اوبو': ['Oppo', 'أوبو', 'اوبو'],
    'هونر': ['Honor', 'هنر', 'هونر'],
    'سامسونج': ['Samsung', 'سامسونق', 'سامسونغ'],
    'شياومي': ['Xiaomi', 'شاومي', 'شياومي', 'Redmi', 'ريدمي'],
    'ريلمي': ['Realme', 'ريلمي', 'ريلم'],
    'فيفو': ['Vivo', 'فيفو'],
    'آيفون': ['iPhone', 'Apple', 'ايفون', 'أيفون', 'ابل', 'أبل'],
    'ايفون': ['iPhone', 'Apple', 'آيفون', 'أيفون', 'ابل', 'أبل'],
    'لينوفو': ['Lenovo', 'لينوفو'],
    'ال جي': ['LG', 'إل جي', 'ال جى'],
    'إل جي': ['LG', 'ال جي', 'إل جى'],
    'توشيبا': ['Toshiba', 'توشيبا'],
    'فريش': ['Fresh', 'فريش'],
    'تورنيدو': ['Tornado', 'تورنيدو'],
    'زانوسي': ['Zanussi', 'زانوسى'],
    'أريستون': ['Ariston', 'اريستون', 'أريستون'],
    'بيكو': ['Beko', 'بيكو'],
    'هاير': ['Haier', 'هاير'],
    'هايسنس': ['Hisense', 'هيسنس', 'هايسنس'],
    'هيسنس': ['Hisense', 'هايسنس'],
    'ميديا': ['Midea', 'ميديا'],
    'شارب': ['Sharp', 'شارب'],
    'فيليبس': ['Philips', 'فيليبس'],
    'ديلونجي': ['DeLonghi', 'ديلونجى'],
    'أنكر': ['Anker', 'انكر', 'أنكر'],
    'انكر': ['Anker', 'أنكر'],
    'هواوي': ['Huawei', 'هواوى'],
    'ديل': ['Dell', 'دل'],
    'إتش بي': ['HP', 'اتش بي', 'إتش بى'],
    'اتش بي': ['HP', 'إتش بي'],
    'أسوس': ['Asus', 'اسوس'],
    'اسوس': ['Asus', 'أسوس'],
    'كانون': ['Canon', 'كانون'],
    'إبسون': ['Epson', 'ابسون'],
    'ابل': ['Apple', 'آيفون', 'أبل'],
}


# the section a page lives in, in the words people search with
SECTION_WORDS = {
    'mobiles': 'موبايل موبايلات هاتف تليفون',
    'laptops': 'لابتوب لاب توب كمبيوتر',
    'audio': 'سماعة سماعات سبيكر',
    'kitchen': 'مطبخ أجهزة مطبخ',
    'home': 'أجهزة منزلية',
    'appliances': 'أجهزة منزلية',
    'watches': 'ساعة ساعات',
    'storage': 'تخزين فلاشة هارد',
    'monitors': 'شاشة مونيتور',
    'printers': 'طابعة',
    'routers': 'راوتر واي فاي',
    'vacuums': 'مكنسة مكنسات',
    'irons': 'مكواة مكاوي',
    'fans': 'مروحة مراوح',
    'dishwashers': 'غسالة أطباق غسالات أطباق',
    'dispensers': 'كولر مبرد مياه',
    'furniture': 'أثاث',
    'blenders': 'خلاط',
    'microwaves': 'ميكروويف',
    'models': 'موديلات',
}


def section_words(url):
    parts = [x for x in url.split('/') if x]
    out = []
    for part in parts:
        if part in SECTION_WORDS:
            out.append(SECTION_WORDS[part])
    return ' '.join(out)


def url_for(path):
    rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
    if rel == 'index.html':
        return ''
    if rel.endswith('/index.html'):
        return rel[:-len('index.html')]
    return rel


def clean_title(t):
    t = html.unescape(t)
    # drop the site suffix: everything from the last «|» onward
    if '|' in t:
        t = t.rsplit('|', 1)[0]
    return re.sub(r'\s+', ' ', t).strip()


def aliases_for(text):
    out = []
    for key, alts in BRANDS.items():
        if key in text:
            for a in alts:
                if a not in out and a not in text:
                    out.append(a)
    return out


def sitemap_pages():
    """The pages the search index covers: exactly the ones the sitemap promises.

    Main, 2 Jan 2027: the index held 1,584 entries against 1,595 sitemap URLs. The whole blog
    section (index plus twelve categories) and the sponsors page were in the sitemap and could
    not be found by the site's own search. The list used to be a set of folder globs, so every
    new section was invisible until someone remembered to add its folder here. Reading the
    sitemap instead means a page is searchable the day it is published, and the two files
    cannot drift apart again.
    """
    path = os.path.join(ROOT, 'sitemap-all.xml')
    if not os.path.exists(path):
        raise SystemExit('sitemap-all.xml is missing: the sitemap is written before this step')
    out = []
    for url in re.findall(r'<loc>([^<]+)</loc>', open(path, encoding='utf-8').read()):
        url = url.strip()
        rel = url[len(BASE):] if url.startswith(BASE) else url
        if rel in ('', '/'):
            rel = 'index.html'
        elif rel.endswith('/'):
            rel += 'index.html'
        if not rel.endswith('.html'):
            continue
        full = os.path.join(ROOT, rel)
        if os.path.exists(full):
            out.append(full)
    return out


def main():
    pages = sitemap_pages()
    entries, seen = [], set()
    for p in pages:
        if os.path.basename(p) == '404.html':
            continue
        raw = open(p, encoding='utf-8').read()
        if 'http-equiv="refresh"' in raw:
            continue
        u = url_for(p)
        if u in seen:
            continue
        seen.add(u)
        h = raw
        mt = re.search(r'<title>(.*?)</title>', h, re.S)
        if not mt:
            continue
        title = clean_title(mt.group(1))
        if not title:
            continue
        md = re.search(r'<meta name="description" content="(.*?)"', h, re.S)
        desc = re.sub(r'\s+', ' ', html.unescape(md.group(1))).strip() if md else ''
        alts = aliases_for(title + ' ' + desc)
        k = ' '.join(x for x in (title, desc, ' '.join(alts), section_words(u)) if x)
        entries.append({'t': title, 'u': u, 'k': k, 'a': ' '.join(alts)})

    entries.sort(key=lambda e: e['u'])
    payload = json.dumps(entries, ensure_ascii=False, separators=(',', ':'))
    old = open(OUT, encoding='utf-8').read() if os.path.exists(OUT) else ''
    if old == payload:
        print(f'search-index.json: unchanged, {len(entries)} entries')
        return
    open(OUT, 'w', encoding='utf-8').write(payload)
    print(f'search-index.json: {len(entries)} entries, {len(payload.encode())} bytes')
    no_alt = [e['u'] for e in entries if not e['a']]
    print(f'entries with brand aliases: {len(entries) - len(no_alt)}, without: {len(no_alt)}')


if __name__ == '__main__':
    main()
