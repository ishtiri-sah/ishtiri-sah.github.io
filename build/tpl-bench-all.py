# -*- coding: utf-8 -*-
"""Benchmark opening, generalised: on every comparison page, split the byline so
the update date sits on its own line under the headline, and add the trust row
directly under the quick-answer box. Idempotent: skips a page that already has
.upd and .trust."""
import re, glob, sys
import os as _os
ROOT = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))

def patch(path):
    s = open(path, encoding='utf-8').read()
    if 'class="upd"' in s and 'class="trust"' in s:
        return (path, 'skip')
    m = re.search(r'<div class="meta">(بقلم [^<]*?)</div>', s)
    if not m:
        return (path, 'no-byline')
    byline = m.group(1)
    mm = re.search(r'^(.*?)\|\s*نُشر ([^|]+?)\s*\|\s*آخر تحديث ([^|]+?)\s*(?:\|.*)?$', byline)
    if not mm:
        return (path, 'byline-shape:' + byline[:60])
    who, pub, upd = mm.group(1).strip(), mm.group(2).strip(), mm.group(3).strip()
    new_meta = ('<div class="meta">%s · نُشر %s</div><p class="upd">آخر تحديث: %s</p>' % (who, pub, upd))
    s = s[:m.start()] + new_meta + s[m.end():]
    # trust row after the quick-answer box
    k = s.find('<div class="verdict">')
    if k > 0:
        e = s.find('</div>', s.find('</ul>', k))
        if e > 0:
            src = '<span class="dot">·</span><a href="#sources">المصادر</a>' if 'id="sources"' in s else ''
            trust = ('<div class="trust"><a href="methodology.html">إزاي بنقيّم</a>%s'
                     '<span class="dot">·</span><span>آخر تحديث %s</span></div>' % (src, upd))
            s = s[:e + 6] + trust + s[e + 6:]
    open(path, 'w', encoding='utf-8').write(s)
    return (path, 'patched')

pages = sorted(glob.glob(ROOT + '/c*.html'))
pages = [p for p in pages if not p.endswith(('c01.html', 'c30.html'))]
for p in pages:
    r = patch(p)
    if r[1] != 'skip':
        print(*r)
print('done', len(pages))
