#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Draw one neutral picture per category for the general-guide cards.

A guide card that names no brand must not carry a photo of some other brand's product:
the reader takes the picture for the example. So every guide card gets a drawing in the
site's own colours instead, one shape per category, generated here so it can be changed
in one place. Model cards are not touched — they keep real product photos.

    python3 build/make-guide-icons.py
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'img', 'guide')
INK, MUT, BG, ACC, LINE = '#16202b', '#5b6773', '#f4f2ec', '#0b6e4f', '#e4e0d6'
LABELS = {'toaster': 'توستر', 'fridge': 'ثلاجة', 'router': 'راوتر', 'keyboard': 'كيبورد', 'coffee': 'ماكينة قهوة', 'vacuum': 'مكنسة', 'air-purifier': 'منقي هواء', 'ups': 'يو بي إس', 'tablet': 'تابلت', 'adapter': 'محول USB-C', 'lamp': 'إضاءة مكتب', 'iron': 'مكواة', 'tv': 'تلفزيون', 'phone': 'موبايل', 'laptop': 'لابتوب', 'kettle': 'غلاية', 'microwave': 'ميكروويف', 'airfryer': 'قلاية هوائية', 'fan': 'مروحة', 'heater': 'دفاية', 'water-filter': 'فلتر مياه', 'hood': 'شفاط مطبخ', 'camera': 'كاميرا مراقبة', 'powerbank': 'باور بانك', 'charger': 'شاحن', 'memory': 'كارت ذاكرة', 'mouse': 'ماوس', 'headset': 'هيدست', 'watch': 'ساعة ذكية', 'shaver': 'ماكينة حلاقة', 'trimmer': 'ماكينة تشذيب', 'hairdryer': 'مجفف شعر', 'epilator': 'جهاز إزالة الشعر', 'sterilizer': 'معقم رضّاعات', 'blanket': 'بطانية كهربائية', 'baby-monitor': 'جهاز مراقبة الطفل', 'speaker': 'سماعة'}

# each shape is drawn in a 200x200 box, stroked in ink with an accent detail
SHAPES = {
    'tv': '<rect x="30" y="55" width="140" height="90" rx="8"/><path d="M70 165h60M100 145v20"/><path d="M45 75h110" stroke="%s"/>' % ACC,
    'phone': '<rect x="66" y="30" width="68" height="140" rx="12"/><path d="M88 42h24"/><circle cx="100" cy="156" r="4" fill="%s" stroke="none"/>' % ACC,
    'laptop': '<rect x="40" y="55" width="120" height="80" rx="6"/><path d="M25 150h150l-12 -15H37z"/>',
    'kettle': '<path d="M70 80h60l10 70a20 20 0 0 1-20 20H80a20 20 0 0 1-20-20z"/><path d="M70 80c0-15 60-15 60 0"/><path d="M130 95l25 20"/><path d="M80 115h40" stroke="%s"/>' % ACC,
    'microwave': '<rect x="30" y="60" width="140" height="85" rx="8"/><rect x="45" y="75" width="80" height="55" rx="4"/><circle cx="145" cy="90" r="8"/><path d="M140 115h12" stroke="%s"/>' % ACC,
    'airfryer': '<path d="M62 55h76a14 14 0 0 1 14 14v76a14 14 0 0 1-14 14H62a14 14 0 0 1-14-14V69a14 14 0 0 1 14-14z"/><path d="M48 95h104"/><rect x="72" y="112" width="56" height="30" rx="6" stroke="%s"/><path d="M88 55c0-14 24-14 24 0"/>' % ACC,
    'fan': '<circle cx="100" cy="100" r="55"/><circle cx="100" cy="100" r="10" fill="%s" stroke="none"/><path d="M100 90c25-10 20-40 0-40s-25 30 0 40M110 100c10 25 40 20 40 0s-30-25-40 0M90 100c-10 25-40 20-40 0s30-25 40 0"/>' % ACC,
    'heater': '<rect x="45" y="70" width="110" height="70" rx="6"/><path d="M60 90v30M80 90v30M100 90v30M120 90v30M140 90v30" stroke="%s"/><path d="M60 155v12M140 155v12"/>' % ACC,
    'water-filter': '<rect x="62" y="35" width="76" height="105" rx="10"/><path d="M62 60h76" stroke="%s"/><path d="M100 140v22h22v14H78v-14h22"/>' % ACC,
    'hood': '<path d="M30 85h140l-25 40H55z"/><path d="M80 125h40v20H80z" stroke="%s"/><path d="M95 20h10v65"/>' % ACC,
    'camera': '<path d="M40 75h35l12-15h26l12 15h35v80H40z"/><circle cx="100" cy="115" r="24"/><circle cx="100" cy="115" r="9" fill="%s" stroke="none"/>' % ACC,
    'powerbank': '<rect x="55" y="45" width="90" height="120" rx="12"/><path d="M90 70l-14 32h18l-8 30 26-38H96z" stroke="%s"/>' % ACC,
    'charger': '<circle cx="100" cy="110" r="45"/><path d="M85 65v-20M115 65v-20"/><path d="M100 95v30" stroke="%s"/>' % ACC,
    'memory': '<rect x="45" y="70" width="110" height="70" rx="6"/><path d="M65 70v-14M85 70v-14M105 70v-14M125 70v-14"/><path d="M60 100h80" stroke="%s"/>' % ACC,
    'mouse': '<path d="M100 45c28 0 45 25 45 55s-17 55-45 55-45-25-45-55 17-55 45-55z"/><path d="M100 45v45" stroke="%s"/><path d="M55 90h90"/>' % ACC,
    'headset': '<path d="M55 115V100a45 45 0 0 1 90 0v15"/><rect x="40" y="110" width="25" height="40" rx="8"/><rect x="135" y="110" width="25" height="40" rx="8"/><path d="M147 150c0 15-20 20-35 20" stroke="%s"/>' % ACC,
    'watch': '<rect x="70" y="65" width="60" height="70" rx="14"/><path d="M82 65V40h36v25M82 135v25h36v-25"/><path d="M100 90v18h14" stroke="%s"/>' % ACC,
    'shaver': '<rect x="75" y="40" width="50" height="60" rx="10"/><path d="M85 100h30l-6 55h-18z"/><path d="M85 60h30" stroke="%s"/>' % ACC,
    'trimmer': '<rect x="80" y="35" width="40" height="70" rx="6"/><path d="M88 105h24l-4 60h-16z"/><path d="M88 50h24M88 62h24" stroke="%s"/>' % ACC,
    'hairdryer': '<path d="M60 70h60a30 30 0 0 1 0 60H60z"/><path d="M60 70v60" /><path d="M120 100h35"/><path d="M75 130l-8 45h26l6-45" stroke="%s"/>' % ACC,
    'epilator': '<rect x="70" y="50" width="60" height="80" rx="14"/><path d="M85 130v35h30v-35"/><path d="M88 75h24M88 90h24" stroke="%s"/>' % ACC,
    'sterilizer': '<path d="M55 85h90v60a15 15 0 0 1-15 15H70a15 15 0 0 1-15-15z"/><path d="M55 85l10-25h70l10 25" /><circle cx="100" cy="120" r="14" stroke="%s"/>' % ACC,
    'blanket': '<rect x="40" y="60" width="120" height="80" rx="10"/><path d="M40 100h120M80 60v80M120 60v80" stroke="%s"/>' % ACC,
    'baby-monitor': '<rect x="45" y="55" width="70" height="90" rx="8"/><circle cx="80" cy="100" r="18"/><path d="M145 80a30 30 0 0 1 0 40M158 65a50 50 0 0 1 0 70" stroke="%s"/>' % ACC,
    'toaster': '<path d="M40 90h120v45a15 15 0 0 1-15 15H55a15 15 0 0 1-15-15z"/><path d="M65 90V70h20v20M115 90V70h20v20" stroke="%s"/><path d="M70 150v15M130 150v15"/>' % ACC,
    'fridge': '<rect x="60" y="35" width="80" height="135" rx="10"/><path d="M60 95h80" stroke="%s"/><path d="M130 60v20M130 115v25"/>' % ACC,
    'router': '<rect x="45" y="105" width="110" height="40" rx="8"/><path d="M75 105V60M125 105V60" stroke="%s"/><circle cx="70" cy="125" r="5" fill="%s" stroke="none"/><circle cx="90" cy="125" r="5" fill="%s" stroke="none"/>' % (ACC, ACC, ACC),
    'keyboard': '<rect x="30" y="80" width="140" height="55" rx="8"/><path d="M50 100h10M75 100h10M100 100h10M125 100h10M60 118h80" stroke="%s"/>' % ACC,
    'coffee': '<path d="M60 70h70v55a25 25 0 0 1-25 25H85a25 25 0 0 1-25-25z"/><path d="M130 85h20a15 15 0 0 1 0 30h-20"/><path d="M75 55c0-12 20-12 20 0M105 55c0-12 20-12 20 0" stroke="%s"/><path d="M55 165h90"/>' % ACC,
    'vacuum': '<circle cx="105" cy="130" r="35"/><path d="M78 108L120 45M120 45h30" stroke="%s"/><path d="M135 45v20h20"/>' % ACC,
    'air-purifier': '<rect x="70" y="40" width="60" height="120" rx="14"/><path d="M85 70h30M85 90h30M85 110h30" stroke="%s"/><path d="M100 130a12 12 0 1 0 0 24 12 12 0 0 0 0-24z"/>' % ACC,
    'ups': '<rect x="55" y="55" width="90" height="90" rx="10"/><path d="M95 75l-18 34h22l-10 28 26-40H93z" stroke="%s"/><path d="M70 145v15M130 145v15"/>' % ACC,
    'tablet': '<rect x="50" y="45" width="100" height="110" rx="10"/><path d="M85 165h30"/><path d="M60 60h80" stroke="%s"/>' % ACC,
    'adapter': '<path d="M80 45h40v30H80z"/><path d="M85 75v35h30V75" stroke="%s"/><rect x="70" y="110" width="60" height="50" rx="8"/><path d="M100 125v20"/>' % ACC,
    'lamp': '<path d="M70 60h60l25 55H45z"/><path d="M100 115v45M70 165h60" stroke="%s"/>' % ACC,
    'iron': '<path d="M50 120h100a20 20 0 0 1-20 20H70a20 20 0 0 1-20-20z"/><path d="M55 120c0-35 20-55 55-55h25v30H85" stroke="%s"/><path d="M40 155h120"/>' % ACC,
    'speaker': '<rect x="60" y="45" width="80" height="115" rx="16"/><circle cx="100" cy="80" r="14"/><circle cx="100" cy="125" r="20" stroke="%s"/>' % ACC,
}

TEMPLATE = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 500" width="800" height="500" '
            'role="img" aria-label="{label}">'
            '<rect width="800" height="500" fill="{bg}"/>'
            '<circle cx="400" cy="250" r="215" fill="#ffffff"/>'
            '<circle cx="400" cy="250" r="215" fill="none" stroke="{line}" stroke-width="3"/>'
            '<g transform="translate(400 250) scale(1.95) translate(-100 -100)" fill="none" '
            'stroke="{ink}" stroke-width="6" stroke-linecap="round" stroke-linejoin="round">{shape}</g>'
            '</svg>\n')


def main():
    os.makedirs(OUT, exist_ok=True)
    for slug, shape in sorted(SHAPES.items()):
        label = LABELS[slug]
        svg = TEMPLATE.format(bg=BG, ink=INK, line=LINE, shape=shape, label=label, mut=MUT)
        with open(os.path.join(OUT, slug + '.svg'), 'w', encoding='utf-8') as f:
            f.write(svg)
    print('%d icons written to img/guide/' % len(SHAPES))


if __name__ == '__main__':
    main()
