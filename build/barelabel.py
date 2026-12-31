#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The store button is an anchor; its label is never text on its own.

Two pages carried «شوف المنتج على 2B» as plain text, repeated, and the count grew by one on every
build: a writer that removed a dead 2b link kept the anchor's inner text, and the last-pass writer
then put a fresh anchor beside the leftover text. Bare label text is nothing a reader can click.

    from barelabel import strip
"""
import re

# a text node that is only the button label, one or more copies of it
BARE = re.compile(r'(?<=>)(?:\s*شوف المنتج على [^<]{1,40})+(?=<)')
ANCHOR = re.compile(r'<a\b[^>]*>.*?</a>', re.S)


def strip(text):
    """Remove bare button-label text; anything inside an anchor is left alone."""
    held = []

    def hold(m):
        held.append(m.group(0))
        return '\x00%d\x00' % (len(held) - 1)

    out = ANCHOR.sub(hold, text)
    out = BARE.sub('', out)
    return re.sub(r'\x00(\d+)\x00', lambda m: held[int(m.group(1))], out)
