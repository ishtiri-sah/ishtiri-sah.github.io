#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Link every section hub from the home page.

Search Console, 21 Dec: 1,454 sitemap URLs, 27 pages Google knows about, and crawl "by purpose"
was 98% Refresh / 2% Discovery. Google crawls the links it has, and the home page linked only 8
of the 30 section hubs, so most of the site had no path in from the one page Google visits most.
This writes the full list, generated from the folders, between two markers.

    python3 build/home-sections.py [--apply]
"""
import glob
import html
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
HOME = os.path.join(ROOT, 'index.html')
START = '<!--home-sections:start-->'
END = '<!--home-sections:end-->'
BLOCK = re.compile(re.escape(START) + r'.*?' + re.escape(END), re.S)


def label_of(path):
    text = open(path, encoding='utf-8').read()
    m = re.search(r'<h1[^>]*>(.*?)</h1>', text, re.S)
    name = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', m.group(1))).strip() if m else ''
    name = re.sub(r'^(أسعار|سعر)\s+', '', name)
    name = re.sub(r'\s+في مصر.*$', '', name).strip()
    return name or os.path.basename(os.path.dirname(path))


def main():
    hubs = sorted(glob.glob(os.path.join(ROOT, 'prices', '*', 'index.html')))
    items = []
    for hub in hubs:
        rel = os.path.relpath(hub, ROOT).replace(os.sep, '/')
        href = rel[:-len('index.html')]
        items.append('<li><a href="%s">%s</a></li>' % (href, html.escape(label_of(hub), quote=False)))
    block = (START + '\n<div class="sec-h"><h2>كل الأقسام</h2></div>\n'
             '<ul class="hsec">' + ''.join(items) + '</ul>\n'
             '<style>.hsec{columns:2;column-gap:24px;list-style:none;padding:0;margin:0 0 18px}'
             '.hsec li{margin:0 0 8px}@media(max-width:640px){.hsec{columns:1}}</style>\n' + END)
    text = open(HOME, encoding='utf-8').read()
    if BLOCK.search(text):
        new = BLOCK.sub(block, text, count=1)
    else:
        anchor = text.rfind('<footer')
        if anchor < 0:
            anchor = text.rfind('</body>')
        new = text[:anchor] + block + '\n' + text[anchor:]
    if APPLY and new != text:
        open(HOME, 'w', encoding='utf-8').write(new)
    print('home sections: %d hubs%s' % (len(items), '' if APPLY else ' (dry run)'))


if __name__ == '__main__':
    main()
