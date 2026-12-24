#!/usr/bin/env python3
"""Put a fresh read onto a buying guide, the way apply-reads does for a product page.

Main, 22 Dec: a guide that says "السعر مقروء 15 ديسمبر" while the price was read today is lying
about the same thing a product page lies about. apply-reads only knows prices/ pages, so the 62
guide pages kept their old dates even after their 2B sources were read.

Each <div class="priceline"> block names its own source URL and carries the price and the stamp.
The newest read for that URL in price-history is the truth: if it is newer than the stamp, the
price and the date are replaced, and nothing else on the page is touched.

    python3 build/apply-guide-reads.py            report what would change
    python3 build/apply-guide-reads.py --apply    change it
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(ROOT, 'build', 'data', 'price-history.jsonl')
AR = {1: 'يناير', 2: 'فبراير', 3: 'مارس', 4: 'أبريل', 5: 'مايو', 6: 'يونيو', 7: 'يوليو',
      8: 'أغسطس', 9: 'سبتمبر', 10: 'أكتوبر', 11: 'نوفمبر', 12: 'ديسمبر'}
AR2N = {v: k for k, v in AR.items()}
BLOCK = re.compile(r'<div class="priceline">(.*?)</div>', re.S)
PRICE = re.compile(r'<b>([\d,]+(?:\.\d+)?) ج\.م</b>')
# A stamp may carry a time or only a date: both are a claim about when the price was read, and a
# date-only stamp that STAMP could not parse was silently skipped, so its block never updated.
STAMP = re.compile(r'السعر مقروء (\d{1,2}) (يناير|فبراير|مارس|أبريل|مايو|يونيو|يوليو|أغسطس|سبتمبر|أكتوبر|نوفمبر|ديسمبر) (\d{4})(?:، (\d{1,2}):(\d{2}) (صباحاً|مساءً|ص|م))?')
LINK = re.compile(r'href="(https://[^"]+)"')


def newest_by_source():
    best = {}
    for line in open(LOG, encoding='utf-8'):
        line = line.strip()
        if not line:
            continue
        o = json.loads(line)
        src, price = (o.get('source') or '').strip(), o.get('price')
        if not src.startswith('http') or not price:
            continue
        ra = (o.get('read_at') or '')
        if ra > best.get(src, ('', 0))[0]:
            # a price may carry piastres (fresh.com.eg quotes 8,318.69): int() here silently
            # dropped those blocks from every guide, so their date never moved again.
            best[src] = (ra, float(price) if '.' in str(price) else int(price))
    return best


def money(v):
    """A whole pound prints without decimals; piastres print as the store shows them."""
    v = float(v)
    return format(int(round(v)), ',') if abs(v - round(v)) < 0.005 else format(round(v, 2), ',')


def stamp_text(read_at):
    d, t = read_at[:10], read_at[11:16]
    y, m, day = d.split('-')
    hh, mm = t.split(':')
    h = int(hh)
    half = 'م' if h >= 12 else 'ص'
    h12 = h - 12 if h > 12 else (12 if h == 0 else h)
    return '%d %s %s، %d:%s %s' % (int(day), AR[int(m)], y, h12, mm, half)


def main():
    apply = '--apply' in sys.argv
    best = newest_by_source()
    changed_pages = changed_blocks = 0
    for p in sorted(glob.glob(os.path.join(ROOT, '*.html'))):
        rel = os.path.basename(p)
        s = open(p, encoding='utf-8').read()
        if 'class="priceline"' not in s:
            continue
        page_changed = False

        def fix(m):
            nonlocal changed_blocks, page_changed
            body = m.group(1)
            link = LINK.search(body)
            price_m = PRICE.search(body)
            stamp_m = STAMP.search(body)
            if not link or not price_m or not stamp_m:
                return m.group(0)
            src = link.group(1)
            if src not in best:
                return m.group(0)
            read_at, new_price = best[src]
            if stamp_m.group(4):
                old_stamp = '%s %s %s، %s:%s %s' % (stamp_m.group(1), stamp_m.group(2), stamp_m.group(3),
                                                    stamp_m.group(4), stamp_m.group(5), stamp_m.group(6))
            else:
                old_stamp = '%s %s %s' % (stamp_m.group(1), stamp_m.group(2), stamp_m.group(3))
            # A read logged without a real time (00:00) must not be stamped with a made-up hour.
            new_stamp = (stamp_text(read_at) if not read_at.endswith('T00:00')
                         else '%d %s %s' % (int(read_at[8:10]), AR[int(read_at[5:7])], read_at[:4]))
            if new_stamp == old_stamp and float(price_m.group(1).replace(',', '')) == float(new_price):
                return m.group(0)
            body2 = body.replace(price_m.group(0), '<b>%s ج.م</b>' % money(new_price), 1)
            body2 = body2.replace(old_stamp, new_stamp, 1)
            if body2 == body:
                return m.group(0)
            changed_blocks += 1
            page_changed = True
            print('  %s: %s -> %s (%s)' % (rel, price_m.group(1), money(new_price), new_stamp))
            return '<div class="priceline">' + body2 + '</div>'

        s2 = BLOCK.sub(fix, s)
        # the page's own summary line («الأسعار مقروءة …» and the spec note) is the oldest read
        # among the blocks it summarises: main, 23 Dec — two pricelines read today under a
        # summary that still said yesterday is the same lie as a hub card dated a day late
        stamps = re.findall(r'class="stamp">[^<]*?(\d{1,2})\s+(\S+)\s+(\d{4})', s2)
        dated = [(int(y), AR2N[m], int(d)) for d, m, y in stamps if m in AR2N]
        if dated:
            oldest = min(dated)
            olabel = '%d %s %d' % (oldest[2], AR[oldest[1]], oldest[0])
            def summary(m):
                return m.group(1) + olabel if m.group(1) + olabel != m.group(0) else m.group(0)
            s3 = re.sub(r'(الأسعار مقروءة\s*)\d{1,2}\s+\S+\s+\d{4}', summary, s2)
            s3 = re.sub(r'(class="sc-note">[\s\S]{0,240}?مقروءة\s*)\d{1,2}\s+\S+\s+\d{4}', summary, s3)
            if s3 != s2:
                page_changed = True
                s2 = s3
        if page_changed:
            changed_pages += 1
            if apply:
                open(p, 'w', encoding='utf-8').write(s2)
    print('guide reads: %d block(s) on %d page(s)%s'
          % (changed_blocks, changed_pages, '' if apply else ' (dry run)'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
