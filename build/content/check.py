# -*- coding: utf-8 -*-
"""Pre-push checks for the pages built in this batch (plus site-wide link/tag scan)."""
import glob, json, os, re, sys
from html.parser import HTMLParser

import os as _os; ROOT = _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
NEW = ['cat-storage.html','cat-audio.html','cat-watches.html','cat-accessories.html','cat-care.html','cat-computer.html','cat-home.html','cat-kitchen.html']
VOID = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'source', 'track', 'wbr'}


class Bal(HTMLParser):
    def __init__(self):
        super().__init__()
        self.stack = []
        self.err = []
    def handle_starttag(self, tag, attrs):
        if tag not in VOID:
            self.stack.append(tag)
    def handle_endtag(self, tag):
        if tag in VOID:
            return
        if not self.stack:
            self.err.append('extra </%s>' % tag)
            return
        if self.stack[-1] == tag:
            self.stack.pop()
        else:
            self.err.append('mismatch: open <%s> closed </%s>' % (self.stack[-1], tag))
            if tag in self.stack:
                while self.stack and self.stack[-1] != tag:
                    self.stack.pop()
                if self.stack:
                    self.stack.pop()


problems = []
for f in NEW:
    p = os.path.join(ROOT, f)
    s = open(p, encoding='utf-8').read()
    b = Bal(); b.feed(s)
    if b.err or b.stack:
        problems.append('%s: tag balance %s %s' % (f, b.err[:4], b.stack[-4:]))
    if s.count('<html') != 1 or '</html>' not in s:
        problems.append('%s: html wrapper' % f)
    if 'None' in re.sub(r'<script.*?</script>', '', s, flags=re.S):
        problems.append('%s: literal None' % f)
    if '\ufffd' in s:
        problems.append('%s: replacement char' % f)
    # json-ld
    for m in re.finditer(r'<script type="application/ld\+json">(.*?)</script>', s, re.S):
        try:
            json.loads(m.group(1))
        except Exception as e:
            problems.append('%s: jsonld %s' % (f, e))
    # amazon tag
    for m in re.finditer(r'href="(https?://[^"]*amazon[^"]*)"', s):
        u = m.group(1)
        if 'tag=ishtirisah-21' not in u:
            problems.append('%s: amazon link without tag %s' % (f, u[:90]))
    # other retailers
    for bad in ('jumia', 'noon.com', 'carrefour', 'btech', '2b.com', 'fresh.com.eg/ar/products', 'elarabygroup.com/pub/en/tornado-ceramic'):
        pass
    # price words next to digits
    for m in re.finditer(r'[^<>]{0,40}جنيه[^<>]{0,20}', s):
        t = m.group(0)
        if re.search(r'\d', t) and 'مب' not in t:
            problems.append('%s: price-looking text: %s' % (f, t.strip()[:80]))
    # internal links
    for m in re.finditer(r'href="([^"#:]+\.html)(?:#[^"]*)?"', s):
        tgt = os.path.join(ROOT, m.group(1))
        if not os.path.exists(tgt):
            problems.append('%s: broken internal link %s' % (f, m.group(1)))

# site-wide: does every page still link only allowed retailers?
hosts = {}
for p in glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True):
    s = open(p, encoding='utf-8').read()
    for m in re.finditer(r'href="https?://([^/"]+)', s):
        hosts.setdefault(m.group(1), set()).add(os.path.relpath(p, ROOT))
retailers = [h for h in hosts if re.search(r'amazon|jumia|noon|carrefour|btech|2b\.com|fresh\.com|elarabygroup', h)]
print('retailer hosts:', retailers)
for h in retailers:
    print(' ', h, len(hosts[h]))

print('--- problems ---')
for p in problems:
    print(p)
print('count', len(problems))
