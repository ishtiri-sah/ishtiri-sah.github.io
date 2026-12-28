#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A page does not point at an image that is not on disk.

The section builder writes a photo for every product; the files for the new models were never
downloaded, so 21 pages pointed at nothing. A broken image is worse than no image: it is the
first thing a reader sees.

    python3 build/drop-missing-images.py [--apply]
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
APPLY = '--apply' in sys.argv
FIG = re.compile(r'<figure[^>]*>\s*<img[^>]*src="([^"]+)"[^>]*>\s*</figure>\s*', re.S)


def main():
    dropped = 0
    for path in sorted(glob.glob('prices/**/*.html', recursive=True)):
        t = open(path, encoding='utf-8').read()
        page_dir = os.path.dirname(path)

        def sub(m):
            nonlocal dropped
            src = m.group(1)
            if src.startswith(('http', 'data:')):
                return m.group(0)
            target = os.path.normpath(os.path.join(page_dir, src.lstrip('/')))
            if os.path.exists(target):
                return m.group(0)
            dropped += 1
            return ''
        new = FIG.sub(sub, t)
        if new != t and APPLY:
            open(path, 'w', encoding='utf-8').write(new)
    print('%s: %d figure(s) dropped' % ('applied' if APPLY else 'dry run', dropped))
    return 0


if __name__ == '__main__':
    sys.exit(main())
