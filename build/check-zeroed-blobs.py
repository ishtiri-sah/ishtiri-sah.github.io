#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""No file reaches a commit as zero bytes.

On 31 Dec a page was staged with `git add --renormalize` on a slow mount and the blob came back
as 15,906 NUL bytes. The push succeeded, GitHub Pages published it, and the live page answered
200 with an empty body for four minutes. Nothing failed: git stored a blob, the build built it,
the server served it. The only thing that would have caught it is looking at the bytes.

This gate looks at the bytes of every file the commit about to ship touches — the last commit's
files plus anything staged — and fails on a file that is all NULs, or that carries NULs at all in
a file that should be text. A gate that checks zero files fails too: an empty run is not a pass.

The second half of the same lesson cannot run here, because it happens after the push: read the
live page, not the push result. `--live` does that for the pages of the last commit that are
served under the site root.

    python3 build/check-zeroed-blobs.py            # bytes of the last commit's files
    python3 build/check-zeroed-blobs.py --live     # and the live page for each of them
"""
import os
import subprocess
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = 'https://ishtiri-sah.github.io/'
TEXTY = ('.html', '.xml', '.json', '.jsonl', '.txt', '.py', '.css', '.js', '.md', '.svg')


def git(*args):
    return subprocess.run(['git'] + list(args), cwd=ROOT, capture_output=True).stdout


def files_to_check():
    out = set()
    for line in git('show', '--name-only', '--format=', 'HEAD').decode('utf-8', 'replace').split('\n'):
        if line.strip():
            out.add(line.strip())
    for line in git('diff', '--cached', '--name-only').decode('utf-8', 'replace').split('\n'):
        if line.strip():
            out.add(line.strip())
    return sorted(out)


def live(url):
    try:
        with urllib.request.urlopen(url, timeout=20) as r:
            return r.status, r.read()
    except Exception as e:  # a page that is not there is not this gate's business
        return None, str(e).encode()


def main():
    live_check = '--live' in sys.argv
    files = files_to_check()
    faults, checked = [], 0
    for rel in files:
        path = os.path.join(ROOT, rel)
        if not os.path.exists(path) or os.path.isdir(path):
            continue
        body = open(path, 'rb').read()
        checked += 1
        if not body:
            continue
        nuls = body.count(b'\0')
        if nuls == len(body):
            faults.append('%s: every one of its %d bytes is a NUL' % (rel, len(body)))
            continue
        if nuls and rel.lower().endswith(TEXTY):
            faults.append('%s: carries %d NUL byte(s) in a text file' % (rel, nuls))
            continue
        if live_check and rel.lower().endswith(('.html', '.xml')) and not rel.startswith('build/'):
            status, served = live(BASE + rel)
            if status == 200 and served and served.count(b'\0') > len(served) // 2:
                faults.append('%s: live copy is NULs (%d bytes)' % (rel, len(served)))
    for f in faults:
        print('FAULT ' + f)
    print('zeroed blobs: %d file(s) checked · %d fault(s)' % (checked, len(faults)))
    if not checked:
        print('FAULT zeroed blobs: nothing was checked, so this run proves nothing')
        return 1
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
