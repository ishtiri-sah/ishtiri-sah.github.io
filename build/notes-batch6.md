# batch 6 research (2026-12-09 19:55 EET) — kitchen

## cookers (بوتاجاز) — what the maker pages actually publish
FRESH جامبو ستانلس 90×60 / 5 شعلة — https://fresh.com.eg/ar/products/fresh-gas-cooker-jumbo-stainless-90-60
  5 burners, 90×60, stainless, oven fan: نعم, "الأمان: لا" (page literally says no safety feature listed), warranty 5 in + 5 out,
  dims: height 85 cm, depth 60 cm, product code 500016271. Page shows a price — NEVER publish it.
FRESH بروفيشنال أسود 90×60 / 5 شعلة — https://fresh.com.eg/ar/products/fresh-gas-cooker-professional-stainless-93
  5 burners, 90×60, black, warranty 5+5, height 85 cm, depth 60 cm.
GAP: Tornado (elarabygroup) has NO free-standing 90×60 5-burner cooker — only built-in hobs (GHV-M90CCU-G, GHV-M60CSU-S) and built-in ovens (GO-VM60CSU-S).
  So a "بوتاجاز" comparison has only two Fresh models with thin spec sheets (no burner power, no oven volume, no ignition type).
  Decision: don't ship a thin 2-model cooker page. Better kitchen page: 3 maker pages with real spec tables, e.g.
  محضر طعام/خلاط (Tornado + Fresh + Moulinex/Kenwood on elarabygroup), or بوتاجاز بلت إن (hob) vs free-standing as a guide.

## pipeline status
- build/run5.py is the current renderer (c45/p26). Copy it for the next batch, change the PAGES tuple + HUB_CARDS + COMP_CARDS + homepage extra + idx entries.
- ALWAYS end with: python3 build/sitemap-build.py  (binding rule from main: never write the sitemap by hand)
- Homepage: appliance pages go in the "أجهزة البيت" section, NOT the winter strip. run5 inserts into the winter strip; move the two cards to the house section with the same python snippet used in batch 4/5.
- og: google-chrome --headless=new --window-size=1200,630 --screenshot=/tmp/site/og-<slug>.png file:///tmp/site/<slug>.html
- push: acquire cloud browser -> settings/tokens/new?scopes=repo&description=... -> find "Generate token" -> click -> read ghp_ token -> file -> push -> delete file -> report site outcome -> release lease.
