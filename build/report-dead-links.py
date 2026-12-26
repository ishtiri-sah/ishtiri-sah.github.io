#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The dead source links, in a report that never stops the build.

main, 26 Dec: a dead link inside a product card stops publishing (check-product-links.py owns that);
a dead SOURCE link - the page a price was read from - is reported here and fixed in batches, because
one stale citation must not freeze the whole site. A dead source link is still a page claiming
evidence that no longer exists, so the target is zero within a week, worst pages first.

    python3 build/report-dead-links.py [--write]
"""
import glob, json, os, re, sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
WRITE = '--write' in sys.argv
HEALTH = 'build/data/link-health.json'
OUT = 'build/data/dead-source-links.json'


def main():
    health = json.load(open(HEALTH, encoding='utf-8')) if os.path.exists(HEALTH) else {}
    live = defaultdict(set)
    for f in glob.glob('**/*.html', recursive=True):
        if f.startswith('build/'):
            continue
        for m in re.finditer(r'href="(https?://[^"]+)"', open(f, encoding='utf-8').read()):
            live[m.group(1)].add(f)
    dead = []
    for url, pages in live.items():
        rec = health.get(url)
        if not rec or rec.get('skipped') == 'amazon' or rec.get('ok') is not False:
            continue
        dead.append({'url': url, 'pages': sorted(pages), 'status': rec.get('status'),
                     'title': rec.get('title', ''), 'why': rec.get('why', '')})
    dead.sort(key=lambda d: -len(d['pages']))
    by_host = defaultdict(int)
    for d in dead:
        by_host[re.sub(r'https?://([^/]+).*', r'\1', d['url'])] += 1
    print('dead source links: %d over %d host(s)' % (len(dead), len(by_host)))
    for h, n in sorted(by_host.items(), key=lambda kv: -kv[1])[:8]:
        print('  %-30s %d' % (h, n))
    for d in dead[:6]:
        print('  %s  [%s pages]  %s' % (d['url'][:70], len(d['pages']), d['why'][:50]))
    if WRITE:
        json.dump(dead, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('written: %s' % OUT)
    return 0


if __name__ == '__main__':
    sys.exit(main())
