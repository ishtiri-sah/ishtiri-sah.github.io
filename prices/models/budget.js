'use strict';
(() => {
  const tool = document.querySelector('#budget');
  const form = document.querySelector('#budget-form');
  const input = document.querySelector('#budget-input');
  const reset = document.querySelector('#budget-reset');
  const status = document.querySelector('#budget-status');
  const headings = [...document.querySelectorAll('#budget-results > .sec-h')];
  const normalize = text => text.replace(/[٠-٩۰-۹]/g, digit => String(digit.charCodeAt(0) % 16));
  const parse = text => {
    const plain = normalize(text.trim());
    if (!/^(?:[0-9]+|[0-9]{1,3}(?:[,٬ ][0-9]{3})+)$/.test(plain)) return null;
    const value = Number(plain.replace(/[,٬ ]/g, ''));
    return Number.isSafeInteger(value) && value > 0 ? value : null;
  };
  const groups = headings.map(heading => ({ heading, table: heading.nextElementSibling,
    rows: [...heading.nextElementSibling.querySelectorAll('tbody tr')].map(row => {
      const value = row.querySelector('td.num')?.textContent.trim().match(/^([0-9٠-٩۰-۹,٬ ]+)\s+جنيه$/);
      return { row, price: value ? parse(value[1]) : null };
    })
  }));
  if (!groups.length || groups.some(group => !group.rows.length || group.rows.some(row => row.price === null))) return;
  const total = groups.reduce((sum, group) => sum + group.rows.length, 0);
  const display = new Intl.NumberFormat('en-US');
  function render(limit, sync) {
    let count = 0;
    for (const group of groups) {
      let visible = false;
      for (const entry of group.rows) {
        const show = limit === null || entry.price <= limit;
        entry.row.hidden = !show;
        visible ||= show;
        count += Number(show);
      }
      group.heading.hidden = group.table.hidden = !visible;
    }
    input.removeAttribute('aria-invalid');
    reset.hidden = limit === null;
    status.textContent = limit === null ? `كل الموديلات (${display.format(total)})` : count
      ? `النتائج: ${display.format(count)} من ${display.format(total)} حتى ${display.format(limit)} جنيه.`
      : `مفيش نتيجة بسعر ${display.format(limit)} جنيه أو أقل في الفهرس. جرّب مبلغ أعلى أو اعرض الكل.`;
    if (sync) {
      const url = new URL(location.href);
      if (limit === null) url.searchParams.delete('budget');
      else url.searchParams.set('budget', String(limit));
      history.replaceState(null, '', url);
    }
  }
  form.addEventListener('submit', event => {
    event.preventDefault();
    const limit = parse(input.value);
    if (limit === null) {
      input.setAttribute('aria-invalid', 'true');
      status.textContent = 'اكتب مبلغ بالجنيه أكبر من صفر، زي 25000.';
      input.focus();
      return;
    }
    render(limit, true);
  });
  reset.addEventListener('click', () => { input.value = ''; render(null, true); input.focus(); });
  const preset = parse(new URL(location.href).searchParams.get('budget') || '');
  if (preset !== null) input.value = String(preset);
  tool.hidden = false;
  render(preset, false);
})();
