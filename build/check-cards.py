#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fail the build when a card is malformed.

Three faults have all shipped at least once, and each one is cheap to catch here:

  1. one <article class="card"> holding several links — a loop that opened the card
     once and appended an <a> per item, so five comparisons became one card;
  1b. a <div class="grid3"> holding fewer than two cards — the loop wrote the row wrapper
     inside its own iteration, so every card sat alone in a three-column row and two
     thirds of the screen stayed empty;
  2. a card with no image, or an image whose file is missing (a 404 on the live page);
  3. two different cards showing the same product photo — the reader then reads one card's
     picture as the other card's product. General-guide cards are exempt: they carry one
     neutral drawing per category from img/guide/, not a product photo;
  4. a card whose photo belongs to a different product than the card's title says.

Rule 3 is checked on the file name: when the name carries a model token (letters plus
digits, e.g. FAF-M1800, A17, SMS6ECI83T) that token has to appear in the card title.
That is exactly the check that would have stopped an LG photo landing on a Xiaomi card
named for its model. A photo whose name carries no model cannot be checked this way, so
it is listed for the visual audit instead of failing the build.

    python3 build/check-cards.py            # exit 1 on a fault
    python3 build/check-cards.py --report   # also print the cards a human must eyeball
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CARD = re.compile(r'<article class="(?:card|mcard)"[^>]*>(.*?)</article>', re.S)
# a model token looks like FAF-M1800, SMS6ECI83T, A17 — not a guide photo called p05.jpg
MODEL = re.compile(r'[A-Za-z]{2,6}[-_ ]?\d{2,}[A-Za-z0-9-]*')
HUB = ('index.html', 'comps.html', 'phones.html')


def pages():
    import pages as page_mod
    return sorted(page_mod.page_list())



PRICE = re.compile(r'[\d٠-٩][\d,٠-٩.]*\s*(?:جنيه|ج\.م)')


def publishes_price(text):
    """A page publishes a price when it states one. A difference between two prices
    ("فرق 9,500 جنيه") is not a price the reader can be charged: a guide built on
    thresholds and differences follows the 30-day content rule, not the 7-day one."""
    for m in PRICE.finditer(text):
        if re.search(r'(?:فرق|الفرق)\s*$', text[max(0, m.start() - 12):m.start()]):
            continue
        return True
    return False


def card_has_price(body):
    """True when the page the card points at publishes a price, so the 7-day rule applies."""
    m = re.search(r'<h3><a href="([^"]+)"', body)
    if not m:
        return False
    target = os.path.join(ROOT, m.group(1).split('#')[0])
    if not os.path.exists(target):
        return False
    try:
        return publishes_price(open(target, encoding='utf-8', errors='replace').read())
    except Exception:
        return False


def pale_image(path):
    """True when a photo is so close to white and so low in contrast that it fades on cream."""
    try:
        from PIL import Image, ImageStat
    except ImportError:
        return False
    if not path.lower().endswith(('.jpg', '.jpeg', '.png', '.webp')):
        return False  # tiles and drawings are meant to be light
    try:
        im = Image.open(path).convert('L').resize((64, 64))
    except Exception:
        return False
    st = ImageStat.Stat(im)
    return st.mean[0] > 225 and st.stddev[0] < 60


def flat_image(path):
    """True when the image is a near-blank white block: a photo that reads as an empty box."""
    try:
        from PIL import Image, ImageStat
    except ImportError:
        return False
    if not path.lower().endswith(('.jpg', '.jpeg', '.png', '.webp')):
        return False  # tiles and drawings are meant to be light
    try:
        im = Image.open(path).convert('L').resize((64, 64))
    except Exception:
        return False
    st = ImageStat.Stat(im)
    return st.mean[0] > 235 and st.stddev[0] < 10

def norm(s):
    return re.sub(r'[\u064B-\u0652]', '', s).lower()


def div_close(s, i):
    depth = 0
    for m in re.finditer(r'<div\b|</div>', s[i:]):
        depth += -1 if m.group(0) == '</div>' else 1
        if depth == 0:
            return i + m.end()
    return -1


def check(path):
    rel = os.path.relpath(path, ROOT)
    html = open(path, encoding='utf-8').read()
    faults, eyeball = [], 0
    warnings = []
    seen = {}
    # the published page is not a data source: a copy of the search index inside the
    # HTML is dead weight on every visitor and drifts from search-index.json
    # every image must resolve from the page's own folder: a page inside /prices/ that
    # asks for img/guide/x.svg gets /prices/img/guide/x.svg and a 404
    page_dir = os.path.dirname(path)
    for m in re.finditer(r'<img[^>]+src="([^"]+)"', html):
        src = m.group(1)
        if src.startswith(('http://', 'https://', 'data:')):
            continue
        target = (os.path.join(ROOT, src.lstrip('/')) if src.startswith('/')
                  else os.path.join(page_dir, src))
        if not os.path.exists(os.path.normpath(target)):
            faults.append('%s: image does not resolve from this page — %s' % (rel, src))
        if src.endswith('.svg') and not re.fullmatch(r'[a-z0-9./-]+', src):
            faults.append('%s: icon name has characters that are not [a-z0-9-] — %s'
                          % (rel, src))
    if 'var idx=[' in html:
        faults.append('%s: carries a var idx array — search-index.json is the only source'
                      % rel)
    if os.path.basename(path) == 'index.html':
        size = os.path.getsize(path)
        if size > 100_000:
            warnings.append('index.html is %d KB — the home page should stay under 100 KB'
                            % (size // 1024))
        for m in re.finditer(r'<div class="sec-h">.*?(?=<div class="sec-h">|</main>|$)', html, re.S):
            seg = m.group(0)
            n = len(re.findall(r'<article\b', seg))
            if n > 9:
                warnings.append('index.html: a home section holds %d cards — the home page is '
                                'a shop window, not an index' % n)
    for m in re.finditer(r'<div class="grid3">', html):
        end = div_close(html, m.start())
        if end < 0:
            continue
        n = len(re.findall(r'<article\b', html[m.end():end]))
        if n < 2:
            faults.append('%s: a grid3 row holds %d card(s)' % (rel, n))
        elif n > 12:
            warnings.append('%s: one grid holds %d cards — split it' % (rel, n))
    for m in CARD.finditer(html):
        body = m.group(1)
        h3 = re.search(r'<h3[^>]*>(.*?)</h3>', body, re.S)
        links = re.findall(r'<a\s[^>]*href="[^"]+"', h3.group(1) if h3 else '')
        title_m = re.search(r'<h3[^>]*>(.*?)</h3>', body, re.S)
        title = re.sub('<[^>]+>', ' ', title_m.group(1)).strip() if title_m else ''
        title = re.sub(r'\s+', ' ', title)
        src_m = re.search(r'<img[^>]+src="(img/[^"]+)"', body)
        if src_m:
            src = src_m.group(1)
            # guide cards are meant to share one drawing per category; only a product
            # photo has to be unique to its card
            if src in seen and seen[src] != title and not src.startswith('img/guide/') \
                    and not src.startswith('img/factory/'):
                faults.append('%s: one photo on two cards — %s / %s'
                              % (rel, seen[src][:40], title[:40]))
            seen.setdefault(src, title)
        if len(links) > 1:
            faults.append('%s: card holds %d links — %s' % (rel, len(links), title[:60]))
        imgs = re.findall(r'<img[^>]*src="(img/[^"]+)"', body)
        if not imgs:
            # only a card that points at a comparison or a guide page is expected to
            # carry a photo; feature cards on the home page are text by design
            hub = ('/' not in rel) and (rel.startswith('cat-') or rel in HUB)
            links_page = re.search(r'href="(?:c|p)\d+\.html"', body) is not None
            if hub and links_page:
                faults.append('%s: card has no image — %s' % (rel, title[:60]))
            continue
        factory = all(i.startswith('img/factory/') for i in imgs)
        if len(imgs) > 1 and not factory:
            faults.append('%s: card holds %d images — %s' % (rel, len(imgs), title[:60]))
        elif factory and len(imgs) > 4:
            faults.append('%s: card holds %d factory images — %s' % (rel, len(imgs), title[:60]))
        missing_factory = [i for i in imgs if i.startswith('img/factory/')
                           and not os.path.exists(os.path.join(ROOT, i))]
        if missing_factory:
            faults.append('%s: factory image missing on disk: %s'
                          % (rel, ', '.join(missing_factory[:3])))
            continue
        src = imgs[0]
        if not os.path.exists(os.path.join(ROOT, src)):
            faults.append('%s: image missing on disk: %s' % (rel, src))
            continue
        dm = re.search(r'<span class="mdate"[^>]*>آخر تحديث (\d{1,2})\s+(\S+)\s+(\d{4})</span>', body)
        if dm:
            MONTHS = {'يناير':1,'فبراير':2,'مارس':3,'أبريل':4,'مايو':5,'يونيو':6,
                      'يوليو':7,'أغسطس':8,'سبتمبر':9,'أكتوبر':10,'نوفمبر':11,'ديسمبر':12}
            if dm.group(2) in MONTHS:
                import datetime
                d = datetime.date(int(dm.group(3)), MONTHS[dm.group(2)], int(dm.group(1)))
                # A price moves under the reader's feet, so a card that shows one has to
                # be re-read inside a week. A guide with no price on it changes when its
                # content changes, not when the calendar does: 30 days, and the review is
                # about the guide still pointing at a product that exists.
                # main, 27 Dec: the fault is a card **showing** a price it has not re-read,
                # not a card that links to a priced page. A stale card loses its number
                # (build/hold-stale-card-prices.py) and the page publishes without it; the
                # card that still prints an old number is the one that misleads.
                own = [m for m in PRICE.finditer(body)
                       if not re.search(r'(?:فرق|الفرق)\s*$', body[max(0, m.start() - 12):m.start()])]
                limit = 7 if own else 30

                if (datetime.date.today() - d).days > limit:
                    kind = 'still shows a price' if own else 'card date'
                    faults.append('%s: stale %s %s (older than %d days) — %s'
                                  % (rel, kind, d.isoformat(), limit, title[:50]))
        if pale_image(os.path.join(ROOT, src)):
            warnings.append('%s: pale photo (mean>225, contrast<60) — reads washed out on cream — %s'
                            % (rel, title[:50]))
        if flat_image(os.path.join(ROOT, src)):
            faults.append('%s: photo reads as a blank white box (no contrast) — %s'
                          % (rel, title[:60]))
        # model check: every number of two or more digits in the file name has to appear
        # in the card title. A warning, not a failure: many files still carry category
        # names instead of models, and the rename pass has to happen first.
        # Only a real model token counts: letters followed by digits (A17, HD2510, C64).
        # A bare number in a file name is a capacity or a power (128 GB, 12000 BTU, 332 L),
        # not a claim about which model the photo shows.
        tokens = [t for t in re.findall(r'[A-Za-z]{2,6}[-_ ]?\d{2,}[A-Za-z0-9-]*',
                                        os.path.basename(src))]
        if not tokens:
            eyeball += 1
            continue
        flat = re.sub(r'[-_ ]', '', title).lower()
        missing = [t for t in tokens if re.sub(r'[-_ ]', '', t).lower() not in flat]
        if missing:
            warnings.append('%s: image name says %s, title does not — %s'
                            % (rel, ','.join(missing), title[:60]))
    return faults, eyeball, warnings


def main():
    report = '--report' in sys.argv
    all_faults, all_warn, eyeball, n = [], [], 0, 0
    for p in pages():
        f, e, w = check(p)
        all_faults += f
        all_warn += w
        eyeball += e
        n += 1
    for f in all_faults:
        print(f)
    if report:
        for w in all_warn:
            print('warn ' + w)
    print('\n%d pages checked · %d faults · %d name/title warnings · %d cards with a photo no name can vouch for'
          % (n, len(all_faults), len(all_warn), eyeball))
    if report and eyeball:
        print('(cards with a model-free image name still need a human look)')
    return 1 if all_faults else 0


if __name__ == '__main__':
    sys.exit(main())
