#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate: a page's Offer must not claim InStock while the page says «ناقص».

    python3 build/check-availability.py
"""
import importlib.util, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("fa", os.path.join(ROOT, "build", "fix-availability.py"))
fa = importlib.util.module_from_spec(spec)
sys.argv = [sys.argv[0]]          # dry run: the module only writes with --apply
spec.loader.exec_module(fa)


def main():
    bad = fa.scan()
    total = sum(len(v) for v in bad.values())
    if total:
        print('availability: %d pages disagree with their own stock state' % total)
        for sec, pages in bad.items():
            print('  %-13s %d  e.g. %s' % (sec, len(pages), pages[0]))
        print('FAIL: the Offer must say what the page says')
        return 1
    print('availability: every Offer matches its page state')
    return 0


if __name__ == '__main__':
    sys.exit(main())
