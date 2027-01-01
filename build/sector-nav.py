#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Every page offers the way to every section.

Main, 1 Jan 2027: "الـ٣٦ المفهرسة لازم كل واحدة توصل منها لصفحات الأقسام المهمة". Measured: only
the homepage linked to all 42 section indexes — the other indexed pages linked to between one and
five. A page that links to nothing but its own neighbours passes no crawl signal onward, and with
36 of 1,581 pages indexed the thing that gets a page indexed is being reachable from a page Google
already has.

This appends one navigation block listing every section index, between markers, so it stays
idempotent and every page is one hop from every section.

    python3 build/sector-nav.py [--apply]
"""
import concurrent.futures
import html
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
APPLY = '--apply' in sys.argv
SKIP_DIRS = {'.git', 'assets', 'img', 'node_modules', 'downloads'}
OPEN, CLOSE = '<!--sectors-->', '<!--/sectors-->'
HEAD = 'كل الأقسام'


def sectors():
    out = []
    for d in sorted(os.listdir('prices')):
        p = os.path.join('prices', d, 'index.html')
        if not os.path.isdir(os.path.join('prices', d)) or not os.path.exists(p):
            continue
        s = open(p, encoding='utf-8', errors='ignore').read(4000)
        if 'http-equiv="refresh"' in s[:1200].lower():
            continue
        m = re.search(r'<h1[^>]*>(.*?)</h1>', s, re.S) or re.search(r'<title>(.*?)</title>', s, re.S)
        label = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', m.group(1))).strip() if m else d
        label = label.split(' | ')[0].replace('أسعار ', '').strip()
        out.append((d, label or d))
    return out


def read(p):
    try:
        return p, open(p, encoding='utf-8', errors='ignore').read()
    except OSError:
        return p, ''


def main():
    secs = sectors()
    files = []
    for dp, dn, fn in os.walk('.'):
        dn[:] = [d for d in dn if d not in SKIP_DIRS]
        files.extend(os.path.join(dp, f)[2:] for f in fn if f.endswith('.html'))
    with concurrent.futures.ThreadPoolExecutor(max_workers=24) as pool:
        loaded = dict(pool.map(read, files))
    changed = 0
    for p, s in loaded.items():
        if 'http-equiv="refresh"' in s[:1200].lower():
            continue
        depth = p.count('/')
        up = '../' * depth
        block = (OPEN + '<div class="sec-h"><h2>' + HEAD + '</h2></div><div class="pstrip">'
                 + ''.join('<a href="%sprices/%s/">%s</a>' % (up, d, html.escape(lbl))
                           for d, lbl in secs)
                 + '</div>' + CLOSE)
        if OPEN in s:
            s2 = re.sub(re.escape(OPEN) + '.*?' + re.escape(CLOSE), block, s, count=1, flags=re.S)
        else:
            i = s.rfind('</div></div>')
            s2 = (s[:i] + block + s[i:]) if i > 0 else s.replace('</body>', block + '</body>', 1)
        if s2 != s:
            changed += 1
            if APPLY:
                open(p, 'w', encoding='utf-8').write(s2)
    print('sector nav: %d sections · %d pages %s' % (len(secs), changed, 'updated' if APPLY else 'to update [dry]'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
