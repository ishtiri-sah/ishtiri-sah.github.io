#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Give every section hub a data-grounded depth block: what actually differs, the
cheapest-vs-dearest comparison, and four questions people actually ask.

Everything here is computed from the section's own JSON: prices, stores, read times
and published specs. Nothing is written from memory, and no claim is made about a
product that its own page does not publish. The block is wrapped in markers, so
running the script again replaces it instead of adding a second copy.

Run from the repo root after the section builders:  python3 build/add-hub-depth.py
"""
import html
import json
import os
import re
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

START = "<!-- hub-depth:start -->"
END = "<!-- hub-depth:end -->"

# hub file, data file, plural label, spec keys worth comparing, one line of section advice
SECTIONS = [
    ("prices/laptops/index.html", "laptop-prices-2b.json", "لابتوب",
     ["المعالج", "الرام", "التخزين", "الشاشة", "كرت الشاشة", "نظام التشغيل"],
     "أهم حاجة تتأكد منها في اللابتوب: نظام التشغيل — فيه أجهزة بتيجي دوس أو فري دوس من غير ويندوز، "
     "وده بيفرق في التكلفة والاستخدام. وبعدها الضمان المنشور والرام."),
    ("prices/audio/index.html", "audio-prices-2b.json", "سماعة",
     ["النوع", "البطارية", "البلوتوث", "الاتصال", "الضمان"],
     "في السماعات الفرق الحقيقي في مدة البطارية المنشورة ونوع الوصلة، والضمان. "
     "مدة البطارية بتتكتب على صفحة المنتج بطريقة الشركة نفسها، فمش كل رقم بيتقاس بنفس الطريقة."),
    ("prices/air-conditioners/index.html", "ac-prices-2b.json", "تكييف",
     ["القدرة", "التبريد والتسخين", "كفاءة الطاقة", "الفلتر", "التركيب", "الضمان"],
     "في التكييفات أهم سطر هو «التركيب»: بعض الصفحات بتقول السعر لا يشمل التركيب، وبعضها تركيب مجاني. "
     "ده بيفرق في التكلفة النهائية أكتر من فرق السعر بين موديلين قريبين."),
    ("prices/kitchen/index.html", "kitchen-prices-2b.json", "بوتاجاز",
     ["عدد الشعلات", "الأبعاد", "نوع الوقود", "نوع التركيب", "الأمان", "الضمان"],
     "في البوتاجازات اتأكد من المقاس (60×60 ولا 60×90) ونوع التركيب (قائم بذاته ولا بلت إن) قبل السعر، "
     "لأن المقاس بيحدد اللي يركب في مطبخك أصلًا."),
    ("prices/watches/index.html", "watch-prices-2b.json", "ساعة ذكية",
     ["الشاشة", "المقاس", "البطارية", "المزايا المنشورة", "الضمان"],
     "في الساعات الذكية الفرق الأكبر في المقاس وسعة البطارية المنشورة، والتوافق مع الموبايل اللي معاك."),
    ("prices/furniture/index.html", "furniture-prices-raneen.json", "قطعة أثاث",
     ["النوع", "الخامة", "الأبعاد", "التنجيد", "الضمان", "مدة التوصيل المنشورة"],
     "في الأثاث المقاس الحقيقي بالسنتيمتر ومدة التوصيل المنشورة أهم من السعر، "
     "لأن القطعة اللي مش على مقاس الأوضة مش هتفيدك مهما كان سعرها."),
]


def ts_parts(ts):
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})", ts)
    y, mo, d, hh, mm, ss = (int(x) for x in m.groups())
    months = {1: "يناير", 2: "فبراير", 3: "مارس", 4: "أبريل", 5: "مايو", 6: "يونيو",
              7: "يوليو", 8: "أغسطس", 9: "سبتمبر", 10: "أكتوبر", 11: "نوفمبر", 12: "ديسمبر"}
    return f"{d} {months[mo]} {y}، {hh % 12 or 12}:{mm:02d}:{ss:02d} {'صباحاً' if hh < 12 else 'مساءً'}"


def egp(p):
    return f"{p:,}"


def build_block(rows, label, keys, advice, bp, lo=None, hi=None):
    cheapest = min(rows, key=lambda r: r["price"])
    dearest = max(rows, key=lambda r: r["price"])
    # the sentence above the table has to agree with the rows the reader sees: the page's own
    # data-p is that set, and a hub data file that lags it makes the arithmetic wrong
    if lo is not None and hi is not None:
        cheapest = dict(cheapest, price=lo)
        dearest = dict(dearest, price=hi)
    stores = sorted({r["store"] for r in rows})
    store_names = {"2B": "2B", "raneen": "رنين"}
    newest = max(rows, key=lambda r: r["ts"])
    oldest = min(rows, key=lambda r: r["ts"])
    # which specs really move between models
    varying = []
    for k in keys:
        vals = {dict(r["specs"]).get(k) for r in rows if dict(r["specs"]).get(k)}
        if len(vals) > 1:
            varying.append((k, len(vals)))
    varying.sort(key=lambda x: -x[1])
    top = " · ".join(k for k, _ in varying[:3]) or " · ".join(keys[:3])

    b = [START, '<div class="sec-h"><h2>إيه اللي بيفرق في ' + label + ' فعلًا</h2></div>']
    b.append(f"<p>{len(rows)} موديل في القايمة، من {egp(cheapest['price'])} جنيه لـ"
             f"{egp(dearest['price'])} جنيه، والفرق بين أرخص واحد وأغلى واحد "
             f"{egp(dearest['price'] - cheapest['price'])} جنيه. اللي بيتغيّر فعلًا بينهم: {bp.bdi(top)}. "
             f"الأسعار مقروءة من {len(stores)} متجر: {' و'.join(store_names.get(s, s) for s in stores)}، "
             f"وكل صف في الجداول فوق جنبه المتجر وتاريخ القراءة.</p>")
    b.append(f"<p>{advice}</p>")

    # cheapest vs dearest, spec by spec
    c_specs, d_specs = dict(cheapest["specs"]), dict(dearest["specs"])
    shared = [k for k in keys if c_specs.get(k) or d_specs.get(k)]
    if shared:
        b.append('<div class="sec-h"><h2>الأرخص والأغلى، بند بند</h2></div>')
        b.append('<table class="cmp"><thead><tr><th>البند</th>'
                 f'<th>{bp.bdi(cheapest["ar"].split("،")[0])} — {egp(cheapest["price"])} جنيه</th>'
                 f'<th>{bp.bdi(dearest["ar"].split("،")[0])} — {egp(dearest["price"])} جنيه</th>'
                 '</tr></thead><tbody>')
        for k in shared:
            b.append(f'<tr><th>{bp.bdi(k)}</th><td>{bp.bdi(c_specs.get(k, "مش منشورة على الصفحة"))}</td>'
                     f'<td>{bp.bdi(d_specs.get(k, "مش منشورة على الصفحة"))}</td></tr>')
        b.append("</tbody></table>")

    b.append('<div class="sec-h"><h2>أسئلة بتتكرر</h2></div>')
    b.append(f"<p><b>إيه أرخص {label} في القايمة؟</b> {bp.bdi(cheapest['ar'])} — "
             f"{egp(cheapest['price'])} جنيه على {store_names.get(cheapest['store'], cheapest['store'])}, "
             f"مقروء {ts_parts(cheapest['ts'])} بتوقيت القاهرة.</p>")
    b.append(f"<p><b>وإيه أغلى واحد؟</b> {bp.bdi(dearest['ar'])} — {egp(dearest['price'])} جنيه على "
             f"{store_names.get(dearest['store'], dearest['store'])}, مقروء {ts_parts(dearest['ts'])}.</p>")
    b.append(f"<p><b>الأسعار دي محدّثة إمتى؟</b> أحدث قراءة في القسم {ts_parts(newest['ts'])}، "
             f"وأقدم قراءة {ts_parts(oldest['ts'])}. كل سعر في الصفحة جنبه وقته، ومفيش سعر من غير تاريخ.</p>")
    b.append("<p><b>إزاي أتأكد قبل ما أدفع؟</b> افتح لينك المنتج من عمود المتجر في الجدول فوق. "
             "السعر هنا هو اللي كان على صفحة المتجر في لحظة القراءة، والمتجر بيغيّره من غير إشعار.</p>")
    b.append(END)
    return "\n".join(b)


def main():
    import importlib.util
    spec = importlib.util.spec_from_file_location("ps", os.path.join(HERE, "price-source.py"))
    ps = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ps)
    spec = importlib.util.spec_from_file_location("bp", os.path.join(HERE, "build-prices.py"))
    bp = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bp)
    changed = 0
    for hub, data_file, label, keys, advice in SECTIONS:
        path = os.path.join(ROOT, hub)
        if not os.path.exists(path):
            print("missing hub:", hub)
            continue
        rows = json.load(open(os.path.join(HERE, "data", data_file), encoding="utf-8"))["rows"]
        # The section JSON is a snapshot; price-history holds every read we made since. The
        # newest read wins, so a hub never shows the snapshot's old number next to a fresh row.
        hub_dir = os.path.dirname(hub) + "/"
        for r in rows:
            page = hub_dir + r["slug"] + ".html"
            price, ts = ps.resolve(page, r["price"], r.get("ts"))
            if price is not None:
                r["price"] = price
            if ts:
                r["ts"] = ts
        dp = [int(x) for x in re.findall(r'data-p="(\d+)"', open(path, encoding='utf-8').read())]
        block = build_block(rows, label, keys, advice, bp,
                            lo=min(dp) if dp else None, hi=max(dp) if dp else None)
        s = open(path, encoding="utf-8").read()
        if START in s and END in s:
            i, j = s.index(START), s.index(END) + len(END)
            new = s[:i] + block + s[j:]
        else:
            # before the "before you buy" section, else before the last strip
            marker = '<div class="sec-h"><h2>قبل ما تشتري'
            k = s.find(marker)
            if k < 0:
                k = s.rfind('<div class="pstrip">')
            if k < 0:
                print("no insertion point in", hub)
                continue
            new = s[:k] + block + "\n" + s[k:]
        if new != s:
            open(path, "w", encoding="utf-8").write(new)
            changed += 1
            print("depth block written:", hub, f"({len(rows)} rows)")
    print("hubs changed:", changed)


if __name__ == "__main__":
    main()
