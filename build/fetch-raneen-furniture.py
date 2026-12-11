#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Read furniture prices off raneen.com product pages and write the data file the
furniture builder consumes.

raneen product pages return 405 to a browser but serve fine to curl, so every read
here is a plain curl of the Arabic product page. For each product this records the
price shown on the page, the read time in Cairo, the specs the page publishes, and
the product image downloaded from the same page (resized to 1000 px on the long
edge). A spec key the page leaves blank is written as «مش منشورة»; nothing is filled
in from memory.

Run from the repo root:  python3 build/fetch-raneen-furniture.py
"""
import io, json, os, re, subprocess, sys, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT_JSON = os.path.join(HERE, "data", "furniture-prices-raneen.json")
IMG_DIR = os.path.join(ROOT, "img", "furniture")
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120 Safari/537.36")

# slug (our page name), raneen path, Arabic name as it will appear on the page
PRODUCTS = [
    ("kneba-maqadin-zan-200", "2-seats-sofa-beech-wood-200-75-85-beige",
     "كنبة بمقعدين، خشب زان، قماش قطيفة، 200×75×85 سم — بيج"),
    ("serir-king-musky-120", "king-size-bed-musky-wood-and-linen-fabric-120-160-195-cm-beige",
     "سرير كينج خشب موسكي وكتان كويا، 120×160×195 سم — بيج"),
    ("tarabeeza-sufra-4-karasi", "dining-table-4-chairs",
     "ترابيزة طعام + 4 كراسي، هيكل معدني مطلي، 5 قطع — بني أسود"),
    ("dolab-shib-board-176", "chipboard-wood-wardrobe-176-80-40-cm-white-1",
     "دولاب شيب بورد، 176×80×40 سم، بابين — أبيض"),
    ("gazama-shib-board-60", "chipboard-shoe-rack-2-doors-60x30x90-cm-brown",
     "جزامة شيب بورد، درفتين، 60×30×90 سم — بني"),
]

# page spec key -> label on our page, in the order we show them
SPEC_KEYS = [
    ("نوع الكنبة", "النوع"), ("نوع السرير", "النوع"), ("نوع الدولاب", "النوع"),
    ("نوع الجزامة", "النوع"), ("شكل ترابيزة السفرة", "شكل الترابيزة"),
    ("خامة الكنبة", "الخامة"), ("الخامة", "الخامة"), ("خامة السرير", "الخامة"),
    ("خامة الدولاب", "الخامة"), ("خامة غرفة السفرة", "الخامة"),
    ("نوع التنجيد", "التنجيد"), ("خامة تنجيد اللوح الأمامي للسرير", "تنجيد اللوح الأمامي"),
    ("الابعاد", "الأبعاد"), ("ابعاد السرير (سم)", "الأبعاد"), ("ابعاد غرفة السفرة", "الأبعاد"),
    ("عرض السرير", "عرض السرير"), ("عدد ألواح السرير", "عدد ألواح السرير"),
    ("عدد القطع", "عدد القطع"), ("الفئة المستهدفة للسرير", "الفئة"),
    ("اللون", "اللون"), ("الضمان", "الضمان"), ("البائع", "البائع على رنين"),
    ("مدة التوصيل", "مدة التوصيل المنشورة"),
]


def curl(url):
    r = subprocess.run(["curl", "-s", "-A", UA, "--max-time", "40", url],
                       capture_output=True, text=True)
    if not r.stdout:
        sys.exit("empty response for " + url)
    return r.stdout


def clean(x):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", x)).strip()


def read_page(path):
    html = curl("https://www.raneen.com/ar/" + path)
    price = re.findall(r'itemprop="price"[^>]*content="([\d.]+)"', html)
    if not price:
        sys.exit("no price on " + path)
    stock_ok = ("متوفر فى المخزون" in html) and ('schema.org\\/InStock' in html
                                                 or "schema.org/InStock" in html)
    specs = {}
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", html, re.S):
        cells = [clean(c) for c in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", row, re.S)]
        cells = [c for c in cells if c]
        if len(cells) == 2 and cells[0] in dict(SPEC_KEYS):
            specs.setdefault(cells[0], cells[1])
    imgs = re.findall(r"https://www\.raneen\.com/media/catalog/product/[^\"']+?\.(?:jpg|jpeg|png|webp)", html)
    img = imgs[0] if imgs else None
    return dict(price=int(float(price[0])), stock=stock_ok, specs=specs, img=img,
                title=clean(re.findall(r"<title>([^<]*)", html)[0]).replace("| رنين.كوم", "").strip())


def save_img(url, slug):
    from PIL import Image
    raw = subprocess.run(["curl", "-s", "-A", UA, "--max-time", "60", url], capture_output=True).stdout
    im = Image.open(io.BytesIO(raw)).convert("RGB")
    im.thumbnail((1000, 1000))
    os.makedirs(IMG_DIR, exist_ok=True)
    name = slug + ".jpg"
    im.save(os.path.join(IMG_DIR, name), "JPEG", quality=86, optimize=True)
    return dict(src="img/furniture/" + name, w=im.size[0], h=im.size[1], source=url,
                credit="صورة المنتج من صفحة المنتج على رنين")


def main():
    rows = []
    for slug, path, ar in PRODUCTS:
        d = read_page(path)
        now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=2)))
        specs = []
        for key, label in SPEC_KEYS:
            if key in d["specs"]:
                val = d["specs"][key]
                if not val or val.upper() in ("N/A", "NA"):
                    val = "مش منشورة على الصفحة"
                specs.append([label, val])
        if not any(s[0] == "الضمان" for s in specs):
            specs.insert(len(specs) - 1, ["الضمان", "مش منشورة على الصفحة"])
        row = dict(slug=slug, ar=ar, brand="غير محدد", price=d["price"], was=None,
                   ts=now.replace(microsecond=0).isoformat(), store="raneen",
                   url="https://www.raneen.com/ar/" + path, specs=specs,
                   img=save_img(d["img"], slug) if d["img"] else None,
                   in_stock=d["stock"], page_title=d["title"])
        rows.append(row)
        print("%-26s %6d  stock=%s  specs=%d" % (slug, d["price"], d["stock"], len(specs)))
    json.dump({"note": "أسعار أثاث مقروءة من صفحة كل منتج على رنين. التاريخ والوقت هو وقت القراءة.",
               "rows": rows}, open(OUT_JSON, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("wrote", OUT_JSON)


if __name__ == "__main__":
    main()
