#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Put a real product photo at the top of a card on the listing pages, only where the
photo really is the thing the article is about.

Why: the user opened the kitchen page on his phone and every card showed the same gas
cooker, including the microwave, toaster, dishwasher, washing-machine and TV guides.
A card is worse than text-only when its picture is the wrong product.

The rule here:
  - a card gets a photo only from the product class its own title names
    (a "مكنسة روبوت" card never borrows a "منقي هواء" photo, a "فرن بلت إن" card never
    borrows a freestanding cooker),
  - inside that class the photo of the maker the title names is used when we hold one,
  - no class match, or no photo left in that class: the card stays text only,
  - never the same photo twice on one page,
  - idempotent: card images are stripped and rebuilt on every run.

Run from the repo root:  python3 build/make-card-thumbs.py && python3 build/category-cards.py
"""
import glob
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.environ.get("SITE_ROOT") or os.path.dirname(HERE)

PAGES = ["cat-kitchen.html", "cat-home.html", "cat-audio.html", "cat-computer.html",
         "cat-watches.html", "cat-storage.html", "cat-care.html", "cat-accessories.html",
         "phones.html", "comps.html"]

AUDIO_BUDS = ["audio-anker-liberty-4-pro", "audio-anker-r50i-nc", "audio-anker-r50i-vi",
              "audio-huawei-freebuds-6i-raneen", "audio-huawei-freebuds-7i",
              "audio-redmi-buds-5-pro-raneen"]
STORAGE_SSD = ["storage-ssd-crucial-x9-1tb", "storage-ssd-kingston-xs1000-1tb",
               "storage-hdd-transcend-storejet-1tb"]

# title keyword -> the exact photos that are that product. First match wins, so the
# narrower classes come first.
CLASSES = [
    (["جراب", "حماية شاشة"], ["mobiles-phone-case-%d" % i for i in (1, 2, 3, 4, 5)]),
    (["باور بانك"], ["mobiles-powerbank-%d" % i for i in (1, 2, 3, 4, 5)]),
    (["فرن بلت إن", "فرن بلت"], ["kitchen-built-in-oven-%d" % i for i in (1, 2, 3, 4, 5)]),
    (["شاشة كمبيوتر", "شاشة 24", "مونيتور"], ["laptops-monitor-%d" % i for i in range(1, 8)]),
    (["إضاءة مكتب", "لمبة", "لمبات"], ["home-desk-lamp-1"]),
    (["كيبورد", "كيبوردات"], ["laptops-keyboard-1"]),
    (["ماوس", "ماوسات", "ماوس جيمنج"], ["laptops-mouse-1"]),
    (["مكواة شعر"], ["care-hair-straightener-%d" % i for i in (1, 2, 3)]),
    (["إزالة الشعر بالضوء", "IPL", "لوميا"], ["care-ipl-1"]),
    (["دفاية", "دفايات", "رادياتير", "زيت"], ["heaters-radiator-%d" % i for i in (1, 2, 3, 4)]),
    (["كاميرا مراقبة"], ["home-security-camera-%d" % i for i in (1, 2)]),
    (["محول USB-C", "USB-C"], ["laptops-usb-c-hub-1"]),
    (["راوتر", "مقوي واي فاي", "mesh"], ["laptops-router-%d" % i for i in range(1, 9)]),
    # narrow products first: "غسالة أطباق" must not fall into "غسالة"
    (["غسالة أطباق", "غسالات أطباق", "أطباق"],
     ["kitchen-dishwasher-%d" % i for i in (1, 2, 3, 4, 5)]),
    (["غسالة"], ["home-washer-%d" % i for i in (1, 2, 3, 4, 5)]),
    (["ديب فريزر", "فريزر"], ["home-chest-freezer-%d" % i for i in (1, 2, 3, 4)]),
    (["ثلاجة", "تلاجة"], ["home-fridge-%d" % i for i in (1, 2, 3, 4)]),
    (["تلفزيون", "شاشة"], ["home-tv-%d" % i for i in range(1, 10)]),
    (["ميكروويف", "ميكرويف"], ["kitchen-microwave-%d" % i for i in (1, 2, 3, 4)]),
    (["توستر"], ["kitchen-toaster-1"]),
    (["غلاية", "كاتيل", "غلايات"], ["kitchen-kettle-%d" % i for i in (1, 2, 3, 4)]),
    (["قلاية", "قلايات", "إير فراير", "اير فراير"],
     ["kitchen-airfryer-%d" % i for i in (1, 2, 3, 4)]),
    (["ماكينة قهوة", "مكينة قهوة", "قهوة"], ["kitchen-coffee-machine-1", "kitchen-coffee-machine-2"]),
    (["محضر طعام", "محضرات طعام"], ["kitchen-food-processor-1", "kitchen-food-processor-2"]),
    (["عجان", "عجانات"], ["kitchen-stand-mixer-1", "kitchen-stand-mixer-2"]),
    (["هاند ميكسر", "ميكسر", "مضرب"], ["kitchen-hand-mixer-1"]),
    (["هاند بلندر", "خلاط", "بلندر"],
     ["kitchen-hand-blender-1", "kitchen-hand-blender-2", "kitchen-hand-blender-3",
      "kitchen-blender-1", "kitchen-blender-2"]),
    (["حلة", "حلل", "أواني", "طقم"], ["kitchen-cookware-%d" % i for i in (1, 2, 3, 4)]),
    (["شفاط"], ["kitchen-hood-%d" % i for i in (1, 2, 3, 4)]),
    (["مكنسة روبوت", "روبوت"], ["home-robot-vacuum-1", "home-robot-vacuum-2", "home-robot-vacuum-3"]),
    (["مكنسة"], ["home-bosch-vacuum-6", "home-hyundai-vacuum"]),
    (["منقي هواء", "فلتر هواء"], ["home-air-purifier-1"]),
    (["فلتر مياه", "فلاتر مياه"], ["home-water-filter-%d" % i for i in (1, 2, 3, 4)]),
    (["كولر", "مبرد مياه"], ["home-koldair-dispenser"]),
    (["مروحة", "مراوح"], ["home-ultra-ceiling-fan"]),
    (["مجفف شعر", "سيشوار", "مجففات شعر"], ["care-hair-dryer-1", "care-hair-dryer-2"]),
    (["بطانية", "تدفئة"], ["home-blanket-1", "home-blanket-2", "home-blanket-3"]),
    (["إبيلاتور"], ["care-epilator-1", "care-epilator-2"]),
    (["مكواة بخار", "مكاوي"], ["home-ultra-steam-iron", "home-steam-iron-2", "home-steam-iron-3"]),
    (["مكواة"], ["home-ultra-steam-iron"]),
    (["سخان غاز", "سخانات غاز"], ["heaters-ariston-speed-evo-10-ng", "heaters-zanussi-zyg10113wl"]),
    (["بوتاجاز", "بوتجاز"], ["kitchen-ariston-90-5b", "kitchen-beko-90-5b-digital",
                             "kitchen-fresh-jampo-5b-90cm-raneen", "kitchen-toshiba-60-4b",
                             "kitchen-toshiba-90-5b", "kitchen-zanussi-90-airfry"]),
    (["تكييف"], ["ac-haier-12-inverter", "ac-hisense-12-cooling-only", "ac-hisense-12-heat-cool",
                 "ac-lg-dualcool-18", "ac-lg-s4nw36r43ea-5hp-raneen", "ac-midea-mission-30",
                 "ac-sharp-ay-xp24uhe-3hp-raneen"]),

    (["سخان مياه فوري", "سخان فوري", "سخانات مياه فورية"],
     ["heaters-fresh-instant-9kw", "heaters-fresh-instant-11kw"]),
    (["سخان"], ["heaters-ariston-rubis50veg", "heaters-olympic-hero-plus-50l",
                "heaters-unionaire-iheat-ewh50c100vpr3", "heaters-zanussi-zyg10113wl",
                "heaters-ariston-speed-evo-10-ng", "heaters-fresh-instant-11kw",
                "heaters-fresh-instant-9kw"]),
    (["لابتوب", "لاب توب"], ["laptops-asus-vivobook-x1504ma", "laptops-lenovo-ideapad-slim-3",
                             "laptops-dell-latitude-5450", "laptops-hp-15-fd1062ne",
                             "laptops-hp-15fd2023", "laptops-hp-omnibook-5-flip-14-raneen",
                             "laptops-lenovo-loq-15iax9e-raneen"]),
    (["كاميرا ويب", "ويب كام"], ["laptops-webcam-1", "laptops-webcam-2"]),
    (["تابلت", "تابليت"], ["mobiles-tablet-1", "mobiles-tablet-2", "mobiles-tablet-3"]),
    (["سبيكر", "ساوندبار", "سماعة بلوتوث"], ["audio-bluetooth-speaker-%d" % i for i in (1, 2, 3)]),
    (["هيدست"], ["audio-headset-1", "audio-headset-2", "audio-headset-3"]),
    (["سماعة", "سماعات", "إيربودز", "ايربودز", "buds"], AUDIO_BUDS),
    (["ساعة", "ساعات", "سوار"], ["watches-amazfit-active-max", "watches-apple-watch-s11",
                                 "watches-huawei-gt5-41", "watches-itel-isw-o20b",
                                 "watches-redmi-watch-6"]),
    (["فلاشة", "فلاشات"], ["storage-usb-kingston-dtxs-128gb"]),
    (["كارت ذاكرة", "microsd", "ميموري", "ذاكرة"], ["storage-microsd-sandisk-ultra-32gb"]),
    (["ssd", "هارد"], STORAGE_SSD),
    (["سرير", "مرتبة"], ["furniture-serir-king-musky-120"]),
    (["كنبة"], ["furniture-kneba-maqadin-zan-200"]),
    (["دولاب"], ["furniture-dolab-shib-board-176"]),
    (["ترابيزة", "سفرة"], ["furniture-tarabeeza-sufra-4-karasi"]),
    (["شاحن", "شواحن"], ["mobiles-charger-%d" % i for i in (1, 2, 3, 4, 5)]),
    (["معقم", "رضّاعات"], ["care-sterilizer-1"]),
    (["بيبي مونيتور", "مراقبة الطفل"], ["home-baby-monitor-1", "home-baby-monitor-2"]),
    (["تشذيب"], ["care-trimmer-1"]),
    (["حلاقة"], ["care-shaver-1", "care-shaver-2"]),
    (["طابعة"], ["laptops-printer-1", "laptops-printer-2"]),
    (["مروحة استاند", "مراوح استاند", "مروحة حائط"], ["home-stand-fan-1"]),
    (["فرشاة أسنان"], ["care-toothbrush-1"]),
    (["كابل", "يو بي إس", "أنفرتر", "UPS"], []),
    (["موبايل", "موبايلات", "هاتف", "جالاكسي", "ريلمي", "ريدمي", "آيفون", "ايفون", "شاومي",
      "أوبو", "اوبو", "إنفينكس", "هونر", "سامسونج", "تكنو", "كامون", "ريلمي",
      "a07", "a17", "a26", "a36", "a37", "a56", "a57", "a16", "a18", "a08", "s24", "s25",
      "s26", "z fold", "c61", "c75", "note 14", "note 60", "note 15", "reno"],
     ["mobiles-realme-16-5g-8-256", "mobiles-realme-16-pro-12-256", "mobiles-redmi-a7-3-64",
      "mobiles-redmi-note-15-pro-plus-5g-12-256", "mobiles-vivo-y05e-4-64",
      "mobiles-phone-1", "mobiles-phone-2", "mobiles-phone-3", "mobiles-phone-4",
      "mobiles-phone-5", "mobiles-phone-6", "mobiles-phone-7", "mobiles-phone-8",
      "mobiles-phone-9", "mobiles-phone-10", "mobiles-phone-11", "mobiles-phone-12",
      "mobiles-phone-13", "mobiles-phone-14", "mobiles-phone-15"]),
]

# maker as written in the file name -> how the article writes it
MAKERS = {
    "sharp": ["شارب"], "lg": ["إل جي", "ال جي", " lg"], "haier": ["هاير"],
    "hisense": ["هايسنس"], "midea": ["ميديا"], "tornado": ["تورنيدو"],
    "fresh": ["فريش"], "ariston": ["أريستون", "اريستون"], "zanussi": ["زانوسي"],
    "olympic": ["أوليمبيك", "اوليمبيك"], "unionaire": ["يونيون"], "bosch": ["بوش"],
    "hyundai": ["هيونداي", "هيونداى"], "koldair": ["كولدير"], "ultra": ["ألترا", "الترا"],
    "toshiba": ["توشيبا"], "beko": ["بيكو"], "asus": ["أسوس", "اسوس"], "dell": ["ديل"],
    "hp": ["إتش بي", "اتش بي", " hp"], "lenovo": ["لينوفو"], "anker": ["أنكر", "انكر"],
    "huawei": ["هواوي"], "redmi": ["ريد"], "realme": ["ريلمي"], "vivo": ["فيفو"],
    "xiaomi": ["شاومي"], "apple": ["أبل", "ابل", "آبل"], "amazfit": ["أمازفيت", "امازفيت"],
    "itel": ["إيتل", "ايتل"], "transcend": ["ترانسند"], "sandisk": ["سانديسك"],
    "crucial": ["كروشال"], "kingston": ["كينجستون"],
}


NEEDS_BOUNDARY = {"ديل", "سوني"}

MAKERS_EXTRA = {
    "samsung": ["سامسونج", "جالاكسي", "جالكسي"], "apple": ["آيفون", "أيفون", "ايفون", "ايباد"],
    "sony": ["سوني"], "tcl": ["تي سي إل"], "philips": ["فيليبس", "فيليب"],
    "braun": ["براون"], "kenwood": ["كينوود"], "tefal": ["تيفال"],
    "delonghi": ["ديلونجي", "ديلونجى"], "infinix": ["إنفينيكس", "انفينيكس"],
    "oppo": ["أوبو", "اوبو"], "tecno": ["تكنو"], "honor": ["هونر"], "nokia": ["نوكيا"],
    "acer": ["إيسر", "ايسر"], "microsoft": ["مايكروسوفت"], "imou": ["آيمو", "ايمو"],
    "hikvision": ["هيكفيجن"], "tplink": ["تابو", "تي بي لينك"], "mienta": ["مينتا"],
    "beurer": ["بيورر", "بيورر"], "jbl": ["جي بي إل"], "canon": ["كانون"],
    "candy": ["كاندي"], "whitewhale": ["وايت ويل"], "indesit": ["إنديسيت"],
}
MAKERS = {**MAKERS, **{k: list(dict.fromkeys(MAKERS.get(k, []) + v)) for k, v in MAKERS_EXTRA.items()}}


def titles_of(article):
    out = []
    for m in re.finditer(r"<h3[^>]*>(.*?)</h3>", article, re.S):
        out.append(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", m.group(1))).strip())
    return out


def classify(title):
    """(class key, the photos that are that class) for a card title, or (None, [])."""
    t = title.lower()
    for key, (words, files) in enumerate(CLASSES):
        for w in words:
            if w in t:
                return key, files
    return None, []


# What each photo actually shows, read off the product itself (build/photo-identity.json,
# built from the maker in the file name plus the maker written on the product in the
# picture). A card that names a maker may only use a photo whose own maker matches: an
# iPhone on a Samsung card is worse than a card with no picture at all.
_IDENTITY_PATH = os.path.join(HERE, "photo-identity.json")
try:
    PHOTO_IDENTITY = json.load(open(_IDENTITY_PATH, encoding="utf-8"))
except Exception:
    PHOTO_IDENTITY = {}

# latin spellings that count as naming a maker in a title
LATIN_MAKERS = {
    "samsung": ["samsung", "galaxy"], "apple": ["apple", "iphone", "ipad"],
    "lg": ["lg"], "toshiba": ["toshiba"], "fresh": ["fresh"], "tornado": ["tornado"],
    "ariston": ["ariston"], "zanussi": ["zanussi"], "beko": ["beko"], "bosch": ["bosch"],
    "philips": ["philips"], "braun": ["braun"], "kenwood": ["kenwood"], "tefal": ["tefal"],
    "xiaomi": ["xiaomi", "redmi"], "redmi": ["redmi"], "realme": ["realme"],
    "lenovo": ["lenovo", "ideapad"], "asus": ["asus", "vivobook"], "hp": ["hp"],
    "dell": ["dell"], "anker": ["anker"], "huawei": ["huawei"], "honor": ["honor"],
    "infinix": ["infinix"], "oppo": ["oppo"], "vivo": ["vivo"], "tecno": ["tecno"],
    "hisense": ["hisense"], "haier": ["haier"], "midea": ["midea"], "sharp": ["sharp"],
    "olympic": ["olympic"], "unionaire": ["unionaire"], "hyundai": ["hyundai"],
    "tcl": ["tcl"], "sony": ["sony"], "jbl": ["jbl"], "delonghi": ["delonghi"],
    "sandisk": ["sandisk"], "kingston": ["kingston"], "crucial": ["crucial"],
    "transcend": ["transcend"], "amazfit": ["amazfit"], "itel": ["itel"], "vgr": ["vgr"],
    "ultra": ["ultra"], "philips": ["philips", "lumea"], "delonghi": ["delonghi", "dedica"],
    "tplink": ["tapo", "tapо"], "lg": ["lg", "vivace"], "samsung": ["samsung", "galaxy", "a07", "a17", "a26", "a37", "a57", "s25", "s26", "z fold"],
    "xiaomi": ["xiaomi", "redmi", "poco"], "fresh": ["fresh", "jampo"], "ariston": ["ariston", "speed evo"],
}


def makers_in_title(title):
    """The makers a card title names, as canonical keys."""
    t = title.lower()
    out = set()
    for maker, aliases in MAKERS.items():
        for a in aliases:
            a = a.strip()
            # two short aliases also sit inside ordinary Arabic words ("ديل" in "موديلات",
            # "سوني" in "سونيكير"), so those two need a real word boundary; the rest match
            # as substrings because Arabic glues the conjunction onto the word ("وفريش")
            if a in NEEDS_BOUNDARY:
                if re.search(r"(?<![\u0621-\u064A])" + re.escape(a) + r"(?![\u0621-\u064A])", t):
                    out.add(maker)
            elif a in t:
                out.add(maker)
    for maker, words in LATIN_MAKERS.items():
        for w in words:
            if re.search(r"(?<![a-z])" + re.escape(w) + r"(?![a-z])", t):
                out.add(maker)
    return out


# cards whose subject is a class of machine the pool has no true photo of: a semi-automatic
# espresso machine is not an automatic bean-to-cup machine, so these stay text only
NO_PHOTO_TITLES = ["ماكينة قهوة أوتوماتيك"]


def note_num(text):
    m = re.search(r"note\s*-?\s*(\d{1,2})", text.lower())
    return m.group(1) if m else None


# photo chosen by hand for a specific card, after checking the maker's own page: the card
# title names this exact model, so the photo is that model and nothing else
CARD_PHOTO = {
    "سامسونج A17 ولا A17 5G": "home-galaxy-a17-5g",
    "سامسونج A17 5G وA36 5G": "home-galaxy-a17-5g",
    "سامسونج فئة A: A17": "home-galaxy-a37-5g",
    "سامسونج بـ48 ألف": "home-galaxy-a57-5g",
    "موبايل سامسونج في حدود 15 ألف": "home-galaxy-a18",
    "تلات موبايلات: A26": "home-galaxy-a26-5g",
    "جالكسي S25 FE وأوبو رينو 16": "home-galaxy-s25-fe",
    "قلايات هوائية في مصر": "home-philips-airfryer-na332",
    "إزاي تختار قلاية": "home-philips-airfryer-na332",
    "جهاز إزالة الشعر بالضوء": "home-philips-lumea-9000",
    "فرشاة أسنان كهربائية": "home-philips-sonicare-5100",
    "ماكينة تشذيب لحية": "home-philips-trimmer-3000",
    "مجفف شعر فيليبس": "home-philips-hairdryer-3000",
    "مجففات شعر في مصر": "home-philips-hairdryer-3000",
    "أفضل سيشوار في مصر": "home-philips-hairdryer-3000",
    "معقم رضّاعات": "home-philips-avent-4in1",
    "غلاية كهربائية: ستانلس ولا زجاج": "home-fresh-kettle-glass",
    "غلايات كهربائية 1.7 لتر": "home-fresh-kettle-stainless",
    "غلاية كهربائية: تورنيدو TKS": "home-fresh-kettle-stainless",
    "خلاط ولا هاند بلندر: تورنيدو ولا فريش": "home-fresh-blender-turbo",
    "راوتر واي فاي للبيت": "home-tplink-archer-ax12",
    "إزاي تختار راوتر للبيت": "home-tplink-archer-ax12",
    "مقوي واي فاي ولا شبكة mesh": "home-tplink-archer-ax23",
    "إزاي تختار مقوي واي فاي": "home-tplink-archer-ax23",
    "ماوس جيمنج": "home-logitech-g502-hero",
    "إزاي تختار ماوس جيمنج": "home-logitech-g502-hero",
    "أفضل ماوس لاسلكي للشغل": "home-logitech-g502-hero",
    "غسالة أطباق 14 فرد": "home-bosch-dishwasher-sms6eci83t",
    "طابعة ليزر للبيت": "home-hp-laserjet-m141w",
}


def pick(title, taken, desc=""):
    for k, v in CARD_PHOTO.items():
        if k in title:
            if v in taken:
                return None
            return v if os.path.exists(os.path.join(ROOT, "img", "card", v + ".jpg")) else None
    text = title + " " + desc
    if any(k in text for k in NO_PHOTO_TITLES):
        return None
    key, files = classify(title)
    if key is None:
        return None
    free = [f for f in files if f not in taken
            and os.path.exists(os.path.join(ROOT, "img", "card", f + ".jpg"))]
    if not free:
        return None
    wanted = makers_in_title(text)
    tn = note_num(text)
    if wanted:
        for f in free:
            own = set(PHOTO_IDENTITY.get(f, []))
            if not (own & wanted):
                continue
            pn = note_num(f)
            if tn and pn and tn != pn:
                continue          # same brand, different model number
            return f
        return None          # names a maker we hold no photo of: stay text only
    for f in free:
        pn = note_num(f)
        if tn and pn and tn != pn:
            continue
        return f
    return None


def main():
    total = 0
    for page in PAGES:
        path = os.path.join(ROOT, page)
        if not os.path.exists(path):
            print("missing", page)
            continue
        html = open(path, encoding="utf-8").read()
        html = re.sub(r'<img class="ccard"[^>]*>', "", html)
        taken = set()
        placed = 0
        cards = list(re.finditer(r'<article class="card">.*?</article>', html, re.S))
        # first pass: how many cards want each class, and how many photos does it have
        want, have = {}, {}
        for m in cards:
            titles = titles_of(m.group(0))
            if len(titles) != 1:
                continue
            key, files = classify(titles[0])
            if key is None:
                continue
            want[key] = want.get(key, 0) + 1
            have[key] = len([f for f in files
                             if os.path.exists(os.path.join(ROOT, "img", "card", f + ".jpg"))])
        # In a small group (a comparison and its guide, say) either every card shows a
        # photo or none does: one card with a picture next to its twin without one reads
        # as broken. A big group (19 phone cards, 13 phone photos) can only be partial,
        # so there the photos are spread and the rest stay text.
        allowed = {k for k in want if have.get(k, 0) >= want[k] or want[k] > 4}
        out, last = [], 0
        for m in cards:
            art = m.group(0)
            titles = titles_of(art)
            key, _ = classify(titles[0]) if len(titles) == 1 else (None, [])
            d = re.search(r"<p[^>]*>(.*?)</p>", art, re.S)
            desc = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", d.group(1))).strip() if d else ""
            handpicked = any(k in titles[0] for k in CARD_PHOTO)
            stem = pick(titles[0], taken, desc) if (key in allowed or handpicked) else None
            if stem:
                taken.add(stem)
                placed += 1
                art = art.replace('<article class="card">',
                                  '<article class="card"><img class="ccard" src="img/card/%s.jpg" '
                                  'alt="" width="800" height="500" loading="lazy" decoding="async">' % stem, 1)
            out.append(html[last:m.start()])
            out.append(art)
            last = m.end()
        out.append(html[last:])
        open(path, "w", encoding="utf-8").write("".join(out))
        total += placed
        print("%-24s cards %3d  with photo %2d  text only %2d" % (page, len(cards), placed, len(cards) - placed))
    print("total photos placed", total)


if __name__ == "__main__":
    main()
