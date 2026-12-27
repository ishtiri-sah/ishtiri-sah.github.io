#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""الكارت اللي عدّى ٧ أيام بيفقد السعر، والصفحة بتنشر.

main, 27 Dec: «السعر القديم مش سعر». البوابة كانت بتفشّل الموقع كله عشان ٩٦ كارت تاريخهم
قديم. بقى القرار: الكارت القديم **يشيل رقمه** (يختفي، ما يفضلش قديم)، والباقي في نفس
الصفحة ينشر بأسعاره. والبوابة تفشل بس لو كارت قديم **لسه بيعرض سعر**.

    python3 build/hold-stale-card-prices.py            # dry-run
    python3 build/hold-stale-card-prices.py --apply
"""
import datetime, glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CARD = re.compile(r'<article class="(?:card|mcard)"[^>]*>.*?</article>', re.S)
MONTHS = {'يناير':1,'فبراير':2,'مارس':3,'أبريل':4,'مايو':5,'يونيو':6,
          'يوليو':7,'أغسطس':8,'سبتمبر':9,'أكتوبر':10,'نوفمبر':11,'ديسمبر':12}
MDATE = re.compile(r'<span class="mdate"[^>]*>آخر تحديث (\d{1,2})\s+(\S+)\s+(\d{4})</span>')
PRICE = re.compile(r'\s*(?:بـ[\d٠-٩][\d,٠-٩.]{2,}(?:\s*(?:جنيه|ج\.م))?|[\d٠-٩][\d,٠-٩]*,[٠-٩\d]{3}(?:\s*(?:جنيه|ج\.م))?|[\d٠-٩][\d٠-٩.]{2,}\s*(?:جنيه|ج\.م))')
PRICE_TAIL = re.compile(r'\s*،?\s*و?أسعار\s+[^<:]{0,20}:\s*[\d٠-٩][^<]*?جنيه\.')
TIER = re.compile(r'<div class="tier">الأسعار:[^<]*</div>')
HOLD = '<div class="tier">الأسعار: هنقرأها من المتجر من جديد قبل ما نكتبها.</div>'


def stale(body, today):
    m = MDATE.search(body)
    if not m or m.group(2) not in MONTHS:
        return False
    d = datetime.date(int(m.group(3)), MONTHS[m.group(2)], int(m.group(1)))
    return (today - d).days > 7


def fix(body):
    body = PRICE_TAIL.sub('.', body)
    body = TIER.sub(HOLD, body)
    # comps.html states the price inside a sentence («مقارنة تلات ديب فريزر بأسعار B.TECH
    # يوم 16 ديسمبر: يونيون اير 205 لتر بـ17,769 جنيه، …»). The number goes, the sentence
    # stays: the card still says what it compares and when it was read.
    body = PRICE.sub('', body)
    body = re.sub(r'\s*،\s*(?=،|\.|</p>)', '', body)
    body = re.sub(r'\s{2,}', ' ', body)
    return body


def main():
    apply = '--apply' in sys.argv
    today = datetime.date.today()
    held = 0
    for path in sorted(glob.glob(os.path.join(ROOT, '*.html'))):
        t = open(path, encoding='utf-8').read()
        o = t

        def one(m):
            nonlocal held
            body = m.group(0)
            if not stale(body, today):
                return body
            new = fix(body)
            if new != body:
                held += 1
            return new
        t = CARD.sub(one, t)
        if t != o and apply:
            open(path, 'w', encoding='utf-8').write(t)
    print('%s: %d stale card(s) lost their price' % ('applied' if apply else 'dry-run', held))


if __name__ == '__main__':
    main()
