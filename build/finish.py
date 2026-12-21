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
    ('guide price lines', ['build/add-guide-prices.py', '--apply']),
    # hub rows first: the rows carry the newest read, and the blocks below quote those rows
    # a hub needs a row for every page in its folder before anything quotes those rows
    # the home page is the page Google crawls most: it has to link every section hub
    # an exclusion has to remove the page too: a generator only writes
    ('prune section pages', ['build/prune-section-pages.py', '--apply']),
    ('home sections', ['build/home-sections.py', '--apply']),
    ('hub rows filled', ['build/hub-rows-fill.py', '--apply']),
    # a filler can only guess which table a new row belongs in; this puts every row of a
    # price-band hub back under its own band before anything quotes those rows
    ('hub bands repaired', ['build/fix-hub-bands.py', '--apply']),
    ('hub rows', ['build/sync-hub-rows.py', '--apply']),
    ('hub depth', ['build/add-hub-depth.py']),
    # the written numbers on a hub (title, description, opening sentence) follow its rows
    ('hub facts', ['build/hub-facts.py', '--apply']),
    ('product notes', ['build/apply-product-notes.py']),
    ('availability row', ['build/add-availability-row.py', '--apply']),
    ('availability fix', ['build/fix-availability.py', '--apply']),
    ('stock notice', ['build/add-stock-notice.py', '--apply']),
    ('section depth', ['build/section-depth.py', '--apply']),
    ('index title claims', ['build/fix-index-claims.py', '--apply']),
    ('row buy links', ['build/add-row-buy-links.py', '--apply']),
    ('index answers', ['build/add-index-answer.py', '--apply']),
    ('meta descriptions', ['build/sync-meta-descriptions.py', '--apply']),
    # one page, one title: rebuilt from the full h1, then the search index reads the new ones
    ('unique titles', ['build/fix-dup-meta.py', '--apply']),
    ('video blocks', ['build/add-video-block.py', '--apply']),
    ('amazon on product pages', ['build/add-amazon-all.py', '--apply']),
    ('amazon on comparison cards', ['build/add-amazon-cards.py', '--apply']),
    # 2. dates flow one way: page, then the card that quotes it
    ('unavailable notices', ['build/mark-unavailable.py', '--apply']),
    ('home moved stubs', ['build/home-moved.py', '--apply']),
    # two URLs for one SKU: the loser is a noindex stub pointing at the page that stays
    ('merged pages', ['build/merge-pages.py', '--apply']),
    ('hub rows', ['build/check-hub-rows.py']),
    # link checks run last: the steps above are what add the links they measure
    # a link that resolves to nothing but whose tail exists is rewritten to a root path
    ('relative links', ['build/fix-relative-links.py', '--apply']),
    ('delisted pages', ['build/check-delisted.py']),
    ('orphans', ['build/check-orphans.py']),
    ('inbound links', ['build/check-inbound.py']),
    ('category cards', ['build/check-cat-cards.py']),

    ('sitemap urls', ['build/check-sitemap-urls.py']),
    ('canonical', ['build/check-canonical.py']),
    ('schema placeholders', ['build/check-schema-placeholders.py']),
    ('page dates', ['build/page-dates.py', '--apply']),
    ('card dates', ['build/card-dates.py', '--apply']),
    ('hero facts', ['build/fix-hero-facts.py', '--apply']),
    ('home trust block', ['build/add-home-trust.py']),
    ('ga4 tag', ['build/ga-tag.py', '--apply']),
    # 3. derived pages, built from the content above
    ('comps page', ['build/sync-comps.py']),
    ('all-products page', ['build/build-all-products.py']),
    ('html sitemap', ['build/build-html-sitemap.py']),
    ('faq schema on indexes', ['build/add-faq-schema.py', '--apply']),
    ('search index', ['build/build-search-index.py']),
    # the read line is added to the hub pages including all.html and sitemap.html, so it has to
    # come after those two are built or the rebuild wipes it
    ('index read dates', ['build/hub-read-dates.py', '--apply']),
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
    ('sitemaps', ['build/build-sitemaps.py']),
    ('indexnow ping', ['build/submit-indexnow.py']),
    # reports, not gates: an identical price block can be real, a hub mismatch can be one page
    ('duplicate price blocks', ['build/check-dup-prices.py']),
    ('hub audit', ['build/audit-hubs.py', '--json']),
]
GATES = [
    # first: a page that an interrupted write left empty must show up before anything else passes
    ('empty pages', ['build/check-empty-pages.py']),
    ('market claims', ['build/check-market-claims.py']),
    ('cheapest notes', ['build/audit-cheapest-notes.py']),
    ('cheapest articles', ['build/audit-article-cheapest.py']),
    ('dedupe pages', ['build/dedupe-pages.py', '--apply']),
    ('same model same price', ['build/check-same-model-same-price.py']),
    ('page sizes', ['build/check-shrunk-files.py']),
    ('hero + sitemap count', ['build/check-hero.py']),
    ('page shell + disclosure', ['build/check-shell.py']),
    ('one document per page', ['build/check-single-doc.py']),
    ('no throwaway paths', ['build/check-hardcoded-paths.py']),
    ('index title claims', ['build/check-index-claims.py']),
    ('no amazon prices', ['build/check-amazon-prices.py']),
    ('consumable yields', ['build/check-consumable-claims.py']),
    ('section pages', ['build/check-section-pages.py']),
    ('conflict markers', ['build/check-conflict-markers.py']),
    ('dates in fields', ['build/check-date-in-fields.py']),
    ('section descriptions', ['build/check-section-descriptions.py']),
    ('cards', ['build/check-cards.py']),
    ('page IDs', ['build/check-page-ids.py']),
    ('page dates', ['build/check-dates.py']),
    # written copy goes on before the price gate, so a price that leaked into it is caught
    ('editorial', ['build/apply-editorial.py', '--apply']),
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
    ('all sections linked', ['build/check-sections-in-prices.py']),
    ('hub tags', ['build/check-hub-tags.py']),
    ('price conflicts', ['build/check-price-conflicts.py']),
    ('offer availability', ['build/offer-availability.py', '--apply']),
    ('availability', ['build/check-availability.py']),
    ('all-sections nav', ['build/add-all-sections-nav.py', '--apply']),
    ('hub model lists', ['build/link-orphans.py', '--apply']),
    ('offer price sync', ['build/sync-offer-price.py', '--apply']),
    ('page identity', ['build/check-page-identity.py']),
    ('compare stock', ['build/check-compare-stock.py']),
    ('no-price alternatives', ['build/add-current-alternatives.py', '--apply']),
    ('no-price gate', ['build/check-no-price.py']),
    ('doubled words', ['build/fix-doubled-words.py', '--apply']),
    ('doubled words gate', ['build/check-doubled-words.py']),
    ('amazon labels', ['build/check-amazon-labels.py']),
    ('hub crumbs', ['build/add-crumbs.py']),
    ('internal links', ['build/check-links.py']),
    ('stock notice', ['build/check-stock-notice.py']),
    ('price dates', ['build/check-prices.py']),
    ('hub read dates', ['build/check-hub-dates.py']),
    ('models', ['build/check-models.py']),
    # a dp/ASIN is a promise about one exact model: it needs a read on amazon.eg behind it
    ('amazon asins', ['build/check-asins.py']),
    # a row under a price-band heading has to be inside that band, and a product may not
    # appear twice in one table: «أقل من 500 جنيه» over a 25,839 EGP cot is a broken page
    ('hub price bands', ['build/check-hub-bands.py']),
    ('duplicate rows', ['build/check-dup-rows.py']),
]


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


def main():
    # THE RULE: every step that writes a file runs before every step that only reads one.
    # A gate that answers on a tree that a later step then changes is not a gate: it reports
    # green on a page it never saw the final version of. That is exactly how «all sections
    # linked» passed inside finish.py and failed when run on the same tree by hand — a write
    # step sat between the gates. New write steps go in STEPS, or anywhere in GATES with
    # --apply: they are pulled forward automatically. New gates go after them.
    print('page universe             %d html pages' % universe())
    failed = [l for l, c in present(STEPS) if run(l, c) != 0]
    print('-' * 60)
    gates = present(GATES)
    writes = [(l, c) for l, c in gates if '--apply' in c]
    checks = [(l, c) for l, c in gates if '--apply' not in c]
    for label, cmd in writes:
        if run(label, cmd) != 0:
            failed.append(label)
    print('-' * 60)
    bad = [l for l, c in checks if run('gate: ' + l, c) != 0]
    print('-' * 60)
    print('writes run                %d, gates run %d, over %d html pages'
          % (len(writes), len(checks), universe()))
    if failed or bad:
        print('FAILED:', ', '.join(failed + bad))
        return 1
    print('site is consistent')
    return 0


if __name__ == '__main__':
    sys.exit(main())
