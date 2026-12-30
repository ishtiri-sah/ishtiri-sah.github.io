#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""الساعات: صفحة لكل ساعة بسعرها المقروء من رنين، وفهرس فرعي لكل نوع، وفهرس رئيسي بيوصّل عليهم.

    python3 build/build-watches.py [--apply]

بيقرا build/data/watches-raneen.json (الاسم، السعر، الحالة، وقت القراءة، لينك المنتج).
كل رقم هنا مقروء من صفحة المنتج على رنين في الوقت المكتوب جنبه. الساعة اللي مش
موجودة على المتجر بتتكتب «مش موجود» بتاريخ الفحص، مش تتشال ومش يتخمّن لها سعر.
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
DATA = os.path.join(HERE, "data", "watches-raneen.json")
OUT = os.path.join(ROOT, "prices", "watches")
HUB = os.path.join(OUT, "index.html")
STORE, DOMAIN = "رنين", "raneen.com"
GROUPS = [("رجالي", "men", "ساعات رجالي"), ("حريمي", "women", "ساعات حريمي"),
          ("ذكية", "smart", "ساعات ذكية")]
MONTHS = {1: "يناير", 2: "فبراير", 3: "مارس", 4: "أبريل", 5: "مايو", 6: "يونيو",
          7: "يوليو", 8: "أغسطس", 9: "سبتمبر", 10: "أكتوبر", 11: "نوفمبر", 12: "ديسمبر"}
GUIDES = [("/prices/", "كل الأسعار"), ("/prices/mobiles/", "أسعار الموبايلات"),
          ("/prices/audio/", "أسعار السماعات")]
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


def model_code(slug):
    """The store's own model code, from the slug we already hold: el1117139blk -> EL1117139BLK.

    main, 30 Dec: 27 watch pages carried the same <title> because the store names three colours
    of one watch identically. The code is in the slug, so nothing is guessed.
    """
    s = re.sub(r'-conf$', '', slug or '')
    m = re.search(r'([a-z]{0,3}\d{3,}[a-z0-9]*)', s)
    return (m.group(1) if m else s).upper()[:18]


SUFFIX = " في مصر | اشتري صح"
# a model code carries letters: AE-1000W-1AVDF. A long run of digits is the store's barcode,
# which tells two products apart but means nothing to a reader.
CODEFIND = re.compile(r'\b([A-Z]{1,4}-?\d{2,}[A-Z0-9\-]*)\b')


def watch_title(name, slug):
    """«سعر <name> — <CODE> في مصر | اشتري صح».

    main, 30 Dec: 27 watch pages carried the same <title>. The store names three colours of one
    watch with the same words, and fit_title cut the differing part off the end. The code is the
    thing that tells them apart, so it is kept inside the length budget instead of trailing it:
    the name gives way, never the code.
    """
    code = None
    m = CODEFIND.search(name or '')
    # a short code like Y24 sits on two different watches: it names the line, not the product.
    # main, 30 Dec: the fallback takes the unique part of the slug, never a short first number.
    if m and len(m.group(1)) >= 5:
        code = m.group(1).upper()
        name = (name[:m.start()] + name[m.end():]).strip(' -،,')
    else:
        code = model_code(slug)
    tail = " — %s" % code
    budget = 62 - len("سعر ") - len(tail) - len(SUFFIX)
    nm = name[:max(8, budget)].strip(' -،,')
    return bp.fit_title("سعر %s%s%s" % (nm, tail, SUFFIX))


def watch_page(r, folder, label, sibs, shared=False):
    t = ts_parts(r["ts"])
    depth, pre = 3, "../../../"
    canon = "/prices/watches/%s/%s.html" % (folder, r["slug"])
    title = watch_title(r["ar"], r.get("slug"))
    desc = ("سعر %s على %s %s جنيه، مقروء %s مع حالة التوفر وتاريخ قراءة السعر."
            % (r["ar"], STORE, egp(r["price"]), t["date"]))[:158]
    crumbs = [("الرئيسية", pre + "index.html", "/"), ("الأسعار", pre + "prices/", "/prices/"),
              (label, pre + "prices/watches/", "/prices/watches/"),
              (r["ar"], "", canon)]
    trail = " / ".join(('<a href="%s">%s</a>' % (h, n)) if h else n for n, h, _ in crumbs)
    prod = {"@context": "https://schema.org", "@type": "Product", "name": r["ar"],
            "offers": {"@type": "Offer", "price": str(r["price"]), "priceCurrency": "EGP",
                       "url": r["url"],
                       "availability": ("https://schema.org/InStock" if r["state"] == "متوفر"
                                        else "https://schema.org/OutOfStock"),
                       "seller": {"@type": "Organization", "name": STORE}}}
    ld = bp.ld_blocks(json.dumps(prod, ensure_ascii=False),
                      bp.ld_breadcrumb([(n, p) for n, _, p in crumbs]))
    specs = [("النوع", label), ("التوفر", STATE.get(r["state"], r["state"])), ("المتجر", STORE)]
    h = [head(title, desc, canon, depth, extra_ld=ld), header(depth, "الأسعار"),
         '<div class="wrap"><div class="simple">',
         '<span class="meta">%s</span>' % trail,
         "<h1>سعر %s في مصر</h1>" % r["ar"],
         '<div class="meta">بقلم محمود صلاح | آخر تحديث %s</div>' % t["date"],
         ('<div class="unavail" style="border:2px solid #b45309;background:#fff7ed;border-radius:12px;'
          'padding:12px 14px;margin:10px 0 14px"><b style="color:#b45309">غير متوفر حاليًا</b> — '
          'المتجر مش عارضها للبيع. آخر سعر مقروء %s جنيه بتاريخ %s، الساعة %s %s بتوقيت القاهرة، '
          'ومش سعر بيع دلوقتي.</div>' % (egp(r["price"]), t["date"], t["clock"], t["half"]))
         if r["state"] != "متوفر" else "",
         '<div class="pbx"><p class="plab">السعر على %s</p><p class="pnum">%s جنيه</p>'
         '<p class="psrc">مقروء %s الساعة %s %s بتوقيت القاهرة، من صفحة المنتج على %s. '
         'ده السعر المعروض على الصفحة في اللحظة دي، وممكن يتغيّر بعدها بدقايق.</p>'
         '<a class="pbtn" href="%s" target="_blank" rel="noopener">شوف المنتج على %s</a></div>'
         % (STORE, egp(r["price"]), t["date"], t["clock"], t["half"], DOMAIN, r["url"], STORE),
         '<p class="updline">آخر تحديث للصفحة: %s، %s %s بتوقيت القاهرة.</p>'
         % (t["date"], t["clock"], t["half"]),
         "<p>%s سعرها %s جنيه على %s، والسعر ده مقروء %s الساعة %s %s. وحالة التوفر مأخوذة من "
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
         '<div class="sec-h"><h2>ساعات تانية في نفس القسم</h2></div>',
         '<ul>' + "".join('<li><a href="./%s.html">%s</a> — %s جنيه</li>'
                          % (x["slug"], bdi(x["ar"]), egp(x["price"])) for x in sibs) + '</ul>',
         '<div class="pstrip"><a href="./">%s كلها بأسعارها</a><a href="%sprices/watches/">كل الساعات</a>'
         '<a href="%sprices/">قسم الأسعار</a></div>' % (label, pre, pre),
         "</div></div>", footer(depth),
         '<script>(function(){var t=document.getElementById("navtoggle");if(!t)return;document.addEventListener("click",function(e){if(!t.checked)return;if(!e.target.closest(".bar")){t.checked=false;}},true);window.addEventListener("pageshow",function(){t.checked=false;});})();</script>',
         "</body></html>"]
    return bp.iso_html("\n".join(h))


def rows_table(items):
    out = ['<table class="cmp"><thead><tr><th>الموديل</th><th>المتجر</th><th>السعر</th>'
           '<th>مقروء في</th><th></th></tr></thead><tbody>']
    for r in items:
        tt = ts_parts(r["ts"])
        key = re.sub(r'[^\w\u0600-\u06FF]+', ' ', r["ar"]).strip()
        out.append('<tr data-n="%s" data-s="raneen" data-p="%d" data-d="" data-nl="%s">'
                   '<td><a href="./%s.html">%s</a></td><td>raneen</td>'
                   '<td class="num">%s جنيه <a class="rowbuy" href="%s" target="_blank" '
                   'rel="noopener">شوفه على رنين</a></td><td>%s</td>'
                   '<td><a href="./%s.html">السعر والمواصفات</a></td></tr>'
                   % (r["ar"].replace('"', '&quot;'), r["price"], key.replace('"', ''),
                      r["slug"], bdi(r["ar"]), egp(r["price"]), r["url"], tt["date"], r["slug"]))
    out.append("</tbody></table>")
    return "".join(out)


def sub_hub(folder, label, items):
    depth, pre = 3, "../../../"
    canon = "/prices/watches/%s/" % folder
    t = ts_parts(max(items, key=lambda r: r["ts"])["ts"])
    lo = min(items, key=lambda r: r["price"])
    hi = max(items, key=lambda r: r["price"])
    title = bp.fit_title("أسعار %s في مصر: %d موديل من %s جنيه | اشتري صح"
                         % (label, len(items), egp(lo["price"])))
    desc = ("أسعار %d من %s في مصر، أرخصها %s جنيه وأغلاها %s جنيه، كل سعر مقروء من صفحة "
            "المنتج على رنين بتاريخه وحالة توفره." % (len(items), label, egp(lo["price"]),
                                                     egp(hi["price"])))[:158]
    h = [head(title, desc, canon, depth, extra_ld=bp.ld_breadcrumb(
        [("الرئيسية", "/"), ("الأسعار", "/prices/"), ("الساعات", "/prices/watches/"), (label, canon)])),
         header(depth, "الأسعار"),
         '<div class="wrap"><div class="simple">',
         '<span class="meta"><a href="%sindex.html">الرئيسية</a> / <a href="%sprices/">الأسعار</a> / '
         '<a href="%sprices/watches/">الساعات</a> / %s</span>' % (pre, pre, pre, label),
         "<h1>أسعار %s في مصر</h1>" % label,
         '<p class="sub readline">الأسعار المعروضة هنا مقروءة من صفحات المنتجات · '
         'أقدم قراية: <b>%s</b>.</p>' % ts_parts(min(items, key=lambda r: r["ts"])["ts"])["date"],
         '<div class="meta">بقلم محمود صلاح | آخر تحديث %s</div>' % t["date"],
         "<p>الصفحة دي قايمة أسعار مش مقال: %d %s، كل واحدة بسعرها المقروء من صفحة المنتج على رنين، "
         "وجنبه تاريخ ووقت القراءة وحالة التوفر من حقول الصفحة نفسها. مفيش سعر هنا من غير تاريخ.</p>"
         % (len(items), label),
         rows_table(items),
         '<p class="updline">%d %s. السعر والتوفر من صفحة المنتج نفسها على رنين.</p>' % (len(items), label),
         '<div class="sec-h"><h2>قبل ما تشتري ساعة</h2></div>',
         "<p>أهم رقمين في الساعة مش الماركة: نوع الماكينة (كوارتز ولا أوتوماتيك) ومقاس العلبة بالنسبة "
         "لإيدك. والساعة الذكية بتتقارن بالبطارية والتطبيقات اللي بتشتغل معاها، مش بالسعر لوحده.</p>",
         '<div class="pstrip"><a href="%sprices/watches/">كل الساعات</a><a href="%sprices/">قسم الأسعار</a></div>'
         % (pre, pre),
         "</div></div>", footer(depth),
         '<script>(function(){var t=document.getElementById("navtoggle");if(!t)return;document.addEventListener("click",function(e){if(!t.checked)return;if(!e.target.closest(".bar")){t.checked=false;}},true);window.addEventListener("pageshow",function(){t.checked=false;});})();</script>',
         "</body></html>"]
    return bp.iso_html("\n".join(h))


def main_hub_block(groups):
    out = ['<!-- watches:start -->', '<div class="sec-h"><h2>الساعات بسعرها المقروء من رنين</h2></div>',
           '<p>الساعات مقسومة على تلات صفحات، كل صفحة بسعرها وتاريخ قراءته وحالة توفره:</p>',
           '<table class="cmp"><thead><tr><th>النوع</th><th>عدد الساعات</th>'
           '<th>أحدث قراءة</th></tr></thead><tbody>']
    for folder, label, items in groups:
        t = ts_parts(max(items, key=lambda r: r["ts"])["ts"])
        lo = min(items, key=lambda r: r["price"])
        out.append('<tr><td><a href="./%s/">%s</a></td><td>%d</td><td>%s</td></tr>'
                   % (folder, label, len(items), t["date"]))
    out.append('</tbody></table>')
    out.append('<!-- watches:end -->')
    return "".join(out)


# pages this generator must never delete even if they are not in its data: the five 2B watches
# live at the top of prices/watches/ and belong to a different data file
PROTECTED = {'apple-watch-s11-46mm-2b.html', 'huawei-watch-gt5-41mm-2b.html',
             'itel-isw-o20b-2b.html', 'redmi-watch-6-2b.html', 'amazfit-active-max-2b.html'}


def prune(folder, keep):
    """امسح صفحة أي صف اتشال من البيانات: المولّد بيكتب ومش بيمسح، والصفحة اليتيمة
    بسعر منتج مش موجود أسوأ من عدم وجودها."""
    if not os.path.isdir(folder):
        return []
    gone = []
    for p in glob.glob(os.path.join(folder, '*.html')):
        name = os.path.basename(p)
        if name == 'index.html' or name in keep or name in PROTECTED:
            continue
        os.remove(p)
        gone.append(name)
    return gone


def main():
    rows = json.load(open(DATA, encoding="utf-8"))["rows"]
    for r in rows:
        r["ar"] = clean_name(r["ar"])
    # a name the store gives to more than one colour needs its code in the title, or three
    # pages end up with the same <title> (main, 30 Dec)
    from collections import Counter
    name_count = Counter(r["ar"] for r in rows)
    groups = []
    for kind, folder, label in GROUPS:
        items = sorted([r for r in rows if r["kind"] == kind], key=lambda r: r["price"])
        if not items:
            continue
        groups.append((folder, label, items))
        d = os.path.join(OUT, folder)
        pos = {r["slug"]: i for i, r in enumerate(items)}
        for r in items:
            i = pos[r["slug"]]
            sibs = [x for j, x in enumerate(items) if j != i][:5]
            path = os.path.join(d, r["slug"] + ".html")
            if APPLY:
                os.makedirs(d, exist_ok=True)
                open(path, "w", encoding="utf-8").write(
                    watch_page(r, folder, label, sibs, shared=name_count[r["ar"]] > 1))
            print(("wrote " if APPLY else "would write ") + os.path.relpath(path, ROOT))
        gone = prune(d, {r["slug"] + ".html" for r in items})
        if gone:
            print("removed %d stale page(s) in %s" % (len(gone), folder))
        hp = os.path.join(d, "index.html")
        if APPLY:
            open(hp, "w", encoding="utf-8").write(sub_hub(folder, label, items))
        print(("wrote " if APPLY else "would write ") + os.path.relpath(hp, ROOT))
    hub = open(HUB, encoding="utf-8").read()
    block = main_hub_block(groups)
    if "<!-- watches:start -->" in hub:
        hub = re.sub(r"<!-- watches:start -->.*?<!-- watches:end -->", block, hub, flags=re.S)
    else:
        hub = hub.replace("</div></div>", block + "</div></div>", 1)
    if APPLY:
        open(HUB, "w", encoding="utf-8").write(hub)
    print("main hub " + ("updated" if APPLY else "would update"))


main()
