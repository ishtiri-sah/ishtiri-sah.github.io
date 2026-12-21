#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""الإكسسوارات: صفحة لكل إكسسوار بسعره المقروء من رنين، وفهرس القسم.

    python3 build/build-accessories.py [--apply]

بيقرا build/data/accessories-raneen.json (الاسم، السعر، الحالة، وقت القراءة، لينك المنتج).
كل رقم مقروء من صفحة المنتج على رنين في الوقت المكتوب جنبه. اللي مش متوفر بيتكتب
«مش موجود» بتاريخه، مش يتشال ومش يتخمّن له سعر.
"""
import glob
import importlib.util, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("bp", os.path.join(HERE, "build-prices.py"))
bp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bp)
ROOT = bp.ROOT
egp, bdi, head, header, footer = bp.egp, bp.bdi, bp.head, bp.header, bp.footer
APPLY = "--apply" in sys.argv
DATA = os.path.join(HERE, "data", "accessories-raneen.json")
OUT = os.path.join(ROOT, "prices", "accessories")
STORE, DOMAIN = "رنين", "raneen.com"
LABEL = "إكسسوارات الموبايل"
MONTHS = {1: "يناير", 2: "فبراير", 3: "مارس", 4: "أبريل", 5: "مايو", 6: "يونيو",
          7: "يوليو", 8: "أغسطس", 9: "سبتمبر", 10: "أكتوبر", 11: "نوفمبر", 12: "ديسمبر"}
GUIDES = [("/prices/", "كل الأسعار"), ("/prices/mobiles/", "أسعار الموبايلات"),
          ("/prices/chargers/", "أسعار الشواحن"), ("/prices/cases/", "أسعار الجرابات")]
ASIN = re.compile(r'\bB0[A-Z0-9]{6,9}\b', re.I)


def clean_name(n):
    """اسم معروض من غير أكواد المتجر (ASIN) ومن غير شرايط ومسافات زايدة.

    الكود بيفضل في البيانات وفي اللينك، بس الزائر مش محتاج يشوفه في نص اسم المنتج.
    """
    out = ASIN.sub('', n)
    out = re.sub(r'^[\s\-–،,]+', '', out)
    out = re.sub(r'\s*[،,]\s*(?=[،,\-])', '', out)
    out = re.sub(r'[\s\-–،,]+$', '', out)
    out = re.sub(r'\s*-\s*', ' - ', out)
    out = re.sub(r'\s{2,}', ' ', out)
    return out.strip() or n


STATE = {"متوفر": "متوفر", "ناقص": "ناقص", "مش موجود": "مش موجود"}


def ts_parts(ts):
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})", ts)
    y, mo, d, hh, mm = (int(x) for x in m.groups())
    return dict(date="%d %s %d" % (d, MONTHS[mo], y),
                clock="%d:%d" % (hh % 12 or 12, mm),
                half="صباحاً" if hh < 12 else "مساءً")


def item_page(r, sibs):
    t = ts_parts(r["ts"])
    depth, pre = 2, "../../"
    canon = "/prices/accessories/%s.html" % r["slug"]
    title = bp.fit_title("سعر %s في مصر | اشتري صح" % r["ar"])
    desc = ("سعر %s على %s %s جنيه، مقروء %s مع حالة التوفر وتاريخ قراءة السعر."
            % (r["ar"], STORE, egp(r["price"]), t["date"]))[:158]
    crumbs = [("الرئيسية", pre + "index.html", "/"), ("الأسعار", pre + "prices/", "/prices/"),
              (LABEL, pre + "prices/accessories/", "/prices/accessories/"), (r["ar"], "", canon)]
    trail = " / ".join(('<a href="%s">%s</a>' % (h, n)) if h else n for n, h, _ in crumbs)
    prod = {"@context": "https://schema.org", "@type": "Product", "name": r["ar"],
            "offers": {"@type": "Offer", "price": str(r["price"]), "priceCurrency": "EGP",
                       "url": r["url"],
                       "availability": ("https://schema.org/InStock" if r["state"] == "متوفر"
                                        else "https://schema.org/OutOfStock"),
                       "seller": {"@type": "Organization", "name": STORE}}}
    ld = bp.ld_blocks(json.dumps(prod, ensure_ascii=False),
                      bp.ld_breadcrumb([(n, p) for n, _, p in crumbs]))
    specs = [("التوفر", STATE.get(r["state"], r["state"])), ("المتجر", STORE)]
    h = [head(title, desc, canon, depth, extra_ld=ld), header(depth, "الأسعار"),
         '<div class="wrap"><div class="simple">',
         '<span class="meta">%s</span>' % trail,
         "<h1>سعر %s في مصر</h1>" % r["ar"],
         '<div class="meta">بقلم محمود صلاح | آخر تحديث %s</div>' % t["date"],
         ('<div class="unavail" style="border:2px solid #b45309;background:#fff7ed;border-radius:12px;'
          'padding:12px 14px;margin:10px 0 14px"><b style="color:#b45309">غير متوفر حاليًا</b> — '
          'المتجر مش عارضه للبيع. آخر سعر مقروء %s جنيه بتاريخ %s، الساعة %s %s بتوقيت القاهرة، '
          'ومش سعر بيع دلوقتي.</div>' % (egp(r["price"]), t["date"], t["clock"], t["half"]))
         if r["state"] != "متوفر" else "",
         '<div class="pbx"><p class="plab">السعر على %s</p><p class="pnum">%s جنيه</p>'
         '<p class="psrc">مقروء %s الساعة %s %s بتوقيت القاهرة، من صفحة المنتج على %s. '
         'ده السعر المعروض على الصفحة في اللحظة دي، وممكن يتغيّر بعدها بدقايق.</p>'
         '<a class="pbtn" href="%s" target="_blank" rel="noopener">شوف المنتج على %s</a></div>'
         % (STORE, egp(r["price"]), t["date"], t["clock"], t["half"], DOMAIN, r["url"], STORE),
         '<p class="updline">آخر تحديث للصفحة: %s، %s %s بتوقيت القاهرة.</p>'
         % (t["date"], t["clock"], t["half"]),
         "<p>%s سعره %s جنيه على %s، والسعر ده مقروء %s الساعة %s %s. وحالة التوفر مأخوذة من "
         "حقول الصفحة نفسها، مش من نص الإشعار.</p>"
         % (r["ar"], egp(r["price"]), STORE, t["date"], t["clock"], t["half"]),
         '<div class="sec-h"><h2>المواصفات المنشورة</h2></div>',
         '<table class="cmp"><tbody>' + "".join("<tr><th>%s</th><td>%s</td></tr>" % (bdi(k), bdi(v))
                                                for k, v in specs if v) + "</tbody></table>",
         "<p>الجدول ده فيه بس اللي صفحة المنتج منشوراه. أي حقل المتجر مش ناشره مش مكتوب هنا، "
         "ومش متخمّن من الاسم.</p>",
         '<div class="sec-h"><h2>قبل ما تحسم</h2></div>',
         "<p>السعر اللي فوق هو اللي كان على صفحة المنتج وقت القراءة، والمتجر بيغيّر أسعاره من غير "
         "إشعار، فالسعر اللي بتحسم بيه هو اللي هتلاقيه على الصفحة يوم الشراء. الصفحة دي مش عرض بيع، "
         "هي سجل لسعر مقروء بتاريخه.</p>",
         "<p>والأدلة دي بتشرح الفرق: " + " · ".join(
             '<a href="%s%s">%s</a>' % (pre, p.lstrip("/"), l) for p, l in GUIDES) + "</p>",
         '<div class="sec-h"><h2>إكسسوارات تانية في نفس القسم</h2></div>',
         '<ul>' + "".join('<li><a href="./%s.html">%s</a> — %s جنيه</li>'
                          % (x["slug"], bdi(x["ar"]), egp(x["price"])) for x in sibs) + '</ul>',
         '<div class="pstrip"><a href="./">كل الإكسسوارات بأسعارها</a><a href="%sprices/">قسم الأسعار</a></div>' % pre,
         "</div></div>", footer(depth),
         '<script>(function(){var t=document.getElementById("navtoggle");if(!t)return;document.addEventListener("click",function(e){if(!t.checked)return;if(!e.target.closest(".bar")){t.checked=false;}},true);window.addEventListener("pageshow",function(){t.checked=false;});})();</script>',
         "</body></html>"]
    return bp.iso_html("\n".join(h))


def hub_page(rows):
    depth, pre = 2, "../../"
    canon = "/prices/accessories/"
    t = ts_parts(max(rows, key=lambda r: r["ts"])["ts"])
    lo = min(rows, key=lambda r: r["price"])
    hi = max(rows, key=lambda r: r["price"])
    title = bp.fit_title("أسعار إكسسوارات الموبايل: %d إكسسوار من %s جنيه | اشتري صح"
                         % (len(rows), egp(lo["price"])))
    desc = ("أسعار %d إكسسوار موبايل في مصر، من %s جنيه لـ%s جنيه، كل سعر مقروء من صفحة المنتج "
            "على رنين بتاريخه وحالة توفره." % (len(rows), egp(lo["price"]), egp(hi["price"])))[:158]
    h = [head(title, desc, canon, depth, extra_ld=bp.ld_breadcrumb(
        [("الرئيسية", "/"), ("الأسعار", "/prices/"), (LABEL, canon)])),
         header(depth, "الأسعار"),
         '<div class="wrap"><div class="simple">',
         '<span class="meta"><a href="%sindex.html">الرئيسية</a> / <a href="%sprices/">الأسعار</a> / %s</span>'
         % (pre, pre, LABEL),
         "<h1>أسعار إكسسوارات الموبايل في مصر</h1>",
         '<div class="meta">بقلم محمود صلاح | آخر تحديث %s</div>' % t["date"],
         "<p>الصفحة دي قايمة أسعار مش مقال: %d إكسسوار، كل واحد بسعره المقروء من صفحة المنتج على "
         "رنين، وجنبه تاريخ ووقت القراءة وحالة التوفر من حقول الصفحة نفسها. مفيش سعر هنا من غير تاريخ.</p>"
         % len(rows),
         '<table class="cmp"><thead><tr><th>الإكسسوار</th><th>المتجر</th><th>السعر</th>'
         '<th>مقروء في</th><th></th></tr></thead><tbody>']
    for r in sorted(rows, key=lambda r: r["price"]):
        tt = ts_parts(r["ts"])
        key = re.sub(r'[^\w\u0600-\u06FF]+', ' ', r["ar"]).strip()
        h.append('<tr data-n="%s" data-s="raneen" data-p="%d" data-d="" data-nl="%s">'
                 '<td><a href="./%s.html">%s</a></td><td>raneen</td>'
                 '<td class="num">%s جنيه <a class="rowbuy" href="%s" target="_blank" '
                 'rel="noopener">شوفه على رنين</a></td><td>%s</td>'
                 '<td><a href="./%s.html">السعر والمواصفات</a></td></tr>'
                 % (r["ar"].replace('"', '&quot;'), r["price"], key.replace('"', ''),
                    r["slug"], bdi(r["ar"]), egp(r["price"]), r["url"], tt["date"], r["slug"]))
    h.append("</tbody></table>")
    h.append('<p class="updline">%d إكسسوار. السعر والتوفر من صفحة المنتج نفسها على رنين.</p>' % len(rows))
    h.append('<div class="sec-h"><h2>قبل ما تشتري إكسسوار</h2></div>')
    h.append("<p>الكابل اللي بيشتغل على جهاز مش شرط يشتغل على التاني: نوع المنفذ (USB-C ولا Lightning) "
             "والطاقة اللي بيستحملها أهم من الطول والسعر. ولو الشاحن أصلي، الكابل الرخيص هو أول حاجة "
             "بتقطع الشحن السريع.</p>")
    h.append('<div class="pstrip"><a href="%sprices/">قسم الأسعار</a><a href="%sprices/mobiles/">أسعار الموبايلات</a>'
             '<a href="%sprices/chargers/">الشواحن</a></div>' % (pre, pre, pre))
    h.append("</div></div>")
    h.append(footer(depth))
    h.append('<script>(function(){var t=document.getElementById("navtoggle");if(!t)return;document.addEventListener("click",function(e){if(!t.checked)return;if(!e.target.closest(".bar")){t.checked=false;}},true);window.addEventListener("pageshow",function(){t.checked=false;});})();</script>')
    h.append("</body></html>")
    return bp.iso_html("\n".join(h))


def prune(folder, keep):
    """امسح صفحة أي صف اتشال من البيانات: المولّد بيكتب ومش بيمسح، والصفحة اليتيمة
    بسعر منتج مش موجود أسوأ من عدم وجودها."""
    if not os.path.isdir(folder):
        return []
    gone = []
    for p in glob.glob(os.path.join(folder, '*.html')):
        name = os.path.basename(p)
        if name == 'index.html' or name in keep:
            continue
        os.remove(p)
        gone.append(name)
    return gone


def main():
    rows = json.load(open(DATA, encoding="utf-8"))["rows"]
    for r in rows:
        r["ar"] = clean_name(r["ar"])
    os.makedirs(OUT, exist_ok=True)
    by_price = sorted(rows, key=lambda x: x["price"])
    pos = {r["slug"]: i for i, r in enumerate(by_price)}

    def sibs_of(r):
        i = pos[r["slug"]]
        near = [x for j, x in enumerate(by_price) if j != i]
        near.sort(key=lambda x: abs(by_price.index(x) - i))
        return near[:5]

    for r in rows:
        path = os.path.join(OUT, r["slug"] + ".html")
        if APPLY:
            open(path, "w", encoding="utf-8").write(item_page(r, sibs_of(r)))
        print(("wrote " if APPLY else "would write ") + os.path.relpath(path, ROOT))
    gone = prune(OUT, {r["slug"] + ".html" for r in rows})
    if gone:
        print("removed %d stale page(s): %s" % (len(gone), ", ".join(gone)))
    hp = os.path.join(OUT, "index.html")
    if APPLY:
        open(hp, "w", encoding="utf-8").write(hub_page(rows))
    print(("wrote " if APPLY else "would write ") + os.path.relpath(hp, ROOT))


main()
