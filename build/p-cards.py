import glob, re
import os as _os
ROOT = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
for page in sorted(glob.glob(ROOT + '/p0*.html')) + sorted(glob.glob(ROOT + '/p1*.html')):
    h = open(page, encoding='utf-8').read()
    i = h.find('<div class="speccard"')
    if i < 0:
        continue
    k = h.find('</ul>', i); end = h.find('</div>', k) + 6
    blk = h[i:end]
    note = re.search(r'<p class="sc-note">.*?</p>', blk, re.S)
    if not note:
        print(page, 'no note -> drop whole card'); new = h[:i] + h[end:]
    else:
        new = h[:i] + blk[:blk.find('<ul>')] + note.group(0) + '</div>' + h[end:]
    if new != h:
        open(page, 'w', encoding='utf-8').write(new)
        print(page.split('/')[-1], 'price row removed, note kept')
