#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Give the pages Google already shows a direct answer to the query it shows them for.

Search Console, 28 days to 18 Dec: 19 queries land in positions 5-20, and the page behind most
of them is prices/mobiles/samsung-galaxy-a17.html (53 impressions, average position 11, no
clicks) and c08.html (63 impressions, 8.7, one click). The page a reader lands on from those
results has to answer the question in its first lines; today it opens with the price block and
the specs, and the answer is implied rather than said.

Nothing here is new information: the price, the read date, the store, the count and the range
are read out of the page itself. The query is the one Search Console reported.

    python3 build/apply-query-answers.py [--apply]
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
SRC = os.path.join(ROOT, 'build', 'data', 'query-answers.json')
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
BLOCK = re.compile(r'<!--qa:start-->.*?<!--qa:end-->\s*', re.S)
SCHEMA = re.compile(r'<!--qa-schema:start-->.*?<!--qa-schema:end-->\s*', re.S)
H1 = re.compile(r'<h1[^>]*>(.*?)</h1>', re.S)
PNUM = re.compile(r'class="pnum"[^>]*>\s*([\d,]+)')
READ = re.compile(r'مقروء\s+(\d{1,2}\s+\S+\s+\d{4})')
STORE = re.compile(r'من صفحة المنتج على\s*([^.<،]+)')
COUNT = re.compile(r'عدد الموديلات المعروضة:\s*(\d+)')
CHEAP = re.compile(r'أرخص موديل:[^<]*?بسعر\s*([\d,]+)')
DEAR = re.compile(r'أغلى موديل:[^<]*?بسعر\s*([\d,]+)')


def clean(s):
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', s)).strip()


def answer_for(html):
    flat = html.translate(AR)
    h1 = clean(H1.search(html).group(1)) if H1.search(html) else ''
    price, date = PNUM.search(flat), READ.search(flat)
    if price and date:
        name = re.sub(r'^سعر\s+', '', re.sub(r'\s+في مصر$', '', h1)).strip()
        store = STORE.search(flat)
        shop = store.group(1).strip() if store and store.group(1).strip() else ''
        return ('سعر %s في مصر %s جنيه، والسعر مقروء %s%s. الرقم بيتغير عند المتجر، والصفحة '
                'بتتحدّث لما نقراه تاني.' % (name, price.group(1), date.group(1),
                                             ' من ' + shop if shop else ''))
    n, lo, hi = COUNT.search(flat), CHEAP.search(flat), DEAR.search(flat)
    if n and lo and hi:
        return ('القسم فيه %s موديل بسعر مقروء، أرخصهم %s جنيه وأغلاهم %s جنيه، وكل رقم جنبه '
                'تاريخ القراية اللي اتقرأ فيه.' % (n.group(1), lo.group(1), hi.group(1)))
    # a hub or a filter page: count the priced rows it shows
    prices = [int(v) for v in re.findall(r'data-p="(\d+)"', html)]
    if len(prices) >= 3:
        return ('الصفحة دي فيها %d موديل بسعر مقروء من صفحة المتجر، أرخصهم %s جنيه وأغلاهم %s جنيه، '
                'وكل سعر جنبه التاريخ اللي اتقرأ فيه.'
                % (len(prices), '{:,}'.format(min(prices)), '{:,}'.format(max(prices))))
    return None


LD = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)


def merge_or_insert_faq(html, question, answer, schema):
    """Keep exactly one FAQPage: append the question to the page's own, or add ours."""
    # drop the block we wrote on an earlier run first, so the page's own FAQPage is the one
    # that gets the question — otherwise our copy becomes the "existing" one and the page
    # ends up with two
    html = SCHEMA.sub('', html, count=1)
    for m in LD.finditer(html):
        raw = m.group(1)
        try:
            data = json.loads(raw)
        except Exception:
            continue
        node = data
        if isinstance(node, dict) and '@graph' in node and isinstance(node['@graph'], list):
            node = next((n for n in node['@graph']
                         if isinstance(n, dict) and n.get('@type') == 'FAQPage'), None)
            if node is None:
                continue
        if not (isinstance(node, dict) and node.get('@type') == 'FAQPage'):
            continue
        entries = node.setdefault('mainEntity', [])
        if not isinstance(entries, list):
            entries = []
            node['mainEntity'] = entries
        if any(e.get('name') == question for e in entries if isinstance(e, dict)):
            return html
        entries.append({'@type': 'Question', 'name': question,
                        'acceptedAnswer': {'@type': 'Answer', 'text': answer}})
        body = json.dumps(data, ensure_ascii=False)
        block = ('<script type="application/ld+json">%s</script>' % body)
        return html[:m.start()] + block + html[m.end():]
    return html.replace('</head>', schema + '</head>', 1)


def main():
    pages = json.load(open(SRC, encoding='utf-8'))
    written = skipped = 0
    for rel, spec in pages.items():
        path = os.path.join(ROOT, rel)
        if not os.path.exists(path):
            print('%s: no such page' % rel)
            continue
        html = open(path, encoding='utf-8').read()
        text = spec.get('answer')
        if text:
            # a hand-written answer is only as good as the page under it: every number it
            # states has to still be on that page, or it is a stale claim and is not written
            flat = html.translate(AR)
            missing = [n for n in re.findall(r'[\d,]{3,}', text)
                       if n.replace(',', '') not in flat.replace(',', '')]
            if missing:
                print('%s: hand-written answer states %s, not on the page — skipped'
                      % (rel, ', '.join(missing)))
                skipped += 1
                continue
        else:
            text = answer_for(html)
        if not text:
            print('%s: no price or count to answer with, skipped' % rel)
            skipped += 1
            continue
        q = spec['q']
        block = ('<!--qa:start-->\n<p class="qa-answer"><strong>%s:</strong> %s</p>\n<!--qa:end-->\n'
                 % (q, text))
        schema = ('<!--qa-schema:start-->\n<script type="application/ld+json">{"@context":"https://schema.org",'
                  '"@type":"FAQPage","mainEntity":[{"@type":"Question","name":%s,'
                  '"acceptedAnswer":{"@type":"Answer","text":%s}}]}</script>\n<!--qa-schema:end-->\n'
                  % (json.dumps(q + '؟', ensure_ascii=False), json.dumps(text, ensure_ascii=False)))
        if BLOCK.search(html):
            new = BLOCK.sub(block, html, count=1)
            # a page written by an older run may carry the block more than once: keep one
            while len(BLOCK.findall(new)) > 1:
                first = BLOCK.search(new)
                new = new[:first.end()] + BLOCK.sub('', new[first.end():], count=1)
        else:
            new = html
        if new == html:
            # one answer per question: add-index-answer.py may already answer the same query
            # in its own block, and a second copy of the same sentence reads as a template
            # glitch on the page Google shows for that query (25 Dec, samsung-galaxy-a17)
            if text[:60] in html:
                skipped += 1
                continue
            anchor = (re.search(r'<p class="sub readline">.*?</p>', html, re.S)
                      or re.search(r'<p class="pnum">.*?</p>', html, re.S)
                      or re.search(r'</h1>', html, re.S))
            if anchor:
                new = html[:anchor.end()] + '\n' + block + html[anchor.end():]
        # one FAQPage per page: if the page already carries one, the question joins it
        # instead of a second FAQPage competing with the first
        new = merge_or_insert_faq(new, q + '؟', text, schema)
        if new != html:
            written += 1
            if APPLY:
                open(path, 'w', encoding='utf-8').write(new)
    print('%d pages given a direct answer, %d skipped%s'
          % (written, skipped, '' if APPLY else ' (dry run)'))


if __name__ == '__main__':
    main()
