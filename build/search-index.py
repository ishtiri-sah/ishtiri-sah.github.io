#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Write search-index.json from the home page's own search index.

The home page carries the index inline (a JS array of {t, u, k}). The header search
on every page needs the same list, and two hand-kept lists drift. So the home page's
array stays the source, and this script derives the JSON from it. Run it after any
change to that array.

Run from the repo root:  python3 build/search-index.py
"""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.environ.get("SITE_ROOT") or os.path.dirname(HERE)

src = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
m = re.search(r"var idx=(\[.*?\]);", src, re.S)
if not m:
    raise SystemExit("search index not found in index.html")

data = json.loads(m.group(1))
out = os.path.join(ROOT, "search-index.json")
json.dump(data, open(out, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print("search-index.json:", len(data), "entries,", os.path.getsize(out), "bytes")
