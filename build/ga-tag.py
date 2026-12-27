#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Every page carries the GA4 tag. Idempotent: pages that already have it are left alone.

The tag was added once from a throwaway checkout (a throwaway checkout), so a page built afterwards
silently shipped without it and no gate noticed. This reads the repo it lives in.
"""
import glob
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SNIP = ('<script async src="https://www.googletagmanager.com/gtag/js?id=G-M606MSYYZJ"></script>'
        "<script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}"
        "gtag('js',new Date());gtag('config','G-M606MSYYZJ');</script>")
APPLY = '--apply' in sys.argv


def main():
    missing = []
    for f in sorted(glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True)):
        rel = os.path.relpath(f, ROOT).replace(os.sep, '/')
        if rel.startswith(('build/', 'img/')):
            continue
        s = open(f, encoding='utf-8', errors='replace').read()
        if 'G-M606MSYYZJ' in s:
            continue
        missing.append(rel)
        if APPLY:
            if '</head>' in s:
                s = s.replace('</head>', SNIP + '</head>', 1)
            else:
                s = SNIP + s
            open(f, 'w', encoding='utf-8').write(s)
    for m in missing:
        print('  no GA4 tag: ' + m)
    print('ga tag: %d pages %s' % (len(missing), 'tagged' if APPLY else 'missing [dry]'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
