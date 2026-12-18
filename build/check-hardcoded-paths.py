#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fail the build if a script reads or writes a throwaway checkout instead of this repo.

Twice in one week a script pointed at a temporary copy of the site: build/strengthen-crawled.py
and build/ga-tag.py both said "done" while touching nothing, and a third (this check's own
trigger) reported page counts from a checkout that had been deleted days earlier. A script that
reads the wrong copy does not crash — it lies, which is worse.

The repo has no business naming /tmp at all: data lives in build/data, output lives in the
working tree, and a cache belongs in build/.cache.

    python3 build/check-hardcoded-paths.py      # exit 1 on a fault
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BAD = re.compile(r'/tmp(/|\b)')


def main():
    faults = []
    for p in sorted(glob.glob(os.path.join(ROOT, 'build', '*.py'))):
        rel = os.path.relpath(p, ROOT).replace(os.sep, '/')
        if rel == 'build/check-hardcoded-paths.py':
            continue
        for i, line in enumerate(open(p, encoding='utf-8', errors='replace'), 1):
            if BAD.search(line):
                faults.append('%s:%d  %s' % (rel, i, line.strip()[:90]))
    for f in faults:
        print(f)
    print('%d scripts checked · %d faults' % (len(glob.glob(os.path.join(ROOT, 'build', '*.py'))),
                                              len(faults)))
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
