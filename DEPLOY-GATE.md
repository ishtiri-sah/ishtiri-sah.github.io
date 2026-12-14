
## Card check (added 14 Dec 2026)

`python3 build/check-cards.py` must report **0 faults of these two kinds** before deploying:

- a card holding more than one link inside its `<h3>` — a loop that opened the card once
  and appended an `<a>` per item (this merged five comparisons into one card on comps.html);
- a card whose image file is missing on disk.

The third fault it reports, a card with no image at all, is the known photo backlog
(133 cards on 14 Dec). It is listed so the number only goes down. `--report` also prints
name/title warnings: an image whose file name carries a number the card title does not,
which means the file still needs renaming to the full model.
