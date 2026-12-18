import re, html, json, os, subprocess, sys
import os as _os
ROOT = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))

TSV = ROOT + '/build/data/prices/2026-12-07.tsv'
CACHE = os.environ.get('SPEC_CACHE') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '.cache', 'sam')
os.makedirs(CACHE, exist_ok=True)
os.makedirs(CACHE, exist_ok=True)
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36'


def fetch(url):
    name = re.sub(r'[^A-Za-z0-9]+', '_', url.split('/smartphones/')[-1])[:120] + '.html'
    path = os.path.join(CACHE, name)
    if not os.path.exists(path) or os.path.getsize(path) < 100000:
        subprocess.run(['curl', '-sS', '-A', UA, url, '-o', path], check=False)
    return open(path, encoding='utf-8', errors='ignore').read()


def spec_lines(s):
    i = s.find('توسيع الكل')
    if i < 0:
        return []
    seg = s[i:i + 120000]
    txt = html.unescape(re.sub('<[^>]+>', '\n', seg))
    lines = [l.strip() for l in txt.split('\n') if l.strip()]
    out = []
    for l in lines:
        if l.startswith('/*') or 'function ' in l or l.startswith('{"@type"'):
            break
        out.append(l)
    return out


def pick(lines, label, offset=1):
    for i, l in enumerate(lines):
        if l == label and i + offset < len(lines):
            return lines[i + offset]
    return None


def find_label(lines, needle):
    for i, l in enumerate(lines):
        if needle in l and i + 1 < len(lines):
            return lines[i + 1]
    return None


def parse(url, model, price):
    s = fetch(url)
    lines = spec_lines(s)
    d = {'model': model, 'price': price, 'url': url}
    d['weight'] = pick(lines, 'الوزن (جم)')
    d['battery'] = pick(lines, 'قدرة البطارية (مللي أمبير/ساعة، نموذجية)')
    d['video_hours'] = find_label(lines, 'وقت تشغيل الفيديو')
    d['screen'] = pick(lines, 'الحجم (الشاشة الرئيسية)')
    d['res'] = pick(lines, 'الدقة (الشاشة الرئيسية)')
    d['tech'] = pick(lines, 'التكنولوجيا (الشاشة الرئيسية)')
    d['hz'] = pick(lines, 'معدل التحديث الأقصى (الشاشة الرئيسية)')
    d['rear'] = pick(lines, 'الكاميرا الخلفية - الدقة (متعددة)') or find_label(lines, 'الكاميرا الخلفية')
    d['front'] = pick(lines, 'الكاميرا الأمامية - الدقة')
    d['ois'] = pick(lines, 'الكاميرا الخلفية – مثبت الصورة بصرياً')
    d['cpu'] = pick(lines, 'سرعة وحدة المعالجة المركزية')
    d['cores'] = pick(lines, 'نوع وحدة المعالجة المركزية')
    d['updates'] = find_label(lines, 'فترة تحديث البرمجيات')
    d['dims'] = find_label(lines, 'الأبعاد (ارتفاع')
    ip = None
    for i, l in enumerate(lines):
        if re.search(r'IP\d\d', l):
            ip = l
            break
    d['ip'] = ip
    d['spec_lines'] = len(lines)
    return d


def main():
    rows = []
    for line in open(TSV, encoding='utf-8'):
        parts = line.rstrip('\n').split('\t')
        if len(parts) < 6:
            continue
        rows.append(parts)
    out = []
    for store, model, domain, price, read_at, url in rows:
        try:
            d = parse(url, model, price)
        except Exception as e:
            d = {'model': model, 'price': price, 'url': url, 'error': str(e)}
        d['read_at'] = read_at
        out.append(d)
        print(json.dumps(d, ensure_ascii=False)[:400])
    json.dump(out, open(ROOT + '/build/data/samsung-specs.json', 'w'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
