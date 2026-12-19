#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate: structured data never carries a placeholder as a field value.

An unknown value means the key is absent. A schema field whose whole value is a
placeholder ("غير منشورة", "غير معروف", "unknown", ...) is a lie told to search
engines, so this gate fails the build. Prose inside a longer sentence (FAQ
answers, descriptions) is fine and is not flagged.

    python3 build/check-schema-placeholders.py
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLACEHOLDERS = {"غير منشورة", "غير منشور", "غير معروف", "مش منشور", "مش منشورة",
                "unknown", "n/a", "غير متاح", "لا يوجد"}
LD = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)


def walk(node, path, hits):
    if isinstance(node, dict):
        for k, v in node.items():
            walk(v, path + "." + k, hits)
    elif isinstance(node, list):
        for i, v in enumerate(node):
            walk(v, "%s[%d]" % (path, i), hits)
    elif isinstance(node, str):
        if node.strip().lower() in {p.lower() for p in PLACEHOLDERS}:
            hits.append((path, node.strip()))


def main():
    bad = []
    checked = 0
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if not d.startswith(".") and d not in ("build", "node_modules", "img")]
        for name in filenames:
            if not name.endswith(".html"):
                continue
            full = os.path.join(dirpath, name)
            try:
                html = open(full, encoding="utf-8").read()
            except OSError:
                continue
            if "ld+json" not in html:
                continue
            checked += 1
            for block in LD.findall(html):
                try:
                    data = json.loads(block)
                except ValueError:
                    bad.append((os.path.relpath(full, ROOT), "(unparseable block)", ""))
                    continue
                hits = []
                walk(data, "$", hits)
                for path, value in hits:
                    bad.append((os.path.relpath(full, ROOT), path, value))
    if bad:
        print("schema placeholders: %d in %d of %d pages" % (len(bad), len({b[0] for b in bad}), checked))
        for f, path, value in bad[:25]:
            print("  %s  %s = %r" % (f, path, value))
        print("FAIL: an unknown value must drop the key, not write a placeholder")
        return 1
    print("schema placeholders: 0 in %d pages with structured data" % checked)
    return 0


if __name__ == "__main__":
    sys.exit(main())
