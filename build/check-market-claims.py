#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate: no claim of being the cheapest in the market, unless a source is cited.

We do not know the whole market. «الأرخص في مصر» is not a fact we can stand behind; «الأرخص في
القايمة دي» is. A sentence that says the opposite («مش أرخص سعر في السوق») is a disclaimer, not a
claim, and is reported as such — those ten sentences are the honest ones and must not be edited.

    python3 build/check-market-claims.py
"""
import glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLAIM = re.compile(r'(الأرخص|أرخص|أفضل|الأقل)\s*(?:سعر\s*)?(في|على)\s*'
                   r'(السوق|السوق المصري|مصر|العالم|البلد)')
NEGATION = re.compile(r'(مش|ليس|غير|مفيش|ولا|معناها)\s*\S{0,12}\s*$')
SOURCE = re.compile(r'(?:المصدر|مصدر:|وفق|حسب)\s*[:：]?\s*https?://')


def main():
    checked = 0
    claims = []
    disclaimers = 0
    for path in sorted(glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True)):
        if '/.git/' in path:
            continue
        checked += 1
        t = open(path, encoding='utf-8').read()
        body = re.sub(r'<script.*?</script>|<style.*?</style>', '', t, flags=re.S)
        txt = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', body))
        for m in CLAIM.finditer(txt):
            before = txt[max(0, m.start() - 40):m.start()]
            sentence = txt[max(0, m.start() - 60):m.end() + 60]
            if NEGATION.search(before):
                disclaimers += 1
                continue
            if SOURCE.search(sentence):
                continue
            claims.append((os.path.relpath(path, ROOT).replace(os.sep, '/'),
                           txt[max(0, m.start() - 30):m.end() + 30]))
    for p, s in claims[:15]:
        print('%s: «%s»' % (p, s.strip()[:110]))
    print('market claims: %d pages checked · %d claims about the market with no source · '
          '%d sentences that disclaim it (kept as they are)'
          % (checked, len(claims), disclaimers))
    return 1 if claims else 0


if __name__ == '__main__':
    sys.exit(main())
