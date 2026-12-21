#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Phone chargers, cables and adapters: one page per item plus a sub-index per category.

    python3 build/build-chargers-raneen.py [--apply]

Reads build/data/chargers-raneen.json. Every row carries a price and a stock state read from
Raneen's own fields by build/check-raneen-stock.py (isAvailable + the JSON-LD offer whose price
matches), never from page text, plus the exact read time and a locally saved product image.
Writes /prices/chargers/<slug>.html plus one sub-index per cat under /prices/chargers/<cat>/. The section link on /prices/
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
DATA = os.path.join(HERE, "data", "chargers-raneen.json")
OUT = os.path.join(ROOT, "prices", "chargers")
STORE, DOMAIN = "رنين", "raneen.com"
MONTHS = {1: "يناير", 2: "فبراير", 3: "مارس", 4: "أبريل", 5: "مايو", 6: "يونيو",
          7: "يوليو", 8: "أغسطس", 9: "سبتمبر", 10: "أكتوبر", 11: "نوفمبر", 12: "ديسمبر"}
GUIDES = [("/prices/", "كل الأسعار"), ("/prices/mobiles/", "أسعار الموبايلات"),
          ("/prices/chargers/", "أسعار الشواحن والپاور بانك")]
PLACEHOLDER_VALUES = ("", "غير منشورة", "غير منشور", "غير معروف", "مش منشور", "مش منشورة", "unknown")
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
    # An unknown brand drops the row instead of printing a placeholder.
    s = []
    if r["brand"] not in ("", "غير منشورة", "رنين"):
        s.append(("الماركة", r["brand"]))
    s += [("التوفر", STATE.get(r["state"], r["state"])),
          ("النوع", r.get("kind", "")),
          ("المتجر", STORE)]
    return [kv for kv in s if kv[1]]


def device_page(r):
    t = ts_parts(r["ts"])
    depth, pre = 2, "../../"
    canon = "/prices/chargers/%s.html" % r["slug"]
    title = bp.fit_title("سعر %s في مصر | اشتري صح" % clean_name(r["ar"]))
    # The description carries the same name the h1 does, so the record, the title and the
    # description always name the item the same way.
    desc = ("سعر %s على %s %s جنيه، مقروء %s مع حالة التوفر وتاريخ قراءة السعر."
            % (clean_name(r["ar"]), STORE, egp(r["price"]), t["date"]))[:158]
    crumbs = [("الرئيسية", pre + "index.html", "/"), ("الأسعار", pre + "prices/", "/prices/"),
              ("شواحن وكابلات ومحولات", "", "/prices/chargers/"), (r["ar"], "", canon)]
    trail = " / ".join(('<a href="%s">%s</a>' % (h, n)) if h else n for n, h, _ in crumbs)
    prod = {"@context": "https://schema.org", "@type": "Product", "name": r["ar"]}
    # An unknown value means the key is absent, never a field whose text says "not published".
    if str(r["brand"]).strip() not in PLACEHOLDER_VALUES:
        prod["brand"] = {"@type": "Brand", "name": r["brand"]}
    prod["image"] = "https://ishtiri-sah.github.io/" + r["img"]["src"]
    # The offer says what the read said: an out-of-stock row is never published as InStock.
    avail_url = ("https://schema.org/InStock" if r["state"] == "متوفر"
                 else "https://schema.org/OutOfStock")
    prod["offers"] = {"@type": "Offer", "price": str(r["price"]),
                      "priceCurrency": "EGP", "url": r["url"],
                      "availability": avail_url,
                      "seller": {"@type": "Organization", "name": STORE}}
    ld = bp.ld_blocks(json.dumps(prod, ensure_ascii=False),
                      bp.ld_breadcrumb([(n, p) for n, _, p in crumbs]))
    img = r["img"]
    h1_name = clean_name(r["ar"])
    h = [head(title, desc, canon, depth, extra_ld=ld), header(depth, "الأسعار"),
         '<div class="wrap"><div class="simple">',
         '<span class="meta">%s</span>' % trail,
         "<h1>سعر %s في مصر</h1>" % h1_name,
         '<div class="meta">بقلم محمود صلاح | آخر تحديث %s</div>' % t["date"],
         # A page for something the store is not selling must say so before the price,
         # otherwise the price box reads as a live offer. Same wording as mark-unavailable.py.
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
         "<p>والموديل المتوافق مكتوب على صفحة المنتج، ولو مش منشور مش بنخترع موديل. "
         "والأدلة دي بتشرح الفرق: " +
         " · ".join('<a href="%s%s">%s</a>' % (pre, p.lstrip("/"), l) for p, l in GUIDES) + "</p>",
         '<div class="pstrip"><a href="./">كل شواحن وكابلات ومحولات بأسعارها</a><a href="%sprices/">قسم الأسعار</a></div>' % pre,
         "</div></div>", footer(depth),
         '<script>(function(){var t=document.getElementById("navtoggle");if(!t)return;document.addEventListener("click",function(e){if(!t.checked)return;if(!e.target.closest(".bar")){t.checked=false;}},true);window.addEventListener("pageshow",function(){t.checked=false;});})();</script>',
         "</body></html>"]
    return bp.iso_html("\n".join(h))


BANDS = [(0, 100, "أقل من 100 جنيه"), (100, 250, "من 100 لـ250 جنيه"),
         (250, 500, "من 250 لـ500 جنيه"), (500, 10 ** 9, "فوق 500 جنيه")]


def band_of(p):
    for lo, hi, lab in BANDS:
        if lo <= p < hi:
            return lab
    return BANDS[-1][2]


CATS = [("chargers", "شواحن", "أسعار شواحن الموبايل في مصر",
         "شواحن حائط وشواحن لاسلكية وشواحن عربية بسعرها المقروء من صفحة المنتج على رنين، مع تاريخ القراءة وحالة التوفر."),
        ("cables", "كابلات", "أسعار كابلات الشحن في مصر",
         "كابلات USB-C و Lightning و Micro USB بسعرها المقروء من صفحة المنتج على رنين، مع الطول والقدرة وتاريخ القراءة."),
        ("adapters-stations", "محولات ومحطات", "أسعار محولات ومحطات الشحن في مصر",
         "محولات ومحطات شحن لاسلكية وسبليترات بسعرها المقروء من صفحة المنتج على رنين، مع تاريخ القراءة.")]


def sub_index(rows, cat, label, title_s, desc_s):
    depth, pre = 3, "../../../"
    canon = "/prices/chargers/%s/" % cat
    items = sorted([r for r in rows if r["cat"] == cat], key=lambda r: r["price"])
    t = ts_parts(max(items, key=lambda r: r["ts"])["ts"])
    desc = (desc_s + " %d موديل، آخر قراءة %s." % (len(items), t["date"]))[:158]
    h = [head(title_s + " | اشتري صح", desc, canon, depth, extra_ld=bp.ld_breadcrumb(
        [("الرئيسية", "/"), ("الأسعار", "/prices/"), ("شواحن وكابلات", "/prices/chargers/"), (label, canon)])),
         header(depth, "الأسعار"),
         '<div class="wrap"><div class="simple">',
         '<span class="meta"><a href="%sindex.html">الرئيسية</a> / <a href="%sprices/">الأسعار</a> / '
         '<a href="%sprices/chargers/">شواحن وكابلات</a> / %s</span>' % (pre, pre, pre, label),
         "<h1>%s</h1>" % title_s,
         '<div class="meta">بقلم محمود صلاح | آخر تحديث %s</div>' % t["date"],
         "<p>%s</p>" % desc_s,
         '<table class="cmp"><thead><tr><th>الموديل</th><th>النوع</th><th>السعر</th>'
         '<th>التوفر</th><th>مقروء في</th></tr></thead><tbody>']
    for r in items:
        tt = ts_parts(r["ts"])
        h.append('<tr><td><a href="../../%s.html">%s</a></td><td>%s</td>'
                 '<td class="num">%s جنيه</td><td>%s</td><td>مقروء %s، %s %s</td></tr>'
                 % (r["slug"], bdi(r["ar"]), bdi(r.get("kind", "")), egp(r["price"]),
                    STATE.get(r["state"], r["state"]), tt["date"], tt["clock"], tt["half"]))
    h.append("</tbody></table>")
    h.append('<p class="updline">%d موديل في القايمة. السعر والتوفر من صفحة المنتج نفسها على رنين.</p>' % len(items))
    h.append('<div class="pstrip"><a href="%sprices/chargers/">كل الشواحن والكابلات</a>'
             '<a href="%sprices/">قسم الأسعار</a></div>' % (pre, pre))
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
        for cat, label, title_s, desc_s in CATS:
            d = os.path.join(OUT, cat)
            os.makedirs(d, exist_ok=True)
            open(os.path.join(d, "index.html"), "w", encoding="utf-8").write(
                sub_index(rows, cat, label, title_s, desc_s))
    print("chargers %s: %d pages + %d sub-indexes" % ("written" if APPLY else "would write", len(rows), len(CATS)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
