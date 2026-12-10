# -*- coding: utf-8 -*-
import re, io
R = '/tmp/site/'
def rd(p): return open(R+p, encoding='utf-8').read()
def wr(p, s): open(R+p, 'w', encoding='utf-8').write(s)

CARD = ('<article class="card"><div class="b"><span class="lab">مقارنة</span>'
        '<h3><a href="c30.html">دفايات في مصر: سيراميك وزيت وهالوجين ومروحة وكونفيكتور</a></h3>'
        '<p>خمس أنواع دفايات، ومين يشتري كل نوع، والفرق في سرعة التسخين والأمان في أوضة مقفولة.</p>'
        '<div class="tier">الأسعار: مبننشرهاهاش على الصفحة دي، والسعر الحالي من صفحة المنتج.</div></div></article>')

# sitemap
s = rd('sitemap.xml')
if 'c30.html' not in s:
    anchor = '<url><loc>https://ishtiri-sah.github.io/c01.html</loc><lastmod>2026-12-07</lastmod></url>'
    s = s.replace(anchor, anchor + '<url><loc>https://ishtiri-sah.github.io/c30.html</loc><lastmod>2026-12-09</lastmod></url>', 1)
    wr('sitemap.xml', s)
print('sitemap:', 'c30.html' in rd('sitemap.xml'), rd('sitemap.xml').count('<loc>'))

# comps + cat-home card
for p in ('comps.html', 'cat-home.html'):
    s = rd(p)
    if 'c30.html' not in s:
        s = s.replace('<div class="grid">', '<div class="grid">' + CARD, 1)
        wr(p, s)
    print(p, 'c30' in rd(p))

# index search idx
s = rd('index.html')
if 'c30.html' not in s:
    s = s.replace('{"t": "مقارنة قلايات هوائية في مصر", "u": "c01.html"',
                  '{"t": "مقارنة دفايات في مصر", "u": "c30.html", "k": "دفاية دفايات تدفئة شتاء سيراميك زيت هالوجين مروحة كونفيكتور"}, {"t": "مقارنة قلايات هوائية في مصر", "u": "c01.html"', 1)
    wr('index.html', s)
print('index idx:', 'c30.html' in rd('index.html'))
