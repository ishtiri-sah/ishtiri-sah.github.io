import glob, re, sys
import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY='--apply' in sys.argv
TODAY=8

targets = [f'{ROOT}/c{n:02d}.html' for n in [1,2,3,4,5,6,7,8,9,10,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29]]
targets += [f'{ROOT}/p{n:02d}.html' for n in range(1,12)]
targets = [t for t in targets if glob.os.path.exists(t)]

# 1. own date on changed pages
for p in targets:
    h = open(p, encoding='utf-8').read()
    new = re.sub(r'(<div class="meta">بقلم[^<]*آخر تحديث )\d+( ديسمبر 2026)', rf'\g<1>{TODAY}\g<2>', h, count=1)
    new = re.sub(r'"dateModified": "2026-12-0\d"', '"dateModified": "2026-12-08"', new)
    if new != h:
        print('own date ->', p.split('/')[-1], '8 Dec')
        if APPLY: open(p, 'w', encoding='utf-8').write(new)

# 2. map page -> its own date
own = {}
for p in glob.glob(f'{ROOT}/*.html'):
    h = open(p, encoding='utf-8').read()
    m = re.search(r'<div class="meta">بقلم[^<]*آخر تحديث (\d+) ديسمبر 2026', h)
    if m:
        own[p.split('/')[-1]] = m.group(1)
print('pages with an own date:', len(own))

# 3. sync every article card to the target page's date
changed = 0
for p in glob.glob(f'{ROOT}/*.html'):
    h = open(p, encoding='utf-8').read()
    out = []
    pos = 0
    for m in re.finditer(r'<article class="card">(.*?)</article>', h, re.S):
        blk = m.group(0)
        hm = re.search(r'href="([^"]+\.html)"', blk)
        if not hm:
            continue
        tgt = hm.group(1).split('/')[-1]
        if tgt not in own:
            continue
        nb = re.sub(r'(آخر تحديث )\d+( ديسمبر 2026)', rf'\g<1>{own[tgt]}\g<2>', blk)
        if nb != blk:
            out.append((m.start(), m.end(), nb)); changed += 1
    if out:
        for s, e, nb in reversed(out):
            h = h[:s] + nb + h[e:]
        print('card dates synced in', p.split('/')[-1], len(out))
        if APPLY: open(p, 'w', encoding='utf-8').write(h)
print('cards changed:', changed)
