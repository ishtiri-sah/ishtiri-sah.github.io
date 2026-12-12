#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rebuild the per-section model strips on /prices/index.html from the data files.

build-prices.py rewrites /prices/index.html and each section builder injects its own
block once, then stops ("already lists the section"). So when a section gains a model,
the new page gets no link from /prices/ and ends up reachable from its hub only.
This script regenerates every model strip from the section's JSON, so the list is
always complete. It is idempotent and runs after the section builders.

Run from the repo root:  python3 build/refresh-index-blocks.py
"""
import html
import importlib.util
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
INDEX = os.path.join(ROOT, "prices", "index.html")

_spec = importlib.util.spec_from_file_location("bp", os.path.join(HERE, "build-prices.py"))
bp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(bp)

# models heading on /prices/ -> (link prefix, data file)
SECTIONS = [
    ("كل لابتوب بسعره", "laptops/", "laptop-prices-2b.json"),
    ("كل سماعة وسبيكر بسعره", "audio/", "audio-prices-2b.json"),
    ("كل تكييف بسعره", "air-conditioners/", "ac-prices-2b.json"),
    ("كل بوتاجاز بسعره", "kitchen/", "kitchen-prices-2b.json"),
    ("كل ساعة بسعرها", "watches/", "watch-prices-2b.json"),
    ("كل قطعة أثاث بسعرها", "furniture/", "furniture-prices-raneen.json"),
    ("كل جهاز منزلي صغير بسعره", "home/", "home-prices-2b.json"),
]


def short_name(r):
    return r["ar"].split("،")[0].strip()


def main():
    s = open(INDEX, encoding="utf-8").read()
    total = 0
    for heading, prefix, data_file in SECTIONS:
        rows = json.load(open(os.path.join(HERE, "data", data_file), encoding="utf-8"))["rows"]
        links = "".join(
            f'<a href="{prefix}{r["slug"]}.html">{bp.iso_models(html.escape(short_name(r)))}</a>' for r in rows)
        block = f'<div class="sec-h"><h2>{heading}</h2></div><div class="pstrip">{links}</div>'
        marker = f'<div class="sec-h"><h2>{heading}</h2></div>'
        i = s.find(marker)
        if i < 0:
            print("heading not found, skipped:", heading)
            continue
        j = s.find("</div>", s.find('<div class="pstrip">', i))
        if j < 0:
            print("strip not found, skipped:", heading)
            continue
        end = j + len("</div>")
        old = s[i:end]
        if old != block:
            s = s[:i] + block + s[end:]
            total += 1
            print(f"{heading}: {len(rows)} links ({'updated' if marker in old else 'written'})")
    open(INDEX, "w", encoding="utf-8").write(s)
    print("strips changed:", total)


if __name__ == "__main__":
    main()
