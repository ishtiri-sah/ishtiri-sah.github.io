#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""One buying-question page: Samsung phones under 15,000 EGP, prices dated."""

# FROZEN 2026-12-14: the published HTML is the source of truth. Running this builder
# rewrites live pages with a newer template (it drops the search script and the
# hub-depth/pstrip blocks), so it refuses to run unless ALLOW_REBUILD=1 is set on purpose.
import os as _os
if _os.environ.get('ALLOW_REBUILD') != '1':
    raise SystemExit('%s is frozen: the published HTML is the source. Set ALLOW_REBUILD=1 to rebuild on purpose.'
                     % _os.path.basename(__file__))
import importlib.util, os, sys
spec = importlib.util.spec_from_file_location("bp", ROOT + "/build/build-prices.py")
bp = importlib.util.module_from_spec(spec); spec.loader.exec_module(bp)
import rel as _rel
import os as _os
ROOT = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))

prices = bp.load_prices(); specs = bp.load_specs()
rows = [(k, v) for k, v in prices.items() if v["price"] <= 15000]
rows.sort(key=lambda kv: kv[1]["price"])
latest = bp.read_ts(max(v["ts"] for _, v in rows))

def sp(k):
    r = specs.get(k) or {}
    return r

title = "موبايلات سامسونج تحت 15 ألف جنيه في مصر | اشتري صح"
desc = (f"{len(rows)} موبايلات سامسونج تحت 15 ألف جنيه، بسعر كل واحد منهم مقروء من متجر سامسونج مصر "
        f"في {latest['date']}، والفرق بينهم في المساحة والشاشة وسنين الدعم.")
assert len(title) <= 60, (len(title), title)
assert len(desc) <= 160, (len(desc), desc)

canon = "/prices/under-15k.html"
h = [bp.head(title, desc, canon, 1, extra_ld=bp.ld_breadcrumb(
        [("الرئيسية", "/"), ("الأسعار", "/prices/"), ("تحت 15 ألف جنيه", canon)])),
     bp.header(1, "الأسعار"),
     '<div class="wrap"><div class="simple">',
     '<span class="meta"><a href="../../index.html">الرئيسية</a> / <a href="../">الأسعار</a> / تحت 15 ألف جنيه</span>',
     "<h1>موبايلات سامسونج تحت 15 ألف جنيه</h1>",
     f'<div class="meta">بقلم محمود صلاح | آخر تحديث {latest["date"]}</div>',
     f'<p class="updline">الأسعار هنا مقروءة {latest["date"]}، {latest["clock"]} {latest["half"]} بتوقيت القاهرة، من صفحة كل منتج على samsung.com/eg.</p>',
     "<p>دي مش قايمة أسعار بس. السؤال اللي بيفرق: إنت هتاخد إيه مقابل الفلوس في المدى ده؟ "
     "الأجهزة اللي تحت 15 ألف بتتشابه في الشاشة والبطارية، والفرق الحقيقي في المساحة والرام وسنين التحديثات.</p>",
     '<div class="sec-h"><h2>الأجهزة وسعرها وتاريخ قراءته</h2></div>',
     '<div class="tw"><table class="cmp"><thead><tr><th>الموديل</th><th>الرام والمساحة</th><th>الشاشة</th><th>السعر</th><th>مقروء في</th></tr></thead><tbody>']
for k, v in rows:
    r = sp(k); slug = bp.DEV[k]["slug"]
    ram = f'{r.get("ram")} / {r.get("storage")} جيجا' if r.get("ram") else (f'{r.get("storage")} جيجا' if r.get("storage") else "—")
    scr = bp.screen_fmt(r) if r else None
    h.append(f'<tr><td><a href="mobiles/{slug}.html">{k}</a></td>'
             f'<td>{bp.bdi(ram)}</td><td>{bp.bdi(scr) if scr else "—"}</td>'
             f'<td class="num">{bp.egp(v["price"])} جنيه</td><td>{latest["date"]}</td></tr>')
h += ['</tbody></table></div>',
      '<div class="sec-h"><h2>إيه اللي بيفرق فعلاً</h2></div>',
      "<p>أرخص جهاز في القايمة هو أول واحد، وأغلى واحد مش بالضرورة أحسن حاجة ليك. "
      "الفرق بين أرخص جهاز وأغلى واحد في المدى ده بيظهر في ثلاث حاجات: مساحة التخزين، والرام، وعدد سنين التحديثات. "
      "الشاشة والبطارية قريبين من بعض في الفئة دي، فمش هما اللي يخليك تدفع الفرق.</p>",
      "<p>لو هتفضل معاك سنين، دوّر على عدد الترقيات الأول. ولو بتخزن صور وفيديوهات كتير، المساحة أهم من أي حاجة تانية. "
      "وقبل ما تدفع، اتأكد من نسخة المساحة والرام، لأن نفس الموديل بيتبيع بأكتر من نسخة وبفرق سعر.</p>",
      '<div class="sec-h"><h2>اقرأ المقارنة قبل ما تقرر</h2></div>',
      _rel.strip("under-15k.html", [("أسعار الموبايلات كلها", "mobiles/"), ("فهرس كل الموديل", "models/"), ("إزاي تختار موبايل في مصر", "../../phones.html")]),
      f'<p class="src">الأسعار والمواصفات: صفحات المنتج على سامسونج مصر (samsung.com/eg)، مقروءة {latest["date"]} الساعة {latest["clock"]} {latest["half"]} بتوقيت القاهرة. '
      'السعر بيتبدل من غير إشعار، فاتأكد من صفحة المنتج يوم الشراء.</p>',
      "</div></div>", bp.footer(1),
      "</body></html>"]
open(ROOT + "/prices/under-15k.html", "w", encoding="utf-8").write("\n".join(h))
print("wrote /prices/under-15k.html rows:", len(rows))
