#!/usr/bin/env python3
"""Find product pages whose price read date is older than 7 days, and mark them.

A page is stale when the newest date it carries (آخر تحديث / مقروء) is more
than STALE_DAYS days before today. Stale pages get one visible line right after
the price block, saying when the price was last read and that it needs a refresh.
The line is inserted once and updated in place on later runs, so the script is
idempotent. --list only prints, --apply writes.

Usage: python3 build/check-stale.py [--apply] [--days N]
"""
import datetime
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MONTHS = {
    'يناير': 1, 'فبراير': 2, 'مارس': 3, 'أبريل': 4, 'مايو': 5, 'يونيو': 6,
    'يوليو': 7, 'أغسطس': 8, 'سبتمبر': 9, 'أكتوبر': 10, 'نوفمبر': 11, 'ديسمبر': 12,
}
DATE_RE = re.compile(r'(\d{1,2})\s+(' + '|'.join(MONTHS) + r')\s+(20\d\d)')
MARK_RE = re.compile(r'<p class="stale"[^>]*>.*?</p>\n?', re.S)


SRC_RE = re.compile(r'<p class="psrc">(.*?)</p>', re.S)
READ_RE = re.compile(r'مقروء\s+(\d{1,2})\s+(' + '|'.join(MONTHS) + r')\s+(20\d\d)')
UPDATED_RE = re.compile(r'آخر تحديث\s+(\d{1,2})\s+(' + '|'.join(MONTHS) + r')\s+(20\d\d)')


def _one(m):
    try:
        return datetime.date(int(m.group(3)), MONTHS[m.group(2)], int(m.group(1)))
    except (ValueError, AttributeError):
        return None


def read_date(html):
    """The date the page says its price was read, or None.

    It used to take the newest date anywhere on the page, so any newer date — a neighbour's
    read, a section date, a footer — made a 12-day-old price look 8 days old. Three shoe pages
    read on 19 December were reported as 23 December that way (main, 31 Dec). The price's own
    line is the only one that answers this question, and it says «مقروء».
    """
    src = SRC_RE.search(html)
    if src:
        d = _one(READ_RE.search(src.group(1)))
        if d:
            return d
    d = _one(READ_RE.search(html))
    if d:
        return d
    d = _one(UPDATED_RE.search(html))
    if d:
        return d
    return None


def main():
    apply = '--apply' in sys.argv
    days = 7
    if '--days' in sys.argv:
        days = int(sys.argv[sys.argv.index('--days') + 1])
    today = datetime.date.today()
    stale, fresh, undated = [], 0, []
    for path in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
        if os.path.basename(path) == 'index.html':
            continue
        html = open(path, encoding='utf-8').read()
        if 'http-equiv="refresh"' in html or 'class="pnum"' not in html:
            continue
        d = read_date(html)
        if d is None:
            undated.append(path)
            continue
        age = (today - d).days
        if age <= days:
            fresh += 1
            continue
        stale.append((path, d, age))
        if apply:
            note = (f'<p class="stale"[^>]*>آخر قراءة للسعر: {d.day} {d.strftime("%-d") and ""}'
                    f'{d.day} {[k for k, v in MONTHS.items() if v == d.month][0]} {d.year}'
                    f' — عدّى {age} يوم، السعر محتاج تحديث.</p>\n')
            html = MARK_RE.sub('', html)
            html = html.replace('</div>', note + '</div>', 1) if False else re.sub(
                r'(<p class="pnum"[^>]*>.*?</p>)', r'\1\n' + note, html, count=1, flags=re.S)
            open(path, 'w', encoding='utf-8').write(html)
    print(f'fresh (<= {days} days): {fresh} | stale: {len(stale)} | undated: {len(undated)}')
    for path, d, age in stale[:20]:
        print(f'  {age:>3}d  {d.isoformat()}  {os.path.relpath(path, ROOT)}')
    if len(stale) > 20:
        print(f'  ... and {len(stale) - 20} more')
    if undated:
        print('undated:', [os.path.relpath(p, ROOT) for p in undated[:5]])


if __name__ == '__main__':
    main()
