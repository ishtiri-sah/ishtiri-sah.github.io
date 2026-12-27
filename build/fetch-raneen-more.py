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
# label on our page -> page keys to join for it, in display order
SECTIONS = {
    "audio": ("build/data/audio-prices-2b.json", "img/audio", [
        ("النوع", ["نوع صوتيات الهاتف"]), ("الموديل", ["رقم الموديل"]),
        ("الماركة", ["الماركة"]), ("اللون", ["اللون"]), ("الضمان", ["الضمان"]),
        ("البائع على رنين", ["البائع"]), ("مدة التوصيل المنشورة", ["مدة التوصيل"])]),
    "kitchen": ("build/data/kitchen-prices-2b.json", "img/kitchen", [
        ("النوع", ["نوع البوتاجاز", "نوع أجهزة بلت إن"]),
        ("عدد الشعلات", ["عدد الشعلات"]), ("نوع الوقود", ["نوع الوقود"]),
        ("نوع التركيب", ["نوع التركيب"]), ("الأبعاد", ["الأبعاد"]),
        ("الخامة", ["الخامة"]), ("اللون", ["اللون"]), ("الموديل", ["رقم الموديل"]),
        ("الضمان", ["الضمان"]), ("البائع على رنين", ["البائع"]),
        ("مدة التوصيل المنشورة", ["مدة التوصيل"])]),
    "ac": ("build/data/ac-prices-2b.json", "img/ac", [
        ("القدرة", ["القدرة"]), ("النوع", ["نوع التكييف"]),
        ("التبريد والتسخين", ["نظام التبريد"]), ("كفاءة الطاقة", ["كفائة الطاقة"]),
        ("الفلتر", ["نوع فلتر التكييف"]), ("شاشة رقمية", ["شاشة رقمية"]),
        ("التركيب", ["التركيب"]), ("اللون", ["اللون"]), ("الموديل", ["رقم الموديل"]),
        ("الضمان", ["الضمان"]), ("البائع على رنين", ["البائع"]),
        ("مدة التوصيل المنشورة", ["مدة التوصيل"])]),
    "laptops": ("build/data/laptop-prices-2b.json", "img/laptops", [
        ("المعالج", ["عائلة المعالج", "جيل المعالج", "سرعة المعالج (جيجاهرتز)"]),
        ("الرام", ["حجم الرام", "تكنولوجيا الذاكرة"]),
        ("التخزين", ["سعة القرص الصلب"]), ("الشاشة", ["مقاس الشاشة"]),
        ("كرت الشاشة", ["الشركة المصنعة لكارت الشاشة", "سعة كارت الشاشة"]),
        ("نظام التشغيل", ["نوع نظام التشغيل"]), ("الاتصال", ["USB"]),
        ("نوع الاستخدام", ["الاستخدام"]), ("الموديل", ["رقم الموديل"]),
        ("الضمان", ["الضمان"]), ("البائع على رنين", ["البائع"]),
        ("مدة التوصيل المنشورة", ["مدة التوصيل"])]),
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
    ("ac", "lg-s4nw36r43ea-5hp-raneen",
     "lg-s4nw36r43ea-split-air-conditioner-cool-heat-5-hp-standard-inverter-white-1",
     "إل جي تكييف سبليت إنفرتر، 5 حصان، بارد وساخن، S4NW36R43EA — أبيض", "إل جي"),
    ("ac", "sharp-ay-xp24uhe-3hp-raneen",
     "sharp-ay-xp24uhe-split-inverter-digital-air-conditioner-3hp-cooling-heating-silver-1",
     "شارب تكييف سبليت إنفرتر ديجيتال، 3 حصان، بارد وساخن، AY-XP24UHE — فضي", "شارب"),
    ("laptops", "lenovo-loq-15iax9e-raneen",
     "lenovo-loq-15iax9e-laptop-intelr-coretm-i5-12450hx-16gb-512gb-ssd-nvidiar-geforcetm-rtx-2050-4gb-15-6-fhd-gray-2",
     "لينوفو LOQ 15IAX9E، كور i5-12450HX، رام 16 جيجا، 512 جيجا SSD، RTX 2050، شاشة 15.6 بوصة — رمادي", "لينوفو"),
    ("laptops", "hp-omnibook-5-flip-14-raneen",
     "hp-b86q7ua-omnibook-5-flip-14-fp0023dx-2-in-1-intel-core-7-150u-laptop-512gb-ssd-16gb-ram-intel-graphics-14-inch-2k-touch-win-11-glacier-silver",
     "إتش بي أومني بوك 5 فليب 14-FP0023DX، كور 7 150U، رام 16 جيجا، 512 جيجا SSD، شاشة 14 بوصة 2K لمس — فضي", "إتش بي"),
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
    imgs = []
    for u in re.findall(r"https://www\.raneen\.com/media/catalog/product/[^\"']+?\.(?:jpg|jpeg|png|webp)", html):
        if u not in imgs:
            imgs.append(u)
    return dict(price=int(float(price[0])), specs=specs, imgs=imgs[:6],
                title=clean(re.findall(r"<title>([^<]*)", html)[0]).replace("| رنين.كوم", "").strip())


def save_img(urls, folder, slug):
    """أول صورة في جاليري المنتج بنسبة أبعاد طبيعية هي صورة المنتج.

    بعض صفحات رنين أول صورة فيها شريط عريض (بانر)، وفي التكييفات فيه صورة جدول قدرات
    بعد صور المنتج — فبناخد أول صورة نسبتھا بين 0.4 و2.5، ولو مفيش، أكبر صورة.
    """
    from PIL import Image
    picked = None
    best = None
    for url in urls:
        raw = subprocess.run(["curl", "-s", "-A", UA, "--max-time", "60", url], capture_output=True).stdout
        try:
            im = Image.open(io.BytesIO(raw)).convert("RGB")
        except Exception:
            continue
        w, h = im.size
        area = w * h
        if best is None or area > best[0]:
            best = (area, im, url)
        if picked is None and 0.4 <= w / h <= 2.5 and area >= 150000:
            picked = (im, url)
    if picked is None and best is not None:
        picked = (best[1], best[2])
    if picked is None:
        sys.exit("no usable image for " + slug)
    im, url = picked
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
        for label, keys in spec_map:
            vals = [d["specs"][k].strip() for k in keys
                    if k in d["specs"] and d["specs"][k].strip()
                    and d["specs"][k].strip().upper() not in ("N/A", "NA")]
            if vals:
                specs.append([label, " · ".join(vals)])
        row = dict(slug=slug, brand=brand, ar=ar, price=d["price"], was=None,
                   ts=now.replace(microsecond=0).isoformat(), store="raneen",
                   url="https://www.raneen.com/ar/" + path, specs=specs,
                   img=save_img(d["imgs"], img_dir, slug) if d["imgs"] else None,
                   page_title=d["title"])
        rows = [r for r in data["rows"] if r["slug"] != slug]
        rows.append(row)
        data["rows"] = rows
        json.dump(data, open(data_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("%-9s %-30s %7d  specs=%d  %s" % (section, slug, d["price"], len(specs), d["title"][:44]))


if __name__ == "__main__":
    main()
