#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Move the Samsung Egypt read stamp forward on the editorial phone list pages.

The /prices/ device pages are generated from the newest TSV, so they pick up a new
read automatically. The phone list pages (5g, under-15k, 20-30k, 120hz, camera,
light, updates) carry the read stamp as prose and in their tables, so they keep the
old date unless it is moved here. Only pages that name samsung.com/eg are touched:
appliance pages quote a different read and must keep their own date.

    python3 build/refresh-samsung-read-date.py OLD_NEW
      e.g. python3 build/refresh-samsung-read-date.py "8 ديسمبر 2026|8:24 صباحاً|14 ديسمبر 2026|9:14 صباحاً"
"""
import glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
old_date, old_time, new_date, new_time = sys.argv[1].split('|')
changed = []
for p in sorted(glob.glob(os.path.join(ROOT, 'prices', '*.html'))):
    s = open(p, encoding='utf-8').read()
    if 'samsung.com/eg' not in s or old_date not in s:
        continue
    n = s.replace(old_date, new_date)
    n = n.replace('الساعة %s' % old_time, 'الساعة %s' % new_time)
    n = re.sub(r'"dateModified":"\d{4}-\d{2}-\d{2}', '"dateModified":"2026-12-14', n)
    n = re.sub(r'dateModified" content="\d{4}-\d{2}-\d{2}', 'dateModified" content="2026-12-14', n)
    if n != s:
        open(p, 'w', encoding='utf-8').write(n)
        changed.append(os.path.relpath(p, ROOT))
print('updated', len(changed), changed)
