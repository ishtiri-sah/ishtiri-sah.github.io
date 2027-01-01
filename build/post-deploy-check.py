#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Read the pages the last push changed, from the live site, and fail if any came back empty.

Main, 1 Jan 2027: "لو النشر نفسه بيرد ٢٠٠ بجسم فاضي (نافذة نشر)، البوابة مش هتمسكها. زوّد فحص بعد
الدفع ... ولو الفحص لقى صفحة فاضية، أعِد الدفع تلقائيًا مرة واحدة."

Every other gate reads the working tree, so none of them can see a deploy that served an empty body
with a 200 — which is exactly what happened to one product page for most of today. This one reads
what the reader gets.

    python3 build/post-deploy-check.py                 # check the last push
    python3 build/post-deploy-check.py --since <sha>   # check a specific push
    python3 build/post-deploy-check.py --repush        # retry the deploy once when it finds a fault

Exit code 0 means every changed page came back whole.
"""
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
BASE = 'https://ishtiri-sah.github.io/'
WAIT = 90
RETRY_WAIT = 120


def sh(*args):
    return subprocess.run(args, capture_output=True, text=True).stdout.strip()


def changed_pages(ref):
    out = sh('git', 'show', '--name-only', '--pretty=format:', ref)
    files = [f for f in out.splitlines() if f.endswith('.html') and not f.startswith(('build/', '.git/'))]
    return files


def fetch(path, timeout=20):
    url = BASE + path
    req = urllib.request.Request(url, headers={'Cache-Control': 'no-cache', 'User-Agent': 'post-deploy-check'})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read()
            return r.status, body
    except urllib.error.HTTPError as e:
        return e.code, b''
    except Exception as e:  # noqa: BLE001 - a network error is a failed check, not a crash
        return 0, str(e).encode()


def check(pages, label):
    faults = []
    for p in pages:
        status, body = fetch(p)
        head = body[:400].decode('utf-8', 'ignore').lower()
        if status != 200:
            faults.append('%s: HTTP %s' % (p, status))
        elif len(body) == 0:
            faults.append('%s: 200 with an empty body' % p)
        elif '<!doctype' not in head:
            faults.append('%s: no doctype (%d bytes)' % (p, len(body)))
    print('post-deploy %s: %d pages read from the live site · %d faults' % (label, len(pages), len(faults)))
    for f in faults[:20]:
        print('  ' + f)
    return faults


def main():
    argv = sys.argv[1:]
    ref = argv[argv.index('--since') + 1] if '--since' in argv else sh('git', 'rev-parse', 'HEAD')
    repush = '--repush' in argv
    pages = changed_pages(ref)
    if not pages:
        print('post-deploy: no changed pages in %s' % ref)
        return 0
    print('post-deploy: waiting %ds for the deploy of %s' % (WAIT, ref[:7]))
    time.sleep(WAIT)
    faults = check(pages, ref[:7])
    if not faults:
        return 0
    if not repush:
        return 1
    # one automatic retry: an empty page on the live site is a deploy fault, and a fresh push is
    # the only lever a static host gives us
    print('post-deploy: faults found, pushing once to rebuild')
    sh('git', 'commit', '--allow-empty', '-m', 'rebuild: post-deploy check found an empty page')
    push = subprocess.run(['git', '-c', 'pack.threads=1', '-c', 'core.compression=1', 'push', 'origin', 'HEAD:main'],
                          capture_output=True, text=True)
    if push.returncode != 0:
        print('post-deploy: the retry push failed: %s' % push.stderr.strip()[:300])
        return 1
    print('post-deploy: retry pushed, waiting %ds' % RETRY_WAIT)
    time.sleep(RETRY_WAIT)
    faults = check(pages, 'retry')
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
