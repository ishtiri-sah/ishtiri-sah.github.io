#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build the water-heater part of the price section.

Reads build/data/water-heaters.json (prices read off raneen.com product pages, each
with its exact Cairo read time) and writes:

  /prices/appliances/heaters/                 hub, lists the five sections
  /prices/appliances/heaters/<cat>/           one page per section
  /prices/appliances/heaters/<cat>/<slug>.html one page per model

Every price page carries the same shape as the appliance price pages: breadcrumb +
BreadcrumbList, Product with the read offer, the "مقروء … الساعة …" line, the
published-specs table, and links to the buying guides. A spec the merchant page does
not publish is written as not published, never guessed.

Also injects the heaters block into /prices/appliances/index.html (idempotent), because
that file is rewritten by build-appliances.py.
"""
import importlib.util, json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("bp", os.path.join(HERE, "build-prices.py"))
bp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bp)

ROOT, SITE = bp.ROOT, bp.SITE
egp, bdi, head, header, footer = bp.egp, bp.bdi, bp.head, bp.header, bp.footer

DATA = os.path.join(HERE, "data", "water-heaters.json")
BASE = os.path.join(ROOT, "prices", "appliances", "heaters")

GUIDES = [("p21.html", "سخان مياه كهربائي: كام لتر تحتاج"),
          ("p23.html", "سخان غاز ولا سخان كهربائي"),
          ("p69.html", "سخان غاز 6 لتر: الضغط والإشعال")]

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


def fit_title(t, limit=62):
    return t if len(t) <= limit else t[:limit - 1].rstrip() + "…"


def spec_table(specs):
    rows = "".join(f"<tr><th>{bdi(k)}</th><td>{bdi(v)}</td></tr>" for k, v in specs)
    return f'<table class="cmp"><tbody>{rows}</tbody></table>'


def device_page(r, cats):
    t = ts_parts(r["ts"])
    cat_label = cats[r["cat"]]
    canon = f"/prices/appliances/heaters/{r['cat']}/{r['slug']}.html"
    depth = 4
    pre = "../" * depth
    title = fit_title(f"سعر {r['ar']} في مصر | اشتري صح")
    desc = (f"سعر {r['ar']} على رنين {egp(r['price'])} جنيه، مقروء {t['date']} "
            "مع المواصفات المنشورة وتاريخ قراءة السعر.")[:158]
    crumbs = [
        ("الرئيسية", pre + "index.html", "/"),
        ("الأسعار", pre + "prices/", "/prices/"),
        ("أجهزة منزلية", pre + "prices/appliances/", "/prices/appliances/"),
        ("سخانات", pre + "prices/appliances/heaters/", "/prices/appliances/heaters/"),
        (cat_label, "../", f"/prices/appliances/heaters/{r['cat']}/"),
        (r["ar"], "", canon),
    ]
    trail = " / ".join((f'<a href="{href}">{name}</a>' if href else name) for name, href, _ in crumbs)
    product_ld = json.dumps({"@context": "https://schema.org", "@type": "Product", "name": r["ar"],
                             "brand": {"@type": "Brand", "name": r["brand"]},
                             "offers": {"@type": "Offer", "price": str(r["price"]), "priceCurrency": "EGP",
                                        "url": r["url"], "seller": {"@type": "Organization", "name": "رنين"}}},
                            ensure_ascii=False)
    ld = bp.ld_blocks(product_ld, bp.ld_breadcrumb([(n, p) for n, _, p in crumbs]))
    was = (f' <span class="pold">قبل الخصم {egp(r["was"])} جنيه</span>' if r.get("was") else "")
    h = [head(title, desc, canon, depth, extra_ld=ld),
         header(depth, "الأسعار"),
         '<div class="wrap"><div class="simple">',
         f'<span class="meta">{trail}</span>',
         f"<h1>سعر {r['ar']} في مصر</h1>",
         f'<div class="meta">بقلم محمود صلاح | آخر تحديث {t["date"]}</div>',
         f'<div class="pbx"><p class="plab">السعر على رنين</p><p class="pnum">{egp(r["price"])} جنيه{was}</p>'
         f'<p class="psrc">مقروء {t["date"]} الساعة {t["clock"]} {t["half"]} بتوقيت القاهرة، من صفحة المنتج على raneen.com. '
         'ده السعر المعروض على الصفحة في اللحظة دي، وممكن يتغيّر بعدها بدقايق.</p>'
         f'<a class="pbtn" href="{r["url"]}" target="_blank" rel="noopener">شوف المنتج على رنين</a></div>',
         f'<p class="updline">آخر تحديث للصفحة: {t["date"]}، {t["clock"]} {t["half"]} بتوقيت القاهرة.</p>',
         f"<p>{r['ar']} سعره {egp(r['price'])} جنيه على رنين، والسعر ده مقروء {t['date']} الساعة {t['clock']} {t['half']}. "
         "والمواصفات تحت منقولة من صفحة المنتج نفسها، وأي خانة مش منشورة مكتوب جنبها إنها مش منشورة.</p>"]
    img = r.get("img")
    if img:
        h.append('<figure style="margin:18px 0;text-align:center">'
                 f'<img src="{pre}{img["src"]}" width="{img["w"]}" height="{img["h"]}" alt="صورة {r["ar"]}" loading="lazy" '
                 'style="max-width:100%;height:auto;max-height:420px;background:#fff;border:1px solid #e3e3e3;border-radius:12px;padding:10px">'
                 f'<figcaption style="font-size:.85rem;color:#6b6b6b;margin-top:6px">{img["credit"]}. '
                 f'<a href="{img["source"]}" target="_blank" rel="noopener">مصدر الصورة</a></figcaption></figure>')
    if r.get("avail"):
        h.append(f'<p><b>ملاحظة على التوفر:</b> {r["avail"]}</p>')
    h += ['<div class="sec-h"><h2>المواصفات المنشورة</h2></div>',
          spec_table(r["specs"]),
          '<div class="sec-h"><h2>قبل ما تحسم</h2></div>',
          "<p>السعر اللي فوق هو اللي كان على صفحة المنتج وقت القراءة، والمتجر بيغيّر أسعاره من غير إشعار، "
          "فالسعر اللي بتحسم بيه هو اللي هتلاقيه على الصفحة يوم الشراء. والصفحة دي مش عرض بيع، "
          "هي سجل لسعر مقروء بتاريخه.</p>",
          "<p>والسعر لوحده مش بيقولك يناسبك ولا لأ. اللي بيفرق فعلاً في اختيار السخان مرتب هنا: "
          + " · ".join(f'<a href="{pre}{href}">{label}</a>' for href, label in GUIDES) + "</p>",
          f'<div class="pstrip"><a href="../">{cat_label}</a>'
          f'<a href="{pre}prices/appliances/heaters/">كل السخانات</a>'
          f'<a href="{pre}prices/appliances/">كل الأجهزة المنزلية</a>'
          f'<a href="{pre}prices/">قسم الأسعار</a></div>',
          "</div></div>", footer(depth),
          '<script>(function(){var t=document.getElementById("navtoggle");if(!t)return;document.addEventListener("click",function(e){if(!t.checked)return;if(!e.target.closest(".bar")){t.checked=false;}},true);window.addEventListener("pageshow",function(){t.checked=false;});})();</script>',
          "</body></html>"]
    return "\n".join(h)


def category_page(cat, label, rows):
    depth = 3
    pre = "../" * depth
    canon = f"/prices/appliances/heaters/{cat}/"
    items = sorted(rows, key=lambda r: r["price"])
    latest = max(items, key=lambda r: r["ts"])
    t = ts_parts(latest["ts"])
    title = fit_title(f"{label} في مصر: أسعار بتاريخها | اشتري صح")
    desc = (f"أسعار {label} في مصر: {len(items)} {'جهاز' if len(items) == 1 else 'أجهزة'} بسعرها المقروء من رنين "
            f"في {t['date']}، مع المواصفات وتاريخ كل قراءة.")[:158]
    h = [head(title, desc, canon, depth, extra_ld=bp.ld_breadcrumb(
        [("الرئيسية", "/"), ("الأسعار", "/prices/"), ("أجهزة منزلية", "/prices/appliances/"),
         ("سخانات", "/prices/appliances/heaters/"), (label, canon)])),
         header(depth, "الأسعار"),
         '<div class="wrap"><div class="simple">',
         f'<span class="meta"><a href="{pre}index.html">الرئيسية</a> / <a href="{pre}prices/">الأسعار</a> / '
         f'<a href="{pre}prices/appliances/">أجهزة منزلية</a> / '
         f'<a href="../">سخانات</a> / {label}</span>',
         f"<h1>{label} في مصر: أسعار بتاريخها</h1>",
         f'<div class="meta">بقلم محمود صلاح | آخر تحديث {t["date"]}</div>',
         "<p>القايمة دي أسعار مش مقال: كل سخان بسعره المقروء من صفحة المنتج على رنين، وجنبه المواصفات المنشورة "
         "والتاريخ والوقت اللي اتقرأ فيه السعر. مفيش سعر هنا من غير تاريخ.</p>",
         '<table class="cmp"><thead><tr><th>السخان</th><th>أهم المواصفات</th><th>السعر</th><th>مقروء في</th></tr></thead><tbody>']
    for r in items:
        rt = ts_parts(r["ts"])
        summ = " · ".join(v for k, v in r["specs"] if k in ("النوع", "السعة", "القدرة", "الضمان"))
        h.append(f'<tr><td><a href="{r["slug"]}.html">{r["ar"]}</a></td><td>{bdi(summ)}</td>'
                 f'<td class="num">{egp(r["price"])} جنيه</td><td>{rt["date"]}، {rt["clock"]} {rt["half"]}</td></tr>')
    h.append("</tbody></table>")
    h.append(f'<p class="updline">{len(items)} {"جهاز" if len(items) == 1 else "أجهزة"} في القايمة. '
             'السعر من صفحة المنتج على رنين، والمواصفات من نفس الصفحة.</p>')
    h.append('<div class="sec-h"><h2>قبل ما تشتري سخان</h2></div>')
    h.append("<p>السعر مش أول حاجة تحسمها. النوع (خزان ولا فوري)، والسعة اللي تكفي البيت، "
             "والضمان المكتوب على الصفحة، هم اللي بيفرقوا بعد كده. الأدلة دي بتشرح كل واحدة: "
             + " · ".join(f'<a href="{pre}{href}">{label}</a>' for href, label in GUIDES) + "</p>")
    h.append(f'<div class="pstrip"><a href="../">كل السخانات</a>'
             f'<a href="{pre}prices/appliances/">كل الأجهزة المنزلية</a>'
             f'<a href="{pre}prices/">قسم الأسعار</a></div>')
    h.append("</div></div>")
    h.append(footer(depth))
    h.append('<script>(function(){var t=document.getElementById("navtoggle");if(!t)return;document.addEventListener("click",function(e){if(!t.checked)return;if(!e.target.closest(".bar")){t.checked=false;}},true);window.addEventListener("pageshow",function(){t.checked=false;});})();</script>')
    h.append("</body></html>")
    return "\n".join(h)


def hub_page(cats, rows):
    depth = 3
    pre = "../" * depth
    canon = "/prices/appliances/heaters/"
    latest = max(rows, key=lambda r: r["ts"])
    t = ts_parts(latest["ts"])
    title = fit_title("أسعار سخانات المياه في مصر بتاريخها | اشتري صح")
    desc = (f"أسعار سخانات المياه في مصر: {len(rows)} سخان كهربائي وغاز وفوري، كل سعر مقروء من رنين "
            f"بتاريخه ووقته، مع المواصفات المنشورة.")[:158]
    h = [head(title, desc, canon, depth, extra_ld=bp.ld_breadcrumb(
        [("الرئيسية", "/"), ("الأسعار", "/prices/"), ("أجهزة منزلية", "/prices/appliances/"),
         ("سخانات", canon)])),
         header(depth, "الأسعار"),
         '<div class="wrap"><div class="simple">',
         f'<span class="meta"><a href="{pre}index.html">الرئيسية</a> / <a href="{pre}prices/">الأسعار</a> / '
         f'<a href="{pre}prices/appliances/">أجهزة منزلية</a> / سخانات</span>',
         "<h1>أسعار سخانات المياه في مصر بتاريخها</h1>",
         f'<div class="meta">بقلم محمود صلاح | آخر تحديث {t["date"]}</div>',
         "<p>السخانات هنا مقسومة زي ما الناس بتدور عليها: كهربائي بخزان بالمقاس، وغاز 10 لتر، وفوري كهربائي. "
         "كل سعر مكتوب جنبه اليوم والساعة اللي اتقرأ فيهم من صفحة المنتج على رنين، "
         "والمواصفات من نفس الصفحة، وأي خانة مش منشورة مكتوب إنها مش منشورة.</p>"]
    h.append('<div class="sec-h"><h2>الأقسام</h2></div>')
    h.append('<div class="grid">')
    for cat, label in cats.items():
        items = [r for r in rows if r["cat"] == cat]
        if not items:
            continue
        low = min(items, key=lambda r: r["price"])
        h.append('<article class="card"><div class="b"><span class="lab">أسعار</span>'
                 f'<h3><a href="{cat}/">{label}</a></h3>'
                 f'<p>{len(items)} {"جهاز" if len(items) == 1 else "أجهزة"}، وأرخصهم {egp(low["price"])} جنيه.</p>'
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
    return "\n".join(h)


LAST_DATE = "11 ديسمبر 2026"


def inject_prices_index(rows):
    """The main /prices/ page lists every appliance section and every appliance price
    page. Add the heaters section and its model pages there too, idempotently."""
    p = os.path.join(ROOT, "prices", "index.html")
    s = open(p, encoding="utf-8").read()
    changed = False
    if 'appliances/heaters/"' not in s:
        m = re.search(r'(<h2>أقسام الأجهزة المنزلية</h2></div>\s*<div class="pstrip">)(.*?)(</div>)', s, re.S)
        if m:
            s = s[:m.start(3)] + '<a href="appliances/heaters/">سخانات المياه بأسعارها</a>' + s[m.start(3):]
            changed = True
    if 'appliances/heaters/electric-50l/ariston-rubis50veg.html' not in s:
        links = "".join(f'<a href="appliances/heaters/{r["cat"]}/{r["slug"]}.html">{r["ar"]}</a>' for r in rows)
        m = re.search(r'(<h2>كل جهاز منزلي بسعره</h2></div>\s*<div class="pstrip">)(.*?)(</div>)', s, re.S)
        if m:
            s = s[:m.start(3)] + links + s[m.start(3):]
            changed = True
    if changed:
        open(p, "w", encoding="utf-8").write(s)
        print("prices/index.html: heaters section + model links added")
    else:
        print("prices/index.html already lists heaters")


def inject_appliances_block(n):
    p = os.path.join(ROOT, "prices", "appliances", "index.html")
    s = open(p, encoding="utf-8").read()
    if "heaters/" in s:
        old_card = ('<article class="card"><div class="b"><span class="lab">أسعار</span>'
                    '<h3><a href="heaters/">سخانات المياه في مصر</a></h3>'
                    f'<p>{n} سخان كهربائي وغاز وفوري، كل سعر بتاريخ قراءته.</p>'
                    '<div class="tier">سعر بتاريخ قراءته</div></div></article>')
        if old_card in s:
            new_card = ('<article class="card"><div class="b"><span class="lab">سخانات</span>'
                        '<h3><a href="heaters/">أسعار السخانات في مصر بتاريخها</a></h3>'
                        f'<p>{n} سخانات كهربائي وغاز وفوري، كل واحد بسعره ومواصفاته وتاريخ قراءته.</p>'
                        f'<div class="tier">آخر مراجعة: {LAST_DATE} — بيتابع أسعاره أول بأول</div></div></article>')
            open(p, "w", encoding="utf-8").write(s.replace(old_card, new_card))
            print("appliances index: heaters card restyled")
        else:
            print("appliances index already links heaters")
        return
    blk = ('<div class="sec-h"><h2>سخانات المياه</h2></div>'
           '<div class="grid"><article class="card"><div class="b"><span class="lab">سخانات</span>'
           '<h3><a href="heaters/">أسعار السخانات في مصر بتاريخها</a></h3>'
           f'<p>{n} سخانات كهربائي وغاز وفوري، كل واحد بسعره ومواصفاته وتاريخ قراءته.</p>'
           f'<div class="tier">آخر مراجعة: {LAST_DATE} — بيتابع أسعاره أول بأول</div></div></article></div>')
    m = re.search(r'<div class="pstrip">', s) or re.search(r'</div></div>', s)
    i = m.start()
    open(p, "w", encoding="utf-8").write(s[:i] + blk + s[i:])
    print("appliances index: heaters block added")


def main():
    data = json.load(open(DATA, encoding="utf-8"))
    cats, rows = data["cats"], data["rows"]
    os.makedirs(BASE, exist_ok=True)
    for r in rows:
        d = os.path.join(BASE, r["cat"])
        os.makedirs(d, exist_ok=True)
        open(os.path.join(d, r["slug"] + ".html"), "w", encoding="utf-8").write(device_page(r, cats))
        print("wrote", f"prices/appliances/heaters/{r['cat']}/{r['slug']}.html")
    for cat, label in cats.items():
        items = [r for r in rows if r["cat"] == cat]
        if not items:
            continue
        d = os.path.join(BASE, cat)
        os.makedirs(d, exist_ok=True)
        open(os.path.join(d, "index.html"), "w", encoding="utf-8").write(category_page(cat, label, items))
        print("wrote", f"prices/appliances/heaters/{cat}/index.html")
    open(os.path.join(BASE, "index.html"), "w", encoding="utf-8").write(hub_page(cats, rows))
    print("wrote prices/appliances/heaters/index.html")
    inject_appliances_block(len(rows))
    inject_prices_index(rows)


if __name__ == "__main__":
    main()
