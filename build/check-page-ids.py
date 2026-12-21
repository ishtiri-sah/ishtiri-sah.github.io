#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A page ID belongs to the page that first claimed it.

Fails when a page in the tree carries a title different from the one its ID
entered git with, unless the registry entry is marked "retitled" (an intentional
change, recorded with a reason). This is what stops a new page from quietly
overwriting an old one under the same cNN/pNN.
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REG = os.path.join(ROOT, 'build', 'data', 'page-ids.json')


def title(path):
    m = re.search(r'<title>([^<]*)', open(path, encoding='utf-8').read())
    return m.group(1).replace(' | اشتري صح', '').strip() if m else ''


STOP = {'في','من','على','عن','الى','إلى','ولا','او','أو','مع','كل','بس','اللي','إزاي','ازاي',
        'دليل','مقارنة','شراء','اختيار','تختار','ايه','إيه','كام','بين','جنيه','سعر','أسعار','اسعار'}


def words(text):
    out = set()
    for w in re.findall(r'[\u0600-\u06FFA-Za-z0-9+]+', text or ''):
        w = w.strip('+').lower()
        if len(w) >= 3 and w not in STOP:
            out.add(w)
    return out


def main():
    reg = json.load(open(REG, encoding='utf-8'))
    faults = []
    seen = 0
    for rel, rec in sorted(reg.items()):
        path = os.path.join(ROOT, rel)
        if not os.path.exists(path):
            continue
        seen += 1
        now = title(path)
        was = rec.get('first_title', '')
        if not (now and was) or rec.get('retitled'):
            continue
        shared = words(now) & words(was)
        if not shared:
            faults.append('%s: now "%s" but the ID first carried "%s" (%s) — no subject in common'
                          % (rel, now[:55], was[:55], rec.get('first_commit', '')[:8]))
    for f in faults:
        print(f)
    print('\n%d page IDs with a changed title, %d pages checked' % (len(faults), seen))
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
