// The one price extractor a browser read may use (main, 31 Dec 2026).
//
// Why this file exists: on 31 Dec three 2B pages were recorded at 11,699 / 1,499 / 7,299 while
// the shop was selling them at 9,499 / 1,099 / 5,499. The read used `.product-info-main .price`,
// which is the FIRST price in the block — and on 2B that is the struck-through old price. The
// selling price is `[data-price-type=finalPrice]`, and the crossed one is `[data-price-type=oldPrice]`.
//
// Rules, so this cannot happen again:
//   1. price = finalPrice only. Never a generic `.price`.
//   2. oldPrice, when present, is recorded as `was` — never as the price.
//   3. no finalPrice on the page means there is no read: report it, do not fall back.
//   4. a read that cannot say how it was read and where from is not a read.
//   5. the price must be STABLE before it is recorded: 2B fills finalPrice late, and a read taken
//      too early catches an intermediate number. On 31 Dec a 2-second wait produced 19 "price
//      changes" of which at least 4 were the page still rendering (avvento-v14 read 7,499 and
//      14,449 on two attempts). The extractor therefore returns a promise: it reads the price,
//      waits 1.5s, reads again, and only reports when both agree.
//
// Paste into the page (tools cloud_browser execute-js --script "$(cat build/price-read.js)").
// It returns JSON the agent writes to price-history.jsonl as {page, store, price, was, available,
// read_at, source, method:"browser"}.
(async function () {
  function num(el) {
    if (!el) return null;
    var t = (el.innerText || '').replace(/[^\d.,]/g, '');
    t = t.replace(/,/g, '');
    if (!t || isNaN(parseFloat(t))) return null;
    return Math.round(parseFloat(t));
  }
  var final = num(document.querySelector('[data-price-type=finalPrice] .price'));
  var old = num(document.querySelector('[data-price-type=oldPrice] .price'));
  var store = /2b\.com\.eg/.test(location.host) ? '2b'
            : /raneen\.com/.test(location.host) ? 'raneen'
            : /samsung\.com/.test(location.host) ? 'samsung' : 'other';
  // raneen keeps one price and no old-price element; its final price is price-final_price
  if (final === null && store === 'raneen') {
    final = num(document.querySelector('.price-final_price .price'));
    if (old === null) old = num(document.querySelector('.old-price .price'));
  }
  // samsung publishes the selling price in the product JSON-LD, which is also the final price
  if (final === null && store === 'samsung') {
    var ld = [].slice.call(document.querySelectorAll('script[type="application/ld+json"]'))
      .map(function (s) { return s.textContent; }).join(' ');
    var m = ld.match(/"price"\s*:\s*"?([\d.]+)"?/);
    if (m) final = Math.round(parseFloat(m[1]));
  }
  var text = document.body.innerText.replace(/\s+/g, ' ');
  var oos = /غير متوفر|نفدت الكمية|نفذت الكمية|Out of stock|Sold out/i.test(text);
  // rule 5: read twice, 1.5s apart, and only report a price that did not move
  var first = final;
  await new Promise(function (r) { setTimeout(r, 1500); });
  var f2 = num(document.querySelector('[data-price-type=finalPrice] .price'));
  var stable = (first === f2);
  if (!stable) final = null;
  return JSON.stringify({
    url: location.href,
    store: store,
    price: final,          // null = no read, never a substitute
    was: old,              // the crossed-out price, when the shop shows one
    available: oos ? 'out' : 'in_stock',
    method: 'browser',
    stable: stable,        // false = the page was still rendering; treat as no read
    read_at: new Date().toISOString().slice(0, 16)
  });
})();
