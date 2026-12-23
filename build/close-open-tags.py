#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Every page closes the tags it opens, and closes them in the right order.

Main, 23 Dec: 37 pages never close their <article>. The browser closes it for them, so nothing
looks broken — but a page whose markup is only right because the browser guessed is a page every
other tool has to guess about too. build/render-faq.py hit it first: it could not find the end of
the article, and fell back to the footer.

The repair is mechanical and never invents structure: walk the tags in order, and wherever a close
tag arrives while something inside it is still open, close those first; at the end of the document
close whatever is left, innermost first. Content is never touched.

The pass proves its own work: it applies the repair to a copy and re-reads the result. A page whose
repair would leave a stray close tag is reported and left alone — a wrong guess about structure is
worse than the defect it was trying to fix.

    python3 build/close-open-tags.py [--apply | --check]
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
CHECK = '--check' in sys.argv
TAG = re.compile(r'<(/?)([a-zA-Z][a-zA-Z0-9]*)([^>]*?)(/?)>')
VOID = {'br', 'img', 'meta', 'link', 'input', 'hr', 'source', 'area', 'base', 'col',
        'embed', 'param', 'track', 'wbr'}
# HTML5 lets these end without a close tag: a page that omits it is not broken, and a pass that
# closed them would be rewriting correct markup 200 times over.
OPTIONAL = {'p', 'li', 'dt', 'dd', 'option', 'tr', 'td', 'th', 'thead', 'tbody', 'tfoot',
            'colgroup', 'caption', 'rt', 'rp', 'optgroup', 'html', 'head', 'body'}
RAW = re.compile(r'<(script|style)\b.*?</\1>', re.S | re.I)


def _masked(h):
    for m in RAW.finditer(h):
        h = h[:m.start()] + ' ' * (m.end() - m.start()) + h[m.end():]
    return h


def faults(h):
    """[(close_tag_position, [tags still open inside it])] — the document's structural faults."""
    masked = _masked(h)
    stack = []
    out = []
    for m in TAG.finditer(masked):
        closing, name, _attrs, selfclose = m.group(1), m.group(2).lower(), m.group(3), m.group(4)
        if name in VOID or selfclose:
            continue
        if not closing:
            stack.append(name)
            continue
        if stack and stack[-1] == name:
            stack.pop()
            continue
        if name in stack:
            i = len(stack) - 1 - stack[::-1].index(name)
            missing = [t for t in stack[i + 1:] if t not in OPTIONAL]
            if missing:
                out.append((m.start(), missing))
            del stack[i:]
            continue
        out.append((m.start(), ['(stray </%s>)' % name]))
    left = [t for t in stack if t not in OPTIONAL]
    if left:
        at = masked.rfind('</body>')
        out.append((at if at >= 0 else len(h), left))
    return out


def repairs(h):
    """[(insert_at, text_to_insert)] — the closers this document is missing."""
    out = []
    for at, missing in faults(h):
        if missing and missing[0].startswith('(stray'):
            continue
        out.append((at, ''.join('</%s>' % t for t in reversed(missing))))
    return out


def patched(h):
    for at, text in sorted(repairs(h), reverse=True):
        h = h[:at] + text + h[at:]
    return h


def main():
    fixed = pages = skipped = 0
    for p in sorted(glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True)):
        rel = os.path.relpath(p, ROOT).replace(os.sep, '/')
        if rel.startswith(('build/', '.git/')):
            continue
        h = open(p, encoding='utf-8').read()
        before = faults(h)
        if not before:
            continue
        new = patched(h)
        after = faults(new)
        if after:
            skipped += 1
            print('SKIPPED %s: %d fault(s) before, %d after — the repair would leave a stray tag'
                  % (rel, len(before), len(after)))
            continue
        pages += 1
        fixed += sum(t.count('</') for _, t in repairs(h))
        print('closed %s' % rel)
        if APPLY:
            open(p, 'w', encoding='utf-8').write(new)
    print('open tags: %d page(s) repaired, %d skipped%s'
          % (pages, skipped, '' if APPLY else ' (dry run)'))
    if CHECK:
        return 1 if pages else 0
    return 0


if __name__ == '__main__':
    sys.exit(main())
