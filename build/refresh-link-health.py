#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fetch every product link a card points at, and record whether the page is the product.

main, 26 Dec: eight btech links returned a 200 whose title was just "بي.تك" - a soft 404. A visitor
taps "شوف السعر" and lands on nothing. A status code proves the server answered, not that the page
holds the product, so this reads the page's title and og:title and compares them with the card name.

Amazon links are recorded as skipped: the platform refuses us there, and the links work for a reader.

    python3 build/refresh-link-health.py [--max N] [--days 3]
"""
import glob, json, os, re, subprocess, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from linkrules import verdict
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
OUT = 'build/data/link-health.json'
CARD = re.compile(r'<section class="model">.*?</section>', re.S)
H3 = re.compile(r'<h3>(.*?)</h3>', re.S)
SKIP_HOSTS = ('amazon.',)
UA = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/126.0 Safari/537.36')
MAXN = int(sys.argv[sys.argv.index('--max') + 1]) if '--max' in sys.argv else 400
DAYS = int(sys.argv[sys.argv.index('--days') + 1]) if '--days' in sys.argv else 3


def fetch(url):
    try:
        out = subprocess.run(['curl', '-sL', '--max-time', '25', '-A', UA, '-w', '\n@@%{http_code}', url],
                             capture_output=True, text=True).stdout
        code = out.rsplit('@@', 1)[-1].strip()
        head = out[:200000]
        t = re.search(r'<title[^>]*>(.*?)</title>', head, re.S | re.I)
        og = re.search(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']*)', head, re.I) or \
             re.search(r'<meta[^>]+content=["\']([^"\']*)["\'][^>]+property=["\']og:title["\']', head, re.I)
        title = re.sub(r'\s+', ' ', (t.group(1) if t else '')).strip()
        ogt = re.sub(r'\s+', ' ', (og.group(1) if og else '')).strip()
        return code, title, ogt
    except Exception as e:
        return 'ERR', str(e)[:80], ''


def main():
    health = json.load(open(OUT, encoding='utf-8')) if os.path.exists(OUT) else {}
    now = time.time()
    jobs = []
    for page in sorted(glob.glob('*.html')):
        t = open(page, encoding='utf-8').read()
        for c in CARD.findall(t):
            m = re.search(r'href="(https?://[^"]+)"', c)
            h = H3.search(c)
            if not m or not h:
                continue
            url = m.group(1)
            if any(s in url for s in SKIP_HOSTS):
                health.setdefault(url, {'skipped': 'amazon', 'at': now})
                continue
            rec = health.get(url)
            if rec and not rec.get('skipped') and now - rec.get('at', 0) < DAYS * 86400:
                continue
            name = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', h.group(1))).strip()
            jobs.append((page, name, url))
    if '--all' in sys.argv:
        # main, 26 Dec: the gate only ever looked at the 207 links inside cards, while the site
        # carries 3,207 distinct store URLs. --all sweeps every external link that points at a
        # shop or a product page, most-used first, so coverage grows from the links that matter.
        SKIP = ('fonts.googleapis.com', 'fonts.gstatic.com', 'www.youtube.com', 'www.tiktok.com',
                'www.facebook.com', 'ishtiri-sah.github.io', 'creativecommons.org',
                'commons.wikimedia.org', 'www.flickr.com', 'res.cloudinary.com', 'www.usb.org',
                'www.amazon.')
        counts = {}
        for page in sorted(glob.glob('*.html')):
            t = open(page, encoding='utf-8').read()
            for m in re.finditer(r'href="(https?://[^"]+)"', t):
                u = m.group(1)
                if any(sk in u for sk in SKIP):
                    continue
                counts.setdefault(u, [page, 0])[1] += 1
        extra = sorted(counts.items(), key=lambda kv: -kv[1][1])
        for u, (page, n) in extra:
            rec = health.get(u)
            if rec and now - rec.get('at', 0) < DAYS * 86400:
                continue
            jobs.append((page, '', u))
    jobs = jobs[:MAXN]
    print('links to check now: %d' % len(jobs))

    def work(j):
        page, name, url = j
        code, title, ogt = fetch(url)
        ok, why = verdict(name, code, title, ogt)
        return url, {'page': page, 'name': name, 'status': code, 'title': title[:300],
                     'og': ogt[:200], 'ok': ok, 'why': why, 'at': time.time()}
    with ThreadPoolExecutor(max_workers=6) as ex:
        for url, rec in ex.map(work, jobs):
            health[url] = rec
    json.dump(health, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    bad = [u for u, r in health.items() if r.get('ok') is False]
    blocked = [u for u, r in health.items() if r.get('ok') is None]
    print('blocked (unverifiable): %d' % len(blocked))
    print('checked %d · bad links now: %d' % (len(jobs), len(bad)))
    for u in bad[:10]:
        print('  BAD %s | %s | %s' % (health[u].get('page', '-'), u[:70], health[u].get('why', '')[:70]))
    return 0


if __name__ == '__main__':
    sys.exit(main())
