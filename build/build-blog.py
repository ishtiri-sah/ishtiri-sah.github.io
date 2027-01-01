#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The blog, inside the site.

Main, 1 Jan 2027: Blogger is closed (its wizard dies on the display-name step), so the twelve
articles live at /blog/ on the site's own domain: same header, footer, colours and mobile-first
markup, one index page, one page per article, each article self-canonical with clean Article
JSON-LD, each linking to its section, and each section page carrying a «من المدونة» block back to
its article. Prices keep the rule that governs the whole site: a number only with the date it was
read, and the date never in the title.

    python3 build/build-blog.py [--apply]
"""
import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
APPLY = '--apply' in sys.argv
SITE = 'https://ishtiri-sah.github.io'
AUTHOR = 'محمود صلاح'
PUBLISHED = '2027-01-01'
OPEN, CLOSE = '<!--blog:start-->', '<!--blog:end-->'
SRC = 'build/data/blog-posts.json'


def posts():
    data = json.load(open(SRC, encoding='utf-8'))
    out = []
    for p in data:
        section = p['link'].replace(SITE, '').strip('/').split('/')[-1]
        out.append({
            'slug': section,
            'url': '%s/blog/%s.html' % (SITE, section),
            'title': p['title'].strip(),
            'desc': p['description'].strip(),
            'body': p['body'].strip(),
            'labels': p.get('labels') or [],
            'section_url': p['link'].replace(SITE, ''),
            'section': section,
        })
    return out


def shell():
    """The site's own header and footer, taken from a page that already carries them."""
    s = open('about.html', encoding='utf-8').read()
    header = s[s.index('<body>'):s.index('</header>') + len('</header>')]
    footer = s[s.index('<footer'):]
    footer = re.sub(r'<!--sectors-->.*?<!--/sectors-->', '', footer, flags=re.S)
    footer = re.sub(r'<!--blog:start-->.*?<!--blog:end-->', '', footer, flags=re.S)
    # about.html's own breadcrumb lives down there; on a blog page it would describe the wrong page
    footer = re.sub(r'<script type="application/ld\+json">.*?</script>', '', footer, flags=re.S)
    footer = footer.split('</body>')[0]
    return header, footer


def to_depth1(block):
    """about.html sits at the root; blog pages sit one level down."""
    def rep(m):
        h = m.group(1)
        if not h or h.startswith(('http', '//', '#', '/', 'mailto:', 'tel:', 'data:', '../')):
            return 'href="%s"' % h
        return 'href="../%s"' % h
    block = re.sub(r'href="([^"]*)"', rep, block)
    block = re.sub(r'src="([^"]*)"', lambda m: 'src="%s"' % m.group(1) if (
        not m.group(1) or m.group(1).startswith(('http', '//', '/', 'data:', '../'))) else 'src="../%s"' % m.group(1), block)
    return block


def rel_body(body):
    return body.replace(SITE + '/', '../')


def head(title, desc, canonical, kind='article'):
    t = html.escape(title)
    d = html.escape(desc, quote=True)
    ld_article = {
        "@context": "https://schema.org", "@type": "Article", "headline": title,
        "description": desc, "inLanguage": "ar",
        "datePublished": PUBLISHED, "dateModified": PUBLISHED,
        "author": {"@type": "Person", "name": AUTHOR},
        "publisher": {"@type": "Organization", "name": "اشتري صح",
                      "logo": {"@type": "ImageObject", "url": SITE + "/og.png"}},
        "mainEntityOfPage": {"@type": "WebPage", "@id": canonical},
        "image": [SITE + "/og.png"],
        "isPartOf": {"@type": "WebSite", "name": "اشتري صح", "url": SITE + "/"},
    }
    ld_blog = {
        "@context": "https://schema.org", "@type": "Blog", "name": "مدونة اشتري صح",
        "description": desc, "inLanguage": "ar", "url": canonical,
        "publisher": {"@type": "Organization", "name": "اشتري صح",
                      "logo": {"@type": "ImageObject", "url": SITE + "/og.png"}},
    }
    ld_crumb = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "الرئيسية", "item": SITE + "/"},
        {"@type": "ListItem", "position": 2, "name": "المدونة", "item": SITE + "/blog/"},
        {"@type": "ListItem", "position": 3, "name": title, "item": canonical},
    ]}
    ld = ld_article if kind == 'article' else ld_blog
    return (
        '<!doctype html>\n<html lang="ar" dir="rtl"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        '<link rel="icon" href="/favicon.ico" sizes="any">'
        '<link rel="icon" type="image/svg+xml" href="/favicon.svg">'
        '<link rel="icon" type="image/png" sizes="32x32" href="/favicon-32.png">'
        '<link rel="apple-touch-icon" href="/apple-touch-icon.png">'
        '<meta name="application-name" content="اشتري صح">\n'
        '<title>%s | اشتري صح</title>\n'
        '<meta name="description" content="%s">\n'
        '<link rel="canonical" href="%s">\n'
        '<meta name="theme-color" content="#0b6e4f">\n'
        '<meta property="og:type" content="%s"><meta property="og:title" content="%s | اشتري صح">'
        '<meta property="og:description" content="%s"><meta property="og:url" content="%s">'
        '<meta property="og:image" content="%s/og.png"><meta property="og:locale" content="ar_EG">'
        '<meta property="og:site_name" content="اشتري صح">\n'
        '<link rel="stylesheet" href="../style.css?v=12">\n'
        '<script type="application/ld+json">%s</script>\n'
        '<script type="application/ld+json">%s</script>\n'
        '</head>' % (t, d, canonical, 'article' if kind == 'article' else 'website', t, d, canonical,
                     SITE, json.dumps(ld, ensure_ascii=False), json.dumps(ld_crumb, ensure_ascii=False))
    )


def others(post, all_posts):
    rest = [p for p in all_posts if p['slug'] != post['slug']][:6]
    items = ''.join('<a href="%s.html">%s</a>' % (p['slug'], html.escape(p['title'])) for p in rest)
    return ('<div class="sec-h"><h2>مقالات تانية</h2></div><div class="pstrip">%s'
            '<a href="./">كل المقالات</a></div>' % items)


def post_page(post, all_posts, header, footer):
    crumb = ('<span class="meta"><a href="../index.html">الرئيسية</a> / <a href="./">المدونة</a> / %s</span>'
             % html.escape(post['labels'][0] if post['labels'] else 'مقال'))
    cta = ('<div class="pbx"><p class="plab">القايمة كاملة بالسعر والتاريخ</p>'
           '<p class="psrc">كل موديل في المقال ده له صفحة في القسم، والسعر فيها بتاريخ قراءته.</p>'
           '<a class="pbtn" href="..%s">%s على الموقع</a></div>'
           % (post['section_url'], html.escape(post['labels'][0] if post['labels'] else 'القسم')))
    body = (
        head(post['title'], post['desc'], post['url']) +
        to_depth1(header) +
        '<div class="wrap"><div class="simple">' + crumb +
        '<h1>%s</h1>' % html.escape(post['title']) +
        '<div class="meta">بقلم %s | نُشر %s</div>' % (AUTHOR, '1 يناير 2027') +
        rel_body(post['body']) +
        cta + others(post, all_posts) +
        '</div></div>' +
        to_depth1(footer) + '</body></html>\n'
    )
    return body


def index_page(all_posts, header, footer):
    title = 'مدونة اشتري صح: أسعار مقروءة بتاريخها'
    desc = ('كل مقال هنا بيجمع أسعار قسم واحد من الموقع، وكل سعر مكتوب جنبه التاريخ اللي اتقرأ فيه '
            'عشان تعرف بنفسك إذا كان لسه قريب ولا الدنيا اتغيرت قبل ما تدفع.')
    items = []
    for p in all_posts:
        items.append('<li><h2><a href="%s.html">%s</a></h2><p>%s</p>'
                     '<p class="updline">القسم: <a href="..%s">%s</a></p></li>'
                     % (p['slug'], html.escape(p['title']), html.escape(p['desc']),
                        p['section_url'], html.escape(p['labels'][0] if p['labels'] else p['section'])))
    body = (
        head(title, desc, SITE + '/blog/', kind='blog') +
        to_depth1(header) +
        '<div class="wrap"><div class="simple">'
        '<span class="meta"><a href="../index.html">الرئيسية</a> / المدونة</span>'
        '<h1>مدونة اشتري صح</h1>'
        '<p class="sub">كل مقال بيجمع أسعار قسم واحد، وكل سعر جنبه تاريخ قراءته. '
        'الأسعار بتتغير عند المتاجر، فالسعر اللي بتحسم بيه هو اللي هتلاقيه يوم الشراء.</p>'
        '<ul class="bloglist">' + ''.join(items) + '</ul>'
        '</div></div>' + to_depth1(footer) + '</body></html>\n'
    )
    return body, title, desc


def section_block(all_posts):
    by = {}
    for p in all_posts:
        by.setdefault(p['section'], []).append(p)
    return by


def main():
    all_posts = posts()
    header, footer = shell()
    changed = 0
    os.makedirs('blog', exist_ok=True)
    for p in all_posts:
        path = 'blog/%s.html' % p['slug']
        out = post_page(p, all_posts, header, footer)
        old = open(path, encoding='utf-8').read() if os.path.exists(path) else ''
        if old != out:
            changed += 1
            if APPLY:
                open(path, 'w', encoding='utf-8').write(out)
    idx, title, desc = index_page(all_posts, header, footer)
    old = open('blog/index.html', encoding='utf-8').read() if os.path.exists('blog/index.html') else ''
    if old != idx:
        changed += 1
        if APPLY:
            open('blog/index.html', 'w', encoding='utf-8').write(idx)

    # «من المدونة» on the section page each article belongs to
    by = section_block(all_posts)
    touched = 0
    for section, items in by.items():
        path = 'prices/%s/index.html' % section
        if not os.path.exists(path):
            print('section page missing: %s' % path)
            continue
        s = open(path, encoding='utf-8').read()
        s2 = re.sub(r'%s.*?%s' % (re.escape(OPEN), re.escape(CLOSE)), '', s, flags=re.S)
        links = ''.join('<a href="/blog/%s.html">%s</a>' % (p['slug'], html.escape(p['title'])) for p in items)
        block = ('%s<div class="sec-h"><h2>من المدونة</h2></div><div class="pstrip">%s'
                 '<a href="/blog/">كل المقالات</a></div>%s' % (OPEN, links, CLOSE))
        m = re.search(r'</h1>', s2)
        if not m:
            print('no h1 in %s' % path)
            continue
        s3 = s2[:m.end()] + block + s2[m.end():]
        if s3 != s:
            touched += 1
            if APPLY:
                open(path, 'w', encoding='utf-8').write(s3)
    print('blog: %d posts · %d section pages · %d files %s'
          % (len(all_posts), len(by), changed + touched, 'written' if APPLY else '[dry]'))


if __name__ == '__main__':
    main()
