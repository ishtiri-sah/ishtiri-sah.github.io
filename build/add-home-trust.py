#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""جسم قسم «إزاي بنكتب الصفحات دي» في الرئيسية (16 ديسمبر 2026).

القسم كان عنوان بس من غير أي نص تحته، واللينكات الوحيدة لصفحات المنهجية
والتصحيحات والحقوق والخصوصية وخريطة الموقع كانت في الفوتر على كل الصفحات.
البلوك ده بيديهم لينك في المتن من الرئيسية، وبيكتب القاعدة اللي الموقع مبني
عليها (السعر + تاريخ قراءته).

idempotent: العلامة موجودة؟ ما بيتكررش.
"""
import os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = os.path.join(ROOT, 'index.html')
START = '<!-- home-trust:start -->'
END = '<!-- home-trust:end -->'

BLOCK = START + '''
<div class="wrap"><p class="sub">كل سعر على الموقع ده مقروء من صفحة المتجر نفسه، والتاريخ والساعة مكتوبين جنبه. الأسعار بتتغيّر من غير ما حد ياخد باله، فبنراجعها كل شهر، ولو لقينا رقم اتغيّر بنصلّحه ونكتب التصحيح في <a href="corrections.html">صفحة التصحيحات</a>. الطريقة كاملة في <a href="methodology.html">المنهجية</a>، وحقوق الصور في <a href="credits.html">حقوق الصور</a>، وبياناتك في <a href="privacy.html">سياسة الخصوصية</a>. وكل صفحات الموقع، مرتبة، في <a href="sitemap.html">خريطة الموقع</a>. ولو بتدور على ماركة معيّنة، كل ماركة عندنا ليها صفحة بموديلاتها وأسعارها: <a href="prices/brands/">صفحات الماركات</a>.</p></div>
''' + END


def main():
    html = open(PAGE, encoding='utf-8').read()
    if START in html:
        html = re.sub(re.escape(START) + '.*?' + re.escape(END), BLOCK.strip(), html, flags=re.S)
        action = 'replaced'
    else:
        anchor = '<div class="sec-h" id="howwe">'
        i = html.find(anchor)
        if i < 0:
            sys.exit('FAIL: howwe section not found in index.html')
        j = html.find('</div>', i) + len('</div>')
        html = html[:j] + '\n' + BLOCK.strip() + html[j:]
        action = 'inserted'
    open(PAGE, 'w', encoding='utf-8').write(html)
    print(f'home trust block {action}: {len(html)} bytes')


if __name__ == '__main__':
    main()
