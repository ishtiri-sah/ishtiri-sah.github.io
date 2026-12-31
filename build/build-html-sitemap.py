#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build /sitemap.html: one human page that links every page on the site.

Search engines find pages through links as well as through the XML sitemaps, and a
single page that lists everything gives every URL one more internal link and gives a
reader a place to see the whole site. The page groups links the way the site is
organised and links the two XML files at the top.

Run from the repo root after the section builders and after add-hub-depth:
    python3 build/build-html-sitemap.py
"""
import glob
import html
import importlib.util
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

spec = importlib.util.spec_from_file_location("bp", os.path.join(HERE, "build-prices.py"))
bp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bp)

# main, 31 Dec: this page printed a count of its own, from a glob, so after a deletion it said
# 1586 while the hero said 1584 and the sitemap promised 1577. The site's page set is defined
# once, in build/pages.py; this page reads it like the hero does.
pspec = importlib.util.spec_from_file_location("pages", os.path.join(HERE, "pages.py"))
pages_mod = importlib.util.module_from_spec(pspec)
pspec.loader.exec_module(pages_mod)

SECTIONS = [
    ("prices/appliances/", "أجهزة كبيرة"),
    ("prices/appliances/heaters/", "سخانات المياه"),
    ("prices/storage/", "تخزين وفلاشات"),
    ("prices/mobiles/", "موبايلات"),
    ("prices/models/", "موديلات الموبايل"),
    ("prices/laptops/", "لابتوبات"),
    ("prices/audio/", "سماعات وسبيكرات"),
    ("prices/air-conditioners/", "تكييفات"),
    ("prices/kitchen/", "بوتاجازات"),
    ("prices/watches/", "ساعات ذكية"),
    ("prices/furniture/", "أثاث"),
    ("prices/office-furniture/", "كراسي ومكتب"),
    ("prices/storage-units/", "تخزين وتنظيم"),
    ("prices/lighting-decor/", "ديكور وإضاءة"),
    ("prices/home-supplies/", "مستلزمات منزل"),
    ("prices/food-processors/", "محضرات الطعام"),
    ("prices/pet-supplies/", "مستلزمات الحيوانات الأليفة"),
    ("prices/tools-equipment/", "أدوات ومعدات"),
    ("prices/school-supplies/", "مستلزمات مدرسية"),
    ("prices/office-supplies/", "أدوات مكتبية"),
    ("prices/car-supplies/", "مستلزمات سيارات"),
]


def page_label(rel):
    """Title of a page, from its own <title>, minus the site suffix."""
    s = open(os.path.join(ROOT, rel), encoding="utf-8", errors="ignore").read()
    t = re.findall(r"<title>([^<]+)</title>", s)
    if not t:
        return rel
    return re.sub(r"\s*\|\s*اشتري ص?ح\s*$", "", t[0]).strip()


def main():
    all_html = [os.path.relpath(p, ROOT).replace(os.sep, "/") for p in pages_mod.page_list()]
    all_html = [p for p in all_html if p != "sitemap.html"]
    price_pages = [p for p in all_html if p.startswith("prices/")]

    groups = []
    root_pages = sorted(p for p in all_html if not p.startswith("prices/"))
    if root_pages:
        groups.append(("الأدلة والصفحات الأساسية", root_pages))
    grouped = set()
    for prefix, label in SECTIONS:
        pages = sorted(p for p in price_pages if p.startswith(prefix))
        if pages:
            groups.append((label, pages))
            grouped.update(pages)
    rest = sorted(p for p in price_pages if p not in grouped)
    if rest:
        groups.append(("صفحات الأسعار التانية", rest))

    depth = 0
    h = [bp.head("خريطة الموقع | اشتري صح",
                 "كل صفحات اشتري صح في مكان واحد: الأقسام، صفحات الأسعار، والأدلة.",
                 "/sitemap.html", depth,
                 extra_ld=bp.ld_breadcrumb([("الرئيسية", "/"), ("خريطة الموقع", "/sitemap.html")])),
         bp.header(depth, "خريطة الموقع"),
         '<div class="wrap"><div class="simple">',
         '<span class="meta"><a href="index.html">الرئيسية</a> / خريطة الموقع</span>',
         "<h1>خريطة الموقع</h1>",
         f"<p>كل صفحات الموقع ({pages_mod.page_count()} صفحة) في قايمة واحدة. فيه كمان ملفات الخريطة "
         'اللي بتقراها محركات البحث: <a href="sitemap.xml">sitemap.xml</a> و'
         '<a href="sitemap-main.xml">sitemap-main.xml</a>.</p>']
    for label, pages in groups:
        h.append(f'<div class="sec-h"><h2>{label}</h2></div>')
        links = "".join(
            f'<a href="{p if not p.endswith("/index.html") else p[:-len("index.html")]}">'
            f'{bp.iso_models(html.escape(page_label(p)))}</a>' for p in pages)
        h.append(f'<div class="pstrip">{links}</div>')
    h.append('<div class="pstrip"><a href="prices/">كل الأسعار</a><a href="about.html">عن الموقع</a>'
             '<a href="sitemap.xml">sitemap.xml</a></div>')
    h.append("</div></div>")
    h.append(bp.footer(depth))
    h.append('<script>(function(){var t=document.getElementById("navtoggle");if(!t)return;document.addEventListener("click",function(e){if(!t.checked)return;if(!e.target.closest(".bar")){t.checked=false;}},true);window.addEventListener("pageshow",function(){t.checked=false;});})();</script>')
    h.append("</body></html>")
    out = bp.iso_html("\n".join(h))
    path = os.path.join(ROOT, "sitemap.html")
    old = open(path, encoding="utf-8").read() if os.path.exists(path) else ""
    if old != out:
        open(path, "w", encoding="utf-8").write(out)
        print("sitemap.html written:", len(all_html), "pages in", len(groups), "groups")
    else:
        print("sitemap.html unchanged")


if __name__ == "__main__":
    main()
