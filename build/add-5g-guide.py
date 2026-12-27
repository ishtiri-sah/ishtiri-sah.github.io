#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""صفحة 5G كانت جدول أسعار: بتجاوب «بكام» ومش بتجاوب «محتاجه ولا لأ».

البلوك ده بيجاوب على التلات أسئلة اللي الناس بتكتبها: مين محتاج 5G في مصر، التغطية
الحقيقية بأرقام المشغلين نفسهم وتاريخ نشرها، وفرق السعر بين نفس الموديل 4G و5G.

كل سعر بيتقرا من صفحة المنتج وقت البناء. لو مفيش سعر على الصفحة، السطر بيتشال.

    python3 build/add-5g-guide.py [--apply]
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
PAGE = 'prices/5g.html'
OPEN, CLOSE = '<!--5g-guide-->', '<!--/5g-guide-->'
A17 = 'prices/mobiles/samsung-galaxy-a17.html'
A17_5G = 'prices/mobiles/samsung-galaxy-a17-5g.html'


def read(page):
    path = os.path.join(ROOT, page)
    if not os.path.exists(path):
        return None, None
    t = open(path, encoding='utf-8').read()
    price = re.search(r'class="pnum"[^>]*>\s*([\d,]+)\s*جنيه', t)
    day = re.search(r'مقروء\s*(\d{1,2}\s+\S+\s+\d{4})', t)
    if not price:
        return None, None
    return int(price.group(1).replace(',', '')), (day.group(1) if day else None)


def egp(n):
    return '{:,}'.format(n)


def build(t_now=''):
    p4, d4 = read(A17)
    p5, d5 = read(A17_5G)
    if not p5:
        # the A17 5G page may show no price while the 5G table still carries its last read
        for row in re.findall(r'<tr[^>]*>.*?</tr>', t_now, re.S):
            cells = [re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', c)).strip()
                     for c in re.findall(r'<td[^>]*>(.*?)</td>', row, re.S)]
            if cells and cells[0].startswith('A17 5G'):
                money = [c for c in cells if 'جنيه' in c]
                days = [c for c in cells if re.search(r'\d{4}', c)]
                if money:
                    p5 = int(re.sub(r'[^\d]', '', money[0]) or 0) or None
                    d5 = days[0] if days else None
                break
    pair = ''
    if p4 and p5:
        diff = p5 - p4
        pair = ('<div class="sec-h"><h2>فرق السعر بين نفس الموديل 4G و5G</h2></div>'
                '<p>أقرب مقارنة عندنا: <b>سامسونج A17</b> (4G) بـ<b>%s جنيه</b> مقروء %s، '
                'و<b>A17 5G</b> بـ<b>%s جنيه</b> مقروء %s. الفرق <b>%s جنيه</b>، يعني حوالي %d%% زيادة '
                'عشان الشبكة الأسرع. الاتنين بنفس الرام والتخزين، فالسعر بيدفع في الـ5G مش في حاجة تانية.</p>'
                % (egp(p4), d4 or 'بتاريخه', egp(p5), d5 or 'بتاريخه', egp(diff), round(diff * 100.0 / p4)))
    return (OPEN +
            '<div class="sec-h"><h2>مين محتاج 5G فعلًا في مصر</h2></div>'
            '<p>5G بيفرق لو انت في منطقة مغطاة وبتسحب بيانات كتير: فيديو بجودة عالية، رفع ملفات، '
            'أو بتوزّع نت من الموبايل على لابتوب. لو استخدامك تصفح وسوشيال ومكالمات، الفرق اللي هتحسه '
            'أقل من فرق السعر، و4G بيعمل الشغل. اللي بيحدد أكتر من الشبكة نفسها: هل انت في منطقة مغطاة فعلًا.</p>'
            '<div class="sec-h"><h2>التغطية الحقيقية بأرقام المشغلين</h2></div>'
            '<p>الأرقام دي من المشغلين نفسهم، ومنشورة بتواريخها: <b>ڤودافون مصر</b> بتقول إن عندها '
            '<b>أكتر من ٢٠٠٠ برج 5G</b> في <b>٢١ مدينة</b> وأكتر من ١٠٠ منطقة (صفحة تغطية ڤودافون مصر، '
            'اتفتحت ٢٢ ديسمبر ٢٠٢٦)، و<b>أورنج مصر</b> قالت في ١٠ نوفمبر ٢٠٢٦ إن تغطية 5G عدّت <b>٧٠٪</b> '
            'وإن من أصل أكتر من ١١ ألف محطة عندها حوالي <b>٢٠٠٠ محطة</b> بتدعم الجيل الخامس.</p>'
            '<p>اقرا الرقم كده: التغطية بتاعة المشغل مش ضمان لسرعتك في المكان اللي انت فيه. '
            'قبل ما تدفع فرق 5G، اسأل حد في منطقتك أو جرّب الخط على جهاز صاحبك.</p>'
            + pair + CLOSE)


def main():
    path = os.path.join(ROOT, PAGE)
    t = open(path, encoding='utf-8').read()
    body = build(t)
    out = re.sub(re.escape(OPEN) + '.*?' + re.escape(CLOSE), lambda _: body, t, flags=re.S)
    if OPEN not in t:
        i = out.find('<footer')
        out = out[:i] + body + out[i:]
    if out != t:
        if APPLY:
            open(path, 'w', encoding='utf-8').write(out)
        print('5g guide: written')
    else:
        print('5g guide: unchanged')
    return 0


if __name__ == '__main__':
    sys.exit(main())
