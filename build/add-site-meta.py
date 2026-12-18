# -*- coding: utf-8 -*-
"""Idempotent post-build pass: brand signals in the head of every page.

Adds absolute favicon links, og:site_name and application-name to every HTML file,
the WebSite + Organization JSON-LD to the homepage, and appends the brand to any
title that is missing it. Safe to run after every build.
"""
import glob, json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BRAND = "اشتري صح"
ICONS = ('<link rel="icon" href="/favicon.ico" sizes="any">'
         '<link rel="icon" type="image/svg+xml" href="/favicon.svg">'
         '<link rel="icon" type="image/png" sizes="32x32" href="/favicon-32.png">'
         '<link rel="apple-touch-icon" href="/apple-touch-icon.png">')
LD = ('<script type="application/ld+json">' + json.dumps({
    "@context": "https://schema.org",
    "@graph": [
        {"@type": "WebSite", "name": BRAND, "alternateName": "Ishtiri Sah",
         "url": "https://ishtiri-sah.github.io/", "inLanguage": "ar"},
        {"@type": "Organization", "name": BRAND,
         "url": "https://ishtiri-sah.github.io/",
         "logo": {"@type": "ImageObject",
                  "url": "https://ishtiri-sah.github.io/favicon-192.png",
                  "width": 192, "height": 192}},
    ]}, ensure_ascii=False) + '</script>')

changed = {"icons": 0, "site_name": 0, "app_name": 0, "title": 0, "ld": 0}
for path in sorted(glob.glob(ROOT + "/**/*.html", recursive=True)):
    rel = os.path.relpath(path, ROOT)
    if rel == "404.html":
        continue
    s = orig = open(path, encoding="utf-8").read()

    # 1) icon links: drop whatever is there, put the absolute set after the viewport meta
    s = re.sub(r'<link rel="(?:icon|shortcut icon|apple-touch-icon)"[^>]*>', '', s)
    if 'href="/favicon.ico"' not in s:
        m = re.search(r'<meta name="viewport"[^>]*>', s)
        if m:
            s = s[:m.end()] + ICONS + s[m.end():]
            changed["icons"] += 1

    # 2) site name + application name
    if 'property="og:site_name"' not in s:
        m = re.search(r'<meta name="viewport"[^>]*>', s)
        if m:
            s = s[:m.end()] + f'<meta property="og:site_name" content="{BRAND}">' + s[m.end():]
            changed["site_name"] += 1
    if 'name="application-name"' not in s:
        m = re.search(r'<meta name="viewport"[^>]*>', s)
        if m:
            s = s[:m.end()] + f'<meta name="application-name" content="{BRAND}">' + s[m.end():]
            changed["app_name"] += 1

    # 3) brand in the title
    m = re.search(r'<title>(.*?)</title>', s, re.S)
    if m and BRAND not in m.group(1):
        t = m.group(1).strip()
        s = s[:m.start(1)] + f"{t} | {BRAND}" + s[m.end(1):]
        changed["title"] += 1

    # 4) homepage structured data
    if rel == "index.html" and '"@type": "WebSite"' not in s:
        s = s.replace("</head>", LD + "</head>", 1)
        changed["ld"] += 1

    if s != orig:
        open(path, "w", encoding="utf-8").write(s)

print("add-site-meta:", changed)
