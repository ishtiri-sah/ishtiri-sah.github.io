#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Measure how many clicks each page sits from the home page, and which pages are unreachable.

Main, 23 Dec: "صفر صفحة مش موصولة، وصفر على عمق أكتر من ٣".

Why this file exists: the first version of this measurement normalised a directory link
("appliances/") with os.path.normpath, which strips the trailing slash, so the target
"prices/appliances" never matched "prices/appliances/index.html" and 37 pages that ARE linked
were reported unreachable. Directory links are resolved before normalising here, same-host
absolute links count as internal, and a page is only called unreachable when a breadth-first
walk from the home page really cannot get to it.

    python3 build/link-depth.py            # report
    python3 build/link-depth.py --chains   # report + the click path to every page deeper than 3
"""
import collections, glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOST = "https://ishtiri-sah.github.io"

def pages():
    out = set()
    for p in glob.glob(os.path.join(ROOT, "**", "*.html"), recursive=True):
        rel = os.path.relpath(p, ROOT).replace(os.sep, "/")
        if rel.startswith(("build/", ".git/")):
            continue
        # 30 Dec: a redirect stub is not a content page. It exists so an old URL does not 404,
        # it carries no price and no product, and nothing should link to it — the sitemap pass
        # already skips it for the same reason. Counting it as an orphan made the depth gate
        # ask us to link a removed product from its section hub.
        try:
            if 'http-equiv="refresh"' in open(p, encoding='utf-8').read():
                continue
        except OSError:
            pass
        out.add(rel)
    return out

def resolve(page, href):
    """Return the page path an href points at, or None when it leaves the site."""
    href = href.split("#")[0].split("?")[0].strip()
    if not href:
        return None
    if href.startswith(HOST):
        href = href[len(HOST):] or "/"
    elif re.match(r"^[a-z]+:", href) or href.startswith("//"):
        return None
    if href.startswith("/"):
        target = href.lstrip("/")
    else:
        target = os.path.dirname(page) + "/" + href
    is_dir = target.endswith("/") or os.path.splitext(target)[1] == ""
    parts = []
    for seg in target.split("/"):
        if seg in ("", "."):
            continue
        if seg == "..":
            if parts:
                parts.pop()
            continue
        parts.append(seg)
    target = "/".join(parts)
    if is_dir:
        target += "/index.html"
    return target

def walk(P):
    graph = {}
    for page in P:
        try:
            text = open(os.path.join(ROOT, page), encoding="utf-8", errors="replace").read()
        except OSError:
            graph[page] = []
            continue
        seen = []
        for href in re.findall(r'href="([^"]+)"', text):
            t = resolve(page, href)
            if t in P:
                seen.append(t)
        graph[page] = seen
    dist = {"index.html": 0}
    parent = {}
    q = collections.deque(["index.html"])
    while q:
        cur = q.popleft()
        for nxt in graph.get(cur, ()):
            if nxt not in dist:
                dist[nxt] = dist[cur] + 1
                parent[nxt] = cur
                q.append(nxt)
    return graph, dist, parent

def main():
    P = pages()
    graph, dist, parent = walk(P)
    orphan = sorted(p for p in P if p not in dist)
    hist = collections.Counter(dist.values())
    deep = sorted(((p, d) for p, d in dist.items() if d > 3), key=lambda x: (-x[1], x[0]))
    print(f"pages: {len(P)}  reachable: {len(dist)}  unreachable: {len(orphan)}")
    print("depth: " + "  ".join(f"{d}:{hist[d]}" for d in sorted(hist)))
    print(f"deeper than 3: {len(deep)}")
    for p in orphan:
        print("  UNREACHABLE " + p)
    for p, d in deep:
        print(f"  DEPTH {d} {p}")
    if "--chains" in sys.argv:
        for p, d in deep + [(p, None) for p in orphan]:
            if d is None:
                print(f"  {p}: no path")
                continue
            chain, x = [p], p
            while x in parent:
                x = parent[x]
                chain.append(x)
            print(f"  {p}: " + " <- ".join(chain))
    # 404.html is served as the error page and is linked to by nobody on purpose.
    real = [p for p in orphan if p != "404.html"]
    return 1 if (real or deep) else 0

if __name__ == "__main__":
    sys.exit(main())
