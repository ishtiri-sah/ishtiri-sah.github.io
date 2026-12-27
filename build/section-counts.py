#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""How many pages a section really has, from the one list that decides it.

The section cards on /prices/ carry a count typed next to the card: «181 صفحة سعر» for chargers,
«5 صفحة سعر» for microwaves. Nobody moves that number when the section grows, so on 27 Dec the
microwave card said 5 for a section of 7, chargers said 181 while the sitemap lists 177, and baby
said 183 against 182 (main).

The section's page list is the sitemap's page list. build-sitemaps.collect() already applies the
rules that decide whether a page belongs to the site's own list (noindex, a redirect, a canonical
that points somewhere else), which is why the four charger pages that canonically point at their
accessories original are not counted: globbing the folder counted them.

    import via importlib (the two scripts next to this one do) and call counts()
"""
import importlib.util
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _sitemaps():
    path = os.path.join(ROOT, 'build', 'build-sitemaps.py')
    spec = importlib.util.spec_from_file_location('build_sitemaps', path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def section_of(rel):
    """'prices/microwaves/toshiba/x.html' -> 'prices/microwaves'."""
    parts = rel.split('/')
    if len(parts) >= 3 and parts[0] == 'prices':
        return '/'.join(parts[:2])
    return None


def counts():
    """{section dir: number of product pages the site lists under it}."""
    front, rest = _sitemaps().collect()
    out = {}
    for rel in list(front) + list(rest):
        if not rel.endswith('.html') or rel.endswith('/index.html'):
            continue
        sec = section_of(rel)
        if sec:
            out[sec] = out.get(sec, 0) + 1
    return out
