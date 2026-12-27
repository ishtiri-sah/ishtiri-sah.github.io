#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A build may not add blank lines to a page it rewrites.

main, 26 Dec: one pass was not idempotent - it added a blank line to the Ariston heater page on
every build, and nothing measured it, so it would have grown forever. A page written by a pass
must come out the same on the second build as on the first.

This gate compares the working tree against the last published build (git HEAD): for every page
that changed, the count of blank lines must not go up.

    python3 build/check-blank-runs.py
"""
import glob
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)


def blanks(text):
    return sum(1 for line in text.split('\n') if not line.strip())


def head_version(path):
    try:
        return subprocess.run(['git', 'show', 'HEAD:' + path], capture_output=True,
                              text=True, check=True).stdout
    except subprocess.CalledProcessError:
        return None


def main():
    bad = checked = 0
    for path in sorted(glob.glob('*.html') + glob.glob('prices/**/*.html', recursive=True)):
        text = open(path, encoding='utf-8').read()
        old = head_version(path)
        if old is None:
            continue
        checked += 1
        grew = blanks(text) - blanks(old)
        if grew > 0:
            print('FAIL %s: %d more blank line(s) than the published build' % (path, grew))
            bad += 1
    print('blank runs: %d page(s) compared with HEAD, %d grew' % (checked, bad))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
