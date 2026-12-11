# -*- coding: utf-8 -*-
"""Pages a rebuild must not generate.

RETIRED: slugs that some module still defines but that are not live pages any more
         (their links were pointed at the surviving page). Generating them would
         create duplicate URLs.
STATIC : pages with no module that reproduces them; their live HTML is the source.
         A rebuild leaves them alone.
"""

RETIRED = {'p37.html', 'p39.html', 'p40.html', 'p42.html', 'p49.html', 'c67.html'}

STATIC = set()  # filled in by the audit: pages with no matching module are skipped anyway
