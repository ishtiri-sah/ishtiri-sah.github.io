# -*- coding: utf-8 -*-
"""The one owner of the site's empty-cell marker.

A comparison cell with nothing to show holds «—». The marker is a fact about the data, not
punctuation, so no text pass may rewrite it: on 23 Dec a dash-normalising pass turned every
«—» into «،» and refilled 127 cells across 40 pages on a single build, and turned the written
name of the marker («الشرطة (—)») into a comma too.

Every writer and every text pass imports EMPTY from here, and normalize() in
normalize-dashes.py leaves the protected spans alone.
"""
import re

EMPTY = '—'

# a cell whose whole content is the marker, and the written name of the marker in prose
PROTECTED = [
    re.compile(r'(?<=>)\s*' + EMPTY + r'\s*(?=</t[dh]>)'),
    re.compile(r'\(\s*' + EMPTY + r'\s*\)'),
]


def cell(value):
    """What a table cell shows for a value: the value, or the marker when there is none."""
    if value is None:
        return EMPTY
    value = str(value).strip()
    if not value or value in ('-', '،', '—', 'N/A'):
        return EMPTY
    return value
