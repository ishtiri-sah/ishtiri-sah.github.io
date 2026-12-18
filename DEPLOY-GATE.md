
## Card check (added 14 Dec 2026)

`python3 build/check-cards.py` must report **0 faults of these two kinds** before deploying:

- a card holding more than one link inside its `<h3>` — a loop that opened the card once
  and appended an `<a>` per item (this merged five comparisons into one card on comps.html);
- a card whose image file is missing on disk.

The third fault it reports, a card with no image at all, is the known photo backlog
(133 cards on 14 Dec). It is listed so the number only goes down. `--report` also prints
name/title warnings: an image whose file name carries a number the card title does not,
which means the file still needs renaming to the full model.

## sitemap.xml has one writer

`build/build-sitemaps.py` is the only script allowed to write `sitemap.xml`,
`sitemap-main.xml` or `sitemap-2026.xml`. Any other script that writes them is a defect,
not a convenience: on 14 Dec three different scripts kept writing three byte-identical
copies of one sitemap, which is what Search Console answered "Couldn't fetch" to for two
days. A new script that needs a URL in the sitemap changes the page on disk and runs
`build/build-sitemaps.py` afterwards.

## How a push happens (added 18 Dec 2026, after a real incident)

Two agents push to `main`. On 18 Dec a rebase onto a shallow fetch invented conflicts, the
resolution committed `<<<<<<<` / `=======` / `>>>>>>>` into 204 pages, and they reached the live
site. A visitor saw them. The rules that come out of it apply to every agent on this repo:

1. **No rebase. Ever.** Not onto a shallow fetch, not onto a full one. A rebase is what created
   the phantom conflicts; a merge or a fresh clone does not.
2. **`git pull --ff-only` before every push.** If it fails, stop: clone the repo fresh into a new
   directory, copy your changed files in, run `build/finish.py`, commit, push. There is no
   half-measure between a fast-forward and a fresh clone.
3. **Never fetch with `--depth 1` and then rebase onto it.** A short history makes unrelated
   commits look like conflicts.
4. **Every push is followed by a live check on at least three pages**: no conflict marker, one
   Amazon block, the right title. `python3 build/verify-live.py` does exactly that. "Pushed" is
   not "deployed correctly".
5. The gates in `build/finish.py` are the last line of defence, not the first: `check-conflict-markers.py`
   fails the build on a single marker line in any page or script.
