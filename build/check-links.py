#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Check every internal link and asset path in the built site.

Scans all .html files in the repo, resolves each relative href/src against the file
that contains it, and reports:
  - links whose target file does not exist
  - price pages that nothing on the site links to
  - anchors pointing outside the site (left alone, just counted)

Run from the repo root:  python3 build/check-links.py
Exit code 1 when it finds a broken internal link, so it can gate a push.
"""
import glob, os, re, sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://ishtiri-sah.github.io"
LINK = re.compile(r'(?:href|src)="([^"]+)"')


def main():
    files = [f for f in glob.glob(os.path.join(ROOT, "**", "*.html"), recursive=True)]
    all_files = set()
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in (".git", "node_modules")]
        for name in filenames:
            all_files.add(os.path.relpath(os.path.join(dirpath, name), ROOT))
    existing = {os.path.relpath(f, ROOT) for f in files}
    broken = []
    external = 0
    inbound = defaultdict(int)
    for f in files:
        rel_self = os.path.relpath(f, ROOT)
        html = open(f, encoding="utf-8", errors="ignore").read()
        # strings inside <script> are code, not links
        html = re.sub(r"<script\b[^>]*>.*?</script>", "", html, flags=re.S)
        for raw in LINK.findall(html):
            u = raw.strip()
            if not u or u.startswith(("mailto:", "tel:", "javascript:", "#", "data:")):
                continue
            if u.startswith(("http://", "https://")):
                if u.startswith(SITE):
                    u = u[len(SITE):]
                else:
                    external += 1
                    continue
            path = u.split("#")[0].split("?")[0]
            if not path:
                continue
            if path.startswith("/"):
                target = path.lstrip("/")
            else:
                target = os.path.normpath(os.path.join(os.path.dirname(rel_self), path))
            if target.endswith("/"):
                target = target + "index.html"
            if target == "" or target == ".":
                target = "index.html"
            if os.path.isdir(os.path.join(ROOT, target)):
                target = os.path.join(target, "index.html")
            if target not in all_files:
                broken.append((rel_self, raw))
            else:
                inbound[target] += 1
    def _is_redirect(rel):
        # a page that only forwards to the real one is not a product page: it does not need
        # an inbound link, and it is not a sitemap entry either
        try:
            t = open(os.path.join(ROOT, rel), encoding="utf-8", errors="ignore").read()
        except OSError:
            return False
        return 'http-equiv="refresh"' in t or 'location.replace(' in t

    price_pages = [p for p in existing if p.startswith("prices/") and p.endswith(".html")
                   and not p.endswith("index.html") and not _is_redirect(p)]
    orphans = sorted(p for p in price_pages if inbound[p] == 0)
    print("html files:", len(files))
    print("external links:", external)
    print("broken internal links:", len(broken))
    for src, u in broken[:40]:
        print("  ", src, "->", u)
    print("price pages with no inbound internal link:", len(orphans))
    for p in orphans[:20]:
        print("  ", p)
    return 1 if broken else 0


if __name__ == "__main__":
    sys.exit(main())
