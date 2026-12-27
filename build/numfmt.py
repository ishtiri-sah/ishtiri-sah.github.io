#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""One definition of what a number looks like, for every writer and every matcher.

Two implementations of one fact always disagree (the rule that gave us one read-date
function and one availability function). A number is the same fact: a note written in
Arabic-Indic digits (٨١٬٩٩٩) met a matcher that assumed Latin digits, and the page came
out as «٢٬2,249 جنيه» — half a number in each system, on 46 pages.

    normalize_number(text)  every figure in the text in one system: Latin digits, ',' for
                            thousands, '.' for decimals. Prose is untouched.
    format_number(n)        how this site prints a price: 2,249
    parse_number(text)      the first figure in the text as an int, or None
"""
import re

AR_DIGITS = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
AR_SEPARATORS = {
    '\u066c': ',',   # ٬ Arabic thousands separator
    '\u060c': ',',   # ، Arabic comma (used as a thousands separator in some notes)
    '\u066b': '.',   # ٫ Arabic decimal separator
}


def normalize_number(text):
    """Every figure in text in one system. Latin digits, ',' thousands, '.' decimals."""
    if not text:
        return text
    out = text.translate(AR_DIGITS)
    for src, dst in AR_SEPARATORS.items():
        out = out.replace(src, dst)
    return out


def format_number(value):
    """How this site prints a price: 2,249 (never ٢٬٢٤٩, never 2,249.0)."""
    if isinstance(value, str):
        value = parse_number(value)
    return '{:,}'.format(int(round(float(value))))


def parse_number(text):
    """The first figure in text as an int, or None. Handles both digit systems."""
    if text is None:
        return None
    m = re.search(r'[\d,]+\.?\d*', normalize_number(str(text)))
    if not m:
        return None
    try:
        return int(round(float(m.group(0).replace(',', ''))))
    except ValueError:
        return None
