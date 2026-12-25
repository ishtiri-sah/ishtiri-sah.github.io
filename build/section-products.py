#!/usr/bin/env python3
"""Every product of a section gets a link from that section's own index page.

Main, 22 Dec: /prices/mobiles/ had 169 product pages and linked 23 of them. The other 146 were
reachable only from /prices/all.html - a single page with 1,275 links - and Google treats that as
weak navigation, so Search Console said "URL is unknown to Google ... No referring sitemaps
detected" for a product page that plainly exists.

This writes a marked block (<!-- all-products:start --> ... end) at the end of the section body
and leaves everything already on the page untouched. It never removes content, so it cannot lose
a band table or an intro the way a rebuild from data could.

    python3 build/section-products.py            report the gap per section
    python3 build/section-products.py --apply    write the block where products are missing
"""
import glob
import html
import importlib.util
import os
import re
import sys


def labels():
    """The Arabic section names, from the one file that already holds them.

    A second copy of this map would drift from build-brands.py the first time a section
    is renamed (25 Dec: the hub printed the folder name «home» on an Arabic page).
    """
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'build-brands.py')
    spec = importlib.util.spec_from_file_location('build_brands', path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.NOUN

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
START = '<!-- all-products:start -->'
END = '<!-- all-products:end -->'
PRICE = re.compile(r'class="pnum"(?![^>]*data-stale)[^>]*>\s*([\d,]+)\s*جنيه')
PLAB = re.compile(r'class="plab">السعر على ([^<]+)<')
H1 = re.compile(r'<h1>([^<]+)</h1>')
PSRC = re.compile(r'class="psrc">([^<]{0,120})')
DATE = re.compile(r'مقروء (\d{1,2}) ([^ ]+) (\d{4})')


def rows_for(section_dir):
    out = []
    for p in sorted(glob.glob(os.path.join(section_dir, '*.html'))):
        base = os.path.basename(p)
        if base == 'index.html' or base.startswith('index-p'):
            continue
        t = open(p, encoding='utf-8').read()
        if 'data-delisted="1"' in t:
            continue
        h1 = H1.search(t)
        pr = PRICE.search(t)
        if not h1:
            m = re.search(r'<title>([^<|]+)', t)
            if not m:
                continue
            name = html.unescape(m.group(1)).strip()
        else:
            name = re.sub(r'^سعر\s+', '', html.unescape(h1.group(1))).strip()
        lab = PLAB.search(t)
        src = lab.group(1).strip() if lab else ''
        src_m = PSRC.search(t)
        date = ''
        if src_m:
            d = DATE.search(src_m.group(1))
            if d:
                date = '%s %s %s' % (d.group(1), d.group(2), d.group(3))
        out.append((base, name, pr.group(1) if pr else '', src, date))
    return out


def block(rows, prefix=''):
    parts = ['<div class="sec-h"><h2>كل منتجات القسم بسعرها</h2></div>',
             '<p>كل صفحة هنا بسعرها المقروء من صفحة المنتج عند المتجر، وجنبه المتجر والتاريخ.</p>',
             '<ul class="allp">']
    for base, name, price, src, date in rows:
        tail = (' — %s جنيه' % price) if price else ''
        if src:
            tail += ' · %s' % src
        if date:
            tail += ' · مقروء %s' % date
        parts.append('<li><a href="%s%s">%s</a>%s</li>' % (prefix, base, html.escape(name), html.escape(tail)))
    parts.append('</ul>')
    return START + '\n' + '\n'.join(parts) + '\n' + END


def main():
    apply = '--apply' in sys.argv
    total_gap = 0
    for idx in sorted(glob.glob(os.path.join(ROOT, 'prices', '*', 'index.html'))):
        section = os.path.dirname(idx)
        rows = rows_for(section)
        if not rows:
            continue
        page = open(idx, encoding='utf-8').read()
        linked = {h for h in re.findall(r'href="([^"]+\.html)"', page)}
        gap = [r for r in rows if r[0] not in linked]
        rel = os.path.relpath(section, ROOT)
        if not gap:
            continue
        total_gap += len(gap)
        print('%s: %d product(s), %d not linked from this page' % (rel, len(rows), len(gap)))
        if not apply:
            continue
        new_block = block(rows)
        if 'location.replace(' in page and '<footer' not in page:
            # a redirect stub cannot host a product list: the section's products go on the hub,
            # which is a real page, instead of being reachable only from all.html
            hub = os.path.join(ROOT, 'prices', 'index.html')
            h = open(hub, encoding='utf-8').read()
            marker = '<!-- hub-products:%s:start -->' % os.path.basename(section)
            endm = '<!-- hub-products:%s:end -->' % os.path.basename(section)
            slug = rel.split('/')[-1]
            label = labels().get(slug, slug)
            sec_block = ('<div class="sec-h"><h2>%s</h2></div>' % label) + block(rows, slug + '/')
            sec_block = sec_block.replace(START, marker).replace(END, endm)
            if marker in h:
                # the heading this pass writes sits above the marker, so it has to be part of
                # the region replaced; matching the marker alone left one more copy per build
                # (31 copies of <h2>home</h2> on prices/index.html, 25 Dec)
                pat = (r'(?:<div class="sec-h"><h2>[^<]*</h2></div>\s*)*'
                       + re.escape(marker) + r'.*?' + re.escape(endm))
                h = re.sub(pat, lambda m: sec_block, h, flags=re.S)
            else:
                h = h.replace('<footer', sec_block + '\n<footer', 1)
            open(hub, 'w', encoding='utf-8').write(h)
            print('  -> written to prices/index.html (the section page is a redirect stub)')
            continue
        if START in page:
            page = re.sub(re.escape(START) + r'.*?' + re.escape(END), new_block, page, flags=re.S)
        else:
            page = page.replace('<footer', new_block + '\n<footer', 1)
        open(idx, 'w', encoding='utf-8').write(page)
    print('products with no link from their own section: %d%s' % (total_gap, '' if apply else ' (dry run)'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
