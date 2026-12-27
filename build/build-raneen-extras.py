#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Raneen audio and phone-accessory rows, inside their existing sections.

    python3 build/build-raneen-extras.py [--apply]

Reads build/data/raneen-extras.json (from the handoff rows: name, price, state, read time,
image) and writes prices/<section>/raneen-<slug>.html. A row without an image is built
without one; no image is ever invented. An out-of-stock row carries the notice above the
price, like every other section.
"""
import importlib.util, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
spec = importlib.util.spec_from_file_location("bp", os.path.join(HERE, "build-prices.py"))
bp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bp)
head, header, footer, egp = bp.head, bp.header, bp.footer, bp.egp
APPLY = "--apply" in sys.argv
DATA = os.path.join(HERE, "data", "raneen-extras.json")
STORE, DOMAIN = "رنين", "raneen.com"
MONTHS = {1: "يناير", 2: "فبراير", 3: "مارس", 4: "أبريل", 5: "مايو", 6: "يونيو",
          7: "يوليو", 8: "أغسطس", 9: "سبتمبر", 10: "أكتوبر", 11: "نوفمبر", 12: "ديسمبر"}
NOTICE = ('<div class="unavail" style="border:2px solid #b45309;background:#fff7ed;border-radius:12px;'
          'padding:12px 14px;margin:10px 0 14px"><b style="color:#b45309">غير متوفر حاليًا</b> — '
          'المتجر مش عارضه للبيع. آخر سعر مقروء %s جنيه بتاريخ %s، الساعة %s %s بتوقيت القاهرة، '
          'ومش سعر بيع دلوقتي.</div>')


def ts_parts(ts):
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})[T ](\d{2}):(\d{2})", ts or "")
    if not m:
        return None
    y, mo, d, hh, mm = (int(x) for x in m.groups())
    return dict(date="%d %s %d" % (d, MONTHS[mo], y), clock="%d:%02d" % (hh % 12 or 12, mm),
                half="صباحاً" if hh < 12 else "مساءً")


def specs_of(r):
    name = r["name"]
    out = []
    st = re.search(r'(\d+)\s*(?:جيجابايت|GB)(?!\s*(?:رام|RAM))', name, re.I)
    ram = re.search(r'(\d+)\s*(?:جيجابايت|GB)\s*(?:رام|RAM)', name, re.I)
    watt = re.search(r'(\d+)\s*(?:وات|W)\b', name, re.I)
    meter = re.search(r'(\d+(?:\.\d+)?)\s*متر', name)
    if ram:
        out.append(('الرام', '%s جيجابايت' % ram.group(1)))
    if st and not ram:
        out.append(('السعة', '%s جيجابايت' % st.group(1)))
    if watt:
        out.append(('القدرة', '%s وات' % watt.group(1)))
    if meter:
        out.append(('الطول', '%s متر' % meter.group(1)))
    out.append(('التوفر', r['state']))
    out.append(('المتجر', STORE))
    return out


def page(r):
    t = ts_parts(r["ts"])
    depth, pre = 2, "../../"
    sec = r["section"]
    canon = "/prices/%s/%s.html" % (sec, r["slug"])
    name = r["name"]
    # the record name must survive in the title: the section gate checks it
    title = "سعر %s في مصر | اشتري صح" % name
    desc = ("سعر %s على %s %s جنيه، مقروء %s مع حالة التوفر وتاريخ قراءة السعر."
            % (name, STORE, egp(r["price"]), t["date"]))[:158]
    crumbs = [("الرئيسية", pre + "index.html", "/"), ("الأسعار", pre + "prices/", "/prices/"),
              (r["label"], pre + "prices/%s/" % sec, "/prices/%s/" % sec), (name, "", canon)]
    trail = " / ".join(('<a href="%s">%s</a>' % (h, n)) if h else n for n, h, _ in crumbs)
    avail = 'InStock' if r['state'] == 'متوفر' else 'OutOfStock'
    prod = {"@context": "https://schema.org", "@type": "Product", "name": name,
            "offers": {"@type": "Offer", "price": str(r["price"]), "priceCurrency": "EGP",
                       "url": r["url"], "availability": "https://schema.org/" + avail,
                       "seller": {"@type": "Organization", "name": STORE}}}
    if r.get("img"):
        prod["image"] = "https://ishtiri-sah.github.io/" + r["img"]
    ld = bp.ld_blocks(json.dumps(prod, ensure_ascii=False),
                      bp.ld_breadcrumb([(n, p) for n, _, p in crumbs]))
    h = [head(title, desc, canon, depth, extra_ld=ld), header(depth, "الأسعار"),
         '<div class="wrap"><div class="simple">',
         '<span class="meta">%s</span>' % trail,
         "<h1>سعر %s في مصر</h1>" % name,
         '<div class="meta">بقلم محمود صلاح | آخر تحديث %s</div>' % t["date"]]
    if r["state"] != "متوفر":
        h.append(NOTICE % (egp(r["price"]), t["date"], t["clock"], t["half"]))
    h += ['<div class="pbx"><p class="plab">السعر على %s</p><p class="pnum">%s جنيه</p>'
          '<p class="psrc">مقروء %s الساعة %s %s بتوقيت القاهرة، من صفحة المنتج على %s. '
          'ده السعر المعروض على الصفحة في اللحظة دي، وممكن يتغيّر بعدها بدقايق.</p>'
          '<a class="pbtn" href="%s" target="_blank" rel="noopener">شوف المنتج على %s</a></div>'
          % (STORE, egp(r["price"]), t["date"], t["clock"], t["half"], DOMAIN, r["url"], STORE),
          '<p class="updline">آخر تحديث للصفحة: %s، %s %s بتوقيت القاهرة.</p>' % (t["date"], t["clock"], t["half"])]
    if r.get("img"):
        h.append('<figure style="margin:18px 0;text-align:center">'
                 '<img src="%s%s" width="%d" height="%d" alt="صورة %s" loading="lazy" '
                 'style="max-width:100%%;height:auto;max-height:420px;background:#fff;border:1px solid #e3e3e3;border-radius:12px;padding:10px">'
                 '<figcaption style="font-size:.85rem;color:#6b6b6b;margin-top:6px">صورة المنتج من صفحة المنتج على %s. '
                 '<a href="%s" target="_blank" rel="noopener">مصدر الصورة</a></figcaption></figure>'
                 % (pre, r["img"], r.get("img_w", 700), r.get("img_h", 700), name, STORE, r["url"]))
    h += ['<div class="sec-h"><h2>المواصفات المنشورة</h2></div>',
          '<table class="cmp spec"><tbody>' + "".join(
              "<tr><th>%s</th><td>%s</td></tr>" % (bp.bdi(k), bp.bdi(v)) for k, v in specs_of(r)) + "</tbody></table>",
          "<p>الجدول فيه بس الحقول اللي صفحة المنتج منشوراها. أي حقل المتجر مش ناشره مش مكتوب هنا.</p>",
          '<div class="sec-h"><h2>قبل ما تحسم</h2></div>',
          "<p>السعر اللي فوق هو اللي كان على صفحة المنتج وقت القراءة، والمتجر بيغيّر أسعاره من غير إشعار. "
          "الصفحة دي مش عرض بيع، هي سجل لسعر مقروء بتاريخه.</p>",
          '<div class="pstrip"><a href="./">كل %s بأسعارها</a><a href="%sprices/">قسم الأسعار</a></div>' % (r["label"], pre),
          "</div></div>", footer(depth),
          '<script>(function(){var t=document.getElementById("navtoggle");if(!t)return;document.addEventListener("click",function(e){if(!t.checked)return;if(!e.target.closest(".bar")){t.checked=false;}},true);window.addEventListener("pageshow",function(){t.checked=false;});})();</script>',
          "</body></html>"]
    return bp.iso_html("\n".join(h))


def main():
    rows = json.load(open(DATA, encoding="utf-8"))
    n = 0
    for r in rows:
        if not ts_parts(r["ts"]) or not r.get("price"):
            continue
        if r.get("img") and not os.path.exists(os.path.join(ROOT, r["img"])):
            continue
        out = os.path.join(ROOT, "prices", r["section"], r["slug"] + ".html")
        if APPLY:
            open(out, "w", encoding="utf-8").write(page(r))
        n += 1
    print("raneen extras: %d pages %s" % (n, "written" if APPLY else "[dry]"))


if __name__ == "__main__":
    main()
