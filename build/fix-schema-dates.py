#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The schema's dates need a time and a time zone, or Google calls them invalid.

Rich Results Test on c01, 26 Dec: 4 non-critical issues on the Article - "Invalid datetime value
for 'datePublished'", "missing a time zone", and the same for dateModified. The site wrote
"2026-12-05"; Google wants a full ISO 8601 instant. The date itself does not change: every page is
written and read in Cairo time, so the time zone is +02:00 and the time is the start of that day.

    python3 build/fix-schema-dates.py [--apply]
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
APPLY = '--apply' in sys.argv
LD = re.compile(r'(<script type="application/ld\+json">)(.*?)(</script>)', re.S)
BARE = re.compile(r'("date(?:Published|Modified)":\s*")(\d{4}-\d{2}-\d{2})(")')


def main():
    fixed = 0
    for path in sorted(glob.glob('*.html') + glob.glob('prices/**/*.html', recursive=True)):
        text = open(path, encoding='utf-8').read()
        if '"datePublished"' not in text and '"dateModified"' not in text:
            continue

        def block(m):
            return m.group(1) + BARE.sub(lambda d: d.group(1) + d.group(2) + 'T09:00:00+02:00' + d.group(3),
                                         m.group(2)) + m.group(3)

        out = LD.sub(block, text)
        if out != text:
            fixed += 1
            if APPLY:
                open(path, 'w', encoding='utf-8').write(out)
    print('schema dates: %d page(s) %s' % (fixed, 'fixed' if APPLY else 'would change'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
