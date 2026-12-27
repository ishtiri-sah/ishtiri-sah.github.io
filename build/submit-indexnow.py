#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tell IndexNow (Bing and the other engines that accept it) which URLs just changed.

Google ignores IndexNow; Bing does not, and a push it hears about is crawled in hours instead
of weeks. The key lives at the repo root as <key>.txt, which the site serves as text/plain —
IndexNow checks it before accepting anything.

The ping runs after the push, not inside the build (main, 27 Dec): a page that is not live yet
must not be announced, and the build runs before the push, so a page created in the build was
never announced at all. --after-push waits for GitHub Pages to serve the changed URLs and sends
every one that answers 200; anything still refusing after the timeout is logged as failed and
kept out of the hash store so the next build tries it again.

    python3 build/submit-indexnow.py            # changed in the last 24h and live
    python3 build/submit-indexnow.py --all      # every URL in the sitemaps
"""
import datetime
import glob
import json
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOST = 'ishtiri-sah.github.io'
BASE = 'https://%s/' % HOST
NS = {'s': 'http://www.sitemaps.org/schemas/sitemap/0.9'}
ENDPOINTS = ('https://api.indexnow.org/indexnow', 'https://www.bing.com/indexnow')


def key():
    for p in glob.glob(os.path.join(ROOT, '[0-9a-f]' * 1 + '*.txt')):
        name = os.path.basename(p)[:-4]
        if re.fullmatch(r'[0-9a-f]{32}', name):
            return name
    sys.exit('no IndexNow key file at the repo root (expected <32 hex>.txt)')


def sitemap_urls():
    out = []
    idx = os.path.join(ROOT, 'sitemap.xml')
    if not os.path.exists(idx):
        return out
    for e in ET.parse(idx).getroot().findall('.//s:loc', NS):
        child = os.path.join(ROOT, e.text.replace(BASE, ''))
        if os.path.exists(child):
            out += [x.text for x in ET.parse(child).getroot().findall('.//s:loc', NS)]
    return out


def changed_urls():
    try:
        out = subprocess.run(['git', 'log', '--since=24 hours ago', '--name-only',
                              '--pretty=format:'], cwd=ROOT, capture_output=True, text=True).stdout
    except Exception:
        return []
    urls = set()
    for line in out.splitlines():
        line = line.strip()
        if not line.endswith('.html'):
            continue
        if line == 'index.html':
            urls.add(BASE)
        elif line.endswith('/index.html'):
            urls.add(BASE + line[:-len('index.html')])
        else:
            urls.add(BASE + line)
    return sorted(urls)


def content_changed_urls():
    """URLs whose text actually changed since the last build, ignoring dates and build stamps.

    Main, 24 Dec: the git-based list announced 1,497 URLs because every page carries a build
    stamp and a rewritten price-history block. A ping that fires for a date change teaches the
    engine to ignore the ping. Only a hash of the text that a reader would notice counts.
    """
    import importlib.util
    spec = importlib.util.spec_from_file_location('ch', os.path.join(ROOT, 'build', 'content-hash.py'))
    ch = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ch)
    old = json.load(open(ch.STORE, encoding='utf-8')) if os.path.exists(ch.STORE) else {}
    out = []
    for path in sorted(glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True)):
        if os.sep + 'build' + os.sep in path or os.sep + '.git' + os.sep in path:
            continue
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        if old.get(rel) == ch.digest(path):
            continue
        if rel == 'index.html':
            out.append(BASE)
        elif rel.endswith('/index.html'):
            out.append(BASE + rel[:-len('index.html')])
        else:
            out.append(BASE + rel)
    return out


def live(url):
    try:
        req = urllib.request.Request(url, method='HEAD', headers={'User-Agent': 'Mozilla/5.0'})
        return urllib.request.urlopen(req, timeout=20).status == 200
    except Exception:
        return False


def status_of(url):
    try:
        req = urllib.request.Request(url, method='GET', headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception:
        return 0


def wait_for_deploy(urls, timeout=240, every=10):
    """Poll until every changed URL answers 200, then return each one's status.

    A page that already existed answers 200 straight away; the wait is for the ones the push
    just created. Whatever still refuses after the timeout is reported, not announced.
    """
    deadline = time.time() + timeout
    res = {}
    while True:
        with ThreadPoolExecutor(max_workers=16) as pool:
            res = dict(zip(urls, pool.map(status_of, urls)))
        if all(v == 200 for v in res.values()) or time.time() >= deadline:
            return res
        time.sleep(every)


def main():
    k = key()
    failed = []
    if '--after-push' in sys.argv:
        known = set(sitemap_urls())
        cand = [u for u in content_changed_urls() if u in known]
        if not cand:
            print('indexnow: nothing changed to announce')
            return 0
        print('indexnow: waiting for %d changed url(s) to be served' % len(cand))
        res = wait_for_deploy(cand)
        urls = [u for u in cand if res.get(u) == 200]
        failed = [u for u in cand if res.get(u) != 200]
        if failed:
            print('indexnow: %d url(s) still not 200 after the wait and were not sent' % len(failed))
            for u in failed[:10]:
                print('   failed %s %s' % (res.get(u), u))
    if '--file' in sys.argv:
        # a named list: the pages Search Console already shows impressions for, plus the hubs a
        # visitor lands on. Announcing 1,497 URLs of a young domain is noise, not a signal.
        path = sys.argv[sys.argv.index('--file') + 1]
        known = set(sitemap_urls())
        want = [l.strip() for l in open(path, encoding='utf-8') if l.strip()]
        urls = [u for u in want if u in known]
        missing = [u for u in want if u not in known]
        if missing:
            print('indexnow: %d url(s) are not in any sitemap and were not sent' % len(missing))
    elif '--all' in sys.argv:
        urls = sorted(set(sitemap_urls()))
    else:
        known = set(sitemap_urls())
        cand = [u for u in content_changed_urls() if u in known]
        with ThreadPoolExecutor(max_workers=16) as pool:
            urls = [u for u, ok in zip(cand, pool.map(live, cand)) if ok]
    if not urls:
        print('indexnow: nothing changed and live to announce')
        return 0
    body = json.dumps({'host': HOST, 'key': k, 'keyLocation': BASE + k + '.txt',
                       'urlList': urls}).encode()
    bad = 0
    for ep in ENDPOINTS:
        try:
            r = urllib.request.urlopen(urllib.request.Request(
                ep, data=body, headers={'Content-Type': 'application/json; charset=utf-8'}),
                timeout=60)
            print('indexnow %-38s %s %d urls' % (ep, r.status, len(urls)))
            if r.status not in (200, 202):
                bad += 1
        except urllib.error.HTTPError as e:
            print('indexnow %-38s HTTP %s' % (ep, e.code))
            bad += 1
        except Exception as e:
            print('indexnow %-38s %s' % (ep, str(e)[:80]))
            bad += 1
    if not bad and '--file' not in sys.argv and '--all' not in sys.argv:
        # the announced pages are now the known state: the next ping must not repeat them
        subprocess.run([sys.executable, os.path.join(ROOT, 'build', 'content-hash.py'), '--write'],
                       cwd=ROOT, capture_output=True)
        if failed:
            # a page that never went live must stay "changed" so the next ping announces it
            store = os.path.join(ROOT, 'build', 'data', 'content-hashes.json')
            try:
                data = json.load(open(store, encoding='utf-8'))
                for u in failed:
                    rel = u.replace(BASE, '') or 'index.html'
                    if rel.endswith('/'):
                        rel += 'index.html'
                    data.pop(rel, None)
                json.dump(data, open(store, 'w', encoding='utf-8'), ensure_ascii=False,
                          indent=0, sort_keys=True)
            except Exception as e:
                print('indexnow: could not keep failed pages out of the hash store: %s' % str(e)[:80])
    # one line per run, not one file per day overwritten by the next run: a second ping in the
    # same day used to erase the first one's record (27 Dec)
    log = os.path.join(ROOT, 'build', 'data', 'indexnow-%s.json' % datetime.date.today())
    runs = []
    if os.path.exists(log):
        try:
            prev = json.load(open(log, encoding='utf-8'))
            runs = prev.get('runs') if isinstance(prev, dict) and 'runs' in prev else [prev]
        except Exception:
            runs = []
    runs.append({'at': datetime.datetime.now().isoformat(timespec='seconds'), 'count': len(urls),
                 'urls': urls, 'failed': failed})
    json.dump({'runs': runs}, open(log, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
