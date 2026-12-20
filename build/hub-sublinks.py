#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Link a section's own branches from that section's hub, not from the front index.

The mobiles hub carried 169 phones but not one link to the eight brand hubs that sit under it,
and /prices/models/ (the model picker) was reachable from nowhere. A branch belongs under its
section: the front index lists sections, a section lists its own parts.

    python3 build/hub-sublinks.py [--apply]
"""
import glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
BLOCK = re.compile(r'<!--subhub:start-->.*?<!--subhub:end-->\s*', re.S)

# pages that belong to a section without living in a folder under it
EXTRA = {
    'prices/mobiles/index.html': [('../models/', 'كل الموديلات في جدول واحد')],
}


def main():
    changed = 0
    for hub in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', 'index.html'), recursive=True)):
        rel = os.path.relpath(hub, ROOT).replace(os.sep, '/')
        folder = os.path.dirname(hub)
        text = open(hub, encoding='utf-8').read()
        if rel == 'prices/index.html':
            # the front index lists sections as cards; a second list under them is the wall
            if BLOCK.search(text) and APPLY:
                open(hub, 'w', encoding='utf-8').write(BLOCK.sub('', text, count=1))
                changed += 1
            continue
        links = set()
        for h in re.findall(r'href="([^"]+)"', text):
            links.add(os.path.normpath(os.path.join(folder, h.split('#')[0].split('?')[0])))
        subs = []
        for d in sorted(glob.glob(os.path.join(folder, '*', 'index.html'))):
            tgt = os.path.normpath(d)
            if tgt in links:
                continue
            page = open(d, encoding='utf-8').read()
            mh = re.search(r'<h1[^>]*>(.*?)</h1>', page, re.S)
            name = re.sub(r'<[^>]+>', '', mh.group(1)).strip() if mh else os.path.basename(os.path.dirname(d))
            # a brand hub keeps its models in the parent folder, so count the product pages it
            # links to rather than the files beside it
            n = 0
            for h in set(re.findall(r'href="([^"]+\.html)"', page)):
                if h.endswith('index.html'):
                    continue
                if os.path.exists(os.path.normpath(os.path.join(os.path.dirname(d), h.split('#')[0]))):
                    n += 1
            if not n:
                continue  # a branch that leads to no product page is not a section to offer
            subs.append('<li><a href="%s/">%s</a> — %d صفحة</li>' % (os.path.basename(os.path.dirname(d)), name, n))
        for href, label in EXTRA.get(rel, []):
            if os.path.normpath(os.path.join(folder, href.split('#')[0])) not in links:
                subs.append('<li><a href="%s">%s</a></li>' % (href, label))
        if not subs:
            if BLOCK.search(text) and APPLY:
                open(hub, 'w', encoding='utf-8').write(BLOCK.sub('', text, count=1))
                changed += 1
            continue
        block = ('<!--subhub:start-->\n<div class="subhub">\n<h2>أقسام جوه القسم ده</h2>\n<ul>\n%s\n</ul>\n</div>\n'
                 '<!--subhub:end-->\n' % '\n'.join(subs))
        if BLOCK.search(text):
            new = BLOCK.sub(block, text, count=1)
        else:
            anchor = re.search(r'</main>', text) or re.search(r'<footer', text)
            if not anchor:
                continue
            new = text[:anchor.start()] + block + text[anchor.start():]
        if new != text:
            changed += 1
            if APPLY:
                open(hub, 'w', encoding='utf-8').write(new)
            print('%s: %d sub-sections linked' % (rel, len(subs)))
    print('%d hubs given their own branches%s' % (changed, '' if APPLY else ' (dry run)'))


if __name__ == '__main__':
    main()
