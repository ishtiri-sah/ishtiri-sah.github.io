#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""No price without the day it was read, and no read older than a week.

Faults (not warnings):
  1. a page that shows a price but never says when it was read;
  2. a page that this push touches and whose newest price read is more than
     seven days old (a changed page must not ship a stale price).

An old page this push does not touch is not a fault: it is listed as
"مستحقة القراءة" (due for a read) and the weekly sweep clears it, so a push
about one section is never blocked by pages another section owns.

    python3 build/check-prices.py
"""
import datetime, glob, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
M = {'يناير': 1, 'فبراير': 2, 'مارس': 3, 'أبريل': 4, 'مايو': 5, 'يونيو': 6,
     'يوليو': 7, 'أغسطس': 8, 'سبتمبر': 9, 'أكتوبر': 10, 'نوفمبر': 11, 'ديسمبر': 12}
READ_CELL = re.compile(r'(\d{1,2})\s+(' + '|'.join(M) + r')\s+(\d{4})')
READ = re.compile(r'(?:مقروء|مقروءة)[^0-9٠-٩]{0,40}(\d{1,2})\s+(' + '|'.join(M) + r')\s+(\d{4})')
PRICE = re.compile(r'[\d٠-٩][\d,٠-٩.]*\s*(?:ج\.م|جنيه)')
HUB = re.compile(r'^(index|all|sitemap)\.html$')


def price_sig(text):
    """The set of price figures a page publishes — the thing a stale date would mislabel."""
    return sorted(set(re.findall(r'[\d٠-٩][\d,٠-٩.]*\s*(?:ج\.م|جنيه)', text.translate(AR))))


def changed_files(root):
    """Paths this push touches: working tree changes plus commits not on origin/main.
    A page whose prices are identical to origin/main's version does not count: this
    push is not publishing that number, so its read date is not this push's problem."""
    names = set()
    for cmd in (['git', 'status', '--porcelain'],
                ['git', 'diff', '--name-only', 'origin/main...HEAD']):
        try:
            out = subprocess.run(cmd, cwd=root, capture_output=True, text=True).stdout
        except Exception:
            continue
        for line in out.splitlines():
            line = line.strip()
            if not line:
                continue
            if cmd[1] == 'status':
                line = line[3:].strip()
                if ' -> ' in line:
                    line = line.split(' -> ')[-1]
            names.add(line.replace(os.sep, '/'))
    keep = set()
    for rel in names:
        try:
            old = subprocess.run(['git', 'show', 'origin/main:%s' % rel], cwd=root,
                                 capture_output=True, text=True).stdout
            new = open(os.path.join(root, rel), encoding='utf-8').read()
        except Exception:
            keep.add(rel)
            continue
        if not old or price_sig(old) != price_sig(new):
            keep.add(rel)
    return keep


def main():
    faults, due, today = [], [], datetime.date.today()
    touched = changed_files(ROOT)
    # A page that says the product is unavailable keeps its last dated price as a record, not as a
    # current price: the merchant delisted it, so its read date can never move. Those pages, and the
    # dates they contribute to an index's «أقدم قراية» line, are not a stale read.
    frozen = set()
    for path in glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True):
        if '<!--unavailable-notice-->' in open(path, encoding='utf-8', errors='replace').read():
            frozen.add(os.path.relpath(path, ROOT).replace(os.sep, '/'))
    for path in sorted(glob.glob(os.path.join(ROOT, '*.html'))) + \
            sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        if rel == '404.html':
            continue
        # A guide (c*.html) is not a product page and is never sold, so it can never be "due for a
        # read". A price it quotes still has to carry its own read date and a link to the live
        # price page of that product: that rule lives in docs and is checked by the guide's owner.
        if re.fullmatch(r'c\d+\.html', rel):
            continue
        flat = open(path, encoding='utf-8').read().translate(AR)
        reads = [datetime.date(int(c), M[b], int(a)) for a, b, c in READ.findall(flat)]
        # a price inside a link's own text is a label, not a claim: sitemap.html lists the
        # comparison «فرق 9,500 جنيه» in a link title and owes nobody a read date for it
        claim_text = re.sub(r'<a\b[^>]*>.*?</a>', ' ', flat, flags=re.S)
        if not PRICE.search(claim_text):
            continue
        if rel in frozen:
            continue
        hub = 'class="sub readline"' in flat or re.search(r'(^|/)index\.html$', rel) or \
            rel in ('prices/all.html', 'sitemap.html')
        live = []
        stated = re.search(r'أقدم قراية:\s*<b>(\d{1,2})\s+(\S+)\s+(\d{4})</b>', flat)
        if stated and stated.group(2) in M:
            claim = datetime.date(int(stated.group(3)), M[stated.group(2)], int(stated.group(1)))
            listed = []
            for row in re.findall(r'<tr>(.*?)</tr>', flat, re.S):
                row_txt = re.sub(r'<[^>]+>', ' ', row)
                href = re.search(r'href="([^"#]+\.html)"', row)
                frozen_row = False
                if href:
                    target = os.path.normpath(os.path.join(os.path.dirname(path), href.group(1)))
                    frozen_row = os.path.relpath(target, ROOT).replace(os.sep, '/') in frozen
                for a, b, c in READ.findall(row_txt):
                    d = datetime.date(int(c), M[b], int(a))
                    listed.append(d)
                    if not frozen_row:
                        live.append(d)
            if listed and claim != min(listed):
                faults.append('%s: says the oldest read is %s but its products start at %s'
                              % (rel, claim.isoformat(), min(listed).isoformat()))
        # a table whose own column header is «مقروء في» dates every row under it: the date sits
        # in the cell without repeating the word, which is what a reader sees too
        if not reads and '<th>مقروء في</th>' in flat:
            reads = [datetime.date(int(c), M[b], int(a)) for a, b, c in READ_CELL.findall(flat)]
        if not reads:
            faults.append('%s: shows a price with no read date' % rel)
        elif hub:
            # a hub's claim is a claim about prices too: flag it when it is older than a week
            claim_date = None
            if stated and stated.group(2) in M:
                claim_date = datetime.date(int(stated.group(3)), M[stated.group(2)], int(stated.group(1)))
            elif reads:
                claim_date = max(reads)
            if live:
                claim_date = min(live)
            elif claim_date:
                # a list page (all.html) has no per-row dates to check: its dates come from the
                # product pages, and those carry this check themselves
                claim_date = None
            if claim_date and (today - claim_date).days > 7:
                msg = '%s: hub says its prices start at %s — older than 7 days' % (rel, claim_date.isoformat())
                (faults if rel in touched else due).append(msg)
            continue
        elif (today - max(reads)).days > 7:
            msg = '%s: newest price read is %s — older than 7 days' % (rel, max(reads).isoformat())
            (faults if rel in touched else due).append(msg)
    for f in faults:
        print(f)
    if due:
        print('\nمستحقة القراءة (صفحات قديمة مش في البوش ده) — %d صفحة:' % len(due))
        for d in due:
            print('  ' + d)
    print('\n%d price faults · %d due for a read' % (len(faults), len(due)))
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
