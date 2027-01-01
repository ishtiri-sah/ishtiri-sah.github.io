#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""No page in the sitemap may be a page nothing links to.

Main, 1 Jan 2027: "صفحات يتيمة = صفحات مش هتتفهرس". Google crawls this site fine (437 requests in
90 days, 98% answered 200) but only 36 of 1,581 pages are indexed, and 31 sitemap URLs had no
inbound internal link at all — the brand and sub-category indexes were reachable only from
sitemap.html, which is itself a dead end for a crawler.

For every sitemap URL with no inbound link this finds its nearest ancestor index page that is not
itself orphaned and lists the page there, in a block between markers. Idempotent.

    python3 build/link-orphans-fix.py [--apply]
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
OPEN, CLOSE = '<!--related-->', '<!--/related-->'
HEAD = 'أقسام ذات صلة'


def pages():
    out = []
    for dp, dn, fn in os.walk('.'):
        dn[:] = [d for d in dn if d not in SKIP_DIRS]
        out.extend(os.path.join(dp, f)[2:] for f in fn if f.endswith('.html'))
    return out


def read(p):
    try:
        return p, open(p, encoding='utf-8', errors='ignore').read()
    except OSError:
        return p, ''


def target(href, base):
    h = href.split('#')[0].split('?')[0]
    if not h or h.startswith(('http', '//', 'mailto:', 'tel:', 'javascript:', 'data:')):
        return None
    t = h.lstrip('/') if h.startswith('/') else os.path.normpath(os.path.join(base, h))
    if t.endswith('/'):
        t += 'index.html'
    return t


def graph():
    files = pages()
    fileset = set(files)
    with concurrent.futures.ThreadPoolExecutor(max_workers=24) as pool:
        loaded = dict(pool.map(read, files))
    inbound = {p: 0 for p in files}
    for p, s in loaded.items():
        base = os.path.dirname(p)
        for href in re.findall(r'href="([^"]+)"', s):
            t = target(href, base)
            if t in fileset:
                inbound[t] += 1
    return fileset, inbound, loaded


def sitemap_paths():
    out = []
    for f in ('sitemap-all.xml',):
        if not os.path.exists(f):
            continue
        for u in re.findall(r'<loc>([^<]+)</loc>', open(f, encoding='utf-8').read()):
            p = u.replace('https://ishtiri-sah.github.io/', '') or 'index.html'
            out.append(p + 'index.html' if p.endswith('/') else p)
    return out


def anchor_of(path, text):
    m = re.search(r'<h1[^>]*>(.*?)</h1>', text, re.S) or re.search(r'<title>(.*?)</title>', text, re.S)
    label = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', m.group(1))).strip() if m else os.path.basename(path)
    label = label.split(' | ')[0]
    return label or os.path.basename(os.path.dirname(path))


def ancestor_ok(path, inbound):
    """The nearest index.html above this page that a crawler can already reach."""
    d = os.path.dirname(path)
    while d:
        cand = os.path.join(d, 'index.html')
        if os.path.exists(cand) and inbound.get(cand, 0) > 0:
            return cand
        d = os.path.dirname(d)
    return 'index.html'


def main():
    fileset, inbound, loaded = graph()
    sm = [p for p in sitemap_paths() if p in fileset]
    orphans = [p for p in sm if inbound.get(p, 0) == 0]
    plan = {}
    for o in orphans:
        host = ancestor_ok(o, inbound)
        if host == o:
            continue
        rel = os.path.relpath(o, os.path.dirname(host)).replace(os.sep, '/')
        plan.setdefault(host, []).append((rel, anchor_of(o, loaded.get(o, ''))))
    changed = 0
    for host, items in plan.items():
        s = loaded[host]
        block = (OPEN + '<div class="sec-h"><h2>' + HEAD + '</h2></div><div class="pstrip">'
                 + ''.join('<a href="%s">%s</a>' % (html.escape(h, quote=True), html.escape(lbl))
                           for h, lbl in sorted(set(items)))
                 + '</div>' + CLOSE)
        if OPEN in s:
            s2 = re.sub(re.escape(OPEN) + '.*?' + re.escape(CLOSE), block, s, count=1, flags=re.S)
        else:
            i = s.rfind('</div></div>')
            s2 = (s[:i] + block + s[i:]) if i > 0 else s.replace('</body>', block + '</body>', 1)
        if s2 != s:
            changed += 1
            if APPLY:
                open(host, 'w', encoding='utf-8').write(s2)
    print('orphans: %d · host pages to update: %d · %s' % (len(orphans), changed, 'applied' if APPLY else 'dry'))
    for o in orphans[:10]:
        print('  orphan:', o)
    return 0


if __name__ == '__main__':
    sys.exit(main())
