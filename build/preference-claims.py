#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Classify every preference claim: computed from the record, or typed by hand.

main, 27 Dec: «أرخص» is not a price, it is a conclusion drawn from prices. A conclusion typed
into the HTML goes wrong the moment a price moves (c21 called its 35 W charger «لأرخص سعر» after
a read made the 65 W one cheaper). This pass only reads and classifies; it writes nothing.

    python3 build/preference-claims.py            # counts
    python3 build/preference-claims.py --pages    # per-page detail
"""
import glob, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import diffclaims  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CARD = re.compile(r'<section class="model">(.*?)</section>', re.S)
NAME = re.compile(r'<h3>(.*?)</h3>', re.S)
PRICE = re.compile(r'<div class="priceline"><b>([\d,٠-٩]+)\s*(?:ج\.م|جنيه)')
CHEAP = re.compile(r'الأرخص|أرخص')
EXPENS = re.compile(r'الأغلى|أغلى')
# «أرخص من X» is a pairwise comparison, not a superlative: it is checked against one other card.
PAIR = re.compile(r'^(?:\s|،)*(?:بـ|من|\d|[\u0660-\u0669])')
# «في المقارنة» is the whole page, not a subset: it is a normal claim. Only a qualifier
# that names a narrower set («أرخص بلوتوث» · «أرخص بارد وساخن») makes it unverifiable.
QUALIFIED = re.compile(r'^\s+\S+(?:\s+\S+)?\s+(?:هنا|في الصفحة|بينا|في الفئة)')


def num(s):
    return int(s.translate(str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')).replace(',', ''))


def cards(t):
    out = []
    for m in CARD.finditer(t):
        b = m.group(1)
        n = NAME.search(b)
        p = PRICE.search(b)
        out.append({'body': b, 'name': re.sub(r'<[^>]+>', '', n.group(1)).strip() if n else '',
                    'price': num(p.group(1)) if p else None})
    return out


def main():
    detail = '--pages' in sys.argv
    computed = typed_wrong = uncheckable = pairwise = qualified = 0
    rows = []
    for path in sorted(glob.glob(os.path.join(ROOT, 'c*.html'))):
        t = open(path, encoding='utf-8').read()
        cs = cards(t)
        priced = [c for c in cs if c['price']]
        if len(priced) < 2:
            continue
        lo = min(c['price'] for c in priced)
        hi = max(c['price'] for c in priced)
        for c in cs:
            # every «أغلى/أرخص N جنيه من X» on the card must equal the two prices on the page
            for d in diffclaims.claims(c['body']):
                other = diffclaims.resolve(cs, c, d['ref'])
                if other is None and d['group']:
                    rivals = [x for x in cs if x is not c and x['price']]
                    if rivals:
                        other = min(rivals, key=lambda x: abs(x['price'] - c['price']))
                if not (other and c['price']):
                    pairwise += 1
                    rows.append((os.path.basename(path), c['name'][:32], 'فرق', d['amt'], '?', False))
                    continue
                real = abs(c['price'] - other['price'])
                want = 'أغلى' if c['price'] > other['price'] else 'أرخص'
                ok = real == diffclaims.num(d['amt']) and want == d['dir'] and real != 0
                pairwise += not ok
                rows.append((os.path.basename(path), c['name'][:32], 'فرق', d['amt'], real, ok))
            txt = re.sub(r'<[^>]+>', ' ', c['body'])
            # Only a claim about THIS card counts: the pick label, a pros/cons bullet, or a
            # sentence that predicates the superlative on the card («هو الأرخص»). «أرخص من X»
            # and «زي الأغلى منها» compare and are counted separately, not as claims.
            claims = []
            # A claim about the card starts with the superlative: «الأغلى: …», «أرخص سعر»,
            # «لأرخص سعر». «سعر قريب من الأرخص» and «بين الأرخص والأغلى» point at the other
            # products, they claim nothing about this one.
            LEAD = re.compile(r'^\s*(?:ل)?(?:الأرخص|أرخص|الأغلى|أغلى)')
            for lab in re.finditer(r'pick-lab">([^<]*)<', c['body']):
                if LEAD.match(lab.group(1)):
                    claims.append(lab.group(1))
            for li in re.finditer(r'<li>([^<]*)</li>', c['body']):
                # «زي الغلايات الأغلى» and «نفس سعة الأرخص» point at the other products, they do
                # not claim anything about this card: they are references, not claims.
                if not LEAD.match(li.group(1)):
                    continue
                claims.append(li.group(1))
            txt_claims = ' \n '.join(claims)
            for m in CHEAP.finditer(txt_claims):
                # «أرخص من X» / «أرخص بـ…» compares with one other card, it is not a
                # superlative claim about the whole page: look at what follows the word.
                after = txt_claims[m.start() + len(m.group(0)):]
                if PAIR.search(after):
                    continue
                if not c['price']:
                    uncheckable += 1
                    continue
                ok = c['price'] == lo
                computed += ok
                typed_wrong += not ok
                rows.append((os.path.basename(path), c['name'][:32], 'أرخص', c['price'], lo, ok))
            for m in EXPENS.finditer(txt_claims):
                after = txt_claims[m.start() + len(m.group(0)):]
                if PAIR.search(after):
                    continue  # counted by the difference pass above
                if QUALIFIED.search(after):
                    qualified += 1
                    continue
                if not c['price']:
                    uncheckable += 1
                    continue
                ok = c['price'] == hi
                computed += ok
                typed_wrong += not ok
                rows.append((os.path.basename(path), c['name'][:32], 'أغلى', c['price'], hi, ok))
    # main, 27 Dec: a difference («أغلى 150 جنيه») is a number derived from two prices and goes
    # stale the same way; a qualified claim («أرخص بلوتوث في المقارنة») needs an attribute record
    # that does not exist. Both are faults, not exceptions.
    print('preference claims on cards: %d computed · %d typed and wrong · %d uncheckable (no price)'
          % (computed, typed_wrong, uncheckable))
    print('differences that do not match the two prices («أغلى 150 جنيه» / «أرخص من X»): %d' % pairwise)
    print('qualified attribute claims («أرخص بلوتوث في المقارنة»): %d — no attribute record, so they come out' % qualified)
    print('faults for a gate: %d' % (typed_wrong + pairwise + qualified))
    if detail:
        for r in rows:
            print('  %-10s %-34s %-5s price=%s target=%s %s' % (r[0], r[1], r[2], r[3], r[4], 'ok' if r[5] else 'WRONG'))
    return 1 if (typed_wrong or pairwise or qualified) else 0


if __name__ == '__main__':
    sys.exit(main())
