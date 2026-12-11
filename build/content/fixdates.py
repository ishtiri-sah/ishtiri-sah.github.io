# -*- coding: utf-8 -*-
"""Set each page's published/updated dates from real git history.

published = commit that added the file (as it exists now)
updated   = last commit that changed the file
Run BEFORE committing the date fix so the numbers come from real content history.
"""
import re, subprocess, glob, os

import os as _os; ROOT = _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
MONTHS = {1: 'يناير', 2: 'فبراير', 3: 'مارس', 4: 'أبريل', 5: 'مايو', 6: 'يونيو',
          7: 'يوليو', 8: 'أغسطس', 9: 'سبتمبر', 10: 'أكتوبر', 11: 'نوفمبر', 12: 'ديسمبر'}


def git(*args):
    return subprocess.run(['git', '-C', ROOT] + list(args), capture_output=True, text=True).stdout.split()


def ar(iso):
    y, m, d = iso.split('-')
    return '%d %s %s' % (int(d), MONTHS[int(m)], y)


files = sorted(os.path.basename(p) for p in glob.glob(os.path.join(ROOT, '*.html')))
changed = 0
for f in files:
    add = git('log', '--diff-filter=A', '--format=%ad', '--date=short', '--', f)
    last = git('log', '-1', '--format=%ad', '--date=short', '--', f)
    if not add or not last:
        print('SKIP', f)
        continue
    pub_iso, mod_iso = add[-1], last[0]
    p = os.path.join(ROOT, f)
    s = open(p, encoding='utf-8').read()
    o = s
    s = re.sub(r'(نُشر )\d{1,2} [ء-ي]+ 20\d\d', lambda m: m.group(1) + ar(pub_iso), s)
    s = re.sub(r'(آخر تحديث:? ?)\d{1,2} [ء-ي]+ 20\d\d', lambda m: m.group(1) + ar(mod_iso), s)
    s = re.sub(r'("datePublished": ")\d{4}-\d\d-\d\d"', lambda m: m.group(1) + pub_iso + '"', s)
    s = re.sub(r'("dateModified": ")\d{4}-\d\d-\d\d"', lambda m: m.group(1) + mod_iso + '"', s)
    if s != o:
        open(p, 'w', encoding='utf-8').write(s)
        changed += 1
print('pages touched:', changed, 'of', len(files))
