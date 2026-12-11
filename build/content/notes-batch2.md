# batch 2 research notes (saved 2026-12-09 18:49 EET)

## c42 — سخانات غاز (gas water heaters) candidates, all from maker pages
1) TORNADO GHM-10TD2 — https://www.elarabygroup.com/ar/tornado-gas-water-heater-10-litre-digital-screen-white-color-ghm-10td2
   10 L, digital screen showing temp, works on LPG + natural gas, gas pressures: LPG 3000 Pa / natural 2000 Pa / mixed 1000 Pa,
   electronic ignition (automatic continuous spark, water-controlled), external control, copper heat exchanger, natural exhaust,
   water-temp dial + flame-power dial + flame-failure safety cut-off + battery indicator, gas/water-pressure/temp control,
   inlets: gas 1/2", cold water 1/2", hot out 1/2", dims HxWxD 550x330x175 mm, flue 110 mm, made in Egypt, 3-year full warranty.
   CAVEAT: page says "متوقف إنتاجه" (discontinued) — must be presented as such or not used as a pick.
2) TORNADO GHE-10CTEMP-W — https://www.elarabygroup.com/ar/tornado-gas-water-heater-10-l-petroleum-gas-white-ghe-10ctemp-w
   (page fetched but spec block not yet extracted; re-fetch and grep for السعة/الأبعاد/الضمان)
3) FRESH Silver F LNG 10 L — https://fresh.com.eg/ar/products/fresh-gas-water-heater-10-liters-silver-f-lng
   10 L, LNG, colour silver, dims 615 H x 165 W x 345 D mm, 3-year internal + 3-year external warranty, product code 500021925.
   CAVEAT: currently "غير متوفر" (out of stock) — note availability honestly, no price.
Still needed: a third in-stock, sourced pick (search elarabygroup/fresh for another 10 L gas model, or 6 L for small flats).

## p23 — guide idea: سخان غاز ولا كهربائي؟ (gas vs electric)
Facts usable from the same maker pages: gas pressures above; safety items a gas heater should have (flame-failure cut-off,
battery indicator, temp/power dials); electric Pro1 Eco figures already on c41 (50/80/100 L, 1.5 kW, 1.45/2.37/3.19 h, 8 bar, 17/22/26 kg);
general maintenance rules from the Fresh FAQ (annual descaling, 49 C set point, water pressure <= 5.5 bar, T&P valve behaviour).
Do NOT quote prices or running-cost numbers that are not dated and sourced.

## Reminder of pipeline
build/gen.py (head/header/footer from c01.html; model_card, table, aside_block, related_block), build/content_*.py, build/run.py
(renders + wires sitemap/sitemap-2026, cat-home, comps, homepage strip, search idx), build/check.py. Cut head at <header class="top">.
Slugs already taken: c30 (sibling), c40, c41, p20, p21, p22. Next free: c42, c43, p23, p24.
