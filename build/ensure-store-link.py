#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A page that shows a price always carries the way to the product, after every writer has run.

main, 31 Dec: two samsung pages lost their product button on every build — some writer rewrites the
price box and the button is not part of what it writes. Chasing the writer is one fix; the durable one
is a last pass that reads the record and puts the button back, so no writer can leave a price with no
exit behind it.

The url is never composed: it is the newest read's own source for that page, and it is only used when
it is on the store the page names. A page whose record has no source is reported, not guessed.

    python3 build/ensure-store-link.py [--apply]
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
DEAD = os.path.join(ROOT, 'build', 'data', '2b-dead.json')

PNUM = re.compile(r'class="pnum"[^>]*>\s*[\d,٠-٩]')
BOX = re.compile(r'<div class="pbx"[^>]*>.*?</div>', re.S)
PBTN = re.compile(r'<a class="pbtn"[^>]*href="(https?://[^"]+)"')
LABEL = re.compile(r'class="plab"[^>]*>([^<]*)')

# the store a page names, and the host its product link must be on
STORES = [
    ('2b', '2b.com.eg', '2B'),
    ('رنين', 'raneen.com', 'رنين'),
    ('raneen', 'raneen.com', 'رنين'),
    ('سامسونج', 'samsung.com', 'سامسونج مصر'),
    ('btech', 'btech.com', 'btech'),
]


def store_for(label):
    key = (label or '').lower()
    for needle, host, name in STORES:
        if needle in key:
            return host, name
    return None, None


def newest_sources():
    out = {}
    path = os.path.join(ROOT, 'build', 'data', 'price-history.jsonl')
    for line in open(path, encoding='utf-8'):
        line = line.strip()
        if not line:
            continue
        try:
            r = json.loads(line)
        except ValueError:
            continue
        page = r.get('page')
        if not page or not (r.get('source') or '').strip():
            continue
        cur = out.get(page)
        if cur is None or (r.get('read_at') or '') >= (cur.get('read_at') or ''):
            out[page] = r
    return out


def main():
    newest = newest_sources()
    # a url the browser sweep found dead is not a way to the product: the shop answers it with a
    # search page, and a button that lands the reader somewhere else is worse than no button
    dead = set()
    if os.path.exists(DEAD):
        dead = {d['url'] if isinstance(d, dict) else d
                for d in json.load(open(DEAD, encoding='utf-8'))}
    added, no_source, no_host, dead_link, media_link = 0, [], [], [], []
    for path in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
        if path.endswith('index.html'):
            continue
        text = open(path, encoding='utf-8').read()
        box = BOX.search(text)
        if not box or not PNUM.search(box.group(0)):
            continue
        if PBTN.search(text):
            continue
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        rec = newest.get(rel)
        if not rec:
            no_source.append(rel)
            continue
        lab = LABEL.search(box.group(0))
        host, name = store_for(lab.group(1) if lab else '')
        url = rec['source']
        # a read whose source is a picture is not a product page: two Toshiba kitchen pages had a
        # button pointing at a .jpg, so the reader landed on an image instead of the product
        if '/media/' in url or url.lower().endswith(('.jpg', '.jpeg', '.png', '.webp')):
            media_link.append(rel)
            continue
        if url in dead:
            dead_link.append(rel)
            continue
        if host and host not in url:
            no_host.append('%s: page says %s, the record points at %s' % (rel, name, url))
            continue
        btn = '<a class="pbtn" href="%s" target="_blank" rel="noopener">شوف المنتج على %s</a>' % (
            url, name or 'المتجر')
        new = text.replace(box.group(0), box.group(0).replace('</div>', btn + '</div>'), 1)
        if APPLY:
            open(path, 'w', encoding='utf-8').write(new)
        added += 1
        print('%s %s' % ('button added to' if APPLY else 'would add a button to', rel))
    for s in no_source[:10]:
        print('no source in the record: ' + s)
    for s in no_host[:10]:
        print('SKIP ' + s)
    for s in media_link[:10]:
        print('no button, the recorded link is a picture, not a product: ' + s)
    for s in dead_link[:10]:
        print('no button, the recorded link is dead: ' + s)
    print('store link repair: %d button(s) %s · %d page(s) with no source · %d refused · '
          '%d left without a button because the link is dead · %d because it is a picture'
          % (added, 'added' if APPLY else '[dry]', len(no_source), len(no_host), len(dead_link),
             len(media_link)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
