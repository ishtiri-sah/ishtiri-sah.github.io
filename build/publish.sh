#!/bin/sh
# The only way this repository gets published (main, 25 Dec).
#
# Each round of gates stays under the command limit, its writes are committed, and the stamp at
# the end is a fingerprint of the exact content that passed — so the push cannot be refused for a
# reason that has nothing to do with the gates, and cannot pass on content the gates never saw.
set -e
ROOT=$(cd "$(dirname "$0")/.." && pwd)
cd "$ROOT"
LOG=/tmp/publish-gates.log
: > "$LOG"
python3 build/gates.py --reset --budget ${BUDGET:-60} >>"$LOG" 2>&1 || true
while grep -q 'لسه' "$LOG"; do
  git add -A >/dev/null 2>&1 || true
  git -c user.email=agent@local -c user.name=agent commit -q -m "gate run: writes from the previous round" >/dev/null 2>&1 || true
  python3 build/gates.py --resume --budget ${BUDGET:-60} >>"$LOG" 2>&1 || true
done
git add -A >/dev/null 2>&1 || true
git -c user.email=agent@local -c user.name=agent commit -q -m "gate run: final writes" >/dev/null 2>&1 || true
tail -3 "$LOG"
if grep -q 'FAILED' "$LOG" || ! grep -q 'اتشغلت' "$LOG" || grep -q 'لسه' "$LOG"; then
  echo "publish refused: the gate run is not green and complete (see $LOG)" >&2
  exit 1
fi
python3 build/content-stamp.py --write
T=$(tr -d '\n' </workspace/.ghtok)
git pull --ff-only -q "https://$T@github.com/ishtiri-sah/ishtiri-sah.github.io" main
git push -q "https://$T@github.com/ishtiri-sah/ishtiri-sah.github.io" HEAD:main
echo "published $(git rev-parse --short HEAD)"
# The ping is the last thing, after the push and after Pages serves the pages: the build runs
# before the push, so anything it created was never live when the old in-build ping looked
# (main, 27 Dec). A failure here is logged; it does not un-publish anything.
python3 build/submit-indexnow.py --after-push || echo "indexnow: the ping failed; the site is published"
