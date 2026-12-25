#!/bin/sh
# The only way this repository gets published.
#
# main, 25 Dec: every defect of the day (762 broken numerals, 641 copied dates, 11 hidden-price
# pages, kenwood) walked through the same door — publishing never checked the gates. This refuses
# to push unless a complete gate run passed on exactly the tree being pushed.
set -e
ROOT=$(cd "$(dirname "$0")/.." && pwd)
cd "$ROOT"
if [ -n "$(git status --porcelain)" ]; then
  echo "publish refused: the working tree has uncommitted changes — commit them first, then gate them" >&2
  exit 1
fi
python3 build/gates.py --reset --budget 90 >/tmp/publish-gates.log 2>&1 || true
while grep -q 'لسه' /tmp/publish-gates.log; do
  python3 build/gates.py --resume --budget 90 >>/tmp/publish-gates.log 2>&1 || true
done
tail -3 /tmp/publish-gates.log
if grep -q 'FAILED' /tmp/publish-gates.log || ! grep -q 'اتشغلت' /tmp/publish-gates.log || grep -q 'لسه' /tmp/publish-gates.log; then
  echo "publish refused: the gate run is not green and complete (see /tmp/publish-gates.log)" >&2
  exit 1
fi
T=$(tr -d '\n' </workspace/.ghtok)
git pull --ff-only -q "https://$T@github.com/ishtiri-sah/ishtiri-sah.github.io" main
git push -q "https://$T@github.com/ishtiri-sah/ishtiri-sah.github.io" HEAD:main
echo "published $(git rev-parse --short HEAD)"
