#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""One place that answers "what is this page's price?".

build/data/price-history.jsonl is the record of every price we actually read.
A section JSON (watch-prices-2b.json and friends) is a snapshot from the day it
was written, so it goes stale the moment a newer read lands. Anything that puts
a price on a page asks this module, and the newest read wins. That is what stops
one page showing two numbers for the same model.
"""
import json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HISTORY = os.path.join(ROOT, "build", "data", "price-history.jsonl")


def newest_by_page():
    """page path -> the newest read for it (price, read_at, was, available, source)."""
    out = {}
    if not os.path.exists(HISTORY):
        return out
    for line in open(HISTORY, encoding="utf-8"):
        line = line.strip()
        if not line:
            continue
        try:
            row = json.loads(line)
        except ValueError:
            continue
        page, price = row.get("page"), row.get("price")
        if not page or price in (None, ""):
            continue
        read_at = row.get("read_at") or ""
        if page not in out or read_at > out[page]["read_at"]:
            out[page] = {"price": int(round(float(price))), "read_at": read_at,
                         "was": row.get("was"), "available": row.get("available"),
                         "source": row.get("source")}
    return out


def resolve(page, fallback_price=None, fallback_ts=None):
    """The newest read for this page, or the caller's own values when we have none."""
    hit = newest_by_page().get(page)
    if not hit:
        return fallback_price, fallback_ts
    ts = hit["read_at"]
    if ts and len(ts) == 16:            # price-history stores minutes, pages show seconds
        ts = ts + ":00"
    return hit["price"], ts or fallback_ts


if __name__ == "__main__":
    rows = newest_by_page()
    print("price source: %d pages with a recorded read" % len(rows))
