# -*- coding: utf-8 -*-
"""Benchmark pick line, generalised page by page.

For each product in PICKS, inserts
  <p class="pick"><span class="pick-lab">LABEL</span><b>VERDICT</b></p>
right after the model header, and moves the page's own buying line
(p.tierline) so it sits directly under that verdict. Idempotent: a section that
already carries class="pick" is left alone. Verdicts use only numbers already
printed on the page.
"""
import re, sys
import os as _os
ROOT = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))

PICKS = {
    'c20.html': {
        'سامسونج جالكسي A56 5G':
            ('الأطول عمرًا',
             '6 سنين تحديثات وIP67 وشاشة 120 هرتز، بس أغلى واحدة، وبطارية 5000 مللي أمبير وشحن 45 واط.'),
        'هونر 600':
            ('الأرخص',
             '7000 مللي أمبير وشحن 80 واط والشاحن في العلبة، وأرخص واحدة في التلاتة.'),
        'أوبو Reno16 F 5G':
            ('أوسع في التصوير',
             'تليفوتو 50 ميجابكسل وأساسية 50 بـOIS وأمامية 50، وده أكتر تنوع تصوير في التلاتة.'),
    },
}

def patch(path, picks):
    s = open(path, encoding='utf-8').read()
    n = 0
    for name, (lab, verdict) in picks.items():
        k = s.find('<h3>' + name + '</h3>')
        if k < 0:
            print('  miss', name)
            continue
        i = s.rfind('<section class="model">', 0, k)
        if i < 0:
            i = k
        j = s.find('</section>', i)
        seg = s[i:j]
        if 'class="pick"' in seg:
            continue
        # model header block ends with the first </div></div> after h3
        h = seg.find('<div class="model-h">')
        end = seg.find('</div></div>', h)
        if h < 0 or end < 0:
            print('  no header', name)
            continue
        end += len('</div></div>')
        head, rest = seg[:end], seg[end:]
        m = re.search(r'<p class="tierline">.*?</p>', head, re.S)
        buy = m.group(0) if m else ''
        if buy:
            head = head.replace(buy, '')
        pick = '<p class="pick"><span class="pick-lab">%s</span><b>%s</b></p>' % (lab, verdict)
        seg = head + pick + buy + rest
        s = s[:i] + seg + s[j:]
        n += 1
    if n:
        open(path, 'w', encoding='utf-8').write(s)
    print(path, 'added', n)

for page, picks in PICKS.items():
    patch(ROOT + '/' + page, picks)
