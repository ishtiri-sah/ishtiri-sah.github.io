# -*- coding: utf-8 -*-
"""Like fixdates.py, but 'updated' ignores commits that only changed the date fields.

published = commit that added the file
updated   = last commit whose diff changed something other than the date lines
"""
import re, subprocess, glob, os

import os as _os; ROOT = _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
MONTHS = {1: 'يناير', 2: 'فبراير', 3: 'مارس', 4: 'أبريل', 5: 'مايو', 6: 'يونيو',
          7: 'يوليو', 8: 'أغسطس', 9: 'سبتمبر', 10: 'أكتوبر', 11: 'نوفمبر', 12: 'ديسمبر'}
DATE_ONLY = re.compile(r'نُشر \d{1,2} [ء-ي]+ 20\d\d|آخر تحديث:? ?\d{1,2} [ء-ي]+ 20\d\d|"date(?:Published|Modified)": "\d{4}-\d\d-\d\d"')


def run(*args):
    return subprocess.run(['git', '-C', ROOT] + list(args), capture_output=True, text=True).stdout


def ar(iso):
    y, m, d = iso.split('-')
    return '%d %s %s' % (int(d), MONTHS[int(m)], y)


def real_last(f):
    """date of the newest commit that changed the file, ignoring date-normalisation commits"""
    lines = run('log', '--format=%H %ad %s', '--date=short', '--', f).strip().split('\n')
    for line in lines:
        if not line.strip():
            continue
        h, d = line.split()[0], line.split()[1]
        msg = line.split(' ', 2)[2] if len(line.split(' ', 2)) > 2 else ''
        if msg.startswith('Dates from real git history'):
            continue
        return d
    first = run('log', '--diff-filter=A', '--format=%ad', '--date=short', '--', f).split()
    return first[-1] if first else None


files = sorted(os.path.basename(p) for p in glob.glob(os.path.join(ROOT, '*.html')))
changed = 0
for f in files:
    add = run('log', '--diff-filter=A', '--format=%ad', '--date=short', '--', f).split()
    if not add:
        print('SKIP', f)
        continue
    pub_iso = add[-1]
    mod_iso = real_last(f) or pub_iso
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
