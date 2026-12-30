#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Every price on a page is also a row in the history: a page edited by hand must still be logged.

A page can be written by a script, by a patch, or by hand. The history file is what the price
block, the alternatives gate and the quoted-date gate read, so a page whose date moved without a
row leaves three things disagreeing. This appends the missing row, using the page's own numbers.

    python3 build/log-page-reads.py [--apply]
"""
import datetime
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(ROOT, 'build', 'data', 'price-history.jsonl')
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
M = {'يناير': 1, 'فبراير': 2, 'مارس': 3, 'أبريل': 4, 'مايو': 5, 'يونيو': 6,
     'يوليو': 7, 'أغسطس': 8, 'سبتمبر': 9, 'أكتوبر': 10, 'نوفمبر': 11, 'ديسمبر': 12}
PNUM = re.compile(r'<p class="pnum"(?![^>]*data-stale)[^>]*>\s*([\d,]+)\s*جنيه')
SRC = re.compile(r'<p class="psrc">([^<]*)')
READ = re.compile(r'مقروء\s*(\d{1,2})\s+(\S+)\s+(\d{4})\s*الساعة\s*(\d{1,2}):(\d{2})')
SELLER = re.compile(r'البايع\s+([^\s·<]+)')


def load_methods():
    """{page: {method}} — how each price was read, written by the reader that read it.

    28 Dec: the read-method gate asks every row after its cutoff how the price was read, and
    this pass was writing rows without an answer, so a freshly built page could never pass.
    """
    p = os.path.join(ROOT, 'build', 'data', 'read-methods.json')
    if not os.path.exists(p):
        return {}
    try:
        return json.load(open(p, encoding='utf-8'))
    except ValueError:
        return {}


def main():
    apply = '--apply' in sys.argv
    methods = load_methods()
    seen = set()
    for line in open(LOG, encoding='utf-8'):
        try:
            o = json.loads(line)
        except ValueError:
            continue
        seen.add((o.get('page'), str(o.get('read_at'))[:10], (o.get('source') or '').split('?')[0].rstrip('/')))
    added = 0
    rows = []
    for path in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        t = open(path, encoding='utf-8').read()
        p, s = PNUM.search(t), SRC.search(t)
        if not p or not s:
            continue
        r = READ.search(s.group(1).translate(AR))
        if not r:
            continue
        d, mon, y, hh, mm = int(r.group(1)), r.group(2), int(r.group(3)), int(r.group(4)), int(r.group(5))
        if mon not in M:
            continue
        if 'مساء' in s.group(1)[r.end():r.end() + 8] and hh < 12:
            hh += 12
        read_at = '%04d-%02d-%02dT%02d:%02d' % (y, M[mon], d, hh, mm)
        src = re.search(r'https://(?:www\.)?(?:2b|raneen)\.com[^"\'\s<]*', t)
        if (rel, read_at[:10], (src.group(0) if src else '')) in seen:
            continue
        sel = SELLER.search(s.group(1))
        rows.append(dict(page=rel, store=('raneen' if 'raneen' in s.group(1) else '2b'),
                         price=int(p.group(1).replace(',', '')), was=None,
                         available=('out' if 'مش متوفر' in s.group(1) else 'in_stock'),
                         read_at=read_at, source=(src.group(0) if src else ''),
                         seller=(sel.group(1) if sel else None),
                         method=(methods.get(rel) or {}).get('method'),
                         logged_at=datetime.datetime.now().isoformat(timespec='seconds')))
        seen.add((rel, read_at[:10], (src.group(0) if src else '')))
        added += 1
    if apply and rows:
        # one key for one read, whoever logs it: readlog decides, so this pass cannot write the
        # same read a second time next to the row apply-reads already wrote (25 Dec)
        import importlib.util
        _spec = importlib.util.spec_from_file_location('readlog', os.path.join(ROOT, 'build', 'readlog.py'))
        _rl = importlib.util.module_from_spec(_spec)
        _spec.loader.exec_module(_rl)
        known = _rl.load_keys()
        written = 0
        # 30 Dec: a page's own printed date is not a read. Writing it into price-history made
        # rows that looked like reads and dated pages as fresh when nobody had opened the store
        # (517 such rows were purged on 30 Dec). This pass now writes a separate seen-log.
        with open(os.path.join(ROOT, 'build', 'data', 'page-seen.jsonl'), 'a', encoding='utf-8') as fh:
            for row in rows:
                if _rl.key(row) in known:
                    continue
                fh.write(json.dumps(row, ensure_ascii=False) + '\n')
                known.add(_rl.key(row))
                written += 1
        if written != added:
            print('page reads logged: %d rows, %d already in the log' % (written, added - written))
    print('page reads logged: %d rows%s' % (added, '' if apply else ' (dry run)'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
