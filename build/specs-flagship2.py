# -*- coding: utf-8 -*-
"""Extract labelled spec values from rendered samsung.com/eg /specs/ pages."""
import re, html, json, sys, glob
import os as _os
ROOT = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))

LAB = {
 'cpu_speed': 'سرعة وحدة المعالجة المركزية',
 'cores': 'نوع وحدة المعالجة المركزية',
 'screen': 'الحجم (الشاشة الرئيسية)',
 'res': 'الدقة (الشاشة الرئيسية)',
 'tech': 'التكنولوجيا (الشاشة الرئيسية)',
 'hz': 'معدل التحديث الأقصى (الشاشة الرئيسية)',
 'rear': 'الكاميرا الخلفية - الدقة (متعددة)',
 'rear_ap': 'الكاميرا الخلفية – فتحة العدسة (متعددة)',
 'zoom': 'كاميرا خلفية (تكبير/تصغير الصورة)',
 'ois': 'الكاميرا الخلفية – مثبت الصورة بصرياً',
 'front': 'الكاميرا الأمامية - الدقة',
 'front_ap': 'الكاميرا الأمامية  – فتحة العدسة',
 'vidspec': 'دقة تسجيل الفيديو',
 'slow': 'التصوير بالحركة البطيئة',
 'ram': 'الذاكرة_(GB)',
 'storage': 'سعة التخزين (GB)',
 'storage_free': 'سعة التخزين المتاحة (GB)',
 'net': 'دعم الشبكة',
 'sim': 'عدد بطاقة SIM',
 'usb': 'إصدار USB',
 'wifi': 'Wi-Fi',
 'bt': 'إصدار بلوتوث',
 'nfc': 'الاتصال قريب',
 'dims': 'الأبعاد (ارتفاع × عرض × عمق، مم)',
 'weight': 'الوزن (جم)',
 'video_play': 'وقت تشغيل الفيديو _ (ساعات)',
 'battery': 'قدرة البطارية (مللي أمبير/ساعة، نموذجية)',
 'battery_removable': 'قابلة للتغيير',
 'support': 'فترة تحديث البرمجيات (صالح لغاية)',
 'dex': 'دعم Samsung DeX',
}

def lines_of(path):
    s = open(path, encoding='utf-8', errors='ignore').read()
    s = re.sub(r'<(script|style)[^>]*>.*?</\1>', '', s, flags=re.S)
    t = html.unescape(re.sub(r'<[^>]+>', '\n', s))
    L = [l.strip() for l in t.split('\n')]
    L = [re.sub(r'[\u2066-\u2069\u200e\u200f]', '', l).strip() for l in L]
    return [l for l in L if l]

def extract(path, name):
    L = lines_of(path)
    st = [i for i, l in enumerate(L) if 'سرعة وحدة المعالجة المركزية' in l]
    if not st:
        return dict(name=name, file=path.split('/')[-1], ERROR='no cpu label')
    st = st[0]
    en = [i for i, l in enumerate(L) if i > st and l.startswith('*')]
    en = en[0] if en else len(L)
    reg = L[st:en]
    out = dict(name=name, file=path.split('/')[-1])
    for k, lab in LAB.items():
        val = None
        for i, l in enumerate(reg):
            if l.startswith(lab) or l == lab:
                if i + 1 < len(reg):
                    val = reg[i + 1]
                break
        out[k] = val
    # model codes shown on the page tabs
    raw = open(path, encoding='utf-8', errors='ignore').read()
    out['tabs'] = re.findall(r'data-model-code="(SM-[A-Z0-9]+)"[^>]*>(?:<[^>]+>)*([^<]{0,40})', raw)[:8]
    return out

if __name__ == '__main__':
    files = [('r-galaxy-s26', 'S26'), ('r-s26u', 'S26 Ultra'), ('r-galaxy-s25-ultra', 'S25 Ultra'),
             ('r-galaxy-z-fold8', 'Z Fold8'), ('r-galaxy-z-fold8-ultra', 'Z Fold8 Ultra')]
    res = []
    for f, n in files:
        r = extract(os.path.join(CACHE, '%s.html' % f), n)
        res.append(r)
        print('=====', n)
        for k in ['cores', 'cpu_speed', 'screen', 'res', 'tech', 'hz', 'rear', 'ois', 'front', 'vidspec', 'slow',
                  'ram', 'storage', 'net', 'usb', 'bt', 'nfc', 'dims', 'weight', 'video_play', 'battery', 'support', 'dex', 'ERROR']:
            if r.get(k) is not None:
                print('   %-12s %s' % (k, str(r[k])[:80]))
    json.dump(res, open(ROOT + '/build/data/specs-flagship.json', 'w'), ensure_ascii=False, indent=1)
    print('\nwrote specs-flagship.json', len(res), 'records')
