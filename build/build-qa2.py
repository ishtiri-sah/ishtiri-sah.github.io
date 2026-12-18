#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Three more buying-question pages from held data:
   /prices/120hz.html    — phones with a 120 Hz screen
   /prices/updates.html  — how long Samsung Egypt says each phone stays supported
   /prices/light.html    — the lightest Samsung phones
"""
import importlib.util, re
import os as _os
ROOT = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("bp", ROOT + "/build/build-prices.py")
bp = importlib.util.module_from_spec(spec); spec.loader.exec_module(bp)

prices = bp.load_prices(); specs = bp.load_specs()

def clean(x):
    return (x or "").replace("\u202e", "").replace("\u202c", "").strip()

def hz_num(r):
    m = re.search(r"(\d+)", clean(r.get("hz")))
    return int(m.group(1)) if m else None

def weight_num(r):
    m = re.search(r"(\d+)", clean(r.get("weight")))
    return int(m.group(1)) if m else None

MONTHS = {"يناير":1,"فبراير":2,"مارس":3,"أبريل":4,"مايو":5,"يونيو":6,"يوليو":7,
          "أغسطس":8,"سبتمبر":9,"أكتوبر":10,"نوفمبر":11,"ديسمبر":12}

def upd_key(r):
    s = clean(r.get("updates"))
    m = re.match(r"(\d+)\s+(\S+)\s+(\d{4})", s)
    if not m:
        return None
    d, mo, y = int(m.group(1)), MONTHS.get(m.group(2)), int(m.group(3))
    if not mo:
        return None
    return (y, mo, d)

def variant(r):
    if r.get("ram") and r.get("storage"):
        return f'{r["ram"]} / {r["storage"]} جيجا'
    return f'{r["storage"]} جيجا' if r.get("storage") else "—"

def table(rows, cols, extra):
    out = ['<div class="tw"><table class="cmp"><thead><tr>' + "".join(f"<th>{c}</th>" for c in cols) + "</tr></thead><tbody>"]
    for k, v in rows:
        r = specs.get(k) or {}
        cells = [f'<a href="mobiles/{bp.DEV[k]["slug"]}.html">{bp.bdi(k)}</a>', bp.bdi(variant(r))]
        scr = bp.screen_fmt(r)
        cells.append(bp.bdi(scr) if scr else "—")
        cells += extra(r)
        cells.append(f'{bp.egp(v["price"])} جنيه')
        cells.append(bp.read_ts(v["ts"])["date"])
        out.append("<tr>" + "".join(f"<td>{c}</td>" for c in cells) + "</tr>")
    out.append("</tbody></table></div>")
    return "".join(out)

def page(canon, title, desc, h1, crumb, intro, rows, cols, sections, latest, related, extra):
    h = [bp.head(title, desc, canon, 1, extra_ld=bp.ld_breadcrumb(
            [("الرئيسية", "/"), ("الأسعار", "/prices/"), (crumb, canon)])),
         bp.header(1, "الأسعار"),
         '<div class="wrap"><div class="simple">',
         f'<span class="meta"><a href="../../index.html">الرئيسية</a> / <a href="../">الأسعار</a> / {crumb}</span>',
         f"<h1>{h1}</h1>",
         f'<div class="meta">بقلم محمود صلاح | آخر تحديث {latest["date"]}</div>',
         f'<p class="updline">الأسعار هنا مقروءة {latest["date"]}، {latest["clock"]} {latest["half"]} بتوقيت القاهرة، '
         'والمواصفات من صفحة كل منتج على samsung.com/eg.</p>',
         intro,
         '<div class="sec-h"><h2>الأجهزة وسعرها وتاريخ قراءته</h2></div>',
         table(rows, cols, extra),
         '<p class="src">المساحة والرام في الجدول هي نسخة الجهاز اللي سعرها متقرؤ من صفحة سامسونج مصر، '
         'ونفس الموديل ممكن يكون ليه نسخة تانية بمساحة أو رام مختلفة وبسعر مختلف.</p>']
    h += sections
    h.append('<div class="sec-h"><h2>اقرأ كمان</h2></div>')
    h.append('<div class="pstrip">' + "".join(f'<a href="{u}">{t}</a>' for t, u in related) + "</div>")
    h.append(f'<p class="src">الأسعار والمواصفات: صفحات المنتج على سامسونج مصر (samsung.com/eg)، مقروءة {latest["date"]} '
             f'الساعة {latest["clock"]} {latest["half"]} بتوقيت القاهرة. السعر بيتبدل من غير إشعار، فاتأكد من صفحة المنتج يوم الشراء.</p>')
    h += ["</div></div>", bp.footer(1), "</body></html>"]
    return bp.iso_html("\n".join(h))

import rel as _rel

def related_for(me, extra=()):
    return _rel.related_for(me, extra)

# ---------- 1) 120 Hz ----------
rows = [(k, v) for k, v in prices.items() if hz_num(specs.get(k) or {}) == 120]
rows.sort(key=lambda kv: kv[1]["price"])
latest = bp.read_ts(max(v["ts"] for _, v in rows))
t = "موبايلات سامسونج بشاشة 120 هرتز وأسعارها | اشتري صح"
d = (f"{len(rows)} موبايلات سامسونج بشاشة 120 هرتز، سعر كل واحد مقروء من متجر سامسونج مصر في {latest['date']}، "
     "والفرق بينهم في نوع الشاشة والكاميرا والمساحة.")
assert len(t) <= 60, len(t); assert len(d) <= 160, len(d)
intro = (f"<p>معدل تحديث الشاشة هو الفرق اللي بتحسه في إيدك قبل أي رقم تاني. الشاشة الـ120 هرتز بتعيد الرسم "
         f"مرتين في نفس الوقت اللي الشاشة الـ60 هرتز بترسم فيه مرة، فالسكرول والتنقل بيبقوا أنعم. "
         f"القايمة دي فيها {len(rows)} جهاز من سامسونج مصر معدل شاشته 120 هرتز حسب صفحة الشركة، "
         f"وأرخصهم {rows[0][0]} بـ{bp.egp(rows[0][1]['price'])} جنيه.</p>")
sec = ['<div class="sec-h"><h2>الـ120 هرتز بتفرق في إيه فعلاً</h2></div>',
       "<p>الفرق بيبان في حاجتين: السكرول في التطبيقات الطويلة، والحركة في الألعاب اللي بتدعم المعدل ده. "
       "في القراءة والصور مش هتلاحظ فرق كبير، وده اللي يخليك متدفعش زيادة عشانه لو استخدامك كده.</p>",
       "<p>وفي حاجة تانية بتتغير مع المعدل الأعلى: البطارية. الشاشة الـ120 هرتز بتسحب أكتر من الـ60، "
       "وعشان كده بعض الأجهزة بتخليك تنزّل المعدل بنفسك من الإعدادات لو عايز توفير.</p>",
       '<div class="sec-h"><h2>إزاي تختار من القايمة</h2></div>',
       "<p>كل الأجهزة هنا 120 هرتز، فمش دي اللي تفرق بينهم. الفرق في نوع الشاشة نفسها، وفي الكاميرا، وفي المساحة. "
       "ابدأ من أرخص واحد لو الشبكة والكاميرا مش أولوية، واطلع لفوق لو عايز تثبيت كاميرا أو مساحة أكبر.</p>",
       "<p>ولو الميزانية هي اللي بتحكم، شوف صفحة تحت 15 ألف الأول، لأن أرخص جهاز 120 هرتز في القايمة "
       f"سعره {bp.egp(rows[0][1]['price'])} جنيه.</p>"]
open(ROOT + "/prices/120hz.html","w",encoding="utf-8").write(page(
    "/prices/120hz.html", t, d, "موبايلات سامسونج بشاشة 120 هرتز", "شاشة 120 هرتز", intro, rows,
    ["الموديل","الرام والمساحة","الشاشة","معدل التحديث","السعر","مقروء في"], sec, latest,
    related_for("120hz.html", [("كل أسعار الموبايلات","mobiles/")]),
    lambda r: [bp.bdi(f"{hz_num(r)} Hz")]))
print("120hz rows:", len(rows), [k for k,_ in rows])

# ---------- 2) updates ----------
rows2 = [(k, v) for k, v in prices.items() if upd_key(specs.get(k) or {})]
rows2.sort(key=lambda kv: upd_key(specs[kv[0]]), reverse=True)
latest2 = bp.read_ts(max(v["ts"] for _, v in rows2))
missing = sorted(k for k in prices if not upd_key(specs.get(k) or {}))
t2 = "دعم تحديثات سامسونج: مين هيفضل مدعوم لحد امتى | اشتري صح"
d2 = (f"{len(rows2)} موبايلات سامسونج بنشر تاريخ انتهاء دعم التحديثات على صفحتها في مصر، مرتبة من الأطول دعمًا، "
      f"وسعر كل واحد مقروء {latest2['date']}.")
assert len(t2) <= 60, len(t2); assert len(d2) <= 160, len(d2)
intro2 = (f"<p>لو هتفضل معاك الجهاز سنين، تاريخ انتهاء دعم التحديثات أهم من أي رقم في ورقة المواصفات. "
          f"صفحات سامسونج مصر بتنشر التاريخ ده لبعض الموديلات، و{len(rows2)} جهاز في القايمة عندهم تاريخ منشور، "
          f"مرتبين من الأطول دعمًا للأقصر.</p>")
sec2 = ['<div class="sec-h"><h2>الدعم معناه إيه في الاستخدام</h2></div>',
        "<p>طول الدعم معناه إنك هتاخد تحديثات أمان وإصلاحات بعد ما الجهاز ينزل بسنين، "
        "وإن تطبيقات البنوك والتطبيقات اللي بتشترط نظام حديث هتفضل شغالة عليه. "
        "الجهاز اللي دعمه بيخلص بدري بيبقى أول واحد يتأخر في التحديثات اللي بعد كده.</p>",
        "<p>وفي وقت البيع: الجهاز المدعوم بيتبيع أسرع وبسعر أحسن، لأن اللي بيشتريه عارف إنه مش هيقف عن التحديثات "
        "بعد شهر.</p>",
        '<div class="sec-h"><h2>ليه مش كل الموديلات في القايمة</h2></div>',
        "<p>" + ("، ".join(missing) if missing else "كل الموديلات") +
        " صفحاتهم على سامسونج مصر مش ناشرة تاريخ انتهاء الدعم، فمش بنحط رقم من عندنا. "
        "لو التاريخ ده مهم ليك، ده سبب كافي إنك تختار من اللي فوق.</p>",
        '<div class="sec-h"><h2>إزاي تستخدم الجدول</h2></div>',
        "<p>قارن تاريخين بس: تاريخ انتهاء الدعم، وسعر الجهاز. الفرق في السعر لو مش كبير، خد الأطول دعمًا. "
        "ولو الفرق كبير، احسبها على سنين الاستخدام اللي فاضلة للجهاز.</p>"]
open(ROOT + "/prices/updates.html","w",encoding="utf-8").write(page(
    "/prices/updates.html", t2, d2, "دعم التحديثات: مين هيفضل مدعوم لحد امتى", "دعم التحديثات", intro2, rows2,
    ["الموديل","الرام والمساحة","الشاشة","الدعم لحد","السعر","مقروء في"], sec2, latest2,
    related_for("updates.html", [("كل الموديلات بأسعارها","models/")]),
    lambda r: [bp.bdi(clean(r.get("updates")))]))
print("updates rows:", len(rows2), "missing:", missing)

# ---------- 3) light ----------
rows3 = [(k, v) for k, v in prices.items() if weight_num(specs.get(k) or {})]
rows3.sort(key=lambda kv: weight_num(specs[kv[0]]))
latest3 = bp.read_ts(max(v["ts"] for _, v in rows3))
t3 = "أخف موبايلات سامسونج في مصر بأسعارها | اشتري صح"
d3 = (f"{len(rows3)} موبايلات سامسونج مرتبة من الأخف للأتقل، بوزن كل واحد من صفحة الشركة في مصر، "
      f"وسعره مقروء {latest3['date']}.")
assert len(t3) <= 60, len(t3); assert len(d3) <= 160, len(d3)
intro3 = (f"<p>الوزن حاجة بتفرق كل يوم وأنت ماسك الموبايل بإيد واحدة، ومحدش بيقيسها في المحلات. "
          f"القايمة دي فيها {len(rows3)} جهاز من سامسونج مصر مرتبين من الأخف للأتقل، "
          f"وأخفهم {rows3[0][0]} بـ{weight_num(specs[rows3[0][0]])} جرام.</p>")
sec3 = ['<div class="sec-h"><h2>الوزن بيفرق في إيه</h2></div>',
        "<p>الفرق بين 170 و200 جرام مش رقم على الورق، هو فرق في الإحساس وأنت شايل الموبايل في جيبك أو "
        "بتستخدمه بيد واحدة على السرير. الفرق بيبان أكتر لو البطارية والجراب بيضيفوا وزن تاني فوق وزن الجهاز.</p>",
        '<div class="sec-h"><h2>الوزن والبطارية بيمشوا مع بعض</h2></div>',
        "<p>الأجهزة الأخف عادة بتبقى ببطارية أصغر أو جسم مختلف، والأتقل بتبقى ببطارية أكبر. "
        "فلو بتشحن مرة في اليوم ومحتاج بطارية كبيرة، الوزن الزيادة دي مقبولة. "
        "ولو شغلك مكتبي وبتشحن في أي وقت، خد الأخف.</p>",
        '<div class="sec-h"><h2>قبل ما تختار</h2></div>',
        "<p>شوف وزن الجهاز اللي في إيدك دلوقتي الأول، وقارنه باللي في الجدول. لو الفرق 20 جرام أو أكتر، "
        "هتحسه من أول يوم. ولو أقل من كده، الوزن مش سبب كافي تختار على أساسه.</p>"]
open(ROOT + "/prices/light.html","w",encoding="utf-8").write(page(
    "/prices/light.html", t3, d3, "أخف موبايلات سامسونج في مصر", "أخف الموبايلات", intro3, rows3,
    ["الموديل","الرام والمساحة","الشاشة","الوزن","السعر","مقروء في"], sec3, latest3,
    related_for("light.html", [("كل أسعار الموبايلات","mobiles/")]),
    lambda r: [bp.bdi(f"{weight_num(r)} جرام")]))
print("light rows:", len(rows3), [k for k,_ in rows3][:5])
