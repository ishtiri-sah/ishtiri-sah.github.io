#!/usr/bin/env python3
"""Gate: a buy link on a page must not answer 404.

Main, 22 Dec: a washer page carried a samsung URL that had moved, and nothing caught it - a dead
link on a price page is worse than no link, because the visitor leaves the page and lands on
nothing.

Only a 404 proves a link is dead. A 403 or 429 is the shop refusing an automated request (2B
answers 403 to every curl), and a timeout says nothing at all, so neither is counted. Results are
cached in build/data/buy-link-status.json so a build does not re-ask a thousand shops; --refresh
re-checks the links whose result is oldest or missing, at most N per run.

    python3 build/check-dead-buy-links.py             check the cache, fail on a dead link
    python3 build/check-dead-buy-links.py --refresh 40 re-check up to 40 links first
"""
import glob
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(ROOT, 'build', 'data', 'buy-link-status.json')
UA = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/126 Safari/537.36')
# samsung answers a real 404 for a product it dropped and 200 for a live one, so it is checked.
# 2b and raneen answer 403 to every automated request: a refusal is not a dead link, and they are
# left to the browser reads.
SKIP_HOSTS = ('amazon.', '2b.com.eg', 'raneen.com', 'facebook.', 'tiktok.',
              'youtube.', 'fonts.', 'ishtiri-sah.github.io', 'google.')
# the class and the href come in either order across the site's templates
BUY = re.compile(r'<a[^>]*class="pbtn"[^>]*href="(https?://[^"]+)"|<a[^>]*href="(https?://[^"]+)"[^>]*class="pbtn"')


def links():
    out = {}
    for p in glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True):
        rel = os.path.relpath(p, ROOT)
        if rel.startswith('build' + os.sep) or rel.startswith('.'):
            continue
        s = open(p, encoding='utf-8').read()
        if 'data-delisted="1"' in s:
            continue
        for m in BUY.finditer(s):
            u = m.group(1) or m.group(2)
            if any(h in u for h in SKIP_HOSTS):
                continue
            out.setdefault(u.split('?')[0], set()).add(rel)
    return out


def check(url, timeout=8):
    try:
        r = subprocess.run(['curl', '-s', '-o', '/dev/null', '-m', str(timeout), '-A', UA,
                            '-w', '%{http_code}', url], capture_output=True, timeout=timeout + 2)
        return r.stdout.decode().strip() or '000'
    except subprocess.TimeoutExpired:
        return '000'


def main():
    cache = json.load(open(CACHE, encoding='utf-8')) if os.path.exists(CACHE) else {}
    live = links()
    if '--refresh' in sys.argv:
        i = sys.argv.index('--refresh')
        n = int(sys.argv[i + 1]) if i + 1 < len(sys.argv) else 40
        todo = sorted(live, key=lambda u: cache.get(u, {}).get('checked_at', ''))[:n]
        for u in todo:
            code = check(u)
            cache[u] = {'code': code, 'checked_at': __import__('datetime').datetime.now().isoformat(timespec='seconds')}
            print('  %s %s' % (code, u[:90]))
        json.dump(cache, open(CACHE, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    dead = [(u, sorted(v)[:3]) for u, v in live.items() if cache.get(u, {}).get('code') == '404']
    unknown = sum(1 for u in live if u not in cache)
    if dead:
        print('dead buy links: %d of %d checked link(s), %d never checked'
              % (len(dead), len(live), unknown))
        for u, pages in dead[:15]:
            print('  404 %s  on %s' % (u[:80], ', '.join(pages)))
        return 1
    skipped = sum(1 for _ in glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True))
    print('dead buy links: %d link(s), none answers 404 (%d never checked yet)' % (len(live), unknown))
    print('  coverage: 2B and raneen links are NOT checked here - both answer 403 to any automated '
          'request, so their links are only ever verified by a browser read')
    return 0


if __name__ == '__main__':
    sys.exit(main())
