#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A consumable's life is two numbers, and a comparison needs both before it can be made.

Three failures this gate refuses, each one seen on the site:

  1. a yield with no label — «خرطوشة 360 صفحة» when HP's own sheet says 500 in the box and 975
     for the replacement (c69, 18 Dec);
  2. a permanent generalisation — «واللي في العلبة دايمًا أقل» in the methodology page, which
     states as a rule what only some products do;
  3. a cost comparison with nothing behind it — «تكلفة الورقة أقل من الإنك جيت» on a page that
     lists no inkjet and no replacement cartridge price (c69's intro).

Rules 2 and 3 fire on the paragraph, not the sentence: the claim and the product it is about sit
in different sentences more often than not.

    python3 build/check-consumable-claims.py      # exits 1 on any of the three
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPLACEABLE = re.compile(r'خرطوش|تونر|حبر|كيس مكنسة|فلتر (?:HEPA|مياه|هوا|منقي)|رأس حلاقة|شفرات حلاقة')
YIELD = re.compile(r'(\d[\d,]*)\s*(صفحة|طبعة)')
LABEL = re.compile(r'مرفق|بديل|في العلبة|بييجي ب')
PERMANENT = re.compile(r'(?<!مش )دايم[ااً]')
COST = re.compile(r'تكلفة الورقة|تكلفة الطباعة|تكلفة الحبر|تكلفة الخرطوشة|تكلفة التشغيل')
COMPARE = re.compile(r'أقل|أكتر|أوفر|أرخص|أغلى')
UNCERTAIN = re.compile(r'مش منشور|مش معروف|مش بنقوله|مش مقروء|مش قادرين')


def paragraphs(t):
    # split while the tags are still there: stripping them first left the split patterns
    # matching nothing, so a whole grid of cards arrived as one paragraph
    body = re.sub(r'<(script|style).*?</\1>', '', t, flags=re.S)
    out = []
    for p in re.split(r'\n\s*\n|</p>|</li>|</div>', body):
        p = re.sub(r'<[^>]+>', ' ', p)
        p = re.sub(r'\s+', ' ', p).strip()
        if p:
            out.append(p)
    return out


def main():
    faults = []
    checked = 0
    for path in sorted(glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True)):
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        if rel.startswith(('build/', 'img/')):
            continue
        t = open(path, encoding='utf-8', errors='replace').read()
        checked += 1
        paras = paragraphs(t)
        for p in paras:
            has_consumable = bool(REPLACEABLE.search(p))
            # 1. a yield with no label
            for m in YIELD.finditer(p):
                before = p[max(0, m.start() - 24):m.start()]
                after = p[m.end():m.end() + 14]
                if re.search(r'سرعة\s*[\d\-]*$', before) or re.search(r'في الدقيقة|/دقيقة', after):
                    continue  # speed, not a yield
                if re.search(r'في الشهر|في الأسبوع|الموقع', after + before[-30:]):
                    continue  # how much you print, or how many pages the site has
                around = p[max(0, m.start() - 90):m.end() + 90]
                if has_consumable and not LABEL.search(around):
                    faults.append('%s: رقم استهلاكي من غير «مرفق» ولا «بديل» («%s»)' % (rel, around.strip()[:100]))
            # 2. a permanent generalisation about a consumable
            if has_consumable and PERMANENT.search(p) and not UNCERTAIN.search(p):
                m = PERMANENT.search(p)
                tail = p[m.end():m.end() + 4]
                if '؟' in tail or re.search(r'لأ،|مش دايماً', p[max(0, m.start() - 6):m.start() + 12]):
                    continue  # quoting a myth to answer it is the opposite of claiming it
                faults.append('%s: تعميم دائم («%s»)' % (rel, p[max(0, m.start() - 80):m.end() + 80].strip()[:110]))
            # 3. a cost comparison with nothing behind it
            if COST.search(p) and COMPARE.search(p) and not UNCERTAIN.search(p):
                if not re.search(r'(?:مرفق|بديل)[^.،]{0,40}\d|\d[^.،]{0,25}(?:مرفق|بديل)', p):
                    faults.append('%s: حكم تكلفة من غير الرقمين («%s»)' % (rel, p.strip()[:110]))
    for f in faults:
        print('  ' + f)
    print('consumable claims: %d pages checked · %d faults' % (checked, len(faults)))
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
