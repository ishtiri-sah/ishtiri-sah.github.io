# -*- coding: utf-8 -*-
"""The buying-question cluster: every page in it links to all the others."""
REL = [("تحت 15 ألف جنيه", "under-15k.html"),
       ("من 20 لـ30 ألف", "20-30k.html"),
       ("موبايلات 5G", "5g.html"),
       ("الكاميرا والثبات", "camera.html"),
       ("شاشة 120 هرتز", "120hz.html"),
       ("دعم التحديثات", "updates.html"),
       ("أخف الموبايلات", "light.html")]

def related_for(me, extra=()):
    return list(extra) + [(t, u) for t, u in REL if u != me]

def strip(me, extra=()):
    return '<div class="pstrip">' + "".join(f'<a href="{u}">{t}</a>' for t, u in related_for(me, extra)) + "</div>"
