#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate: one model, one price, on every page.

The page a reader lands on must not show two numbers for the same model. Four places
quote a price and all of them have to agree with build/data/price-history.jsonl, the
record of what we actually read:

  * the product page's own price block (`.pnum`),
  * the note's "who is this for" line, which ends with the price,
  * a hub's row prices (`data-p`), and the cheapest/dearest/median lines computed from them,
  * a comparison header cell «NAME — X جنيه», which must match that model's own row.

    python3 build/check-price-conflicts.py
"""
import html, importlib.util, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("ps", os.path.join(ROOT, "build", "price-source.py"))
ps = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ps)

NUM = r"([\d,]+)"
PNUM = re.compile(r'class="pnum">\s*' + NUM)
# the dash between the sentence and its price is rewritten to «·» by the dashes pass
SEP = r'(?:—|·|-|:)'
NOTE = re.compile(r'<b>لمين الجهاز ده:</b>(?:(?!</p>).)*?' + SEP + r'\s*' + NUM + r'\s*جنيه')
ROWTR = re.compile(r'<tr\b([^>]*)>', re.S)
TRFULL = re.compile(r'<tr\b([^>]*)>(.*?)</tr>', re.S)
DP = re.compile(r'data-p="(\d+)"')
DN = re.compile(r'data-n="([^"]*)"')
CHEAP = re.compile(r'أرخص موديل:.*?بسعر\s*' + NUM)
DEAR = re.compile(r'أغلى موديل:.*?بسعر\s*' + NUM)
RANGE = re.compile(r'من\s*' + NUM + r'\s*جنيه\s*لـ\s*' + NUM)
MEDIAN = re.compile(r'نص المدى:\s*' + NUM)
THEAD = re.compile(r'<th>([^<]{2,80}?)\s*' + SEP + r'\s*' + NUM + r'\s*جنيه</th>')


def num(s):
    return int(s.replace(",", ""))


def main():
    prices = ps.newest_by_page()
    faults = []
    checked = 0
    # every page that can carry a price: the ones we read, every section index, every listed hub
    pages = set(prices)
    for dirpath, dirnames, filenames in os.walk(os.path.join(ROOT, "prices")):
        dirnames[:] = [d for d in dirnames if not d.startswith(".")]
        for name in filenames:
            if name.endswith(".html"):
                pages.add(os.path.relpath(os.path.join(dirpath, name), ROOT))
    for page in sorted(pages):
        path = os.path.join(ROOT, page)
        if not os.path.exists(path):
            continue
        s = open(path, encoding="utf-8").read()
        if "data-p=" not in s and 'class="pnum"' not in s and "نص المدى" not in s:
            continue
        checked += 1
        hit = prices.get(page)
        want = hit["price"] if hit else None
        for rx, what in ((PNUM, "price block"), (NOTE, "note line")):
            if want is None:
                continue
            for got in rx.findall(s):
                if num(got) != want:
                    faults.append((page, "%s says %s, the newest read is %s" % (what, got, "{:,}".format(want))))
        rows, seen = [], set()
        for attrs, body in TRFULL.findall(s):
            # a hub can carry the same model in two tables; it is still one model, and counting
            # it twice moves the middle of the range (183 baby models read as 259 rows)
            href = re.search(r'<a href="([^"#]+\.html)"', body)
            key = href.group(1) if href else body[:80]
            if key in seen:
                continue
            seen.add(key)
            mp, mn = DP.search(attrs), DN.search(attrs)
            if mp and mn:
                rows.append((int(mp.group(1)), html.unescape(mn.group(1))))
                continue
            # a hub the filter pass has not tagged yet: read the row's own cells instead
            mname = re.search(r'<td[^>]*>(.*?)</td>', body, re.S)
            mprice = re.search(r'class="num">\s*' + NUM, body)
            if mname and mprice:
                rows.append((int(round(float(mprice.group(1).replace(',', '')))),
                             re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', mname.group(1))).strip()))
        vals = [p for p, _ in rows]
        if not vals:
            continue
        lo, hi = min(vals), max(vals)
        for rx, expect, what in ((CHEAP, lo, "cheapest line"), (DEAR, hi, "dearest line")):
            for got in rx.findall(s):
                if num(got) != expect:
                    faults.append((page, "%s says %s, the rows say %s" % (what, got, "{:,}".format(expect))))
        for a, b in RANGE.findall(s):
            if num(a) != lo or num(b) != hi:
                faults.append((page, "range line says %s to %s, the rows say %s to %s"
                               % (a, b, "{:,}".format(lo), "{:,}".format(hi))))
        srt = sorted(vals)
        mid = srt[len(srt) // 2] if len(srt) % 2 else (srt[len(srt) // 2 - 1] + srt[len(srt) // 2]) // 2
        for got in MEDIAN.findall(s):
            if num(got) != mid:
                faults.append((page, "median says %s, the rows give %s" % (got, "{:,}".format(mid))))
        by_name = [(n.split("،")[0].strip(), p) for p, n in rows]
        for name, got in THEAD.findall(s):
            key = html.unescape(name).strip()
            hits = [p for n, p in by_name if n and (n in key or key in n)]
            # a name two models share («هايسنس تكييف سبليت 1.5 حصان» cooling-only and
            # cooling+heating) cannot be pinned to one row, so it proves nothing either way
            if len(hits) != 1:
                continue
            match = hits[0]
            if num(got) != match:
                faults.append((page, "comparison header for «%s» says %s, its row says %s"
                               % (key, got, "{:,}".format(match))))
    if faults:
        print("price conflicts: %d in %d pages (%d pages checked)"
              % (len(faults), len({f[0] for f in faults}), checked))
        for page, why in faults[:30]:
            print("  %s  %s" % (page, why))
        print("FAIL: a page must not show two prices for the same model")
        return 1
    print("price conflicts: 0 in %d pages with a recorded read" % checked)
    return 0


if __name__ == "__main__":
    sys.exit(main())
