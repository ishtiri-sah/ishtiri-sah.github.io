#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Buying-question page: Samsung 5G phones in Egypt, prices dated."""

# FROZEN 2026-12-14: the published HTML is the source of truth. Running this builder
# rewrites live pages with a newer template (it drops the search script and the
# hub-depth/pstrip blocks), so it refuses to run unless ALLOW_REBUILD=1 is set on purpose.
import os as _os
if _os.environ.get('ALLOW_REBUILD') != '1':
    raise SystemExit('%s is frozen: the published HTML is the source. Set ALLOW_REBUILD=1 to rebuild on purpose.'
                     % _os.path.basename(__file__))
import importlib.util, os
spec = importlib.util.spec_from_file_location("bp", ROOT + "/build/build-prices.py")
bp = importlib.util.module_from_spec(spec); spec.loader.exec_module(bp)
import rel as _rel
import os as _os
ROOT = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))

prices = bp.load_prices(); specs = bp.load_specs()
rows = [(k, v) for k, v in prices.items() if "5G" in k]
rows.sort(key=lambda kv: kv[1]["price"])
latest = bp.read_ts(max(v["ts"] for _, v in rows))
cheapest = rows[0]

title = "موبايلات سامسونج 5G في مصر وأسعارها | اشتري صح"
desc = (f"{len(rows)} موبايلات سامسونج بشبكة 5G في مصر، سعر كل واحد مقروء من متجر سامسونج مصر "
        f"في {latest['date']}، وأرخصهم {cheapest[0]}.")
assert len(title) <= 60, (len(title), title)
assert len(desc) <= 160, (len(desc), desc)

canon = "/prices/5g.html"
h = [bp.head(title, desc, canon, 1, extra_ld=bp.ld_breadcrumb(
        [("الرئيسية", "/"), ("الأسعار", "/prices/"), ("موبايلات 5G", canon)])),
     bp.header(1, "الأسعار"),
     '<div class="wrap"><div class="simple">',
     '<span class="meta"><a href="../../index.html">الرئيسية</a> / <a href="../">الأسعار</a> / موبايلات 5G</span>',
     "<h1>موبايلات سامسونج 5G في مصر وأسعارها</h1>",
     f'<div class="meta">بقلم محمود صلاح | آخر تحديث {latest["date"]}</div>',
     f'<p class="updline">الأسعار هنا مقروءة {latest["date"]}، {latest["clock"]} {latest["half"]} بتوقيت القاهرة، من صفحة كل منتج على samsung.com/eg.</p>',
     f'<p>أرخص جهاز 5G من سامسونج في القايمة دلوقتي هو {cheapest[0]} بـ{latest and bp.egp(cheapest[1]["price"])} جنيه، '
     f'والفرق بينه وبين أغلى واحد مش في الشبكة، لأن كلهم 5G. الفرق في معدل تحديث الشاشة، والكاميرا، والمساحة، ووزن الجهاز.</p>',
     '<div class="sec-h"><h2>الأجهزة وسعرها وتاريخ قراءته</h2></div>',
     '<div class="tw"><table class="cmp"><thead><tr><th>الموديل</th><th>الرام والمساحة</th><th>الشاشة</th><th>معدل التحديث</th><th>السعر</th><th>مقروء في</th></tr></thead><tbody>']
for k, v in rows:
    r = specs.get(k) or {}
    slug = bp.DEV[k]["slug"]
    ram = f'{r.get("ram")} / {r.get("storage")} جيجا' if r.get("ram") else (f'{r.get("storage")} جيجا' if r.get("storage") else "—")
    scr = bp.screen_fmt(r) if r else None
    hz = r.get("hz") or "—"
    h.append(f'<tr><td><a href="mobiles/{slug}.html">{k}</a></td>'
             f'<td>{bp.bdi(ram)}</td><td>{bp.bdi(scr) if scr else "—"}</td>'
             f'<td>{bp.bdi(hz)}</td>'
             f'<td class="num">{bp.egp(v["price"])} جنيه</td><td>{latest["date"]}</td></tr>')
h += ['</tbody></table></div>',
      '<p class="src">المساحة والرام في الجدول هي نسخة الجهاز اللي سعرها متقرؤ من صفحة سامسونج مصر، '
      'ونفس الموديل ممكن يكون ليه نسخة تانية بمساحة أو رام مختلفة وبسعر مختلف.</p>',
      '<div class="sec-h"><h2>إيه اللي بتدفع فيه الفرق</h2></div>',
      "<p>كل الأجهزة دي 5G، فمفيش سبب تدفع زيادة عشان الشبكة. الفرق الحقيقي بين أرخص واحد وأغلى واحد "
      "في القايمة بيظهر في ثلاث حاجات: معدل تحديث الشاشة، والكاميرا وثباتها، ووزن الجهاز في إيدك.</p>",
      "<p>معدل التحديث هو أسهل حاجة تحس بيها في الاستخدام اليومي: 90 هرتز و120 هرتز فرقهم واضح في السكرول، "
      "ومش فرق بتحسه في الصور. لو استخدامك قراءة وسوشيال ميديا، مش هتخسر حاجة كبيرة مع الأقل. "
      "ولو بتلعب أو بتصور فيديو كتير، الفرق يستاهل.</p>",
      '<div class="sec-h"><h2>قبل ما تختار</h2></div>',
      "<p>اسأل نفسك سؤال واحد: هتستخدم الجهاز كام سنة؟ الجهاز اللي هيفضل معاك 4 سنين يستاهل تدفع فيه زيادة "
      "عن اللي هتبدله بعد سنتين. وبعدها شوف المساحة، لأن الفرق بين 128 و256 جيجا مش بيظهر في أول شهر، "
      "بيظهر بعد سنة من الصور والفيديوهات.</p>",
      '<div class="sec-h"><h2>اقرأ كمان</h2></div>',
      _rel.strip("5g.html", [("أسعار الموبايلات كلها", "mobiles/"), ("فهرس كل الموديل", "models/"), ("إزاي تختار موبايل في مصر", "../../phones.html")]),
      f'<p class="src">الأسعار والمواصفات: صفحات المنتج على سامسونج مصر (samsung.com/eg)، مقروءة {latest["date"]} الساعة {latest["clock"]} {latest["half"]} بتوقيت القاهرة. '
      'السعر بيتبدل من غير إشعار، فاتأكد من صفحة المنتج يوم الشراء.</p>',
      "</div></div>", bp.footer(1),
      "</body></html>"]
open(ROOT + "/prices/5g.html", "w", encoding="utf-8").write("\n".join(h))
print("wrote /prices/5g.html rows:", len(rows), [k for k,_ in rows])
