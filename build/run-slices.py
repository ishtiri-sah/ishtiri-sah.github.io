#!/usr/bin/env python3
"""Run one build stage in slices small enough to survive an interrupted session.

The full build takes about twenty minutes and this sandbox restarts between
sessions, so a single long process almost never finishes. finish.py already
knows every step of every stage (--list-stages). This driver runs those steps
one at a time, remembers the last one that passed in .slice-state.json, and
stops when its time budget is spent. The next call continues where it left off.

    python3 build/run-slices.py --stage build-hubs --budget 80
    python3 build/run-slices.py --status
"""
import json
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

KNOWN_RED = {'amazon asins': 'amazon.eg is blocked for us and the ASIN record is from 21 Dec 2026 (main, 28 Dec)'}
STATE = os.path.join(ROOT, '.slice-state.json')


def stages():
    out = subprocess.run([sys.executable, 'build/finish.py', '--list-stages'],
                         cwd=ROOT, capture_output=True, text=True).stdout
    data, current = {}, None
    for line in out.splitlines():
        if not line.strip():
            continue
        if not line.startswith(' '):
            current = line.strip()
            data[current] = []
            continue
        if current:
            # a label longer than the 32-char column runs into the command, so split on the
            # command itself rather than on a column
            pos = line.find('build/')
            if pos < 0:
                pos = line.find('/usr')
            if pos > 0:
                label = line[:pos].strip()
                cmd = line[pos:].strip()
                if cmd:
                    data[current].append((label, cmd))
    return data


def load():
    if os.path.exists(STATE):
        try:
            return json.load(open(STATE, encoding='utf-8'))
        except ValueError:
            pass
    return {}


def save(state):
    json.dump(state, open(STATE, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def main():
    args = sys.argv[1:]
    state = load()
    if '--status' in args:
        for stage, steps in stages().items():
            print('%-16s %d/%d done' % (stage, state.get(stage, 0), len(steps)))
        return 0
    stage = args[args.index('--stage') + 1]
    budget = float(args[args.index('--budget') + 1]) if '--budget' in args else 80.0
    reset = '--reset' in args
    steps = stages().get(stage)
    if not steps:
        print('unknown stage %r' % stage)
        return 2
    done = 0 if reset else state.get(stage, 0)
    started = time.time()
    failures = []
    i = done
    while i < len(steps):
        if time.time() - started > budget:
            break
        label, cmd = steps[i]
        first = cmd.split()[0]
        if first.endswith('.py') and not cmd.startswith(sys.executable):
            cmd = sys.executable + ' ' + cmd
        t0 = time.time()
        r = subprocess.run(cmd, shell=True, cwd=ROOT, capture_output=True, text=True)
        took = time.time() - t0
        out = (r.stdout or '') + (r.stderr or '')
        flag = 'ok' if r.returncode == 0 else 'FAIL'
        print('[%2d/%2d] %-32s %-4s %5.1fs' % (i + 1, len(steps), label, flag, took))
        if r.returncode != 0 and label in KNOWN_RED:
            # finish.py already records this one as red until a read is possible (main, 28 Dec);
            # the slice driver has to know it too or it stops the sweep on it every time
            print('      known red: %s' % KNOWN_RED[label][:90])
            i += 1
            state[stage] = i
            save(state)
            continue
        if r.returncode != 0:
            for line in out.strip().splitlines()[-6:]:
                print('      ' + line)
            failures.append(label)
            break
        i += 1
        state[stage] = i
        save(state)
    print('%s: %d/%d done%s' % (stage, state.get(stage, 0), len(steps),
                                '' if not failures else ' · FAILED at %s' % failures[0]))
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main())
