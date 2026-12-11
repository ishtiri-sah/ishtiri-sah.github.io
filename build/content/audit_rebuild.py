# -*- coding: utf-8 -*-
"""Full rebuild-parity audit: render every generated page and compare with the live file.

Classes:
  identical  - re-rendering reproduces the live file byte for byte (after newline/space normalisation)
  diff       - same page, but content differs (listed with the first differing snippet)
  source     - no module renders this page: it is a static HTML source file
  error      - the module raised
Also checks that every page's structured data belongs to that page (no template leakage).
"""
import glob, importlib, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen
import os as _os; ROOT = _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))


DATE_PATTERNS = [
    (r'\d{4}-\d{2}-\d{2}', '<DATE>'),
    (r'\d{1,2} (?:يناير|فبراير|مارس|أبريل|مايو|يونيو|يوليو|أغسطس|سبتمبر|أكتوبر|نوفمبر|ديسمبر) \d{4}', '<DATE>'),
]


def norm(s, dates=True):
    s = re.sub(r'>\s+<', '><', s)
    s = re.sub(r'\s+', ' ', s).strip()
    if dates:
        for pat, rep in DATE_PATTERNS:
            s = re.sub(pat, rep, s)
    return s


def schema_types(s):
    return [json.loads(m.group(1)).get('@type') for m in
            re.finditer(r'<script type="application/ld\+json">(.*?)</script>', s, re.S)]


def strip_ld(s):
    return re.sub(r'<script type="application/ld\+json">.*?</script>\n?', '', s, flags=re.S)


def ld_canon(s):
    out = []
    for m in re.finditer(r'<script type="application/ld\+json">(.*?)</script>', s, re.S):
        d = json.loads(m.group(1))
        out.append(json.dumps(d, ensure_ascii=False, sort_keys=True))
    return sorted(out)


def leakage(s):
    """ItemList product names that do not appear in the page's visible text."""
    text = norm(re.sub(r'<[^>]+>', '', re.sub(r'<script.*?</script>', '', s, flags=re.S)))
    bad = []
    for m in re.finditer(r'<script type="application/ld\+json">(.*?)</script>', s, re.S):
        d = json.loads(m.group(1))
        if d.get('@type') != 'ItemList':
            continue
        for it in d.get('itemListElement', []):
            nm = (it.get('item') or {}).get('name', '')
            if nm and norm(nm) not in text:
                bad.append(nm)
    return bad


def main():
    mods = {}
    for f in sorted(glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'content_*.py'))):
        mod = importlib.import_module(os.path.basename(f)[:-3])
        for name, val in vars(mod).items():
            if isinstance(val, dict) and 'slug' in val and 'ogkey' in val:
                fn = getattr(mod, name.lower() + '_body', None)
                if callable(fn):
                    mods.setdefault(val['slug'], []).append((mod.__name__, name, fn))
    res = {'identical': [], 'diff': [], 'source': [], 'error': [], 'leak': []}
    for p in sorted(glob.glob(os.path.join(ROOT, '*.html'))):
        name = os.path.basename(p)
        if name in ('404.html', 'index.html'):
            continue
        live = open(p, encoding='utf-8').read()
        cands = mods.get(name, [])
        hit = None
        for modname, dictname, fn in cands:
            meta = getattr(importlib.import_module(modname), dictname)
            try:
                html = gen.page(meta, fn())
            except Exception as e:
                res['error'].append((name, modname, str(e)[:80]))
                continue
            if norm(html) == norm(live):
                hit = ('identical', modname)
                break
            if norm(strip_ld(html)) == norm(strip_ld(live)) and ld_canon(html) == ld_canon(live):
                hit = ('identical', modname)   # differs only in schema block order
                break
            hit = hit or ('diff', modname, html)
        if hit and hit[0] == 'identical':
            res['identical'].append((name, hit[1]))
        elif hit and hit[0] == 'diff':
            html = hit[2]
            a, b = norm(html), norm(live)
            i = next((k for k in range(min(len(a), len(b))) if a[k] != b[k]), min(len(a), len(b)))
            res['diff'].append((name, hit[1], a[max(0, i - 60):i + 120]))
        else:
            res['source'].append(name)
        bad = leakage(live)
        if bad:
            res['leak'].append((name, bad[:3]))
    print('identical:', len(res['identical']))
    print('diff     :', len(res['diff']))
    print('source   :', len(res['source']))
    print('error    :', len(res['error']))
    print('leak     :', len(res['leak']))
    print('\n--- DIFF ---')
    for r in res['diff']:
        print(r[0], '|', r[1], '|', r[2][:150])
    print('\n--- ERROR ---')
    for r in res['error']:
        print(r)
    print('\n--- LEAK ---')
    for r in res['leak']:
        print(r)


if __name__ == '__main__':
    main()
