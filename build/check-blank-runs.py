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


def changed_pages():
    """Only a page that differs from HEAD can have grown a blank line.

    main, 30 Dec: comparing all 1598 pages meant one `git show` per page and the gate never
    finished inside a shell window, so nobody ever got a verdict. A page identical to HEAD cannot
    have grown anything, so the comparison starts from `git status`.
    """
    out = subprocess.run(['git', 'status', '--porcelain', '--untracked-files=no'],
                         capture_output=True, text=True, check=True).stdout
    paths = set()
    for line in out.splitlines():
        if len(line) < 4:
            continue
        name = line[3:].strip()
        if ' -> ' in name:
            name = name.split(' -> ')[-1]
        name = name.strip('"')
        if name.endswith('.html'):
            paths.add(name)
    return paths


def main():
    bad = checked = 0
    for path in sorted(changed_pages()):
        if not os.path.exists(path):
            continue  # a page this build deleted cannot have grown a blank line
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
