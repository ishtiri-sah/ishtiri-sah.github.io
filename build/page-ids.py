#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Every page ID is claimed once. The registry remembers the title a page had the
first time it entered git, and check-page-ids fails if a page's title changes
under the same ID (that is what happens when a new page silently overwrites an
old one, which is how c94 lost its air-conditioner page for an afternoon).

    python3 build/page-ids.py --update   # re-seed the registry from git history
    python3 build/check-page-ids.py      # the gate (runs inside build/finish.py)
"""
import json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REG = os.path.join(ROOT, 'build', 'data', 'page-ids.json')
PAGE = re.compile(r'^(?:c|p)\d+\.html$')


def git(*args):
    return subprocess.run(['git'] + list(args), cwd=ROOT, capture_output=True, text=True).stdout


def title_at(commit, path):
    html = git('show', '%s:%s' % (commit, path))
    m = re.search(r'<title>([^<]*)', html)
    return m.group(1).replace(' | اشتري صح', '').strip() if m else ''


def first_commits():
    """path -> (commit, title) of the commit that first added the page."""
    out = git('log', '--all', '--diff-filter=A', '--name-only', '--format=@@%H', '--', '*.html')
    first, commit = {}, None
    for line in out.splitlines():
        if line.startswith('@@'):
            commit = line[2:].strip()
        elif line.strip() and PAGE.match(os.path.basename(line.strip())):
            first.setdefault(line.strip(), commit)
    return first


def current_title(path):
    try:
        html = open(os.path.join(ROOT, path), encoding='utf-8').read()
    except FileNotFoundError:
        return None
    m = re.search(r'<title>([^<]*)', html)
    return m.group(1).replace(' | اشتري صح', '').strip() if m else ''


def main():
    update = '--update' in sys.argv
    first = first_commits()
    reg = {}
    if os.path.exists(REG) and not update:
        reg = json.load(open(REG, encoding='utf-8'))
    if update or not reg:
        for path, commit in first.items():
            reg[path] = {'first_commit': commit, 'first_title': title_at(commit, path)}
        json.dump(reg, open(REG, 'w', encoding='utf-8'), ensure_ascii=False, indent=1, sort_keys=True)
        print('%d page IDs in the registry' % len(reg))
        return 0
    missing = [p for p in first if p not in reg]
    if missing:
        print('%d page(s) not in the registry — run build/page-ids.py --update: %s'
              % (len(missing), ', '.join(sorted(missing)[:8])))
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
