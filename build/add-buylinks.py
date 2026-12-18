# -*- coding: utf-8 -*-
"""Insert a link to each model's exact Samsung Egypt product page after its price line.
The URL comes from the dated price read (prices/2026-12-08.tsv), so the link is the
listing the price was read from."""
import re, sys, csv
import os as _os
ROOT = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))

TSV = ROOT + '/build/data/prices/2026-12-08.tsv'
STYLE = ('display:inline-block;margin:8px 0 0;padding:8px 14px;border:1px solid #b9dfcb;'
         'background:#e7f5ee;color:#0b6e4f;border-radius:10px;font-weight:700;'
         'text-decoration:none;font-size:.9rem')
LABEL = 'شوف المنتج على سامسونج مصر'

def load_urls():
    urls = {}
    with open(TSV, encoding='utf-8') as fh:
        for row in csv.reader(fh, delimiter='\t'):
            if len(row) < 6: continue
            name = row[1].replace('\u200e', '').replace('هاتف ', '').strip()
            url = row[5].strip()
            key = name.replace('Galaxy ', '').strip()
            # NORMALISE: the price scrape recorded ".../galaxy-z-fold8buy/?modelCode=" which 404s;
            # the live listing is ".../galaxy-z-fold8/buy/?modelCode=" (modelCode unchanged)
            url = re.sub(r'(galaxy-[a-z0-9-]+?)buy/', r'\1/buy/', url)
            urls[key] = url
    return urls

def buyline(url):
    return ('<p class="buyline"><a href="%s" target="_blank" rel="noopener" style="%s">%s</a></p>'
            % (url, STYLE, LABEL))

def resolve(h3, urls):
    k = h3.replace('سامسونج جالاكسي ', '').split('،')[0].strip()
    return urls.get(k)

def run(paths, apply=False):
    urls = load_urls()
    total = 0
    for p in paths:
        s = open(p, encoding='utf-8').read()
        if 'class="buyline"' in s:
            print('%-12s already has buy lines' % p.split('/')[-1]); continue
        pairs = []
        for m in re.finditer(r'<h3>([^<]+)</h3><p class="tierline">.*?</p>', s):
            name = m.group(1)
            url = resolve(name, urls)
            pairs.append((name, url))
        missing = [n for n, u in pairs if not u]
        if missing or not pairs:
            print('%-12s ABORT unresolved=%s pairs=%d' % (p.split('/')[-1], missing, len(pairs)))
            continue
        if not apply:
            print('%-12s' % p.split('/')[-1])
            for n, u in pairs: print('     %-38s %s' % (n[:38], u))
            continue
        def repl(m, urls=urls):
            name = m.group(1)
            return m.group(0) + buyline(resolve(name, urls))
        s2 = re.sub(r'<h3>([^<]+)</h3><p class="tierline">.*?</p>', repl, s)
        open(p, 'w', encoding='utf-8').write(s2)
        n = s2.count('class="buyline"')
        total += n
        print('%-12s inserted %d' % (p.split('/')[-1], n))
    if apply: print('total buy links inserted:', total)

if __name__ == '__main__':
    apply = '--apply' in sys.argv
    files = [ROOT + '/c%d.html' % i for i in (22,23,24,25,26,27,28,29)]
    run(files, apply)
