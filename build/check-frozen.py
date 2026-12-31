#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The six frozen pages stay byte-for-byte what they were, until the freeze ends.

main, 29 Dec: «تجميد لحد ٥ يناير: صفر تعديل على الموقع، صفر عناوين، صفر سكيما.» A full build
walks every page, so a build rewrites them without anyone deciding to: on 31 Dec one build stage
rewrote four of the six, and nothing failed — the tree simply moved on (main, 31 Dec: "أي شغل
بيكتب ملفات لازم يتأكد بعد الكتابة إن الستة المجمّدة md5 مطابق، ويرجّعهم لو اتغيّروا").

So this is a gate with hands: it compares each frozen page's md5 with the baseline recorded in
build/data/frozen-pages.json and fails on a change, and with --restore it puts the baseline bytes
back from git first. The freeze carries its own end date; once it passes, the gate says so and
stops standing in the way, so nobody has to remember to remove it.

    python3 build/check-frozen.py             # compare
    python3 build/check-frozen.py --restore   # put the baseline bytes back, then compare
"""
import datetime
import hashlib
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'build', 'data', 'frozen-pages.json')


def main():
    restore = '--restore' in sys.argv
    data = json.load(open(DATA, encoding='utf-8'))
    until = datetime.date.fromisoformat(data['until'])
    today = datetime.date.today()
    # main, 31 Dec: «افك التجميد عنهم للشغل المباشر بس». The lift is recorded with its date and
    # reason, so the freeze can end without deleting the record that it once existed. Without
    # this, every finish.py run restored the six pages and silently undid the work on them.
    lifted = data.get('lifted')
    if lifted and datetime.date.fromisoformat(lifted) <= today:
        print('frozen pages: the freeze was lifted on %s (%s)' % (lifted, data.get('lifted_by', '')))
        return 0
    if today > until:
        print('frozen pages: the freeze ended on %s, nothing is held back' % data['until'])
        return 0
    baseline = data.get('baseline')
    faults, restored = [], []
    for rel, want in sorted(data['pages'].items()):
        path = os.path.join(ROOT, rel)
        have = hashlib.md5(open(path, 'rb').read()).hexdigest() if os.path.exists(path) else 'missing'
        if have == want:
            continue
        if restore and baseline:
            blob = subprocess.run(['git', 'show', '%s:%s' % (baseline, rel)], cwd=ROOT,
                                  capture_output=True).stdout
            if blob and hashlib.md5(blob).hexdigest() == want:
                with open(path, 'wb') as f:
                    f.write(blob)
                restored.append(rel)
                continue
        faults.append('%s: %s, baseline %s' % (rel, have[:12], want[:12]))
    for r in restored:
        print('restored ' + r)
    for f in faults:
        print('FAULT ' + f)
    print('frozen pages: %d page(s) held until %s · %d changed · %d restored'
          % (len(data['pages']), data['until'], len(faults), len(restored)))
    if not data['pages']:
        print('FAULT frozen pages: the list is empty, so this run proves nothing')
        return 1
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
