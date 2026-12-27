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

# a cached result is a stale result: a gate that reports a failure for a file already fixed
# sends the next run chasing a defect that is not there. Start clean unless resuming.
if '--resume' not in sys.argv and os.path.exists(RES):
    open(RES, 'w').close()
budget = float(sys.argv[sys.argv.index('--budget') + 1]) if '--budget' in sys.argv else 100.0
done = {}
if os.path.exists(RES):
    for line in open(RES, encoding='utf-8'):
        if line.strip():
            r = json.loads(line)
            # a result for a script that has changed since is not a result: the fix is in the
            # file and the cached verdict is about the old code
            script = r.get('script')
            if script and os.path.exists(os.path.join(ROOT, script)) and \
                    os.path.getmtime(os.path.join(ROOT, script)) > r.get('at', 0):
                continue
            done[r['label']] = r

# phase 1 first: the writers, in the order finish.py records. A gate list that skips them
# reads a tree the build has not finished writing.
for label, command in fin.present(fin.WRITERS):
    p = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
    if p.returncode != 0:
        print('%-34s FAILED (writer)' % label, flush=True)
        sys.exit(1)
gates = fin.present(fin.GATES)
start = time.time()
for label, command in gates:
    if label in done:
        continue
    if time.time() - start > budget:
        break
    p = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
    tail = (p.stdout or p.stderr or '').strip().splitlines()
    script = command[0][len('build/'):] if command and command[0].startswith('build/') else None
    rec = {'label': label, 'rc': p.returncode, 'tail': tail[-1][:200] if tail else '',
           'script': script, 'at': time.time()}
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
# a complete, green run stamps the exact tree it measured. Publishing checks the stamp against
# the tree being pushed, so a tree that never passed all gates cannot be published — not by
# accident, and not by publishing a copy that was green earlier.
STAMP = os.path.join(ROOT, '.gate-stamp.json')
if not bad and not left:
    tree = subprocess.run(['git', 'rev-parse', 'HEAD^{tree}'], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(['git', 'status', '--porcelain'], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    with open(STAMP, 'w', encoding='utf-8') as f:
        json.dump({'tree': tree, 'at': time.time(), 'gates': len(gates), 'clean': not dirty}, f)
    print('stamped: %d gates green on tree %s%s' % (len(gates), tree[:12], '' if not dirty else ' (working tree has uncommitted changes — the stamp does not cover them)'))

sys.exit(1 if bad else 0)
