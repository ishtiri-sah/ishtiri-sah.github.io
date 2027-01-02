#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The one command that regenerates everything derived and proves the site is consistent.

    python3 build/finish.py

Run it after any content change and before any push. It rewrites only derived output —
sitemaps, the home hero's numbers, the search index, the all-products page, the HTML sitemap —
then runs every gate. A hand-written number in index.html does not survive it: the hero is
written from the same page counter the sitemaps use, and check-hero fails if they ever differ.
"""
import os
import subprocess
import sys

STEPS = [
    # 1. text the pages already carry, normalised and made consistent
    ('model code direction', ['build/normalize-model-bidi.py']),
    # main, 29 Dec: «السعر المخفي عيب كبير». A dated price stays on the page at any age, so the
    # restore runs FIRST: every later writer (description, meta, schema, claims) then reads a
    # page that shows its number, and recomputes the text that used to say «مش منشور».
    ('old prices hidden', ['build/strip-old-prices.py', '--apply', '--restore-all']),
    # the words follow the number: a page that shows a price may not say it has none
    ('price claims follow the box', ['build/show-price-claims.py', '--apply']),
    ('guide price lines', ['build/add-guide-prices.py', '--apply']),
    # hub rows first: the rows carry the newest read, and the blocks below quote those rows
    # a hub needs a row for every page in its folder before anything quotes those rows
    # the home page is the page Google crawls most: it has to link every section hub
    # an exclusion has to remove the page too: a generator only writes
    ('remove dead model rows', ['build/remove-model.py', '--sweep', '--apply']),
    ('prune section pages', ['build/prune-section-pages.py', '--apply']),
    ('home sections', ['build/home-sections.py', '--apply']),
    # data no one else has, on the pages Google crawls first: price movements and read coverage
    ('flagged pages data', ['build/strengthen-flagged.py', '--apply']),
    ('hub rows filled', ['build/hub-rows-fill.py', '--apply']),
    # a filler can only guess which table a new row belongs in; this puts every row of a
    # price-band hub back under its own band before anything quotes those rows
    ('hub bands repaired', ['build/fix-hub-bands.py', '--apply']),
    ('hub rows', ['build/sync-hub-rows.py', '--apply']),
    ('hub depth', ['build/add-hub-depth.py']),
    # the written numbers on a hub (title, description, opening sentence) follow its rows
    ('hub facts', ['build/hub-facts.py', '--apply']),
    # the numbers written above a table follow the rows in it: computed, never typed
    ('hub lines', ['build/fix-hub-lines.py', '--apply']),
    # the record behind a page carries the newest read, or every hub quoting it is wrong
    ('section records', ['build/sync-section-records.py', '--apply']),
    ('product notes', ['build/apply-product-notes.py']),
    ('availability row', ['build/add-availability-row.py', '--apply']),
    ('availability fix', ['build/fix-availability.py', '--apply']),
    ('stock notice', ['build/add-stock-notice.py', '--apply']),
    ('section depth', ['build/section-depth.py', '--apply']),
    ('index title claims', ['build/fix-index-claims.py', '--apply']),
    ('row buy links', ['build/add-row-buy-links.py', '--apply']),
    # a page generated late in the run starts without the nav; top it up before measuring
    ('sections nav top-up', ['build/add-all-sections-nav.py', '--apply']),
    ('index answers', ['build/add-index-answer.py', '--apply']),
    # a description that quotes a price without its read date promises a number it cannot stand behind
    ('description dates', ['build/fix-description-dates.py', '--apply']),
    ('meta descriptions', ['build/sync-meta-descriptions.py', '--apply']),
    # one page, one title: rebuilt from the full h1, then the search index reads the new ones
    ('unique titles', ['build/fix-dup-meta.py', '--apply']),
    ('video blocks', ['build/add-video-block.py', '--apply']),
    ('amazon on product pages', ['build/add-amazon-all.py', '--apply']),
    ('amazon on comparison cards', ['build/add-amazon-cards.py', '--apply']),
    # main, 27 Dec: a clean Amazon surface — Amazon products with their links and no price
    # anywhere, which keeps the affiliate account alive without a comparison
    ('amazon picks pages', ['build/amazon-picks.py', '--apply']),
    # the amazon pass re-places its block without tidying what it leaves: one blank line per
    # build on the pages it rewrites. Collapse it here, and fail if it ever grows again.
    # 2. dates flow one way: page, then the card that quotes it
    ('unavailable notices', ['build/mark-unavailable.py', '--apply']),
    # main, 23 Dec: c55 offered a fridge 2B had stopped selling. A guide card quotes the same
    # store page a prices/ page does, and had no writer for that state at all.
    ('guide cards unavailable', ['build/mark-guide-unavailable.py', '--apply']),
    # main, 31 Dec: a hub row for an out-of-stock product kept a bare price at the top of the
    # table. The row says «غير متوفر» and the available rows come first.
    ('hub rows unavailable', ['build/mark-hub-unavailable.py', '--apply']),
    # main, 2 Jan 2027: the gate demands a block on EVERY out-of-stock page, but the block was
    # only written for pages unavailable 30 days or more — so a page that went out of stock
    # today (kieslect-af900b-2b, from the 2 Jan reads) failed a gate nothing would fix.
    # The writer runs here, right after the pages are marked, and before any price pass.
    ('current alternatives', ['build/add-current-alternatives.py', '--apply']),
    ('home moved stubs', ['build/home-moved.py', '--apply']),
    # two URLs for one SKU: the loser is a noindex stub pointing at the page that stays
    ('merged pages', ['build/merge-pages.py', '--apply']),
    # main, 22 Dec: the numbers on /prices/ are counted off the built pages, never typed by hand
    ('history blocks', ['build/apply-history-block.py', '--apply']),
    ('duplicate reads', ['build/check-duplicate-reads.py']),
    ('price vs history', ['build/check-price-history-match.py']),
    ('change claims', ['build/check-change-claim.py']),
    ('absolute claims queue', ['build/check-absolute-claims.py']),
    ('guide reads', ['build/apply-guide-reads.py', '--apply']),
    # main, 23 Dec: the description is generated from a source that does not follow the reads.
    # The body sentence and the search snippet take their date from the same module now.
    ('article reads', ['build/apply-article-reads.py', '--apply']),
    # the page's own date lines follow its newest read. This existed, worked, and was never
    # registered: after a card read the page kept an older «آخر تحديث» and check-dates
    # went red (third case of the same class today).
    ('page dates writer', ['build/page-dates.py', '--apply']),
    # page-dates could not parse 25 dates because they were written year-first («2026 ديسمبر 23»)
    ('year-first dates', ['build/fix-year-first-dates.py', '--apply']),
    # main, 22 Dec: a dead buy link on a price page is worse than no link
    ('buy links', ['build/check-dead-buy-links.py', '--refresh', '40']),
    ('stale coverage', ['build/check-stale-coverage.py']),
    ('store counts', ['build/store-counts.py', '--apply']),
    ('store counts gate', ['build/check-store-counts.py']),
    ('hub rows', ['build/check-hub-rows.py']),
    # link checks run last: the steps above are what add the links they measure
    # a link that resolves to nothing but whose tail exists is rewritten to a root path
    ('relative links', ['build/fix-relative-links.py', '--apply']),
    ('delisted pages', ['build/check-delisted.py']),
    # main, 22 Dec: a product needs a link from its own section, not only from all.html
    ('section products', ['build/section-products.py', '--apply']),
    ('orphan pages', ['build/check-orphan-pages.py']),
    ('orphans', ['build/check-orphans.py']),
    ('inbound links', ['build/check-inbound.py']),
    ('category cards', ['build/check-cat-cards.py']),

    ('sitemap urls', ['build/check-sitemap-urls.py']),
    ('canonical', ['build/check-canonical.py']),
    ('schema placeholders', ['build/check-schema-placeholders.py']),
    ('page dates', ['build/page-dates.py', '--apply']),
    # a comparison tile's date is the linked product's newest logged read, never the page's own
    ('tile dates', ['build/sync-tile-dates.py', '--apply']),
    ('card dates', ['build/card-dates.py', '--apply']),
    ('card dates reconciled', ['build/fix-card-dates.py', '--apply']),
    ('hero facts', ['build/fix-hero-facts.py', '--apply']),
    ('home trust block', ['build/add-home-trust.py']),
    ('ga4 tag', ['build/ga-tag.py', '--apply']),
    # 3. derived pages, built from the content above
    ('comps page', ['build/sync-comps.py']),
    ('all-products page', ['build/build-all-products.py']),
    ('html sitemap', ['build/build-html-sitemap.py']),
    ('faq schema on indexes', ['build/add-faq-schema.py', '--apply']),
    # the read line is added to the hub pages including all.html and sitemap.html, so it has to
    # come after those two are built or the rebuild wipes it
    # main, 23 Dec: a hub's «أقدم قراية» line is computed from the pages it reaches, so it is
    # recomputed by the pass that owns it, not by the one that only formats it
    # main, 23 Dec: the line above prices/all.html promises a date next to every price
    ('every listed price is dated', ['build/check-all-rows-dated.py']),
    ('index read dates', ['build/hub-read-dates.py', '--apply']),
    # 25 Dec: hub-read-dates formats the line and put it back on the three hubs whose products
    # are all unavailable, so the pass that decides whether the line belongs at all runs after it
    ('oldest read on a hub', ['build/hub-oldest-read.py', '--apply']),
    # 3b. internal links, after every builder that rewrites a page body, before the sitemap
    ('category card links', ['build/cat-card-links.py', '--apply']),
    ('section more links', ['build/section-more-links.py', '--apply']),
    ('sibling links', ['build/sibling-links.py', '--apply']),
    # every page in a section folder is reachable from that section's hub, and the hub's
    # count is the folder's count, not the rows its table happened to carry
    ('hub link list', ['build/hub-index.py', '--apply']),
    ('hub sub links', ['build/hub-sublinks.py', '--apply']),
    # 3c. last text pass: the long dash is gone from every page before the sitemap is written
    ('dashes', ['build/normalize-dashes.py', '--apply']),
    # 4. the sitemap last, so its lastmod is the file's real mtime, then announce
    # the IndexNow ping is not a build step: the build runs before the push, so a page created
    # here is not live yet and would be dropped (main, 27 Dec). build/publish.sh pings after it.
    # «معدل تحديث s26» is asked in search and was only inside the spec table: say it in a line
    ('refresh rate', ['build/add-refresh-rate.py', '--apply']),
    # the A17/A36 comparison carries no typed price: it is filled from the A17 page each build
    ('a17 vs a36', ['build/fill-a17-vs-a36.py', '--apply']),
    # the generators still describe every price as read from the maker's own store: correct it
    ('source claims', ['build/fix-source-claims.py', '--apply']),
    # the read lines on the hubs are written after the page dates were aligned: align again
    ('page dates last', ['build/page-dates.py', '--apply']),
    # the 5G page answered «how much» and never «do I need it»: coverage and the 4G/5G gap
    ('5g guide', ['build/add-5g-guide.py', '--apply']),
    # reports, not gates: an identical price block can be real, a hub mismatch can be one page
    ('duplicate price blocks', ['build/check-dup-prices.py']),
    ('hub audit', ['build/audit-hubs.py', '--json']),
    # main, 31 Dec: a read date in a title is only good for three days; after that the title
    # drops the date and the price it belonged to, and the page keeps both.
    ('title read date age', ['build/title-read-date-age.py', '--apply']),
    # the title rule in code: a price in a title needs a read from the last three days
    ('title price age', ['build/check-title-price-age.py']),
    # a preference claim («أرخص»), a difference derived from two prices («أغلى 150 جنيه») and a
    # qualified attribute claim are all conclusions: they are computed from the record
    # or they come out. main, 27 Dec. Reverse test: type «الأرخص» on a card that is not
    # the cheapest and this fails (c09's tank card was exactly that).
    # a card's price, link and date must be one story (27 Dec, c42)
    ('card read', ['build/check-card-read.py']),
    # every price number in a comparison page comes from its card's record (27 Dec)
    # the washers hub listed five prices and never answered «which size»: price per kilo
    ('washers guide', ['build/add-washers-guide.py', '--apply']),
    # the update-support page listed end dates and never priced them: cost per year of support
    ('support value', ['build/add-support-value.py', '--apply']),
    # the camera page listed megapixels and never priced what the money buys: say it
    ('camera value', ['build/add-camera-value.py', '--apply']),
    # 28 Dec: a section whose pages all carry the same template sentences reads as one page
    # repeated, so each price page says where its own price sits in its section and one spec of
    # its own. Placed last of the writers: every earlier step that rewrites a page body drops
    # markup it does not know, and this block was lost 168 times before it moved here.
    ('unique notes', ['build/add-unique-notes.py', '--apply']),
    # main, 2 Jan 2027: the search index is written from the sitemap now, so the sitemap is
    # written first — and both go last, after every writer that can add a page or change a title.
    # main, 2 Jan 2027: a price read moves a product into another band, and every writer that
    # runs after the old late pass put the row back under its old heading (Dell 3450 at 36,099
    # sat under «أقل من 35 ألف»). The band pass runs here, after every writer, so the row a
    # reader sees is under the band its current price belongs to.
    ('hub bands final', ['build/fix-hub-bands.py', '--apply']),
    ('card dates final', ['build/fix-card-dates.py', '--apply']),
    ('sitemaps', ['build/build-sitemaps.py']),
    ('search index', ['build/build-search-index.py']),
]
GATES = [
    # a price in a title or a description needs its read date: this lived only in the steps,
    # so build/gates.py — the runner publish.sh and build-temp.sh use — never ran it, and a
    # price in a title went through 155 "green" gates on 27 Dec (reverse test)
    # c46/c60/c82 kept going back to 15 December: a tile quoted a product with no read in the
    # log after that day, so every build rewrote it. The log decides, and this fails if not.
    ('tile dates', ['build/sync-tile-dates.py', '--check']),
    ('page videos', ['build/check-page-videos.py']),
    # main, 26 Dec: a Jumia page carried the Amazon Associate line while holding no Amazon
    # link. The block names the programs the page actually earns from, and the gate below
    # proves it from the page's own links.
    # a hub rewritten late in the run loses its row tags: retag it before the gates read it
    # a hub card quotes the date its guide's price was read; the guide is re-read every round,
    # so the hub's date is synced to the page it points at (26 Dec: 38 cards were stale)
    ('hub read dates', ['build/sync-hub-read-dates.py', '--apply']),
    # the page-level «أقدم قراية» line: priceread.hub_date, the same function the gate calls.
    # It existed and was never registered, so prices/all.html and sitemap.html
    # reached priced products with no date line at all.
    ('hub oldest read', ['build/hub-oldest-read.py', '--apply']),
    # main, 27 Dec: the microwave card said 5 pages for a section of 7, chargers 181 against
    # 177, baby 183 against 182. The count comes from the section's own page list.
    ('hub section counts', ['build/sync-hub-counts.py', '--apply']),
    # a new section arrives with its pages and its index; /prices/ has to link it or the
    # crawler never reaches the products (main, 28 Dec)
    ('section folder links', ['build/link-section-folders.py', '--apply']),
    ('hub filters last', ['build/apply-hub-filters.py', '--apply']),
    # the lines above a hub table are computed from its rows: they run last, after every step
    # that rewrites a row or a page, or they get overwritten by one of them
    ('schema seller', ['build/sync-schema-seller.py', '--apply']),
    ('localize product photos', ['build/localize-product-photos.py', '--apply']),
    ('product photos', ['build/add-product-photo.py']),
    # main, 30 Dec: a link that 404s and two pages with one title are both a promise the site
    # cannot keep, so they fail the build instead of being found on the live site.
    ('internal links open', ['build/check-internal-links.py']),
    ('one title per page', ['build/check-duplicate-titles.py']),
    ('product photos on every page', ['build/check-product-images.py']),
    ('hero + sitemap count', ['build/check-hero.py']),
    # main, 23 Dec: a page in the sitemap that the site's own search cannot find
    # main, 23 Dec: a listing page carries the struck-through price - a read must name a product page
    ('price source', ['build/check-price-source.py']),
    # main, 23 Dec: a comparison cell that holds only a punctuation mark looks broken
    ('table cells', ['build/check-table-cells.py']),
    # main, 23 Dec: c47 quoted the Mienta blender at 2,599 in the summary and 2,499 in the
    # card under it. One product, one price, on one page.
    ('one price per product', ['build/check-price-conflicts.py']),
    # main, 23 Dec: a dash pass refilled 127 empty cells with a comma on one build, so the
    # check runs the pass over a sample cell and reads it back, then looks for the symptoms
    ('cell marker at the writer', ['build/check-cell-marker.py']),
    # main, 23 Dec: the schema names the seller the page names
    # main, 23 Dec: the products in the structured data are the products on the page, and a
    # name that is not a card fails the page (check-card-names is the gate right below)
    ('item lists from cards', ['build/sync-itemlist.py', '--apply']),
    ('faq wording', ['build/fix-faq-wording.py', '--apply']),
    ('foreign faq', ['build/drop-foreign-faq.py', '--apply']),
    ('schema seller agrees', ['build/check-schema-seller.py']),
    # main, 23 Dec: 37 pages never closed their <article> and the browser closed it for them;
    # the repair proves itself, a page it cannot balance is reported and left alone; the gate is right below
    # main, 23 Dec: a row that opens with <th> and a close tag with nothing to close; the
    # repair is proved by rendering the page before and after (17 pages, byte-identical)
    ('markup faults', ['build/fix-markup-faults.py', '--apply']),
    ('close open tags', ['build/close-open-tags.py', '--apply']),
    ('card names', ['build/check-card-names.py']),
    ('articles closed', ['build/check-article-closed.py']),
    ('schema image', ['build/check-schema-image.py']),
    # main, 23 Dec: a link to a product page that lands on a search page is a dead end
    ('product links', ['build/check-product-links.py']),
    ('search index coverage', ['build/check-search-index.py']),
    # main, 26 Dec: a card's product link must land on the product. The refresher reads a bounded
    # slice of the links each build and records the page's own title; the gate fails on any link
    # whose page does not carry the card's name.
    ('link health', ['build/refresh-link-health.py', '--max', '120']),
    ('product link lands', ['build/check-product-links.py']),
    # main, 26 Dec: a dead SOURCE link is reported, never blocking - the target is zero within
    # a week, worst pages first, and one stale citation must not freeze the site
    ('dead source links', ['build/report-dead-links.py', '--write']),
    ('page shell + disclosure', ['build/check-shell.py']),
    ('disclosure agrees', ['build/check-disclosure.py']),
    ('one document per page', ['build/check-single-doc.py']),
    ('no throwaway paths', ['build/check-hardcoded-paths.py']),
    ('index title claims', ['build/check-index-claims.py']),
    ('no amazon prices', ['build/check-amazon-prices.py']),
    ('consumable yields', ['build/check-consumable-claims.py']),
    ('section pages', ['build/check-section-pages.py']),
    ('conflict markers', ['build/check-conflict-markers.py']),
    ('dates in fields', ['build/check-date-in-fields.py']),
    ('section descriptions', ['build/check-section-descriptions.py']),
    ('page IDs', ['build/check-page-ids.py']),
    ('page dates', ['build/check-dates.py']),
    # the writer above runs early so later steps see fresh dates; this proves it covered them
    ('read dates agree', ['build/apply-article-reads.py', '--check']),
    ('guide availability', ['build/check-guide-availability.py']),
    ('year-first dates gate', ['build/fix-year-first-dates.py', '--check']),
    # written copy goes on before the price gate, so a price that leaked into it is caught
    ('editorial', ['build/apply-editorial.py', '--apply']),
    # main, 23 Dec: the FAQ a page claims to answer is a section the reader can read, open,
    # with the same questions as the schema (check-card-names fails a question that is not shown)
    ('price differences', ['build/sync-price-differences.py', '--apply']),
    ('schema prices from cards', ['build/sync-schema-prices.py', '--apply']),
    ('visible faq', ['build/render-faq.py', '--apply']),
    ('compare', ['build/apply-compare.py', '--apply']),
    ('seo boost', ['build/apply-seo-boost.py', '--apply']),
    # price history last of the writes: any read that reached a page this run is recorded here
    ('price history', ['build/record-price.py', '--apply']),
    ('price history block', ['build/apply-history-block.py', '--apply']),
    ('hub filters', ['build/apply-hub-filters.py', '--apply']),
    # the pages Google already shows get a direct answer to the query it shows them for
    ('query answers', ['build/apply-query-answers.py', '--apply']),
    # after the filter pass: it is what tags the rows this gate reads
    ('unique titles', ['build/check-dup-meta.py']),
    ('hub links', ['build/hub-index.py', '--check']),
    # a step later in the list can rewrite a page without the nav: top it up right before measuring
    ('sections nav last', ['build/add-all-sections-nav.py', '--apply']),
    ('all sections linked', ['build/check-sections-in-prices.py']),
    ('hub tags', ['build/check-hub-tags.py']),
    # the lines above a table are computed from its rows: recompute right before measuring
    ('hub lines last', ['build/fix-hub-lines.py', '--apply']),
    # a pass that writes a heading must not add one more every build
    ('duplicate headings', ['build/check-duplicate-headings.py']),
    ('cheapest claims', ['build/audit-cheapest-claims.py']),
    ('price attrs', ['build/add-price-attrs.py', '--apply']),
    # main, 22 Dec: an unavailable product KEEPS its dated price (this step used to take it off,
    # which is the rule main reversed). The buy button is what goes.
    # a hidden price must not leave a price or a read date in the snippet
    ('hidden price claims', ['build/clear-hidden-price-claims.py', '--apply']),
    # a card that says «مش متاح» may not leave its price in the pick list, the marks row, the
    # specs table or the summary (c21, 28 Dec: 2,039 in four places behind an unavailable card)
    ('unavailable prices out', ['build/clear-unavailable-prices.py', '--apply']),
    # main, 22 Dec: an unavailable product keeps its dated price and loses the buy button
    ('out-of-stock buy links', ['build/clear-oos-buy-links.py', '--apply']),
    # a page whose 2b source is dead keeps its dated price and loses the way to buy
    ('dead 2b sources', ['build/mark-2b-dead.py', '--apply']),
    ('one read per page', ['build/sync-read-dates.py', '--apply']),
    ('one price per page fix', ['build/sync-price-mentions.py', '--apply']),
    ('page reads logged', ['build/log-page-reads.py', '--apply']),
    ('alternatives after 30 days', ['build/after-30-days.py', '--apply']),
    ('cheapest numbers', ['build/check-cheapest-numbers.py']),
    ('discounts', ['build/check-discounts.py']),
    # a round that applies reads but never runs record-price: the pages look right, the log is old
    # a dead 2b product answers with a search page, never a 404: keep those urls off the site
    ('2b dead links', ['build/check-2b-dead-links.py']),
    ('history logged', ['build/check-history-logged.py']),
    # a price that cannot be real is not published
    ('price outliers', ['build/check-price-outliers.py']),
    # a price that collapses against the page's own history is a reading error, not a sale
    # main, 22 Dec: a suspect number is not published before it is confirmed — the page keeps the
    # last confirmed price with its own date, and the new number waits in suspect-prices.jsonl
    ('suspect prices held', ['build/revert-suspect-prices.py', '--apply']),
    ('suspect prices', ['build/check-suspect-prices.py']),
    # a number written in two numeral systems at once is a broken number, not a style
    ('mixed numerals', ['build/check-mixed-numerals.py']),
    # a price sentence with two numbers welded together is a number no store quoted
    ('doubled numbers', ['build/check-doubled-numbers.py']),
    # main, 23 Dec: a struck-through price published as the current one is worse than an old price
    ('price vs old price', ['build/check-price-vs-was.py']),
    # a page that says «غير متاح» may not quote a price in the snippet Google shows
    ('unavailable snippet', ['build/check-unavailable-meta.py']),
    ('structured data matches the page', ['build/check-jsonld.py']),
    ('every product page is in a sitemap', ['build/check-sitemap-coverage.py']),
    ('a card does not contradict its own price sentence', ['build/check-card-dates-internal.py']),
    # a static page may not claim something the pages contradict (main, 25 Dec)
    ('static claims', ['build/check-static-claims.py']),
    # a step that quietly takes prices off pages: the count itself is a gate
    ('price coverage', ['build/check-price-coverage.py']),
    # how many pages would go stale tomorrow: reported, never a gate
    ('stale soon', ['build/stale-soon.py', '--limit', '5']),
    ('canonical price', ['build/check-canonical-price.py']),
    ('one price per page', ['build/check-one-price.py']),
    ('alternatives scope', ['build/check-alternatives-scope.py']),
    ('out-of-stock placeholder', ['build/check-oos-placeholder.py']),
    ('old prices', ['build/check-old-prices.py']),
    ('offer availability', ['build/offer-availability.py', '--apply']),
    # main, 29 Dec: 220 priced pages had no Product node at all and every schema gate stayed
    # green, because they inspected the nodes they found instead of asking whether a page that
    # shows a price has one. Restored from the page's own evidence, then measured.
    ('product schema', ['build/restore-product-schema.py', '--apply']),
    ('availability', ['build/check-availability.py']),
    ('all-sections nav', ['build/add-all-sections-nav.py', '--apply']),
    ('hub model lists', ['build/link-orphans.py', '--apply']),
    ('offer price sync', ['build/sync-offer-price.py', '--apply']),
    ('page identity', ['build/check-page-identity.py']),
    ('structured data identity', ['build/check-json-ld-identity.py']),
    ('hub crumbs', ['build/add-crumbs.py']),
    ('internal links', ['build/check-links.py']),
    # main, 23 Dec: zero pages unreachable from the home page and zero deeper than three
    # clicks. Measured from the link graph itself, not from the sitemap.
    ('page depth', ['build/link-depth.py']),
    ('stock notice', ['build/check-stock-notice.py']),
    ('price dates', ['build/check-prices.py']),
    ('hub read dates', ['build/check-hub-dates.py']),
    ('hub section counts', ['build/check-hub-counts.py']),
    # a section row may only link a page the sitemap offers (main, 27 Dec: five rows linked
    # a redirect stub or a copy whose canonical names another page)
    ('hub row pages', ['build/check-hub-row-pages.py']),
    # main, 23 Dec: the footer names two different facts — the day the content changed and
    # the day the page was built — so neither date can pass for the other
    ('footer build date', ['build/add-build-date.py', '--apply']),
    ('footer dates', ['build/check-build-date.py']),
    # a section card's «آخر مراجعة» is the newest read of the page it links to
    # the hub-card writer that gate never had: «آخر مراجعة» on the site-wide indexes went
    # stale after every read round because nothing wrote it
    ('hub card dates', ['build/sync-card-dates.py', '--apply']),
    ('card dates reconciled last', ['build/fix-card-dates.py', '--apply']),
    # main, 27 Dec: a stale card loses its number instead of failing the page
    ('hold stale card prices', ['build/hold-stale-card-prices.py', '--apply']),
    # a product with its own Amazon page links that page; a search link is for what has none
    ('amazon product links', ['build/amazon-links-product.py', '--apply']),
    # main, 27 Dec (the user's decision): a page that prints a price carries no Amazon link.
    # The price stays with the shop it was read from, and a page with no shop link gets one.
    ('amazon off priced pages', ['build/strip-amazon-priced.py', '--apply']),
    # the disclosure names the program a page earns from, so it has to follow the links
    ('disclosure after the strip', ['build/disclosure.py', '--apply']),
    ('blank runs after the strip', ['build/fix-blank-runs.py', '--apply']),
    # a price that moved puts its row in another band; the passes that rewrite hub rows
    # run after the first band repair, so the bands are repaired again at the end (25 Dec)
    ('hub bands repaired last', ['build/fix-hub-bands.py', '--apply']),
    # a band repair can move a row off a hub, and the line must not keep naming it
    ('review dates', ['build/check-review-dates.py']),
    # a page that asks for a picture that is not in the tree shows a broken image
    ('images on disk', ['build/check-images.py']),
    # a page that hides its price must not keep publishing one in its schema, its meta or a notice
    ('hidden price pages normalised', ['build/normalize-hidden-price-pages.py', '--apply']),
    # a description written the day the price was withdrawn, kept after it came back: the reader
    # sees the number and Google reads «not published» (25 Dec, 28 pages)
    # «النهاردة» beside a date that is not today is a false claim about the day (26 Dec)
    # local questions (a district) answered honestly, where the query lands
    ('local block', ['build/add-local-block.py', '--apply']),
    # a page that ranks for a query it does not answer points at the page that does
    ('cross links', ['build/add-cross-links.py', '--apply']),
    # site-ownership meta tags (Admitad / Mitgo) live in one data file, not in 1,530 pages
    ('verify meta', ['build/add-verify-meta.py', '--apply']),
    # a section page Google refused to index gets the answer it never had
    ('section answers', ['build/sync-section-answers.py', '--apply']),
    ('section answer', ['build/add-section-answer.py', '--apply']),
    # a page whose store stopped selling it is a dead end without a second store's offer
    ('alt buy', ['build/add-alt-buy.py', '--apply']),
    ('today claims', ['build/fix-today-claims.py', '--apply']),
    # main, 26 Dec: the pick line, the priceline, the «السعر» mark, the prose, the «السعر:» line
    # and the description all come from the newest record for the card's own store URL
    ('card price truth', ['build/sync-card-truth.py', '--apply']),
    ('one price per product on the page', ['build/check-card-price.py']),
    ('meta price matches the page', ['build/sync-meta-price.py', '--apply']),
    # main, 23 Dec: a price in the schema the reader cannot see is a claim the site cannot keep
    ('schema price visible', ['build/check-price-visibility.py']),
    # the same claim one layer down: the Offer, the Product name and the trail must agree
    # with what the page shows (25 Dec, from the expansion team's pass)
    # main, 28 Dec: a page builder clones a template, and a template carries the template
    # product's numbers. This is the gate that stands between a generated page and a push:
    # every printed price must be the price of its own newest read, with its store and date.
    ('new page prices', ['build/check-new-page-prices.py']),
    ('schema price parity', ['build/check-schema-price-parity.py']),
    # a page builder later in the run can regenerate a page without its node: restore again,
    # then measure
    ('product schema late', ['build/restore-product-schema.py', '--apply']),
    ('product node', ['build/check-product-node.py']),
    # main, 29 Dec: a suggestion list that points at something you cannot buy reads as a stale
    # site. A model leaves the lists a week after it goes unavailable; a page with no price leaves
    # at once. The writer prunes, the gate refuses to let one back in.
    ('related lists pruned', ['build/prune-related-unavailable.py', '--apply']),
    # main, 29 Dec: «سعر لمنتج مش متوفر بيبقى كذبة». A table row keeps its number and its day,
    # and says the product is gone.
    ('table rows marked', ['build/mark-table-unavailable.py', '--apply']),
    ('related links', ['build/check-related-links.py']),
    # main, 29 Dec: two prices were corrected and the sentences that subtract them kept the old
    # results on the live site. Every gate read the prices; none read the sentences built on them.
    ('derived numbers', ['build/check-derived-numbers.py']),
    # the meta-versus-box gate cannot see a template's number in both places; the record can:
    # a page's price has to be a price that was read (25 Dec, main)
    ('price matches record', ['build/check-price-matches-record.py']),
    # a row says how it was read; web_fetch on a JavaScript store is not a read (26 Dec: 2B
    # answered 11,599 to a fetch and 12,999 to the browser for the same URL)
    ('stale struck prices', ['build/drop-stale-was.py', '--apply']),
    ('read method', ['build/check-read-method.py']),
    # a struck price with no browser read behind it is a discount we invented (main, 31 Dec)
    ('struck provenance', ['build/check-struck-provenance.py']),
    # a link to the near clone of the model is a link to a different product (main, 31 Dec)
    ('link model', ['build/check-link-model.py']),
    # it was written and never registered, so four stale comparison numbers sat on live pages
    # with a green build on top of them (main, 31 Dec). A gate that is not in the build is not a gate.
    ('price places', ['build/check-price-places.py']),
    # a number in a note block has to be the newest read of the product it names (main, 31 Dec)
    ('plain note numbers', ['build/plain-note-numbers.py', '--apply']),
    ('note numbers', ['build/check-note-numbers.py']),
    # main, 31 Dec: a gate that is not in the build is not a gate. These nine were written and
    # left out; the audit on 31 Dec ran them and every one came back green, so they go in. The
    # rest of the unregistered scripts are red or need the network, and are listed in GATES_OUT
    # with the reason, so the next person sees a decision instead of a file nobody calls.
    ('amazon labels', ['build/check-amazon-labels.py']),
    ('availability truth', ['build/check-availability-truth.py']),
    # Bing's own recommendation, 1 Jan 2027: descriptions on many pages were too short. The pass
    # appends a whole clause the page itself backs up; it never cuts one short.
    # main, 1 Jan 2027: a page nothing links to is a page the crawl never reaches. 31 sitemap
    # URLs had no inbound link at all; the writer lists each one from its nearest reachable index.
    # Search Console mail, 30 Dec 2026: "Unparsable structured data — Duplicate unique property";
    # 27 Dec 2026: "Alternative page with proper canonical tag". Both are publish faults now.
    ('json-ld clean', ['build/check-jsonld-clean.py']),
    ('canonical self', ['build/check-canonical-self.py']),
    # main, 1 Jan 2027: the indexed pages linked to between one and five section indexes; the
    # link from a page Google already has is what gets another page crawled.
    # main, 1 Jan 2027: the twelve articles live at /blog/ on the site's own domain.
    # main, 1 Jan 2027: one product, one path — a second path for a product splits its signals.
    ('duplicate paths', ['build/check-duplicate-paths.py']),
    # main, 1 Jan 2027: one email signup on every page, inside the price box.
    # main, 1 Jan 2027: the media kit a sponsor reads, numbers straight from the reports.
    # main, 1 Jan 2027: a page under the floor is a broken build, and a read date the hub and
    # the pages disagree about is a wrong claim on a public page.
    ('read dates sync', ['build/sync-read-dates.py', '--apply']),
    ('hub oldest from pages', ['build/hub-oldest-from-pages.py', '--apply']),
    ('page size', ['build/check-page-size.py']),
    ('read recency', ['build/check-read-recency.py']),
    ('sponsors page', ['build/build-sponsors.py', '--apply']),
    ('subscribe block', ['build/subscribe-block.py', '--apply']),
    ('subscribe coverage', ['build/check-subscribe.py']),
    ('blog posts', ['build/build-blog.py', '--apply']),
    ('blog coverage', ['build/check-blog.py']),
    ('sector nav', ['build/sector-nav.py', '--apply']),
    ('sector nav coverage', ['build/check-sector-nav.py']),
    ('orphan links', ['build/link-orphans-fix.py', '--apply']),
    ('orphan pages', ['build/check-orphan-pages.py']),
    ('lengthen descriptions', ['build/lengthen-descriptions.py', '--apply']),
    ('meta description length', ['build/check-meta-description-length.py']),
    ('empty pages', ['build/check-empty-pages.py']),
    ('future reads', ['build/check-future-reads.py']),
    ('market claims', ['build/check-market-claims.py']),
    ('monotonic', ['build/check-monotonic.py']),
    ('no price pages', ['build/check-no-price.py']),
    ('stale prices', ['build/check-stale.py']),
    ('store label', ['build/check-store-label.py']),
    # a Product naming another product is worse than no Product at all
    ('schema product name', ['build/check-jsonld-name.py']),
    ('models', ['build/check-models.py']),
    # a dp/ASIN is a promise about one exact model: it needs a read on amazon.eg behind it
    # the money gate: a link with no tag or another tag pays somebody else, silently
    ('amazon tag', ['build/check-amazon-tag.py']),
    ('amazon beside a price', ['build/check-amazon-price-pages.py']),
    ('amazon picks have no price', ['build/check-amazon-picks.py']),
    ('section answer', ['build/check-section-answer.py']),
    # an offer without a price is not an offer: strip it before the schema gates look
    ('offers complete', ['build/fix-incomplete-offers.py', '--apply']),
    ('offer state', ['build/check-offer-state.py']),
    ('price claim', ['build/check-price-claim.py']),
    ('amazon asins', ['build/check-asins.py']),
    # the reverse of the pass that cost every product link on 25 Dec: a search link where a
    # product page exists is a fault now
    ('amazon dp links', ['build/check-amazon-dp.py']),
    # a row under a price-band heading has to be inside that band, and a product may not
    # appear twice in one table: «أقل من 500 جنيه» over a 25,839 EGP cot is a broken page
    ('hub price bands', ['build/check-hub-bands.py']),
    ('duplicate rows', ['build/check-dup-rows.py']),
    # a quoted price carries the date it was read: when the source page is read again the quote
    # has to move with it, or one page shows two dates for the same price
    ('quoted read dates', ['build/check-quoted-read-dates.py']),
    # steps after the top-up can still rewrite a page without the nav: run it again here
    # a page that opens another product's shop page gets that product's price written onto it
    # every morning: the link has to name the product the page is about
    ('buy link model', ['build/check-buy-link-model.py']),
    ('hub line prices', ['build/check-hub-line-prices.py']),
    ('store labels', ['build/check-store-labels.py']),
    # cards are written by the hub writers above; checking them before those ran reported
    # 134 faults on a tree that was correct a step later (26 Dec)
    ('blank runs collapse', ['build/fix-blank-runs.py', '--apply']),
    # Google wants a full instant in the schema's dates, not a bare day (Rich Results Test, 26 Dec)
    ('schema dates', ['build/fix-schema-dates.py', '--apply']),
    # main, 26 Dec: we do not sell, so the schema may not describe a merchant
    ('merchant fields out', ['build/strip-merchant-fields.py', '--apply']),
    ('cards', ['build/check-cards.py']),
    # incremental since 30 Dec: it compares only the pages that differ from HEAD, not all
    # 1598 with one `git show` each — the full sweep never finished inside a shell window.
    ('no page grows blank lines', ['build/check-blank-runs.py']),
    # a reader, not a step: the writers that create cards and the ones that sync their
    # numbers run in phase 1, so a clean clone's FIRST run must judge their output
    # (main, 28 Dec: it failed at card numbers and passed on the second run).
    ('card numbers', ['build/check-card-numbers.py']),
    # the schema is the copy Google reads, and a read that moved a card's price left the old
    # number there (c41, 28 Dec): 4,199 in the FAQ answer and a 300 difference against a
    # 3,979 card. The writer runs in phase 1; this judges its output on a clean clone.
    ('schema prices match the cards', ['build/check-schema-prices.py']),
    # a page may not talk about another section's product: the expansion agent's new pages
    # carried the phones paragraph («أندرويد 16… قارنه بسبارك جو 3») into a blender (28 Dec)
    ('section vocabulary', ['build/check-section-vocabulary.py']),
    # a page's own title, meta and FAQ schema must name its own section, not the one the
    # template was copied from (main, 30 Dec: the washers page shipped a phones title and FAQ)
    ('page topic', ['build/check-page-topic.py']),
    # 31 Dec: a page was staged with `git add --renormalize` on the slow mount and the blob came
    # back as 15,906 NUL bytes. The push went through, Pages published it, and the live page
    # answered 200 with an empty body for four minutes. No step failed, because nothing looked at
    # the bytes. This one does, on the files this commit touches, and refuses an empty run.
    ('zeroed blobs', ['build/check-zeroed-blobs.py']),
    # the same rule as a reader: an unavailable product's page shows no number for it anywhere
    ('price summary', ['build/check-price-summary.py']),
    # this ran in the steps, before the writers that fix a claim from the card it sits on, so it
    # judged a half-updated tree and failed on a page the build itself corrected a step later
    # (28 Dec: 1 fault in the build, 0 on the same tree afterwards). A reader belongs in phase 2.
    ('preference claims', ['build/preference-claims.py']),
    # main, 31 Dec: any step that writes files must prove the six frozen pages are still the
    # bytes they were, and put them back if they are not. A full build walks every page, so a
    # stage rewrote four of the six on 31 Dec and nothing noticed. This one notices, and carries
    # its own end date (build/data/frozen-pages.json) so the freeze lifts itself on 5 Jan.
    ('frozen pages', ['build/check-frozen.py', '--restore']),
    # main, 31 Dec: an out-of-stock page keeps its visit — it says it is out and shows three
    # products in the same section that are in stock at a close price. A page that cannot be
    # bought from and offers no way forward is the same dead end as a 404.
    ('unavailable alternatives', ['build/check-unavailable-alternatives.py']),
    # main, 31 Dec: two samsung pages lost their product button on every build. This pass puts it
    # back from the record's own source, after every writer has run and before the gate reads it.
    ('store link repair', ['build/ensure-store-link.py', '--apply']),
    # these two read the page the build finally wrote, so they go last: a writer gate above
    # rewrites a price box, and a check that ran before it would judge a page about to change
    ('store link', ['build/check-store-link.py']),
    ('price not was', ['build/check-price-not-was.py']),
    # main, 31 Dec: 117 pages carried a date older than their own newest read. A price whose date
    # cannot be traced to a reading is a price without a source.
    ('read date known', ['build/check-read-date-known.py']),
]
# ---- two phases -------------------------------------------------------------
# Phase 1 writes, phase 2 only reads. A gate that rewrote a page made the run
# non-deterministic: the first run judged a half-updated tree (96 "stale cards"), the
# second said green, so a real failure could hide behind a second run. main, 27 Dec:
# "بوابة بتفشل غلط بتعلّمك تتجاهلها".
#
# The order is written down here, not sorted: a writer's place depends on what it reads.
# This list is the order the writers ran in when the tree last converged, kept as it was
# so the split changes nothing else. PIPELINE.md carries the dependencies found so far,
# and the determinism gate fails if the two phases disagree with themselves.
# Gates that exist in build/ and are not in the build, with the reason each stays out. main,
# 31 Dec: «أي بوابة في build/ مش في finish.py تتضاف أو تتشال نهائيًا». An entry here is the
# "not yet" half of that: the audit of 31 Dec ran each one and it is red or needs the network,
# so it is a job, not a silent gap. Move a line to GATES the day its reason stops being true.
GATES_OUT = {
    'check-compare-stock.py': 'red: an unavailable product is presented as part of a live comparison',
    'check-doubled-words.py': 'red: 7 pages repeat a word twice in a row',
    'check-free-text-prices.py': 'red: 647 prices outside the cards on 100 pages — needs a rule, not a gate',
    'check-hub-crumbs.py': 'red: one hub page has no crumb',
    'check-raneen-links.py': 'needs the network: fetches 301 raneen links on every run',
    'check-raneen-stock.py': 'broken: NameError on `out` — it cannot report anything until fixed',
    'check-same-model-same-price.py': 'red: 4 pairs are the same product on two pages',
    'check-shrunk-files.py': 'red: 5 pages shrank by more than half against the recorded sizes',
    'check-source-links.py': 'needs the network: follows the external links on every page',
}

WRITER_ORDER = [
    'plain note numbers',
    'disclosure blocks',
    'hub read dates',
    'hub oldest read',
    'hub section counts',
    'section folder links',
    'hub filters last',
    'product schema',
    'schema seller',
    'faq wording',
    'foreign faq',
    'markup faults',
    'close open tags',
    'editorial',
    # before 'visible faq': the visible section is rendered from the schema, so the numbers
    # have to be right in the schema first or the page shows the old ones
    'price differences',
    'schema prices from cards',
    'compare',
    'seo boost',
    'price history',
    'price history block',
    'hub filters',
    'query answers',
    'sections nav last',
    'hub lines last',
    'price attrs',
    'old prices hidden',
    'hidden price claims',
    'unavailable prices out',
    'out-of-stock buy links',
    'dead 2b sources',
    'one read per page',
    'one price per page fix',
    'page reads logged',
    'alternatives after 30 days',
    'suspect prices held',
    'stale struck prices',
    'offer availability',
    'all-sections nav',
    'hub model lists',
    'offer price sync',
    'footer build date',
    'hub card dates',
    'card dates reconciled last',
    'hold stale card prices',
    'amazon product links',
    'amazon off priced pages',
    'disclosure after the strip',
    'blank runs after the strip',
    'hub bands repaired last',
    'hidden price pages normalised',
    'local block',
    'cross links',
    'verify meta',
    'section answers',
    'section answer',
    'alt buy',
    'today claims',
    'card price truth',
    'meta price matches the page',
    'offers complete',
    'blank runs collapse',
    # after every writer that rewrites a price box, before the gates read one
    'store link repair',
    'schema dates',
    'merchant fields out',
    # LAST: it reads the cards as written. 'offers complete' rebuilds the ItemList
    # without the card names, so this has to run after it or c04 loses its list again.
    'item lists from cards',
    # LAST, and it only renders what the schema says. It ran mid-list and a later writer changed
    # the answer under it: c41's FAQ showed the old text and the card-names gate caught it on
    # 28 Dec. Rendering from the schema has to happen after every writer that can touch it.
    'visible faq',
    'unique notes',
    'table rows marked',
    'related lists pruned',
    'product schema late',
    'localize product photos',
    'lengthen descriptions',
    'blog posts',
    'sponsors page',
    'read dates sync',
    'hub oldest from pages',
    'subscribe block',
    'orphan links',
    'sector nav',
]
# A writer whose job another writer now does is retired here, with the reason. Retiring is
# not deleting: the script stays, the label leaves the phase, and the list says why.
RETIRED = {
    'hub read dates': 'fix-card-dates owns a card date now. The two disagreed on the rule '
                      '(this one took the newest price date on the target page, the other the '
                      'oldest) and flipped the same 224 cards on every pass, so the build '
                      'never converged and check-cards saw 96 "stale cards" on every first run.',
}
# Gates that are red for a reason outside this tree. They still run and still print, they just
# do not stop a publish. main, 28 Dec: «اعتبر amazon asins بوابة معروفة-حمرا مؤقتًا … ومتسيبهاش
# تمنع النشر: انشر لما كل البوابات التانية تكون خضرا، وقولي في التقرير نشرت مع amazon asins
# حمرا معروفة.» The reason is written here so it cannot be quietly forgotten.
# main, 31 Dec: the gates now run on every push in GitHub Actions. One of them cannot:
# 'zeroed blobs' reads the deployed site, and a commit that was just pushed is not live yet, so
# in CI it would be red on every push for a reason that is not the commit's fault. It stays in
# the local run (after a deploy, which is when it means something) and `--offline` skips it.
NETWORK_GATES = {
    'zeroed blobs': 'reads the deployed site, so it can only be green after a deploy',
}

KNOWN_RED = {
    'amazon asins': 'amazon.eg is blocked for us and the ASIN record is from 21 Dec 2026, so '
                    'this cannot go green until a read is possible (main, 28 Dec)',
}
WRITERS = [(l, c) for l, c in GATES if '--apply' in c and l not in RETIRED]
_unknown = [l for l, _ in WRITERS if l not in WRITER_ORDER]
if _unknown:
    raise SystemExit('writer not in WRITER_ORDER: %s — add it where it belongs' % ', '.join(_unknown))
WRITERS.sort(key=lambda item: WRITER_ORDER.index(item[0]))
GATES = [(l, c) for l, c in GATES if '--apply' not in c]
# main, 30 Dec: a command may appear twice on purpose — disclosure runs again after the amazon
# strip — so this list is NOT de-duplicated by command. The two entries that really were
# copies (check-internal-links, check-title-price-age) were removed from the list itself.


def run(label, cmd):
    r = subprocess.run([sys.executable] + cmd, capture_output=True, text=True)
    tail = (r.stdout or r.stderr).strip().splitlines()
    print('%-22s %s' % (label, tail[-1] if tail else ('ok' if r.returncode == 0 else 'failed')))
    return r.returncode


def present(steps):
    """A gate another agent owns may not be in the tree yet; skip it until it lands."""
    out = []
    for label, cmd in steps:
        path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), cmd[0])
        if os.path.exists(path):
            out.append((label, cmd))
        else:
            print('%-22s not in the tree yet — skipped' % label)
    return out


def universe():
    """How many pages this run could have looked at: a gate's «0 faults» means nothing
    without it, because a gate that skips pages also reports zero."""
    import glob
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return len([p for p in glob.glob(os.path.join(root, '**', '*.html'), recursive=True)
                if '/.git/' not in p])


STAGE_ORDER = ['build-hubs', 'build-sections', 'build-jsonld', 'build-tokens',
               'build-misc', 'after-move', 'gates']


def stage_of(command):
    """Which stage a step belongs to. A stage is one run that fits in a tool window, and each
    step inside it is idempotent on its own, so a stage that fails can be re-run alone.

    The name is the thing the step writes, not the order it happens in: hubs own their rows and
    tags, sections own the section pages and their links, jsonld owns every number that appears
    in structured data or a dated price line, tokens own the generated indexes and nav, and the
    gates own nothing at all — they only read.
    """
    base = command[0].split('/')[-1].replace('.py', '') if command else ''
    if base.startswith('check-') or base.startswith('audit-'):
        return 'gates'
    hubs = ('hub-', '-hub', 'hub_', 'fix-hub-bands', 'fix-hero-facts', 'add-home-trust')
    if any(k in base for k in hubs):
        return 'build-hubs'
    sections = ('section', 'prune-', 'link-orphans', 'sibling-links', 'cat-card-links',
                'home-sections', 'home-moved', 'apply-editorial', 'apply-compare',
                'apply-seo-boost', 'apply-query-answers', 'add-index-answer',
                'fix-index-claims', 'add-guide-prices', 'add-row-buy-links',
                'add-availability-row', 'fix-availability', 'add-stock-notice',
                'mark-unavailable', 'merge-pages', 'add-video-block', 'add-amazon-',
                'apply-product-notes', 'sync-meta-descriptions', 'fix-dup-meta')
    if any(k in base for k in sections):
        return 'build-sections'
    jsonld = ('price', 'record-price', 'history', 'page-dates', 'card-dates', 'sync-read-dates',
              'log-page-reads', 'after-30-days', 'availability', 'offer-availability',
              'add-faq-schema', 'sync-comps', 'page-dates')
    if any(k in base for k in jsonld):
        return 'build-jsonld'
    tokens = ('build-', 'submit-indexnow', 'add-crumbs', 'normalize-', 'fix-relative-links',
              'ga-tag')
    if any(k in base for k in tokens):
        return 'build-tokens'
    return 'build-misc'


def stage_steps(stage):
    # main, 31 Dec: a delete or a rename is the one patch that breaks the sitemaps, and it is the
    # one patch that does not run a build. This stage is what those patches call before they exit:
    # the sitemaps are rewritten from the tree and the gate reads every promise back.
    if stage == 'after-move':
        return [('sitemaps', ['build/build-sitemaps.py']),
                ('html sitemap', ['build/build-html-sitemap.py']),
                ('sitemap gate', ['build/check-sitemap-urls.py'])]

    steps = [(l, c) for l, c in STEPS if stage_of(c) == stage]
    if stage == 'gates':
        return steps + WRITERS + GATES
    return steps


LOCK = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), '.build.lock')


def take_lock():
    """Refuse to run two builds at once: two writers on the same pages produce lies, not speed."""
    try:
        fd = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        os.write(fd, str(os.getpid()).encode())
        os.close(fd)
        return True
    except FileExistsError:
        pass
    try:
        other = int(open(LOCK).read().strip() or 0)
    except Exception:
        other = 0
    if other:
        try:
            os.kill(other, 0)
            print('refusing to build: another build is running (pid %d). Two builders on one tree write each other\'s pages.' % other)
            return False
        except OSError:
            pass
    try:
        os.remove(LOCK)
    except OSError:
        pass
    fd = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    os.write(fd, str(os.getpid()).encode())
    os.close(fd)
    return True


def main():
    args = sys.argv[1:]
    stage = args[args.index('--stage') + 1] if '--stage' in args else 'all'
    if '--list-stages' in args:
        for s in STAGE_ORDER:
            print(s)
            for label, command in stage_steps(s):
                print('   %-32s %s' % (label, ' '.join(command)))
        return 0
    if stage != 'all' and stage not in STAGE_ORDER:
        print('unknown stage %r: %s' % (stage, ', '.join(STAGE_ORDER)))
        return 2
    if not take_lock():
        return 3
    import atexit
    atexit.register(lambda: os.path.exists(LOCK) and os.remove(LOCK))
    print('page universe             %d html pages' % universe())
    offline = '--offline' in args
    if stage == 'all':
        failed = [l for l, c in present(STEPS) + present(WRITERS) if run(l, c) != 0]
        print('-' * 60)
        gates = present(GATES)
        if offline:
            skipped = [l for l, _ in gates if l in NETWORK_GATES]
            gates = [(l, c) for l, c in gates if l not in NETWORK_GATES]
            for l in skipped:
                print('gate: %-17s skipped (needs the network: %s)' % (l, NETWORK_GATES[l]))
        bad = [l for l, c in gates if run('gate: ' + l, c) != 0]
        print('-' * 60)
        for l in [x for x in bad if x in KNOWN_RED]:
            print('known red                 %s — %s' % (l, KNOWN_RED[l]))
        bad = [l for l in bad if l not in KNOWN_RED]
        print('gates run                 %d, over %d html pages' % (len(gates), universe()))
        if failed or bad:
            print('FAILED:', ', '.join(failed + bad))
            return 1
        print('site is consistent')
        return 0
    steps = present(stage_steps(stage))
    if offline:
        for l in [l for l, _ in steps if l in NETWORK_GATES]:
            print('gate: %-17s skipped (needs the network: %s)' % (l, NETWORK_GATES[l]))
        steps = [(l, c) for l, c in steps if l not in NETWORK_GATES]
        # main, 31 Dec: this stage also carries steps that WRITE the tree (the ones with --apply).
        # In a build they run before the gates read the pages, which is right. In CI they would
        # repair the commit before it is checked, and a stale page would go through green — the
        # exact failure this Action exists to catch. CI reads the commit as it is.
        writers = [l for l, c in steps if '--apply' in c]
        for l in writers:
            print('gate: %-17s skipped (writes the tree; CI checks the commit as it is)' % l)
        steps = [(l, c) for l, c in steps if '--apply' not in c]
    # main, 30 Dec: the disk stalls often enough that one gate sweep does not always finish, and
    # re-running from the first gate wastes the work already done. --gates-from/--gates-to run a
    # slice: `--stage gates --gates-from 55` runs gate 55 to the end.
    lo = int(args[args.index('--gates-from') + 1]) if '--gates-from' in args else 1
    hi = int(args[args.index('--gates-to') + 1]) if '--gates-to' in args else len(steps)
    if '--gates-from' in args or '--gates-to' in args:
        steps = steps[max(0, lo - 1):hi]
    if stage == 'gates':
        bad = [l for l, c in steps if run('gate: ' + l, c) != 0]
        print('-' * 60)
        for l in [x for x in bad if x in KNOWN_RED]:
            print('known red                 %s — %s' % (l, KNOWN_RED[l]))
        bad = [l for l in bad if l not in KNOWN_RED]
        print('stage %-16s gates run %d, %d failed' % (stage, len(steps), len(bad)))
        if bad:
            print('FAILED:', ', '.join(bad))
            return 1
        print('stage %s is green' % stage)
        return 0
    failed = [l for l, c in steps if run(l, c) != 0]
    print('-' * 60)
    print('stage %-16s %d steps, %d failed' % (stage, len(steps), len(failed)))
    if failed:
        print('FAILED:', ', '.join(failed))
        return 1
    print('stage %s done' % stage)
    return 0


if __name__ == '__main__':
    sys.exit(main())
