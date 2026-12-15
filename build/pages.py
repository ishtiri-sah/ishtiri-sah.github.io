#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The site's page set, defined once.

Every number the site prints about itself (the hero's page count, the validator's "pages
checked") comes from here, so the hero can never disagree with the build. The set is the
sitemap's: real pages only, no 404 and no redirect stubs.
"""
import importlib.util
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _sitemaps():
    spec = importlib.util.spec_from_file_location(
        'build_sitemaps', os.path.join(ROOT, 'build', 'build-sitemaps.py'))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def page_list():
    front, rest = _sitemaps().collect()
    return [os.path.join(ROOT, p) for p in front + rest]


def page_count():
    return len(page_list())


def section_pages():
    """Every price section hub: prices/<section>/index.html and prices/<group>/<section>/index.html."""
    out = []
    for p in page_list():
        rel = os.path.relpath(p, ROOT).replace(os.sep, '/')
        if rel.startswith('prices/') and rel.endswith('/index.html') and rel != 'prices/index.html':
            out.append(rel)
    return out


def section_count():
    return len(section_pages())
