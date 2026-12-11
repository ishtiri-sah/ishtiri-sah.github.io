# -*- coding: utf-8 -*-
"""Re-render every generated page from its content module through gen.page().

Build files are the single source: content_*.py (+ content_seo.py) -> HTML.
No wiring here (hub cards, homepage cards, search index, sitemap): those are
one-time wiring steps and are already in place.
"""
import glob, importlib, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen import page

import os as _os; ROOT = _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))

seen = {}
for f in sorted(glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'content_*.py'))):
    mod = importlib.import_module(os.path.basename(f)[:-3])
    for name, val in vars(mod).items():
        if not (isinstance(val, dict) and 'slug' in val and 'ogkey' in val):
            continue
        fn = getattr(mod, name.lower() + '_body', None)
        if not callable(fn):
            continue
        if val['slug'] in seen:
            continue
        seen[val['slug']] = name
        html = page(val, fn())
        open(os.path.join(ROOT, val['slug']), 'w', encoding='utf-8').write(html)
print('rendered', len(seen), 'pages')
