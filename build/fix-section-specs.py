#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rewrite the spec table on a section's product pages from that section's own data.

The section pages were cloned from a phone page, so their spec table carried phone field
names (الشاشة / الرام / الكاميرا الأمامية / الشريحة) and filled every one of them with
«مش منشورة على صفحة المنتج» — on a vacuum cleaner. This pass replaces that table with the
fields the section's own data actually publishes. Idempotent: it only touches a table that
still carries a phone-only field name, and a second run finds nothing to do.

    python3 build/fix-section-specs.py [--apply]
"""
import glob, html, importlib.util, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HERE = os.path.dirname(os.path.abspath(__file__))
APPLY = '--apply' in sys.argv

def _load(name, filename):
    sp = importlib.util.spec_from_file_location(name, os.path.join(HERE, filename))
    mod = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(mod)
    return mod

bpb = _load('bpb', 'build-phones-brands.py')
bpr = _load('bpr', 'build-prices.py')
bdi = bpr.bdi

SECTIONS = ['vacuums', 'blenders', 'microwaves', 'monitors', 'printers', 'routers']
# fields that only make sense on a phone; a laptop legitimately has الرام and المعالج
PHONE_ONLY = ['الكاميرا الأمامية', 'الكاميرا الخلفية', 'الشريحة', 'NFC']
# A store's pasted marketing blob is not a spec: it is dropped from every section table.
DROP_LABELS = ['تفاصيل أخرى', 'وصف المنتج', 'الوصف']

TABLE_RE = re.compile(r'<table class="cmp(?: spec)?"><tbody>.*?</tbody></table>', re.S)


def table_html(rows):
    body = ''.join(f'<tr><th>{html.escape(k)}</th><td>{bdi(html.escape(v))}</td></tr>'
                   for k, v in rows)
    return f'<table class="cmp spec"><tbody>{body}</tbody></table>'


def main():
    fixed = 0
    scanned = 0
    for section in SECTIONS:
        data = os.path.join(ROOT, 'build', 'data', f'section-{section}.json')
        if not os.path.exists(data):
            print('missing data:', section)
            continue
        recs = json.load(open(data, encoding='utf-8'))
        for rec in recs:
            path = os.path.join(ROOT, 'prices', section, rec['slug'] + '.html')
            if not os.path.exists(path):
                print('missing page:', path)
                continue
            scanned += 1
            page = open(path, encoding='utf-8').read()
            m = TABLE_RE.search(page)
            if not m:
                continue
            table = m.group(0)
            if 'cmp spec' in table and not any(k in table for k in PHONE_ONLY + DROP_LABELS):
                continue          # already this section's own fields, nothing to drop
            rows = bpb.spec_rows(rec['specs'])
            new_table = table_html(rows)
            if new_table == table:
                continue
            page = page[:m.start()] + new_table + page[m.end():]
            fixed += 1
            print(('fixed ' if APPLY else 'would fix ') + os.path.relpath(path, ROOT))
            if APPLY:
                open(path, 'w', encoding='utf-8').write(page)
    print(f'{scanned} section pages scanned · {fixed} with phone field names in the spec table')


def check_all_sections():
    """Fault on any non-phone section page whose spec table still names a phone field."""
    bad, scanned = [], 0
    for d in sorted(glob.glob(os.path.join(ROOT, 'prices', '*'))):
        section = os.path.basename(d)
        if not os.path.isdir(d) or section in ('mobiles', 'models'):
            continue
        for path in sorted(glob.glob(os.path.join(d, '*.html'))):
            if os.path.basename(path) == 'index.html':
                continue
            scanned += 1
            page = open(path, encoding='utf-8').read()
            m = TABLE_RE.search(page)
            if m and any(k in m.group(0) for k in PHONE_ONLY + DROP_LABELS):
                bad.append(os.path.relpath(path, ROOT))
    for b in bad:
        print('PHONE FIELD IN SECTION TABLE: ' + b)
    print(f'{scanned} non-phone section pages checked · {len(bad)} with a phone field in the spec table')
    return 1 if bad else 0


if __name__ == '__main__':
    if '--check' in sys.argv:
        sys.exit(check_all_sections())
    main()
