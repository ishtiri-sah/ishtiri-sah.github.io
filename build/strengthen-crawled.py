#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تقوية الصفحات اللي جوجل زحفها ورفض يفهرسها (12 ديسمبر 2026).

1) prices/index.html : سطر "آخر مراجعة للأسعار" كان ثابت على 8 ديسمبر،
   وباقي أقسام الأسعار اتقرأت 11 و12 ديسمبر. السطر بيتحسب من صفحات المنتجات نفسها.
2) index.html        : بلوك "إزاي بنكتب الصفحات دي" قبل الفوتر.
3) c06.html          : بلوك "إيه اللي مش في الجدول" قبل "اقرا كمان".

كل خطوة idempotent: لو العلامة موجودة ما بتتكررش.
"""
import glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv

CATS = {
    'mobiles': 'الموبايلات',
    'audio': 'السماعات',
    'kitchen': 'أجهزة المطبخ',
    'air-conditioners': 'التكييفات',
    'laptops': 'اللابتوبات',
    'watches': 'الساعات',
    'home': 'الأجهزة المنزلية',
    'furniture': 'الأثاث',
    'appliances': 'الأجهزة المنزلية الصغيرة',
    'storage': 'التخزين',
}
ORDER = ['mobiles', 'audio', 'kitchen', 'air-conditioners', 'laptops', 'watches',
         'home', 'furniture', 'appliances', 'storage']


def read(p):
    return open(p, encoding='utf-8').read()


def write(p, h):
    if APPLY:
        open(p, 'w', encoding='utf-8').write(h)


def latest_read(paths):
    """آخر تاريخ قراءة سعر في مجموعة صفحات (من نمط «مقروء N ديسمبر 2026»)."""
    best = None
    for p in paths:
        ds = [int(d) for d in re.findall(r'مقروء (\d{1,2}) ديسمبر 2026', read(p))]
        if ds:
            m = max(ds)
            if best is None or m > best:
                best = m
    return best


# ---------- 1) prices/index.html ----------
per_cat = {}
for cat in ORDER:
    pages = [p for p in glob.glob(f'{ROOT}/prices/{cat}/*.html')
             if os.path.basename(p) != 'index.html']
    d = latest_read(pages)
    if d:
        per_cat[cat] = (d, len(pages))

if per_cat:
    gmax = max(d for d, _ in per_cat.values())
    total = sum(n for _, n in per_cat.values())
    line = (f'<p class="updline">آخر مراجعة للأسعار: {gmax} ديسمبر 2026 — '
            f'{total} جهاز بسعر وتاريخ، وكل جهاز مكتوب جنبه تاريخ قراءته من صفحة المتجر. '
            f'كل قسم بيتقرأ بتاريخه، والتاريخ اللي تحت كل قسم هو آخر قراءة فيه.</p>')

    p = f'{ROOT}/prices/index.html'
    h = read(p)
    new = re.sub(r'<p class="updline">آخر مراجعة للأسعار:.*?</p>', line, h, count=1, flags=re.S)
    new = re.sub(r'(<div class="meta">بقلم محمود صلاح \| آخر تحديث )\d+( ديسمبر 2026</div>)',
                 rf'\g<1>{gmax}\g<2>', new, count=1)
    if new != h:
        print(f'prices/index.html: updline -> {gmax} ديسمبر ({total} جهاز، {len(per_cat)} أقسام)')
        write(p, new)
    else:
        print('prices/index.html: مفيش تغيير')

# ---------- 2) index.html ----------
HOWWE = '''
<div class="sec-h" id="howwe"><h2>إزاي بنكتب الصفحات دي</h2><a href="methodology.html">المنهجية كاملة</a></div>
<div class="grid3">
<article class="mcard"><span class="lab">المصادر</span><h3>المواصفات من صفحة الشركة</h3><p>كل رقم في جدول مواصفات (شاشة، بطارية، وزن، سعة، ضمان) بنقله من صفحة الشركة المصنّعة أو من صفحة المنتج عند التاجر. اللي مش منشور بنكتب مكانه «مش منشورة»، ومش بنقدّر رقم من عندنا.</p><div class="tier"><a href="methodology.html">إزاي بنتحقق</a></div></article>
<article class="mcard"><span class="lab">العلامات</span><h3>أحسن من إيه بالظبط</h3><p>لما نقول موديل أحسن، ده جوه المقارنة اللي هو فيها وبالمواصفات المنشورة بس، مش تجربة استخدام. الصفحة بتقول الفرق في إيه ومين يناسبه إيه، وتسيب القرار ليك.</p><div class="tier">مقارنة نسبية</div></article>
<article class="mcard"><span class="lab">السعر</span><h3>مفيش سعر من غير تاريخ</h3><p>السعر عندنا بيتكتب مع اليوم اللي اتقرأ فيه من صفحة المتجر، لأن المتجر بيغيّره من غير إشعار. ولو السعر مش مقروء، مفيش رقم في الصفحة. راجع السعر بنفسك يوم الشراء.</p><div class="tier"><a href="prices/">قسم الأسعار</a></div></article>
<article class="mcard"><span class="lab">التصحيحات</span><h3>الغلط بيتصحح ومكتوب</h3><p>لو رقم طلع غلط، بنصححه ونسجّل التصحيح بتاريخه في صفحة التصحيحات، بدل ما الصفحة تتغير من غير ما حد يعرف.</p><div class="tier"><a href="corrections.html">سجل التصحيحات</a></div></article>
</div>
'''
p = f'{ROOT}/index.html'
h = read(p)
if 'id="howwe"' in h:
    print('index.html: البلوك موجود')
elif '<footer class="f">' in h:
    write(p, h.replace('<footer class="f">', HOWWE + '<footer class="f">', 1))
    print('index.html: اتضاف بلوك "إزاي بنكتب الصفحات دي"')
else:
    print('index.html: ملقيتش مكان الإضافة')

# ---------- 3) c06.html ----------
NOTINTABLE = '''<div class="sec-h" id="not-in-table"><h2>إيه اللي مش في الجدول</h2></div>
<div class="box"><p>الجدول فوق بيقيس الورق. الحاجات دي مش بتظهر فيه، وهي اللي بتفرق بعد الشراء:</p>
<ul>
<li>النسخة اللي في الجدول من ريدمي نوت 14 برو هي <b>4G</b> مش 5G، فمش مقارنة عادلة مع A26 وريلمي 16 على الشبكة.</li>
<li>في ريدمي وريلمي خانة الميموري <b>مشتركة</b> مع الشريحة التانية، يعني لو حطيت كارت ميموري بتتنازل عن شريحة. في A26 مفيش كارت ميموري أصلاً.</li>
<li>أرقام مقاومة المية مش زي بعض: A26 عند IP67، وريدمي IP64، وريلمي IP66/IP68/IP69/IP69K. الرقم الأعلى مش معناه إنك تغطس الموبايل أو تجربه في مية سخنة.</li>
<li>الدعم: A26 هو الوحيد اللي الشركة بتوعد فيه بـ6 ترقيات نظام في التلاتة دول، وده اللي بيفرق في قيمة الموبايل بعد سنتين.</li>
</ul>
<p>اللي بيحدد اختيارك في الآخر: ميزانيتك، وإن كنت بتصور ولا البطارية أهم، وإن كنت بتغيّر الموبايل كل سنة ولا بتقعد بيه 4 سنين.</p></div>
'''
p = f'{ROOT}/c06.html'
h = read(p)
if 'id="not-in-table"' in h:
    print('c06.html: البلوك موجود')
elif '<div class="related">' in h:
    write(p, h.replace('<div class="related">', NOTINTABLE + '<div class="related">', 1))
    print('c06.html: اتضاف بلوك "إيه اللي مش في الجدول"')
else:
    print('c06.html: ملقيتش مكان الإضافة')
