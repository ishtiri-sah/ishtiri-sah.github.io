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
import os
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
#   private lm5ET44Myl0 (WiFi/mesh), FC10nUy4-dM (duplex), 84-_5msUtRA (camera),
#           NAQWs598oqQ (coffee grinder), kmywEATlR5M (UPS)
# The five private ones go in as soon as they are published — same block, nothing else to change.
VIDEOS = {
    'c26.html': ('c9kO7bquV6Q', 'شوف المقارنة دي بالفيديو'),
    'c98.html': ('tynMRu9psDg', 'شوف المقارنة دي بالفيديو'),
}

# The figures a video says out loud on screen. A thumbnail and a voice track move faster than a
# price table, so before the block goes in, every figure the video shows has to still be on the
# page. If a price moved, the block comes out instead of sitting next to a contradiction.
FIGURES = {
    'c26.html': ['14,760', '14,240'],
}

CSS = ('<style>.vblock{margin:22px 0}.vblock h2{font-size:1.05rem;margin:0 0 10px}'
       '.vthumb{display:block;position:relative;width:min(100%,260px);aspect-ratio:9/16;'
       'border-radius:14px;overflow:hidden;background:#000;text-decoration:none}'
       '.vthumb img{width:100%;height:100%;object-fit:cover;display:block}'
       '.vthumb .vplay{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;'
       'font-size:2rem;color:#fff;text-shadow:0 2px 10px rgba(0,0,0,.6);background:rgba(0,0,0,.18)}'
       '.vframe{width:min(100%,260px);aspect-ratio:9/16;border:0;border-radius:14px}</style>')


def block(vid, line):
    # oar2 is the frame at the video's own aspect ratio: hqdefault is 4:3 and leaves bars
    # top and bottom of a 9:16 frame, so a Short looks padded before anyone taps it
    thumb = 'https://i.ytimg.com/vi/%s/oar2.jpg' % vid
    embed = ('https://www.youtube-nocookie.com/embed/%s?autoplay=1&rel=0' % vid)
    return (START + CSS + '<div class="vblock"><h2>%s</h2>'
            '<a class="vthumb" href="https://www.youtube.com/watch?v=%s" data-embed="%s" '
            'aria-label="%s"><img src="%s" alt="" width="260" height="462" loading="lazy" '
            'decoding="async"><span class="vplay">▶</span></a></div>'
            '<script>(function(){var a=document.currentScript.previousElementSibling'
            '.querySelector(".vthumb");if(!a)return;a.addEventListener("click",function(e){'
            'e.preventDefault();var f=document.createElement("iframe");f.className="vframe";'
            'f.src=a.dataset.embed;f.title=a.getAttribute("aria-label")||"فيديو";'
            'f.allow="accelerometer;autoplay;encrypted-media;gyroscope;picture-in-picture";'
            'f.allowFullscreen=true;f.loading="lazy";a.replaceWith(f);});})();</script>'
            % (line, vid, embed, line, thumb) + END)


def anchor_index(t):
    """Right under «الخلاصة السريعة»: the verdict first, then the video of the same comparison."""
    m = re.search(r'<div class="verdict">', t)
    if not m:
        return None
    end = t.find('</div>', t.find('</ul>', m.end()))
    return end + len('</div>') if end > 0 else None


def main():
    done = 0
    # a page that is no longer assigned a video loses its block, so the page never keeps a
    # player for a video that was pulled or made private
    for rel in ('c70.html', 'c69.html', 'c80.html', 'c76.html', 'prices/laptops/index.html'):
        path = os.path.join(ROOT, rel)
        if rel in VIDEOS or not os.path.exists(path):
            continue
        t = open(path, encoding='utf-8').read()
        if START in t:
            t = re.sub(re.escape(START) + '.*?' + re.escape(END), '', t, flags=re.S)
            if APPLY:
                open(path, 'w', encoding='utf-8').write(t)
            print('%s: block removed' % rel)
    for rel, (vid, line) in VIDEOS.items():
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
        b = block(vid, line)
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
