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
  - the date is re-read on every build: when the page's date moves, the card's does too
  - a card that already carries the right thumbnail is left alone

Run from the repo root:  python3 build/home-cards.py
"""
import glob
import importlib.util
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.environ.get("SITE_ROOT") or os.path.dirname(HERE)

# A card gets a photo only when the article is about the thing in the photo. These are
# the photos we actually hold, and each one is used at most once on the page: two cards
# showing the same picture, or a cooker next to a microwave article, is worse than a
# card with no picture at all.
# (keywords, the photos that ARE that thing, in the order to hand them out)
RULES = [
    (["تكييف", "سبليت"],                    ["ac-0", "ac-1", "ac-2", "ac-3", "ac-4", "ac-5"]),
    (["سخان", "سخانات"],                    ["heaters-0", "heaters-1", "heaters-2", "heaters-3",
                                             "heaters-4", "heaters-5", "heaters-6"]),
    (["لابتوب", "لاب توب", "فيفوبوك", "ايديا باد", "ideapad", "vivobook"],
                                            ["laptops-0", "laptops-1", "laptops-2", "laptops-3",
                                             "laptops-4", "laptops-5", "laptops-6"]),
    (["سماعة ذكية", "سبيكر ذكي"],           ["audio-6"]),
    (["سماعة", "سماعات", "إيربودز", "ايربودز", "buds"],
                                            ["audio-0", "audio-1", "audio-2", "audio-3",
                                             "audio-4", "audio-5"]),
    (["ساعة ذكية", "ساعات ذكية", "سمارت ووتش", "ساعة رياضية"],
                                            ["watches-0", "watches-1", "watches-3", "watches-4"]),
    (["فلاشة", "فلاشات"],                   ["storage-4", "storage-1"]),
    (["هارد", "ssd", "أس أس دي"],           ["storage-0", "storage-2", "storage-3"]),
    (["ذاكرة", "ميموري", "كارت ميموري"],     ["storage-1", "storage-3"]),
    (["بوتاجاز", "بوتاجازات", "فرن", "شواية"],
                                            ["kitchen-0", "kitchen-1", "kitchen-2", "kitchen-3",
                                             "kitchen-4", "kitchen-5", "kitchen-6"]),
    (["مكنسة", "مكنسات"],                   ["home-0"]),
    (["كولر", "كولرات", "مبرد مياه"],        ["home-2"]),
    (["منقي هواء", "فلتر هواء", "منقيات"],    ["home-1"]),
    (["مروحة", "مراوح"],                    ["home-3"]),
    (["مكواة بخار", "مكواة كهربائية", "مكواة"], ["home-4"]),
    (["سرير", "مرتبة"],                     ["furniture-3"]),
    (["كنبة"],                              ["furniture-2"]),
    (["دولاب"],                             ["furniture-0"]),
    (["ترابيزة", "سفرة"],                   ["furniture-4"]),
    (["موبايل", "موبايلات", "هاتف", "جالاكسي", "ريلمي", "ريدمي", "آيفون", "ايفون", "شاومي",
      "أوبو", "اوبو", "إنفينكس", "هونر", "5g", "a07", "a17", "a26", "a36", "a37", "a56",
      "a57", "a18", "a08", "s25", "s26", "z fold"],
                                            ["mobiles-0", "mobiles-1", "mobiles-2",
                                             "mobiles-3", "mobiles-4"]),
]

# a card about choosing, or about a whole category, is not a card about a product
NOT_A_PRODUCT = ["إزاي تختار", "ازاي تختار", "إزاي ", "أفضل ", "افضل ", "أنواع", "انواع",
                 "دليل", "الفرق بين الأنواع", "مقارنة أنواع", "إيه اللي", "قبل ما تشتري"]

# things that look like a keyword but are a different product
NOT_THAT_THING = ["مكواة شعر", "مكواة سيراميك للشعر", "فرن ميكروويف"]


DATE_UPD = re.compile(r'آخر تحديث[:：]?\s*([^<\n]{3,40}?)\s*<')
DATE_PUB = re.compile(r'نُشر\s*([^<\n]{3,40}?)\s*<')
CARD = re.compile(r'(<article class="mcard"[^>]*>)(.*?)(</article>)', re.S)
HREF = re.compile(r'<a href="([^"#?]+)"')


def photos_for(title):
    """The photos that really are the thing this card is about, or [] when none is."""
    t = title.strip().lower()
    for bad in NOT_A_PRODUCT:
        if bad in t:
            return []
    for bad in NOT_THAT_THING:
        if bad in t:
            return []
    for words, files in RULES:
        for w in words:
            if w in t:
                return files
    return []




def _card_picker():
    """The product-photo picker used on the category pages, so a card here can show the
    same real product photo instead of having none."""
    path = os.path.join(HERE, "category-cards.py")
    spec = importlib.util.spec_from_file_location("category_cards", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.pick


CARD_PICK = None

def photo_path(stem):
    p = os.path.join(ROOT, "img", "thumb", stem + ".jpg")
    return p if os.path.exists(p) else None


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
    added_date = 0
    taken = set()

    import importlib.util
    spec = importlib.util.spec_from_file_location("category_cards", os.path.join(HERE, "category-cards.py"))
    cc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cc)

    # strip every old thumbnail first, then decide the whole page in one pass
    s = re.sub(r'<img class="mthumb"[^>]*>', '', s)

    cards = list(CARD.finditer(s))
    titles = []
    for m in cards:
        t = re.search(r"<h3>(.*?)</h3>", m.group(2), re.S)
        titles.append(re.sub(r"<[^>]+>", "", t.group(1)).strip() if t else "")

    want, have = {}, {}
    for title in titles:
        key, files = cc.classify(title)
        if key is None:
            continue
        want[key] = want.get(key, 0) + 1
        have[key] = len(files)
    allowed = {k for k in want if have.get(k, 0) >= want[k] or want[k] > 4}

    out, last, added_img = [], 0, 0
    refreshed_date = 0
    for m, title in zip(cards, titles):
        open_tag, body, close_tag = m.group(1), m.group(2), m.group(3)
        href = HREF.search(body)
        if href and not href.group(1).startswith("http"):
            key, _ = cc.classify(title)
            src = None
            if key in allowed or any(k in title for k in cc.CARD_PHOTO):
                d = re.search(r"<p[^>]*>(.*?)</p>", body, re.S)
                desc = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", d.group(1))).strip() if d else ""
                stem = cc.pick(title, taken, desc)
                if stem:
                    cand = "img/card/%s.jpg" % stem
                    if os.path.exists(os.path.join(ROOT, cand)):
                        src = cand
                        taken.add(stem)
            if src:
                body = (f'<img class="mthumb" src="{src}" alt="" width="104" height="78" '
                        f'loading="lazy" decoding="async">') + body
                added_img += 1
            # The date belongs to the page, not to the card: read it every build and
            # rewrite the card whenever the page has moved on. Leaving an old date in
            # place made the card lie about how fresh the article is.
            d = date_of(os.path.join(ROOT, href.group(1).split("#")[0]))
            if d:
                span = f'<span class="mdate">آخر تحديث {d}</span>'
                if 'class="mdate"' not in body:
                    body = body + span
                    added_date += 1
                elif span not in body:
                    body = re.sub(r'<span class="mdate">.*?</span>', span, body, count=1)
                    refreshed_date += 1
        out.append(s[last:m.start()])
        out.append(open_tag + body + close_tag)
        last = m.end()
    out.append(s[last:])
    s2 = "".join(out)
    if s2 != s:
        open(home, "w", encoding="utf-8").write(s2)
    print(f"home-cards: thumbnails {added_img}, dates added {added_date}, dates refreshed {refreshed_date}, distinct photos {len(taken)}")


if __name__ == "__main__":
    main()
