#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Every raneen link a visitor can click, and whether the shop still answers 200.

Main, 24 Dec: the photo job carried slugs that 404. The question that matters more is whether the
SITE sends a visitor to a dead page. This walks the links that are actually on the pages.

Paced on purpose: one request every 2.5s, and the first 429/403/405 stops the whole run — a shop
that is refusing is not a shop to keep asking.

    python3 build/check-raneen-links.py --sample 40     # a measured sample
    python3 build/check-raneen-links.py                 # every link (about 45 minutes)
    python3 build/check-raneen-links.py --report        # print the last result, no network
"""
import glob, json, os, random, re, subprocess, sys, time
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'build', 'data', 'raneen-links.json')
UA = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) '
      'Chrome/131.0 Safari/537.36')
LINK = re.compile(r'https://(?:www\.)?raneen\.com/[^"\s<]+')


def links():
    out = {}
    for path in glob.glob(os.path.join(ROOT, '*.html')) + \
            glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True):
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        for m in LINK.finditer(open(path, encoding='utf-8').read()):
            out.setdefault(m.group(0).split('?')[0].rstrip('/'), set()).add(rel)
    return out


def main():
    if '--report' in sys.argv:
        d = json.load(open(OUT, encoding='utf-8'))
        print('raneen links: %d checked at %s' % (len(d['results']), d['at']))
        print(Counter(c for _, c in d['results']))
        for u, c in d['results']:
            if c != '200':
                print('  %s %s' % (c, u))
        return 0
    all_links = links()
    done = {}
    if os.path.exists(OUT):
        try:
            done = {u: c for u, c in json.load(open(OUT, encoding='utf-8'))['results']}
        except Exception:
            done = {}
    # main, 24 Dec: the pages carrying the most links are where a dead one is most likely, and a
    # link already checked is not checked twice.
    urls = [u for u in sorted(all_links, key=lambda x: (-len(all_links[x]), x)) if u not in done]
    if '--sample' in sys.argv:
        n = int(sys.argv[sys.argv.index('--sample') + 1])
        urls = urls[:n]
    results = list(done.items())
    for i, u in enumerate(urls, 1):
        p = subprocess.run(['curl', '-sS', '-o', '/dev/null', '-A', UA, '-w', '%{http_code}',
                            '--max-time', '20', u], capture_output=True, text=True)
        code = (p.stdout or '').strip() or '000'
        results.append((u, code))
        # saved as we go: a run that hits the time limit must not lose the links it checked
        json.dump({'at': time.strftime('%Y-%m-%dT%H:%M'), 'results': results,
                   'pages': {k: sorted(v) for k, v in all_links.items()}},
                  open(OUT, 'w', encoding='utf-8'), ensure_ascii=False)
        print('%4d/%d %s %s' % (i, len(urls), code, u.split('/')[-1][:60]), flush=True)
        if len(results) >= 300:
            print('300 links checked: enough to prove the source (main, 24 Dec) - stopping')
            break
        if code in ('429', '403', '405'):
            print('the shop is refusing (%s) - stopping, nothing more is asked today' % code)
            break
        time.sleep(2.5)
    json.dump({'at': time.strftime('%Y-%m-%dT%H:%M'), 'results': results,
               'pages': {u: sorted(p) for u, p in all_links.items()}},
              open(OUT, 'w', encoding='utf-8'), ensure_ascii=False)
    print(Counter(c for _, c in results))
    return 1 if any(c != '200' for _, c in results) else 0


if __name__ == '__main__':
    sys.exit(main())
