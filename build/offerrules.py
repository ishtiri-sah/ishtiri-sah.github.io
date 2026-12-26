#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""One definition of a valid offer, shared by the pass that writes schema and the gate that checks it.

Main, 26 Dec: «خلّي التعريف واحد في مكان واحد». Two copies of this rule had already disagreed once
— the pass stripped a `Discontinued` offer that the delisted-pages gate requires — and a third state
would have caused the same argument again.

A valid offer carries price, priceCurrency, availability and url. An offer whose availability is
Discontinued is valid without a price: the product is not for sale, and that is a state the site
declares on purpose.
"""
REQUIRED = ('price', 'priceCurrency', 'availability', 'url')
DISCONTINUED = 'Discontinued'


def is_valid_offer(offer):
    if not isinstance(offer, dict):
        return False
    if DISCONTINUED in str(offer.get('availability', '')):
        return True
    return all(k in offer and str(offer[k]).strip() for k in REQUIRED)


def offers_of(node):
    off = node.get('offers')
    if not off:
        return []
    return off if isinstance(off, list) else [off]


def valid_offers(node):
    return [o for o in offers_of(node) if is_valid_offer(o)]
