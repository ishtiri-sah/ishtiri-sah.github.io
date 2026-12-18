#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Replace the price line in every product page's spec card with the specs that
decide the purchase, taken from that product's own spec strip on the same page
(already read from the maker's page). Articles p01-p10 lose the price-band card.

Dry run by default; --apply writes.
"""
import glob, html, re, sys
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = "--apply" in sys.argv

LABELS_SKIP = ("حاجات تانية", "تانية")
MAXSPECS = 3

def clean(s):
    s = re.sub(r"<[^>]+>", "", s)
    s = html.unescape(s)
    return re.sub(r"\s+", " ", s).strip()

def bare(w):
    w = w.strip("،:.")
    return w[2:] if w.startswith("ال") else w

def models(h):
    out = {}
    for m in re.finditer(r'<section class="model">(.*?)</section>', h, re.S):
        b = m.group(1)
        nm = re.search(r"<h3>(.*?)</h3>", b, re.S)
        if not nm:
            continue
        name = clean(nm.group(1))
        if not name:
            continue
        st = re.search(r'<div class="specstrip">(.*?)</div>\s*<div class="pc">', b, re.S)
        specs = []
        if st:
            for lab, val in re.findall(r"<div><b>(.*?)</b>(.*?)</div>", st.group(1), re.S):
                specs.append((clean(lab), clean(val)))
        out[name] = specs
    return out

def card_span(specs):
    keep = [(l, v) for l, v in specs if not any(k in l for k in LABELS_SKIP) and v]
    if not keep:
        keep = [(l, v) for l, v in specs if v]
    parts = []
    for l, v in keep[:MAXSPECS]:
        words = v.split()
        if words and bare(words[0]) == bare(l):
            v = " ".join(words[1:])
        parts.append(f"{l} {v}".strip())
    return "<br>".join(parts)

def card_bounds(h):
    i = h.find('<div class="speccard"')
    if i < 0:
        return None
    k = h.find("</ul>", i)
    if k < 0:
        return None
    end = h.find("</div>", k)
    if end < 0:
        return None
    return i, k, end + len("</div>")

def rewrite_card(h, page):
    b = card_bounds(h)
    if not b:
        return h, "no card"
    i, k, end = b
    top = h[i:k]
    note = h[k + len("</ul>"):end - len("</div>")]
    md = models(h)
    problems = []
    new_lis = []
    for li in re.findall(r"<li>(.*?)</li>", top, re.S):
        bb = re.search(r"<b>(.*?)</b>", li, re.S)
        name = clean(bb.group(1)) if bb else ""
        if name not in md:
            problems.append(f"{page}: no model section for {name!r}")
            new_lis.append(li)
            continue
        sp = card_span(md[name])
        if not sp:
            problems.append(f"{page}: no specs for {name!r}")
            new_lis.append(li)
            continue
        new_lis.append(f"<li><b>{bb.group(1)}</b><span>{sp}</span></li>")
    ul_start = top.find("<ul>")
    if ul_start < 0:
        return h, "no ul tag"
    new_blk = top[:ul_start] + "<ul>" + "".join(new_lis) + "</ul>" + note + "</div>"
    return h[:i] + new_blk + h[end:], problems

def drop_card(h):
    b = card_bounds(h)
    if not b:
        return h, "no card"
    i, k, end = b
    return h[:i] + h[end:], "dropped"

def main():
    report = []
    for page in sorted(glob.glob(ROOT + "/c*.html")):
        h = open(page, encoding="utf-8").read()
        new, problems = rewrite_card(h, page.split("/")[-1])
        if isinstance(problems, str):
            report.append(f"{page}: {problems}")
            continue
        report.extend(problems)
        if new != h:
            report.append(f"== {page.split('/')[-1]}")
            b = card_bounds(new)
            for m in re.finditer(r"<li><b>(.*?)</b><span>(.*?)</span></li>", new[b[0]:b[1]], re.S):
                report.append(f"   {clean(m.group(1))}  ->  {clean(m.group(2))}")
            if APPLY:
                open(page, "w", encoding="utf-8").write(new)
    for page in sorted(glob.glob(ROOT + "/p0*.html")) + sorted(glob.glob(ROOT + "/p1*.html")):
        h = open(page, encoding="utf-8").read()
        if 'class="sc-note"' in h:
            report.append(f"{page.split('/')[-1]}: keeps its note card")
            continue
        new, st = drop_card(h)
        report.append(f"{page.split('/')[-1]}: {st}")
        if APPLY and new != h:
            open(page, "w", encoding="utf-8").write(new)
    print("\n".join(report))

main()
