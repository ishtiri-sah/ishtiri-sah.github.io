#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""One product, one price, in every place the page prints it.

main, 26 Dec: «سطر «السعر:» والكارت والوصف والسكيما لازم كلهم يتولّدوا من نفس سجل القراءة الواحد».
c01 printed 6,999 in the card and 6,299 in the description; c02 and c09 did the same. The old gate
(build/check-price-conflicts.py) looked only inside the card, so it saw nothing wrong.

This gate resolves each card to its newest price record by the store URL in the card's link - the
only key both record shapes share - and fails the build when the card's priceline, its «السعر»
mark, a price-shaped number in its prose, or the page description disagree with that record.
"""
import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pricetruth as pt  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
CARD = re.compile(r'<section class="model">.*?</section>', re.S)
H3 = re.compile(r'<h3>(.*?)</h3>', re.S)
# the href has to be inside the priceline, not anywhere after it: a lazy .*? with re.S ran past
# the div and picked up the Amazon block's link, so a card with no shop link was "resolved"
# through Amazon — and removing that block on 27 Dec made three cards invisible to this gate
PRICELINE = re.compile(r'<div class="priceline">(.*?)</div>', re.S)
HREF = re.compile(r'href="(https?://[^"]+)"')
PL = re.compile(r'<div class="priceline">\s*<b>([\d,]{3,}) ج\.م</b>')
MARK = re.compile(r'<span>السعر</span><span[^>]*>([\d,]{3,})')
TAG = re.compile(r'<[^>]+>')
PROSE = [re.compile(r'<p class="(?:pick|why)">(.*?)</p>', re.S),
         re.compile(r'<div class="(?:pros|cons)">(.*?)</div>', re.S)]
SUMMARY = re.compile(r'<p>السعر:\s*([^<]*?)</p>')
LDDESC = re.compile(r'"description":\s*"((?:[^"\\]|\\.)*)"')
DESCS = [re.compile(r'<meta name="description" content="([^"]*)"'),
         re.compile(r'<meta property="og:description" content="([^"]*)"'),
         re.compile(r'<meta name="twitter:description" content="([^"]*)"')]


AR = {'٠': '0', '١': '1', '٢': '2', '٣': '3', '٤': '4',
      '٥': '5', '٦': '6', '٧': '7', '٨': '8', '٩': '9', '٬': ',', '،': ','}


def norm(s):
    for a, b in AR.items():
        s = s.replace(a, b)
    return s


def num(s):
    return int(norm(s).replace(',', ''))


def main():
    recs = pt.load()
    bad = checked = no_rec = 0
    for path in sorted(glob.glob('c*.html')):
        text = open(path, encoding='utf-8').read()
        if 'class="model"' not in text:
            continue
        page_ok = {}          # model short name -> card price, for the description check
        n_cards = len(CARD.findall(text))
        for card in CARD.findall(text):
            pl = PL.search(card)
            if not pl:
                continue
            checked += 1
            price = num(pl.group(1))
            name = TAG.sub('', H3.search(card).group(1)).strip() if H3.search(card) else ''
            short = TAG.sub('', H3.search(card).group(1)).split()[0] if H3.search(card) else ''
            page_ok[name or short] = price        # a card with no record still prints a price
            line = PRICELINE.search(card)
            href = HREF.search(line.group(1)) if line else None
            if not href:
                no_rec += 1
                print('NOTE %s · %s: card prints a price but links no shop' % (path, name[:40]))
                continue
            rec = pt.newest_by_url(recs, href.group(1))
            if not rec:
                no_rec += 1
                print('NOTE %s · %s: no price record for this link' % (path, name[:40]))
                continue
            if int(rec['price']) != price:
                print('FAIL %s · %s: card %d, newest record %d (%s)'
                      % (path, name[:40], price, int(rec['price']), rec['_read'][:10]))
                bad += 1
                continue
            mk = MARK.search(card)
            if mk and num(mk.group(1)) != price:
                print('FAIL %s · %s: card %d, «السعر» mark %d' % (path, name[:40], price, num(mk.group(1))))
                bad += 1
                continue
            hist = {p for p, _ in pt.history_for_url(recs, href.group(1)) if p != price}
            for rx in PROSE:
                for m in rx.finditer(card):
                    for n in pt.price_numbers(TAG.sub(' ', m.group(1))):
                        if n in hist:
                            print('FAIL %s · %s: card %d, prose still says %d' % (path, name[:40], price, n))
                            bad += 1
            page_ok[name or short] = price
        if not page_ok or n_cards < 2:
            continue          # one card is a product page, not a comparison
        prices = set(page_ok.values())
        for rx in DESCS:
            m = rx.search(text)
            if not m:
                continue
            desc = TAG.sub(' ', m.group(1))
            shaped = set()
            for mm in re.finditer(r'بـ\s*([\d,]{3,})|([\d,]{3,})\s*(?:جنيه|ج\.م)', desc):
                shaped.add(mm.group(1) or mm.group(2))
            for n in sorted(shaped, key=lambda x: desc.find(x)):
                v = num(n)
                if v in prices:
                    continue
                if re.search(r'في حدود\s*$', desc[:desc.find(n)]):
                    continue          # an approximation, not a second price (main: c92)

                print('FAIL %s: description says %s, no card on the page carries that price (cards: %s)'
                      % (path, n, ', '.join('{:,}'.format(x) for x in sorted(prices))))
                bad += 1
            for p_, n_ in page_ok.items():
                if '{:,}'.format(n_) not in desc:
                    print('NOTE %s: description omits the card price of %s (%s)' % (path, p_, '{:,}'.format(n_)))
            break
        for ld in LDDESC.finditer(text):
            desc = norm(ld.group(1))
            for n in sorted(set(re.findall(r'بـ\s*([\d,]{3,})', desc)), key=lambda x: desc.find(x)):
                if num(n) not in prices:
                    print('FAIL %s: schema description says %s, no card carries that price' % (path, n))
                    bad += 1
        for sm in SUMMARY.finditer(text):
            head = re.split(r'فرق|\.', sm.group(1))[0]
            for n in re.findall(r'[\d,]{3,}', head):
                v = num(n)
                if v not in prices:
                    print('FAIL %s: «السعر:» line says %s, no card carries that price (cards: %s)'
                          % (path, n, ', '.join('{:,}'.format(x) for x in sorted(prices))))
                    bad += 1
    print('card price: %d card(s) checked, %d disagreement(s), %d without a record'
          % (checked, bad, no_rec))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
