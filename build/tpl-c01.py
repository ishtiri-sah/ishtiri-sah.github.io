# -*- coding: utf-8 -*-
"""Template test on one comparison page: Wirecutter-style opening.
- the quick-answer box moves directly under the byline (above any product)
- each product's own Amazon line moves to just under the product name
Idempotent: re-running changes nothing.
"""
import re
import os as _os
ROOT = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
P = ROOT + "/c01.html"
s = open(P, encoding="utf-8").read()

# 1) quick answer to the top, right after the affiliate line
m = re.search(r'<div class="verdict">.*?</ul>\s*</div>', s, re.S)
if m and s.find(m.group(0)) > s.find('class="aff-top"'):
    v = m.group(0)
    s = s.replace(v, "", 1)
    i = s.find('</p>', s.find('class="aff-top"')) + len('</p>')
    s = s[:i] + v + s[i:]

# 2) each product's buy line moves up under the product name
def move_buy(section):
    b = re.search(r'<div class="buy">.*?</div>', section, re.S)
    if not b:
        return section
    buy = b.group(0)
    sec = section.replace(buy, "", 1)
    j = sec.find('<div class="specstrip">')
    if j == -1:
        return section
    return sec[:j] + buy + sec[j:]

parts = re.split(r'(<section class="model">.*?</section>)', s, flags=re.S)
s = "".join(move_buy(p) if p.startswith('<section class="model">') else p for p in parts)
open(P, "w", encoding="utf-8").write(s)
print("verdict moved:", bool(m), "| buy lines:", s.count('class="buy"'))
