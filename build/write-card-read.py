#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اكتب قراية متجر على كارت واحد جوه صفحة مقارنة.

`apply-reads-batch.py` بيكتب بلوك سعر على مستوى الصفحة، وصفحة المقارنة فيها تلات موديلات:
سعر واحد عليها ادعاء غلط (main, 27 Dec). الكاتب ده بيلاقي `section.model` بتاع الموديل
بالحرف ويحدّث جواه حاجتين من نفس القراية: بلوك السعر، وسطر السعر في `specstrip`. وبيكتب صف في
`price-history.jsonl` بنفس القيم.

    python3 build/write-card-read.py --file reads.json [--apply]
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HIST = os.path.join(ROOT, 'build', 'data', 'price-history.jsonl')
AR = ['يناير','فبراير','مارس','أبريل','مايو','يونيو','يوليو','أغسطس','سبتمبر','أكتوبر','نوفمبر','ديسمبر']


def ar_date(iso):
    y, m, d = iso[:10].split('-')
    return '%d %s %s' % (int(d), AR[int(m) - 1], y)


def tokens(model):
    out = []
    for t in re.findall(r'[A-Za-z][A-Za-z0-9\-\./]*[A-Za-z0-9]|[A-Za-z]{2,}', model):
        t = t.strip('.-/')
        if len(t) >= 2:
            out.append(t)
    return out


def find_section(html, model, url=''):
    # The store link is the identity: «فريش 11638» carries no Latin token, so a name-only
    # match skipped three of five real reads on 27 Dec. The URL the card already points at
    # cannot be ambiguous the way a name can.
    if url:
        for m in re.finditer(r'<section class="model">.*?</section>', html, re.S):
            if url in m.group(0):
                return m.start(), m.end(), m.group(0)
    toks = tokens(model)
    for m in re.finditer(r'<section class="model">.*?</section>', html, re.S):
        h = re.search(r'<h3>(.*?)</h3>', m.group(0), re.S)
        if not h:
            continue
        name = re.sub(r'<[^>]+>', '', h.group(1))
        if toks and all(t.lower() in name.lower() for t in toks):
            return m.start(), m.end(), m.group(0)
    return None


def write_block(block, price, url, shop, date):
    stamp = ('<span class="stamp">السعر مقروء %s من صفحة المنتج على %s، والرقم الكبير هو اللي '
             'المشتري بيدفعه. السعر بيتغيّر، فشوف صفحة المنتج يوم الشراء.</span>' % (date, shop))
    line = ('<div class="priceline"><b>%s ج.م</b><a href="%s" target="_blank" '
            'rel="noopener nofollow">صفحة المنتج على %s</a>%s</div>'
            % ('{:,}'.format(price), url, shop, stamp))
    new = re.sub(r'<div class="priceline">.*?</div>', line, block, count=1, flags=re.S)
    if new == block:
        new = block.replace('<div class="specstrip">', line + '<div class="specstrip">', 1)
    new = re.sub(r'(<div><b>السعر</b>)[^<]*(</div>)',
                 lambda m: m.group(1) + '{:,} جنيه'.format(price) + m.group(2), new, count=1)
    return new


def main():
    args = sys.argv[1:]
    if '--file' not in args:
        sys.exit('usage: write-card-read.py --file reads.json [--apply]')
    data = json.load(open(args[args.index('--file') + 1], encoding='utf-8'))
    apply = '--apply' in args
    rows, faults = [], []
    for rec in data.get('changed') or []:
        page, model, url = rec.get('page') or '', rec.get('model') or '', rec.get('url') or ''
        price, shop = rec.get('price'), rec.get('shop') or '2B'
        when = ar_date(rec.get('read_at') or '')
        path = os.path.join(ROOT, page)
        if not (page.startswith('c') and page.endswith('.html')) or not os.path.exists(path):
            faults.append('%s: not a comparison page' % page); continue
        if not price or not url:
            faults.append('%s / %s: no price or no link' % (page, model)); continue
        html = open(path, encoding='utf-8').read()
        hit = find_section(html, model, url)
        if not hit:
            faults.append('%s: no card matches «%s»' % (page, model)); continue
        s, e, block = hit
        newblock = write_block(block, int(price), url, shop, when)
        if newblock == block:
            faults.append('%s / %s: nothing to write' % (page, model)); continue
        if apply:
            open(path, 'w', encoding='utf-8').write(html[:s] + newblock + html[e:])
        rows.append({'page': page, 'model': model, 'store': shop.lower(), 'price': int(price),
                     'available': 'in stock', 'read_at': rec.get('read_at') or '', 'source': url,
                     'logged_at': '2026-12-27T19:00:00', 'method': 'browser'})
        print('  %-8s %-40s %s ج.م' % (page, model[:40], '{:,}'.format(int(price))))
    if apply and rows:
        with open(HIST, 'a', encoding='utf-8') as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + '\n')
    print('card reads: %d written%s · %d skipped' % (len(rows), '' if apply else ' (dry run)', len(faults)))
    for f in faults:
        print('  skip', f)
    return 0


if __name__ == '__main__':
    sys.exit(main())
