# -*- coding: utf-8 -*-
"""Adds a one-paragraph "ليه اخترناه" reasoning line under the buying line of
each pick on the benchmark pages. Idempotent: skips a section that already has
a <p class="why">. Reasoning uses only numbers already printed on the page."""
import re, sys
import os as _os
ROOT = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))

WHY = {
    'تيفال إيزي فراي كلاسيك EY201':
        'أرخص واحدة في التلاتة وبسعة 4.2 لتر: الفرق اللي هتدفعه في فيليبس مش هيرجعلك في حاجة '
        'هتحس بيها كل يوم، و4 طرق طهي بتغطي البطاطس والفراخ والخضار اللي بيتعملوا في القلاية أصلا.',
    'فيليبس 2000 سيريز NA220/00':
        'نفس الـ13 طريقة طهي ونفس رقم الدهون اللي بتعلنه فيليبس، بس بسعة 4.2 لتر: '
        'ده الاختيار لما تكون بتطبخ لواحد أو اتنين ومش محتاج الوعاء الكبير.',
    'فيليبس 2000 سيريز NA230/00':
        'الـ6.2 لتر هي الفرق الحقيقي: بتطبخ لتلاتة أو أكتر من غير ما تعمل الأكل على دفعتين، '
        'وبتاخد نفس الـ13 طريقة طهي ونفس رقم الدهون بتاع فيليبس.',
}

def patch(path):
    s = open(path, encoding='utf-8').read()
    n = 0
    for name, why in WHY.items():
        i = s.find('<h3>' + name + '</h3>')
        if i < 0:
            continue
        j = s.find('</section>', i)
        seg = s[i:j]
        if 'class="why"' in seg:
            continue
        k = seg.find('</div>', seg.find('<div class="buy">'))
        if k < 0:
            continue
        insert = '<p class="why">' + why + '</p>'
        seg2 = seg[:k + 6] + insert + seg[k + 6:]
        s = s[:i] + seg2 + s[j:]
        n += 1
    if n:
        open(path, 'w', encoding='utf-8').write(s)
    print(path, 'added', n)

for p in sys.argv[1:] or [ROOT + '/c01.html']:
    patch(p)
