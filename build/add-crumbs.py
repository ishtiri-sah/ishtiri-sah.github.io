#!/usr/bin/env python3
"""Add a breadcrumb line to hub/category pages that have none.

Explicit map: every entry names its own section, so nothing is guessed.
Idempotent: a page that already carries class="crumb" is left alone.
"""
import re, sys

CRUMBS = {
    "phones.html": '<p class="crumb"><a href="index.html">الرئيسية</a> / <a href="prices/">الأسعار</a> / موبايلات</p>',
    "cat-accessories.html": '<p class="crumb"><a href="index.html">الرئيسية</a> / <a href="prices/">الأسعار</a> / إكسسوارات</p>',
    "cat-watches.html": '<p class="crumb"><a href="index.html">الرئيسية</a> / <a href="prices/">الأسعار</a> / ساعات</p>',
    "comps.html": '<p class="crumb"><a href="index.html">الرئيسية</a> / مقارنات</p>',
}

added = 0
for path, crumb in CRUMBS.items():
    t = open(path, encoding="utf-8").read()
    if 'class="crumb"' in t:
        print(f"{path}: already has a crumb")
        continue
    m = re.search(r'<h1', t)
    if not m:
        print(f"{path}: NO <h1> to anchor the crumb, skipped", file=sys.stderr)
        continue
    t = t[:m.start()] + crumb + " " + t[m.start():]
    open(path, "w", encoding="utf-8").write(t)
    added += 1
    print(f"{path}: crumb added")
print(f"pages changed: {added} of {len(CRUMBS)}")
