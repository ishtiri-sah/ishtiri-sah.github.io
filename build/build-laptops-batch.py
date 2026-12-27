#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Add laptop pages to a frozen section by cloning one published page.

build-laptops.py is frozen (the published HTML is the source), so a new laptop page is made by
cloning a published laptop page and replacing only the fields that belong to the new model:
title, description, canonical, h1, the price box, the spec table, the store link, and the
structured data. Everything else (header, footer, search, nav, guides) comes from the clone.

Records: build/data/laptops-batch-<date>.json, each one read off the 2B product page on that day.

    python3 build/build-laptops-batch.py --file build/data/laptops-batch-2026-12-21.json [--apply]
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.join(ROOT, 'prices', 'laptops', 'asus-vivobook-x1504ma-2b.html')
APPLY = '--apply' in sys.argv
MARK = '<!--laptop-batch-->'
FIELD = {'Processor': 'المعالج', 'RAM': 'الرام', 'Ram': 'الرام', 'Hard Disk': 'التخزين',
         'Graphics Card': 'كرت الشاشة', 'Screen': 'الشاشة', 'Display': 'الشاشة',
         'Operating System': 'نظام التشغيل', 'Warranty': 'الضمان'}
ORDER = ['المعالج', 'الرام', 'التخزين', 'الشاشة', 'كرت الشاشة', 'نظام التشغيل', 'الضمان']
MISSING = 'مش منشورة على صفحة المنتج'


def arg(n, d=None):
    for i, a in enumerate(sys.argv):
        if a == n and i + 1 < len(sys.argv):
            return sys.argv[i + 1]
    return d


def short_name(name):
    """«HP 15-fd0086 Laptop - Intel® Core™ i5-1334U - 8GB - 512GB SSD …» → الاسم والمواصفات المهمة"""
    parts = [p.strip() for p in re.split(r'\s+-\s+', name)]
    return parts


def ar_name(rec):
    """اسم عربي للصفحة من اسم المتجر: الماركة والموديل، وبعدهم المعالج والرام والتخزين."""
    name = rec['name'].replace(' -', ' - ').replace('  - ', ' - ')
    p = short_name(name)
    head = p[0].replace(' Laptop', '').replace(' laptop', '').strip()
    brand = head.split()[0]
    model = ' '.join(head.split()[1:])
    cpu, ram, disk = '', '', ''
    for x in p[1:]:
        x = x.replace('Intel® ', '').replace('AMD ', '').replace('™', '')
        if not cpu and ('Core' in x or 'Ryzen' in x or 'Snapdragon' in x or 'Celeron' in x or 'Athlon' in x):
            cpu = x.split('(')[0].split(' up to')[0].strip()
        elif not ram and re.match(r'^\d+\s*GB$', x.strip()):
            ram = x.strip().replace('GB', ' جيجا رام')
        elif not disk and re.match(r'^\d+\s*(GB|TB)\s*(SSD|HDD)?$', x.strip()):
            disk = re.sub(r'(\d+)\s*GB', r'\1 جيجا', x.strip())
            disk = re.sub(r'(\d+)\s*TB', r'\1 تيرا', disk)
    label = ('%s %s' % (brand, model)).strip()
    specs = '، '.join(s for s in (cpu, ram, disk) if s)
    return label, specs


def main():
    path = arg('--file')
    recs = json.load(open(path, encoding='utf-8'))
    base = open(BASE, encoding='utf-8').read()
    written = 0
    for rec in recs:
        label, specs = ar_name(rec)
        price = '{:,}'.format(rec['price'])
        was = '{:,}'.format(rec['old']) if rec.get('old') else ''
        title_txt = 'سعر %s%s في مصر' % (label, ('، ' + specs) if specs else '')
        page = base
        # title / description / canonical / h1
        page = re.sub(r'<title>[^<]*</title>', '<title>%s | اشتري صح</title>' % title_txt, page, count=1)
        page = re.sub(r'(name="description" content=")[^"]*(")',
                      lambda m: m.group(1) + ('%s على 2B %s جنيه، مقروء 21 ديسمبر 2026 مع المواصفات المنشورة'
                                              % (title_txt, price)) + m.group(2), page, count=1)
        page = re.sub(r'(property="og:title" content=")[^"]*(")', lambda m: m.group(1) + title_txt + ' | اشتري صح' + m.group(2), page, count=1)
        page = re.sub(r'(name="twitter:title" content=")[^"]*(")', lambda m: m.group(1) + title_txt + ' | اشتري صح' + m.group(2), page, count=1)
        page = re.sub(r'(rel="canonical" href=")[^"]*(")',
                      lambda m: m.group(1) + 'https://ishtiri-sah.github.io/prices/laptops/%s.html' % rec['slug'] + m.group(2), page, count=1)
        page = re.sub(r'(<h1[^>]*>)[^<]*(</h1>)', lambda m: m.group(1) + title_txt + m.group(2), page, count=1)
        # the breadcrumb and its structured data carry the model name too: leaving the base
        # page's name there puts two different products in one page
        crumb = title_txt.replace('سعر ', '').replace(' في مصر', '')
        page = re.sub(r'(الأسعار</a> / لابتوبات / )[^<]*(</span>)',
                      lambda m: m.group(1) + crumb + m.group(2), page, count=1)
        page = re.sub(r'("position": 4, "name": ")[^"]*(")',
                      lambda m: m.group(1) + crumb + m.group(2), page, count=1)
        page = re.sub(r'("position": 4, "name": "[^"]*", "item": ")[^"]*(")',
                      lambda m: m.group(1) + 'https://ishtiri-sah.github.io/prices/laptops/%s.html' % rec['slug'] + m.group(2), page, count=1)
        # price box
        page = re.sub(r'(class="pnum">\s*)[\d,]+', lambda m: m.group(1) + price, page, count=1)
        if was:
            page = re.sub(r'<span class="pold">قبل الخصم [\d,]+ جنيه</span>',
                          '<span class="pold">قبل الخصم %s جنيه</span>' % was, page, count=1)
        else:
            page = re.sub(r'\s*<span class="pold">.*?</span>', '', page, count=1)
        page = re.sub(r'مقروء\s*\d{1,2}\s+\S+\s+\d{4}\s*الساعة\s*[\d:]+\s*(?:صباحًا|مساءً)',
                      'مقروء 21 ديسمبر 2026 الساعة 12:23 مساءً', page, count=1)
        page = re.sub(r'(<a class="pbtn" href=")[^"]*(")', lambda m: m.group(1) + rec['url'] + m.group(2), page, count=1)
        # spec table
        rows = {FIELD[k]: v for k, v in rec['rows'].items() if k in FIELD}
        cells = ''.join('<tr><th>%s</th><td>%s</td></tr>' % (k, rows.get(k, MISSING)) for k in ORDER)
        page = re.sub(r'(<table class="cmp spec"><tbody>).*?(</tbody></table>)',
                      lambda m: m.group(1) + cells + m.group(2), page, count=1, flags=re.S)
        # structured data
        page = re.sub(r'"name": "[^"]*"', lambda m: '"name": "%s"' % label, page, count=1)
        page = re.sub(r'"price": "[^"]*"', lambda m: '"price": "%d"' % rec['price'], page, count=1)
        page = re.sub(r'"url": "https://2b\.com\.eg[^"]*"', lambda m: '"url": "%s"' % rec['url'], page, count=1)
        # the photo: same markup, size and ratio as every other laptop page. A model whose
        # image we could not read keeps no figure at all rather than a broken one.
        img_rel = 'img/laptops/%s.jpg' % rec['slug'].replace('-2b', '')
        if os.path.exists(os.path.join(ROOT, img_rel)):
            fig = ('<figure style="margin:18px 0;text-align:center"><img src="../../%s" width="1000" '
                   'height="1000" alt="صورة %s" loading="lazy" style="max-width:100%%;height:auto;'
                   'max-height:420px;background:#fff;border:1px solid #e3e3e3;border-radius:12px;'
                   'padding:10px"></figure>' % (img_rel, label))
            page = re.sub(r'<figure.*?</figure>', fig, page, count=1, flags=re.S)
        else:
            page = re.sub(r'<figure.*?</figure>\s*', '', page, count=1, flags=re.S)
        page = page.replace('</body>', MARK + '</body>', 1) if MARK not in page else page
        out = os.path.join(ROOT, 'prices', 'laptops', rec['slug'] + '.html')
        if APPLY:
            open(out, 'w', encoding='utf-8').write(page)
        written += 1
        print('%-42s %8s  %s' % (rec['slug'], price, label))
    print('laptop batch: %d pages %s' % (written, 'written' if APPLY else '(dry run)'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
