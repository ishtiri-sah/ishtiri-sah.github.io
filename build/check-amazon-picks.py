#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""بوابة: صفحة «اختيارات أمازون» ممنوع فيها أي سعر.

main، 27 ديسمبر 2026: الصفحات دي هي السطح المتوافق مع برنامج أمازون — منتجات أمازون بلينكاتها،
**وصفر أسعار** (لا سعر أمازون ولا سعر متجر تاني). أي رقم سعر يدخل الصفحة دي بيحوّلها لمقارنة، وده
بالظبط اللي البند بيمنعه.
"""
import glob, re, sys

faults, checked = [], 0
for p in sorted(glob.glob('amazon/*.html')):
    checked += 1
    t = open(p, encoding='utf-8').read()
    if re.search(r'[\d٠-٩][\d,٠-٩]{1,}\s*(?:جنيه|ج\.م)', t):
        m = re.search(r'.{40}[\d٠-٩][\d,٠-٩]{1,}\s*(?:جنيه|ج\.م).{20}', t)
        faults.append('%s: %s' % (p, m.group(0) if m else 'سعر'))
    if 'ishtirisah-21' not in t:
        faults.append('%s: مفيش لينك أمازون — الصفحة مش بتكسب حاجة' % p)
print('amazon picks: %d page(s) checked · %d fault(s)' % (checked, len(faults)))
for f in faults[:10]:
    print('  ' + f)
if checked == 0:
    faults.append('no amazon picks page was checked')
sys.exit(1 if faults else 0)
