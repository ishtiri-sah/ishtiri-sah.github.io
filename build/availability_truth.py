#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""One answer to one question: does this page say the product is not available?

Three scripts used to answer it three ways — a comment marker, a CSS class, a phrase, and one
of them any mention of «غير متوفر» anywhere on the page. They disagreed on five kitchen pages
and the gates contradicted each other. This is the only place that decides now.

    from availability_truth import page_says_out_of_stock
"""
MARKERS = (
    '<!--unavailable-notice-->',
    'class="unavail"',
    'غير متوفر حاليًا',
    'مش معروض للبيع',
    # the wording a page gets when the shop stopped selling the product it was read from
    # (mark-2b-dead.py). Without it the schema gate saw no notice and the availability writers
    # read those pages as on sale.
    'المنتج مش متاح دلوقتي على المتجر',
)


def page_says_out_of_stock(text):
    """True when the page itself states the product is not on sale."""
    return any(m in text for m in MARKERS)
