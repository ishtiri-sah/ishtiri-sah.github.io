#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Run every gate the build declares, and print one honest line at the end.

The list is not typed here: it is read out of finish.py, so a gate added there is
run the next time this runs. Results are appended to a file so a run can be
resumed across calls when the whole set does not fit in one.

    python3 build/gates.py [--reset] [--budget SECONDS]
"""
import importlib.util, json, os, subprocess, sys, tempfile, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(tempfile.gettempdir(), 'gate-results.jsonl')
spec = importlib.util.spec_from_file_location('finish', os.path.join(ROOT, 'build', 'finish.py'))
fin = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fin)

if '--reset' in sys.argv:
    open(RES, 'w').close()
budget = float(sys.argv[sys.argv.index('--budget') + 1]) if '--budget' in sys.argv else 100.0
done = {}
if os.path.exists(RES):
    for line in open(RES, encoding='utf-8'):
        if line.strip():
            r = json.loads(line)
            done[r['label']] = r

gates = fin.present(fin.GATES)
start = time.time()
for label, command in gates:
    if label in done:
        continue
    if time.time() - start > budget:
        break
    p = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
    tail = (p.stdout or p.stderr or '').strip().splitlines()
    rec = {'label': label, 'rc': p.returncode, 'tail': tail[-1][:200] if tail else ''}
    done[label] = rec
    with open(RES, 'a', encoding='utf-8') as f:
        f.write(json.dumps(rec, ensure_ascii=False) + '\n')
    print('%-34s %s' % (label, 'ok' if rec['rc'] == 0 else 'FAILED'), flush=True)

left = [l for l, _ in gates if l not in done]
bad = [l for l, r in done.items() if r['rc'] != 0]
print('-' * 50)
if left:
    print('البوابات: %d من %d اتشغلت، %d فشلت، %d لسه' % (len(done), len(gates), len(bad), len(left)))
else:
    print('البوابات: %d اتشغلت، %d فشلت' % (len(done), len(bad)))
if bad:
    print('FAILED: ' + ', '.join(sorted(bad)))
    for l in sorted(bad):
        print('  %s: %s' % (l, done[l]['tail']))
sys.exit(1 if bad else 0)
