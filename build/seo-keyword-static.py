#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Search-intent section + question for the static pages (the ones with no content module).

The section goes just before the FAQ heading (or before the closing block on a page that
has no FAQ yet), and the question joins the visible FAQ list. The page's FAQPage schema is
then synced so the visible questions and the structured data never disagree.
Idempotent: running it twice changes nothing.
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.environ.get("SITE_ROOT") or os.path.dirname(HERE)
sys.path.insert(0, "/tmp/site-internal/build")
import content_keyword

FAQ_HEAD = '<h2>الأسئلة الشائعة</h2>'

def pairs_of(e):
    out = [e["faq"]]
    if e.get("faq2"):
        out.append(e["faq2"])
    return out

def sync_schema(body, pairs):
    """Append the questions to the page's FAQPage block (creating one if the page now
    shows an FAQ and has none)."""
    blocks = re.findall(r'(<script type="application/ld\+json">)(.*?)(</script>)', body, re.S)
    for head, raw, tail in blocks:
        try:
            d = json.loads(raw)
        except Exception:
            continue
        if isinstance(d, dict) and d.get("@type") == "FAQPage":
            have = {q.get("name") for q in d.get("mainEntity", [])}
            add = [{"@type": "Question", "name": q,
                    "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in pairs if q not in have]
            if not add:
                return body, 0
            d["mainEntity"] = d.get("mainEntity", []) + add
            new = '<script type="application/ld+json">' + json.dumps(d, ensure_ascii=False) + "</script>"
            return body.replace(head + raw + tail, new, 1), len(add)
    if FAQ_HEAD in body:
        d = {"@context": "https://schema.org", "@type": "FAQPage",
             "mainEntity": [{"@type": "Question", "name": q,
                             "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in pairs]}
        new = '<script type="application/ld+json">' + json.dumps(d, ensure_ascii=False) + "</script>\n"
        return body.replace("</body>", new + "</body>", 1), len(pairs)
    return body, 0

def apply(slug):
    e = content_keyword.KW.get(slug)
    if not e:
        return "no-entry"
    p = os.path.join(ROOT, slug)
    if not os.path.exists(p):
        return "missing"
    body = open(p, encoding="utf-8").read()
    pairs = pairs_of(e)
    changed = []
    if ('<h2>%s</h2>' % e["h2"]) not in body:
        sec = '<h2>%s</h2>\n%s\n' % (e["h2"], e["html"])
        i = body.find(FAQ_HEAD)
        if i > 0:
            j = body.find("<h2", i + 10)
            k = body.find('<div class="related"', i)
            a = body.find('<div class="author">', i)
            end = min([x for x in (j, k, a) if x > 0] or [len(body)])
            body = body[:end] + "".join('<p><b>%s</b> %s</p>\n' % qa for qa in pairs) + body[end:]
            body = body[:i] + sec + body[i:]
        else:
            anchor = body.find('<div class="nextstep">')
            if anchor < 0:
                anchor = body.find("</article>")
            if anchor < 0:
                return "no-anchor"
            block = (sec + FAQ_HEAD + "\n" + "".join('<p><b>%s</b> %s</p>\n' % qa for qa in pairs))
            body = body[:anchor] + block + body[anchor:]
        changed.append("section")
    body, n = sync_schema(body, pairs)
    if n:
        changed.append("schema+%d" % n)
    if not changed:
        return "already"
    open(p, "w", encoding="utf-8").write(body)
    return ",".join(changed)

if __name__ == "__main__":
    for slug in ("c01.html", "c18.html", "c23.html"):
        print(slug, apply(slug))
