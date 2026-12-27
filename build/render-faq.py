#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The questions in a page's FAQ schema are on the page, in the open, for the reader.

Main, 23 Dec: «الـFAQ يظهر على الصفحة. اعمل قسم الأسئلة الشائعة في آخر كل صفحة مقارنة، مفتوح مش
مخفي، بنفس الأسئلة اللي في الـschema.» Until now the FAQPage block was the only copy: a visitor
never saw a question, and Google asks for the content behind FAQ markup to be visible.

The section is written from the schema — one source, one place — so the two cannot drift, and the
gate (check-card-names.py) fails a page whose schema carries a question the page does not show.
No <details>: «مفتوح مش مخفي» means the text is there without a click.

    python3 build/render-faq.py [--apply]
"""
import glob
import html
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cardnames import faq_entries  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
START = '<!--faq-visible:start-->'
END = '<!--faq-visible:end-->'
ARTICLE = re.compile(r'<article class="post">', re.I)
RELATED = '<div class="related">'


def section(entries):
    parts = [START,
             '<div class="sec-h"><h2>الأسئلة الشائعة</h2></div>',
             '<div class="faq">']
    for q, a in entries:
        parts.append('<div class="qa"><h3>%s</h3><p>%s</p></div>'
                     % (html.escape(q), html.escape(a)))
    parts.append('</div>')
    parts.append(END)
    return ''.join(parts)


def place(h, block):
    """Put the section at the end of the article's own text, before the trailing link cards.

    Some pages never close their <article> (c44 and the category pages do not), so the section
    falls back to the end of the content, right before the footer: still the last thing the
    reader sees on the page, and still inside the flow the page's own tags leave open.
    """
    a = ARTICLE.search(h)
    end = h.find('</article>', a.end()) if a else -1
    if a and end > 0:
        body = h[a.end():end]
        cut = body.rfind(RELATED)
        at = a.end() + cut if cut >= 0 else end
        return h[:at] + block + '\n' + h[at:]
    foot = h.find('<footer')
    if foot < 0:
        return None
    return h[:foot] + block + '\n' + h[foot:]


def main():
    written = 0
    for path in sorted(glob.glob(os.path.join(ROOT, '*.html'))):
        rel = os.path.basename(path)
        h = open(path, encoding='utf-8').read()
        entries = faq_entries(h)
        if not entries:
            continue
        block = section(entries)
        if START in h:
            new = re.sub(re.escape(START) + '.*?' + re.escape(END), lambda m: block, h,
                         count=1, flags=re.S)
        else:
            new = place(h, block)
            if new is None:
                print('no article to put the FAQ in: ' + rel)
                continue
        if new != h:
            written += 1
            if APPLY:
                open(path, 'w', encoding='utf-8').write(new)
            print(('rendered ' if APPLY else 'would render ') + rel + ': %d question(s)' % len(entries))
    print('visible faq: %d page(s) %s' % (written, 'written' if APPLY else '[dry]'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
