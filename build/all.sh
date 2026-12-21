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
echo "== finish.py"
python3 build/finish.py
