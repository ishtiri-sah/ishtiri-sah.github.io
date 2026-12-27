#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Amazon blocks on product cards, rebuilt 17 Dec 2026 to main's two-block rule.

The rule: a price block and an Amazon link never share a block, and the line directly
above an Amazon block carries no price. Every card keeps its price block where it is and
its Amazon block moves to the end of the card, under its own heading and a neutral line.

Repairs:
1. A search link whose query was the literal "?" (s?k=%3F) searches the card's own model.
2. A card that still names the same product gets its direct /dp/ link back with the tag
   and rel="sponsored nofollow". An ASIN is never moved onto a different model's card.

    python3 build/fix-amazon-blocks.py
"""
import glob
import os
import re
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TAG = 'ishtirisah-21'
MARK_A = '<!-- amz:start -->'
MARK_B = '<!-- amz:end -->'

# page -> [(text that must appear in the card's h3, ASIN, product the ASIN really is)]
DIRECT = {
    'c10.html': [('M240', 'B07W5JKVKC', 'لوجيتك M240 Silent'),
                 ('M196', 'B0DB5FS252', 'لوجيتك M196')],
    # 21 Dec: B0F38C9B36 (A56) reads "currently unavailable" on amazon.eg — a search link
    # is honest, a product link to something nobody can buy is not
    'c08.html': [('A17 5G', 'B0FLDJKZ9J', 'سامسونج جالكسي A17 5G')],
    'c07.html': [('A07', 'B0FR8X25RH', 'سامسونج جالكسي A07')],
    # 21 Dec: B08KHVTS1M (Kingston Kyson 128GB) reads "currently unavailable" on amazon.eg
    'c12.html': [('HP8230', 'B00BCQIIMS', 'فيليبس HP8230/00 ThermoProtect Hair Dryer 2100 وات')],
    'c03.html': [('Space One Pro', 'B0CZDHS41T', 'أنكر ساوندكور Space One Pro'),
                 ('Space One', 'B0C6ML9BXD', 'أنكر ساوندكور Space One'),
                 ('Tune 530BT', 'B0FSGN86M9', 'JBL Tune 530BT')],
}

# ASINs read on amazon.eg as "currently unavailable" (21 Dec): a product link to something
# nobody can buy is worse than a search link, so their card goes back to a search.
REVERT = {'B0F38C9B36', 'B08KHVTS1M'}

LEAD = ('<p class="amz-lead">مش بنبيع الجهاز ده. اللينك بيوديك على أمازون، '
        'وبناخد عمولة لو اشتريت منه.</p>')


def cards(text):
    for m in re.finditer(r'<section class="model">', text):
        end = text.find('</section>', m.start())
        if end < 0:
            continue
        yield m.start(), end + len('</section>')


def h3_of(block):
    m = re.search(r'<h3>(.*?)</h3>', block, re.S)
    return re.sub(r'<[^>]+>', '', m.group(1)).strip() if m else ''


def amz_block(asin, label):
    return (MARK_A + '<div class="amz"><div class="amz-h">متاح على أمازون مصر</div>' + LEAD +
            '<a href="https://www.amazon.eg/s?k=%s&tag=%s" target="_blank" '
            'rel="sponsored nofollow noopener">صفحة المنتج على أمازون مصر — %s</a></div>'
            % (asin, TAG, label) + MARK_B)


def search_block(name):
    q = 'https://www.amazon.eg/s?k=' + urllib.parse.quote_plus(name) + '&tag=' + TAG
    return (MARK_A + '<div class="amz"><div class="amz-h">متاح على أمازون مصر</div>' + LEAD +
            '<a href="%s" target="_blank" rel="sponsored nofollow noopener">'
            'شوف الموديل ده على أمازون مصر</a></div>' % q + MARK_B)


def main():
    pages = moved = fixed_q = direct = 0
    for path in sorted(glob.glob(os.path.join(ROOT, '*.html'))):
        rel = os.path.basename(path)
        text = open(path, encoding='utf-8').read()
        if 'amazon.eg' not in text:
            continue
        out, changed = text, False
        for start, end in reversed(list(cards(out))):
            block = out[start:end]
            name = h3_of(block)
            # upgrade an Amazon block that is already in place but still searches
            if MARK_A in block:
                if any(a in block for a in REVERT) and name:
                    block2 = re.sub(re.escape(MARK_A) + '.*?' + re.escape(MARK_B),
                                    search_block(name), block, flags=re.S)
                    if block2 != block:
                        out = out[:start] + block2 + out[end:]
                        direct += 1
                        changed = True
                    continue
                for key, asin, label in sorted(DIRECT.get(rel, []), key=lambda x: -len(x[0])):
                    if key in name and 'amazon.eg/dp/' not in block:
                        block2 = re.sub(re.escape(MARK_A) + '.*?' + re.escape(MARK_B),
                                        amz_block(asin, label), block, flags=re.S)
                        if block2 != block:
                            out = out[:start] + block2 + out[end:]
                            direct += 1
                            changed = True
                        break
                continue
            m = re.search(r'<div class="buy">.*?</div>', block, re.S)
            if not m:
                continue
            buy = m.group(0)
            body = block[:m.start()] + block[m.end():]
            body = body.replace('<section class="model">' + '<section class="model">', '<section class="model">')
            # repair a search link that searched for "?"
            if 's?k=%3F' in buy and name:
                buy = buy.replace('s?k=%3F', 's?k=' + urllib.parse.quote_plus(name))
                fixed_q += 1
            hit = None
            for key, asin, label in sorted(DIRECT.get(rel, []), key=lambda x: -len(x[0])):
                if key in name:
                    hit = (asin, label)
                    break
            if hit:
                tail = amz_block(hit[0], hit[1])
                direct += 1
            else:
                href = re.search(r'href="([^"]+)"', buy)
                href = href.group(1) if href else 'https://www.amazon.eg/?tag=' + TAG
                tail = (MARK_A + '<div class="amz"><div class="amz-h">متاح على أمازون مصر</div>' +
                        LEAD + '<a href="%s" target="_blank" rel="sponsored nofollow noopener">'
                        'شوف الموديل ده على أمازون مصر</a></div>' % href + MARK_B)
            new = body.replace('</section>', tail + '</section>')
            if new != block:
                out = out[:start] + new + out[end:]
                moved += 1
                changed = True
        if changed:
            open(path, 'w', encoding='utf-8').write(out)
            pages += 1
    print('%d pages · %d cards moved to a separate Amazon block · %d direct /dp/ · %d "?" searches repaired'
          % (pages, moved, direct, fixed_q))


if __name__ == '__main__':
    main()
