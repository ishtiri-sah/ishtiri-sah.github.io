# -*- coding: utf-8 -*-
import re
import os as _os
ROOT = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
CSS = ("\n.upd{margin:6px 0 0;color:#7b8794;font-size:.86rem}\n"
       ".trust{display:flex;flex-wrap:wrap;gap:6px 14px;align-items:center;margin:14px 0 6px;"
       "font-size:.85rem;color:#5b6773}\n"
       ".trust a{color:#0b6e4f;text-decoration:underline;text-underline-offset:3px}\n"
       ".trust .dot{color:#c9d2da}\n"
       ".pick{margin:8px 0 2px;font-size:1rem;line-height:1.6}\n"
       ".pick-lab{display:inline-block;margin-inline-end:8px;padding:2px 9px;border-radius:999px;"
       "background:#e8f3ee;color:#0b6e4f;font-size:.78rem;font-weight:800}\n"
       ".pick b{font-weight:800}\n"
       ".tw table.cmp thead th{background:#f4f7f5;font-weight:800}\n"
       ".tw table.cmp tbody tr:nth-child(even){background:#fafbfa}\n"
       ".tw table.cmp td,.tw table.cmp th{padding:11px 12px}\n")
PICKS = {"c01.html": {
    "EY201": ("الأرخص", "أرخص واحدة في التلاتة، وبسعة 4.2 لتر تكفي لحد 6 أفراد."),
    "NA220": ("الأكتر طرق", "13 طريقة طهي، ونفس سعة تيفال، بس بسعر أعلى."),
    "NA230": ("الأكبر", "أكبر سعة هنا: 6.2 لتر، و13 طريقة طهي زي NA220.")}}
def css(root):
    p = root + "/style.css"; s = open(p, encoding="utf-8").read()
    if ".pick-lab{" in s: return
    open(p, "w", encoding="utf-8").write(s.rstrip() + CSS)
def common(s):
    if 'class="upd"' not in s:
        m = re.search(r'<div class="meta">(.*?)</div>', s, re.S)
        if m:
            upd = re.search(r'آخر تحديث\s*([^|<]+)', m.group(1))
            if upd:
                s = s.replace(m.group(0), m.group(0) + '<p class="upd">آخر تحديث: %s</p>' % upd.group(1).strip(), 1)
                s = s.replace(m.group(1), re.sub(r'\s*\|\s*آخر تحديث[^<]*', '', m.group(1)), 1)
    if 'class="trust"' not in s:
        m = re.search(r'<div class="verdict">.*?</div>', s, re.S)
        if m:
            upd = re.search(r'آخر تحديث:\s*([^<]+)</p>', s)
            when = upd.group(1).strip() if upd else ""
            row = ('<div class="trust"><a href="methodology.html">إزاي بنقيّم</a>'
                   '<span class="dot">·</span><a href="#sources">المصادر</a>'
                   + ('<span class="dot">·</span><span>آخر تحديث %s</span>' % when if when else '') + '</div>')
            s = s[:m.end()] + row + s[m.end():]
    s = s.replace('<p class="src">', '<p class="src" id="sources">', 1)
    return s
def picks(s, table):
    if 'class="pick"' in s: return s
    for code, (lab, verdict) in table.items():
        for m in re.finditer(r'<section class="model">.*?</section>', s, re.S):
            sec = m.group(0)
            if code in sec and 'class="pick"' not in sec:
                line = '<p class="pick"><span class="pick-lab">%s</span><b>%s</b></p>' % (lab, verdict)
                s = s.replace(sec, sec.replace('<div class="buy">', line + '<div class="buy">', 1), 1)
                break
    return s
css(ROOT)
for page in ("c01.html", "p01.html"):
    p = ROOT + "/" + page
    s = open(p, encoding="utf-8").read()
    s = common(s)
    if page in PICKS: s = picks(s, PICKS[page])
    open(p, "w", encoding="utf-8").write(s)
    print(page, "upd:", s.count('class="upd"'), "trust:", s.count('class="trust"'), "picks:", s.count('class="pick"'))
