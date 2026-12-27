#!/bin/sh
# The build runs in a throwaway worktree, and the real tree changes in one copy (main, 27 Dec).
#
# Why: a round that gets killed in the middle used to leave half-written pages in the real tree
# (96 "stale card date" faults on 27 Dec, then a worktree full of writers' output). Here every
# writer runs against a separate checkout, the gates measure that checkout, and only a green run
# is copied over. A killed round costs the throwaway copy and nothing else.
#
# NOT wired into build/publish.sh yet: it has to be run end to end against a green gate run
# first, including the copy-back, before the publish path depends on it.
set -e
ROOT=$(cd "$(dirname "$0")/.." && pwd)
WT=${WT:-/tmp/sitebuild}
GLOG=/tmp/build-temp-gates.log
BLOG=/tmp/build-temp.log
STAGES="build-hubs build-sections build-jsonld build-tokens build-misc"
cd "$ROOT"

# a fresh checkout of the committed tree; anything a dead round wrote there is thrown away
git worktree remove --force "$WT" >/dev/null 2>&1 || true
rm -rf "$WT"
git worktree add --detach "$WT" HEAD >/dev/null 2>&1
# the build must measure the tree as it is, uncommitted work included: the old publish.sh ran
# the gates on the working tree, and a worktree checked out from HEAD alone silently threw that
# work away on the swap (27 Dec: 12 card reads and two new scripts were deleted by their own
# build). So the copy comes first, and the swap then carries exactly what was measured.
rsync -a --exclude '.git' --exclude '.build.lock' "$ROOT/" "$WT/"
trap 'git -C "$ROOT" worktree remove --force "$WT" >/dev/null 2>&1 || true' EXIT

: > "$BLOG"
for s in $STAGES; do
  if ! ( cd "$WT" && python3 build/finish.py --stage "$s" >>"$BLOG" 2>&1 ); then
    echo "build failed at $s — the real tree is untouched (see $BLOG)" >&2
    exit 1
  fi
done

# gates in chunks: each round saves its progress, so a round that dies loses only itself
: > "$GLOG"
B=${BUDGET:-40}
( cd "$WT" && python3 build/gates.py --reset --budget "$B" ) >>"$GLOG" 2>&1 || true
while grep -q 'لسه' "$GLOG"; do
  ( cd "$WT" && python3 build/gates.py --resume --budget "$B" ) >>"$GLOG" 2>&1 || true
done

# a gate run that dies before its counter line must fail the build, not pass silently: a missing
# counter means nothing was measured, and "nothing measured" is the one result that cannot be green
if ! grep -q 'اتشغلت' "$GLOG"; then
  echo "the gate run never reported a result — the real tree is untouched (see $GLOG)" >&2
  tail -3 "$GLOG" >&2
  exit 1
fi
if grep -q 'FAILED' "$GLOG" || grep -q 'لسه' "$GLOG"; then
  echo "gates are not green — the real tree is untouched (see $GLOG)" >&2
  grep -E 'البوابات|FAILED' "$GLOG" | tail -3 >&2
  exit 1
fi

# one pass, seconds long, instead of a build's worth of writes on the live tree
rsync -a --delete --exclude '.git' --exclude '.build.lock' "$WT/" "$ROOT/"
echo "swapped: the real tree holds the content the gates measured ($(grep -E 'البوابات' "$GLOG" | tail -1))"
