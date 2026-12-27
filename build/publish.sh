#!/bin/sh
# The only way this repository gets published (main, 25 Dec).
#
# The build and every gate run in a throwaway worktree (build/build-temp.sh, 27 Dec): a round
# that dies in the middle costs the copy, not the site. Only a green run is copied onto this
# tree, and the push then carries exactly the content the gates measured.
set -e
ROOT=$(cd "$(dirname "$0")/.." && pwd)
cd "$ROOT"
sh build/build-temp.sh
git add -A >/dev/null 2>&1 || true
git -c user.email=agent@local -c user.name=agent commit -q -m "gate run: writes from the verified build" >/dev/null 2>&1 || true
python3 build/content-stamp.py --write
T=$(tr -d '\n' </workspace/.ghtok)
git pull --ff-only -q "https://$T@github.com/ishtiri-sah/ishtiri-sah.github.io" main
git push -q "https://$T@github.com/ishtiri-sah/ishtiri-sah.github.io" HEAD:main
echo "published $(git rev-parse --short HEAD)"
# The ping is the last thing, after the push and after Pages serves the pages: the build runs
# before the push, so anything it created was never live when the old in-build ping looked
# (main, 27 Dec). A failure here is logged; it does not un-publish anything.
python3 build/submit-indexnow.py --after-push || echo "indexnow: the ping failed; the site is published"
