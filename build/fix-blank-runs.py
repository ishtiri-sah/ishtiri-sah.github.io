#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Collapse the blank lines a pass leaves in front of the Amazon block.

main, 26 Dec: the Ariston heater page gained a blank line on every build. The block is removed and
re-inserted by a pass that does not tidy what it leaves behind, so the gap grows by one each build.
This pass runs after it and collapses the gap to a single newline, which makes the build idempotent
whatever the writer does. build/check-blank-runs.py is the guard that fails if it ever grows again.

    python3 build/fix-blank-runs.py [--apply]
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
APPLY = '--apply' in sys.argv
GAP = re.compile(r'\n{2,}(?=<!-- amz:start -->)')


def main():
    fixed = 0
    for path in sorted(glob.glob('*.html') + glob.glob('prices/**/*.html', recursive=True)):
        text = open(path, encoding='utf-8').read()
        out = GAP.sub('\n', text)
        if out != text:
            fixed += 1
            print('blank run collapsed: %s' % path)
            if APPLY:
                open(path, 'w', encoding='utf-8').write(out)
    print('blank runs: %d page(s) collapsed%s' % (fixed, '' if APPLY else ' (dry run)'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
