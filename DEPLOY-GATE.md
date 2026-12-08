# Deploy gate

Binding on every push to `main`. Run all six checks before `git push`. If any one
fails, fix it before the push rather than shipping and correcting afterwards.
This file is the record of that rule; it outlives whoever is doing the work.

## 1. Amazon Associates licence

- No page that carries an Amazon affiliate link (`tag=ishtirisah-21`) may link to
  another retailer. Text mentions are fine; links are not.
- No Amazon-hosted image: nothing loaded from `media-amazon`, `ssl-images-amazon`,
  `m.media-amazon`, and no screenshot of an Amazon page.
- No altered Program Content: a product title or price taken from Amazon is quoted,
  never rewritten, and always carries the date it was read.
- **A product listed with an Amazon link shows no price from any retailer.** The
  policy governs "Products that you have listed on your Site", and a product is
  listed once it carries an Amazon link. So a product card that links Amazon carries
  no price figure for that product at all, from Amazon or from any other store: not
  in the tier line, not in the spec card, not in prose, not in a title, OG/Twitter
  tag, JSON-LD headline or breadcrumb, not in a ranking sentence, and not as a
  "القيمة" mark. A price may appear only on a product that carries no Amazon link
  anywhere in its card; where a card needs both, the price goes and the link stays.
  Reader advice bands that belong to no product and name no retailer (p11's "under
  10,000", "10 to 15", "15 to 25", "over 25") are not prices and stay.
- **No Amazon price or availability, anywhere.** Amazon's Associates policy allows a
  site to show price and availability only (a) when Amazon serves the link that
  displays that data, or (b) when the data comes from Creators API or the Product
  Advertising API. Hand-reading a price off a product page satisfies neither route,
  however accurately it is dated. So no Amazon figure may appear in prose, card
  tiers, `<title>`/OG/Twitter tags, JSON-LD, price bands, ranking copy or an
  "القيمة" mark. The tagged link and the affiliate disclosure stay exactly as they
  are. A page that loses its price says so in one sentence and points at the
  product page for the current price. Any price that stays must be the store's own
  price, with the store named and the date it was read.
- A product link is a product page (`/dp/<ASIN>`) that was opened and confirmed to
  be the product the card describes. Where no ASIN has been confirmed, the card may
  link a search URL (`/s?k=<model>`) instead, on two conditions: the anchor text says
  it is a search ("دوّر عليه على أمازون مصر" or "بحث على أمازون مصر"), and the price
  beside it is a dated market reading for the model, never a claim about that listing.

Check: `grep -rl 'amazon.eg' --include=*.html .` then confirm each listed file has
zero links to `jumia`, `noon`, `carrefour`, `2b`, `btech`, `amazon.eg/s?k=`.

## 2. One retailer per page

- No page links two retailers, whichever pair it is (Amazon + Jumia, Jumia + Noon,
  Amazon + Noon). A page is written for one store.
- A price shown on a card that links a store is that store's price for that exact
  listing, read on the stated date. A price from one store is never shown next to
  a link to another.

Check: `grep -rho 'href="https\?://[^"]*"' --include=*.html . | sed 's|.*://||;s|/.*||' | sort -u`
and confirm no single page carries two retailer domains.

## 3. Image rights

- Every photo has a documented licence, credited on `credits.html`, or is the
  site's own work.
- No image hotlinked from a retailer or a manufacturer CDN without permission.
- No empty image frame, no "حقوق الصور" placeholder note standing in for a photo.

Check: list every `src=` host across `*.html`; each one is either local `/img/`
or appears in `credits.html`.

## 4. Prices and dates

- Every price carries its source and the date it was read, in the text.
- No invented date. No invented spec. If a manufacturer does not publish a figure,
  the page does not claim it.
- A price older than 30 days at push time is re-read or re-dated, not silently kept.
- No Amazon figure at all, dated or not: see the licence rule in section 1.

Check: `grep -rn 'أمازون' --include=*.html . | grep -E '[0-9]'` and confirm every hit
is a link, a disclosure, or a sentence saying the price lives on the product page.

## 5. Stranger test

- Screenshots at 390 px and 1280 px of every changed page, read before the push.
- Nothing a first-time reader sees reads as missing, broken, placeholder, or
  contradictory: no dead link, no card linking the same page twice, no title that
  describes a product the page does not contain.

## 6. The price section (`/prices/`)

- No page under `/prices/` carries an Amazon link, or a link to any retailer other
  than the one whose price it prints. The section exists so a dated price can live
  somewhere the Amazon licence rule does not reach, not to smuggle a price onto a
  page that also carries an Amazon link.
- Every price carries the store, the date and the time it was read, and the page
  carries a visible `آخر تحديث` line. A price without a date is not published.
- A device appears only when its price was read. No estimated, converted or
  remembered figure, and no row for a model nobody read.
- The specs come from the maker's own page. A figure the maker does not publish is
  left out of the table rather than filled with a guess.
- Refresh cadence: phones weekly, appliances and accessories monthly. A page past
  its cadence is refreshed before it is promoted, and the page says when it was
  last reviewed.

Check: `grep -rl 'amazon' prices/ ; grep -rL 'آخر تحديث' prices/ --include=*.html`
- the first must return nothing, the second must return nothing.
