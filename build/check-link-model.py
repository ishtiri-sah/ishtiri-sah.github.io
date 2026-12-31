#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The product link must be the same model as the page, not a near clone.

main, 31 Dec: 2B carries two versions of each Toshiba cooker — RLA2-90MG5GE(MG)-EG and a
RLA290MG5G(MG)EM that is a different model — and the two urls differ by a dash and two letters.
A link to the wrong one sends the reader to buy a different product, which is worse than no link.

So: a page that names a model code must link a url whose slug carries that same code. The code is
read from the page's own h1 and spec table, the slug from its own link, and both are compared with
spaces, dashes, dots and brackets removed.

    python3 build/check-link-model.py
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
H1 = re.compile(r'<h1[^>]*>(.*?)</h1>', re.S)
BTN = re.compile(r'<a class="pbtn"[^>]*href="(https?://[^"]+)"')
SPEC = re.compile(r'<th>(?:MPN|اسم الموديل|موديل)</th><td>([^<]+)</td>')
# a model code: letters and digits, at least one of each, four characters or more
CODE = re.compile(r'\b(?=[A-Z0-9\-()/]*[A-Z])(?=[A-Z0-9\-()/]*\d)[A-Z][A-Z0-9\-()/]{3,}\b')
STOP = {'HTML', 'HTTPS', 'HTTP', 'EGP', 'WEBP', 'JPEG'}


def norm(s):
    return re.sub(r'[^a-z0-9]', '', s.lower())


def codes(text):
    out = set()
    for m in CODE.finditer(text.upper()):
        c = m.group(0).strip('-()/')
        if len(c) >= 5 and c not in STOP and not c.isdigit():
            out.add(c)
    return out


def main():
    faults, checked, nocode = [], 0, 0
    for path in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
        if path.endswith('index.html'):
            continue
        text = open(path, encoding='utf-8').read()
        btn = BTN.search(text)
        if not btn:
            continue
        url = btn.group(1)
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        if '/media/' in url or re.search(r'\.(jpe?g|png|webp)$', url, re.I):
            faults.append('%s: the button points at a picture, not a product page' % rel)
            continue
        h1 = H1.search(text)
        spec = SPEC.search(text)
        named = codes((h1.group(1) if h1 else '') + ' ' + (spec.group(1) if spec else ''))
        # raneen names its products by an internal id (el1120665blu), not by the model: the code
        # cannot be in a url that never carries one. The check is for the stores whose slug is the
        # model — 2B, samsung, btech — and those are the ones with near-clone urls.
        if not any(h in url for h in ('2b.com.eg', 'samsung.com', 'btech.com')):
            continue
        slug = norm(url)
        checked += 1
        if not named:
            nocode += 1
            continue
        if not any(norm(c) in slug for c in named):
            faults.append('%s: the page names %s and the link is %s'
                          % (rel, '/'.join(sorted(named))[:40], url.rsplit('/', 1)[-1][:60]))
    for f in faults[:15]:
        print('FAULT ' + f)
    print('link model: %d page(s) with a product link · %d name no model code · %d fault(s)'
          % (checked, nocode, len(faults)))
    if checked == 0:
        print('FAULT link model: no product link was read, so this run proves nothing')
        return 1
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
