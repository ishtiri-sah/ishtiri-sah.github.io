#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build the price section: /prices/ hub, /prices/mobiles/ category, one page per device.

Data: build/data/prices/<latest>.tsv (store, name, source, price, read-at, url)
      + specs-clean.json + specs-flagship.json (specs read off the maker's own page)
Rules: no Amazon link anywhere in this section; every price carries the store and the
       date+time it was read; a figure we did not read is left out, never estimated.
"""
import sys as _sys, os as _os
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from builddate import build_line  # one owner for the build day
import glob, json, os, re, sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
# Output tree: the checkout this script sits in, unless SITE_ROOT says otherwise.
ROOT = os.environ.get("SITE_ROOT") or os.path.dirname(HERE)
# Input data: build/data next to this script. Falls back to the old scratch dir
# for runs that still keep their dated reads there.
DATA = os.path.join(HERE, "data") if os.path.isdir(os.path.join(HERE, "data")) else ROOT + "/build/data"
SITE = "https://ishtiri-sah.github.io"
TODAY = "2026-12-08"

MONTHS = {1:"يناير",2:"فبراير",3:"مارس",4:"أبريل",5:"مايو",6:"يونيو",7:"يوليو",8:"أغسطس",9:"سبتمبر",10:"أكتوبر",11:"نوفمبر",12:"ديسمبر"}

# ---------------------------------------------------------------- data
def norm(name):
    n = name.replace("\u200e", "").replace("\u200f", "").strip()
    n = re.sub(r"^(هاتف|موبايل)\s+", "", n)
    n = re.sub(r"^(Galaxy|Samsung)\s+", "", n, flags=re.I)
    return n.strip()


GUARD = """
STOP: this script rebuilds /prices/index.html and /prices/models/index.html from a TSV
snapshot, so running it throws away everything added to those two pages since the
snapshot was taken (today that is the brands link and the newer sections).

If the TSV is older than the page it would overwrite, it refuses to run.
To run it on purpose:  PRICES_TSV_OK=1 python3 build/build-prices.py
"""

def newest_reads():
    """The newest dated read of every page in price-history.jsonl.

    The TSV a build starts from can be older than a read that landed after it: on 1 Jan 2027 the
    A07s page printed 14 Dec while a 26 Dec read of the same price sat in the history. A page's
    date is the date its price was read, so the newest read wins over the TSV.
    """
    path = os.path.join(DATA, "price-history.jsonl")
    out = {}
    if not os.path.exists(path):
        return out
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if not line:
            continue
        try:
            r = json.loads(line)
        except ValueError:
            continue
        page, ts, price = r.get("page"), (r.get("read_at") or "").strip(), r.get("price")
        if not page or not ts or not isinstance(price, int):
            continue
        if page not in out or ts > out[page]["read_at"]:
            out[page] = dict(read_at=ts, price=price, url=(r.get("source") or "").strip())
    return out


def load_prices():
    f = sorted(x for x in glob.glob(os.path.join(DATA, "prices", "*.tsv"))
                if "appliances" not in os.path.basename(x))[-1]
    target = os.path.join(ROOT, "prices", "index.html")
    # The guard asks a content question, not a clock question: does the page state a newer
    # read than this TSV carries? A page touched later by a card or a section step is not
    # stale data, so mtime alone must not stop the build.
    if os.path.exists(target) and not os.environ.get("PRICES_TSV_OK"):
        newest_tsv = max((ln.split("\t")[4].strip() for ln in open(f, encoding="utf-8")
                          if len(ln.rstrip("\n").split("\t")) >= 6), default="")
        page = open(target, encoding="utf-8").read()
        m = re.search(r"آخر مراجعة للأسعار:\s*(\d{1,2})\s+(\S+)\s+(\d{4})", page)
        if m and m.group(2) in MONTHS:
            page_date = "%s-%02d-%02d" % (m.group(3), MONTHS[m.group(2)], int(m.group(1)))
            if newest_tsv[:10] < page_date:
                sys.exit(GUARD + "\ntsv newest read: %s\npage states: %s" % (newest_tsv, page_date))
    rows = {}
    for line in open(f, encoding="utf-8"):
        p = line.rstrip("\n").split("\t")
        if len(p) < 6:
            continue
        store, name, src, price, ts, url = p[:6]
        rows[norm(name)] = dict(store=store, raw=name, price=int(price), ts=ts.strip(), url=url.strip(), tsv=os.path.basename(f))
    hist = newest_reads()
    for k, row in rows.items():
        slug = (DEV.get(k) or {}).get("slug")
        if not slug:
            continue
        h = hist.get("prices/mobiles/%s.html" % slug)
        if h and h["read_at"][:16] > row["ts"][:16]:
            row["price"] = h["price"]
            row["ts"] = h["read_at"]
            if h["url"]:
                row["url"] = h["url"]
    return rows

def load_specs():
    out = {}
    for f in ("specs-clean.json", "specs-flagship.json"):
        p = os.path.join(DATA, f)
        if not os.path.exists(p):
            continue
        for r in json.load(open(p, encoding="utf-8")):
            out[norm(r.get("name", ""))] = r
    return out

def read_ts(ts):
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})", ts)
    y, mo, d, hh, mm = (int(x) for x in m.groups())
    return dict(y=y, mo=mo, d=d, hh=hh, mm=mm,
                date=f"{d} {MONTHS[mo]} {y}",
                clock=f"{hh % 12 or 12}:{mm:02d}", half="صباحاً" if hh < 12 else "مساءً")

# ---------------------------------------------------------------- device table
# slug, comparison pages it appears on, one-line positioning (qualitative only)
DEV = {
 "A07s":        dict(slug="samsung-galaxy-a07s",        cmp=["c26"], blurb="أرخص جهاز سامسونج في القايمة."),
 "A07":         dict(slug="samsung-galaxy-a07",         cmp=["c25","c26"], blurb="النسخة الأساسية من فئة A الاقتصادية."),
 "A08":         dict(slug="samsung-galaxy-a08",         cmp=["c25"], blurb="بين الاقتصادي والمتوسط في القايمة."),
 "A17":         dict(slug="samsung-galaxy-a17",         cmp=["c22","c24"], blurb="أول المتوسط: شاشة كبيرة وبطارية كبيرة."),
 "A17 5G":      dict(slug="samsung-galaxy-a17-5g",      cmp=["c24"], blurb="نفس A17 بس بشبكة 5G."),
 "A18":         dict(slug="samsung-galaxy-a18",         cmp=["c25"], blurb="أحدث جهاز في الفئة الاقتصادية."),
 "A26 5G":      dict(slug="samsung-galaxy-a26-5g",      cmp=["c22"], blurb="شبكة 5G في الفئة المتوسطة."),
 "A27 5G":      dict(slug="samsung-galaxy-a27-5g",      cmp=[],      blurb="أرخص جهاز 5G في الفئة اللي فوق المتوسط."),
 "A37 5G":      dict(slug="samsung-galaxy-a37-5g",      cmp=["c22"], blurb="أعلى جهاز في فئة A من ناحية السعر."),
 "A57 5G":      dict(slug="samsung-galaxy-a57-5g",      cmp=["c23"], blurb="أقوى جهاز في فئة A."),
 "S26 FE":      dict(slug="samsung-galaxy-s26-fe",      cmp=["c23"], blurb="أرخص جهاز من عيلة S26."),
 "S25 FE":      dict(slug="samsung-galaxy-s25-fe",      cmp=["c23"], blurb="FE من الجيل اللي فات."),
 "S26":         dict(slug="samsung-galaxy-s26",         cmp=["c27","c28"], blurb="النسخة الأساسية في عيلة S26."),
 "S26+":        dict(slug="samsung-galaxy-s26-plus",    cmp=["c27"], blurb="النسخة الأكبر من S26."),
 "S26 Ultra":   dict(slug="samsung-galaxy-s26-ultra",   cmp=["c27","c28"], blurb="أعلى مواصفات في عيلة S26."),
 "S25 Ultra":   dict(slug="samsung-galaxy-s25-ultra",   cmp=["c28"], blurb="الجيل اللي فات من Ultra."),
 "Z Fold8":     dict(slug="samsung-galaxy-z-fold8",     cmp=["c29"], blurb="أرخص جهاز قابل للطي في القايمة."),
 "Z Fold8 Ultra": dict(slug="samsung-galaxy-z-fold8-ultra", cmp=["c29"], blurb="أغلى جهاز في القايمة."),
}

BANDS = [(0, 15000, "تحت 15 ألف جنيه"),
         (15000, 25000, "من 15 لـ25 ألف جنيه"),
         (25000, 40000, "من 25 لـ40 ألف جنيه"),
         (40000, 60000, "من 40 لـ60 ألف جنيه"),
         (60000, 10**9, "فوق 60 ألف جنيه")]

def band_of(p):
    for lo, hi, lab in BANDS:
        if lo <= p < hi:
            return lab
    return BANDS[-1][2]

STORES = {"2B": "2B", "raneen": "رنين"}
SAMSUNG = "سامسونج مصر"


def load_merchant_mobiles():
    """Mobiles priced from a store other than the Samsung shop (2B today), each with
    the store it was read from and the exact read time. The Samsung rows keep coming
    from the Samsung tsv, so no row loses its own source."""
    path = os.path.join(HERE, "data", "mobile-prices-2b.json")
    if not os.path.exists(path):
        return {}
    out = {}
    for r in json.load(open(path, encoding="utf-8"))["rows"]:
        out[r["ar"]] = dict(price=r["price"], ts=r["ts"], store=STORES.get(r["store"], r["store"]),
                            slug=r["slug"], specs=r.get("specs") or [])
    return out


def band_entries(prices_all, merchant):
    """Every model we hold a dated price for, with the store it came from, grouped by
    price band and cheapest first inside each band."""
    rows = []
    for k, p in prices_all.items():
        rows.append(dict(name=k, price=p["price"], ts=p["ts"], store=SAMSUNG,
                         slug=DEV[k]["slug"] if k in DEV else None))
    for name, m in merchant.items():
        rows.append(dict(name=name, price=m["price"], ts=m["ts"], store=m["store"], slug=m["slug"],
                         specs=m.get("specs")))
    rows.sort(key=lambda r: r["price"])
    return rows

def fit_title(t, limit=62):
    """عنوان صفحة من غير قطع في نص كلمة.

    العنوان الكامل لو دخل في الحد بيتاخد زي ما هو. لو طويل، بنجرب أول جزء (قبل الفاصلة
    العربية) وأول جزئين، وبعدها بنشيل كلمات من الآخر لحد ما يدخل. عشان صفحتين في نفس
    القسم ما ياخدوش نفس العنوان، اللي بيتكرر بياخد الجزء التاني.
    """
    if len(t) <= limit:
        return t
    core = t.replace(" | اشتري صح", "").replace(" في مصر", "").strip()
    suffix = " في مصر | اشتري صح"
    if core.startswith("سعر "):
        body = core[len("سعر "):]
        for n in (2, 1):
            head = "، ".join(seg.strip() for seg in body.split("،")[:n]).strip()
            cand = f"سعر {head}" + suffix
            if len(cand) <= limit:
                return cand
    words = core.split(" ")
    while words and len(" ".join(words) + suffix) > limit:
        words.pop()
    out = " ".join(words).rstrip("، :|") + suffix
    return out if len(out) <= limit else " ".join(words).rstrip("، :|") + "…"


def egp(p):
    return f"{p:,}"

AR = re.compile(r"[\u0600-\u06FF]")

MODEL_TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:/\-]*[A-Za-z0-9]|[A-Za-z0-9]")
SEP = re.compile(r"[-.:/]")


def iso_models(text):
    """عزل أسماء الموديلات اللاتينية اللي فيها فاصل (- . : /) كوحدة واحدة.

    التوكن زي 14-FP0023DX أو 15-fd1062ne بيتقسم لجزئين (أرقام + لاتيني) والشرطة بينهم
    بتاخد اتجاه الجملة العربي، فالترتيب بيقلب. العزل بيتم على التوكن نفسه بس:
    dir=ltr + unicode-bidi:isolate + nowrap. الأرقام والأوقات والتواريخ ما بتلمسش
    (التوكن لازم يكون فيه حرف لاتيني وفاصل).
    """
    def rep(m):
        tok = m.group(0)
        if not re.search(r"[A-Za-z]", tok) or not SEP.search(tok):
            return tok
        return f'<span class="mdl" dir="ltr" style="unicode-bidi:isolate;white-space:nowrap">{tok}</span>'
    return MODEL_TOKEN.sub(rep, text)


def iso_html(html):
    """نفس العزل على نص الصفحة كله، مع سيب <script> و<style> و<title> و<meta> زي ما هم."""
    out = []
    skip = 0
    for part in re.split(r"(<[^>]+>)", html):
        if part.startswith("<"):
            low = part.lower()
            if low.startswith(("<script", "<style", "<title")):
                skip += 1
            elif low.startswith(("</script", "</style", "</title")):
                skip = max(0, skip - 1)
            out.append(part)
            continue
        out.append(part if skip else iso_models(part))
    return "".join(out)


def bdi(v):
    """Keep a Latin/numeric value in logical order inside RTL text."""
    if not AR.search(v):
        return f'<span dir="ltr" style="unicode-bidi:isolate">{v}</span>'
    return iso_models(v)

# ---------------------------------------------------------------- spec helpers
def screen_fmt(r):
    s = (r.get("screen") or "").strip()
    if not s:
        return None
    m = re.search(r'([\d.]+)\s*مم\s*\(\s*"?([\d.]+)', s)
    if m:
        return f"{m.group(2)} بوصة ({m.group(1)} مم)"
    m2 = re.search(r'([\d.]+)\s*mm\s*\(\s*"?([\d.]+)', s)
    if m2:
        return f"{m2.group(2)} بوصة ({m2.group(1)} مم)"
    return s.replace('("', "(").replace('"', "")

def spec_rows(r):
    if not r:
        return []
    rows = []
    sc = screen_fmt(r)
    extra = " / ".join(x for x in [r.get("tech"), r.get("res"), r.get("hz")] if x)
    if sc:
        rows.append(("الشاشة", sc + (f" — {extra}" if extra else "")))
    cpu = r.get("cpu") or r.get("cpu_speed")
    if cpu:
        rows.append(("المعالج", " ".join(x for x in [cpu, r.get("cores")] if x)))
    if r.get("ram"):
        rows.append(("الرام", f"{r['ram']} جيجا"))
    if r.get("storage"):
        st = f"{r['storage']} جيجا"
        if r.get("sd"):
            st += f" + كارت ميموري ({r['sd']})"
        rows.append(("التخزين", st))
    if r.get("rear"):
        rows.append(("الكاميرا الخلفية", r["rear"]))
    if r.get("front"):
        rows.append(("الكاميرا الأمامية", r["front"]))
    if r.get("vidspec"):
        rows.append(("تصوير الفيديو", r["vidspec"] + (f" ({r['slow']})" if r.get("slow") else "")))
    if r.get("battery"):
        rows.append(("البطارية", f"{r['battery']} مللي أمبير"))
    if r.get("weight"):
        rows.append(("الوزن", f"{r['weight']} جرام"))
    if r.get("dims"):
        rows.append(("الأبعاد (ارتفاع × عرض × عمق، مم)", r["dims"]))
    if r.get("net"):
        rows.append(("الشبكات", r["net"]))
    if r.get("sim"):
        rows.append(("الشريحة", r["sim"]))
    if r.get("nfc"):
        rows.append(("NFC", r["nfc"]))
    if r.get("usb"):
        rows.append(("USB", r["usb"]))
    if r.get("bt"):
        rows.append(("بلوتوث", r["bt"]))
    if r.get("wifi"):
        rows.append(("واي فاي", r["wifi"]))
    up = r.get("updates") or r.get("support")
    if up:
        rows.append(("دعم التحديثات لحد", up))
    if r.get("video_play"):
        rows.append(("تشغيل الفيديو", f"لحد {r['video_play']} ساعة"))
    return [(k, bdi(v)) for k, v in rows]

def h1_of(page):
    try:
        t = open(os.path.join(ROOT, page + ".html"), encoding="utf-8").read()
    except FileNotFoundError:
        return None
    m = re.search(r"<h1>(.*?)</h1>", t, re.S)
    return re.sub(r"<[^>]+>", "", m.group(1)).strip() if m else None

# ---------------------------------------------------------------- shell
NAV_ITEMS = [("موبايلات", "phones.html"), ("أجهزة المطبخ", "cat-kitchen.html"),
             ("أجهزة منزلية", "cat-home.html"), ("إكسسوارات الموبايل", "cat-accessories.html"),
             ("سماعات", "cat-audio.html"), ("ملحقات الكمبيوتر والمكتب", "cat-computer.html"),
             ("ساعات", "cat-watches.html"), ("العناية الشخصية", "cat-care.html"),
             ("تخزين وملفات", "cat-storage.html"), ("مقارنات", "comps.html"),
             ("عن الموقع", "about.html")]

LOGO_SVG = ('<svg class="mark" viewBox="0 0 64 64" aria-hidden="true" focusable="false"><title>اشتري صح</title>'
            '<rect width="64" height="64" rx="14" fill="#0b6e4f"/>'
            '<path d="M22 25v-3a10 10 0 0 1 20 0v3" fill="none" stroke="#fff" stroke-width="4.5" stroke-linecap="round"/>'
            '<rect x="15" y="25" width="34" height="27" rx="6" fill="#fff"/>'
            '<path d="M23.5 38.5l6 6 12-13" fill="none" stroke="#f2a900" stroke-width="5.5" stroke-linecap="round" stroke-linejoin="round"/></svg>')

EXTRA_CSS = """<style>
.pbx{margin:18px 0 8px;padding:20px;border:1px solid #b9dfcb;border-radius:16px;background:#e7f5ee}
.pbx .plab{font-size:.86rem;color:#0b6e4f;font-weight:700;margin:0 0 4px}
.pbx .pnum{font-size:2rem;font-weight:800;color:#0b3d2c;line-height:1.2;margin:0}
.pbx .psrc{font-size:.86rem;color:#41645a;margin:8px 0 0;line-height:1.8}
.pbx .pbtn{display:inline-block;margin-top:12px;padding:9px 16px;border:1px solid #0b6e4f;background:#0b6e4f;color:#fff;border-radius:10px;font-weight:700;text-decoration:none;font-size:.9rem}
.updline{margin:14px 0 0;font-size:.88rem;color:#5b6b66}
.pstrip{display:flex;flex-wrap:wrap;gap:10px;margin:14px 0 0}
.pstrip a{display:block;padding:8px 13px;border:1px solid var(--line);border-radius:10px;background:#fff;text-decoration:none;font-size:.9rem;font-weight:700;color:#0b3d2c}
table.cmp td.num{white-space:nowrap;font-weight:700}
.budget-tool{background:#e7f5ee;border:1px solid #b9dfcb;border-radius:16px;padding:clamp(16px,3vw,25px);margin:24px 0;color:#0b3d2c}
.budget-tool h2{margin:0 0 4px}.budget-tool p{margin:5px 0 14px}.budget-tool #budget-status{margin:10px 0 0;font-weight:700}
.budget-form{display:flex;flex-wrap:wrap;align-items:end;gap:9px}.budget-form label{display:block;font-weight:700;margin-bottom:3px}
.budget-form input,.budget-form button{box-sizing:border-box;min-height:44px;border:1px solid #0b6e4f;border-radius:8px;font:inherit;padding:6px 12px}
.budget-form input{width:min(100%,210px);background:white;color:#12372a}.budget-form button{background:#0b6e4f;color:white;font-weight:700;cursor:pointer}.budget-form .budget-secondary{background:white;color:#0b6e4f}
.budget-tool [hidden],#budget-results [hidden]{display:none!important}
</style>"""

ICONS = ('<link rel="icon" href="/favicon.ico" sizes="any">'
         '<link rel="icon" type="image/svg+xml" href="/favicon.svg">'
         '<link rel="icon" type="image/png" sizes="32x32" href="/favicon-32.png">'
         '<link rel="apple-touch-icon" href="/apple-touch-icon.png">')
GA = ('<script async src="https://www.googletagmanager.com/gtag/js?id=G-M606MSYYZJ"></script>'
      "<script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}"
      "gtag('js',new Date());gtag('config','G-M606MSYYZJ');</script>")


def head(title, desc, canon, depth, extra_ld="", noindex=False):
    pre = "../" * depth
    og = SITE + "/og.png"
    parts = [
        '<!doctype html>\n<html lang="ar" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        + ICONS + f'<meta name="application-name" content="اشتري صح">',
        f"<title>{title}</title>",
        f'<meta name="description" content="{desc}">',
        f'<link rel="canonical" href="{SITE}{canon}">',
        "", "", "", "",
        '<meta name="theme-color" content="#0b6e4f">',
        f'<meta property="og:type" content="website"><meta property="og:title" content="{title}"><meta property="og:description" content="{desc}"><meta property="og:url" content="{SITE}{canon}"><meta property="og:image" content="{og}"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta property="og:locale" content="ar_EG"><meta property="og:site_name" content="اشتري صح">',
        f'<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{title}"><meta name="twitter:description" content="{desc}"><meta name="twitter:image" content="{og}">',
        '<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>',
        f'<link rel="stylesheet" href="{pre}style.css?v=12">',
    ]
    if extra_ld:
        # A caller may hand over complete <script> blocks (the safe form) or a
        # bare JSON body, which is wrapped here. Wrapping must never nest inside
        # a body that already carries its own tag: that is what left 18 price
        # pages with an unclosed <script> and no usable structured data.
        if extra_ld.lstrip().startswith("<script"):
            parts.append(extra_ld)
        else:
            parts.append('<script type="application/ld+json">' + extra_ld + "</script>")
    parts.append(EXTRA_CSS)
    parts.append(GA + "</head><body>")
    return "\n".join(parts)

def header(depth, current):
    pre = "../" * depth
    nav = "".join(f'<a href="{pre}{href}">{label}</a>' for label, href in NAV_ITEMS)
    return ('<header class="top"><div class="wrap bar">'
            f'<a class="logo" href="{pre}index.html">{LOGO_SVG}<span>اشتري <b>صح</b></span></a>\n'
            '<input type="checkbox" id="navtoggle" class="navtoggle" aria-label="فتح قائمة الأقسام">'
            f'<label for="navtoggle" class="navbtn">الأقسام</label><span class="navcur">{current}</span>'
            f'<nav class="cats" aria-label="الأقسام"><a href="{pre}prices/">الأسعار</a>{nav}</nav></div></header>')

def footer(depth):
    pre = "../" * depth
    links = " | ".join([
        f'<a href="{pre}index.html">الرئيسية</a>', f'<a href="{pre}prices/">الأسعار</a>',
        f'<a href="{pre}comps.html">مقارنات</a>', f'<a href="{pre}methodology.html">منهجية التقييم</a>',
        f'<a href="{pre}corrections.html">سياسة التصحيح</a>', f'<a href="{pre}about.html">عن الموقع</a>',
        f'<a href="{pre}privacy.html">سياسة الخصوصية</a>', f'<a href="{pre}credits.html">حقوق الصور</a>',
        f'<a href="{pre}sitemap.html">خريطة الموقع</a>',
        '<a href="https://www.tiktok.com/@ishtiri_sah" target="_blank" rel="noopener">تابعنا على تيك توك <span class="tt-handle" dir="ltr" style="unicode-bidi:isolate;white-space:nowrap">@ishtiri_sah</span></a> | <a href="https://www.facebook.com/people/%D8%A7%D8%B4%D8%AA%D8%B1%D9%8A-%D8%B5%D8%AD/61596985396547/" target="_blank" rel="noopener">تابعنا على فيسبوك</a> | <a href="https://www.youtube.com/@ishtirisah" target="_blank" rel="noopener">تابعنا على يوتيوب <span class="yt-handle" dir="ltr" style="unicode-bidi:isolate;white-space:nowrap">@ishtirisah</span></a>'])
    return ('<footer class="f"><div class="wrap"><div class="row"><div><b>اشتري صح</b><br>'
            'أدلة شراء ومقارنات بالعامية المصرية. بنقولك إيه اللي يفرق قبل ما تدفع.</div>'
            f'<div>{links}</div></div></div></footer>' + build_line())

# ---------------------------------------------------------------- pages
def ld_blocks(*objs):
    """One complete, closed <script> block per JSON-LD object: opened, closed,
    never nested, never left open."""
    return "\n".join('<script type="application/ld+json">' + o + "</script>" for o in objs if o)


def ld_breadcrumb(items):
    return json.dumps({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n, "item": SITE + u} for i, (n, u) in enumerate(items)]}, ensure_ascii=False)

def device_page(key, price, spec, order, prices_all, cmp_titles):
    d = DEV[key]
    slug = d["slug"]
    t = read_ts(price["ts"])
    disp = f"سامسونج جالاكسي {key}"
    canon = f"/prices/mobiles/{slug}.html"
    title = f"سعر جالاكسي {key} في مصر ومواصفاته | اشتري صح"
    desc = (f"سعر سامسونج جالاكسي {key} في مصر {egp(price['price'])} جنيه على متجر سامسونج مصر، "
            f"مقروء {t['date']}، مع المواصفات الكاملة وتاريخ قراءة السعر.")
    assert len(title) <= 60, (len(title), title)
    assert len(desc) <= 160, (len(desc), desc)

    rows = spec_rows(spec)
    facts = []
    sc = screen_fmt(spec) if spec else None
    if sc:
        facts.append(f"الشاشة {sc}")
    if spec and spec.get("battery"):
        facts.append(f"البطارية {spec['battery']} مللي أمبير")
    if spec and spec.get("rear"):
        facts.append(f"الكاميرا الخلفية {bdi(spec['rear'])}")
    if spec and (spec.get("updates") or spec.get("support")):
        facts.append(f"دعم التحديثات لحد {spec.get('updates') or spec.get('support')}")
    factline = ("، و".join(facts) + ".") if facts else ""

    band = band_of(price["price"])
    inband = sorted([k for k in prices_all if band_of(prices_all[k]["price"]) == band], key=lambda k: prices_all[k]["price"])
    rank = inband.index(key) + 1
    cheaper = [k for k in inband if prices_all[k]["price"] < price["price"]]
    pricier = [k for k in inband if prices_all[k]["price"] > price["price"]]
    stand = f"{disp} في فئة <b>{band}</b> في القايمة، وترتيبه {rank} من {len(inband)} في الفئة دي بالسعر، من الأرخص للأغلى."
    if cheaper:
        k = cheaper[-1]
        stand += f" أقرب جهاز أرخص منه هو {k} بـ{egp(prices_all[k]['price'])} جنيه (فرق {egp(price['price'] - prices_all[k]['price'])} جنيه)."
    else:
        stand += " وهو أرخص جهاز في الفئة دي."
    if pricier:
        k = pricier[0]
        stand += f" وأقرب جهاز أغلى منه هو {k} بـ{egp(prices_all[k]['price'])} جنيه (فرق {egp(prices_all[k]['price'] - price['price'])} جنيه)."
    else:
        stand += " وهو أغلى جهاز في الفئة دي."

    nearest = sorted([k for k in prices_all if k != key], key=lambda k: abs(prices_all[k]["price"] - price["price"]))[:3]
    near_links = "".join(
        f'<a href="{DEV[k]["slug"]}.html">{k} — {egp(prices_all[k]["price"])} جنيه</a>' for k in nearest if k in DEV)

    cmp_links = "".join(f'<a href="../../{p}.html">{cmp_titles[p]}</a>' for p in d["cmp"] if p in cmp_titles)

    ld = json.dumps({
        "@context": "https://schema.org", "@type": "Product",
        "name": disp, "brand": {"@type": "Brand", "name": "Samsung"},
        "description": f"سعر ومواصفات {disp} في مصر",
        "offers": {"@type": "Offer", "price": str(price["price"]), "priceCurrency": "EGP",
                   "url": price["url"], "seller": {"@type": "Organization", "name": "سامسونج مصر"}},
    }, ensure_ascii=False)

    spec_table = ""
    if rows:
        spec_table = ('<div class="sec-h"><h2>المواصفات المنشورة</h2></div><table class="cmp"><tbody>'
                      + "".join(f"<tr><td>{k}</td><td>{v}</td></tr>" for k, v in rows) + "</tbody></table>")

    h = [head(title, desc, canon, 2, extra_ld=ld_blocks(ld, ld_breadcrumb(
        [("الرئيسية", "/"), ("الأسعار", "/prices/"), ("موبايلات", "/prices/mobiles/"), (disp, canon)]))),
         header(2, "الأسعار"),
         '<div class="wrap"><div class="simple">',
         f'<span class="meta"><a href="../../index.html">الرئيسية</a> / <a href="../../prices/">الأسعار</a> / <a href="../../prices/mobiles/">موبايلات</a> / {disp}</span>',
         f"<h1>سعر {bdi(disp)} في مصر</h1>",
         f'<div class="meta">بقلم محمود صلاح | آخر تحديث {t["date"]}</div>',
         f'<div class="pbx"><p class="plab">سعر متجر سامسونج مصر</p><p class="pnum">{egp(price["price"])} جنيه</p>'
         f'<p class="psrc">مقروء {t["date"]} الساعة {t["clock"]} {t["half"]} بتوقيت القاهرة، من صفحة المنتج على samsung.com/eg. '
         f'ده سعر المتجر نفسه، مش أقل سعر في السوق.</p>',
         # main, 31 Dec: a price with no way to the product is a dead end — the samsung pages were
         # the last ones printing a price and offering nothing to press
         (f'<a class="pbtn" href="{price["url"]}" target="_blank" rel="noopener">شوف المنتج على سامسونج مصر</a></div>'
          if (price.get('url') or '').strip() else '</div>'),
         f'<p class="updline">آخر تحديث للصفحة: {t["date"]}، {t["clock"]} {t["half"]} بتوقيت القاهرة. الأسعار بتتراجع كل أسبوع.</p>',
         ]
    intro = f"<p>{disp} سعره {egp(price['price'])} جنيه على متجر سامسونج مصر، والسعر ده مقروء {t['date']} الساعة {t['clock']} {t['half']}. "
    if factline:
        intro += f"وأهم أرقامه المنشورة: {factline} "
    intro += f"{d['blurb']}</p>"
    h.append(intro)
    h.append(spec_table if spec_table else
             '<p class="updline">المواصفات الكاملة للجهاز ده لسه متقرأتش من صفحة الشركة، والسعر فوق مقروء ومؤرخ. مبنكتبش رقم مش منشور.</p>')
    h.append('<div class="sec-h"><h2>مكانه في القايمة</h2></div>')
    h.append(f"<p>{stand}</p>")
    if cmp_links:
        h.append('<div class="sec-h"><h2>مقارنته بغيره</h2></div>')
        h.append(f'<div class="pstrip">{cmp_links}</div>')
    if near_links:
        h.append('<div class="sec-h"><h2>أجهزة قريبة منه في السعر</h2></div>')
        h.append(f'<div class="pstrip">{near_links}</div>')
    h.append('<div class="sec-h"><h2>قبل ما تحسم</h2></div>')
    h.append("<p>السعر اللي فوق هو اللي كان على صفحة المتجر وقت القراءة، والمتجر بيغيّر أسعاره من غير إشعار، "
             "فالسعر اللي بتحسم بيه هو اللي هتلاقيه على صفحة المنتج يوم الشراء. المواصفات من صفحة الشركة، "
             "وأي رقم الشركة مش ناشرة له مش مكتوب هنا.</p>")
    h.append(f'<div class="pstrip"><a href="../../prices/mobiles/">كل أسعار الموبايلات</a>'
             f'<a href="../../phones.html">إزاي تختار موبايل في مصر</a>'
             f'<a href="../../prices/">قسم الأسعار</a></div>')
    h.append("</div></div>")
    h.append(footer(2))
    h.append('<script>(function(){var t=document.getElementById("navtoggle");if(!t)return;document.addEventListener("click",function(e){if(!t.checked)return;if(!e.target.closest(".bar")){t.checked=false;}},true);window.addEventListener("pageshow",function(){t.checked=false;});})();</script>')
    h.append("</body></html>")
    return iso_html("\n".join(h))


def category_page(prices_all, specs, cmp_titles):
    latest = read_ts(max(prices_all[k]["ts"] for k in prices_all))
    n = len(prices_all)
    canon = "/prices/mobiles/"
    merchant = load_merchant_mobiles()
    rows = band_entries(prices_all, merchant)
    n = len(rows)
    title = "أسعار الموبايلات في مصر بتاريخها | اشتري صح"
    desc = (f"أسعار {n} موبايل في مصر: سامسونج من متجرها، وريدمي وفيفو وريلمي من 2B، "
            "كل سعر بتاريخ قراءته ومتجره.")
    assert len(title) <= 60, (len(title), title)
    assert len(desc) <= 160, (len(desc), desc)

    h = [head(title, desc, canon, 2, extra_ld=ld_breadcrumb(
        [("الرئيسية", "/"), ("الأسعار", "/prices/"), ("موبايلات", "/prices/mobiles/")])),
         header(2, "الأسعار"),
         '<div class="wrap"><div class="simple">',
         '<span class="meta"><a href="../../index.html">الرئيسية</a> / <a href="../">الأسعار</a> / موبايلات</span>',
         "<h1>أسعار الموبايلات في مصر</h1>",
         f'<div class="meta">بقلم محمود صلاح | آخر تحديث {latest["date"]}</div>',
         f'<p class="updline">آخر مراجعة للأسعار: {latest["date"]}، {latest["clock"]} {latest["half"]} بتوقيت القاهرة. '
         f'الموبايلات بتتراجع كل أسبوع.</p>',
         "<p>الصفحة دي مش مقال، دي قايمة أسعار: كل موبايل في القايمة بسعره المقروء من صفحة المنتج عند التاجر، "
         "وجنبه المتجر والتاريخ اللي اتقرأ فيه السعر. مفيش سعر هنا من غير تاريخ.</p>",
         "<p>صفوف سامسونج سعرها من متجر سامسونج مصر نفسه، وصفوف 2B من صفحة المنتج على 2b.com.eg، وكل صف مكتوب "
         "جنبه المتجر اللي اتقرأ منه. وده سعر الصفحة في لحظة القراءة، مش أرخص سعر في السوق، ولو السعر قديم يبقى لسه "
         "ما راجعناهوش، وسطر آخر تحديث فوق بيقولك إمتى راجعناه.</p>",
         ]
    for lo, hi, lab in BANDS:
        keys = [r for r in rows if band_of(r["price"]) == lab]
        if not keys:
            continue
        h.append(f'<div class="sec-h"><h2>{lab}</h2></div>')
        h.append('<table class="cmp"><thead><tr><th>الجهاز</th><th>المتجر</th><th>السعر</th><th>مقروء في</th><th>الصفحة</th></tr></thead><tbody>')
        for r in keys:
            tt = read_ts(r["ts"])
            if r["slug"]:
                name = f'<a href="{r["slug"]}.html">{bdi(r["name"])}</a>'
                link = f'<a href="{r["slug"]}.html">السعر والمواصفات</a>'
            else:
                name = bdi(r["name"])
                link = " — "
            h.append(f'<tr><td>{name}</td><td>{r["store"]}</td><td class="num">{egp(r["price"])} جنيه</td>'
                     f'<td>{tt["date"]}</td><td>{link}</td></tr>')
        h.append("</tbody></table>")
    h.append(f'<p class="updline">{n} جهاز في القايمة. كل سعر من صفحة المنتج عند التاجر المكتوب جنبه، والمواصفات من نفس الصفحة.</p>')
    h.append('<div class="sec-h"><h2>مش لاقي الموديل اللي بتدور عليه؟</h2></div>')
    h.append("<p>يبقى إحنا ما قرأناش سعره لسه من أي تاجر. بنضيف الجهاز لما يتقرأ سعره من صفحة المتجر بتاريخه، "
             "ومش بنحط سعر من غير قراءة. ولو عايز تعرف إزاي تختار بين الأجهزة اللي فوق، دليل الاختيار بالفئات السعرية بيشرح الفرق الحقيقي بين الفئات.</p>")
    h.append('<div class="pstrip"><a href="../">قسم الأسعار</a><a href="../models/">فهرس كل الموديلات</a><a href="../../phones.html">إزاي تختار موبايل في مصر</a><a href="../../comps.html">كل المقارنات</a></div>')
    h.append("</div></div>")
    h.append(footer(2))
    h.append('<script>(function(){var t=document.getElementById("navtoggle");if(!t)return;document.addEventListener("click",function(e){if(!t.checked)return;if(!e.target.closest(".bar")){t.checked=false;}},true);window.addEventListener("pageshow",function(){t.checked=false;});})();</script>')
    h.append("</body></html>")
    return iso_html("\n".join(h))


def appliance_links():
    """Every appliance device page, one link each, for the /prices/ hub.

    Read from the built pages so the hub can never list a device that does not
    exist, and can never miss one that does. This used to be a post-build pass
    (affiliate-top.py); it lives here now so regenerating /prices/ reproduces
    the hub exactly.
    """
    import glob as _glob
    out = []
    for f in sorted(_glob.glob(os.path.join(ROOT, "prices", "appliances", "*", "*.html"))):
        if os.path.basename(f) == "index.html":
            continue
        body = open(f, encoding="utf-8").read()
        m = re.search(r"<h1>(.*?)</h1>", body, re.S)
        name = re.sub(r"<[^>]+>", "", m.group(1)).strip() if m else os.path.basename(f)
        name = name.replace("سعر ", "").replace(" في مصر", "").strip()
        out.append(f'<a href="{os.path.relpath(f, os.path.join(ROOT, "prices"))}">{name}</a>')
    return '<div class="sec-h" id="all-appliances"><h2>كل جهاز منزلي بسعره</h2></div><div class="pstrip">' + "".join(out) + "</div>" if out else ""


def store_counts():
    """Where the prices come from: the store column of the read log, never a sentence typed by hand."""
    path = os.path.join(ROOT, "build", "data", "price-history.jsonl")
    newest = {}
    try:
        for line in open(path, encoding="utf-8"):
            try:
                o = json.loads(line)
            except ValueError:
                continue
            page = o.get("page") or ""
            if not page.startswith("prices/") or o.get("price") in (None, ""):
                continue
            if page not in newest or o["read_at"] > newest[page]["read_at"]:
                newest[page] = o
    except OSError:
        return None
    c = {}
    for o in newest.values():
        key = (o.get("store") or "?").lower()
        c[key] = c.get(key, 0) + 1
    return c


def source_sentence():
    """The sentence under the h1, built from the stores the log actually has."""
    c = store_counts()
    parts = []
    if c:
        for key, label in (("raneen", "رنين"), ("2b", "2B")):
            if c.get(key):
                parts.append("%s (%d صفحة)" % (label, c[key]))
        others = sum(v for k, v in c.items() if k not in ("raneen", "2b"))
        if others:
            parts.append("متجر الماركة زي سامسونج (%d صفحة)" % others)
    if not parts:
        parts = ["رنين", "2B", "متجر الماركة زي سامسونج"]
    return ("<p>كل سعر في القسم ده متقرؤ من صفحة المنتج على المتجر اللي مكتوب جنبه: "
            + "، ".join(parts) + "، ومكتوب معاه التاريخ والوقت. "
            "السعر من غير تاريخ مش معلومة، لأن المتجر بيغيّره من غير إشعار، وده اللي القسم ده اتبنى عليه.</p>")


def hub_page(prices_all):
    latest = read_ts(max(prices_all[k]["ts"] for k in prices_all))
    n = len(prices_all)
    canon = "/prices/"
    title = "أسعار الأجهزة في مصر، بتاريخ القراءة | اشتري صح"
    app = os.path.exists(os.path.join(ROOT, "prices", "appliances", "index.html"))
    desc = ("قسم الأسعار: كل جهاز بسعره وتاريخ قراءته من المتجر اللي بنقرأ منه. "
            f"موبايلات سامسونج ({n} جهاز) آخر مراجعة {latest['date']}"
            + ("، وثلاجات وغسالات سامسونج بسعرها وتاريخه." if app else "، وباقي الأقسام لما تبدأ قراءتها."))
    assert len(title) <= 60, (len(title), title)
    assert len(desc) <= 160, (len(desc), desc)
    model_strip = ('<div class="pstrip">' + "".join(
        '<a href="mobiles/%s.html">%s</a>' % (DEV[k]["slug"], k) for k in sorted(prices_all)) + '</div>')
    h = [head(title, desc, canon, 1, extra_ld=ld_breadcrumb([("الرئيسية", "/"), ("الأسعار", "/prices/")])),
         header(1, "الأسعار"),
         '<div class="wrap"><div class="simple">',
         '<span class="meta"><a href="../index.html">الرئيسية</a> / الأسعار</span>',
         "<h1>الأسعار</h1>",
         '<p class="sub">كل سعر هنا جنبه تاريخ قراءته</p>',
         f'<div class="meta">بقلم محمود صلاح | آخر تحديث {latest["date"]}</div>',
         f'<p class="updline">آخر مراجعة للأسعار: {latest["date"]}، {latest["clock"]} {latest["half"]} بتوقيت القاهرة.</p>',
         "<p>القسم ده مختلف عن باقي الموقع. باقي الصفحات بتقولك إيه اللي يفرق قبل ما تدفع، وهنا بنقولك السعر نفسه ومتى قرأناه.</p>",
         source_sentence(),
         "<p>الموبايلات بتتراجع كل أسبوع، والأجهزة المنزلية والأجهزة الصغيرة كل شهر. ولو عدّى وقت المراجعة، "
         "السعر اللي على الصفحة بيبقى أقدم سعر مقروء، مش وعد بالسعر الحالي.</p>",
         '<div class="sec-h" id="all"><h2>الأقسام</h2></div>',
         '<div class="grid">',
         f'<article class="card"><div class="b"><span class="lab">موبايلات</span>'
         f'<h3><a href="mobiles/">أسعار موبايلات سامسونج في مصر</a></h3>'
         f'<p>{n} جهاز من متجر سامسونج مصر، كل واحد بسعره وتاريخ قراءته ومواصفاته.</p>'
         f'<div class="tier">آخر مراجعة: {latest["date"]} — بتتراجع كل أسبوع</div></div></article>',
         '<article class="card"><div class="b"><span class="lab">تحت 15 ألف</span>'
         '<h3><a href="under-15k.html">موبايلات سامسونج تحت 15 ألف جنيه</a></h3>'
         '<p>الأجهزة اللي سعرها تحت 15 ألف، وسعر كل واحد وتاريخ قراءته، والفرق بينهم في المساحة والرام والدعم.</p>'
         f'<div class="tier">آخر مراجعة: {latest["date"]}</div></div></article>',
         '<article class="card"><div class="b"><span class="lab">شبكة 5G</span>'
         '<h3><a href="5g.html">موبايلات سامسونج 5G وأسعارها</a></h3>'
         '<p>كل جهاز 5G من سامسونج مصر بسعره وتاريخ قراءته، والفرق اللي بيدفعك تختار واحد منهم.</p>'
         f'<div class="tier">آخر مراجعة: {latest["date"]}</div></div></article>',
         '<article class="card"><div class="b"><span class="lab">من 20 لـ30 ألف</span>'
         '<h3><a href="20-30k.html">موبايلات سامسونج من 20 لـ30 ألف جنيه</a></h3>'
         '<p>الأجهزة اللي سعرها بين 20 و30 ألف، وسعر كل واحد وتاريخ قراءته، وإيه اللي بيتغير في المدى ده.</p>'
         f'<div class="tier">آخر مراجعة: {latest["date"]}</div></div></article>',
         '<article class="card"><div class="b"><span class="lab">الكاميرا</span>'
         '<h3><a href="camera.html">موبايلات بكاميرا ثابتة (OIS)</a></h3>'
         '<p>الأجهزة اللي كاميرتها الأساسية فيها تثبيت بصري، بسعرها وتاريخ قراءته، والفرق بينها.</p>'
         f'<div class="tier">آخر مراجعة: {latest["date"]}</div></div></article>',
         '<article class="card"><div class="b"><span class="lab">شاشة 120 هرتز</span>'
         '<h3><a href="120hz.html">موبايلات بشاشة 120 هرتز</a></h3>'
         '<p>الأجهزة اللي معدل شاشتها 120 هرتز، بسعر كل واحد وتاريخ قراءته، وإيه اللي بيفرق فعلاً في المعدل ده.</p>'
         f'<div class="tier">آخر مراجعة: {latest["date"]}</div></div></article>',
         '<article class="card"><div class="b"><span class="lab">دعم التحديثات</span>'
         '<h3><a href="updates.html">مين هيفضل مدعوم لحد امتى</a></h3>'
         '<p>تاريخ انتهاء دعم التحديثات اللي سامسونج مصر ناشراه لكل موديل، مرتب من الأطول دعمًا، وسعره.</p>'
         f'<div class="tier">آخر مراجعة: {latest["date"]}</div></div></article>',
         '<article class="card"><div class="b"><span class="lab">الأخف وزنًا</span>'
         '<h3><a href="light.html">أخف موبايلات سامسونج في مصر</a></h3>'
         '<p>كل الأجهزة مرتبة من الأخف للأتقل بوزن الشركة، وسعر كل واحد وتاريخ قراءته.</p>'
         f'<div class="tier">آخر مراجعة: {latest["date"]}</div></div></article>',
         '<article class="card"><div class="b"><span class="lab">فهرس</span>'
         '<h3><a href="models/#budget">اختار موبايل بميزانيتك</a></h3>'
         f'<p>{n} موديل في جدول واحد: أهم مواصفاته، وسعره، والتاريخ اللي اتقرأ فيه. ابدأ من هنا لو عارف اسم الموديل.</p>'
         f'<div class="tier">آخر مراجعة: {latest["date"]}</div></div></article>',
         ]
    # the phone cards are one group; everything else gets its own heading, so the index reads
    # as two rows of sections instead of one long wall of cards
    h += ['</div>',
          '<div class="sec-h"><h2>أقسام المنتجات</h2></div>',
          '<div class="grid">']
    if os.path.exists(os.path.join(ROOT, "best-phones-under-15k.html")):
        h.append('<article class="card"><div class="b"><span class="lab">دليل شراء</span>'
                 '<h3><a href="../best-phones-under-15k.html">أفضل ١٠ موبايلات تحت ١٥ ألف</a></h3>'
                 '<p>عشرة أجهزة مرتبة من الأرخص للأغلى، كل واحد بسعره وتاريخ قرايته ولمين يناسب.</p>'
                 '<div class="tier">بيتحدّث مع كل قراية سعر</div></div></article>')
    if os.path.exists(os.path.join(ROOT, "prices/half-auto-washers.html")):
        h.append('<article class="card"><div class="b"><span class="lab">غسالات عادية</span>'
                 '<h3><a href="half-auto-washers.html">أسعار الغسالات العادية في مصر</a></h3>'
                 '<p>خمس غسالات نصف أوتوماتيك بحوضين، من 2,899 لـ8,844 جنيه، كل واحدة بسعرها وتاريخ قرايته والمتجر اللي اتقرأ منه.</p>'
                 '<div class="tier">آخر مراجعة: 30 ديسمبر 2026</div></div></article>')
    if os.path.exists(os.path.join(ROOT, "prices/fridges.html")):
        h.append('<article class="card"><div class="b"><span class="lab">ثلاجات</span>'
                 '<h3><a href="fridges.html">أسعار الثلاجات في مصر</a></h3>'
                 '<p>سبع ثلاجات من 9,699 لـ68,249 جنيه، كل واحدة بسعرها وتاريخ قرايته ولينك صفحتها.</p>'
                 '<div class="tier">آخر مراجعة: 30 ديسمبر 2026</div></div></article>')
    if os.path.exists(os.path.join(ROOT, "best-gaming-monitors-under-10k.html")):
        h.append('<article class="card"><div class="b"><span class="lab">دليل شراء</span>'
                 '<h3><a href="../best-gaming-monitors-under-10k.html">أفضل ٥ شاشات تحت ١٠ آلاف</a></h3>'
                 '<p>خمس شاشات للجيمنج والشغل، من 100 لـ320 هرتز، كل واحدة بسعرها وتاريخ قرايته.</p>'
                 '<div class="tier">بيتحدّث مع كل قراية سعر</div></div></article>')
    if os.path.exists(os.path.join(ROOT, "best-student-laptops-under-45k.html")):
        h.append('<article class="card"><div class="b"><span class="lab">دليل شراء</span>'
                 '<h3><a href="../best-student-laptops-under-45k.html">أفضل ٥ لابتوبات للطلبة تحت ٤٥ ألف</a></h3>'
                 '<p>خمس لابتوبات، مين بييجي بويندوز ومين لأ، والسعر بتاريخ قرايته.</p>'
                 '<div class="tier">بيتحدّث مع كل قراية سعر</div></div></article>')
    if os.path.exists(os.path.join(ROOT, "prices", "brands", "index.html")):
        h.append('<article class="card"><div class="b"><span class="lab">فهرس</span>'
                 '<h3><a href="brands/">كل البراندات</a></h3>'
                 '<p>الأجهزة مجمّعة بالبراند: سامسونج، إل جي، توشيبا، فريش وغيرهم، وكل واحد بسعره وتاريخ قرايته.</p>'
                 '<div class="tier">بيتحدّث مع قراية الأسعار</div></div></article>')
    if os.path.exists(os.path.join(ROOT, "prices", "appliances", "index.html")):
        h.append('<article class="card"><div class="b"><span class="lab">أجهزة منزلية</span>'
                 '<h3><a href="appliances/">أسعار الأجهزة المنزلية</a></h3>'
                 '<p>أجهزة منزلية بسعرها المقروء من متجر سامسونج مصر، كل جهاز بمواصفاته وتاريخ قراءته.</p>'
                 '<div class="tier">بتتراجع كل شهر</div></div></article>')
    # Section cards are generated from what is on disk: every section that has its own
    # index gets a card, with the number of device pages inside it. Written as data, so a
    # price rebuild can never quietly drop the links to the other sections again.
    SECTIONS = [
        ('laptops', 'لابتوبات', 'أسعار اللابتوبات', 'لابتوبات بسعرها المقروء من صفحة المنتج، ومواصفاتها الأساسية.', 'بتتراجع كل شهر'),
        ('kitchen', 'مطبخ', 'أسعار أجهزة المطبخ', 'قلايات وبوتاجازات وأجهزة مطبخ بسعرها وتاريخ قراءته.', 'بتتراجع كل شهر'),
        ('air-conditioners', 'تكييفات', 'أسعار التكييفات', 'تكييفات سبليت بالقدرة والسعر وتاريخ القراءة.', 'بتتراجع كل شهر'),
        ('home', 'أجهزة منزلية صغيرة', 'أسعار الأجهزة المنزلية الصغيرة', 'مكانس وأجهزة صغيرة بسعرها وتاريخ قراءته.', 'بتتراجع كل شهر'),
        ('audio', 'سماعات', 'أسعار السماعات', 'سماعات بلوتوث بسعرها المقروء ومواصفاتها.', 'بتتراجع كل شهر'),
        ('watches', 'ساعات', 'أسعار الساعات الذكية', 'ساعات ذكية وسوارات بسعرها وتاريخ قراءته.', 'بتتراجع كل شهر'),
        ('storage', 'تخزين', 'أسعار التخزين', 'فلاشات وكروت ذاكرة وأقراص بسعرها وتاريخ قراءته.', 'بتتراجع كل شهر'),
        ('furniture', 'أثاث', 'أسعار الأثاث', 'أثاث بسعره المقروء من صفحة المنتج.', 'بتتراجع كل شهر'),
        ('shoes', 'أحذية', 'أحذية وسنيكرز', 'سنيكرز وشباشب رجالي ونسائي بسعرها وتوفرها من صفحة المتجر.', 'بتتراجع كل شهر'),
        ('toys', 'ألعاب', 'ألعاب أطفال', 'ألعاب أطفال وعربيات ومكعبات بسعرها وتوفرها من صفحة المتجر.', 'بتتراجع كل شهر'),
        ('baby', 'أطفال', 'أسعار مستلزمات الأطفال', 'عربيات أطفال وأسرّة وأدوات رعاية بسعرها وتوفرها من صفحة المتجر.', 'بتتراجع كل شهر'),
        ('kitchen-tools', 'أدوات مطبخ', 'أسعار مستلزمات المطبخ', 'أدوات ومستلزمات مطبخ بسعرها وتوفرها من صفحة المتجر.', 'بتتراجع كل شهر'),
        ('beauty', 'تجميل', 'أسعار التجميل والعناية', 'مستحضرات عناية وتجميل بسعرها وتوفرها من صفحة المتجر.', 'بتتراجع كل شهر'),
        ('sport', 'رياضة', 'أسعار الرياضة واللياقة', 'أدوات رياضة ولياقة بسعرها وتوفرها من صفحة المتجر.', 'بتتراجع كل شهر'),
        ('cases', 'جرابات', 'أسعار جرابات وأغطية الموبايل', 'جرابات وكفرات موبايل بسعرها وتوفرها من صفحة المتجر.', 'بتتراجع كل شهر'),
        ('accessories', 'إكسسوارات', 'أسعار إكسسوارات الموبايل', 'كابلات ومحولات وإكسسوارات موبايل بسعرها وتوفرها من صفحة المتجر.', 'بتتراجع كل شهر'),
        # sections that had no card: the title and the blurb are read off the section's own
        # page, so the card cannot describe something the section does not say
        ('blenders', 'خلاطات', None, None, 'بتتراجع كل شهر'),
        ('chargers', 'شواحن', None, None, 'بتتراجع كل شهر'),
        ('dispensers', 'مبردات مياه', None, None, 'بتتراجع كل شهر'),
        ('fans', 'مراوح', None, None, 'بتتراجع كل شهر'),
        ('irons', 'مكاوي', None, None, 'بتتراجع كل شهر'),
        ('microwaves', 'ميكروويف', None, None, 'بتتراجع كل شهر'),
        ('monitors', 'شاشات', None, None, 'بتتراجع كل شهر'),
        ('printers', 'طابعات', None, None, 'بتتراجع كل شهر'),
        ('routers', 'راوترات', None, None, 'بتتراجع كل شهر'),
        ('vacuums', 'مكانس', None, None, 'بتتراجع كل شهر'),
        ('dishwashers', 'غسالات أطباق', None, None, 'بتتراجع كل شهر'),
    ]
    # mobiles and appliances already have their own cards above
    for slug, lab, title_s, blurb, cadence in SECTIONS:
        idx = os.path.join(ROOT, "prices", slug, "index.html")
        if not os.path.exists(idx):
            continue
        if 'href="%s/"' % slug in ''.join(h):
            continue   # already has a card above: one link per section, never two
        pages = [x for x in glob.glob(os.path.join(ROOT, "prices", slug, "**", "*.html"), recursive=True)
                 if os.path.basename(x) != "index.html"]
        if not pages:
            continue
        if not title_s or not blurb:
            own = open(idx, encoding="utf-8").read()
            mh = re.search(r"<h1[^>]*>(.*?)</h1>", own, re.S)
            md = re.search(r'<meta name="description" content="([^"]*)"', own)
            title_s = title_s or (re.sub(r"<[^>]+>", "", mh.group(1)).strip() if mh else lab)
            if not blurb and md:
                blurb = re.sub(r"[،,]\s*كل سعر مقروء[^.]*\.?\s*$", "", md.group(1)).strip()
            blurb = blurb or title_s
        h.append('<article class="card"><div class="b"><span class="lab">%s</span>'
                 '<h3><a href="%s/">%s</a></h3>'
                 '<p>%s</p>'
                 '<div class="tier">%d صفحة سعر — %s</div></div></article>'
                 % (lab, slug, title_s, blurb, len(pages), cadence))
    h += [
         '</div>',
         '<div class="sec-h"><h2>إزاي بنقرأ السعر</h2></div>',
         "<p>بنفتح صفحة المنتج على المتجر اللي بنقرأ منه، بنقرأ السعر اللي معروض على الجهاز نفسه، وبنكتب التاريخ والوقت مع القراءة. "
         "لو الصفحة مش عارضة سعر، الجهاز مش بيدخل القايمة، ومفيش رقم بيتحسب بالتقدير. "
         "والمواصفات بتتقرأ من نفس الصفحة، والرقم اللي الشركة مش ناشرة له مش بنكتبه.</p>",
         '<p>التفاصيل الكاملة في <a href="../methodology.html">منهجية التقييم</a>.</p>',
         '<div class="sec-h"><h2>كل قسم وفيه كام صفحة سعر</h2></div>',
         '<p>وعايز كل حاجة في جدول واحد؟ <a href="all.html">كل المنتجات في صفحة واحدة</a>، '
         'بالمتجر والسعر وتاريخ القراءة.</p>',
         "<p>كل قسم تحت فيه صفحة لكل جهاز بسعره وتاريخ قراءته، والفهارس فوق بتوديك على القسم كله. "
         "الأقسام كلها موجودة، ومفيش قسم مستني.</p>",
         '<div class="sec-h"><h2>أقسام الأجهزة المنزلية</h2></div>',
         '<div class="pstrip">'
         '<a href="appliances/refrigerators/">ثلاجات سامسونج بأسعارها</a>'
         '<a href="appliances/washers/">غسالات سامسونج بأسعارها</a>'
         '<a href="appliances/tvs/">تلفزيونات سامسونج بأسعارها</a>'
         '</div>' + appliance_links(),
         '<div class="sec-h"><h2>كل موديل موبايل على حدة</h2></div>',
         model_strip,
         '<div class="pstrip"><a href="../comps.html">كل المقارنات</a><a href="../phones.html">إزاي تختار موبايل في مصر</a><a href="../methodology.html">منهجية التقييم</a></div>',
         "</div></div>",
         footer(1),
         '<script>(function(){var t=document.getElementById("navtoggle");if(!t)return;document.addEventListener("click",function(e){if(!t.checked)return;if(!e.target.closest(".bar")){t.checked=false;}},true);window.addEventListener("pageshow",function(){t.checked=false;});})();</script>',
         "</body></html>"]
    return iso_html("\n".join(h))



def models_index_page(prices_all, specs):
    """One index of every model we hold a dated price for: the page a visitor lands on
    when they know the model name and nothing else."""
    merchant = load_merchant_mobiles()
    rows = band_entries(prices_all, merchant)
    latest = read_ts(max(r["ts"] for r in rows))
    n = len(rows)
    canon = "/prices/models/"
    title = "كل موديل بسعره وتاريخ قراءته: فهرس الأسعار | اشتري صح"
    desc = (f"فهرس {n} موبايل في قسم الأسعار: أهم مواصفات كل واحد، وسعره المقروء من صفحة المنتج عند تاجره، "
            "وتاريخ القراءة.")
    assert len(title) <= 60, (len(title), title)
    assert len(desc) <= 160, (len(desc), desc)

    def short(k):
        r = specs.get(k)
        if not r:
            return "—"
        bits = []
        sc = screen_fmt(r)
        if sc:
            bits.append(f"شاشة {sc}")
        if r.get("battery"):
            bits.append(f"بطارية {r['battery']} مللي")
        if r.get("rear"):
            cam = r["rear"]
            if "MP" in cam:
                cam = re.sub(r"\s*MP\b", "", cam).strip() + " ميجابكسل"
            bits.append(f"كاميرا {cam}")
        if r.get("ram"):
            bits.append(f"رام {r['ram']} جيجا")
        if r.get("storage"):
            bits.append(f"{r['storage']} جيجا")
        return " · ".join(bdi(b) for b in bits) if bits else "—"

    h = [head(title, desc, canon, 2, extra_ld=ld_breadcrumb(
        [("الرئيسية", "/"), ("الأسعار", "/prices/"), ("كل الموديلات", "/prices/models/")])),
         header(2, "الأسعار"),
         '<div class="wrap"><div class="simple">',
         '<span class="meta"><a href="../../index.html">الرئيسية</a> / <a href="../">الأسعار</a> / كل الموديلات</span>',
         "<h1>كل موديل بسعره وتاريخ قراءته</h1>",
         f'<div class="meta">بقلم محمود صلاح | آخر تحديث {latest["date"]}</div>',
         f'<p class="updline">آخر مراجعة للأسعار: {latest["date"]}، {latest["clock"]} {latest["half"]} بتوقيت القاهرة.</p>',
         "<p>دي فهرس قسم الأسعار: كل موبايل قرأنا سعره من صفحة المنتج عند تاجر، ومكتوب جنب كل صف المتجر اللي "
         "اتقرأ منه (سامسونج مصر أو 2B)، مع أهم مواصفاته والسعر والتاريخ اللي اتقرأ فيه. اللي مش في القايمة معناه "
         "إننا ما قرأناش سعره لسه من أي تاجر، ومش بنحط رقم من غير قراءة.</p>",
         f'<p>العدد الحالي {n} موبايل، وكل واحد له صفحة فيها مواصفاته الكاملة وسعره وتاريخه.</p>',
         '<section id="budget" class="budget-tool" hidden aria-labelledby="budget-title">',
         '<h2 id="budget-title">إيه اللي يناسب ميزانيتك؟</h2>',
         '<p>اكتب أقصى مبلغ بالجنيه عشان تشوف الموديلات المناسبة من الأسعار المقروءة بتاريخها، من أي متجر.</p>',
         '<form id="budget-form" class="budget-form">',
         '<div><label for="budget-input">الحد الأقصى بالجنيه</label><input id="budget-input" name="budget" inputmode="numeric" type="text" dir="auto" maxlength="12" placeholder="مثال: 25000" aria-describedby="budget-status" autocomplete="off"></div>',
         '<button type="submit">اعرض الموديلات</button><button type="button" id="budget-reset" class="budget-secondary" hidden>عرض الكل</button>',
         '</form>',
         '<p id="budget-status" role="status" aria-live="polite"></p>',
         '</section>',
         '<div id="budget-results">',
         ]
    def short_merchant(r):
        vals = dict((k, v) for k, v in (r.get("specs") or []))
        bits = []
        if vals.get("الشاشة"):
            bits.append("شاشة " + vals["الشاشة"].split("،")[0])
        if vals.get("الرام"):
            bits.append("رام " + vals["الرام"])
        if vals.get("التخزين"):
            bits.append(vals["التخزين"])
        return " · ".join(bdi(b) for b in bits) if bits else "—"

    for lo, hi, lab in BANDS:
        keys = [r for r in rows if band_of(r["price"]) == lab]
        if not keys:
            continue
        h.append(f'<div class="sec-h"><h2>{lab}</h2></div>')
        h.append('<table class="cmp"><thead><tr><th>الموديل</th><th>المتجر</th><th>أهم المواصفات</th><th>السعر</th><th>مقروء في</th></tr></thead><tbody>')
        for r in keys:
            tt = read_ts(r["ts"])
            if r["slug"] and r["store"] == SAMSUNG:
                name = f'<a href="../mobiles/{r["slug"]}.html">{bdi(r["name"])}</a>'
                summ = short(r["name"])
            elif r["slug"]:
                name = f'<a href="../mobiles/{r["slug"]}.html">{bdi(r["name"])}</a>'
                summ = short_merchant(r)
            else:
                name = bdi(r["name"])
                summ = short(r["name"])
            h.append(f'<tr><td>{name}</td><td>{r["store"]}</td><td>{summ}</td>'
                     f'<td class="num">{egp(r["price"])} جنيه</td><td>{tt["date"]}</td></tr>')
        h.append("</tbody></table>")
    h.append("</div>")
    h.append(f'<p class="updline">{n} موبايل. كل سعر من صفحة المنتج عند التاجر المكتوب جنبه، مش أرخص سعر في السوق، والمواصفات من نفس الصفحة.</p>')
    h.append('<div class="sec-h"><h2>الموديل اللي بتدور عليه مش هنا؟</h2></div>')
    h.append("<p>يبقى ما قرأناش سعره لسه. بنضيف الموديل لما يتقرأ سعره من صفحة المتجر بتاريخه. "
             "ولو محتاج تختار بين اللي فوق، دليل الاختيار بالفئات السعرية بيشرح الفرق الحقيقي بين الفئات، "
             "والمقارنات بتديك الفروق بالأرقام.</p>")
    h.append('<div class="pstrip"><a href="../">قسم الأسعار</a><a href="../mobiles/">أسعار الموبايلات</a>'
             '<a href="../under-15k.html">تحت 15 ألف جنيه</a><a href="../20-30k.html">من 20 لـ30 ألف</a>'
             '<a href="../5g.html">موبايلات 5G</a><a href="../camera.html">الكاميرا والثبات</a>'
             '<a href="../120hz.html">شاشة 120 هرتز</a><a href="../updates.html">دعم التحديثات</a>'
             '<a href="../light.html">الأخف وزنًا</a>'
             '<a href="../../comps.html">كل المقارنات</a><a href="../../phones.html">إزاي تختار موبايل في مصر</a></div>')
    h.append("</div></div>")
    h.append(footer(2))
    h.append('<script src="budget.js" defer></script>')
    h.append('<script>(function(){var t=document.getElementById("navtoggle");if(!t)return;document.addEventListener("click",function(e){if(!t.checked)return;if(!e.target.closest(".bar")){t.checked=false;}},true);window.addEventListener("pageshow",function(){t.checked=false;});})();</script>')
    h.append("</body></html>")
    return iso_html("\n".join(h))


def main():
    prices_all = load_prices()
    specs = load_specs()
    cmp_titles = {}
    for p in ("c22", "c23", "c24", "c25", "c26", "c27", "c28", "c29"):
        t = h1_of(p)
        if t:
            cmp_titles[p] = t
    missing_price = [k for k in DEV if k not in prices_all]
    missing_spec = [k for k in DEV if k not in specs]
    if missing_price:
        sys.exit("no dated price for: " + ", ".join(missing_price))

    os.makedirs(os.path.join(ROOT, "prices", "mobiles"), exist_ok=True)
    written = []
    order = sorted(prices_all, key=lambda k: prices_all[k]["price"])
    for i, k in enumerate(order):
        if k not in DEV:
            continue
        path = os.path.join(ROOT, "prices", "mobiles", DEV[k]["slug"] + ".html")
        open(path, "w", encoding="utf-8").write(device_page(k, prices_all[k], specs.get(k), i, prices_all, cmp_titles))
        written.append(os.path.relpath(path, ROOT))
    cat = os.path.join(ROOT, "prices", "mobiles", "index.html")
    open(cat, "w", encoding="utf-8").write(category_page(prices_all, specs, cmp_titles))
    written.append(os.path.relpath(cat, ROOT))
    os.makedirs(os.path.join(ROOT, "prices", "models"), exist_ok=True)
    midx = os.path.join(ROOT, "prices", "models", "index.html")
    open(midx, "w", encoding="utf-8").write(models_index_page(prices_all, specs))
    written.append(os.path.relpath(midx, ROOT))
    hub = os.path.join(ROOT, "prices", "index.html")
    open(hub, "w", encoding="utf-8").write(hub_page(prices_all))
    written.append(os.path.relpath(hub, ROOT))
    print("wrote", len(written), "pages")
    for w in written:
        print("  ", w)
    if missing_spec:
        print("no specs read yet (page carries price only):", ", ".join(missing_spec))
    print("prices from", sorted(set(p["tsv"] for p in prices_all.values())))

if __name__ == "__main__":
    main()
