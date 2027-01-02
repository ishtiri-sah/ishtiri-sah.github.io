#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Put a tagged Amazon Egypt link under every product page that has none.

A price page is the highest-intent page on the site: someone reading "سعر غسالة WW5000T"
is about to buy that machine. Until now those pages sent the reader to the store the price
was read from and earned nothing, while the comparison pages carried the affiliate links.

The link is a search for the model when we have no verified ASIN, and a direct product link
when build/fix-amazon-blocks.py knows the ASIN. Both carry tag=ishtirisah-21, rel="sponsored
nofollow noopener", and the disclosure sentence, so the reader always knows it is an ad.

The block goes at the end of the article, never beside the price: a price printed above an
affiliate link reads as the price of that link.

    python3 build/add-amazon-all.py [--apply]
"""
import glob
import os
import re
import sys
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
TAG = 'ishtirisah-21'
START = '<!-- amz:start -->'
END = '<!-- amz:end -->'
# page -> ASIN, only where the product page names the exact model the ASIN's own title names
DIRECT = {
    'prices/routers/tp-link-archer-ax10-2b.html': 'B07YP3T5H7',   # TP-Link Archer AX10 AX1500
    'prices/monitors/lenovo-legion-27-10-2b.html': 'B0FHKXPWKS',  # Lenovo Legion 27-10 68C5G4EU
    # 21 Dec: one unique ASIN each, title matched on model + capacity + colour, no variant word
    # 21 Dec: B0DJBBVXN5 reverted — that ASIN is an Infinix Hot 50i listing, not the GT50 Pro
    'prices/mobiles/raneen-16-8-134.html': 'B0DGJ8YZDF',          # Apple iPhone 16 128GB Pink
    # 21 Dec batch 2: colour stated on both sides (black) and capacity matches
    'prices/mobiles/raneen-apple-iphone-17-512gb-black-official-warranty-4.html': 'B0FQG2KN3W',  # Apple iPhone 17 512GB Black
    # 21 Dec batch 3: page names no colour, listing does -> convert and say which colour
    'prices/mobiles/honor-choice-t10-2b.html': 'B0HJD3BRDF',      # HONOR CHOICE T10 4+64, black
    'prices/mobiles/infinix-note-60-2b.html': 'B0GXV772PG',       # Infinix NOTE 60 8+256, rose gold
    'prices/mobiles/oppo-a7-pro-5g-8-2b.html': 'B0HRB29VQV',      # OPPO A7 Pro 5G 8+256, shine titanium
    # 21 Dec batch 4: iPhone pages with no colour of their own -> listing colour named in the block
    'prices/mobiles/apple-iphone-16-128-2b.html': 'B0DGJ8YZDF',   # Apple iPhone 16 128GB, pink
    'prices/mobiles/apple-iphone-17-256-2b.html': 'B0FQFKG4Y1',   # Apple iPhone 17 256GB, sage
    # 21 Dec batch 5: colour named on both sides and matches (purple)
    'prices/mobiles/raneen-el1143262ppr-2.html': 'B0GD8XP3WX',     # OPPO A6x 4G 128GB 4GB, plum purple
    # 21 Dec batch 6: colour and RAM named on both sides and match
    'prices/mobiles/raneen-redmi-15c-smart-phone-8gb-ram-256gb-4g-lte-moonlight-blue-2.html': 'B0FMKBJR73',  # Redmi 15C 8/256 blue
    # page and listing both name no colour
    'prices/mobiles/honor-x7e-128-2b.html': 'B0H7HQTBYF',         # HONOR X7e 6+128
    'prices/mobiles/honor-x7e-256-2b.html': 'B0H7HXP3GJ',         # HONOR X7e 6+256
}
# page -> the colour the Amazon listing itself names, in Arabic, for a page that names no
# colour of its own. The reader is told which colour the Amazon link opens on.
COLOUR = {
    'prices/mobiles/honor-choice-t10-2b.html': 'الأسود',
    'prices/mobiles/infinix-note-60-2b.html': 'روز جولد',
    'prices/mobiles/oppo-a7-pro-5g-8-2b.html': 'تيتانيوم لامع',
    'prices/mobiles/apple-iphone-16-128-2b.html': 'البينك',
    'prices/mobiles/apple-iphone-17-256-2b.html': 'الساج',
}
# A product link on a shop we already track (the one the price was read from) means the reader
# can buy the exact model right here: an Amazon search block adds nothing and, on a page that
# sells, a search link dressed as a product link is a false claim. So the block is skipped.
STORE_LINK = re.compile(r'href="[^"]*(?:2b\.com\.eg|raneen\.com|btech\.com|samsung\.com|'
                        r'lg\.com|xiaomi\.com|hp\.com|lenovo\.com|anker\.com|toshiba)[^"]*"')
LEAD = ('<p class="amz-lead">مش بنبيع الجهاز ده. اللينك بيوديك على أمازون، '
        'وبناخد عمولة لو اشتريت منه.</p>')
DISC = ('<p><span class="aff-disc">لو اشتريت من لينك أمازون على الصفحة دي بناخد عمولة، '
        'والسعر وتوفره على أمازون نفسه.</span></p>')


def is_stub(t):
    return 'http-equiv="refresh"' in t or 'location.replace(' in t


def query_of(t):
    """The model as the page itself names it, minus the price scaffolding."""
    h1 = re.search(r'<h1[^>]*>(.*?)</h1>', t, re.S)
    if not h1:
        return None
    name = re.sub('<[^>]+>', ' ', h1.group(1))
    name = re.sub(r'\s+', ' ', name).strip()
    name = re.sub(r'^سعر\s+', '', name)
    name = re.sub(r'\s+في مصر$', '', name)
    name = re.sub(r'\s*\|.*$', '', name)
    # a search box treats punctuation as noise: keep words and model codes only
    name = re.sub(r'[،,.\u060c/\\()\[\]«»"\'!؟?;:—–-]+', ' ', name)
    name = re.sub(r'\s+', ' ', name).strip()
    return name or None


def block(q, asin=None, colour=None):
    if asin:
        # main, 25 Dec: methodology says every Amazon link is a search link with no price.
        # The verified ASIN still drives the search, so the click lands on the same model.
        href = 'https://www.amazon.eg/s?k=%s&tag=%s' % (asin, TAG)
    else:
        href = 'https://www.amazon.eg/s?k=%s&tag=%s' % (urllib.parse.quote_plus(q), TAG)
    note = ('<p class="amz-colour">اللينك بيفتح على اللون %s.</p>' % colour) if colour else ''
    return (START + '<div class="amz"><div class="amz-h">متاح على أمازون مصر</div>' + note + LEAD + DISC +
            '<a href="%s" target="_blank" rel="sponsored nofollow noopener">%s</a></div>'
            # main, 2 Jan: every link here is a `s?k=` search, ASIN or not, so it may never say
            # «شوف الموديل ده» — that claims the click lands on the product page.
            % (href, 'شوف أسعار وبدائل على أمازون مصر') + END)


def place(t, b):
    """Inside the article column, as its last block: above the site footer, never below it.

    A product page closes its content with </div></div> (the page grid and its wrap) and then
    the footer. Dropping the block just before the footer leaves it outside that column, where
    it reads as a banner stuck under the page instead of the last thing the article says.
    """
    if '</article>' in t:
        return t.replace('</article>', b + '\n</article>', 1)
    f = t.find('<footer')
    if f > 0:
        close = t.rfind('</div></div>', 0, f)
        if close > 0:
            return t[:close] + b + '\n' + t[close:]
        return t[:f] + b + '\n' + t[f:]
    return t.replace('</body>', b + '\n</body>', 1)


def tidy(t):
    t = re.sub(r'\n*' + re.escape(START), '\n' + START, t)
    return re.sub(re.escape(END) + r'\n+', END, t)


def main():
    added = []
    removed = []
    skipped = []
    for p in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
        rel = os.path.relpath(p, ROOT).replace(os.sep, '/')
        if rel.endswith('index.html'):
            continue
        t = open(p, encoding='utf-8').read()
        if is_stub(t):
            continue
        # main, 2 Jan: an Amazon link may not sit beside a price of ours (check-amazon-price-pages).
        # This pass kept adding a block to pages that already show a price, so every run turned
        # one baseline fault into seventeen.
        if re.search(r'class="pnum"', t):
            # main, 2 Jan: no Amazon block on a page that shows a price of ours, no exceptions.
            # This pass kept adding one to priced pages, so a single baseline fault became 17.
            # On a priced page the block is removed, not kept.
            m = re.search(re.escape(START) + '.*?' + re.escape(END), t, re.S)
            if m:
                t = tidy(t[:m.start()] + t[m.end():])
                if APPLY:
                    open(p, 'w', encoding='utf-8').write(t)
                removed.append(rel)
            skipped.append(rel)
            continue
        if STORE_LINK.search(t):
            skipped.append(rel)
            continue
        if 'amazon.eg' in t:
            m = re.search(re.escape(START) + '.*?' + re.escape(END), t, re.S)
            if m:
                t = tidy(place(t[:m.start()] + t[m.end():], block(query_of(t), DIRECT.get(rel), COLOUR.get(rel))))
                if APPLY:
                    open(p, 'w', encoding='utf-8').write(t)
                added.append(rel)
            continue
        q = query_of(t)
        if not q:
            skipped.append(rel)
            continue
        b = block(q, DIRECT.get(rel), COLOUR.get(rel))
        t = place(t, b)
        if APPLY:
            open(p, 'w', encoding='utf-8').write(t)
        added.append(rel)
    for s in skipped[:10]:
        print('  skipped (real store product link, or no model name): ' + s)
    print('amazon blocks removed from priced pages: %d' % len(removed))
    print('amazon on product pages: %d %s · %d pages skipped because they already link a shop '
          'we track' % (len(added), 'added' if APPLY else '[dry]', len(skipped)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
