# -*- coding: utf-8 -*-
"""Every page carries the GA4 tag. Idempotent: pages that already have it are left alone."""
import glob
SNIP = ('<script async src="https://www.googletagmanager.com/gtag/js?id=G-M606MSYYZJ"></script>'
        "<script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}"
        "gtag('js',new Date());gtag('config','G-M606MSYYZJ');</script>")
n = 0
for f in sorted(glob.glob('/tmp/site/**/*.html', recursive=True)):
    s = open(f, encoding='utf-8').read()
    if 'G-M606MSYYZJ' in s:
        continue
    if '</head>' in s:
        s = s.replace('</head>', SNIP + '</head>', 1)
    else:
        s = SNIP + s
    open(f, 'w', encoding='utf-8').write(s)
    n += 1
print("ga-tag: added to", n, "pages")
