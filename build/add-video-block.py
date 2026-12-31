#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Put the channel's matching Short inside the page it belongs to.

The channel has 14 videos on the same subjects as the site and the site showed none of them.
Each block is a thumbnail, not a player: the page loads one small image, and the YouTube player
(privacy-enhanced, youtube-nocookie) is only created when the reader taps. That keeps the page
fast on a phone and keeps Google's cookies off a page nobody asked to watch a video on.

Shorts are vertical, so the frame is 9:16, not the wide 16:9 a normal embed would leave with
two empty bars.

Only videos whose numbers match the page go in here; a video that quotes an old price next to a
table of new prices is a contradiction the reader sees before any caption.

    python3 build/add-video-block.py [--apply]
"""
import glob, json, os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
START = '<!-- video:start -->'
END = '<!-- video:end -->'

# page -> (video id, one line above the player)
# Only a public video goes on a page: a private one renders «This video is private» to the
# reader. Checked with oEmbed on 18 Dec 2026 — 200 means public, 403 means private:
#   public  c9kO7bquV6Q, tynMRu9psDg
#   public  lm5ET44Myl0 (checked 20 Dec), FC10nUy4-dM (oEmbed 200, 20 Dec 14:44)
#   private 84-_5msUtRA (camera),
#           NAQWs598oqQ (coffee grinder), kmywEATlR5M (UPS)
# The five private ones go in as soon as they are published — same block, nothing else to change.
VIDEOS = {
    # a long video is 16:9: a 9:16 frame would put black bars down both sides of it
    'prices/monitors/samsung-odyssey-g55c-27-2b.html': ('2GxGNOxt7OE', 'شوف المقارنة دي بالفيديو', None, 'wide'),
    'prices/monitors/lenovo-legion-27-10-2b.html': ('2GxGNOxt7OE', 'شوف المقارنة دي بالفيديو', None, 'wide'),
    'prices/monitors/lenovo-legion-25-10-2b.html': ('2GxGNOxt7OE', 'شوف المقارنة دي بالفيديو', None, 'wide'),
    'c26.html': ('c9kO7bquV6Q', 'شوف المقارنة دي بالفيديو', None),
    # the long monitors video, published 21 Dec 7:00 PM, sits where the pulled Short was: the
    # page compares exactly these three screens and now carries the same three reads
    # c98.html: the video names the monitors at 8,449, and the page's Samsung G5 is 7,999 after
    # the 31 Dec browser re-read. A video that quotes another price is not this page's video
    # (main's rule: same models, same figures), so it comes off until it is re-made.

    # c98.html: the monitors Short (tynMRu9psDg) was pulled on 20 Dec — it shows 8,849 read
    # 17 Dec while the page moved to 8,999 read 20 Dec. The new long goes here once it is out.
    'prices/routers/index.html': ('lm5ET44Myl0', 'الواي فاي بيقطع في آخر أوضة؟ نصيحة المِش', None),
    'prices/printers/index.html': ('FC10nUy4-dM', 'دوبلكس طباعة مش دوبلكس سكان: شوف الفيديو',
                                   'الفيديو بيشرح الفرق بمثال من براذر، والقاعدة تنطبق على أي طابعة.'),
}

# Waiting for their publish time, with the page each one actually belongs on. A video goes only
# where the page is about the same thing: the mesh short belongs to the routers section, not to a
# two-router comparison; the duplex short's examples are Brother, so it sits on the printers
# section as general advice with that said in the line above it.
#   lm5ET44Myl0 19 Dec -> prices/routers/index.html (the section that has the Deco X10 mesh)
#   FC10nUy4-dM 20 Dec -> prices/printers/index.html (with a context line)
#   84-_5msUtRA 21 Dec -> c80.html (night colour: the page is about exactly that)
#   NAQWs598oqQ 22 Dec -> no matching page: the site has espresso machines, not grinders
#   kmywEATlR5M 23 Dec -> no matching page: nothing on the site is about a UPS
# The last two stay off the site until a page about them exists. A page with no video is
# cleaner than a page with a video about something else.

# The figures a video says out loud on screen. A thumbnail and a voice track move faster than a
# price table, so before the block goes in, every figure the video shows has to still be on the
# page. If a price moved, the block comes out instead of sitting next to a contradiction.
FIGURES = {
    'c26.html': ['14,760', '14,240'],
    # the numbers the long monitors video says out loud, sent by main on 21 Dec and checked
    # against each page: 8,449 / 8,849 / 9,099
    'prices/monitors/samsung-odyssey-g55c-27-2b.html': ['8,449'],
    'prices/monitors/lenovo-legion-27-10-2b.html': ['8,849'],
    'prices/monitors/lenovo-legion-25-10-2b.html': ['9,099'],
    'c98.html': ['7,999', '8,849', '9,099'],
}

CSS = ('<style>.vblock{margin:22px 0}.vblock h2{font-size:1.05rem;margin:0 0 10px}'
       '.vthumb{display:block;position:relative;width:min(100%,260px);aspect-ratio:9/16;'
       'border-radius:14px;overflow:hidden;background:#000;text-decoration:none}'
       '.vthumb img{width:100%;height:100%;object-fit:cover;display:block}'
       '.vthumb .vplay{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;'
       'font-size:2rem;color:#fff;text-shadow:0 2px 10px rgba(0,0,0,.6);background:rgba(0,0,0,.18)}'
       '.vframe{width:min(100%,260px);aspect-ratio:9/16;border:0;border-radius:14px}</style>')


def block(vid, line, context=None, shape=None):
    # oar2 is the frame at the video's own aspect ratio: hqdefault is 4:3 and leaves bars
    # top and bottom of a 9:16 frame, so a Short looks padded before anyone taps it
    wide = shape == 'wide'
    # maxresdefault is not there for every upload: a missing one renders as YouTube's grey
    # placeholder. hqdefault always exists, and object-fit:cover crops it to the 16:9 frame.
    thumb = 'https://i.ytimg.com/vi/%s/%s.jpg' % (vid, 'hqdefault' if wide else 'oar2')
    embed = ('https://www.youtube-nocookie.com/embed/%s?autoplay=1&rel=0' % vid)
    note = '<p class="vnote">%s</p>' % context if context else ''
    body = ('<a class="vthumb" href="https://www.youtube.com/watch?v=%s" data-embed="%s" '
            'aria-label="%s"><img src="%s" alt="" width="260" height="462" loading="lazy" '
            'decoding="async"><span class="vplay">▶</span></a></div>'
            '<script>(function(){var a=document.currentScript.previousElementSibling'
            '.querySelector(".vthumb");if(!a)return;a.addEventListener("click",function(e){'
            'e.preventDefault();var f=document.createElement("iframe");f.className="vframe";'
            'f.src=a.dataset.embed;f.title=a.getAttribute("aria-label")||"فيديو";'
            'f.allow="accelerometer;autoplay;encrypted-media;gyroscope;picture-in-picture";'
            'f.allowFullscreen=true;f.loading="lazy";a.replaceWith(f);});})();</script>'
            % (vid, embed, line, thumb))
    out = START + CSS + '<div class="vblock"><h2>%s</h2>' % line + note + body + END
    if wide:
        # a wide player and a wide thumbnail, in place of the Short's 9:16 frame
        out = out.replace('class="vthumb"', 'class="vthumb wide"').replace(
            'class="vframe"', 'class="vframe wide"')
        out = out.replace('width="260" height="462"', 'width="480" height="270"')
        out = out.replace('.vblock{margin:22px 0}',
                          '.vblock{margin:22px 0}.vthumb.wide{width:min(100%,480px);aspect-ratio:16/9}'
                          '.vframe.wide{width:min(100%,480px);aspect-ratio:16/9}')
    return out


def anchor_index(t):
    """Right under «الخلاصة السريعة»: the verdict first, then the video of the same comparison."""
    a = re.search(r'<p class="sub answer">.*?</p>', t, re.S)
    if a:
        return a.end()  # a section index: right under its own answer line
    a = re.search(r'<p class="sub readline">.*?</p>', t, re.S)
    if a:
        return a.end()  # a price index: under the line that says what the prices are and when read
    # a product page has no verdict block: the video goes under the price box, so the price
    # and its read date stay the first thing on the page
    b = re.search(r'<div class="pbx"[^>]*>.*?</div>\s*(?:<!--history:start-->.*?<!--history:end-->)?', t, re.S)
    if b:
        return b.end()
    m = re.search(r'<div class="verdict">', t)
    if not m:
        return None
    end = t.find('</div>', t.find('</ul>', m.end()))
    return end + len('</div>') if end > 0 else None


# the map is the truth: a page in it gets a block, a page outside it never gets one.
# (main, 25 Dec) A second list inside this file is how four pages were assigned a video and
# never carried it.
VIDEOS = {}
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'page-videos.json'), encoding='utf-8') as _fh:
    for _page, _spec in json.load(_fh).items():
        VIDEOS[_page] = (_spec['vid'], _spec['line'], _spec.get('note'), _spec.get('shape'))


def main():
    done = 0
    # a page that is no longer assigned a video loses its block, so the page never keeps a
    # player for a video that was pulled or made private
    # every page that carries a block and is no longer assigned a video, not a hand-kept list:
    # c98.html kept the monitors Short after its figures stopped matching the page
    holders = []
    for path in glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True):
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        if rel.startswith(('build/', 'img/')):
            continue
        if START in open(path, encoding='utf-8', errors='replace').read():
            holders.append(rel)
    for rel in holders:
        path = os.path.join(ROOT, rel)
        if rel in VIDEOS or not os.path.exists(path):
            continue
        t = open(path, encoding='utf-8').read()
        if START in t:
            t = re.sub(re.escape(START) + '.*?' + re.escape(END), '', t, flags=re.S)
            if APPLY:
                open(path, 'w', encoding='utf-8').write(t)
            print('%s: block removed' % rel)
    for rel, spec in VIDEOS.items():
        vid, line, context = spec[0], spec[1], spec[2]
        shape = spec[3] if len(spec) > 3 else None
        path = os.path.join(ROOT, rel)
        if not os.path.exists(path):
            print('missing page', rel)
            continue
        t = open(path, encoding='utf-8').read()
        missing = [f for f in FIGURES.get(rel, []) if f not in t]
        if missing:
            print('%s: video pulled, the page no longer shows %s' % (rel, ', '.join(missing)))
            if START in t:
                t2 = re.sub(re.escape(START) + '.*?' + re.escape(END), '', t, flags=re.S)
                if APPLY:
                    open(path, 'w', encoding='utf-8').write(t2)
            continue
        b = block(vid, line, context, shape)
        if START in t:
            t = re.sub(re.escape(START) + '.*?' + re.escape(END), '', t, flags=re.S)
        if True:
            i = anchor_index(t)
            if i is None:
                h1 = re.search(r'</h1>', t)
                i = h1.end() if h1 else None
            if i is None:
                print('%s: no place to put it' % rel)
                continue
            t = t[:i] + b + t[i:]
        if APPLY:
            open(path, 'w', encoding='utf-8').write(t)
        done += 1
        print('%s: %s' % (rel, vid))
    print('video blocks: %d %s' % (done, 'written' if APPLY else '[dry]'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
