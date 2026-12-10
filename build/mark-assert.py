import re, glob, html, sys

# dimension -> units whose number is the one the mark ranks
UNIT = {
    'الشاشة': ['بوصة'], 'البطارية': ['يوم', 'شهر', 'ساعة'], 'القدرة': ['واط'],
    'سرعة الشحن': ['واط'], 'الشحن': ['واط'], 'الشفط': ['واط'],
    'الخزان': ['مللي'], 'خزان المية': ['مللي'], 'الوعاء': ['لتر'],
    'السرعة': ['ميجا/ث'], 'البخار': ['جرام'], 'التحميص': ['درجات'],
    'درجات التحميص': ['درجات'], 'الدقة': ['DPI'], 'دقة التتبع': ['DPI'],
    'السعة': ['لتر', 'mAh', 'مللي'],
    'السعر': ['جنيه'], 'الوزن': ['جرام'], 'المعالج': ['جيجاهرتز'], 'تشغيل الفيديو': ['ساعة'],
}

# dimensions where the smaller number is the better one
LOWER = {'السعر', 'الوزن'}
FALLBACK = {'البطارية': ['مللي', 'mAh'], 'السعة': ['mAh', 'مللي']}
BARE_FIRST = {'الكاميرا', 'طرق الطهي'}          # the main number is the first one, units live in the header
COUNTED_BY_HAND = {'الملحقات'}                   # item lists, not figures

COLMAP = {
    'البطارية': ['البطارية', 'البطارية والشحن'], 'الشحن': ['الشحن'], 'سرعة الشحن': ['الشحن'],
    'الشاشة': ['الشاشة'], 'القدرة': ['القدرة'], 'السعة': ['السعة', 'سعة الوعاء'],
    'الكاميرا': ['الكاميرا', 'الكاميرا الخلفية'], 'الخزان': ['خزان المية'],
    'خزان المية': ['خزان المية'], 'الوعاء': ['الوعاء'], 'السرعة': ['السرعة'],
    'البخار': ['البخار'], 'التحميص': ['درجات التحميص'], 'طرق الطهي': ['طرق الطهي'],
    'الدقة': ['دقة التتبع'], 'الشفط': ['قوة الشفط'], 'الملحقات': ['الملحقات'],
    'السعر': ['السعر'], 'الوزن': ['الوزن'], 'المعالج': ['المعالج'],
    'تشغيل الفيديو': ['تشغيل الفيديو'], 'المساحة': ['المساحة'],
    'الدعم': ['الدعم'], 'الشبكة': ['الشبكة'],
}

MONTHS = {'يناير': 1, 'فبراير': 2, 'مارس': 3, 'أبريل': 4, 'مايو': 5, 'يونيو': 6,
          'يوليو': 7, 'أغسطس': 8, 'سبتمبر': 9, 'أكتوبر': 10, 'نوفمبر': 11, 'ديسمبر': 12}

# Rows the numbers cannot settle alone: an item count that lives in the card rather than the
# table, or a cell whose figures need the front camera to break a rear-camera tie.
EXPECT = {
    ('c15.html', 'بوش MultiTalent 3 MCM3421M', 'الملحقات'): 'الأقوى',    # card names five items
    ('c15.html', 'براون PurEase FP3131WH', 'الملحقات'): '—',             # no count published
    ('c15.html', 'فيليبس 3000 Series HR7301/90', 'الملحقات'): 'الأضعف',  # four against Bosch's five
    ('c12.html', 'براون HD 2.2', 'الملحقات'): 'الأقوى',                  # diffuser + nozzle
    ('c12.html', 'فيليبس HP8230', 'الملحقات'): 'الأضعف',                 # nozzle only
    ('c12.html', 'براون HD 585', 'الملحقات'): 'الأقوى',                  # nozzle + diffuser
    ('c19.html', 'فيليبس Viva HD2650/91', 'الملحقات'): 'الأقوى',         # rack + crumb tray
    ('c19.html', 'براون Breakfast 1 HT1010WH', 'الملحقات'): 'الأضعف',    # crumb tray only
    ('c19.html', 'بوش MyMoment TAT3M123', 'الملحقات'): 'الأقوى',         # removable rack + tray
    ('c20.html', 'سامسونج جالكسي A56 5G', 'الكاميرا'): 'الأضعف',         # 50+12+5, 12 front
    ('c20.html', 'هونر 600', 'الكاميرا'): 'الأقوى',                      # 200+12, 50 front
    ('c20.html', 'أوبو Reno16 F 5G', 'الكاميرا'): 'بين الاتنين',         # 50+50+8, 50 front
    ('c07.html', 'سامسونج جالكسي A07، 4/64', 'الكاميرا'): 'الأقوى',      # 50+2, 8 front
    ('c07.html', 'ريلمي C61، 4/128', 'الكاميرا'): 'بين الاتنين',         # 50, 5 front
    ('c07.html', 'ريلمي Note 60، 4/128', 'الكاميرا'): 'الأضعف',          # 32
    ('c23.html', 'سامسونج جالاكسي A37 5G، 12/256', 'الكاميرا'): 'الأقوى',   # 50+8+5
    ('c23.html', 'سامسونج جالاكسي A26 5G، 8/256', 'الكاميرا'): 'بين الاتنين',  # 50+8+2
    ('c23.html', 'سامسونج جالاكسي A17، 8/256', 'الكاميرا'): 'الأضعف',       # 50+5+2
    ('c26.html', 'سامسونج جالاكسي A18، 4/128', 'الكاميرا'): 'الأقوى',       # 50+5+2, 13 front
    ('c26.html', 'سامسونج جالاكسي A08، 6/128', 'الكاميرا'): 'الأضعف',       # 50+2, 8 front
    ('c26.html', 'سامسونج جالاكسي A07، 6/128', 'الكاميرا'): 'الأضعف',       # 50+2, 8 front
}

UNPUBLISHED = ('مش معلن', 'مش معلنة', 'مش مذكور', 'مش مذكورة')


def nums_for(cell, units):
    out = []
    for u in units:
        for m in re.finditer(r'(\d[\d,\.]*)\s*' + re.escape(u), cell):
            try:
                out.append(float(m.group(1).replace(',', '')))
            except ValueError:
                pass
    return out


def val(cell, dim):
    if not cell:
        return None
    if any(w in cell for w in UNPUBLISHED) and not re.search(r'\d', cell.split('مش')[0]):
        return None
    if dim in COUNTED_BY_HAND:
        return None
    if dim == 'المساحة':
        m = re.search(r'(\d+)\s*/\s*(\d+)', cell)
        return (int(m.group(1)), int(m.group(2))) if m else None
    if dim == 'الدعم':
        m = re.search(r'([\u0600-\u06FF]+)\s*(\d{4})', cell)
        if m and m.group(1) in MONTHS:
            return (int(m.group(2)), MONTHS[m.group(1)])
        return None
    if dim == 'الشبكة':
        if '5G' in cell:
            return 5
        if '4G' in cell:
            return 4
        return None
    if dim == 'السرعة':
        ns = [float(x.replace(',', '')) for x in re.findall(r'(\d[\d,\.]*)', cell)
              if x.replace(',', '').replace('.', '').isdigit()]
        return max(ns) if ns else None
    if dim in BARE_FIRST:
        m = re.search(r'(\d[\d,\.]*)', cell)
        return float(m.group(1).replace(',', '')) if m else None
    ns = nums_for(cell, UNIT.get(dim, []))
    if ns:
        return ns[0]
    fb = nums_for(cell, FALLBACK.get(dim, []))
    if fb:
        return max(fb)
    m = re.search(r'(\d[\d,\.]*)', cell)
    return float(m.group(1).replace(',', '')) if m else None


fails, checked, overrides = [], 0, 0


def judge(f, name, dim, cur, cell, v, hi, lo, pub):
    """One mark against the figure its own row publishes."""
    global checked, overrides
    checked += 1
    if (f, name, dim) in EXPECT:
        overrides += 1
        want = EXPECT[(f, name, dim)]
        if cur != want:
            fails.append((f, name, dim, 'override', want, cur))
        return
    if cur == '—' and v is not None:
        fails.append((f, name, dim, 'dash but table publishes', cell[:40], v))
        return
    if cur != '—' and v is None:
        fails.append((f, name, dim, 'mark but table publishes nothing', cell[:40], cur))
        return
    if v is None or len(pub) < 2:
        return
    if hi == lo:
        want = cur
    elif v == hi:
        want = 'الأقوى'
    elif v == lo:
        want = 'الأضعف'
    else:
        want = 'بين الاتنين'
    if cur != want:
        fails.append((f, name, dim, cell[:40], v, cur, want))


def extremes(pub, dim):
    if not pub:
        return None, None
    return (min(pub), max(pub)) if dim in LOWER else (max(pub), min(pub))


for f in sorted(glob.glob('c*.html')):
    s = open(f, encoding='utf-8').read()
    if 'class="mk' not in s:
        continue
    mt = re.search(r'<table class="cmp">(.*?)</table>', s, flags=re.S)
    if not mt:
        continue
    t = mt.group(1)
    heads = [html.unescape(x).strip() for x in re.findall(r'<th>([^<]*)</th>', t)]
    trs = []
    for r in re.findall(r'<tr>(.*?)</tr>', t, flags=re.S):
        c = [html.unescape(re.sub('<[^>]+>', '', x)).strip()
             for x in re.findall(r'<td[^>]*>(.*?)</td>', r, flags=re.S)]
        if c:
            trs.append(c)
    bl = []
    for mm in re.finditer(r'<div class="model-h">(.*?)</section>', s, flags=re.S):
        b = mm.group(0)
        nm = re.search(r'<h3>([^<]*)</h3>', b).group(1)
        marks = [(x[0], x[2]) for x in
                 re.findall(r'<span>([^<]*)</span><span class="mk (\w+)">([^<]*)</span>', b)]
        bl.append((nm, marks))
    if not bl:
        continue
    dims = [d for d, _ in bl[0][1]]

    if heads and heads[0] == 'البند':
        # transposed table: one row per dimension, one column per model
        models = heads[1:]
        if [nm for nm, _ in bl] != models:
            fails.append(('SHAPE-MODELS', f, models, [nm for nm, _ in bl]))
            continue
        mtx = {}
        for r in trs:
            dim = r[0]
            for name, cell in zip(models, r[1:]):
                mtx[(name, dim)] = cell
        for dim in dims:
            if dim not in COLMAP:
                continue
            vals = {name: val(mtx.get((name, dim), ''), dim) for name in models}
            pub = [v for v in vals.values() if v is not None]
            hi, lo = extremes(pub, dim)
            for name, marks in bl:
                cur = dict(marks).get(dim)
                if not cur:
                    continue
                judge(f, name, dim, cur, mtx.get((name, dim), ''), vals[name], hi, lo, pub)
        continue

    # classic table: one row per model, one column per dimension
    if len(bl) != len(trs):
        fails.append(('SHAPE', f, len(bl), len(trs)))
        continue
    for dim in dims:
        cols = COLMAP.get(dim)
        if not cols:
            continue
        col = next((c for c in cols if c in heads), None)
        if not col:
            continue
        ci = heads.index(col)
        vals = [val(r[ci] if ci < len(r) else '', dim) for r in trs]
        pub = [v for v in vals if v is not None]
        hi, lo = extremes(pub, dim)
        for i, (nm, marks) in enumerate(bl):
            cur = dict(marks).get(dim)
            if not cur:
                continue
            judge(f, nm, dim, cur, trs[i][ci] if ci < len(trs[i]) else '', vals[i], hi, lo, pub)

print('rows checked:', checked, '| overrides:', overrides, '| FAILS:', len(fails))
for x in fails:
    print('  ', x)
sys.exit(1 if fails else 0)
