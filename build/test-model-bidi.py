"""Regression checks for LTR model codes in Arabic display text."""
from model_bidi import isolate_html

markup = '''<!doctype html><html dir="rtl"><head><title>لينوفو 27-10</title><script type="application/ld+json">{"name":"لينوفو 27-10"}</script></head><body><p><a href="/27-10/">لينوفو 27-10 و25-10، اتش بي 4A8D6A وتي بي لينك DIR-806A وTP-Link. سعة 12/256 جيجا.</a></p><p>مقروء 17 ديسمبر 2026: 6,029 جنيه، 2026-12-17</p><p><bdi>27-10</bdi><span dir="ltr">HP M111w</span> وراوتر DWR-930M</p></body></html>'''
updated = isolate_html(markup)
assert updated == isolate_html(updated)
for token in ['27-10','25-10','4A8D6A','DIR-806A','DWR-930M','TP-Link','12/256']:
    assert f'>{token}</span>' in updated, token
for s in ['<title>لينوفو 27-10</title>','{"name":"لينوفو 27-10"}','href="/27-10/"','مقروء 17 ديسمبر 2026: 6,029 جنيه، 2026-12-17','<bdi>27-10</bdi><span dir="ltr">HP M111w</span>']:
    assert s in updated, s
print('bidi regression checks passed')
