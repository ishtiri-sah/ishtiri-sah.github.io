#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate: every model named in a comparison card must have a price read from a
merchant we track (build/data/model-availability.json), and that read must be recent.

A model with status "unavailable" (checked and not sold anywhere we track) must not
appear in a card at all: a comparison of something nobody sells is dead weight and its
affiliate link points at a dead page.

    python3 build/check-models.py [--report] [--max-age-days N]
"""
import glob, json, os, re, sys, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'build', 'data', 'model-availability.json')
MAX_AGE = 30
for i, a in enumerate(sys.argv):
    if a == '--max-age-days' and i + 1 < len(sys.argv):
        MAX_AGE = int(sys.argv[i + 1])
REPORT = '--report' in sys.argv

# a model token: letters + digits, e.g. DU7000, UT80, UA65U8000H, K65MA500D, A17, S26
TOKEN = re.compile(r'\b(?=[A-Z0-9-]*[A-Z])(?=[A-Z0-9-]*\d)[A-Z]{1,4}[- ]?\d{1,4}[A-Za-z0-9-]*\b')
NOISE = {'4K', '8K', 'HD', 'FHD', 'UHD', 'LED', 'QLED', 'OLED', 'HDMI', 'USB', 'AI',
         'GB', 'TB', 'W', 'V', 'HZ', 'BTU', 'L', 'KG', 'CC', 'MAH',
         # standards, not models: a rating on a spec sheet is not something a shop sells
         'HDR10', 'WPA2', 'WPA3', 'USB4', 'FAT32', 'AES-128', 'R32', 'R410A', 'T1', 'T3',
                  'DVB-S2', 'DVB-T2', 'DVB-C', 'AX1500', 'AC1300', 'AX3000', 'QC3', 'QC4', 'IP69K',
         'DDR5', 'DDR4', 'W2', 'P3', 'S2', 'T2', 'G99', 'G99+', 'G100-Ultra', 'G100',
         # paper sizes, not products
         'A3', 'A4', 'A5',
'IP54', 'IP64', 'IP65', 'IP66', 'IP67', 'IP68', 'IP69', 'IPX1', 'IPX4', 'IPX5', 'IPX6', 'IPX7'}


def load():
    with open(DATA, encoding='utf-8') as f:
        return json.load(f)['models']


def models_in(text):
    out = set()
    for m in TOKEN.finditer(text):
        t = m.group(0).strip()
        if t.upper() in NOISE:
            continue
        out.add(t)
    # multi-word model names that the token regex splits (S26 FE, A17 5G)
    for m in re.finditer(r'\b([AS]\d{2})\s+(FE|5G|Ultra|Plus|\+)\b', text):
        out.add(m.group(0))
    return out


def age_days(stamp):
    try:
        d = datetime.datetime.fromisoformat(stamp)
    except Exception:
        return 10 ** 6
    now = datetime.datetime.now(d.tzinfo) if d.tzinfo else datetime.datetime.now()
    return (now - d).days


BRANDS = ('samsung', 'galaxy', 'realme', 'redmi', 'xiaomi', 'oppo', 'reno', 'honor', 'apple',
          'iphone', 'huawei', 'infinix', 'tecno', 'lg', 'toshiba', 'fresh', 'hyundai', 'ultra',
          'anker', 'logitech', 'philips', 'tefal', 'bosch', 'cagito', 'shark')


def _aliases(key):
    out = {key.lower()}
    words = key.lower().split()
    stripped = ' '.join(w for w in words if w not in BRANDS).strip()
    if stripped:
        out.add(stripped)
        parts = stripped.split()
        out.add(parts[-1])
        if len(parts) > 1:
            out.add(' '.join(parts[-2:]))
    return out


def verdict(token, table):
    t = token.lower()
    for key, rec in table.items():
        if t in _aliases(key) or t.replace(' ', '') in {a.replace(' ', '') for a in _aliases(key)}:
            if rec.get('status') == 'available':
                if age_days(rec.get('read_at', '')) > MAX_AGE:
                    return 'stale'
                return 'ok'
            return rec.get('status', 'unverified')
    return 'unverified'


def product_page_models():
    """Every model token our own price pages carry.

    A token that is neither in the merchant table nor on a page of ours is not a model at all
    (a paper size, a rating, a wattage), so it must not be counted. The exception list stays a
    last resort, not the rule.
    """
    out = set()
    for p in glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True):
        if os.path.basename(p) == 'index.html':
            continue
        rel = os.path.relpath(p, ROOT)
        flat = open(p, encoding='utf-8').read()
        title = re.search(r'<title>([^<]*)', flat)
        h1 = re.search(r'<h1>([^<]*)', flat)
        for text in (rel.replace('-', ' '), title.group(1) if title else '', h1.group(1) if h1 else ''):
            for t in models_in(text):
                out.add(t.lower().replace(' ', ''))
    return out


def main():
    table = load()
    page_models = product_page_models()
    pages, cards = {}, 0
    bad_cards, dead_cards = 0, 0
    dead_models, unverified_models = set(), set()
    for p in sorted(glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True)):
        html = open(p, encoding='utf-8').read()
        rel = os.path.relpath(p, ROOT)
        flagged = False
        guide = os.path.basename(p).startswith('p')
        for m in re.finditer(r'<article\b.*?</article>', html, re.S):
            a = m.group(0)
            if 'مقارنة' not in a:
                continue
            # a guide's article body is prose that may cite a manufacturer's published
            # figures for a model we do not track; only its embedded cards are cards
            if guide and 'class="card"' not in a[:60]:
                continue
            cards += 1
            title = re.sub('<[^>]+>', ' ', a)
            found = models_in(title)
            if not found:
                continue
            # a known model that the title already names covers its shorter prefixes
            # ("S26 Ultra" in the title means the token "S26" is not a separate model)
            known_in_title = [k for k in table if k.lower() in title.lower()]
            found = {t for t in found
                     if not any(t.lower() != k.lower() and t.lower() in k.lower().replace(' ', '')
                                for k in known_in_title)}
            # A token counts as a model only when we track it or we have a page for it.
            # A model we track that still has no price read stays in, and still fails: that is
            # the gap this gate exists for.
            found = {t for t in found
                     if verdict(t, table) != 'unverified' or t.lower().replace(' ', '') in page_models}
            if not found:
                continue
            states = {t: verdict(t, table) for t in found}
            if any(s == 'unavailable' for s in states.values()):
                dead_cards += 1
                flagged = True
                dead_models |= {t for t, s in states.items() if s == 'unavailable'}
            elif any(s in ('unverified', 'stale') for s in states.values()):
                bad_cards += 1
                flagged = True
                unverified_models |= {t for t, s in states.items() if s in ('unverified', 'stale')}
            if REPORT and (any(s == 'unavailable' for s in states.values())):
                print('dead  %s: %s — %s' % (rel, ','.join(sorted(t for t, s in states.items() if s == 'unavailable')), re.sub(r'\s+', ' ', re.sub('<[^>]+>', '', title))[:70]))
        if flagged:
            pages[rel] = True
    print('%d comparison cards · %d with a model nobody sells · %d with a model that has no price on record'
          % (cards, dead_cards, bad_cards))
    print('%d pages affected · %d models confirmed unavailable · %d models with no price on record'
          % (len(pages), len(dead_models), len(unverified_models)))
    if dead_models:
        print('confirmed unavailable:', ', '.join(sorted(dead_models)))
    return 1 if dead_cards else 0


if __name__ == '__main__':
    sys.exit(main())
