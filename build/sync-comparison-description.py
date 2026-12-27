#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""وصف صفحة المقارنة والسكيما والأو جي: كل رقم فيهم بيتولّد من سجل الكارت، مش مكتوب بإيد.

main, 27 Dec: التمانية أماكن لازم يقرأوا من مصدر واحد. الأماكن الأربعة اللي على مستوى الصفحة
(description · og:description · twitter:description · JSON-LD) بتحمل نفس الجملة، فبدل ما الكاتب
يخترع وصف جديد ويكسر أسلوب الصفحة، بيدوّر على كل رقم في الجملة ويربطه بالموديل اللي قبله في
النص، ويستبدله بسعر سجله — والفرق يتعاد حسابه من الطرح، وتاريخ القراية يتجدد.

    python3 build/sync-comparison-description.py [--apply]

**NOT WIRED INTO THE BUILD, AND NOT READY.** On 27 Dec it ran over 27 live pages and left two
defects: c57's JSON-LD kept two old numbers, and ItemList names came out empty on c04 (the global
`content="…"` replacement and the blob rewrite both reach further than the sentence they mean to
fix). Before it touches a page again it needs a fixture test: a copy of one comparison page, the
four places asserted byte for byte, and a reverse test that a wrong number in each place fails.
"""
import glob, importlib.util, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location('pt', os.path.join(ROOT, 'build', 'pricetruth.py'))
pt = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pt)

AR = ['يناير','فبراير','مارس','أبريل','مايو','يونيو','يوليو','أغسطس','سبتمبر','أكتوبر','نوفمبر','ديسمبر']
CARD = re.compile(r'<section class="model">(.*?)</section>', re.S)
LINK = re.compile(r'<div class="priceline">.*?href="(https?://[^"]+)"', re.S)
MONEY = re.compile(r'([\d,]{3,})\s*(?:ج\.م|جنيه)')
DAY = re.compile(r'\d{1,2}\s+(?:' + '|'.join(AR) + r')\s+\d{4}')
PLACES = [(r'<meta name="description" content="([^"]*)"', 'description'),
          (r'(property="og:description" content=")([^"]*)(")', 'og'),
          (r'(name="twitter:description" content=")([^"]*)(")', 'twitter')]


def ar_date(iso):
    y, m, d = iso[:10].split('-')
    return '%d %s %s' % (int(d), AR[int(m) - 1], y)


def cards_of(t, recs):
    out = []
    for m in CARD.finditer(t):
        block = m.group(1)
        h = re.search(r'<h3>(.*?)</h3>', block, re.S)
        name = re.sub(r'<[^>]+>', '', h.group(1)).strip() if h else ''
        link = LINK.search(block)
        rec = pt.newest_by_url(recs, link.group(1)) if link else None
        if rec and name:
            out.append((name, int(rec['price']), rec))
    return out


def rewrite(text, cards):
    """بدّل كل رقم بسعر الكارت اللي اسمه قبل الرقم في الجملة."""
    changed = False
    for hit in reversed(list(MONEY.finditer(text))):
        before = text[:hit.start()]
        owner = None
        for name, price, rec in cards:
            toks = [x for x in re.findall(r'[A-Za-z][A-Za-z0-9\-]*\d[A-Za-z0-9\-]*', name)]
            if toks and any(tk.lower() in before[-60:].lower() for tk in toks):
                owner = (name, price, rec)
                break
        if not owner:
            continue
        want = '{:,}'.format(owner[1])
        if hit.group(1) != want:
            text = text[:hit.start()] + text[hit.start():].replace(hit.group(1), want, 1)
            changed = True
    # the difference, if the sentence states one: it is a subtraction, not a sentence
    nums = sorted({p for _, p, _ in cards})
    for m in re.finditer(r'الفرق\s*([\d,]{3,})', text):
        if len(nums) >= 2:
            want = '{:,}'.format(nums[-1] - nums[0])
            if m.group(1) != want:
                text = text[:m.start(1)] + want + text[m.end(1):]
                changed = True
    # the read date is the newest read among the cards
    newest = max((r['read_at'] for _, _, r in cards), default='')
    if newest:
        for m in DAY.finditer(text):
            if m.group(0) != ar_date(newest):
                text = text[:m.start()] + ar_date(newest) + text[m.end():]
                changed = True
                break
    return text, changed


def main():
    apply = '--apply' in sys.argv
    recs = pt.load()
    touched = 0
    for path in sorted(glob.glob(os.path.join(ROOT, 'c*.html'))):
        rel = os.path.basename(path)
        t = open(path, encoding='utf-8').read()
        cards = cards_of(t, recs)
        if len(cards) < 2:
            continue
        new = t
        for pat, label in PLACES:
            for m in re.finditer(pat, new):
                old = m.group(1) if label == 'description' else m.group(2)
                val, ch = rewrite(old, cards)
                if ch:
                    if label == 'description':
                        new = new.replace('content="%s"' % old, 'content="%s"' % val, 1)
                    else:
                        new = new.replace(old, val, 1)
        for m in re.finditer(r'<script type="application/ld\+json">(.*?)</script>', new, re.S):
            blob = m.group(1)
            val, ch = rewrite(blob, cards)
            if ch:
                new = new.replace(blob, val, 1)
        if new != t:
            touched += 1
            print('  %s: the four page-level places follow the cards' % rel)
            if apply:
                open(path, 'w', encoding='utf-8').write(new)
    print('comparison descriptions: %d page(s) %s' % (touched, 'written' if apply else '(dry run)'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
