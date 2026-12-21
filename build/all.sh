#!/bin/sh
# The one order that keeps every generated section on the site.
#
# build-prices.py rewrites prices/index.html and drops the blocks the other generators
# write into it, so it has to run first and every generator after it. A step that fails
# stops the run: a half-built site is worse than an old one.
set -e
cd "$(dirname "$0")/.."
for step in build-prices.py build-watches.py build-model-pages.py build-accessories.py add-amazon-all.py; do
    echo "== $step"
    python3 "build/$step" --apply
done
# a new Raneen batch lands as JSON: MERGE_BATCH=<file> build/all.sh merges it first, and the
# generator below writes the pages from the merged data (no duplicates, key is the link)
if [ -n "$MERGE_BATCH" ]; then
    echo "== merge-raneen-batch.py ($MERGE_BATCH)"
    python3 build/merge-raneen-batch.py --batch "$MERGE_BATCH" --data build/data/accessories-raneen.json --apply
fi
echo "== prune-section-pages.py"
python3 build/prune-section-pages.py --apply
echo "== mark-unavailable.py"
python3 build/mark-unavailable.py --apply
echo "== offer-availability.py"
python3 build/offer-availability.py --apply
echo "== add-all-sections-nav.py"
python3 build/add-all-sections-nav.py --apply
echo "== finish.py"
python3 build/finish.py
