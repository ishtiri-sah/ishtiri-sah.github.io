#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Put every article card on the category page it belongs to, and only there.

Two defects this fixes, both found by build/audit-site.py:

  - one article listed on two category pages that contradict each other (a kettle on
    the kitchen page AND the home-appliances page)
  - one article on a category page it does not belong to (a hair dryer and a baby
    monitor on the kitchen page)

comps.html is the master list of every comparison and is left alone on purpose: being
on comps.html as well is not a conflict.

Idempotent: a card already on its target page is skipped, a card already removed from
the wrong page is skipped.

Run from the repo root:  python3 build/fix-categories.py
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.environ.get("SITE_ROOT") or os.path.dirname(HERE)

CARD = re.compile(r'<article class="card">.*?</article>', re.S)

# href -> (page it must leave, page it must live on)
MOVES = [
    # a laptop guide is not a home appliance, and a blender is not a home appliance either
    ("c52.html", "cat-home.html", "cat-computer.html"),
    ("p33.html", "cat-home.html", "cat-computer.html"),
    ("c47.html", "cat-home.html", "cat-kitchen.html"),
    ("p28.html", "cat-home.html", "cat-kitchen.html"),
    # kettles, toasters and microwaves are kitchen appliances, not home appliances
    ("c49.html", "cat-home.html", "cat-kitchen.html"),
    ("p32.html", "cat-home.html", "cat-kitchen.html"),
    ("c51.html", "cat-home.html", "cat-kitchen.html"),
    ("p30.html", "cat-home.html", "cat-kitchen.html"),
    ("c48.html", "cat-home.html", "cat-kitchen.html"),
    ("p29.html", "cat-home.html", "cat-kitchen.html"),
    # a hair dryer and a bottle sterilizer are personal/baby care, not cooking
    ("c68.html", "cat-kitchen.html", "cat-care.html"),
    ("c63.html", "cat-kitchen.html", "cat-care.html"),
    ("p44.html", "cat-kitchen.html", "cat-care.html"),
    # a baby monitor is a home device
    ("c78.html", "cat-kitchen.html", "cat-home.html"),
    ("p59.html", "cat-kitchen.html", "cat-home.html"),
]


def read(p):
    return open(os.path.join(ROOT, p), encoding="utf-8").read()


def write(p, s):
    open(os.path.join(ROOT, p), "w", encoding="utf-8").write(s)


def cards_of(html):
    return {re.search(r'<a href="([^"]+)"', c).group(1): c for c in CARD.findall(html)}


def main():
    moved = removed = 0
    for href, wrong, right in MOVES:
        w = read(wrong)
        wc = cards_of(w)
        block = wc.get(href)
        if block:
            w = w.replace(block, "", 1)
            write(wrong, w)
            removed += 1
        else:
            # not on the wrong page; take the markup from the right page or skip
            rc = cards_of(read(right))
            block = rc.get(href)
        if not block:
            print("  no card markup for", href)
            continue
        r = read(right)
        if 'href="%s"' % href in r:
            continue
        r = r.replace('<div class="grid">', '<div class="grid">' + block, 1)
        write(right, r)
        moved += 1
        print("  %s -> %s" % (href, right))
    print("fix-categories: removed %d, moved %d" % (removed, moved))


if __name__ == "__main__":
    main()
