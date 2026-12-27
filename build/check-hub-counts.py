#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The gate: a section card may not quote a page count its section does not have.

main, 27 Dec: the microwave card on /prices/ said 5 pages for a section of 7, chargers said 181
against 177, baby 183 against 182. A number typed next to a card is not a count of anything.

The count is computed by build/section-counts.py from the sitemap's own page list, and
sync-hub-counts.py writes it. This fails when the two disagree, so a section that grows without
its card is a build fault, not something a reader finds.

    python3 build/check-hub-counts.py
"""
import importlib.util
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)


def _mod(name, path):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    counts = _mod('section_counts', 'build/section-counts.py').counts()
    sync = _mod('sync_hub_counts', 'build/sync-hub-counts.py')
    stats, faults = {}, []
    for hub in sync.hub_pages():
        try:
            text = open(hub, encoding='utf-8').read()
        except OSError:
            continue
        log = []
        out = sync.sync(text, hub, counts, log, stats)
        faults.extend(log)
        if out != text:
            faults.append('%s: card text still differs from the section after the sync' % hub)
    checked = stats.get('compared', 0)
    print('hub section counts: %d card(s) checked · %d fault(s)' % (checked, len(faults)))
    # a gate that compared nothing proves nothing: a card whose count regex stopped matching
    # would leave this green forever
    if checked == 0:
        faults.append('no section card was compared — the card markup or the count phrase moved')
    for f in faults[:20]:
        print('  ' + f)
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
