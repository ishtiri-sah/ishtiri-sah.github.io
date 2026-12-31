#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A number in a note block must be the newest read of the product it names.

main, 31 Dec: «رقم ثابت في نص حر هو نفس المشكلة اللي بنقفلها». The note blocks compare a product
with the models beside it, and a number there goes stale the moment a read moves — the monitors
note said the G55C was 8,449 for hours after the 17:55 re-read made it 7,999.

The rule and the wording live in plain-note-numbers.py, and this gate runs the same rewrite: a
page whose note block would change is a fault. One implementation, so the writer and the gate can
never disagree about what a valid number is.

    python3 build/check-note-numbers.py
"""
import glob
import importlib.util
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NOTE = re.compile(r'<!-- note:start -->(.*?)<!-- note:end -->', re.S)
spec = importlib.util.spec_from_file_location(
    'notes', os.path.join(ROOT, 'build', 'plain-note-numbers.py'))
notes = importlib.util.module_from_spec(spec)
spec.loader.exec_module(notes)


def section_of(path):
    rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
    parts = rel.split('/')
    return parts[1] if len(parts) > 2 and parts[0] == 'prices' else ''


def main():
    faults, checked = [], 0
    for path in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
        if path.endswith('index.html'):
            continue
        text = open(path, encoding='utf-8').read()
        m = NOTE.search(text)
        if not m:
            continue
        checked += 1
        body = m.group(1)
        if notes.rewrite(section_of(path), body) != body.translate(notes.AR):
            faults.append(os.path.relpath(path, ROOT).replace(os.sep, '/'))
    for f in faults[:15]:
        print('FAULT %s: a number in its note block is not the newest read of the product it names' % f)
    print('note numbers: %d note block(s) checked · %d with a number that is not a newest read'
          % (checked, len(faults)))
    if checked == 0:
        print('FAULT note numbers: no note block was read, so this run proves nothing')
        return 1
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
