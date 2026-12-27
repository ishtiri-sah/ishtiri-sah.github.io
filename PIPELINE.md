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

## 6. Amazon links: the product page, and the site's own tag

A product that has a page on amazon.eg links that page — `/dp/ASIN?tag=ishtirisah-21`. A search
link (`/s?k=`) is for a product with no page, and it carries the same tag. Two rules, two gates:

- `check-amazon-dp.py` — a search link for an ASIN whose record in `verified-asins.json` we can
  vouch for is a fault. On 25 Dec a pass rewrote every `/dp/` into `/s?k=` and the site lost all
  29 product links; nothing failed, because nothing checked.
- `check-amazon-tag.py` — every Amazon link on every page carries `tag=ishtirisah-21` and no other
  tag. A link with no tag, or with a near-miss tag, pays somebody else and looks like a working
  link: nothing on the page, nothing in the build, nothing in a report. One restore pass wrote
  «istirisah-21» (one letter short) onto 28 links.

There is no pass that converts a product link into a search link. If one is ever needed, it needs
a gate in the same commit that says when.

## A disk error is not a retry: clone fresh

An `Input/output error` (EIO) from git or from a writer means the filesystem is damaged, not that
the command was unlucky. Retrying writes into the same tree is how a half-written page reaches a
publish (27 Dec: two clones lost, one swap deleted a new script). On the first EIO: stop, leave
the tree alone, clone fresh from origin, and continue there. Everything that matters is pushed.

## The build runs in a throwaway worktree

`build/build-temp.sh` runs the five build stages and every gate against a separate `git worktree`
and copies the result onto the real tree in one `rsync` pass, only when the gates are green. A
round killed in the middle then costs the throwaway copy, not the site.

## A card and its link naming two different models is worse than an empty card

c28 carried a link that opens the S26 Ultra page while the card said S25 Ultra, and the price on
that page would have gone onto the wrong model (27 Dec). An empty card costs a reader a price; a
card quoting another model's price costs the site its credibility. So the card gate checks the
model name in the card against the model name on the page the link opens, not only that a price
and a link exist.

## Any script that touches a published page

main, 27 Dec, after a description writer emptied two ItemList names on c04:

1. **One page first.** Run it against a copy of a single page and read the byte diff line by
   line. A line that changed and is not one of the fields the script means to write is a defect.
2. **A negation check.** Every field that is not meant to change must still be byte-identical
   afterwards: names, ItemLists, prices of other cards, the rest of the file.
3. **Read the live page after publishing.** The tree passing a gate is not the site serving it.

And: edit JSON as JSON. Parsing, changing the named fields and re-serialising cannot reach a
name; a text substitution can, and did.
