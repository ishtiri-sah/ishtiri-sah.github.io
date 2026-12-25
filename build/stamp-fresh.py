#!/usr/bin/env python3
"""Is there a complete green gate run for this exact tree, recent enough to trust?

The hook asks this before running the gates again: a stamp names the tree it measured and when,
so a push of the same tree inside the window does not need a second full run.
"""
import json
import sys
import time

d = json.load(open(sys.argv[1]))
ok = d.get('tree') == sys.argv[2] and d.get('clean') and time.time() - d.get('at', 0) < 1800
raise SystemExit(0 if ok else 1)
