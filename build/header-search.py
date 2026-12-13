#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Put a search box in the header of every page, and keep it working while the
visitor scrolls.

The home page already had a search box, but it lived inside the hero and scrolled
away, which is the one thing every site we benchmark against does differently: the
search stays with you. This pass adds one small button and one panel to the header
of every page and loads a shared script; nothing else on the page changes.

The index is search-index.json at the site root, generated from the home page's own
search index by build/search-index.py, so there is one list, not two.

The panel comes with a veil: while it is open the page behind it is dimmed and
unclickable, so the hero's own search box does not sit there competing with it.

Idempotent: a page that already has the button and the veil is left alone.

Run from the repo root:  python3 build/header-search.py
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.environ.get("SITE_ROOT") or os.path.dirname(HERE)

BTN = ('<button type="button" class="hs-btn" aria-label="ابحث في الموقع" aria-expanded="false">'
       '<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true" focusable="false">'
       '<circle cx="10.5" cy="10.5" r="6.5" fill="none" stroke="currentColor" stroke-width="2"/>'
       '<path d="M15.5 15.5L21 21" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>'
       '</svg></button>')

VEIL = '<div class="hs-veil" hidden></div>'

PANEL = ('<div class="hs" hidden><div class="wrap hs-wrap">'
         '<input id="hsq" type="search" autocomplete="off" placeholder="دوّر على منتج أو مقارنة" aria-label="ابحث في الموقع">'
         '<div class="hs-res" id="hsr" aria-live="polite"></div></div></div>')


def main():
    changed = 0
    for dirpath, dirnames, filenames in os.walk(ROOT):
        if any(part.startswith(".") or part in ("build", "img", "node_modules") for part in dirpath[len(ROOT):].split(os.sep) if part):
            continue
        for name in filenames:
            if not name.endswith(".html") or name == "404.html":
                continue
            path = os.path.join(dirpath, name)
            rel_dir = os.path.relpath(dirpath, ROOT)
            depth = 0 if rel_dir == "." else len(rel_dir.split(os.sep))
            prefix = "../" * depth
            s = open(path, encoding="utf-8").read()
            if 'class="hs-btn"' in s:
                # pages built before the veil existed: add it, leave the rest alone
                if 'class="hs-veil"' not in s and PANEL in s:
                    s = s.replace(PANEL, PANEL + VEIL, 1)
                    open(path, "w", encoding="utf-8").write(s)
                    changed += 1
                continue
            m = re.search(r'(<span class="navcur">[^<]*</span>)', s)
            if not m:
                print("  skip (no navcur):", os.path.relpath(path, ROOT))
                continue
            s = s[:m.end()] + BTN + s[m.end():]
            s = s.replace("</header>", "</header>" + PANEL + VEIL, 1)
            s = s.replace("</body>", f'<script src="{prefix}search.js" defer></script></body>', 1)
            open(path, "w", encoding="utf-8").write(s)
            changed += 1
    print("header-search: pages updated", changed)


if __name__ == "__main__":
    main()
