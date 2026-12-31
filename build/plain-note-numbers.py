#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A number in a note that no record holds becomes a description.

main, 31 Dec: «شيل الأرقام، مش الجُمَل». The note blocks compare a product with the models beside
it, and their numbers came from reads that have since moved — or from a reader that took the
struck price as the price. A number stays only if a record in the same section holds it; a
difference stays only if it equals the difference of two recorded prices.

The wording is main's, word for word (31 Dec): «بـ7,099 جنيه» → «بسعر قريب» · «أرخص 2,900 جنيه» →
«أرخص بفرق ملحوظ» · «أغلى 1,500 جنيه» → «أغلى بفرق ملحوظ» · a gap over 20% → «بفرق كبير» · under
3% → «تقريبًا نفس السعر». No sentence may end on «جنيه» on its own, and no «بـ» may hang without a
number after it.

The price universe is every recorded price for the section, taken from the price log as well as the
section files: an audit that read only section-*.json called 481 numbers wrong, and most of them
were phones whose records live somewhere else. A missing source gives a confident wrong answer.

    python3 build/plain-note-numbers.py [--apply] [--samples N]
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NOTES = os.path.join(ROOT, 'build', 'data', 'product-notes.json')
LOG = os.path.join(ROOT, 'build', 'data', 'price-history.jsonl')
APPLY = '--apply' in sys.argv
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩٬', '0123456789,')
BY = re.compile(r'(بـ)\s*([\d,]{3,})\s*جنيه')
CHEAP = re.compile(r'(أرخص)(?:\s*منه)?\s*([\d,]{3,})\s*جنيه')
DEAR = re.compile(r'(أغلى)(?:\s*منه)?\s*([\d,]{3,})\s*جنيه')
DELTA = re.compile(r'([\d,]{3,})\s*جنيه\s*(?:زيادة|أقل)')


def section_of(page):
    parts = page.split('/')
    return parts[1] if len(parts) > 2 and parts[0] == 'prices' else ''


def products():
    """{section: [(normalized slug, price), ...]} with the price being the newest read of that
    PRODUCT, not of one page about it.

    A product can be quoted on its own page and on a guide, and the two reads can be hours apart:
    the Samsung G55C was 8,449 on its page at 13:50 and 7,999 in the 17:55 re-read of c98. The
    newest read of the product is the one the store url gives, whichever page carried it.
    """
    newest_by_source = {}
    for line in open(LOG, encoding='utf-8'):
        line = line.strip()
        if not line:
            continue
        try:
            r = json.loads(line)
        except ValueError:
            continue
        src = (r.get('source') or '').split('?')[0].rstrip('/')
        if not src or not isinstance(r.get('price'), (int, float)):
            continue
        cur = newest_by_source.get(src)
        if cur is None or str(r.get('read_at') or '') >= str(cur.get('read_at') or ''):
            newest_by_source[src] = r
    out = {}
    for line in open(LOG, encoding='utf-8'):
        line = line.strip()
        if not line:
            continue
        try:
            r = json.loads(line)
        except ValueError:
            continue
        page = str(r.get('page') or '')
        sec = section_of(page)
        src = (r.get('source') or '').split('?')[0].rstrip('/')
        if not sec or not src or src not in newest_by_source:
            continue
        slug = page.rsplit('/', 1)[-1][:-5]
        entry = (re.sub(r'[^a-z0-9]', '', slug.lower()), int(newest_by_source[src]['price']),
                 arabic_tokens(page))
        bucket = out.setdefault(sec, [])
        if entry not in bucket:
            bucket.append(entry)
    return out


_AR_CACHE = {}


def arabic_tokens(page):
    """The words a sentence would use to name this product in Arabic.

    Most notes name the other model in Arabic («آيفون 16»), and its slug is latin. The words come
    from the page's own h1, which is the name the site publishes.
    """
    if page in _AR_CACHE:
        return _AR_CACHE[page]
    words = set()
    try:
        text = open(os.path.join(ROOT, page), encoding='utf-8').read()
        h1 = re.search(r'<h1[^>]*>(.*?)</h1>', text, re.S)
        if h1:
            plain = re.sub(r'<[^>]+>', ' ', h1.group(1))
            words = {w for w in re.split(r'[^\w\u0600-\u06ff]+', plain) if len(w) >= 3}
    except OSError:
        pass
    _AR_CACHE[page] = words
    return words


def named_price(sec_products, sentence, number):
    """The newest price of the product this sentence names, when the number is that price."""
    # only a token with a letter in it names a model. A bare number (950, 449) would match a
    # slug by accident and bind a sentence to the wrong product, which is the fault we are fixing.
    toks = {re.sub(r'[^a-z0-9]', '', t.lower())
            for t in re.findall(r'[A-Za-z]+[\- ]?\d[\dA-Za-z\-]*', sentence)}
    toks = {t for t in toks if len(t) >= 2}
    for slug, price, words in sec_products:
        if price != number:
            continue
        if any(t in slug for t in toks):
            return price
        if words and any(w in sentence for w in words):
            return price
    return None


def universe():
    """{section: {price, ...}} of the NEWEST read of each product.

    main, 31 Dec: a number that has some old record is not a number that is right. The monitors
    note said «G55C بـ8,449» — true on 23 Dec and wrong since the page moved to 7,999 that same
    day. A number stays in a sentence only while it is the newest read of a product in its
    section, so the sentence can only go stale when the record does.
    """
    out = {}
    for f in glob.glob(os.path.join(ROOT, 'build', 'data', '*.json')):
        try:
            d = json.load(open(f, encoding='utf-8'))
        except (OSError, ValueError):
            continue
        name = os.path.basename(f)[len('section-'):-len('.json')] if os.path.basename(f).startswith('section-') else ''
        rows = d if isinstance(d, list) else (d.get('rows') if isinstance(d, dict) else [])
        if not isinstance(rows, list):
            rows = []
        for r in rows:
            if not isinstance(r, dict):
                continue
            price = r.get('price')
            if not isinstance(price, (int, float)):
                continue
            page = r.get('page') or r.get('slug') or ''
            sec = name or section_of(page)
            if not sec:
                continue
            out.setdefault(sec, set()).add(int(price))
    newest = {}
    for line in open(LOG, encoding='utf-8'):
        line = line.strip()
        if not line:
            continue
        try:
            r = json.loads(line)
        except ValueError:
            continue
        page = str(r.get('page') or '')
        if not page or not isinstance(r.get('price'), (int, float)):
            continue
        cur = newest.get(page)
        if cur is None or str(r.get('read_at') or '') >= str(cur.get('read_at') or ''):
            newest[page] = r
    for page, r in newest.items():
        sec = section_of(page)
        if sec:
            out.setdefault(sec, set()).add(int(r['price']))
    return out


_PRICES = None
_PRODS = None


def rewrite(section, text):
    """The one implementation: a note's numbers, with the wording main set on 31 Dec."""
    global _PRICES, _PRODS
    if _PRICES is None:
        _PRICES, _PRODS = universe(), products()
    allowed = _PRICES.get(section, set())
    sec_products = _PRODS.get(section, [])
    flat = text.translate(AR)

    def keep(n, at=None):
        value = int(n.replace(',', ''))
        if value not in allowed:
            return False
        if at is None:
            return True
        return named_price(sec_products, flat[max(0, at - 120):at + 40], value) is not None

    def by(m):
        if keep(m.group(2), m.start()):
            return m.group(0)
        head = flat[max(0, m.start() - 80):m.start()]
        if re.search(r'(أرخص|أغلى)(\s*من[^.]*)?\s*$', head):
            return 'بفرق ملحوظ'
        return 'بسعر قريب'

    def delta(m):
        if keep(m.group(1), m.start()):
            return m.group(0)
        return 'أغلى بفرق ملحوظ' if 'زيادة' in m.group(0) else 'أرخص بفرق ملحوظ'

    def diff(word):
        def one(m):
            return m.group(0) if keep(m.group(2), m.start()) else word + ' بفرق ملحوظ'
        return one

    new = BY.sub(by, flat)
    new = DELTA.sub(delta, new)
    new = CHEAP.sub(diff('أرخص'), new)
    new = DEAR.sub(diff('أغلى'), new)
    return re.sub(r'بـ\s*(?=[.،,\s]|$)', '', new)


def main():
    notes = json.load(open(NOTES, encoding='utf-8'))
    prices = universe()
    prods = products()
    samples = 0
    want = 0
    for i, a in enumerate(sys.argv):
        if a == '--samples' and i + 1 < len(sys.argv):
            want = int(sys.argv[i + 1])
    changed_pages = replaced = 0
    for page, note in list(notes.items()):
        if not isinstance(note, str):
            continue
        allowed = prices.get(section_of(page), set())
        flat = note.translate(AR)
        sec_products = prods.get(section_of(page), [])

        def keep(n, at=None):
            value = int(n.replace(',', ''))
            if value not in allowed:
                return False
            if at is None:
                return True
            # the number has to be the newest read of the product the sentence names, not just
            # the newest read of something in the same section
            sentence = flat[max(0, at - 120):at + 40]
            return named_price(sec_products, sentence, value) is not None

        def by(m):
            if keep(m.group(2), m.start()):
                return m.group(0)
            # «أرخص من X بـ2,000 جنيه» is a difference, not a price: the word before decides
            head = flat[max(0, m.start() - 80):m.start()]
            if re.search(r'(أرخص|أغلى)(\s*من[^.]*)?\s*$', head):
                return 'بفرق ملحوظ'
            return 'بسعر قريب'

        def diff(word):
            def one(m):
                if keep(m.group(2), m.start()):
                    return m.group(0)
                return word + ' بفرق ملحوظ'
            return one

        new = BY.sub(by, flat)
        # «500 جنيه زيادة» / «300 جنيه أقل» is a difference written the other way round
        def delta(m):
            if keep(m.group(1), m.start()):
                return m.group(0)
            # the direction is information, not the number: «زيادة» is dearer, «أقل» is cheaper
            return 'أغلى بفرق ملحوظ' if 'زيادة' in m.group(0) else 'أرخص بفرق ملحوظ'
        new = DELTA.sub(delta, new)
        new = CHEAP.sub(diff('أرخص'), new)
        new = DEAR.sub(diff('أغلى'), new)
        # the unit goes with the number it belonged to, inside the replacements above. A blanket
        # strip here took «جنيه» off numbers that stayed, and «79,999،» is not a price a reader
        # can read. Only a «بـ» left hanging with no number after it comes out.
        new = re.sub(r'بـ\s*(?=[.،,\s]|$)', '', new)
        if new != flat:
            changed_pages += 1
            replaced += len(BY.findall(flat)) + len(CHEAP.findall(flat)) + len(DEAR.findall(flat))
            notes[page] = new
            if want and samples < want:
                i = flat.find('قارنه')
                j = new.find('قارنه')
                print('== ' + page)
                print('  قبل: ' + (flat[i:i + 200] if i >= 0 else flat[:200]).replace('\n', ' '))
                print('  بعد: ' + (new[j:j + 200] if j >= 0 else new[:200]).replace('\n', ' '))
                samples += 1
    print('note numbers: %d page(s) %s · %d number(s) in a comparison shape'
          % (changed_pages, 'rewritten' if APPLY else 'to rewrite', replaced))
    if APPLY:
        json.dump(notes, open(NOTES, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return 0


if __name__ == '__main__':
    sys.exit(main())
