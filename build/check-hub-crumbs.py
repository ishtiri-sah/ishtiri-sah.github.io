#!/usr/bin/env python3
"""Gate: every crawlable hub/category page carries a breadcrumb line.

Covers the top-level section hubs (c*.html, cat-*.html, phones.html, comps.html)
and every prices/**/index.html. Skips the home page, about/privacy/credits, 404
and noindex redirect stubs, which have no place in a trail.
"""
import glob, os, re, sys

SKIP = {"index.html", "about.html", "privacy.html", "credits.html", "404.html"}
targets = []
for p in sorted(glob.glob("*.html")):
    if p in SKIP:
        continue
    t = open(p, encoding="utf-8").read()
    if "noindex" in t or "<h1" not in t:
        continue
    if p.startswith(("c", "cat-", "phones", "comps")):
        targets.append(p)
for p in sorted(glob.glob("prices/**/index.html", recursive=True)):
    t = open(p, encoding="utf-8").read()
    if "noindex" in t or "<h1" not in t:
        continue
    targets.append(p)

CRUMB = re.compile(r'(?:class="crumb"|class="meta")[^>]*>(?:(?!</(?:p|span)>).)*?الرئيسية', re.S)

def has_crumb(t):
    m = re.search(r"<h1", t)
    head = t[max(0, m.start() - 600):m.start()] if m else ""
    return bool(CRUMB.search(head))

missing = [p for p in targets if not has_crumb(open(p, encoding="utf-8").read())]
for p in missing:
    print(f"{p}: hub page with no breadcrumb line")
print(f"hub crumbs: {len(targets)} hub pages checked · {len(missing)} without a crumb")
sys.exit(1 if missing else 0)
