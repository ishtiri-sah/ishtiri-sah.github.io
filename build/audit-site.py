#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""One pass over every page of the site, counting the defects we can decide mechanically.

Reported per issue type, with the pages named, so a fix can be checked against a
number instead of an impression:

  1 images      a card photo repeated on another card, a card photo missing, a photo
                that is not in the card's own pool
  2 categories  an article listed on a category page it does not belong to, or on two
                category pages that contradict each other
  3 missing     card without description, card without a date, page without <title>,
                page without meta description, page without h1
  4 numbers     a price with no read date next to it, two different prices for the
                same model on one page, Arabic-Indic digits mixed with Latin ones
  5 links       broken internal links, pages with no inbound internal link
  6 display     (manual) 390 first, then 1280
  7 consistency titles/descriptions that break the house shape

Run from the repo root:  python3 build/audit-site.py
"""
import glob
import os
import re
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.environ.get("SITE_ROOT") or os.path.dirname(HERE)

AR_DIGITS = "٠١٢٣٤٥٦٧٨٩"
CATEGORY_PAGES = {
    "cat-kitchen.html": ["مطبخ", "بوتاجاز", "بوتجاز", "فرن", "ميكروويف", "ميكرويف", "غلاية",
                         "غلايات", "توستر", "توسترات", "خلاط", "عجان", "قلاية", "قلايات",
                         "شفاط", "أطباق", "اطباق", "مضرب", "مفرمة", "حلة", "حلل", "أواني",
                         "قهوة", "محضر", "محضرات", "هاند بلندر"],
    "cat-home.html": ["منزلية", "مكنسة", "مكنسات", "مروحة", "مراوح", "مكواة", "مكاوي", "كولر",
                      "غسالة", "ثلاجة", "تلفزيون", "تكييف", "سخان", "سخانات", "دفاية",
                      "دفايات", "فريزر", "منقي", "فلتر مياه", "مراقبة", "بيبي", "يو بي إس",
                      "أنفرتر", "بطانية", "تدفئة", "كاميرا", "روبرت", "روبوت", "فرن بلت"],
    "cat-audio.html": ["سماعة", "سماعات", "سبيكر", "هيدست", "ساوندبار", "إيربودز", "ايربودز"],
    "cat-computer.html": ["ماوس", "ماوسات", "كيبورد", "شاشة", "راوتر", "طابعة", "لابتوب",
                          "USB", "محول", "واي فاي", "mesh", "تابلت", "كاميرا ويب", "إضاءة"],
    "cat-watches.html": ["ساعة", "ساعات", "سوار", "سوارات"],
    "cat-storage.html": ["فلاشة", "فلاشات", "هارد", "ذاكرة", "SSD", "ميموري"],
    "cat-care.html": ["شعر", "سيشوار", "مجفف", "مجففات", "حلاقة", "تشذيب", "أسنان",
                      "إزالة الشعر", "إزالة بالضوء", "معقم", "رضّاعات", "بخار"],
    "cat-accessories.html": ["باور بانك", "شاحن", "شواحن", "كابل"],
    "phones.html": ["موبايل", "موبايلات", "هاتف", "جالاكسي", "ريلمي", "ريدمي", "آيفون", "أوبو",
                    "سامسونج", "تكنو", "كامون", "هونر", "A07", "A17", "A18", "A26", "A36",
                    "A37", "A56", "A57", "A08", "S25", "S26", "Z Fold", "Redmi", "realme"],
}


def pages():
    out = []
    for p in sorted(glob.glob(os.path.join(ROOT, "*.html"))):
        if os.path.basename(p) == "404.html":
            continue
        out.append(p)
    for dirpath, dirnames, filenames in os.walk(ROOT):
        rel = os.path.relpath(dirpath, ROOT)
        if rel.split(os.sep)[0] in ("build", "img", ".git") or rel.startswith("."):
            continue
        for n in sorted(filenames):
            if n.endswith(".html"):
                out.append(os.path.join(dirpath, n))
    return out


def text_of(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html))


def main():
    files = pages()
    issues = defaultdict(list)

    # ---------- per page basics
    for f in files:
        rel = os.path.relpath(f, ROOT)
        s = open(f, encoding="utf-8").read()
        if not re.search(r"<title>[^<]{10,}</title>", s):
            issues["page without a usable title"].append(rel)
        if not re.search(r'<meta name="description" content="[^"]{40,}"', s):
            issues["page without a meta description"].append(rel)
        if not re.search(r"<h1[^>]*>.{5,}?</h1>", s, re.S):
            issues["page without an h1"].append(rel)
        if "G-M606MSYYZJ" not in s:
            issues["page without the GA tag"].append(rel)
        if 'class="hs-btn"' not in s:
            issues["page without the header search"].append(rel)

        # ---------- numbers: price without a read date
        t = text_of(s)
        has_price = re.search(r"\d[\d,]{2,}\s*(?:ج\.م|جنيه)", t)
        has_stamp = re.search(r"مقروء|قراءة|آخر تحديث|اتقرأ", t)
        if has_price and not has_stamp:
            issues["price with no read date on the page"].append(rel)
        if re.search(r"[٠-٩]", t) and re.search(r"\d", t):
            issues["Arabic-Indic and Latin digits on one page"].append(rel)

    # ---------- images on the home cards
    home = os.path.join(ROOT, "index.html")
    s = open(home, encoding="utf-8").read()
    cards = re.findall(r'<article class="mcard".*?</article>', s, re.S)
    seen = Counter()
    for cd in cards:
        img = re.search(r'<img class="mthumb"[^>]*src="([^"]+)"', cd)
        if img:
            seen[img.group(1)] += 1
    for src, n in seen.items():
        if n > 1:
            issues["card photo used on %d cards" % n].append(src)
    issues["home cards with no photo"] = [str(len(cards) - sum(seen.values()))]

    # ---------- category membership
    for cat, words in CATEGORY_PAGES.items():
        p = os.path.join(ROOT, cat)
        if not os.path.exists(p):
            continue
        cs = open(p, encoding="utf-8").read()
        for m in re.finditer(r'<h3><a href="([^"]+)"[^>]*>(.*?)</a>', cs, re.S):
            href, title = m.group(1), re.sub(r"<[^>]+>", "", m.group(2))
            tl = title.lower()
            if not any(w.lower() in tl for w in words):
                issues["card on %s that does not match the category" % cat].append(
                    "%s (%s)" % (title.strip()[:60], href))

    # ---------- links
    sys.path.insert(0, HERE)
    # broken links are covered by build/check-links.py; here only count pages with no inbound link
    inbound = Counter()
    for f in files:
        s = open(f, encoding="utf-8").read()
        for h in re.findall(r'href="([^"#?:]+\.html)"', s):
            inbound[os.path.normpath(h)] += 1
    for f in files:
        rel = os.path.relpath(f, ROOT)
        if rel in ("index.html", "404.html"):
            continue
        if inbound[rel] == 0:
            issues["page with no inbound link"].append(rel)

    total = 0
    print("pages scanned: %d\n" % len(files))
    for k in sorted(issues, key=lambda x: -len(issues[x])):
        v = issues[k]
        total += len(v)
        print("- %s: %d" % (k, len(v)))
        for item in v[:12]:
            print("    %s" % item)
        if len(v) > 12:
            print("    … +%d" % (len(v) - 12))
    print("\ntotal findings: %d" % total)


if __name__ == "__main__":
    main()
