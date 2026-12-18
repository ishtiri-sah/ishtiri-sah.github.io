
# DISABLED 2026-12-14: this builder writes c30.html with an air-fryer comparison
# (wrong page, copy-paste). Kept only for reference; it refuses to run at all.
import os as _os
raise SystemExit('disabled-build-heaters.py is disabled: it writes c30.html with air-fryer '
                 'content. See build/GENERATORS-FROZEN.md.')
# -*- coding: utf-8 -*-
import re
from urllib.parse import quote_plus
import os as _os
ROOT = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
TAG = "ishtirisah-21"

def amz(q):
    return "https://www.amazon.eg/s?k=%s&tag=%s" % (quote_plus(q), TAG)

def pick(lab, verdict):
    return '<p class="pick"><span class="pick-lab">%s</span><b>%s</b></p>' % (lab, verdict)

def buy(q, note="نتيجة البحث على أمازون مصر"):
    return ('<div class="buy"><a href="%s" target="_blank" rel="sponsored nofollow noopener">متاح على أمازون مصر</a>'
            '<span>%s</span></div>' % (amz(q), note))

def spec(cells):
    return '<div class="specstrip">' + "".join('<div><b>%s</b>%s</div>' % c for c in cells) + '</div>'

def lists(pros, cons, fit):
    return ('<div class="pros"><b>مميزات</b><ul>' + "".join('<li>%s</li>' % x for x in pros) + '</ul></div>'
            '<div class="cons"><b>عيوب</b><ul>' + "".join('<li>%s</li>' % x for x in cons) + '</ul></div>'
            '<div class="fit"><b>يناسبك لو</b><ul>' + "".join('<li>%s</li>' % x for x in fit) + '</ul></div>')

def section(brand, name, lab, verdict, q, cells, pros, cons, fit):
    return ('<section class="model"><div class="model-h"><div class="tile">%s</div><div><h3>%s</h3></div></div>'
            % (brand, name)) + pick(lab, verdict) + buy(q) + spec(cells) + lists(pros, cons, fit) + '</section>'

quick = ('<div class="verdict"><h2>الخلاصة السريعة</h2><ul>'
 '<li><span class="who">لو عايز دفاية تسخن بسرعة وتقعد جنبها في أوضة صغيرة:</span> سيراميك 2000 وات، زي فريش سيراميك.</li>'
 '<li><span class="who">لو عايز تدفئة تقعد بعد ما تفصل، وتنام وأنت مطمن في أوضة مقفولة:</span> دفاية زيت، زي تورنيدو 15 ريشة أو ميديا 13 ريشة.</li>'
 '<li><span class="who">لو عايز إحساس حرارة فوري بأقل فلوس:</span> هالوجين، زي فريش 1200 وات 3 شمعة.</li>'
 '<li><span class="who">لو محتاج تدفئة سريعة لأوضة صغيرة والصوت مش مشكلة:</span> دفاية مروحة.</li>'
 '<li><span class="who">لو عايز تدفئة هادية لمساحة أطول:</span> كونفيكتور، وده أضعف اختيار في أوضة مقفولة صغيرة.</li>'
 '</ul></div>')

trust = ('<div class="trust"><a href="methodology.html">إزاي بنقيّم</a><span class="dot">·</span>'
         '<a href="#sources">المصادر</a><span class="dot">·</span><span>آخر تحديث 9 ديسمبر 2026</span></div>')

intro = ('<p>الدفاية مش كلها زي بعض، والفرق اللي بيحدد إذا هتستخدمها كل شتا ولا هتتركن في المخزن هو نوع التسخين '
 'وهو بيوصل الحرارة إزاي: بالهوا السخن، ولا بالزيت اللي بيسخن الريش، ولا بشمعة بتنوّر وتسخن في نفس الوقت. '
 'في الصفحة دي خمس أنواع، وكل نوع بنقول ليه بينفع ومين يشتريه. '
 '<span class="aff-disc">لو اشتريت من لينك أمازون على الصفحة دي بناخد عمولة، والسعر وتوفره على أمازون نفسه.</span></p>')

secs = "".join([
 section("Fresh", "فريش سيراميك 2000 وات", "الأسرع",
   "سيراميك 2000 وات، بيوصل الدفا بسرعة وبيوزّع الهوا السخن على قد ما تحتاجه.",
   "فريش دفاية سيراميك 2000 وات",
   [("النوع", "سيراميك"), ("القدرة", "2000 وات"), ("الاستخدام", "أوضة صغيرة أو متوسطة")],
   ["تسخين سريع من أول دقيقة", "مفيهاش لهب ظاهر ولا زيت", "خفيفة وتتحرك بسهولة"],
   ["بتسحب كهربا أكتر من غيرها في نفس المدة", "صوت المروحة مسموع في السكات"],
   ["عايز دفا سريع وأوضتك صغيرة", "بتقعد جنب الدفاية مش بعيد عنها"]),
 section("Tornado", "تورنيدو MAV 2515 T، زيت 15 ريشة 2500 وات", "الأحسن لغرفة كبيرة",
   "15 ريشة و2500 وات، وأكبر واحدة هنا، والحرارة بتفضل بعد ما تفصل.",
   "تورنيدو دفاية زيت 15 ريشة 2500 وات",
   [("النوع", "زيت"), ("الريش", "15 ريشة"), ("القدرة", "2500 وات")],
   ["بتفضل دافي بعد الفصل، فالكهربا بتشتغل أقل", "مفيش غازات، فمناسبة لأوضة مقفولة", "بتدفّي مساحة أوسع"],
   ["بطيئة في أول نص ساعة", "تقيلة في النقل", "محتاجة تتشيك على الزيت كل فترة"],
   ["أوضتك كبيرة أو سقفها عالي", "بتنام والدفاية شغالة وبتقفل الأوضة"]),
 section("Midea", "ميديا NY2513-20M، زيت 13 ريشة 2500 وات", "الأوفر",
   "13 ريشة و2500 وات زي التورنيدو تقريبًا، وبسعر أقل في الغالب.",
   "ميديا دفاية زيت 13 ريشة 2500 وات",
   [("النوع", "زيت"), ("الريش", "13 ريشة"), ("القدرة", "2500 وات")],
   ["نفس فكرة الريش بس بعدد أقل، وأرخص", "حرارة مستمرة بعد الفصل", "مناسبة للاستخدام الطويل"],
   ["ريش أقل يعني انتشار حرارة أقل شوية", "لسه بطيئة في البداية"],
   ["ميزانيتك محدودة وعايز زيت", "الغرفة متوسطة الحجم"]),
 section("Fresh", "فريش هالوجين 1200 وات، 3 شمعة", "الأرخص",
   "1200 وات و3 شمعة: حرارة بتحسها على طول وإضاءة معاها، وأرخص طريقة تدفّي بيها مكان صغير.",
   "فريش دفاية هالوجين 1200 وات 3 شمعة",
   [("النوع", "هالوجين"), ("القدرة", "1200 وات"), ("الشمعة", "3 شمعة")],
   ["حرارة فورية وإحساس مباشر", "أرخص نوع في السوق", "بتنوّر المكان كمان"],
   ["بتدفّي اللي قدامها مش الأوضة كلها", "الضوء قوي على العين", "مش مناسبة لطفل لوحده"],
   ["بتقعد في مكان واحد قريب من الدفاية", "عايز أرخص حل لشتا"]),
 section("Tornado", "تورنيدو دفاية مروحة", "الأسرع في الهوا",
   "بتسخّن الهوا وتبعته في الأوضة، فالحرارة بتوصل أسرع من غيرها، بس بصوت أعلى.",
   "دفاية مروحة تورنيدو",
   [("النوع", "مروحة"), ("الاستخدام", "أوضة صغيرة"), ("الصوت", "أعلى من السيراميك")],
   ["توزيع هوا سخن في الأوضة", "رخيصة وخفيفة", "تسخين سريع"],
   ["صوت المروحة واضح", "بتنشف هوا الأوضة", "الترموستات في الرخيص منها مش دقيق"],
   ["عايز تدفئة سريعة لأوضة صغيرة", "الصوت مش مضايقك"]),
 section("De'Longhi", "ديلونجي كونفيكتور", "الأهدى",
   "تدفئة هادية بتوزّع الحرارة على طول الأوضة، من غير صوت مروحة ولا ضوء.",
   "ديلونجي دفاية كونفيكتور",
   [("النوع", "كونفيكتور"), ("الاستخدام", "مساحة أطول"), ("الصوت", "هادي")],
   ["أهدى نوع في القايمة", "توزيع حرارة متساوي", "شكلها بيدوب في الأوضة"],
   ["أبطأ في الإحساس بالحرارة", "أغلى من الهالوجين والمروحة", "أضعف اختيار في أوضة صغيرة مقفولة"],
   ["أوضتك فيها مساحة أفقية", "بتذاكر أو بتنام وعايز سكات"]),
])

table = ('<div class="tw"><table class="cmp"><thead><tr><th>النوع</th><th>سرعة الإحساس بالحرارة</th>'
 '<th>يناسب</th><th>في أوضة مقفولة</th><th>الكهربا</th></tr></thead><tbody>'
 '<tr><td data-label="النوع">سيراميك</td><td data-label="سرعة الإحساس">سريع</td><td data-label="يناسب">أوضة صغيرة/متوسطة</td><td data-label="أوضة مقفولة">مناسب</td><td data-label="الكهربا">سحب عالي وقت التشغيل</td></tr>'
 '<tr><td data-label="النوع">زيت</td><td data-label="سرعة الإحساس">بطيء في الأول</td><td data-label="يناسب">أوضة كبيرة أو طويلة</td><td data-label="أوضة مقفولة">الأنسب، مفيش غازات</td><td data-label="الكهربا">أقل تشغيل بعد ما تسخن</td></tr>'
 '<tr><td data-label="النوع">هالوجين</td><td data-label="سرعة الإحساس">فوري</td><td data-label="يناسب">جلوس قريب</td><td data-label="أوضة مقفولة">محدود</td><td data-label="الكهربا">أقل قدرة، أقل سحب</td></tr>'
 '<tr><td data-label="النوع">مروحة</td><td data-label="سرعة الإحساس">سريع</td><td data-label="يناسب">أوضة صغيرة</td><td data-label="أوضة مقفولة">مناسب بس بصوت</td><td data-label="الكهربا">متوسط</td></tr>'
 '<tr><td data-label="النوع">كونفيكتور</td><td data-label="سرعة الإحساس">هادي وبطيء</td><td data-label="يناسب">مساحة أطول</td><td data-label="أوضة مقفولة">مناسب</td><td data-label="الكهربا">متوسط وثابت</td></tr>'
 '</tbody></table></div>')

src = ('<p class="src" id="sources">المواصفات اللي في الكروت من صفحات المنتج اللي اتقرأت يوم 9 ديسمبر 2026: '
 'دفاية فريش 1200 وات 3 شمعة من <a href="https://fresh.com.eg/ar/products/fresh-heater-2000-watt-3d-1" target="_blank" rel="noopener">موقع فريش</a>، '
 'وتورنيدو MAV 2515 T (15 ريشة، 2500 وات) وميديا NY2513-20M (13 ريشة، 2500 وات) من صفحات المتاجر المصرية اللي بتعرض الموديلين. '
 'الأسعار مش منشورة على الصفحة دي، والسعر بيتغير من بائع لبائع، فشوف صفحة المنتج قبل ما تدفع. '
 'التفاصيل في <a href="methodology.html">منهجية التقييم</a>.</p>')

body = ('<span class="meta"><a href="index.html">الرئيسية</a> / <a href="cat-home.html">أجهزة منزلية</a></span>'
 '<h1>دفايات في مصر: سيراميك وزيت وهالوجين ومروحة وكونفيكتور، وإيه اللي يناسب أوضتك</h1>'
 '<div class="meta">بقلم محمود صلاح · نُشر 9 ديسمبر 2026</div>'
 '<p class="upd">آخر تحديث: 9 ديسمبر 2026</p>'
 + quick + trust + intro + secs + table + src)

s = open(ROOT + '/c01.html', encoding='utf-8').read()
i = s.find('<article class="post">')
j = s.find('</article>')
out = s[:i] + '<article class="post">\n' + body + '\n' + s[j:]
out = out.replace('<title>مقارنة قلايات هوائية في مصر: تلات موديلات بفئات سعرية مختلفة | اشتري صح</title>',
                  '<title>دفايات في مصر: سيراميك وزيت وهالوجين ومروحة وكونفيكتور | اشتري صح</title>')
out = re.sub(r'<link rel="canonical" href="[^"]*"', '<link rel="canonical" href="https://ishtiri-sah.github.io/c30.html"', out)
out = re.sub(r'(<meta property="og:url" content=")[^"]*(")', r'\1https://ishtiri-sah.github.io/c30.html\2', out)
out = re.sub(r'<meta property="og:title" content="[^"]*"', '<meta property="og:title" content="دفايات في مصر: إيه اللي يناسب أوضتك | اشتري صح"', out)
out = re.sub(r'<meta name="description" content="[^"]*"',
             '<meta name="description" content="خمس أنواع دفايات في مصر: سيراميك وزيت وهالوجين ومروحة وكونفيكتور، ومين يشتري كل نوع، والمواصفات من صفحات المنتج بتاريخ 9 ديسمبر 2026."', out)
open(ROOT + '/c30.html', 'w', encoding='utf-8').write(out)
print("c30 written", len(out))
print("canonical ok:", 'ishtiri-sah.github.io/c30.html' in out)
print("title ok:", '<title>دفايات' in out)
