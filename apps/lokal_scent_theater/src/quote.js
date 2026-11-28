import './styles.css';

import { getBrand, resolveBrandId } from './brand.js';

const brand = getBrand(resolveBrandId({ search: location.search, hostname: location.hostname }));
const pathMatch = location.pathname.match(/\/quote\/([A-Za-z0-9-]+)/);
const id = pathMatch?.[1] ?? new URLSearchParams(location.search).get('id');
const ctaButton = document.querySelector('#quote-cta');

function applyBrandChrome() {
  document.querySelectorAll('[data-brand-wordmark]').forEach((node) => {
    node.textContent = brand.wordmark;
  });
  document.title = `Quotation ${brand.wordmark}`;
}

applyBrandChrome();

function notesHtml(notes) {
  const groups = [
    ['Top', notes?.top],
    ['Heart', notes?.heart],
    ['Base', notes?.base],
  ];
  return groups
    .filter(([, values]) => values?.length)
    .map(([label, values]) => `<div><span>${label}</span><strong>${values.join(' · ')}</strong></div>`)
    .join('');
}

function render(quote) {
  document.querySelector('#quote-id').textContent = `No. ${quote.id}`;
  document.querySelector('#quote-name').textContent = quote.name ?? `Parfum ${brand.wordmark}`;
  document.querySelector('#quote-variant').textContent = `${quote.variant ?? 'EDP'} · ${quote.family ?? 'Parfum'}`;
  document.querySelector('#quote-notes').innerHTML = notesHtml(quote.notes);
  document.querySelector('#quote-price').textContent = quote.price
    ? `Rp${quote.price.toLocaleString('id-ID')}`
    : 'Hubungi kak';
  document.querySelector('#quote-note').textContent = quote.priceNote ?? '';
  document.title = `Quotation ${quote.name ?? brand.wordmark}`;
  ctaButton.dataset.keyword = `DM ${quote.cta ?? 'QUOTE'}`;
  ctaButton.textContent = `Salin: DM ${quote.cta ?? 'QUOTE'}`;
}

ctaButton.addEventListener('click', async () => {
  const keyword = ctaButton.dataset.keyword ?? 'DM QUOTE';
  try {
    await navigator.clipboard.writeText(keyword);
    ctaButton.textContent = 'Tersalin ✓';
  } catch {
    ctaButton.textContent = keyword;
  }
});

function showMissing() {
  document.querySelector('#quote-name').textContent = 'Quotation tidak ditemukan';
  document.querySelector('#quote-note').textContent = 'Link mungkin sudah kedaluwarsa. Silakan minta quotation baru di LIVE.';
}

if (id) {
  const local = new URLSearchParams(location.search).get('local') === '1';
  if (local) {
    try {
      const saved = localStorage.getItem(`scent-quote:${brand.id}:${id}`);
      if (!saved) throw new Error('not found');
      render(JSON.parse(saved));
    } catch {
      showMissing();
    }
  } else {
    try {
      const api = new URLSearchParams(location.search).get('api') || brand.api;
      const response = await fetch(`${api}/quote/${encodeURIComponent(id)}`);
      if (!response.ok) throw new Error('not found');
      render(await response.json());
    } catch {
      showMissing();
    }
  }
} else {
  document.querySelector('#quote-name').textContent = `Quotation ${brand.wordmark}`;
  document.querySelector('#quote-note').textContent = 'Buka link quotation yang dibagikan host saat LIVE.';
}
