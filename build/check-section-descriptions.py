#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A section page's description has to describe that section.

Three section pages carried «أسعار 7 سماعة وسبيكر في مصر» in their meta description while being
about vacuum cleaners, irons and microwaves — a cloned template's text, invisible to the reader
but read by every search engine. Arabic morphology makes «المكانس» and «مكانس» different words,
so this does not compare spellings: it maps each section to the nouns that belong to it and
fails when a description names another section's product and not its own.

    python3 build/check-section-descriptions.py
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CATS = {
    'vacuums': r'مكنس|مكانس',
    'irons': r'مكو[اى]ة|مكاوي',
    'microwaves': r'ميكروويف|ميكرويف',
    'audio': r'سماع|سبيكر|سبيكرات',
    'mobiles': r'موبايل|هاتف|تليفون',
    'laptops': r'لابتوب',
    'monitors': r'شاش(ة|ات|تين)',
    'printers': r'طابع|طابعات',
    'routers': r'راوتر',
    'kitchen': r'بوتاجاز|قلاي|مطبخ',
    'air-conditioners': r'تكييف|تكييفات',
    'appliances': r'ثلاج|غسال|تلفزيون',
    'fans': r'مروح',
    'dishwashers': r'غسالة أطباق|غسالات أطباق',
    'blenders': r'خلاط',
    'furniture': r'أثاث|اثاث',
    'watches': r'ساع(ة|ات)',
    'storage': r'تخزين|فلاش|SSD|ميموري',
    'chargers': r'شاحن',
    'dispensers': r'فلتر|منقي',
    'light': r'لمب|إضاءة',
}


def section_of(rel):
    parts = rel.split('/')
    for p in reversed(parts[:-1]):
        if p in CATS:
            return p
    return None


def main():
    faults = []
    checked = 0
    for path in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', 'index.html'), recursive=True)):
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        sec = section_of(rel)
        if not sec:
            continue
        t = open(path, encoding='utf-8', errors='replace').read()
        d = re.search(r'<meta name="description" content="([^"]*)"', t)
        if not d:
            continue
        checked += 1
        desc = d.group(1)
        own = re.search(CATS[sec], desc)
        others = [k for k, pat in CATS.items() if k != sec and re.search(pat, desc)]
        if others and not own:
            faults.append('%s: وصف القسم بيتكلم عن %s («%s»)' % (rel, '، '.join(others), desc[:70]))
    for f in faults:
        print('  ' + f)
    print('section descriptions: %d pages checked · %d faults' % (checked, len(faults)))
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
