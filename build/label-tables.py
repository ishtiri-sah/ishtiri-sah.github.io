#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Add data-label to every table cell so the 390px card view names each value.
Idempotent: cells that already carry data-label are left alone. Key/value
tables with no thead are skipped, their first cell already acts as the title.
"""
import re, glob

import os
ROOT = os.environ.get("SITE_ROOT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILES = sorted(glob.glob(os.path.join(ROOT, "**", "*.html"), recursive=True))
TBL = re.compile(r'<table class="cmp">(.*?)</table>', re.S)
THEAD = re.compile(r'<thead>(.*?)</thead>', re.S)
TH = re.compile(r'<th[^>]*>(.*?)</th>', re.S)
TBODY = re.compile(r'<tbody>(.*?)</tbody>', re.S)
TR = re.compile(r'<tr>(.*?)</tr>', re.S)
TD = re.compile(r'<td([^>]*)>')
strip = lambda s: re.sub(r'<[^>]+>', '', s).strip()

def fix_row(row, labels):
    out, pos, idx = '', 0, 0
    for m in TD.finditer(row):
        attrs = m.group(1)
        if 'data-label' not in attrs and idx < len(labels):
            attrs += f' data-label="{labels[idx]}"'
        out += row[pos:m.start()] + '<td' + attrs + '>'
        pos, idx = m.end(), idx + 1
    return '<tr>' + out + row[pos:] + '</tr>'

def fix_table(body):
    hm = THEAD.search(body)
    bm = TBODY.search(body)
    if not hm or not bm:
        return body
    labels = [strip(x) for x in TH.findall(hm.group(1))]
    if not labels:
        return body
    new_tbody = TR.sub(lambda m: fix_row(m.group(1), labels), bm.group(1))
    return body[:bm.start(1)] + new_tbody + body[bm.end(1):]

total = 0
for f in FILES:
    src = open(f, encoding='utf-8').read()
    out = TBL.sub(lambda m: '<table class="cmp">' + fix_table(m.group(1)) + '</table>', src)
    if out.count('<table') != src.count('<table') or out.count('</table>') != src.count('</table>'):
        raise SystemExit('table tag count changed in ' + f)
    if out != src:
        open(f, 'w', encoding='utf-8').write(out)
        total += 1
print('tables labelled in', total, 'files')
