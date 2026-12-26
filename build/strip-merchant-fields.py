#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A page that does not sell may not describe a merchant.

main, 26 Dec: «إحنا مش تجار... أي حقل في السكيما بيوصف سلوك تاجر ممنوع علينا. أي حقل بيوصف منتج
مسموح». Search Console called the Merchant listing on the A17 page invalid: that experience means
the page sells the product - price, availability, shipping, returns. We link out to the store that
sells it, so the honest markup is Product + Offer (price, priceCurrency, availability, url), which
is what produces the Product snippet.

Removed here: shippingDetails, hasMerchantReturnPolicy, priceValidUntil and seller, wherever they
sit inside a Product/Offer. Kept: name, brand, description, image, offers(price, priceCurrency,
availability, url).

    python3 build/strip-merchant-fields.py [--apply]
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
APPLY = '--apply' in sys.argv
LD = re.compile(r'(<script type="application/ld\+json">)(.*?)(</script>)', re.S)
DROP = ('shippingDetails', 'hasMerchantReturnPolicy', 'priceValidUntil', 'seller')


def clean(node):
    changed = False
    if isinstance(node, dict):
        for k in list(node.keys()):
            if k in DROP:
                del node[k]
                changed = True
            else:
                c, node[k] = clean(node[k])
                changed = changed or c
    elif isinstance(node, list):
        for i, v in enumerate(node):
            c, node[i] = clean(v)
            changed = changed or c
    return changed, node


def main():
    fixed = 0
    for path in sorted(glob.glob('*.html') + glob.glob('prices/**/*.html', recursive=True)):
        text = open(path, encoding='utf-8').read()
        if not any(k in text for k in DROP):
            continue
        touched = [False]

        def block(m):
            body = m.group(2)
            try:
                data = json.loads(body)
            except Exception:
                return m.group(0)
            changed, data = clean(data)
            if not changed:
                return m.group(0)
            touched[0] = True
            return m.group(1) + json.dumps(data, ensure_ascii=False, separators=(', ', ': ')) + m.group(3)

        out = LD.sub(block, text)
        if touched[0]:
            fixed += 1
            if APPLY:
                open(path, 'w', encoding='utf-8').write(out)
    print('merchant fields: %d page(s) %s' % (fixed, 'cleaned' if APPLY else 'would change'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
