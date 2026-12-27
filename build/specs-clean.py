import re, html, json, glob, os
import os as _os
ROOT = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))

CACHE = os.environ.get('SPEC_CACHE') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '.cache', 'sam')
os.makedirs(CACHE, exist_ok=True)

MODELS = [
    ('A18',   'galaxy_a_galaxy_a18_light_blue_128gb_sm_a185glbkegy_.html'),
    ('A17',   'galaxy_a_galaxy_a17_light_blue_256gb_sm_a175flbomea_.html'),
    ('A26 5G', 'galaxy_a_galaxy_a26_5g_white_256gb_sm_a266bzwjmea_.html'),
    ('A27 5G', 'galaxy_a_galaxy_a27_5g_black_256gb_sm_a276bzkjmea_.html'),
    ('A37 5G', 'galaxy_a_galaxy_a37_5g_awesome_white_256gb_sm_a376bzwwmea_.html'),
    ('A57 5G', 'galaxy_a_galaxy_a57_5g_awesome_icyblue_512gb_sm_a576blbwmea_.html'),
    ('S26 FE', 'galaxy_s_galaxy_s26_fe_pistachio_256gb_sm_s741blggegy_.html'),
    ('S25 FE', 'galaxy_s_galaxy_s25_fe_white_512gb_sm_s731bzwwmea_.html'),
    ('A07s',  'galaxy_a_galaxy_a07s_light_violet_64gb_sm_a077flvdegy_.html'),
    ('A07',   'galaxy_a_galaxy_a07_light_violet_128gb_sm_a075flvhegy_.html'),
    ('A08',   'galaxy_a_galaxy_a08_dark_blue_128gb_sm_a085fdbhegy_.html'),
    ('A17 5G', 'galaxy_a_galaxy_a17_5g_gray_256gb_sm_a176bzagmea_.html'),
]


def lines_of(path):
    s = open(path, encoding='utf-8', errors='ignore').read()
    i = s.find('توسيع الكل')
    if i < 0:
        return []
    seg = s[i:i + 120000]
    txt = html.unescape(re.sub('<[^>]+>', '\n', seg))
    out = []
    for l in txt.split('\n'):
        l = l.strip().replace('\u2066', '').replace('\u2069', '').replace('\u200e', '').replace('\u200f', '')
        if not l:
            continue
        if l.startswith('/*') or 'function ' in l or l.startswith('{"@type"'):
            break
        out.append(l)
    return out


def after(lines, label, exact=True):
    for i, l in enumerate(lines):
        if (l == label) if exact else (label in l):
            if i + 1 < len(lines):
                return lines[i + 1]
    return None


def extract(name, fn):
    lines = lines_of(os.path.join(CACHE, fn))
    d = {'name': name, 'file': fn}
    d['weight'] = after(lines, 'الوزن (جم)')
    d['battery'] = after(lines, 'قدرة البطارية (مللي أمبير/ساعة، نموذجية)')
    d['video'] = after(lines, 'وقت تشغيل الفيديو', exact=False)
    d['screen'] = after(lines, 'الحجم (الشاشة الرئيسية)')
    d['res'] = after(lines, 'الدقة (الشاشة الرئيسية)')
    d['tech'] = after(lines, 'التكنولوجيا (الشاشة الرئيسية)')
    d['hz'] = after(lines, 'معدل التحديث الأقصى (الشاشة الرئيسية)')
    d['rear'] = after(lines, 'الكاميرا الخلفية - الدقة (متعددة)')
    d['front'] = after(lines, 'الكاميرا الأمامية - الدقة')
    d['ois'] = after(lines, 'الكاميرا الخلفية – مثبت الصورة بصرياً')
    d['cpu'] = after(lines, 'سرعة وحدة المعالجة المركزية')
    d['cores'] = after(lines, 'نوع وحدة المعالجة المركزية')
    d['ram'] = after(lines, 'الذاكرة_(GB)', exact=False)
    d['storage'] = after(lines, 'سعة التخزين (GB)', exact=False)
    d['sd'] = after(lines, 'دعم الذاكرة الخارجية')
    d['nfc'] = after(lines, 'الاتصال قريب المدى')
    d['updates'] = after(lines, 'فترة تحديث البرمجيات (صالح لغاية)')
    d['dims'] = after(lines, 'الأبعاد (ارتفاع', exact=False)
    d['usb'] = after(lines, 'إصدار USB')
    d['bt'] = after(lines, 'إصدار بلوتوث', exact=False)
    d['slow'] = after(lines, 'التصوير بالحركة البطيئة')
    d['vidspec'] = after(lines, 'دقة تسجيل الفيديو')
    return d


def main():
    out = []
    for name, fn in MODELS:
        d = extract(name, fn)
        out.append(d)
    json.dump(out, open(ROOT + '/build/data/specs-clean.json', 'w'), ensure_ascii=False, indent=1)
    keys = ['weight', 'battery', 'video', 'screen', 'res', 'tech', 'hz', 'rear', 'front', 'ois',
            'cpu', 'cores', 'ram', 'storage', 'sd', 'nfc', 'updates']
    for d in out:
        print('==', d['name'])
        for k in keys:
            print('   %-8s %s' % (k, d[k]))


if __name__ == '__main__':
    main()
