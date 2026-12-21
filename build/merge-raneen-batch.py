#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""يدمج دفعة من زاحف رنين في ملف بيانات قسم، من غير تكرار.

    python3 build/merge-raneen-batch.py --batch <ملف.json> --data build/data/<قسم>.json [--apply]

الزاحف بيبعت دفعات (كل دفعة ليستة صفوف: name, price, state, read_at, url). الدمج هنا
بمفتاح اللينك نفسه: الصف اللي لينكاته موجود قبل كده بيتخطى، والجديد بياخد slug من
مساره على الموقع، ولو الـslug اتكرر بياخد لاحقة. الناتج بيتكتب في نفس شكل المولّد
بيقراه (ar, price, state, ts, url, slug, source).
"""
import argparse, json, os, re, sys

def slug_of(url, taken):
    s = re.sub(r'[^a-z0-9\-]+', '-', url.rstrip('/').split('/ar/')[-1].lower()).strip('-')
    base, n = s, 1
    while s in taken:
        n += 1
        s = '%s-%d' % (base, n)
    return s

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--batch', required=True)
    ap.add_argument('--data', required=True)
    ap.add_argument('--apply', action='store_true')
    a = ap.parse_args()
    batch = json.load(open(a.batch, encoding='utf-8'))
    rows_in = batch if isinstance(batch, list) else (batch.get('rows') or [])
    data = json.load(open(a.data, encoding='utf-8'))
    rows = data['rows']
    have = {r['url'].rstrip('/') for r in rows}
    taken = {r['slug'] for r in rows}
    added, skipped = 0, 0
    for r in rows_in:
        url = r['url'].rstrip('/')
        if url in have:
            skipped += 1
            continue
        price = float(r['price'])
        price = int(price) if price == int(price) else round(price, 2)
        rows.append({'ar': r['name'], 'price': price, 'state': r['state'],
                     'ts': r['read_at'], 'url': url, 'slug': slug_of(url, taken),
                     'source': r.get('source', '')})
        taken.add(rows[-1]['slug'])
        have.add(url)
        added += 1
    print('batch %d · added %d · already there %d · total %d'
          % (len(rows_in), added, skipped, len(rows)))
    if a.apply:
        json.dump(data, open(a.data, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('wrote ' + a.data)
    else:
        print('dry run (pass --apply to write)')

main()
