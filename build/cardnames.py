#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The products a comparison page shows, and the ones its structured data claims.

One definition, used by the pass that rewrites an ItemList from the cards, the pass that takes a
foreign product out of the FAQ, and the gate that fails the page. Main, 23 Dec: a name in the
ItemList or the FAQ that is not a card on the page fails the page.
"""
import html
import json
import re

CARD = re.compile(r'<section class="model">.*?</section>', re.S)
H3 = re.compile(r'<h3>(.*?)</h3>', re.S)
LD = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)
TAG = re.compile(r'<[^>]+>')
# a model code, not a standard: letters and digits together
TOK = re.compile(r'\b[A-Z]{1,4}[- ]?\d{2,4}[A-Za-z0-9-]*\b')
NOISE = {'4K', '8K', 'FHD', 'UHD', 'LED', 'QLED', 'OLED', 'HDMI', 'USB', 'HDR10', 'WPA2',
         'USB4', 'FAT32', 'AX1500', 'AC1300', 'DDR4', 'DDR5', 'R32', 'R410A', 'QC3', 'QC4'}


def flat(fragment):
    return re.sub(r'\s+', ' ', html.unescape(TAG.sub(' ', fragment))).strip()


def cards(h):
    """The product names on the page, in the order the page shows them."""
    out = []
    for m in CARD.finditer(h):
        h3 = H3.search(m.group(0))
        if h3:
            out.append(flat(h3.group(1)))
    return out


def blocks(h):
    for m in LD.finditer(h):
        try:
            yield json.loads(m.group(1))
        except ValueError:
            continue


def item_names(h):
    out = []
    for obj in blocks(h):
        if isinstance(obj, dict) and obj.get('@type') == 'ItemList':
            for el in obj.get('itemListElement', []):
                item = el.get('item') or {}
                out.append(flat(item.get('name') or ''))
    return out


def faq_entries(h):
    """[(question, answer)] from every FAQPage block on the page."""
    out = []
    for obj in blocks(h):
        if isinstance(obj, dict) and obj.get('@type') == 'FAQPage':
            for q in obj.get('mainEntity', []):
                out.append((q.get('name') or '',
                            (q.get('acceptedAnswer') or {}).get('text') or ''))
    return out


def belongs(token, cardtext):
    """Is this token one of the page's products?

    «A 2025» is a product name split by a space, and the card writes it «A 55 2025», so a token
    counts when it appears whole or when each of its words does.
    """
    if token in cardtext:
        return True
    parts = token.split()
    return len(parts) > 1 and all(p in cardtext for p in parts)


def foreign_tokens(text, cardtext):
    """Model codes in this text that belong to no card on the page."""
    out = []
    for m in TOK.finditer(text):
        tok = m.group(0)
        if tok.upper() in NOISE or belongs(tok, cardtext):
            continue
        out.append(tok)
    return out
