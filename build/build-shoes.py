#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Shoes and sneakers: one page per model plus the section hub.

    python3 build/build-shoes.py [--apply]

Reads build/data/shoes-raneen.json. Every row carries a price and a stock state read from
Raneen's own fields by build/check-raneen-stock.py (isAvailable + the JSON-LD offer whose price
matches), never from page text, plus the exact read time and a locally saved product image.
Writes /prices/shoes/<slug>.html and /prices/shoes/index.html. The section link on /prices/
belongs to the SEO task, so it is reported instead of injected.
"""
import importlib.util, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("bp", os.path.join(HERE, "build-prices.py"))
bp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bp)

ROOT = bp.ROOT
egp, bdi, head, header, footer = bp.egp, bp.bdi, bp.head, bp.header, bp.footer
APPLY = "--apply" in sys.argv
DATA = os.path.join(HERE, "data", "shoes-raneen.json")
OUT = os.path.join(ROOT, "prices", "shoes")
STORE, DOMAIN = "رنين", "raneen.com"
MONTHS = {1: "يناير", 2: "فبراير", 3: "مارس", 4: "أبريل", 5: "مايو", 6: "يونيو",
          7: "يوليو", 8: "أغسطس", 9: "سبتمبر", 10: "أكتوبر", 11: "نوفمبر", 12: "ديسمبر"}
GUIDES = [("/prices/", "كل الأسعار"), ("/prices/mobiles/", "أسعار الموبايلات"),
          ("/prices/watches/", "أسعار الساعات")]
STATE = {"متوفر": "متوفر", "ناقص": "ناقص", "مش مقروء": "مش مقروء"}


def ts_parts(ts):
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})", ts)
    y, mo, d, hh, mm, ss = (int(x) for x in m.groups())
    return dict(date="%d %s %d" % (d, MONTHS[mo], y),
                clock="%d:%02d:%02d" % (hh % 12 or 12, mm, ss),
                half="صباحاً" if hh < 12 else "مساءً")


CODE = re.compile(r"\b[A-Z]{1,3}[- ]?\d{2,}[A-Za-z0-9\-]*\b")


def clean_name(n):
    """The store's own name without the model code: a code belongs in the specs table, not the title."""
    out = re.sub(r'<span class="mdl"[^>]*>.*?</span>', '', n)
    out = CODE.sub("", out)
    out = re.sub(r"\s*[،,\-]\s*(?=[،,\-]|$)", "", out)
    out = re.sub(r"\s{2,}", " ", out)
    out = re.sub(r"\s*-\s*", " - ", out).strip(" ،,-")
    return out or n


def spec_table(specs):
    return ('<table class="cmp"><tbody>' + "".join(
        "<tr><th>%s</th><td>%s</td></tr>" % (bdi(k), bdi(v)) for k, v in specs) + "</tbody></table>")


def specs_of(r):
    """Only rows we actually know. An unknown brand or size is left out, not labelled «غير منشورة»."""
    s = []
    if r.get("brand") and r["brand"] not in ("غير منشورة", "رنين"):
        s.append(("الماركة", r["brand"]))
    s.append(("التوفر", STATE.get(r["state"], r["state"])))
    if r.get("size_line"):
        s.append(("المقاسات", r["size_line"]))
    s.append(("المتجر", STORE))
    return s


def device_page(r):
    t = ts_parts(r["ts"])
    depth, pre = 2, "../../"
    canon = "/prices/shoes/%s.html" % r["slug"]
    title = bp.fit_title("سعر %s في مصر | اشتري صح" % clean_name(r["ar"]))
    desc = ("سعر %s على %s %s جنيه، مقروء %s مع حالة التوفر وتاريخ قراءة السعر."
            % (r["ar"], STORE, egp(r["price"]), t["date"]))[:158]
    crumbs = [("الرئيسية", pre + "index.html", "/"), ("الأسعار", pre + "prices/", "/prices/"),
              ("أحذية وسنيكرز", "", "/prices/shoes/"), (r["ar"], "", canon)]
    trail = " / ".join(('<a href="%s">%s</a>' % (h, n)) if h else n for n, h, _ in crumbs)
    ld = bp.ld_blocks(json.dumps({"@context": "https://schema.org", "@type": "Product", "name": r["ar"],
                                  "brand": {"@type": "Brand", "name": r["brand"]},
                                  "image": "https://ishtiri-sah.github.io/" + r["img"]["src"],
                                  "offers": {"@type": "Offer", "price": str(r["price"]),
                                             "priceCurrency": "EGP", "url": r["url"],
                                             "availability": "https://schema.org/InStock",
                                             "seller": {"@type": "Organization", "name": STORE}}},
                                 ensure_ascii=False),
                    bp.ld_breadcrumb([(n, p) for n, _, p in crumbs]))
    img = r["img"]
    h1_name = clean_name(r["ar"])
    h = [head(title, desc, canon, depth, extra_ld=ld), header(depth, "الأسعار"),
         '<div class="wrap"><div class="simple">',
         '<span class="meta">%s</span>' % trail,
         "<h1>سعر %s في مصر</h1>" % h1_name,
         '<div class="meta">بقلم محمود صلاح | آخر تحديث %s</div>' % t["date"],
         '<div class="pbx"><p class="plab">السعر على %s</p><p class="pnum">%s جنيه</p>'
         '<p class="psrc">مقروء %s الساعة %s %s بتوقيت القاهرة، من صفحة المنتج على %s. '
         'ده السعر المعروض على الصفحة في اللحظة دي، وممكن يتغيّر بعدها بدقايق.</p>'
         '<a class="pbtn" href="%s" target="_blank" rel="noopener">شوف المنتج على %s</a></div>'
         % (STORE, egp(r["price"]), t["date"], t["clock"], t["half"], DOMAIN, r["url"], STORE),
         '<p class="updline">آخر تحديث للصفحة: %s، %s %s بتوقيت القاهرة.</p>' % (t["date"], t["clock"], t["half"]),
         "<p>%s سعره %s جنيه على %s، والسعر ده مقروء %s الساعة %s %s. وحالة التوفر مأخوذة من حقول "
         "الصفحة نفسها، مش من نص الإشعار.</p>"
         % (r["ar"], egp(r["price"]), STORE, t["date"], t["clock"], t["half"]),
         '<figure style="margin:18px 0;text-align:center">'
         '<img src="%s%s" width="%d" height="%d" alt="صورة %s" loading="lazy" '
         'style="max-width:100%%;height:auto;max-height:420px;background:#fff;border:1px solid #e3e3e3;border-radius:12px;padding:10px">'
         '<figcaption style="font-size:.85rem;color:#6b6b6b;margin-top:6px">صورة المنتج من صفحة المنتج على %s. '
         '<a href="%s" target="_blank" rel="noopener">مصدر الصورة</a></figcaption></figure>'
         % (pre, img["src"], img["w"], img["h"], r["ar"], STORE, r["url"]),
         '<div class="sec-h"><h2>المواصفات المنشورة</h2></div>', spec_table(specs_of(r)),
         '<div class="sec-h"><h2>قبل ما تحسم</h2></div>',
         "<p>السعر اللي فوق هو اللي كان على صفحة المنتج وقت القراءة، والمتجر بيغيّر أسعاره من غير إشعار، "
         "فالسعر اللي بتحسم بيه هو اللي هتلاقيه على الصفحة يوم الشراء. والصفحة دي مش عرض بيع، "
         "هي سجل لسعر مقروء بتاريخه.</p>",
         "<p>والمقاس بيفرق: الصفحة بتعرض اختيار مقاسات، ولو مقاس مش موجود ممكن السعر يختلف على مقاس تاني. "
         "والأدلة دي بتشرح الفرق: " +
         " · ".join('<a href="%s%s">%s</a>' % (pre, p.lstrip("/"), l) for p, l in GUIDES) + "</p>",
         '<div class="pstrip"><a href="./">كل الأحذية بأسعارها</a><a href="%sprices/">قسم الأسعار</a></div>' % pre,
         "</div></div>", footer(depth),
         '<script>(function(){var t=document.getElementById("navtoggle");if(!t)return;document.addEventListener("click",function(e){if(!t.checked)return;if(!e.target.closest(".bar")){t.checked=false;}},true);window.addEventListener("pageshow",function(){t.checked=false;});})();</script>',
         "</body></html>"]
    return bp.iso_html("\n".join(h))


BANDS = [(0, 300, "أقل من 300 جنيه"), (300, 500, "من 300 لـ500 جنيه"),
         (500, 800, "من 500 لـ800 جنيه"), (800, 10 ** 9, "فوق 800 جنيه")]


def band_of(p):
    for lo, hi, lab in BANDS:
        if lo <= p < hi:
            return lab
    return BANDS[-1][2]


def hub_page(rows):
    depth, pre = 2, "../../"
    canon = "/prices/shoes/"
    t = ts_parts(max(rows, key=lambda r: r["ts"])["ts"])
    title = "أسعار الأحذية والسنيكرز في مصر | اشتري صح"
    desc = ("أسعار %d حذاء وسنيكرز في مصر، كل سعر مقروء من صفحة المنتج على رنين في %s، "
            "مع حالة التوفر وتاريخ كل قراءة." % (len(rows), t["date"]))[:158]
    h = [head(title, desc, canon, depth, extra_ld=bp.ld_breadcrumb(
        [("الرئيسية", "/"), ("الأسعار", "/prices/"), ("أحذية وسنيكرز", canon)])),
         header(depth, "الأسعار"),
         '<div class="wrap"><div class="simple">',
         '<span class="meta"><a href="%sindex.html">الرئيسية</a> / <a href="%sprices/">الأسعار</a> / أحذية وسنيكرز</span>' % (pre, pre),
         "<h1>أسعار الأحذية والسنيكرز في مصر</h1>",
         '<div class="meta">بقلم محمود صلاح | آخر تحديث %s</div>' % t["date"],
         "<p>الصفحة دي قايمة أسعار مش مقال: كل موديل بسعره المقروء من صفحة المنتج على رنين، "
         "وجنبه حالة التوفر من حقول الصفحة والتاريخ والوقت اللي اتقرأ فيه السعر. "
         "مفيش سعر هنا من غير تاريخ، ومفيش حالة توفر مأخوذة من نص الإشعار.</p>"]
    for lo, hi, lab in BANDS:
        items = sorted([r for r in rows if band_of(r["price"]) == lab], key=lambda r: r["price"])
        if not items:
            continue
        h.append('<div class="sec-h"><h2>%s</h2></div>' % lab)
        h.append('<table class="cmp"><thead><tr><th>الموديل</th><th>الماركة</th><th>المقاسات</th>'
                 '<th>السعر</th><th>التوفر</th><th>مقروء في</th></tr></thead><tbody>')
        for r in items:
            tt = ts_parts(r["ts"])
            h.append('<tr><td><a href="%s.html">%s</a></td><td>%s</td><td>متوفر بعدة مقاسات</td>'
                     '<td class="num">%s جنيه</td><td>%s</td><td>%s، %s %s</td></tr>'
                     % (r["slug"], bdi(r["ar"]), bdi("" if r["brand"] in ("غير منشورة", "رنين") else r["brand"]),
                        egp(r["price"]), STATE.get(r["state"], r["state"]), tt["date"], tt["clock"], tt["half"]))
        h.append("</tbody></table>")
    h.append('<p class="updline">%d موديل في القايمة. السعر والتوفر من صفحة المنتج نفسها على رنين.</p>' % len(rows))
    h.append('<div class="sec-h"><h2>قبل ما تشتري حذاء</h2></div>')
    h.append("<p>المقاس مش رقم واحد: الشركات بتختلف، والصفحة بتعرض المقاسات المتاحة. "
             "والأدلة دي بتشرح الفرق: "
             + " · ".join('<a href="%s%s">%s</a>' % (pre, p.lstrip("/"), l) for p, l in GUIDES) + "</p>")
    h.append('<div class="pstrip"><a href="%sprices/">قسم الأسعار</a><a href="%sprices/">كل الأسعار</a></div>' % (pre, pre))
    h.append("</div></div>")
    h.append(footer(depth))
    h.append('<script>(function(){var t=document.getElementById("navtoggle");if(!t)return;document.addEventListener("click",function(e){if(!t.checked)return;if(!e.target.closest(".bar")){t.checked=false;}},true);window.addEventListener("pageshow",function(){t.checked=false;});})();</script>')
    h.append("</body></html>")
    return bp.iso_html("\n".join(h))


def main():
    rows = json.load(open(DATA, encoding="utf-8"))["rows"]
    if APPLY:
        os.makedirs(OUT, exist_ok=True)
        for r in rows:
            open(os.path.join(OUT, r["slug"] + ".html"), "w", encoding="utf-8").write(device_page(r))
        open(os.path.join(OUT, "index.html"), "w", encoding="utf-8").write(hub_page(rows))
    print("shoes %s: %d pages + hub" % ("written" if APPLY else "would write", len(rows)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
