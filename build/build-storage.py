#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build the water-heater part of the price section.

Reads build/data/storage-prices.json (prices read off raneen.com product pages, each
with its exact Cairo read time) and writes:

  /prices/storage/                  hub, lists the three sections
  /prices/storage/<cat>/            one page per section
  /prices/storage/<cat>/<slug>.html one page per product

Every price page carries the same shape as the appliance price pages: breadcrumb +
BreadcrumbList, Product with the read offer, the "مقروء … الساعة …" line, the
published-specs table, and links to the buying guides. A spec the merchant page does
not publish is written as not published, never guessed.

Also injects the storage section into /prices/index.html (idempotent).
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

ROOT, SITE = bp.ROOT, bp.SITE
egp, bdi, head, header, footer = bp.egp, bp.bdi, bp.head, bp.header, bp.footer

DATA = os.path.join(HERE, "data", "storage-prices.json")
BASE = os.path.join(ROOT, "prices", "storage")

GUIDES = [("p10.html", "فلاشة وهارد SSD: السرعة الحقيقية"),
          ("p84.html", "بطاقة ذاكرة microSD: السرعة والسعة"),
          ("c13.html", "فلاشات USB في مصر: سرعة ومتانة وسعر")]

STORES = {"raneen": ("رنين", "raneen.com"), "2B": ("2B", "2b.com.eg")}


def store_of(r):
    return STORES.get(r.get("store") or "raneen", STORES["raneen"])


MONTHS = {1: "يناير", 2: "فبراير", 3: "مارس", 4: "أبريل", 5: "مايو", 6: "يونيو",
          7: "يوليو", 8: "أغسطس", 9: "سبتمبر", 10: "أكتوبر", 11: "نوفمبر", 12: "ديسمبر"}


def ts_parts(ts):
    """Exact Cairo read time, seconds included, because the merchant's price moved
    between two reads minutes apart."""
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})", ts)
    y, mo, d, hh, mm, ss = (int(x) for x in m.groups())
    h12 = hh % 12 or 12
    return dict(date=f"{d} {MONTHS[mo]} {y}", clock=f"{h12}:{mm:02d}:{ss:02d}",
                half="صباحاً" if hh < 12 else "مساءً")




def spec_table(specs):
    rows = "".join(f"<tr><th>{bdi(k)}</th><td>{bdi(v)}</td></tr>" for k, v in specs)
    return f'<table class="cmp"><tbody>{rows}</tbody></table>'


def device_page(r, cats):
    t = ts_parts(r["ts"])
    cat_label = cats[r["cat"]]
    canon = f"/prices/storage/{r['cat']}/{r['slug']}.html"
    depth = 3
    pre = "../" * depth
    title = bp.fit_title(f"سعر {r['ar']} في مصر | اشتري صح")
    sname, sdom = store_of(r)
    desc = (f"سعر {r['ar']} على {sname} {egp(r['price'])} جنيه، مقروء {t['date']} "
            "مع المواصفات المنشورة وتاريخ قراءة السعر.")[:158]
    crumbs = [
        ("الرئيسية", pre + "index.html", "/"),
        ("الأسعار", pre + "prices/", "/prices/"),
        ("تخزين وملفات", pre + "prices/storage/", "/prices/storage/"),
        (cat_label, "../", f"/prices/storage/{r['cat']}/"),
        (r["ar"], "", canon),
    ]
    trail = " / ".join((f'<a href="{href}">{name}</a>' if href else name) for name, href, _ in crumbs)
    product_ld = json.dumps({"@context": "https://schema.org", "@type": "Product", "name": r["ar"],
                             "brand": {"@type": "Brand", "name": r["brand"]},
                             "offers": {"@type": "Offer", "price": str(r["price"]), "priceCurrency": "EGP",
                                        "url": r["url"], "seller": {"@type": "Organization", "name": sname}}},
                            ensure_ascii=False)
    ld = bp.ld_blocks(product_ld, bp.ld_breadcrumb([(n, p) for n, _, p in crumbs]))
    was = (f' <span class="pold">قبل الخصم {egp(r["was"])} جنيه</span>' if r.get("was") else "")
    h = [head(title, desc, canon, depth, extra_ld=ld),
         header(depth, "الأسعار"),
         '<div class="wrap"><div class="simple">',
         f'<span class="meta">{trail}</span>',
         f"<h1>سعر {r['ar']} في مصر</h1>",
         f'<div class="meta">بقلم محمود صلاح | آخر تحديث {t["date"]}</div>',
         f'<div class="pbx"><p class="plab">السعر على {sname}</p><p class="pnum">{egp(r["price"])} جنيه{was}</p>'
         f'<p class="psrc">مقروء {t["date"]} الساعة {t["clock"]} {t["half"]} بتوقيت القاهرة، من صفحة المنتج على {sdom}. '
         'ده السعر المعروض على الصفحة في اللحظة دي، وممكن يتغيّر بعدها بدقايق.</p>'
         f'<a class="pbtn" href="{r["url"]}" target="_blank" rel="noopener">شوف المنتج على {sname}</a></div>',
         f'<p class="updline">آخر تحديث للصفحة: {t["date"]}، {t["clock"]} {t["half"]} بتوقيت القاهرة.</p>',
         f"<p>{r['ar']} سعره {egp(r['price'])} جنيه على {sname}، والسعر ده مقروء {t['date']} الساعة {t['clock']} {t['half']}. "
         "والمواصفات تحت منقولة من صفحة المنتج نفسها، وأي خانة مش منشورة مكتوب جنبها إنها مش منشورة.</p>"]
    img = r.get("img")
    if img:
        h.append('<figure style="margin:18px 0;text-align:center">'
                 f'<img src="{pre}{img["src"]}" width="{img["w"]}" height="{img["h"]}" alt="صورة {r["ar"]}" loading="lazy" '
                 'style="max-width:100%;height:auto;max-height:420px;background:#fff;border:1px solid #e3e3e3;border-radius:12px;padding:10px">'
                 f'<figcaption style="font-size:.85rem;color:#6b6b6b;margin-top:6px">{img["credit"]}. '
                 f'<a href="{img["source"]}" target="_blank" rel="noopener">مصدر الصورة</a></figcaption></figure>')
    if r.get("avail"):
        h.append('<p class="updline"><b>موقوف حالياً:</b> ' + r["avail"] +
                 ' السعر اللي فوق هو آخر سعر مقروء، والمنتج مش متاح للطلب من ' + store_of(r)[0] + ' دلوقتي. '
                 'سايبينه على الصفحة عشان السعر بتاريخه يفضل مسجّل.</p>')
    h += ['<div class="sec-h"><h2>المواصفات المنشورة</h2></div>',
          spec_table(r["specs"]),
          '<div class="sec-h"><h2>قبل ما تحسم</h2></div>',
          "<p>السعر اللي فوق هو اللي كان على صفحة المنتج وقت القراءة، والمتجر بيغيّر أسعاره من غير إشعار، "
          "فالسعر اللي بتحسم بيه هو اللي هتلاقيه على الصفحة يوم الشراء. والصفحة دي مش عرض بيع، "
          "هي سجل لسعر مقروء بتاريخه.</p>",
          "<p>والسعر لوحده مش بيقولك يناسبك ولا لأ. اللي بيفرق فعلاً في اختيار وحدة التخزين مرتب هنا: "
          + " · ".join(f'<a href="{pre}{href}">{label}</a>' for href, label in GUIDES) + "</p>",
          f'<div class="pstrip"><a href="../">{cat_label}</a>'
          f'<a href="{pre}prices/storage/">كل التخزين</a>'
          f'<a href="{pre}prices/">قسم الأسعار</a></div>',
          "</div></div>", footer(depth),
          '<script>(function(){var t=document.getElementById("navtoggle");if(!t)return;document.addEventListener("click",function(e){if(!t.checked)return;if(!e.target.closest(".bar")){t.checked=false;}},true);window.addEventListener("pageshow",function(){t.checked=false;});})();</script>',
          "</body></html>"]
    return bp.iso_html("\n".join(h))


def category_page(cat, label, rows):
    depth = 3  # الصفحة في /prices/storage/<cat>/ فمحتاجة 3 مستويات لفوق
    pre = "../" * depth
    canon = f"/prices/storage/{cat}/"
    items = sorted(rows, key=lambda r: r["price"])
    latest = max(items, key=lambda r: r["ts"])
    t = ts_parts(latest["ts"])
    title = bp.fit_title(f"{label} في مصر: أسعار بتاريخها | اشتري صح")
    desc = (f"أسعار {label} في مصر: {len(items)} {'منتج' if len(items) == 1 else 'منتجات'} بسعرها المقروء من صفحة المنتج "
            f"في {t['date']}، مع المواصفات وتاريخ كل قراءة.")[:158]
    h = [head(title, desc, canon, depth, extra_ld=bp.ld_breadcrumb(
        [("الرئيسية", "/"), ("الأسعار", "/prices/"), ("تخزين وملفات", "/prices/storage/"), (label, canon)])),
         header(depth, "الأسعار"),
         '<div class="wrap"><div class="simple">',
         f'<span class="meta"><a href="{pre}index.html">الرئيسية</a> / <a href="{pre}prices/">الأسعار</a> / '
         f'<a href="../">تخزين وملفات</a> / {label}</span>',
         f"<h1>{label} في مصر: أسعار بتاريخها</h1>",
         f'<div class="meta">بقلم محمود صلاح | آخر تحديث {t["date"]}</div>',
         "<p>القايمة دي أسعار مش مقال: كل وحدة تخزين بسعرها المقروء من صفحة المنتج عند التاجر، ومكتوب جنب كل واحد "
         "المتجر اللي اتقرأ منه (رنين أو 2B)، وجنبها المواصفات المنشورة "
         "والتاريخ والوقت اللي اتقرأ فيه السعر. مفيش سعر هنا من غير تاريخ.</p>",
         '<table class="cmp"><thead><tr><th>المنتج</th><th>المتجر</th><th>أهم المواصفات</th><th>السعر</th><th>مقروء في</th></tr></thead><tbody>']
    for r in items:
        rt = ts_parts(r["ts"])
        summ = " · ".join(v for k, v in r["specs"] if k in ("النوع", "السعة", "القدرة", "الضمان"))
        off = ' <b>(موقوف)</b>' if r.get("avail") else ''
        h.append(f'<tr><td><a href="{r["slug"]}.html">{r["ar"]}</a>{off}</td><td>{store_of(r)[0]}</td><td>{bdi(summ)}</td>'
                 f'<td class="num">{egp(r["price"])} جنيه</td><td>{rt["date"]}، {rt["clock"]} {rt["half"]}</td></tr>')
    h.append("</tbody></table>")
    off = [r for r in items if r.get("avail")]
    h.append(f'<p class="updline">{len(items)} {"منتج" if len(items) == 1 else "منتجات"} في القايمة، '
             f'منهم {len(off)} موقوف (مكتوب عليه «موقوف» وكانت صفحته بتقول Out of stock وقت القراءة). '
             'السعر والمواصفات من صفحة المنتج نفسها عند التاجر المكتوب جنبه.</p>')
    h.append('<div class="sec-h"><h2>قبل ما تشتري وحدة تخزين</h2></div>')
    h.append("<p>السعر مش أول حاجة تحسمها. السعة، والواجهة (USB-A ولا USB-C)، وسرعة القراءة والكتابة المنشورة، "
             "والضمان المكتوب على الصفحة، هم اللي بيفرقوا بعد كده. الأدلة دي بتشرح كل واحدة: "
             + " · ".join(f'<a href="{pre}{href}">{label}</a>' for href, label in GUIDES) + "</p>")
    h.append(f'<div class="pstrip"><a href="../">كل التخزين</a>'
             f'<a href="{pre}prices/">قسم الأسعار</a></div>')
    h.append("</div></div>")
    h.append(footer(depth))
    h.append('<script>(function(){var t=document.getElementById("navtoggle");if(!t)return;document.addEventListener("click",function(e){if(!t.checked)return;if(!e.target.closest(".bar")){t.checked=false;}},true);window.addEventListener("pageshow",function(){t.checked=false;});})();</script>')
    h.append("</body></html>")
    return bp.iso_html("\n".join(h))


def hub_page(cats, rows):
    depth = 2
    pre = "../" * depth
    canon = "/prices/storage/"
    latest = max(rows, key=lambda r: r["ts"])
    t = ts_parts(latest["ts"])
    title = bp.fit_title("أسعار التخزين والفلاشات في مصر بتاريخها | اشتري صح")
    desc = (f"أسعار التخزين والفلاشات في مصر: {len(rows)} وحدة تخزين، كل سعر مقروء من صفحة المنتج "
            f"بتاريخه ووقته، مع المواصفات المنشورة.")[:158]
    h = [head(title, desc, canon, depth, extra_ld=bp.ld_breadcrumb(
        [("الرئيسية", "/"), ("الأسعار", "/prices/"), ("تخزين وملفات", canon)])),
         header(depth, "الأسعار"),
         '<div class="wrap"><div class="simple">',
         f'<span class="meta"><a href="{pre}index.html">الرئيسية</a> / <a href="{pre}prices/">الأسعار</a> / '
         f'تخزين وملفات</span>',
         "<h1>أسعار التخزين والفلاشات في مصر بتاريخها</h1>",
         f'<div class="meta">بقلم محمود صلاح | آخر تحديث {t["date"]}</div>',
         "<p>التخزين هنا مقسوم زي ما الناس بتدور عليه: فلاشات USB، وكروت microSD، وSSD وهارد خارجي. "
         "كل سعر مكتوب جنبه المتجر واليوم والساعة اللي اتقرأ فيهم من صفحة المنتج (رنين أو 2B)، "
         "والمواصفات من نفس الصفحة، وأي خانة مش منشورة مكتوب إنها مش منشورة.</p>"]
    h.append('<div class="sec-h"><h2>الأقسام</h2></div>')
    h.append('<div class="grid">')
    for cat, label in cats.items():
        items = [r for r in rows if r["cat"] == cat]
        if not items:
            continue
        live = [r for r in items if not r.get("avail")] or items
        low = min(live, key=lambda r: r["price"])
        h.append('<article class="card"><div class="b"><span class="lab">أسعار</span>'
                 f'<h3><a href="{cat}/">{label}</a></h3>'
                 f'<p>{len(items)} {"منتج" if len(items) == 1 else "منتجات"}، وأرخص المتوفر منهم {egp(low["price"])} جنيه.</p>'
                 '<div class="tier">سعر بتاريخ قراءته</div></div></article>')
    h.append('</div>')
    h.append('<div class="sec-h"><h2>إزاي بنقرأ السعر</h2></div>')
    h.append("<p>بنفتح صفحة المنتج عند التاجر، ونسجّل السعر المعروض عليها في اللحظة دي بالتاريخ والساعة. "
             "مفيش سعر على الموقع من غير تاريخ قراءة، ومفيش رقم بنقدّره. "
             "ولو الصفحة مش ناشرة خانة من المواصفات، بنكتب إنها مش منشورة بدل ما نخمّنها.</p>")
    h.append("<p>والأسعار بتتغيّر بين قراءة وقراءة على نفس الموقع، عشان كده كل صفحة بتقول وقت قراءتها بالظبط، "
             "والرقم اللي بتحسم بيه هو اللي هتلاقيه على صفحة المنتج يوم الشراء.</p>")
    h.append(f'<p>قبل ما تختار، اقرأ: ' + " · ".join(f'<a href="{pre}{href}">{label}</a>' for href, label in GUIDES) + "</p>")
    h.append(f'<div class="pstrip"><a href="{pre}prices/appliances/">كل الأجهزة المنزلية</a>'
             f'<a href="{pre}prices/models/">فهرس كل الموديلات</a><a href="{pre}prices/">قسم الأسعار</a></div>')
    h.append("</div></div>")
    h.append(footer(depth))
    h.append('<script>(function(){var t=document.getElementById("navtoggle");if(!t)return;document.addEventListener("click",function(e){if(!t.checked)return;if(!e.target.closest(".bar")){t.checked=false;}},true);window.addEventListener("pageshow",function(){t.checked=false;});})();</script>')
    h.append("</body></html>")
    return bp.iso_html("\n".join(h))


LAST_DATE = "11 ديسمبر 2026"


def inject_prices_index(rows):
    """Add the storage section and its model pages to /prices/, idempotently."""
    p = os.path.join(ROOT, "prices", "index.html")
    s = open(p, encoding="utf-8").read()
    changed = False
    if 'storage/"' not in s:
        m = re.search(r'(<h2>أقسام الأجهزة المنزلية</h2></div>\s*<div class="pstrip">)(.*?)(</div>)', s, re.S)
        if m:
            s = s[:m.start(3)] + '<a href="storage/">تخزين وملفات بأسعارها</a>' + s[m.end(2):]
            changed = True
    if 'storage/usb/' not in s:
        links = "".join(f'<a href="storage/{r["cat"]}/{r["slug"]}.html">{r["ar"]}</a>' for r in rows)
        blk = ('<div class="sec-h"><h2>كل أسعار التخزين والفلاشات</h2></div>'
               f'<div class="pstrip">{links}</div>')
        m = re.search(r'<div class="sec-h" id="all-appliances">', s)
        if m:
            s = s[:m.start()] + blk + s[m.start():]
            changed = True
    if changed:
        open(p, "w", encoding="utf-8").write(s)
        print("prices/index.html: storage section added")
    else:
        print("prices/index.html already lists storage")


def main():
    data = json.load(open(DATA, encoding="utf-8"))
    cats, rows = data["cats"], data["rows"]
    os.makedirs(BASE, exist_ok=True)
    for r in rows:
        d = os.path.join(BASE, r["cat"])
        os.makedirs(d, exist_ok=True)
        open(os.path.join(d, r["slug"] + ".html"), "w", encoding="utf-8").write(device_page(r, cats))
        print("wrote", f"prices/storage/{r['cat']}/{r['slug']}.html")
    for cat, label in cats.items():
        items = [r for r in rows if r["cat"] == cat]
        if not items:
            continue
        d = os.path.join(BASE, cat)
        os.makedirs(d, exist_ok=True)
        open(os.path.join(d, "index.html"), "w", encoding="utf-8").write(category_page(cat, label, items))
        print("wrote", f"prices/storage/{cat}/index.html")
    open(os.path.join(BASE, "index.html"), "w", encoding="utf-8").write(hub_page(cats, rows))
    print("wrote prices/storage/index.html")
    inject_prices_index(rows)


if __name__ == "__main__":
    main()
