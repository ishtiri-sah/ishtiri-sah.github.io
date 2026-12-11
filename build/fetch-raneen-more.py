#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Add price pages to an existing section from raneen.com product pages.

raneen serves product pages to curl (the cloud browser gets 405 there), so every
read here is a plain curl of the Arabic product page. For each product this records
the price on the page, the Cairo read time, the specs the page publishes, and the
product image from the same page (resized to 1000 px on the long edge).

Rows are keyed by slug: running it twice replaces the row instead of adding a second
copy. A spec key the page leaves blank is written «مش منشورة على الصفحة»; nothing is
filled in from memory.

Run from the repo root:  python3 build/fetch-raneen-more.py
"""
import io, json, os, re, subprocess, sys, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120 Safari/537.36")

# section: (data file, image folder, specs we show in this order)
SECTIONS = {
    "audio": ("build/data/audio-prices-2b.json", "img/audio",
              [("نوع صوتيات الهاتف", "النوع"), ("رقم الموديل", "الموديل"),
               ("الماركة", "الماركة"), ("اللون", "اللون"), ("الضمان", "الضمان"),
               ("البائع", "البائع على رنين"), ("مدة التوصيل", "مدة التوصيل المنشورة")]),
    "kitchen": ("build/data/kitchen-prices-2b.json", "img/kitchen",
                [("نوع البوتاجاز", "النوع"), ("نوع أجهزة بلت إن", "النوع"),
                 ("عدد الشعلات", "عدد الشعلات"), ("نوع الوقود", "نوع الوقود"),
                 ("نوع التركيب", "نوع التركيب"), ("الأبعاد", "الأبعاد"),
                 ("الخامة", "الخامة"), ("اللون", "اللون"),
                 ("رقم الموديل", "الموديل"), ("الضمان", "الضمان"),
                 ("البائع", "البائع على رنين"), ("مدة التوصيل", "مدة التوصيل المنشورة")]),
}

# section, our slug, raneen path, Arabic name for the page, brand
PRODUCTS = [
    ("audio", "redmi-buds-5-pro-raneen", "redmi-buds-5-pro-wireless-earbuds-white",
     "ريدمي بادز 5 برو، سماعة لاسلكية في الأذن — أبيض", "ريدمي"),
    ("audio", "huawei-freebuds-6i-raneen", "huawei-freebuds-6i-true-wireless-earphones-white",
     "هواوي فري بودز 6i، سماعة لاسلكية في الأذن — أبيض", "هواوي"),
    ("kitchen", "fresh-jampo-5b-90cm-raneen",
     "fresh-jampo-gas-cooker-5-burners-90-60-cm-silver500003117slv-conf",
     "فريش جامبو بوتاجاز غاز، 5 شعلات، 90×60 سم، بفرن — فضي", "فريش"),
    ("kitchen", "zanussi-zgh65414xa-raneen",
     "zanussi-zgh65414xa-stainless-steel-gas-cooker-built-in-4-burner-60-60-cm-silver-1",
     "زانوسي بوتاجاز بلت إن غاز، 4 شعلات، 60×60 سم، ZGH65414XA — فضي", "زانوسي"),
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
    if "متوفر فى المخزون" not in html:
        sys.exit("not shown as in stock, not publishing: " + path)
    specs = {}
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", html, re.S):
        cells = [clean(c) for c in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", row, re.S)]
        cells = [c for c in cells if c]
        if len(cells) == 2:
            specs.setdefault(cells[0], cells[1])
    imgs = re.findall(r"https://www\.raneen\.com/media/catalog/product/[^\"']+?\.(?:jpg|jpeg|png|webp)", html)
    return dict(price=int(float(price[0])), specs=specs, img=imgs[0] if imgs else None,
                title=clean(re.findall(r"<title>([^<]*)", html)[0]).replace("| رنين.كوم", "").strip())


def save_img(url, folder, slug):
    from PIL import Image
    raw = subprocess.run(["curl", "-s", "-A", UA, "--max-time", "60", url], capture_output=True).stdout
    im = Image.open(io.BytesIO(raw)).convert("RGB")
    im.thumbnail((1000, 1000))
    d = os.path.join(ROOT, folder)
    os.makedirs(d, exist_ok=True)
    name = slug + ".jpg"
    im.save(os.path.join(d, name), "JPEG", quality=86, optimize=True)
    return dict(src=folder + "/" + name, w=im.size[0], h=im.size[1], source=url,
                credit="صورة المنتج من صفحة المنتج على رنين")


def main():
    for section, slug, path, ar, brand in PRODUCTS:
        data_rel, img_dir, spec_map = SECTIONS[section]
        data_path = os.path.join(ROOT, data_rel)
        data = json.load(open(data_path, encoding="utf-8"))
        d = read_page(path)
        now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=2)))
        specs = []
        for key, label in spec_map:
            if key in d["specs"] and not any(s[0] == label for s in specs):
                val = d["specs"][key]
                if not val or val.upper() in ("N/A", "NA"):
                    val = "مش منشورة على الصفحة"
                specs.append([label, val])
        row = dict(slug=slug, brand=brand, ar=ar, price=d["price"], was=None,
                   ts=now.replace(microsecond=0).isoformat(), store="raneen",
                   url="https://www.raneen.com/ar/" + path, specs=specs,
                   img=save_img(d["img"], img_dir, slug) if d["img"] else None,
                   page_title=d["title"])
        rows = [r for r in data["rows"] if r["slug"] != slug]
        rows.append(row)
        data["rows"] = rows
        json.dump(data, open(data_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("%-9s %-30s %7d  specs=%d  %s" % (section, slug, d["price"], len(specs), d["title"][:44]))


if __name__ == "__main__":
    main()
