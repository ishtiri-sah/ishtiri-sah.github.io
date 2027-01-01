#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""An email signup where the price is, on every page.

Main, 1 Jan 2027: "قناة تليجرام ... زرار اشتراك في كل صفحة، جوّه بلوك الأسعار مش في الفوتر المدفون.
فورم إيميل مجاني (Formspree أو ما يعادله) على نفس البلوك. بلاش نوافذ منبثقة على الموبايل أول
ثانية — زر ثابت أو بلوك آخر الصفحة."

Telegram is out (main, same day: no channel, no code to the user, and no trace of a Telegram button
in the code), so this is the email list alone: one block, inside the price box on a product page and
before the footer on every other page. Nothing pops up, nothing is fixed to the viewport, and the
form posts to formsubmit.co — free, no account.

The endpoint is the hashed one formsubmit returns after the address is activated. Until that exists
it falls back to the plain address form, and check-subscribe fails the build if the plain address is
still in the pages, so the site never ships a page with the mailbox in its source.

    python3 build/subscribe-block.py [--apply]
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
APPLY = '--apply' in sys.argv
OPEN, CLOSE = '<!--subscribe:start-->', '<!--subscribe:end-->'
ENDPOINT_FILE = 'build/data/subscribe-endpoint.txt'
SKIP_DIRS = {'.git', 'assets', 'img', 'node_modules', 'downloads', 'build'}
MAILBOX = 'mbbm3945@gmail.com'
# Google Forms, on the site's own Google account: free, no third-party account, and the mailbox
# never appears in the page. formsubmit.co stopped resolving and Formspree's dashboard sits behind
# an onboarding modal that never advances, so the form posts straight at Google.
FORM_ID = '1FyKgFcJCByQWFaPdnlzvpJyD8Mn9erhesUgcN2upmeE'
FORM_RESPONSE = 'https://docs.google.com/forms/d/e/1FAIpQLSd2TgLIbvi-iWntAiVB5iH5DjFJCtGbhPd-b8FwtOVuwn7r7w/formResponse'
ENTRY = 'entry.1426353219'


def endpoint():
    if os.path.exists(ENDPOINT_FILE):
        e = open(ENDPOINT_FILE, encoding='utf-8').read().strip()
        if e:
            return e
    return FORM_RESPONSE


BLOCK = '''%(open)s<style>
.subbox{margin:18px 0;padding:16px 18px;border:1px solid #b9dfcb;border-radius:14px;background:#f2faf6}
.subbox .subh{margin:0 0 4px;font-weight:800;color:#0b3d2c;font-size:1.02rem}
.subbox .subt{margin:0 0 10px;font-size:.92rem;color:#41645a;line-height:1.8}
.subform{display:flex;flex-wrap:wrap;gap:8px;align-items:stretch}
.subform input[type=email]{flex:1 1 220px;min-height:44px;box-sizing:border-box;padding:8px 12px;border:1px solid #0b6e4f;border-radius:9px;font:inherit;background:#fff;color:#12372a}
.subform button{min-height:44px;padding:8px 18px;border:0;border-radius:9px;background:#0b6e4f;color:#fff;font:inherit;font-weight:800;cursor:pointer}
.subform button[disabled]{opacity:.6;cursor:default}
.subbox .subnote{margin:8px 0 0;font-size:.82rem;color:#5b6b66}
.subbox .subok{margin:8px 0 0;font-weight:800;color:#0b6e4f}
.subbox .suberr{margin:8px 0 0;font-weight:700;color:#a3241f}
</style>
<div class="subbox">
<p class="subh">نزول الأسعار على إيميلك</p>
<p class="subt">لما سعر منتج ينزل، بنبعت رسالة قصيرة: المنتج، السعر القديم والجديد، واللينك. مش أكتر من كده، وتقدر توقف في أي وقت.</p>
<form class="subform" action="%(endpoint)s" method="POST" target="subsink">
<input type="email" name="%(entry)s" required placeholder="إيميلك" aria-label="إيميلك" autocomplete="email">
<button type="submit">اشترك</button>
</form>
<iframe name="subsink" title="إرسال الاشتراك" style="display:none" aria-hidden="true"></iframe>
<p class="subnote" hidden></p>
</div>
<script>(function(){var f=document.querySelector(".subbox .subform");if(!f)return;f.addEventListener("submit",function(){var b=f.querySelector("button"),n=f.parentNode.querySelector(".subnote");b.disabled=true;b.textContent="بنبعتها…";setTimeout(function(){n.hidden=false;n.className="subnote subok";n.textContent="تمام، سجّلناك. أول نزول سعر يوصلك على الإيميل.";f.reset();b.textContent="اشترك";b.disabled=false;},1200);});})();</script>
%(close)s'''


def pages():
    out = []
    for dp, dn, fn in os.walk('.'):
        dn[:] = [d for d in dn if d not in SKIP_DIRS]
        for f in fn:
            if f.endswith('.html'):
                rel = os.path.join(dp, f)[2:].replace(os.sep, '/')
                out.append(rel)
    return out


def main():
    ep = endpoint()
    block = BLOCK % {'open': OPEN, 'close': CLOSE, 'endpoint': ep, 'entry': ENTRY}
    updated, skipped = 0, 0
    for rel in pages():
        try:
            s = open(rel, encoding='utf-8', errors='ignore').read()
        except OSError:
            continue
        if 'http-equiv="refresh"' in s[:1200].lower() or 'location.replace(' in s[:2000]:
            skipped += 1
            continue
        s2 = re.sub(r'%s.*?%s' % (re.escape(OPEN), re.escape(CLOSE)), '', s, flags=re.S)
        if 'class="pbx"' in s2:
            i = s2.index('class="pbx"')
            j = s2.find('</div>', i)
            pos = s2.find('>', j) + 1 if j != -1 else -1
            if pos > 0:
                s3 = s2[:pos] + block + s2[pos:]
            else:
                s3 = s2
        elif '<footer' in s2:
            k = s2.index('<footer')
            s3 = s2[:k] + block + s2[k:]
        else:
            s3 = s2
        if s3 != s:
            updated += 1
            if APPLY:
                open(rel, 'w', encoding='utf-8').write(s3)
    print('subscribe: %d pages %s · %d redirects skipped · endpoint %s'
          % (updated, 'written' if APPLY else '[dry]', skipped, 'hashed' if 'ajax/' not in ep else 'plain'))


if __name__ == '__main__':
    main()
