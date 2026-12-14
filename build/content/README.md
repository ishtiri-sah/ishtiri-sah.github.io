# Build scripts for the content pages

These are the scripts that generate the hand-written guide and comparison pages
(p01–p87, c01–c90) and the sitemaps. They are kept in the repo so a wiped `/tmp`
does not take the site's build system with it.

## Layout

- `gen.py` — page template: head, header/nav, related block, structured data,
  FAQ injection (`content_seo.FAQ`), keyword blocks (`content_keyword.py`),
  live dates (`content_live_dates.LIVE`), nowrap spans (`content_nowrap.py`).
- `content_*.py` — the page copy: one module per batch of pages, each exporting
  the page meta dict (slug, title, h1, desc, crumbs, hub, related) and a
  `pNN_body()` function that returns the article HTML through
  `content_p12.guide_body`.
- `content_seo.py` — search-intent title/description/H1 overrides and the extra
  FAQ pairs per slug.
- `content_live_dates.py` — the visible publish/update dates per slug.
- `runNN.py` — one runner per batch: renders its pages, inserts hub cards into
  the category pages, and adds the search-index entries in `index.html`.
- (removed 14 Dec 2026) the old sitemap writer — `build/build-sitemaps.py` now owns
  `sitemap.xml` as a real index over two child sitemaps. Any other writer is forbidden:
  files on disk. Always the last build step.
- `link_blocks.py` — re-applies the price-page link blocks on p11, p24, p25,
  p36, p38, p65, c55, c58 and phones.html. Idempotent: a page that already
  carries its block is skipped. Run it after any rebuild of those pages,
  before `sitemap-build.py`.
- `rebuild_pages.py` — re-renders older pages; it also writes retired pages
  (c67, p37, p39, p40, p42, p48, p49) as untracked files, so delete those
  before committing.

## Order of a content batch

1. Add the copy to a `content_*.py` module and the FAQ pairs to `content_seo.py`.
2. Add the slugs to `content_live_dates.LIVE` so the visible date is right.
3. Run the batch runner (`runNN.py`).
4. `python3 build/content/link_blocks.py` if the batch touched a page whose
   price-page blocks matter.
5. `python3 build/build-sitemaps.py` — last, always. It is the only script allowed to
   write `sitemap.xml`.
6. Delete the retired-page artifacts, then commit and push.

`ROOT` in these scripts resolves from the script's own path to the repo root,
so they work from a fresh checkout of this repository.

## Price-page generators

The appliance price pages and their category indexes are built by
`build/build-appliances.py` (EXPAND set), and the mobile price pages by
`build/build-prices.py`. Those scripts write the category index pages too; after
running `build-appliances.py`, restore the index files with
`git checkout -- prices/appliances/*/index.html prices/appliances/index.html`
because it drops the `data-label` mobile attributes.
