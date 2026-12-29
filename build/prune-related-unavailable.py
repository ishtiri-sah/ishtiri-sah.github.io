#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A list that suggests a model must not suggest one you cannot buy.

main, 29 Dec: 24 links on 21 comparison pages pointed at a product the store had stopped selling
or that had no price at all. A link to something that is not there tells the reader the site is
out of date, and the traffic it brings does not pay for that.

A model leaves the lists a week after it went unavailable — the notice is honest for a few days,
and after that the model is history, not a suggestion. The week is read from
`build/data/unavailable-now.json` (`since`), never typed here. A page with no price at all leaves
at once: there is nothing to compare.

    python3 build/prune-related-unavailable.py [--apply]
"""
import datetime
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
# main, 29 Dec: «شيلهم كلهم» for the 24 already there, while the standing rule keeps a model for a
# week after it goes unavailable. --all removes the current ones; the build uses the week.
ALL = '--all' in sys.argv
DATA = os.path.join(ROOT, 'build', 'data', 'unavailable-now.json')
REL = re.compile(r'(<div class="wrap" id="relprod">)(.*?)(</div></div>)', re.S)
CARDS = re.compile(r'(<div class="related">)(.*?)(</div></div></div>)', re.S)
LI = re.compile(r'<li><a href="(/[^"]+\.html)">.*?</a></li>', re.S)
ART = re.compile(r'<article class="card">.*?</article>', re.S)
HREF = re.compile(r'href="(/[^"]+\.html)"')
PNUM = re.compile(r'class="pnum"[^>]*>\s*[\d,]+\s*جنيه')


def state(path):
    if not os.path.exists(path):
        return 'missing'
    t = open(path, encoding='utf-8').read()
    if 'class="unavail"' in t or 'غير متوفر حاليًا' in t or 'مش معروض للبيع' in t:
        return 'unavailable'
    if not PNUM.search(t):
        return 'no price'
    return 'ok'


def main():
    data = json.load(open(DATA, encoding='utf-8')) if os.path.exists(DATA) else {}
    today = datetime.date.today()
    prunable = set()
    for slug, meta in data.items():
        since = (meta or {}).get('since')
        try:
            d = datetime.date.fromisoformat(since) if since else None
        except ValueError:
            d = None
        if d is None or (today - d).days >= 7:
            prunable.add('/prices/%s.html' % slug)
    changed = removed = 0
    for path in sorted(glob.glob(os.path.join(ROOT, 'c*.html'))):
        text = open(path, encoding='utf-8').read()
        original = text

        def drop(url):
            nonlocal removed
            full = os.path.join(ROOT, url.lstrip('/'))
            st = state(full)
            if st == 'no price' or (st == 'unavailable' and (ALL or url in prunable)):
                removed += 1
                return True
            return False

        def rel(m):
            body = m.group(2)
            items = [(x.group(1), x.group(0)) for x in LI.finditer(body)]
            keep = [it for it in items if not drop(it[0])]
            if len(keep) == len(items):
                return m.group(0)
            if len(keep) < 2:
                return m.group(0)          # never empty a list: a list of nothing is worse
            new_body = re.sub(r'<ul>.*?</ul>',
                              '<ul>' + ''.join(it[1] for it in keep) + '</ul>',
                              body, count=1, flags=re.S)
            return m.group(1) + new_body + m.group(3)

        def cards(m):
            body = m.group(2)
            arts = ART.findall(body)
            keep = []
            for a in arts:
                h = HREF.search(a)
                if h is None or not drop(h.group(1)):
                    keep.append(a)
            if len(keep) == len(arts):
                return m.group(0)
            if len(keep) < 2:
                return m.group(0)
            new_body = re.sub(r'<div class="grid">.*</div>(?=</div>$)',
                              '<div class="grid">' + ''.join(keep) + '</div>', body, count=1, flags=re.S)
            return m.group(1) + new_body + m.group(3)

        text = REL.sub(rel, text)
        text = CARDS.sub(cards, text)
        if text != original:
            changed += 1
            if APPLY:
                open(path, 'w', encoding='utf-8').write(text)
    print('related lists %s: %d page(s) changed · %d link(s) removed'
          % ('pruned' if APPLY else 'would prune', changed, removed))
    return 0


if __name__ == '__main__':
    sys.exit(main())
