#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Two more buying-question pages from the dated price data:
   /prices/20-30k.html  — Samsung phones from 20 to 30 thousand
   /prices/camera.html  — Samsung phones with OIS, rear camera by price
"""
import importlib.util, re
spec = importlib.util.spec_from_file_location("bp", ROOT + "/build/build-prices.py")
bp = importlib.util.module_from_spec(spec); spec.loader.exec_module(bp)
import rel as _rel
import os as _os
ROOT = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))

prices = bp.load_prices(); specs = bp.load_specs()

def fmt_mp(x):
    s = (x or "").strip()
    if not s:
        return None
    s = s.replace("ميجابيكسل", "ميجابكسل").replace(" MP", " ميجابكسل").replace("MP", "ميجابكسل")
    s = re.sub(r"\s+", " ", s).strip()
    return s

def cam_fmt(r):
    s = (r.get("rear") or "").strip()
    if not s:
        return None
    s = s.replace("ميجابيكسل", "ميجابكسل").replace(" MP", " ميجابكسل").replace("MP", "ميجابكسل")
    s = re.sub(r"\s+", " ", s).strip()
    return s

def variant(r):
    if r.get("ram") and r.get("storage"):
        return f'{r["ram"]} / {r["storage"]} جيجا'
    if r.get("storage"):
        return f'{r["storage"]} جيجا'
    return "—"

def table(rows, cols, extra=None):
    out = ['<div class="tw"><table class="cmp"><thead><tr>' + "".join(f"<th>{c}</th>" for c in cols) + "</tr></thead><tbody>"]
    for k, v in rows:
        r = specs.get(k) or {}
        slug = bp.DEV[k]["slug"]
        cells = [f'<a href="mobiles/{slug}.html">{bp.bdi(k)}</a>', bp.bdi(variant(r))]
        scr = bp.screen_fmt(r)
        cells.append(bp.bdi(scr) if scr else "—")
        if extra:
            cells += extra(r)
        cells.append(f'{bp.egp(v["price"])} جنيه')
        cells.append(bp.read_ts(v["ts"])["date"])
        out.append("<tr>" + "".join(f"<td>{c}</td>" for c in cells) + "</tr>")
    out.append("</tbody></table></div>")
    return "".join(out)

def page(canon, title, desc, h1, crumb, intro, rows, cols, sections, latest, related, extra=None):
    h = [bp.head(title, desc, canon, 1, extra_ld=bp.ld_breadcrumb(
            [("الرئيسية", "/"), ("الأسعار", "/prices/"), (crumb, canon)])),
         bp.header(1, "الأسعار"),
         '<div class="wrap"><div class="simple">',
         f'<span class="meta"><a href="../../index.html">الرئيسية</a> / <a href="../">الأسعار</a> / {crumb}</span>',
         f"<h1>{h1}</h1>",
         f'<div class="meta">بقلم محمود صلاح | آخر تحديث {latest["date"]}</div>',
         f'<p class="updline">الأسعار هنا مقروءة {latest["date"]}، {latest["clock"]} {latest["half"]} بتوقيت القاهرة، من صفحة كل منتج على samsung.com/eg.</p>',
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

# ---------- page 1: 20-30k ----------
band = [(k, v) for k, v in prices.items() if 20000 <= v["price"] < 30000]
band.sort(key=lambda kv: kv[1]["price"])
latest1 = bp.read_ts(max(v["ts"] for _, v in band))
t1 = "موبايلات سامسونج من 20 لـ30 ألف جنيه | اشتري صح"
d1 = (f"{len(band)} موبايلات سامسونج بين 20 و30 ألف جنيه، سعر كل واحد مقروء من متجر سامسونج مصر "
      f"في {latest1['date']}، والفرق بينهم في الكاميرا والشاشة والمساحة.")
assert len(t1) <= 60, len(t1)
assert len(d1) <= 160, len(d1)
intro1 = (f"<p>المدى ده هو اللي بيبدأ فيه الفرق الحقيقي: تحت 20 ألف كل حاجة متشابهة، وفوق 30 ألف بتدفع في حاجات "
          f"مش هتستخدمها كل يوم. هنا {len(band)} أجهزة من سامسونج مصر، وأرخصهم {band[0][0]} بـ{bp.egp(band[0][1]['price'])} جنيه.</p>")
sec1 = ['<div class="sec-h"><h2>إيه اللي بتاخده في المدى ده</h2></div>',
        "<p>أول حاجة بتتغير في المدى ده هي ثبات الكاميرا: كل الأجهزة اللي فوق 20 ألف في القايمة عندها OIS، "
        "واللي تحتها لأ. معناها صور أوضح في الإضاءة القليلة وفي الفيديو وأنت ماشي، ودي حاجة بتحس بيها "
        "من أول يوم مش رقم في ورقة مواصفات.</p>",
        "<p>تاني حاجة معدل تحديث الشاشة: الأجهزة هنا بتتفاوت بين 90 و120 هرتز، والفرق بيبان في السكرول "
        "والاستجابة. وتالت حاجة المساحة: كل الأجهزة في المدى ده 256 جيجا في النسخة اللي قرأنا سعرها، "
        "فلو بتخزن كتير مش هتحتاج تدفع زيادة عشانها.</p>",
        '<div class="sec-h"><h2>إزاي تختار بينهم</h2></div>',
        "<p>لو الكاميرا والثبات أهم حاجة ليك، الفرق بين أرخص واحد وأغلى واحد في المدى ده مش كبير في الكاميرا، "
        "لأن كلهم OIS بنفس العدسة الأساسية 50 ميجابكسل. الفرق الحقيقي في الشاشة والبروسيسور وسنين الدعم.</p>",
        "<p>ولو مش متأكد من المدى السعري نفسه، ابدأ من فهرس الأسعار وحدد ميزانيتك الأول، "
        "أو شوف صفحة الـ5G لو الشبكة هي اللي بتدور عليها.</p>"]
rel1 = _rel.related_for("20-30k.html", [("كل الموديلات بأسعارها", "models/"), ("كل أسعار الموبايلات", "mobiles/"), ("إزاي تختار موبايل في مصر", "../../phones.html")])
open(ROOT + "/prices/20-30k.html", "w", encoding="utf-8").write(
    page("/prices/20-30k.html", t1, d1, "موبايلات سامسونج من 20 لـ30 ألف جنيه", "من 20 لـ30 ألف",
         intro1, band, ["الموديل", "الرام والمساحة", "الشاشة", "معدل التحديث", "السعر", "مقروء في"], sec1, latest1, rel1,
         extra=lambda r: [bp.bdi(r.get("hz") or "—")]))
print("wrote /prices/20-30k.html rows:", len(band), [k for k, _ in band])

# ---------- page 2: camera ----------
cam = [(k, v) for k, v in prices.items() if (specs.get(k) or {}).get("ois") == "نعم"]
cam.sort(key=lambda kv: kv[1]["price"])
latest2 = bp.read_ts(max(v["ts"] for _, v in cam))
t2 = "موبايلات سامسونج بكاميرا ثابتة: OIS وأسعارها | اشتري صح"
d2 = (f"{len(cam)} موبايلات سامسونج بكاميرا أساسية ثابتة (OIS)، سعر كل واحد مقروء من متجر سامسونج مصر "
      f"في {latest2['date']}، والفرق في الميجابكسل والعدسات.")
assert len(t2) <= 60, len(t2)
assert len(d2) <= 160, len(d2)
intro2 = (f"<p>لو بتصور كتير، الرقم اللي بيفرق مش الميجابكسل، هو ثبات الكاميرا. القايمة دي فيها "
          f"{len(cam)} جهاز من سامسونج مصر بكاميرا أساسية ثابتة (OIS) حسب صفحة الشركة، "
          f"وأرخصهم {cam[0][0]} بـ{bp.egp(cam[0][1]['price'])} جنيه.</p>")
sec2 = ['<div class="sec-h"><h2>OIS يعني إيه في الاستخدام</h2></div>',
        "<p>OIS هو تثبيت بصري: العدسة بتتحرك عكس اهتزاز إيدك. النتيجة إن الصور في الإضاءة القليلة بتطلع أوضح، "
        "والفيديو وأنت ماشي بيبقى أهدى. الجهاز اللي من غير OIS بيحتاج إضاءة أحسن أو تستند على حاجة عشان تطلع صورة نضيفة.</p>",
        '<div class="sec-h"><h2>الميجابكسل مش الحكم</h2></div>',
        "<p>أغلب الأجهزة هنا كاميرتها الأساسية 50 ميجابكسل، ومع ذلك الصور مش زي بعض. الفرق في حجم السنسور "
        "والمعالجة والعدسة التانية: عدسة التيليفوتو (التقريب) بتفرق أكتر من رقم الميجابكسل، "
        "والـ200 ميجابكسل موجودة في أجهزة Ultra بس.</p>",
        "<p>وقبل ما تقرر، بص على الكاميرا الأمامية لو بتصور نفسك كتير، وعلى المساحة لو بتصور فيديو، "
        "لأن الفيديو بياخد مساحة أسرع من الصور بكتير.</p>",
        '<div class="sec-h"><h2>مين مش في القايمة</h2></div>',
        "<p>الأجهزة الاقتصادية تحت 20 ألف مش هنا لأن كاميرتها الأساسية من غير OIS حسب صفحة سامسونج مصر. "
        "لو ميزانيتك أقل من كده، شوف صفحة تحت 15 ألف وقارن على أساس الإضاءة مش الثبات.</p>"]
rel2 = _rel.related_for("camera.html", [("كل الموديلات بأسعارها", "models/"), ("كل المقارنات", "../../comps.html"), ("إزاي تختار موبايل في مصر", "../../phones.html")])
open(ROOT + "/prices/camera.html", "w", encoding="utf-8").write(
    page("/prices/camera.html", t2, d2, "موبايلات سامسونج بكاميرا ثابتة (OIS)", "الكاميرا والثبات",
         intro2, cam, ["الموديل", "الرام والمساحة", "الشاشة", "الكاميرا الخلفية", "الأمامية", "السعر", "مقروء في"], sec2, latest2, rel2,
         extra=lambda r: [bp.bdi(cam_fmt(r) or "—"), bp.bdi(fmt_mp(r.get("front")) or "—")]))
print("wrote /prices/camera.html rows:", len(cam))
