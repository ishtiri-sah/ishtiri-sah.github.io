#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""No conflict marker may ever reach a page again.

On 18 Dec 2026 a rebase onto a shallow fetch left «<<<<<<<», «=======» and «>>>>>>>» inside 204
pages and they were pushed. A visitor saw them. This gate reads every page and every build
script and fails the build on a single marker line, wherever it sits.

    python3 build/check-conflict-markers.py
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MARK = re.compile(r'^(<{7}|={7}$|>{7})', re.M)


def main():
    bad = []
    checked = 0
    for path in glob.glob(os.path.join(ROOT, '**', '*.*'), recursive=True):
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        if rel.startswith(('.git/', 'build/data/')) or not rel.endswith(('.html', '.py', '.css', '.js', '.json')):
            continue
        try:
            t = open(path, encoding='utf-8', errors='replace').read()
        except OSError:
            continue
        checked += 1
        if MARK.search(t):
            bad.append(rel)
    for f in bad[:20]:
        print('  conflict marker in ' + f)
    print('conflict markers: %d files checked · %d with markers' % (checked, len(bad)))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
