# Pipeline rules

Rules that keep the build honest. Each one exists because something broke once.

## 1. A step that changes a count is measured on both sides

Any step that can change **how many pages carry a price** or **how many pages carry a buy button**
must have a counting gate before it and after it, and the difference must appear in the log.

Why: on 22 December a step named `revert-oos-prices` (it removed prices from out-of-stock pages,
the opposite of its name) took the price box off **186 pages**. Every gate stayed green, because
they measure consistency — price against date, against schema — and none of them asked whether a
price still existed. The count fell from 1207 to 1047 and nobody saw it.

The gates that do this now:

- `check-price-coverage` — counts pages with a real price box. Fails below **1200**, or below
  **98%** of the last recorded run. `--record` accepts today's count as the new baseline.
- `check-no-price` — the other direction: pages that should have no price have none, and every page
  without a price carries the alternative block.

Both must run. One alone only tells half the story.

## 2. A script's name must match what it does

If a script's name promises one thing and its code does another, rename it or delete it — never
leave it in the pipeline. A reversed script is worse than a missing one: it looks safe.

`legacy-remove-oos-prices-DO-NOT-USE.py` is kept only as the record of the rule that was tried and
reversed. It must never be wired into `finish.py`.

## 3. The live rule for an unavailable product

An out-of-stock product keeps its dated price — the price is a recorded fact with a date — and
loses its buy button. The page says «غير متوفر حاليًا» next to the price. `clear-oos-buy-links`
does the removing; nothing removes the price.

## 4. A price is never published without its read date

The date lives in the description and the source line, never in the title. A page whose price is
hidden carries no price and no read date in its snippet either.

## 5. No read time in the future

A read time later than now means the page clock was read as a wall clock (6:53 صباحاً written as
6:53 مساءً). `record-price` refuses such a row and names it; `apply-reads` clamps it to now;
`check-future-reads` fails the build.
