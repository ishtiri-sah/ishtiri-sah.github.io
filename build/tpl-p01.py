# -*- coding: utf-8 -*-
"""Guide template test: the quick answer moves directly under the byline, above the spec card."""
import re
import os as _os
ROOT = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
P = ROOT + "/p01.html"
s = open(P, encoding="utf-8").read()
m = re.search(r'<div class="verdict">.*?</div>', s, re.S)
if m:
    v = m.group(0)
    if s.find('class="speccard"') < s.find(v):
        s = s.replace(v, "", 1)
        i = s.find('</p>', s.find('class="aff-top"')) + len('</p>')
        s = s[:i] + v + s[i:]
        open(P, "w", encoding="utf-8").write(s)
        print("moved")
    else:
        print("already at top")
