#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A page three folders deep was still writing the nav links of a page two folders deep.

prices/air-conditioners/lg/index.html linked «../../prices/», which from that depth is
prices/air-conditioners/prices/ — a 404. 232 internal links across the deeper hubs were like
that, because the same header and footer template was copied with a fixed «../../» prefix.

A link that points at nothing but whose tail exists at the site root is rewritten to that root
path. Root-absolute links work at any depth, so the fix holds when a page moves again.

    python3 build/fix-relative-links.py [--apply]
"""
import glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
HREF = re.compile(r'href="((?:\.\./)+[^"]*)"')
PLAIN = re.compile(r'href="((?!/)(?!\.\./)(?!https?:)(?!mailto:)(?!tel:)(?!\.)([^"#][^"]*))"')



def exists(rel):
    p = os.path.join(ROOT, rel)
    return os.path.exists(p) or os.path.exists(os.path.join(p, 'index.html'))


def main():
    fixed_pages = fixed_links = 0
    for page in sorted(glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True)):
        rel_page = os.path.relpath(page, ROOT).replace(os.sep, '/')
        if rel_page.startswith(('build/', 'img/')):
            continue
        folder = os.path.dirname(page)
        text = open(page, encoding='utf-8', errors='replace').read()
        changed = [0]

        def repl(m):
            href = m.group(1)
            target = os.path.normpath(os.path.join(folder, href)).replace(os.sep, '/')
            if exists(target):
                return m.group(0)
            tail = re.sub(r'^(?:\.\./)+', '', href)
            # the tail may live at the root or under prices/, depending on which template the
            # page was copied from
            for cand in (tail, 'prices/' + tail):
                if cand and exists(os.path.normpath(cand)):
                    changed[0] += 1
                    return 'href="/%s"' % os.path.normpath(cand)
            return m.group(0)

        def repl_plain(m):
            href = m.group(1)
            target = os.path.normpath(os.path.join(folder, href)).replace(os.sep, '/')
            if exists(target):
                return m.group(0)
            # the brands page was built from the wrong base: its links belong under prices/
            cand = os.path.normpath(os.path.join('prices', href))
            if exists(cand):
                changed[0] += 1
                return 'href="/%s"' % cand
            return m.group(0)

        new = PLAIN.sub(repl_plain, HREF.sub(repl, text))
        if changed[0]:
            fixed_pages += 1
            fixed_links += changed[0]
            if APPLY:
                open(page, 'w', encoding='utf-8').write(new)
    print('%d links repaired on %d pages%s' % (fixed_links, fixed_pages, '' if APPLY else ' (dry run)'))


if __name__ == '__main__':
    main()
