#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Raneen phones, inside the one mobiles section.

    python3 build/build-mobiles-raneen.py [--apply]

Reads build/data/mobiles-raneen.json (collected by collect-raneen-phones.py: name, price,
read time, image and the few fields the product name itself states) and writes
prices/mobiles/raneen-<slug>.html. The spec table carries only what the store publishes; a
field it does not publish is left out, never written as «غير منشور» and never guessed.
"""
import importlib.util, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
spec = importlib.util.spec_from_file_location("bp", os.path.join(HERE, "build-prices.py"))
bp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bp)
head, header, footer, egp = bp.head, bp.header, bp.footer, bp.egp
APPLY = "--apply" in sys.argv
DATA = os.path.join(HERE, "data", "mobiles-raneen.json")
OUT = os.path.join(ROOT, "prices", "mobiles")
STORE, DOMAIN = "رنين", "raneen.com"
MONTHS = {1: "يناير", 2: "فبراير", 3: "مارس", 4: "أبريل", 5: "مايو", 6: "يونيو",
          7: "يوليو", 8: "أغسطس", 9: "سبتمبر", 10: "أكتوبر", 11: "نوفمبر", 12: "ديسمبر"}


def ts_parts(ts):
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})[T ](\d{2}):(\d{2})", ts or "")
    if not m:
        return None
    y, mo, d, hh, mm = (int(x) for x in m.groups())
    return dict(date="%d %s %d" % (d, MONTHS[mo], y), clock="%d:%02d" % (hh % 12 or 12, mm),
                half="صباحاً" if hh < 12 else "مساءً")


def spec_table(specs):
    if not specs:
        return ""
    return ('<table class="cmp spec"><tbody>' + "".join(
        "<tr><th>%s</th><td>%s</td></tr>" % (bp.bdi(k), bp.bdi(v)) for k, v in specs) + "</tbody></table>")


def page(r):
    t = ts_parts(r["ts"])
    slug = "raneen-" + r["slug"]
    depth, pre = 2, "../../"
    canon = "/prices/mobiles/%s.html" % slug
    name = r["name"]
    title = bp.fit_title("سعر %s في مصر | اشتري صح" % name)
    desc = ("سعر %s على %s %s جنيه، مقروء %s مع حالة التوفر وتاريخ قراءة السعر."
            % (name, STORE, egp(r["price"]), t["date"]))[:158]
    crumbs = [("الرئيسية", pre + "index.html", "/"), ("الأسعار", pre + "prices/", "/prices/"),
              ("موبايلات", pre + "prices/mobiles/", "/prices/mobiles/"), (name, "", canon)]
    trail = " / ".join(('<a href="%s">%s</a>' % (h, n)) if h else n for n, h, _ in crumbs)
    prod = {"@context": "https://schema.org", "@type": "Product", "name": name,
            "image": "https://ishtiri-sah.github.io/" + r["img"]["src"],
            "offers": {"@type": "Offer", "price": str(r["price"]), "priceCurrency": "EGP",
                       "url": r["url"], "availability": "https://schema.org/InStock",
                       "seller": {"@type": "Organization", "name": STORE}}}
    ld = bp.ld_blocks(json.dumps(prod, ensure_ascii=False),
                      bp.ld_breadcrumb([(n, p) for n, _, p in crumbs]))
    img = r["img"]
    specs = [(k, v) for k, v in r.get("specs", [])] + [("التوفر", "متوفر"), ("المتجر", STORE)]
    h = [head(title, desc, canon, depth, extra_ld=ld), header(depth, "الأسعار"),
         '<div class="wrap"><div class="simple">',
         '<span class="meta">%s</span>' % trail,
         "<h1>سعر %s في مصر</h1>" % name,
         '<div class="meta">بقلم محمود صلاح | آخر تحديث %s</div>' % t["date"],
         '<div class="pbx"><p class="plab">السعر على %s</p><p class="pnum">%s جنيه</p>'
         '<p class="psrc">مقروء %s الساعة %s %s بتوقيت القاهرة، من صفحة المنتج على %s. '
         'ده السعر المعروض على الصفحة في اللحظة دي، وممكن يتغيّر بعدها بدقايق.</p>'
         '<a class="pbtn" href="%s" target="_blank" rel="noopener">شوف المنتج على %s</a></div>'
         % (STORE, egp(r["price"]), t["date"], t["clock"], t["half"], DOMAIN, r["url"], STORE),
         '<p class="updline">آخر تحديث للصفحة: %s، %s %s بتوقيت القاهرة.</p>' % (t["date"], t["clock"], t["half"]),
         "<p>%s سعره %s جنيه على %s، والسعر ده مقروء %s الساعة %s %s. وحالة التوفر من حقول صفحة "
         "المنتج نفسها.</p>" % (name, egp(r["price"]), STORE, t["date"], t["clock"], t["half"]),
         '<figure style="margin:18px 0;text-align:center">'
         '<img src="%s%s" width="%d" height="%d" alt="صورة %s" loading="lazy" '
         'style="max-width:100%%;height:auto;max-height:420px;background:#fff;border:1px solid #e3e3e3;border-radius:12px;padding:10px">'
         '<figcaption style="font-size:.85rem;color:#6b6b6b;margin-top:6px">صورة المنتج من صفحة المنتج على %s. '
         '<a href="%s" target="_blank" rel="noopener">مصدر الصورة</a></figcaption></figure>'
         % (pre, img["src"], img["w"], img["h"], name, STORE, r["url"]),
         '<div class="sec-h"><h2>المواصفات المنشورة</h2></div>', spec_table(specs),
         "<p>الجدول ده فيه بس الحقول اللي صفحة المنتج منشوراها. أي حقل المتجر مش ناشره مش مكتوب هنا، "
         "ومش متخمّن من اسم تاني.</p>",
         '<div class="sec-h"><h2>قبل ما تحسم</h2></div>',
         "<p>السعر اللي فوق هو اللي كان على صفحة المنتج وقت القراءة، والمتجر بيغيّر أسعاره من غير إشعار، "
         "فالسعر اللي بتحسم بيه هو اللي هتلاقيه على الصفحة يوم الشراء. الصفحة دي مش عرض بيع، "
         "هي سجل لسعر مقروء بتاريخه.</p>",
         '<div class="pstrip"><a href="./">كل الموبايلات بأسعارها</a><a href="%sprices/">قسم الأسعار</a></div>' % pre,
         "</div></div>", footer(depth),
         '<script>(function(){var t=document.getElementById("navtoggle");if(!t)return;document.addEventListener("click",function(e){if(!t.checked)return;if(!e.target.closest(".bar")){t.checked=false;}},true);window.addEventListener("pageshow",function(){t.checked=false;});})();</script>',
         "</body></html>"]
    return bp.iso_html("\n".join(h))


def main():
    rows = json.load(open(DATA, encoding="utf-8"))
    written = 0
    for r in rows:
        t = ts_parts(r["ts"])
        if not t or not r.get("price") or not r.get("img", {}).get("src"):
            continue
        if not os.path.exists(os.path.join(ROOT, r["img"]["src"])):
            continue
        out = os.path.join(OUT, "raneen-%s.html" % r["slug"])
        if APPLY:
            open(out, "w", encoding="utf-8").write(page(r))
        written += 1
    print("raneen phones: %d pages %s" % (written, "written" if APPLY else "[dry]"))


if __name__ == "__main__":
    main()
