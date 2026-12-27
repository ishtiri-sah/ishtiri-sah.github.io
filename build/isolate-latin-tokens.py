#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Isolate Latin model tokens that contain a separator, everywhere on the site.

The builders already isolate model tokens in the pages they generate (bp.iso_html).
This script covers the hand-written pages (index.html, c*.html, p*.html, cat-*.html,
comps.html, about.html and friends) and is safe to run over generated pages too: a
token already inside a model span is left alone, so running it twice changes nothing.

Rule: a token needs at least one Latin letter and at least one of - . : / to be
isolated. Numbers, times and dates are never touched.

Run from the repo root:  python3 build/isolate-latin-tokens.py
"""
import glob
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:/\-]*[A-Za-z0-9]|[A-Za-z0-9]")
SEP = re.compile(r"[-.:/]")
DONE = re.compile(r'<span class="mdl"[^>]*>[^<]*</span>')


def wrap(text):
    def rep(m):
        tok = m.group(0)
        if not re.search(r"[A-Za-z]", tok) or not SEP.search(tok):
            return tok
        return f'<span class="mdl" dir="ltr" style="unicode-bidi:isolate;white-space:nowrap">{tok}</span>'
    return TOKEN.sub(rep, text)


def process(html):
    # protect what is already isolated
    kept = []

    def stash(m):
        kept.append(m.group(0))
        return f"\u0000{len(kept) - 1}\u0000"

    html = DONE.sub(stash, html)
    out, skip = [], 0
    for part in re.split(r"(<[^>]+>)", html):
        if part.startswith("<"):
            low = part.lower()
            if low.startswith(("<script", "<style", "<title")):
                skip += 1
            elif low.startswith(("</script", "</style", "</title")):
                skip = max(0, skip - 1)
            out.append(part)
        else:
            out.append(part if skip else wrap(part))
    html = "".join(out)
    return re.sub(r"\u0000(\d+)\u0000", lambda m: kept[int(m.group(1))], html)


def main():
    changed = 0
    for f in sorted(glob.glob(os.path.join(ROOT, "**", "*.html"), recursive=True)):
        s = open(f, encoding="utf-8").read()
        new = process(s)
        if new != s:
            open(f, "w", encoding="utf-8").write(new)
            changed += 1
    print("files changed:", changed)


if __name__ == "__main__":
    main()
