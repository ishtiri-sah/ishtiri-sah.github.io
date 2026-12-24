#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A card's pick line quotes the same price as the card's own priceline.

Main, 24 Dec: the pick line is written by hand when the card is made, so a price change leaves
it quoting the old number under a priceline that carries the read date. One product, two prices,
on one card. The priceline is the sourced number (it names the read), so the prose follows it.

    python3 build/sync-card-pick.py            report what would change
    python3 build/sync-card-pick.py --apply    change it
"""
import glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
APPLY = '--apply' in sys.argv
CARD = re.compile(r'<section class="model">(.*?)</section>', re.S)
PICK = re.compile(r'(<p class="pick">)(.*?)(</p>)', re.S)
PRICE = re.compile(r'([\d,]{3,})\s*(?:ج\.م|جنيه)')


def card_price(card):
    m = re.search(r'<div class="priceline">\s*<b>([\d,]+) ج\.م</b>', card)
    if m:
        return m.group(1)
    m = re.search(r'<b>السعر</b>\s*([\d,]+)', card)
    return m.group(1) if m else None


def fix_card(card):
    """One card: its pick line and its marks row both quote the priceline's price."""
    want = card_price(card)
    if not want:
        return card, False
    out = card
    m = PICK.search(out)
    if m:
        body = m.group(2)
        found = PRICE.findall(body)
        plain = re.sub(r'<[^>]+>', ' ', body)
        # a line that states a difference («بفرق 506 جنيه»، «أرخص من التاني بـ…») quotes a gap,
        # not this product's price: rewriting it would put a wrong number in the sentence
        if not any(w in plain for w in ('بفرق', 'أرخص من', 'أغلى من', 'أرخص بـ', 'أغلى بـ', 'فرق ')):
            if len(found) == 1 and found[0] != want:
                new_body = PRICE.sub(lambda x: x.group(0).replace(x.group(1), want), body, count=1)
                out = out[:m.start(2)] + new_body + out[m.end(2):]
    # the marks row states the same price again, two lines under the priceline
    out = re.sub(r'(<div class="mrow"><span>السعر</span><span class="mk[^"]*">\s*)([\d,]{3,})',
                 lambda x: x.group(1) + want if x.group(2) != want else x.group(0), out, count=1)
    return out, out != card


def main():
    pages = changed = 0
    for path in sorted(glob.glob('c*.html')) + sorted(glob.glob('prices/**/*.html', recursive=True)):
        t = open(path, encoding='utf-8').read()
        if '<section class="model">' not in t:
            continue
        out, touched = CARD.sub(lambda m: fix_card(m.group(0))[0], t), False
        if out != t:
            pages += 1
            touched = True
            for a, b in zip(CARD.findall(t), CARD.findall(out)):
                if a != b:
                    changed += 1
                    if not APPLY:
                        old = PICK.search(a).group(2)
                        print('  %s: %s' % (path, re.sub(r'<[^>]+>', ' ', old).strip()[:80]))
            if APPLY:
                open(path, 'w', encoding='utf-8').write(out)
        _ = touched
    print('card picks: %d line(s) on %d page(s)%s' % (changed, pages, '' if APPLY else ' (dry run)'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
