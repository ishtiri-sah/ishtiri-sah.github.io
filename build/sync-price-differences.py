#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Every price difference on a page is subtracted from the record, never typed.

main, 27 Dec: «أغلى 150 جنيه» is a number derived from two prices. When one price moves the
sentence goes wrong and nothing points at it — no «الأرخص» to catch the eye. The difference is
computed here from the two cards on the page; when the other model cannot be resolved, or the
two prices are equal, the claim comes out instead of staying as a guess.

    python3 build/sync-price-differences.py            # report
    python3 build/sync-price-differences.py --apply
"""
import glob, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from diffclaims import cards_of, claims, fmt, num, resolve  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# «أرخص سعر: 5,499 جنيه» / «الأغلى: 7,349 جنيه» — a superlative label carrying its price.
# The label is the claim and the price belongs to the card, not to the sentence.
LABEL = re.compile(r'(الأرخص|أرخص سعر|الأغلى|أغلى سعر)\s*:?\s*(?:بـ)?[\d,٠-٩]+\s*جنيه')
APPLY = '--apply' in sys.argv


def main():
    fixed = dropped = unresolved = 0
    for path in sorted(glob.glob(os.path.join(ROOT, 'c*.html'))):
        t = open(path, encoding='utf-8').read()
        cards = cards_of(t)
        if len([c for c in cards if c['price']]) < 2:
            continue
        changed = False
        for c in reversed(cards):
            if not c['price']:
                continue
            body = c['body']
            edits = []
            for d in reversed(claims(body)):
                other = resolve(cards, c, d['ref'])
                ref = d['ref']
                if other is None and d['group']:
                    rivals = [x for x in cards if x is not c and x['price']]
                    if rivals:
                        other = min(rivals, key=lambda x: abs(x['price'] - c['price']))
                        ref = other['name']
                real = abs(c['price'] - other['price']) if other else None
                if other is None or real == 0:
                    # no certain referent, or the two prices are equal: the claim comes out
                    edits.append((d['m'].start(), d['m'].end(), ''))
                    dropped += 1
                    continue
                want = 'أغلى' if c['price'] > other['price'] else 'أرخص'
                if real != num(d['amt']) or d['dir'] != want:
                    fixed += 1
                    print('%s: %s — %s %s -> %s %s (vs %s)' %
                          (os.path.basename(path), c['name'][:24], d['dir'], fmt(num(d['amt'])),
                           want, fmt(real), other['name'][:22]))
                edits.append((d['m'].start(), d['m'].end(),
                              '%s %s جنيه من %s' % (want, fmt(real), ref.strip())))
            if edits:
                for a, b, rep in edits:
                    body = body[:a] + rep + body[b:]
                changed = True
            # a claim removed at the start of the sentence left «class="why">. سلكية…» (c03)
            new_body = re.sub(r'(class="why">)\s*\.\s*', r'\1', body)
            if LABEL.search(new_body):
                new_body = LABEL.sub(lambda m: m.group(1), new_body)
                dropped += 1
            if new_body != c['body']:
                t = t[:c['span'][0]] + new_body + t[c['span'][1]:]
                changed = True
        if changed and APPLY:
            open(path, 'w', encoding='utf-8').write(t)
    print('%s: %d difference(s) recomputed · %d claim(s) removed (no certain referent or equal prices)'
          % ('applied' if APPLY else 'dry run', fixed, dropped))
    return 0


if __name__ == '__main__':
    sys.exit(main())
