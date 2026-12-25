#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The gate stamp is a fingerprint of the content, not a claim about the working tree.

The gates write files while they run, so "the tree is clean" was never true at stamp time and
every publish was refused for a reason that had nothing to do with the gates. This hashes the
tracked content instead: the same bytes the gates measured, and the same bytes being pushed.

    python3 build/content-stamp.py --write      # after a complete green run
    python3 build/content-stamp.py --check      # from the pre-push hook
"""
import hashlib
import json
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STAMP = os.path.join(ROOT, '.gates-stamp')


def tracked():
    out = subprocess.run(['git', 'ls-files', '-z'], cwd=ROOT, capture_output=True).stdout
    return [p for p in out.decode('utf-8', 'replace').split('\0') if p]


def fingerprint():
    h = hashlib.sha256()
    for rel in sorted(tracked()):
        path = os.path.join(ROOT, rel)
        h.update(rel.encode('utf-8'))
        if os.path.exists(path):
            with open(path, 'rb') as f:
                while True:
                    chunk = f.read(1 << 20)
                    if not chunk:
                        break
                    h.update(chunk)
    return h.hexdigest()


def main():
    write = '--write' in sys.argv
    check = '--check' in sys.argv
    fp = fingerprint()
    if write:
        gates = None
        for i, a in enumerate(sys.argv):
            if a == '--gates' and i + 1 < len(sys.argv):
                gates = int(sys.argv[i + 1])
        json.dump({'fingerprint': fp, 'gates': gates, 'at': time.time()}, open(STAMP, 'w'))
        print('stamped %s (%s gates)' % (fp[:12], gates))
        return 0
    if check:
        if not os.path.exists(STAMP):
            print('publish refused: no gate stamp — run build/publish.sh', file=sys.stderr)
            return 1
        d = json.load(open(STAMP))
        if d.get('fingerprint') != fp:
            print('publish refused: the content changed since the gate run (stamp %s, now %s)'
                  % (str(d.get('fingerprint'))[:12], fp[:12]), file=sys.stderr)
            return 1
        print('gate stamp ok: %s gates green on this exact content' % d.get('gates'), file=sys.stderr)
        return 0
    print(fp)
    return 0


if __name__ == '__main__':
    sys.exit(main())
