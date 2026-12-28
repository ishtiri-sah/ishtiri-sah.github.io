#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Reserve the ad slots now, switch them on later.

main, 28 Dec: the site must be able to earn from display ads, and the account cannot be applied
for until the editorial layer is in place. So the three slots are written into the layout today
and left inert: a commented block, no script tag, nothing loaded. The day the account is approved
the switch is one line (ADSENSE_CLIENT), not a rebuild of the template.

    python3 build/add-ad-slots.py [--apply]
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
APPLY = '--apply' in sys.argv

# the only thing that changes on approval day
ADSENSE_CLIENT = ''  # e.g. 'ca-pub-0000000000000000'

MARK = '<!--adslot:%s-->'
SLOT = ('<div class="adslot" data-slot="%s" aria-hidden="true">'
        '<!-- إعلان %s: بيتفعّل يوم ما حساب أدسنس يتقبل --></div>')


def slot(name):
    body = SLOT % (name, name)
    if ADSENSE_CLIENT:
        body = ('<div class="adslot" data-slot="%s">'
                '<ins class="adsbygoogle" style="display:block" data-ad-client="%s" '
                'data-ad-format="auto" data-full-width-responsive="true"></ins>'
                '<script>(adsbygoogle=window.adsbygoogle||[]).push({});</script></div>'
                % (name, ADSENSE_CLIENT))
    return MARK % name + body


def pages():
    out = [p for p in glob.glob('*.html')
           if p not in ('404.html',) and not p.startswith('guide-')]
    out += glob.glob('prices/**/*.html', recursive=True)
    return [p for p in out if not p.endswith('index.html') and not p.startswith('guide-')]


def main():
    changed = []
    for p in pages():
        s = open(p, encoding='utf-8').read()
        if MARK % 'top' in s:
            continue
        new = s
        # under the h1
        new = re.sub(r'(</h1>)', r'\1' + slot('top'), new, count=1)
        # end of the page, before the footer
        new = new.replace('<footer class="f">', slot('end') + '<footer class="f">', 1)
        # middle: before the spec table if there is one, else before "قبل ما تحسم"
        if '<table class="cmp spec">' in new:
            new = new.replace('<div class="sec-h"><h2>المواصفات المنشورة</h2></div>',
                              slot('mid') + '<div class="sec-h"><h2>المواصفات المنشورة</h2></div>', 1)
        elif '<h2>قبل ما تحسم</h2>' in new:
            new = new.replace('<div class="sec-h"><h2>قبل ما تحسم</h2></div>',
                              slot('mid') + '<div class="sec-h"><h2>قبل ما تحسم</h2></div>', 1)
        if new != s:
            changed.append(p)
            if APPLY:
                open(p, 'w', encoding='utf-8').write(new)
    print('ad slots: %d page(s) %s' % (len(changed), 'written' if APPLY else 'to write'))
    for c in changed[:6]:
        print(' ', c)


if __name__ == '__main__':
    main()
