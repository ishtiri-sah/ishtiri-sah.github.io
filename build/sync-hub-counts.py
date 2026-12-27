#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Make every section card quote the number of pages its section actually holds.

The count on a card was typed next to it and never moved. On 27 Dec the microwave card said
«5 صفحة سعر» for a section of 7, chargers said 181 against 177, baby 183 against 182 (main).

The count comes from build/section-counts.py, which asks the sitemap's own page list — the same
list that decides what the site offers to Google. The gate next to this writer
(check-hub-counts.py) fails the build when a card and its section disagree, so a section that
grows without its card is caught in the build, not on the live page.

    python3 build/sync-hub-counts.py --apply
"""
import glob
import importlib.util
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

CARD = re.compile(r'<article class="card">.*?</article>', re.S)
HREF = re.compile(r'<h3><a href="([^"]+)"')
# «181 صفحة سعر · بتتراجع كل شهر» — the number is the only part this writer owns
TIER = re.compile(r'(<div class="tier">\s*)([0-9٠-٩]+)(\s+صفحة)')


def _mod(name, path):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def hub_pages():
    pages = ['prices/index.html']
    for p in sorted(glob.glob('prices/**/index.html', recursive=True)):
        if p not in pages:
            pages.append(p)
    return pages


def section_target(hub, href):
    """The section directory a card points at, or None when it points at a page."""
    if not href.endswith('/'):
        return None
    target = os.path.normpath(os.path.join(os.path.dirname(hub), href.rstrip('/')))
    return target.replace(os.sep, '/') if target.startswith('prices/') else None


def sync(text, hub, counts, log, stats=None):
    def one(m):
        card = m.group(0)
        h = HREF.search(card)
        if not h:
            return card
        sec = section_target(hub, h.group(1))
        if not sec or sec not in counts:
            return card
        want = str(counts[sec])
        if TIER.search(card):
            if stats is not None:
                stats['compared'] = stats.get('compared', 0) + 1

        def num(t):
            if t.group(2) == want:
                return t.group(0)
            log.append('%s: %s %s -> %s' % (hub, sec, t.group(2), want))
            return t.group(1) + want + t.group(3)

        return TIER.sub(num, card)
    return CARD.sub(one, text)


def main():
    apply = '--apply' in sys.argv
    counts = _mod('section_counts', 'build/section-counts.py').counts()
    changed = 0
    for hub in hub_pages():
        try:
            text = open(hub, encoding='utf-8').read()
        except OSError:
            continue
        log = []
        out = sync(text, hub, counts, log)
        for line in log:
            print('  ' + line)
        if out != text:
            changed += 1
            if apply:
                open(hub, 'w', encoding='utf-8').write(out)
    print('hub section counts: %d card(s) %s' % (changed, 'rewritten' if apply else 'to rewrite'))


if __name__ == '__main__':
    main()
