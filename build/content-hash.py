#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""What actually changed on a page, ignoring the two things that change every build.

Main, 24 Dec: the IndexNow ping sent 1,497 URLs because the price-history block is rewritten on
every page every day, and a read date is rewritten whenever a price is re-read. Announcing that
is not a change, it is noise, and noise teaches the engine to ignore us.

So a page's identity for announcing is its text with the history block and every read/update
date removed. Same hash as last build means nothing a reader would notice changed.

    python3 build/content-hash.py            report what changed since the stored hashes
    python3 build/content-hash.py --write    store today's hashes
"""
import glob, hashlib, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STORE = os.path.join(ROOT, 'build', 'data', 'content-hashes.json')
APPLY = '--write' in sys.argv
DROP = [
    re.compile(r'<!--history:start-->.*?<!--history:end-->', re.S),
    re.compile(r'<p class="sub readline">.*?</p>', re.S),
    re.compile(r'السعر مقروء[^<]{0,80}', re.S),
    re.compile(r'آخر قراية[^<]{0,80}', re.S),
    re.compile(r'مقروء[ة]?\s+\d{1,2}\s+\S+\s+\d{4}', re.S),
    re.compile(r'آخر تحديث[^<]{0,40}', re.S),
    re.compile(r'الأسعار[^<]{0,40}مقروء[^<]{0,60}', re.S),
    # «آخر بناء» is today on every page every day: it is a build stamp, not a change
    re.compile(r'<p class="buildline">.*?</p>', re.S),
]


def digest(path):
    t = open(path, encoding='utf-8').read()
    for pat in DROP:
        t = pat.sub('', t)
    t = re.sub(r'\s+', ' ', t)
    return hashlib.sha1(t.encode('utf-8')).hexdigest()


def main():
    old = json.load(open(STORE, encoding='utf-8')) if os.path.exists(STORE) else {}
    pages = [p for p in sorted(glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True))
             if os.sep + 'build' + os.sep not in p and os.sep + '.git' + os.sep not in p]
    new, changed = {}, []
    for p in pages:
        rel = os.path.relpath(p, ROOT).replace(os.sep, '/')
        h = digest(p)
        new[rel] = h
        if old.get(rel) and old[rel] != h:
            changed.append(rel)
    print('content: %d page(s), %d changed since the stored hashes, %d new%s'
          % (len(pages), len(changed), sum(1 for r in new if r not in old),
             '' if APPLY else ' (dry run)'))
    for c in changed[:15]:
        print('  ', c)
    if APPLY:
        json.dump(new, open(STORE, 'w', encoding='utf-8'), ensure_ascii=False, indent=0, sort_keys=True)
    return 0


if __name__ == '__main__':
    sys.exit(main())
