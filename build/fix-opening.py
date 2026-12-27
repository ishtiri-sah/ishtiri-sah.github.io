# -*- coding: utf-8 -*-
"""Put the quick-answer box in one correct place on every article: directly under the byline.
Earlier passes inserted it by a class-attribute index, which on some pages landed it inside the
spec card's list item. This finds it wherever it is and moves it after the byline. Idempotent."""
import glob, re
import os as _os
ROOT = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))

def fix(s):
    m = re.search(r'<div class="verdict">.*?</div>', s, re.S)
    if not m:
        return s
    v = m.group(0)
    meta = re.search(r'<div class="meta">.*?</div>', s, re.S)
    if meta:
        tgt = meta.end()
    else:
        h = s.find('</h1>')
        if h == -1:
            return s
        tgt = h + len('</h1>')
    if s[tgt:tgt + 60].lstrip().startswith('<div class="verdict"'):
        return s
    s2 = s.replace(v, "", 1)
    meta2 = re.search(r'<div class="meta">.*?</div>', s2, re.S)
    if meta2:
        tgt2 = meta2.end()
    else:
        h = s2.find('</h1>')
        tgt2 = h + len('</h1>')
    return s2[:tgt2] + v + s2[tgt2:]

n = 0
for f in sorted(glob.glob(ROOT + '/**/*.html', recursive=True)):
    s = open(f, encoding='utf-8').read()
    if 'class="verdict"' not in s:
        continue
    out = fix(s)
    if out != s:
        open(f, 'w', encoding='utf-8').write(out)
        n += 1
print("fix-opening: moved on", n, "pages")
