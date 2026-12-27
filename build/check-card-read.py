#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""كارت في صفحة مقارنة: سعره ولينكه وتاريخه لازم يتكلموا عن نفس الحاجة.

ثلاث حالات حصلت فعلاً (main, 27 Dec):
 ١) سعر من متجر ولينك لمتجر تاني — القارئ بيشوف رقم من حاجة ويدفع في حاجة تانية.
 ٢) سعر بلا تاريخ قراية — رقم مجهول المصدر.
 ٣) كارت بياخد سعر بلوك الصفحة — سعر واحد لصفحة فيها تلات موديلات.
وحالة رابعة بتتطبع كملاحظة مش خطأ: رمز الموديل مش في لينك المتجر (متاجر كتير بتحط كود داخلي).

    python3 build/check-card-read.py
"""
import glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DAY = re.compile(r'\d{1,2}\s+(?:يناير|فبراير|مارس|أبريل|مايو|يونيو|يوليو|أغسطس|سبتمبر|أكتوبر|نوفمبر|ديسمبر)\s+\d{4}')
HOSTS = {'2b': '2b.com.eg', 'btech': 'btech.com', 'fresh': 'fresh.com.eg', 'raneen': 'raneen.com',
         'samsung': 'samsung.com', 'jumia': 'jumia.com.eg', 'amazon': 'amazon.eg'}


def tokens(model):
    return [t.strip('.-/') for t in re.findall(r'[A-Za-z][A-Za-z0-9\-\./]*[A-Za-z0-9]|[A-Za-z]{2,}', model)
            if len(t.strip('.-/')) >= 2]


def slug(url):
    return re.sub(r'[^a-z0-9]', '', url.lower())


def main():
    faults = checked = 0
    for path in sorted(glob.glob(os.path.join(ROOT, 'c*.html'))):
        rel = os.path.basename(path)
        t = open(path, encoding='utf-8').read()
        page_price = re.search(r'<p class="pnum"[^>]*>\s*([\d,]{3,})', t)
        for m in re.finditer(r'<section class="model">(.*?)</section>', t, re.S):
            block = m.group(1)
            h = re.search(r'<h3>(.*?)</h3>', block, re.S)
            name = re.sub(r'<[^>]+>', '', h.group(1)).strip() if h else '?'
            pl = re.search(r'<div class="priceline">(.*?)</div>', block, re.S)
            if not pl:
                continue
            body = pl.group(1)
            if not re.search(r'<b>\s*[\d,]{3,}\s*ج\.م', body):
                continue
            checked += 1
            href = re.search(r'href="(https?://[^"]+)"', body)
            stamp = re.search(r'<span class="stamp">(.*?)</span>', body, re.S)
            stamp_text = re.sub(r'<[^>]+>', '', stamp.group(1)) if stamp else ''
            if not DAY.search(stamp_text):
                faults += 1
                print('  %s / %s: a price with no read date' % (rel, name[:34]))
            if href and stamp_text:
                said = re.search(r'على\s+([A-Za-z0-9\.]+)', stamp_text)
                if said:
                    key = re.sub(r'[^a-z]', '', said.group(1).lower())
                    host = HOSTS.get(key, key)
                    if host not in href.group(1):
                        faults += 1
                        print('  %s / %s: the stamp says %s and the link goes to %s'
                              % (rel, name[:34], said.group(1), href.group(1)[:40]))
            if href:
                toks = tokens(name)
                if toks and not any(re.sub(r'[^a-z0-9]', '', tk.lower()) in slug(href.group(1)) for tk in toks):
                    print('  note %s / %s: the model code is not in the link — check it by hand'
                          % (rel, name[:34]))
            if page_price:
                faults += 1
                print('  %s / %s: the card sits on a page that also carries one page-level price'
                      % (rel, name[:34]))
    print('card reads: %d card(s) with a price checked · %d fault(s)' % (checked, faults))
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
