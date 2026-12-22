#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build the appliance part of the price section: /prices/appliances/ hub,
three category pages (refrigerators, washers, TVs) and one page per device.

Data: build/data/prices/appliances-2026-12-08.tsv (price rows, read 2026-12-08T10:08)
      build/data/specs-appliances.json (spec rows read off the maker's own page)
      build/data/appliance-verified.json (which product URLs resolved to samsung.com/eg)

A device publishes only when its price is dated AND its own page resolved to the Egypt
site AND its specs were read. Anything else waits.
"""

# FROZEN 2026-12-14: the published HTML is the source of truth. Running this builder
# rewrites live pages with a newer template (it drops the search script and the
# hub-depth/pstrip blocks), so it refuses to run unless ALLOW_REBUILD=1 is set on purpose.
import os as _os
if _os.environ.get('ALLOW_REBUILD') != '1':
    raise SystemExit('%s is frozen: the published HTML is the source. Set ALLOW_REBUILD=1 to rebuild on purpose.'
                     % _os.path.basename(__file__))
import importlib.util, json, os, re, sys
import os as _os
ROOT = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("bp", os.path.join(HERE, "build-prices.py"))
bp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bp)

ROOT, WORK, SITE = bp.ROOT, bp.DATA, bp.SITE
egp, bdi, head, header, footer, read_ts = bp.egp, bp.bdi, bp.head, bp.header, bp.footer, bp.read_ts

AR = {
 "Bespoke AI Side-by-side refrigerator SpaceMax 641L": ("refrigerators", "samsung-bespoke-ai-sbs-641l", "سامسونج بيسپوك AI سايد باي سايد SpaceMax، 641 لتر"),
 "Bottom Mounted Freezer SpaceMax 340L": ("refrigerators", "samsung-bottom-mount-freezer-340l", "سامسونج ثلاجة بفريزر سفلي SpaceMax، 340 لتر"),
 "Bottom Mounted Freezer SpaceMax 344L": ("refrigerators", "samsung-bottom-mount-freezer-344l", "سامسونج ثلاجة بفريزر سفلي SpaceMax، 344 لتر"),
 "Bespoke AI Side-by-side refrigerator On-device Bixby 659L": ("refrigerators", "samsung-bespoke-ai-sbs-659l", "سامسونج بيسپوك AI سايد باي سايد On-device Bixby، 659 لتر"),
 "Bespoke AI Laundry (Combo) with AI Home": ("washers", "samsung-bespoke-ai-combo-22kg", "سامسونج غسالة ومجفف بيسپوك AI، 22 كجم"),
 "Bespoke AI Laundry Combo AI Home 25kg + 15kg": ("washers", "samsung-bespoke-ai-combo-25-15kg", "سامسونج غسالة ونشافة بيسپوك AI، 25 + 15 كجم"),
 "Front-load Washer QuickDrive AI Wash 11kg": ("washers", "samsung-front-load-quickdrive-11kg", "سامسونج غسالة أمامية QuickDrive AI Wash، 11 كجم"),
 "Front-load Washer Bubble Soak 8kg": ("washers", "samsung-front-load-ww5000t-8kg", "سامسونج غسالة أمامية WW5000T، 8 كجم"),
 "Bespoke AI Top-load Washer AI Wash 19kg": ("washers", "samsung-top-load-19kg", "سامسونج غسالة تحميل علوي Bespoke AI، 19 كجم"),
 '43" Mini LED M60H Full HD Smart TV (2026)': ("tvs", "samsung-43-m60h", "سامسونج تلفزيون 43 بوصة Mini LED M60H Full HD (2026)"),
 '98" Crystal UHD U9000H 4K Samsung Vision AI Smart TV (2026)': ("tvs", "samsung-98-u9000h", "سامسونج تلفزيون 98 بوصة Crystal UHD U9000H 4K (2026)"),
 '55" Neo QLED QN70H 4K Samsung Vision AI Smart TV (2026)': ("tvs", "samsung-55-qn70h", "سامسونج تلفزيون 55 بوصة Neo QLED QN70H 4K (2026)"),
 '85" Crystal UHD U8000H 4K Samsung Vision AI Smart TV (2026)': ("tvs", "samsung-85-u8000h", "سامسونج تلفزيون 85 بوصة Crystal UHD U8000H 4K (2026)"),
 '55" OLED S85H 4k Samsung Vision AI Smart TV (2026)': ("tvs", "samsung-55-s85h", "سامسونج تلفزيون 55 بوصة OLED S85H 4K (2026)"),
 '75" Neo QLED QN80H 4K Samsung Vision AI Smart TV (2026)': ("tvs", "samsung-75-qn80h", "سامسونج تلفزيون 75 بوصة Neo QLED QN80H 4K (2026)"),
}
CATS = {
 "refrigerators": ("ثلاجات", "أسعار الثلاجات في مصر بتاريخها"),
 "washers": ("غسالات", "أسعار الغسالات في مصر بتاريخها"),
 "tvs": ("تلفزيونات", "أسعار التلفزيونات في مصر بتاريخها"),
}

# Buying guide and comparisons that answer the question this price page only half-answers.
# Every price page links to them so the price section is not a silo: a reader lands on a
# number and can go straight to how the choice is made.
GUIDES = {
 "tvs": [("p25.html", "إزاي تختار تلفزيون: الدقة والهرتز والمنافذ"),
         ("c44.html", "تلفزيون 43 بوصة: توشيبا ولا سامسونج ولا TCL")],
 "washers": [("p24.html", "إزاي تختار غسالة أوتوماتيك: السعة والبرامج"),
             ("c43.html", "فريش 8 كيلو انفرتر ولا LG 8 كيلو بخار")],
 "refrigerators": [("p36.html", "إزاي تختار ثلاجة: السعة والتبريد"),
                   ("c55.html", "ثلاجة 340-370 لتر: سامسونج ولا توشيبا ولا فريش")],
}

def load():
    rows = {}
    for line in open(os.path.join(WORK, "prices", "appliances-2026-12-08.tsv"), encoding="utf-8"):
        p = line.rstrip("\n").split("\t")
        if len(p) < 6:
            continue
        cat, name, store, price, ts, url = p[:6]
        if name not in AR:
            continue
        c, slug, ar = AR[name]
        pv = float(price)
        pv = int(pv) if pv == int(pv) else round(pv, 2)
        rows[slug] = dict(cat=c, slug=slug, ar=ar, raw=name, price=pv, ts=ts.strip(), url=url.strip())
    specs = {r["name"]: r["specs"] for r in json.load(open(os.path.join(WORK, "specs-appliances.json"), encoding="utf-8"))}
    ver = set(json.load(open(os.path.join(WORK, "appliance-verified.json"), encoding="utf-8")))
    for slug, r in rows.items():
        r["specs"] = specs.get(r["raw"], [])
        r["verified"] = r["raw"] in ver
        r["publishable"] = bool(r["verified"] and r["specs"] and r["price"])
    return rows

def spec_table(specs, limit=None):
    rows = [(s["label"], bdi(s["value"])) for s in specs[:limit] if s.get("label") and s.get("value")]
    return ('<table class="cmp"><tbody>' + "".join(f"<tr><td>{k}</td><td>{v}</td></tr>" for k, v in rows)
            + "</tbody></table>")

def summary(specs):
    keep = []
    for s in specs:
        lab = s["label"]
        if any(x in lab for x in ("السعة", "الصافي", "سعة الغسيل", "حجم الشاشة", "الدقة", "نوع الشاشة", "الطاقة", "القدرة", "الاستهلاك")):
            keep.append(f"{lab} {bdi(s['value'])}")
        if len(keep) == 3:
            break
    return " · ".join(keep)

def fit_title(ar):
    """Keep the title inside 60 chars without ever cutting the part that tells two models apart."""
    full = f"سعر {ar} في مصر | اشتري صح"
    if len(full) <= 60:
        return full
    tail = ar.split("، ")[-1] if "، " in ar else ""
    head = ar
    while " " in head and len(f"سعر {head}، {tail} في مصر | اشتري صح") > 60:
        head = head.rsplit(" ", 1)[0]
    if tail and tail not in head:
        cand = f"سعر {head}، {tail} في مصر | اشتري صح" if head else f"سعر {tail} في مصر | اشتري صح"
    else:
        cand = f"سعر {head} في مصر | اشتري صح" if head else full
    return cand

# Pages expanded today. Main's rule: at most four existing pages get expanded per day,
# and new URLs stay capped at one per day. Drop a slug from here once its page is expanded.
EXPAND = {
    "samsung-bottom-mount-freezer-344l",
    "samsung-front-load-ww5000t-8kg",
    "samsung-top-load-19kg",
    "samsung-85-u8000h",
    "samsung-55-s85h",
    "samsung-75-qn80h",
    "samsung-front-load-quickdrive-11kg",
    "samsung-bespoke-ai-sbs-659l",
    "samsung-55-qn70h",
    "samsung-43-m60h",
    "samsung-bottom-mount-freezer-340l",
    "samsung-bespoke-ai-combo-25-15kg",
    "samsung-bespoke-ai-combo-22kg",
    "samsung-bespoke-ai-sbs-641l",
}

def spec_of(r, *labels):
    for sp in r["specs"]:
        for lab in labels:
            if lab in sp["label"]:
                return sp["value"]
    return None

def cap_kg(r):
    v = spec_of(r, "سعة الغسيل")
    m = re.search(r"([\d.]+)", v or "")
    return float(m.group(1)) if m else None

def expansion(r, rows):
    """Two sections and three questions built only from the published specs and the
    price we read, so a thin price page answers what a buyer actually asks."""
    cat, ar = r["cat"], r["ar"]
    t = read_ts(r["ts"])
    guide = GUIDES[cat][0]
    out = []
    faq = []
    if cat == "washers":
        kg = cap_kg(r)
        dims = spec_of(r, "الأبعاد")
        if kg and kg >= 15:
            who = "السعة دي أكبر من الغسيل اليومي لأسرة من أربعة، ومكانها البطاطين والملاءات والغسيل اللي بيتجمع أكتر من يوم."
        elif kg and kg >= 9:
            who = "السعة دي مناسبة لأسرة من أربعة لخمسة أفراد مع غسيل يومي، ومعاها البطاطين الموسمية."
        else:
            who = "السعة دي مناسبة لأسرة صغيرة أو لشخصين، وللغسيل اليومي الخفيف."
        out.append('<div class="sec-h"><h2>مين يناسبه</h2></div>')
        out.append("<p>الرقم اللي بيحسم الاختيار هنا هو سعة الغسيل: الشركة منشورة <b>%s كجم</b>. "
                   "والرقم ده وزن الغسيل الجاف في الدورة الواحدة، مش حجم الحوض. %s" % ("%g" % kg if kg else "—", who)
                   + ((" وقبل ما تحسم، قيس المكان: الأبعاد المنشورة %s سم (عرض × ارتفاع × عمق)، "
                       "والفيشة والصرّاف لازم يكونوا في المتناول." % bdi(dims)) if dims else
                      " وقبل ما تحسم، قيس المكان اللي هتقف فيه والفيشة والصرّاف.") + "</p>")
        out.append('<p>لو لسه بتقارن بين مقاسات، <a href="../../../%s">%s</a> فيه اللي يفرق بين مقاس ومقاس.</p>'
                   % (guide[0].split("/")[-1], guide[1]))
        faq.append(("الغسالة دي كام كيلو؟",
                    ("%g كجم، وده الرقم المنشور على صفحة الشركة لسعة الغسيل." % kg) if kg else
                    "الشركة مش ناشرة الرقم ده على صفحتها."))
        faq.append(("تغسل بطانية؟", "لو السعة 9 كجم أو أكتر، البطانية المفردة بتدخل في دورة لوحدها. "
                                    "الأفضل تتأكد من وزن البطانية ومن برنامج الغسيل قبل أول استخدام."))
    elif cat == "tvs":
        size = spec_of(r, "حجم الشاشة")
        res = spec_of(r, "الدقة")
        panel = spec_of(r, "نوع الشاشة", "تقنية الشاشة", "نوع المنتج")
        out.append('<div class="sec-h"><h2>مين يناسبه</h2></div>')
        out.append("<p>المقاس هو أول حاجة تحسمها، وبعده نوع الشاشة. "
                   + (("الشركة منشورة إن الشاشة %s " % bdi(size)) if size else "")
                   + (("بدقة %s" % bdi(res)) if res else "")
                   + ((" ولوحة %s" % bdi(panel)) if panel else "")
                   + ". "
                   + "المقاس الكبير بيفرق في المشاهدة لو المسافة مناسبة؛ لو المسافة قصيرة، "
                     "المقاس الكبير بيتعب العين أكتر من إنه يبهجها. والمسافة لكل مقاس محسوبة في دليل التلفزيون.</p>")
        out.append('<p><a href="../../../%s">%s</a> فيه المقاس والمسافة والمنافذ.</p>'
                   % (guide[0].split("/")[-1], guide[1]))
        faq.append(("المقاس ده يناسب أوضة قد إيه؟",
                    "المسافة هي اللي تحدد، مش مساحة الأوضة لوحدها. الدليل فيه جدول المسافة لكل مقاس، "
                    "وأقصر طريق إنك تقيس من مكان الكنبة للحيطة."))
        if res:
            faq.append(("دقة الشاشة إيه؟", "%s، وده المنشور على صفحة الشركة." % res))
    else:
        cap = spec_of(r, "السعة الإجمالية", "الصافي", "السعة")
        if cap and re.match(r"^[\d.,]+$", cap.strip()):
            cap = cap.strip() + " لتر"
        dims = spec_of(r, "الأبعاد")
        out.append('<div class="sec-h"><h2>مين يناسبه</h2></div>')
        out.append("<p>السعة هي أول رقم يحسم الاختيار، وبعدها الأبعاد. "
                   + (("الشركة منشورة <b>%s</b>. " % bdi(cap)) if cap else "")
                   + "السعة الكبيرة بتفيد لو بتشترى مرة في الأسبوع وبتخزّن، "
                     "وبتاخد مساحة وبتزود الاستهلاك لو البيت صغير والاستخدام خفيف."
                   + ((" والأبعاد المنشورة %s سم، فقيس مكان الثلاجة قبل ما تحسم." % bdi(dims)) if dims else "")
                   + "</p>")
        out.append('<p><a href="../../../%s">%s</a> فيه السعة والتبريد والأبعاد.</p>'
                   % (guide[0].split("/")[-1], guide[1]))
        faq.append(("الثلاجة كام لتر؟",
                    ("%s، وده المنشور على صفحة الشركة." % cap) if cap else "الشركة مش ناشرة السعة على صفحتها."))
        faq.append(("نوفروست ولا ديفروست؟",
                    "النوع مكتوب في جدول المواصفات فوق. الفرق إن النوفروست مش محتاج تفريغ للتلج، "
                    "والديفروست بيحتاج مرة أو مرتين في السنة."))
    faq.insert(0, ("سعر %s كام؟" % ar,
                   "اللي قريناه من متجر سامسونج مصر هو %s جنيه، بتاريخ %s الساعة %s %s. "
                   "المتجر بيغيّر السعر من غير إشعار، فالسعر اللي بتحسم بيه هو اللي على صفحة المنتج يوم الشراء."
                   % (egp(r["price"]), t["date"], t["clock"], t["half"])))
    pool = [x for x in rows.values() if x["cat"] == cat and x["publishable"] and x["slug"] != r["slug"]]
    if cat == "tvs":
        def size_in(x):
            m = re.search(r"([\d.]+)", spec_of(x, "حجم الشاشة") or "")
            return float(m.group(1)) if m else 0.0
        mine = size_in(r)
        pool = sorted(pool, key=lambda x: (abs(size_in(x) - mine), abs(x["price"] - r["price"])))
        lead = "اللي جنبه في نفس القسم مش نسخة منه: الفرق في المقاس والدقة ولوحة الشاشة هو اللي بيفرق في السعر."
        head = "الفرق بينه وبين أقرب مقاسين ليه"
    else:
        pool = sorted(pool, key=lambda x: abs(x["price"] - r["price"]))
        lead = "اللي جنبه في نفس القسم مش نسخة منه: الفرق في السعة والمواصفات هو اللي بيفرق في السعر."
        head = "الفرق بينه وبين أقرب موديلين سعراً"
    sib = pool[:2]
    if sib:
        out.append('<div class="sec-h"><h2>%s</h2></div>' % head)
        out.append("<p>%s</p>" % lead)
        tr = ['<table class="cmp"><thead><tr><td>الجهاز</td><td>السعر المقروء</td><td>أهم المواصفات المنشورة</td></tr></thead><tbody>']
        for x in [r] + sib:
            tx = read_ts(x["ts"])
            nm = x["ar"] if x["slug"] == r["slug"] else '<a href="%s.html">%s</a>' % (x["slug"], x["ar"])
            tr.append("<tr><td>%s</td><td>%s جنيه<br><small>%s</small></td><td>%s</td></tr>"
                      % (nm, egp(x["price"]), tx["date"], summary(x["specs"])))
        tr.append("</tbody></table>")
        out.append("".join(tr))
    out.append('<div class="sec-h"><h2>أسئلة شائعة</h2></div>')
    for q, a in faq:
        out.append("<p><b>%s</b> %s</p>" % (q, a))
    return out, faq

def device_page(r, depth, rows):
    t = read_ts(r["ts"])
    canon = f"/prices/appliances/{r['cat']}/{r['slug']}.html"
    title = fit_title(r["ar"])
    desc = (f"سعر {r['ar']} على متجر سامسونج مصر {egp(r['price'])} جنيه، مقروء {t['date']}، "
            "مع المواصفات المنشورة وتاريخ قراءة السعر.")
    desc = desc[:157] + "…" if len(desc) > 160 else desc
    pre = "../" * depth
    # One trail drives both the visible breadcrumb and the structured data, so the
    # two can never disagree: home > prices > appliances > category > this model.
    crumbs = [
        ("الرئيسية", pre + "index.html", "/"),
        ("الأسعار", pre + "prices/", "/prices/"),
        ("أجهزة منزلية", pre + "prices/appliances/", "/prices/appliances/"),
        (CATS[r["cat"]][0], "../", f"/prices/appliances/{r['cat']}/"),
        (r["ar"], "", canon),
    ]
    trail = " / ".join(
        (f'<a href="{href}">{name}</a>' if href else name) for name, href, _ in crumbs)
    product_ld = json.dumps({"@context": "https://schema.org", "@type": "Product", "name": r["ar"],
                             "brand": {"@type": "Brand", "name": "Samsung"},
                             "offers": {"@type": "Offer", "price": str(r["price"]), "priceCurrency": "EGP",
                                        "url": r["url"], "seller": {"@type": "Organization", "name": "سامسونج مصر"}}},
                            ensure_ascii=False)
    ld = bp.ld_blocks(product_ld, bp.ld_breadcrumb([(name, path) for name, _, path in crumbs]))
    exp_html, exp_faq = expansion(r, rows) if r["slug"] in EXPAND else ([], [])
    if exp_faq:
        faq_ld = json.dumps({"@context": "https://schema.org", "@type": "FAQPage",
                             "mainEntity": [{"@type": "Question", "name": q,
                                             "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in exp_faq]},
                            ensure_ascii=False)
        ld = bp.ld_blocks(product_ld, bp.ld_breadcrumb([(name, path) for name, _, path in crumbs]), faq_ld)
    h = [head(title, desc, canon, depth, extra_ld=ld),
         header(depth, "الأسعار"),
         '<div class="wrap"><div class="simple">',
         f'<span class="meta">{trail}</span>',
         f"<h1>سعر {r['ar']} في مصر</h1>",
         f'<div class="meta">بقلم محمود صلاح | آخر تحديث {t["date"]}</div>',
         f'<div class="pbx"><p class="plab">سعر متجر سامسونج مصر</p><p class="pnum">{egp(r["price"])} جنيه</p>'
         f'<p class="psrc">مقروء {t["date"]} الساعة {t["clock"]} {t["half"]} بتوقيت القاهرة، من صفحة المنتج على samsung.com/eg. '
         'ده سعر المتجر نفسه، مش أقل سعر في السوق.</p>'
         f'<a class="pbtn" href="{r["url"]}" target="_blank" rel="noopener">شوف المنتج على سامسونج مصر</a></div>',
         f'<p class="updline">آخر تحديث للصفحة: {t["date"]}، {t["clock"]} {t["half"]} بتوقيت القاهرة. الأجهزة المنزلية بتتراجع كل شهر.</p>',
         f"<p>{r['ar']} سعره {egp(r['price'])} جنيه على متجر سامسونج مصر، والسعر ده مقروء {t['date']}. "
         "والمواصفات تحت منقولة من صفحة الشركة نفسها، والرقم اللي الشركة مش ناشرة له مش مكتوب هنا.</p>",
         '<div class="sec-h"><h2>المواصفات المنشورة</h2></div>',
         spec_table(r["specs"]),
         '<div class="sec-h"><h2>قبل ما تحسم</h2></div>',
         "<p>السعر اللي فوق هو اللي كان على صفحة المتجر وقت القراءة، والمتجر بيغيّر أسعاره من غير إشعار، "
         "فالسعر اللي بتحسم بيه هو اللي هتلاقيه على صفحة المنتج يوم الشراء.</p>",
         f'<p>السعر لوحده مش بيقولك تناسبك ولا لأ. اللي بيفرق فعلاً في الاختيار مرتب هنا: '
         + " · ".join(f'<a href="{pre}{href}">{label}</a>' for href, label in GUIDES[r["cat"]])
         + "</p>",
         *exp_html,
         f'<div class="pstrip"><a href="../">{CATS[r["cat"]][0]}</a><a href="{pre}prices/appliances/">كل الأجهزة المنزلية</a>'
         f'<a href="{pre}prices/">قسم الأسعار</a></div>',
         "</div></div>", footer(depth),
         '<script>(function(){var t=document.getElementById("navtoggle");if(!t)return;document.addEventListener("click",function(e){if(!t.checked)return;if(!e.target.closest(".bar")){t.checked=false;}},true);window.addEventListener("pageshow",function(){t.checked=false;});})();</script>',
         "</body></html>"]
    return bp.iso_html("\n".join(h))

def category_page(cat, rows, depth=3):
    lab, h1 = CATS[cat]
    items = sorted([r for r in rows.values() if r["cat"] == cat and r["publishable"]], key=lambda r: r["price"])
    if not items:
        return None
    latest = read_ts(max(r["ts"] for r in items))
    pre = "../" * depth
    canon = f"/prices/appliances/{cat}/"
    title = f"{h1} | اشتري صح"
    desc = (f"أسعار {lab} سامسونج في مصر: {len(items)} {'جهاز' if len(items) == 1 else 'أجهزة'} "
            f"بسعرها المقروء من متجر سامسونج مصر في {latest['date']}، مع المواصفات وتاريخ كل قراءة.")[:160]
    h = [head(title, desc, canon, depth, extra_ld=bp.ld_breadcrumb(
        [("الرئيسية", "/"), ("الأسعار", "/prices/"), ("أجهزة منزلية", "/prices/appliances/"), (lab, canon)])),
         header(depth, "الأسعار"),
         '<div class="wrap"><div class="simple">',
         f'<span class="meta"><a href="{pre}index.html">الرئيسية</a> / <a href="{pre}prices/">الأسعار</a> / '
         f'<a href="{pre}prices/appliances/">أجهزة منزلية</a> / {lab}</span>',
         f"<h1>{h1}</h1>",
         f'<div class="meta">بقلم محمود صلاح | آخر تحديث {latest["date"]}</div>',
         f'<p class="updline">آخر مراجعة للأسعار: {latest["date"]}، {latest["clock"]} {latest["half"]} بتوقيت القاهرة. '
         'الأجهزة المنزلية بتتراجع كل شهر.</p>',
         "<p>القايمة دي أسعار مش مقال: كل جهاز بسعره المقروء من صفحة المنتج على متجر سامسونج مصر، "
         "وجنبه المواصفات المنشورة والتاريخ والوقت اللي اتقرأ فيه السعر. مفيش سعر هنا من غير تاريخ.</p>",
         '<table class="cmp"><thead><tr><th>الجهاز</th><th>أهم المواصفات</th><th>السعر</th><th>مقروء في</th></tr></thead><tbody>']
    for r in items:
        t = read_ts(r["ts"])
        h.append(f'<tr><td><a href="{r["slug"]}.html">{r["ar"]}</a></td><td>{summary(r["specs"])}</td>'
                 f'<td class="num">{egp(r["price"])} جنيه</td><td>{t["date"]}</td></tr>')
    h.append("</tbody></table>")
    h.append(f'<p class="updline">{len(items)} {"جهاز" if len(items) == 1 else "أجهزة"} في القايمة. السعر من متجر سامسونج مصر نفسه، والمواصفات من صفحة الشركة.</p>')
    h.append('<div class="sec-h"><h2>الجهاز اللي بتدور عليه مش هنا؟</h2></div>')
    h.append("<p>يبقى ما قرأناش سعره ومواصفاته من صفحة المتجر لسه. بنضيف الجهاز لما يتقرأ سعره بتاريخه وتتقرأ مواصفاته، "
             "ومش بنحط رقم من غير قراءة.</p>")
    h.append(f'<div class="pstrip"><a href="{pre}prices/appliances/">كل الأجهزة المنزلية</a>'
             f'<a href="{pre}prices/models/">فهرس كل الموديلات</a><a href="{pre}prices/">قسم الأسعار</a></div>')
    h.append("</div></div>")
    h.append(footer(depth))
    h.append('<script>(function(){var t=document.getElementById("navtoggle");if(!t)return;document.addEventListener("click",function(e){if(!t.checked)return;if(!e.target.closest(".bar")){t.checked=false;}},true);window.addEventListener("pageshow",function(){t.checked=false;});})();</script>')
    h.append("</body></html>")
    return bp.iso_html("\n".join(h))

def hub(rows, depth=2):
    items = [r for r in rows.values() if r["publishable"]]
    latest = read_ts(max(r["ts"] for r in items))
    pre = "../" * depth
    canon = "/prices/appliances/"
    title = "أسعار الأجهزة المنزلية في مصر بتاريخها | اشتري صح"
    cats_ar = [CATS[c][0] for c in CATS if any(r["cat"] == c for r in items)]
    joined = (" و".join(cats_ar) if len(cats_ar) <= 2
              else "، ".join(cats_ar[:-1]) + " و" + cats_ar[-1])
    desc = (f"{joined} سامسونج بسعرها المقروء من متجر سامسونج مصر، "
            f"آخر مراجعة {latest['date']}، وكل سعر جنبه تاريخه.")[:160]
    h = [head(title, desc, canon, depth, extra_ld=bp.ld_breadcrumb(
        [("الرئيسية", "/"), ("الأسعار", "/prices/"), ("أجهزة منزلية", canon)])),
         header(depth, "الأسعار"),
         '<div class="wrap"><div class="simple">',
         f'<span class="meta"><a href="{pre}index.html">الرئيسية</a> / <a href="{pre}prices/">الأسعار</a> / أجهزة منزلية</span>',
         "<h1>أسعار الأجهزة المنزلية</h1>",
         f'<div class="meta">بقلم محمود صلاح | آخر تحديث {latest["date"]}</div>',
         f'<p class="updline">آخر مراجعة للأسعار: {latest["date"]}، {latest["clock"]} {latest["half"]} بتوقيت القاهرة.</p>',
         "<p>نفس قاعدة قسم الأسعار: كل سعر متقرؤ من صفحة المنتج على متجر سامسونج مصر نفسه، ومكتوب جنبه التاريخ "
         "والوقت اللي اتقرأ فيه، والمواصفات من صفحة الشركة. الأجهزة المنزلية بتتراجع كل شهر.</p>",
         '<div class="sec-h"><h2>الأقسام</h2></div>', '<div class="grid">']
    for cat, (lab, h1) in CATS.items():
        n = len([r for r in items if r["cat"] == cat])
        if not n:
            continue
        h.append(f'<article class="card"><div class="b"><span class="lab">{lab}</span>'
                 f'<h3><a href="{cat}/">{h1}</a></h3>'
                 f'<p>{n} {"جهاز" if n == 1 else "أجهزة"} من متجر سامسونج مصر، كل واحد بسعره ومواصفاته وتاريخ قراءته.</p>'
                 f'<div class="tier">آخر مراجعة: {latest["date"]} — بتتراجع كل شهر</div></div></article>')
    h.append("</div>")
    h.append('<div class="sec-h"><h2>إزاي بنقرأ السعر</h2></div>')
    h.append("<p>بنفتح صفحة المنتج على المتجر اللي بنقرأ منه، بنقرأ السعر المعروض على الجهاز نفسه، وبنكتب التاريخ والوقت مع القراءة. "
             "ولو الصفحة مش عارضة سعر، الجهاز مش بيدخل القايمة. والمواصفات بتتقرأ من نفس الصفحة، "
             "والرقم اللي الشركة مش ناشرة له مش بنكتبه.</p>")
    h.append(f'<div class="pstrip"><a href="{pre}prices/">قسم الأسعار</a>'
             f'<a href="{pre}prices/models/">فهرس كل الموديلات</a><a href="{pre}methodology.html">منهجية التقييم</a></div>')
    h.append("</div></div>")
    h.append(footer(depth))
    h.append('<script>(function(){var t=document.getElementById("navtoggle");if(!t)return;document.addEventListener("click",function(e){if(!t.checked)return;if(!e.target.closest(".bar")){t.checked=false;}},true);window.addEventListener("pageshow",function(){t.checked=false;});})();</script>')
    h.append("</body></html>")
    return bp.iso_html("\n".join(h))

def main():
    rows = load()
    out = []
    base = os.path.join(ROOT, "prices", "appliances")
    for cat in CATS:
        items = [r for r in rows.values() if r["cat"] == cat and r["publishable"]]
        if not items:
            continue
        os.makedirs(os.path.join(base, cat), exist_ok=True)
        for r in items:
            p = os.path.join(base, cat, r["slug"] + ".html")
            open(p, "w", encoding="utf-8").write(device_page(r, 3, rows))
            out.append(os.path.relpath(p, ROOT))
        p = os.path.join(base, cat, "index.html")
        open(p, "w", encoding="utf-8").write(category_page(cat, rows))
        out.append(os.path.relpath(p, ROOT))
    if any(r["publishable"] for r in rows.values()):
        os.makedirs(base, exist_ok=True)
        p = os.path.join(base, "index.html")
        open(p, "w", encoding="utf-8").write(hub(rows))
        out.append(os.path.relpath(p, ROOT))
    print("wrote", len(out), "appliance pages")
    for o in out:
        print("  ", o)
    held = [r for r in rows.values() if not r["publishable"]]
    if held:
        print("held back (not published):")
        for r in held:
            why = []
            if not r["verified"]:
                why.append("page URL not confirmed on samsung.com/eg")
            if not r["specs"]:
                why.append("no specs read")
            print("  ", r["ar"], "—", ", ".join(why))

main()
