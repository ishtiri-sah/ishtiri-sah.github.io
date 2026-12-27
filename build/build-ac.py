#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Air-conditioner price pages: the section that sells hardest in Egyptian summer.

Reads build/data/audio-prices-2b.json (prices read off 2b.com.eg product pages, each
with its exact Cairo read time) and writes one page per unit under /prices/air-conditioners/
plus the section hub. Every page names its store in the price box, in the source line
and on the button, so a raneen/2B/samsung page never blurs into another.

Also injects the section and its model links into /prices/index.html (idempotent),
because that hub is rebuilt by build-prices.py.
"""

# FROZEN 2026-12-14: the published HTML is the source of truth. Running this builder
# rewrites live pages with a newer template (it drops the search script and the
# hub-depth/pstrip blocks), so it refuses to run unless ALLOW_REBUILD=1 is set on purpose.
import os as _os
if _os.environ.get('ALLOW_REBUILD') != '1':
    raise SystemExit('%s is frozen: the published HTML is the source. Set ALLOW_REBUILD=1 to rebuild on purpose.'
                     % _os.path.basename(__file__))
import importlib.util, json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("bp", os.path.join(HERE, "build-prices.py"))
bp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bp)

ROOT = bp.ROOT
egp, bdi, head, header, footer = bp.egp, bp.bdi, bp.head, bp.header, bp.footer

DATA = os.path.join(HERE, "data", "ac-prices-2b.json")
OUT = os.path.join(ROOT, "prices", "air-conditioners")
STORES = {"2B": ("2B", "2b.com.eg"), "raneen": ("رنين", "raneen.com")}
MONTHS = {1: "يناير", 2: "فبراير", 3: "مارس", 4: "أبريل", 5: "مايو", 6: "يونيو",
          7: "يوليو", 8: "أغسطس", 9: "سبتمبر", 10: "أكتوبر", 11: "نوفمبر", 12: "ديسمبر"}

GUIDES = [("/cat-home.html", "إزاي تختار تكييف"),
          ("/prices/appliances/", "أسعار الأجهزة المنزلية"),
          ("/prices/storage/", "أسعار التخزين والفلاشات")]


def ts_parts(ts):
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})", ts)
    y, mo, d, hh, mm, ss = (int(x) for x in m.groups())
    return dict(date=f"{d} {MONTHS[mo]} {y}", clock=f"{hh % 12 or 12}:{mm:02d}:{ss:02d}",
                half="صباحاً" if hh < 12 else "مساءً")


def spec_table(specs):
    return '<table class="cmp"><tbody>' + "".join(
        f"<tr><th>{bdi(k)}</th><td>{bdi(v)}</td></tr>" for k, v in specs) + "</tbody></table>"


def device_page(r):
    t = ts_parts(r["ts"])
    sname, sdom = STORES[r["store"]]
    depth = 2
    pre = "../" * depth
    canon = f"/prices/air-conditioners/{r['slug']}.html"
    title = f"سعر {r['ar']} في مصر | اشتري صح"
    title = bp.fit_title(title)
    desc = (f"سعر {r['ar']} على {sname} {egp(r['price'])} جنيه، مقروء {t['date']} "
            "مع المواصفات المنشورة وتاريخ قراءة السعر.")[:158]
    crumbs = [("الرئيسية", pre + "index.html", "/"), ("الأسعار", pre + "prices/", "/prices/"),
              ("تكييفات", "", "/prices/air-conditioners/"), (r["ar"], "", canon)]
    trail = " / ".join((f'<a href="{h}">{n}</a>' if h else n) for n, h, _ in crumbs)
    product_ld = json.dumps({"@context": "https://schema.org", "@type": "Product", "name": r["ar"],
                             "brand": {"@type": "Brand", "name": r["brand"]},
                             "offers": {"@type": "Offer", "price": str(r["price"]), "priceCurrency": "EGP",
                                        "url": r["url"], "seller": {"@type": "Organization", "name": sname}}},
                            ensure_ascii=False)
    ld = bp.ld_blocks(product_ld, bp.ld_breadcrumb([(n, p) for n, _, p in crumbs]))
    was = f' <span class="pold">قبل الخصم {egp(r["was"])} جنيه</span>' if r.get("was") else ""
    img = r["img"]
    h = [head(title, desc, canon, depth, extra_ld=ld), header(depth, "الأسعار"),
         '<div class="wrap"><div class="simple">',
         f'<span class="meta">{trail}</span>',
         f"<h1>سعر {r['ar']} في مصر</h1>",
         f'<div class="meta">بقلم محمود صلاح | آخر تحديث {t["date"]}</div>',
         f'<div class="pbx"><p class="plab">السعر على {sname}</p><p class="pnum">{egp(r["price"])} جنيه{was}</p>'
         f'<p class="psrc">مقروء {t["date"]} الساعة {t["clock"]} {t["half"]} بتوقيت القاهرة، من صفحة المنتج على {sdom}. '
         'ده السعر المعروض على الصفحة في اللحظة دي، وممكن يتغيّر بعدها بدقايق.</p>'
         f'<a class="pbtn" href="{r["url"]}" target="_blank" rel="noopener">شوف المنتج على {sname}</a></div>',
         f'<p class="updline">آخر تحديث للصفحة: {t["date"]}، {t["clock"]} {t["half"]} بتوقيت القاهرة.</p>',
         f"<p>{r['ar']} سعره {egp(r['price'])} جنيه على {sname}، والسعر ده مقروء {t['date']} الساعة "
         f"{t['clock']} {t['half']}. والمواصفات تحت منقولة من صفحة المنتج نفسها، وأي خانة مش منشورة مكتوب "
         "جنبها إنها مش منشورة.</p>",
         '<figure style="margin:18px 0;text-align:center">'
         f'<img src="{pre}{img["src"]}" width="{img["w"]}" height="{img["h"]}" alt="صورة {r["ar"]}" loading="lazy" '
         'style="max-width:100%;height:auto;max-height:420px;background:#fff;border:1px solid #e3e3e3;border-radius:12px;padding:10px">'
         f'<figcaption style="font-size:.85rem;color:#6b6b6b;margin-top:6px">{img["credit"]}. '
         f'<a href="{img["source"]}" target="_blank" rel="noopener">مصدر الصورة</a></figcaption></figure>',
         '<div class="sec-h"><h2>المواصفات المنشورة</h2></div>', spec_table(r["specs"]),
         '<div class="sec-h"><h2>قبل ما تحسم</h2></div>',
         "<p>السعر اللي فوق هو اللي كان على صفحة المنتج وقت القراءة، والمتجر بيغيّر أسعاره من غير إشعار، "
         "فالسعر اللي بتحسم بيه هو اللي هتلاقيه على الصفحة يوم الشراء. والصفحة دي مش عرض بيع، "
         "هي سجل لسعر مقروء بتاريخه.</p>",
         "<p>والسعر لوحده مش بيقولك يناسبك ولا لأ. اللي بيفرق فعلاً: " +
         " · ".join(f'<a href="{pre}{p.lstrip("/")}">{l}</a>' for p, l in GUIDES) + "</p>",
         f'<div class="pstrip"><a href="./">كل التكييفات بأسعارها</a>'
         f'<a href="{pre}prices/">قسم الأسعار</a></div>',
         "</div></div>", footer(depth),
         '<script>(function(){var t=document.getElementById("navtoggle");if(!t)return;document.addEventListener("click",function(e){if(!t.checked)return;if(!e.target.closest(".bar")){t.checked=false;}},true);window.addEventListener("pageshow",function(){t.checked=false;});})();</script>',
         "</body></html>"]
    return bp.iso_html("\n".join(h))



BANDS = [(0, 25000, "أقل من 25 ألف جنيه"), (25000, 50000, "من 25 لـ50 ألف جنيه"),
         (50000, 75000, "من 50 لـ75 ألف جنيه"), (75000, 10 ** 9, "فوق 75 ألف جنيه")]


def band_of(p):
    for lo, hi, lab in BANDS:
        if lo <= p < hi:
            return lab
    return BANDS[-1][2]


def hub_page(rows):
    """The section hub: every laptop we hold a dated price for, grouped by what it
    costs, with the store and the read date on every row."""
    depth = 2
    pre = "../" * depth
    canon = "/prices/air-conditioners/"
    t = ts_parts(max(rows, key=lambda r: r["ts"])["ts"])
    title = "أسعار التكييفات في مصر بتاريخها | اشتري صح"
    desc = (f"أسعار {len(rows)} تكييف في مصر، كل سعر مقروء من صفحة المنتج على 2B "
            f"في {t['date']}، مع المواصفات المنشورة وتاريخ كل قراءة.")[:158]
    h = [head(title, desc, canon, depth, extra_ld=bp.ld_breadcrumb(
        [("الرئيسية", "/"), ("الأسعار", "/prices/"), ("تكييفات", canon)])),
         header(depth, "الأسعار"),
         '<div class="wrap"><div class="simple">',
         f'<span class="meta"><a href="{pre}index.html">الرئيسية</a> / <a href="{pre}prices/">الأسعار</a> / تكييفات</span>',
         "<h1>أسعار التكييفات في مصر</h1>",
         f'<div class="meta">بقلم محمود صلاح | آخر تحديث {t["date"]}</div>',
         "<p>الصفحة دي قايمة أسعار مش مقال: كل تكييف بسعره المقروء من صفحة المنتج عند التاجر، "
         "وجنبه المتجر والتاريخ والوقت اللي اتقرأ فيه السعر، والمواصفات اللي الصفحة نفسها منشوراها. "
         "مفيش سعر هنا من غير تاريخ، وأي خانة مش منشورة مكتوب جنبها إنها مش منشورة.</p>",
         "<p>الأسعار دي سعر الصفحة في لحظة القراءة، مش أرخص سعر في السوق، والمتجر بيغيّر أسعاره من غير إشعار.</p>"]
    for lo, hi, lab in BANDS:
        items = sorted([r for r in rows if band_of(r["price"]) == lab], key=lambda r: r["price"])
        if not items:
            continue
        h.append(f'<div class="sec-h"><h2>{lab}</h2></div>')
        h.append('<table class="cmp"><thead><tr><th>التكييف</th><th>المتجر</th><th>القدرة والنوع والضمان</th>'
                 '<th>السعر</th><th>مقروء في</th></tr></thead><tbody>')
        for r in items:
            tt = ts_parts(r["ts"])
            vals = dict(r["specs"])
            summ = " · ".join(bdi(vals[k]) for k in ("القدرة", "النوع", "الضمان") if vals.get(k))
            h.append(f'<tr><td><a href="{r["slug"]}.html">{bdi(r["ar"])}</a></td>'
                     f'<td>{STORES[r["store"]][0]}</td><td>{summ}</td>'
                     f'<td class="num">{egp(r["price"])} جنيه</td><td>{tt["date"]}، {tt["clock"]} {tt["half"]}</td></tr>')
        h.append("</tbody></table>")
    h.append(f'<p class="updline">{len(rows)} منتج في القايمة. السعر والمواصفات من صفحة المنتج نفسها عند التاجر المكتوب جنبه.</p>')
    h.append('<div class="sec-h"><h2>قبل ما تشتري تكييف</h2></div>')
    h.append("<p>السعر مش أول حاجة تحسمها. القدرة بالحصان على مساحة الأوضة، ونوع التكييف (سبليت ولا شباك)، "
             "وهل هو تبريد بس ولا تبريد وتسخين، وإنفرتر ولا عادي، والضمان المنشور، هم اللي بيفرقوا بعد كده. الأدلة دي بتشرح الفرق: "
             + " · ".join(f'<a href="{pre}{p.lstrip("/")}">{l}</a>' for p, l in GUIDES) + "</p>")
    h.append(f'<div class="pstrip"><a href="{pre}prices/">قسم الأسعار</a>'
             f'<a href="{pre}prices/appliances/">أسعار الأجهزة المنزلية</a>'
             f'<a href="{pre}prices/mobiles/">أسعار الموبايلات</a></div>')
    h.append("</div></div>")
    h.append(footer(depth))
    h.append('<script>(function(){var t=document.getElementById("navtoggle");if(!t)return;document.addEventListener("click",function(e){if(!t.checked)return;if(!e.target.closest(".bar")){t.checked=false;}},true);window.addEventListener("pageshow",function(){t.checked=false;});})();</script>')
    h.append("</body></html>")
    return bp.iso_html("\n".join(h))


def inject_prices_index(rows):
    """Put the laptops section on /prices/ with its own strip: a laptop is not a home
    appliance, so it does not go in the appliance strips."""
    p = os.path.join(ROOT, "prices", "index.html")
    s = open(p, encoding="utf-8").read()
    if rows[0]["slug"] in s:
        print("prices/index.html already lists the air-conditioner section")
        return
    links = "".join(f'<a href="air-conditioners/{r["slug"]}.html">{r["ar"].split("،")[0]}</a>' for r in rows)
    block = ('<div class="sec-h"><h2>تكييفات بأسعارها</h2></div>'
             '<div class="pstrip"><a href="air-conditioners/">كل التكييفات في مصر</a></div>'
             '<div class="sec-h"><h2>كل تكييف بسعره</h2></div>'
             '<div class="pstrip">' + links + '</div>')
    anchor = '<div class="sec-h"><h2>كل موديل موبايل على حدة</h2></div>'
    if anchor not in s:
        print("prices/index.html: mobiles heading not found")
        return
    s = s.replace(anchor, block + anchor, 1)
    open(p, "w", encoding="utf-8").write(s)
    print("prices/index.html: AC section + model links added")


def main():
    rows = json.load(open(DATA, encoding="utf-8"))["rows"]
    os.makedirs(OUT, exist_ok=True)
    for r in rows:
        open(os.path.join(OUT, r["slug"] + ".html"), "w", encoding="utf-8").write(device_page(r))
        print("wrote prices/air-conditioners/%s.html" % r["slug"])
    open(os.path.join(OUT, "index.html"), "w", encoding="utf-8").write(hub_page(rows))
    print("wrote prices/air-conditioners/index.html")
    inject_prices_index(rows)


if __name__ == "__main__":
    main()
