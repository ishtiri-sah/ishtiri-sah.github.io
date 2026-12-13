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

def sync_itemlist(path):
    """Rebuild the page's ItemList JSON-LD from the cards that are actually on it.

    Why: moving a card left the structured data still naming the old page, so Google
    was told a page lists an article it no longer shows.
    """
    import json
    html = open(path, encoding="utf-8").read()
    cards = CARD.findall(html)
    items = []
    for card in cards:
        m = re.search(r'<h3[^>]*>\s*<a href="([^"]+)"[^>]*>(.*?)</a>', card, re.S)
        if not m:
            continue
        href, title = m.group(1), re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", m.group(2))).strip()
        items.append({"@type": "ListItem", "position": len(items) + 1,
                      "url": "https://ishtiri-sah.github.io/" + href, "name": title})
    if not items:
        return 0

    def repl(m):
        try:
            d = json.loads(m.group(1))
        except Exception:
            return m.group(0)
        if not isinstance(d, dict) or d.get("@type") != "ItemList":
            return m.group(0)
        d["itemListElement"] = items
        return '<script type="application/ld+json">' + json.dumps(d, ensure_ascii=False) + "</script>"

    new = re.sub(r'<script type="application/ld\+json">(.*?)</script>', repl, html, flags=re.S)
    if new != html:
        open(path, "w", encoding="utf-8").write(new)
        return 1
    return 0


def sync_all():
    changed = 0
    for page in ("cat-kitchen.html", "cat-home.html", "cat-audio.html", "cat-computer.html",
                 "cat-watches.html", "cat-storage.html", "cat-care.html", "cat-accessories.html",
                 "phones.html"):
        p = os.path.join(ROOT, page)
        if os.path.exists(p):
            changed += sync_itemlist(p)
    print("itemList synced on", changed, "pages")


if __name__ == "__main__":
    sync_all()
