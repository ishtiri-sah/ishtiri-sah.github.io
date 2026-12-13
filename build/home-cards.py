#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Put a thumbnail and a real date on every card on the home page.

Why: the cards were text only, while the sites we benchmark against show an image
and a date on every card. A visitor reads "someone is still working on this" from
that, and our whole promise is a dated price.

Rules this follows:
  - the image is the category's product photo, never a stock or decorative image
  - a card whose subject is not a product gets no image at all
  - the date is the page's own last-updated line, read from the page itself; a page
    with no date on it gets no date on its card, never today's date
  - idempotent: a card that already carries a thumbnail or a date is left alone

Run from the repo root:  python3 build/home-cards.py
"""
import glob
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.environ.get("SITE_ROOT") or os.path.dirname(HERE)

# title keyword -> category image in img/thumb/. Order matters: first match wins.
CATS = [
    # Only categories we hold a photo OF THAT THING for. A card about a camera or a
    # monitor gets no image, because we have no camera or monitor photo and a vacuum
    # next to a security-camera comparison is worse than no picture.
    ("mobiles",  ["موبايل", "هاتف", "جالاكسي", "ريلمي", "ريدمي", "آيفون", "ايفون", "شاومي", "أوبو", "اوبو", "إنفينكس", "هونر", "5g"]),
    ("ac",       ["تكييف", "حصان"]),
    ("heaters",  ["سخان", "سخانات"]),
    ("laptops",  ["لابتوب", "لاب توب", "كمبيوتر"]),
    ("audio",    ["سماعة", "سماعات", "سبيكر", "هيدست", "إيربودز", "ايربودز", "ساوندبار"]),
    ("watches",  ["ساعة", "ساعات"]),
    ("storage",  ["ذاكرة", "هارد", "فلاشة", "ssd", "كارت ميموري"]),
    ("furniture", ["أثاث", "اثاث", "سرير", "دولاب", "كنبة", "ترابيزة", "غرفة نوم", "مرتبة"]),
    ("kitchen",  ["ثلاجة", "غسالة", "تلفزيون", "بوتاجاز", "فرن", "ميكروويف", "غلاية", "توستر",
                  "خلاط", "عجان", "قلاية", "شفاط", "أطباق", "اطباق", "مطبخ", "مضرب"]),
    ("home",     ["مكنسة", "مروحة", "كولر", "مكواة"]),
]

DATE_UPD = re.compile(r'آخر تحديث[:：]?\s*([^<\n]{3,40}?)\s*<')
DATE_PUB = re.compile(r'نُشر\s*([^<\n]{3,40}?)\s*<')
CARD = re.compile(r'(<article class="mcard"[^>]*>)(.*?)(</article>)', re.S)
HREF = re.compile(r'<a href="([^"#?]+)"')


def image_for(cat, key):
    """One photo from this category, chosen by the card's own link so it is stable
    and two neighbouring cards do not show the same picture."""
    files = sorted(glob.glob(os.path.join(ROOT, "img", "thumb", cat + "-*.jpg")))
    if not files:
        return None
    return os.path.relpath(files[hash(key) % len(files)], ROOT).replace(os.sep, "/")


def category_of(title):
    t = title.lower()
    for cat, words in CATS:
        for w in words:
            if w in t:
                return cat
    return None


def date_of(path):
    try:
        s = open(path, encoding="utf-8").read()
    except OSError:
        return None
    m = DATE_UPD.search(s) or DATE_PUB.search(s)
    return m.group(1).strip() if m else None


def main():
    home = os.path.join(ROOT, "index.html")
    s = open(home, encoding="utf-8").read()
    added_img = added_date = 0

    def fix(m):
        nonlocal added_img, added_date
        open_tag, body, close_tag = m.group(1), m.group(2), m.group(3)
        href = HREF.search(body)
        if not href:
            return m.group(0)
        target = href.group(1)
        if target.startswith("http"):
            return m.group(0)
        title_m = re.search(r"<h3>(.*?)</h3>", body, re.S)
        title = re.sub(r"<[^>]+>", "", title_m.group(1)) if title_m else ""

        if 'class="mthumb"' not in body:
            cat = category_of(title)
            if cat:
                src = image_for(cat, target)
                img = (f'<img class="mthumb" src="{src}" alt="" width="104" height="78" '
                       f'loading="lazy" decoding="async">')
                body = img + body
                added_img += 1

        if 'class="mdate"' not in body:
            d = date_of(os.path.join(ROOT, target.split("#")[0]))
            if d:
                body = body + f'<span class="mdate">آخر تحديث {d}</span>'
                added_date += 1

        return open_tag + body + close_tag

    s2 = CARD.sub(fix, s)
    if s2 != s:
        open(home, "w", encoding="utf-8").write(s2)
    print(f"home-cards: thumbnails {added_img}, dates {added_date}")


if __name__ == "__main__":
    main()
