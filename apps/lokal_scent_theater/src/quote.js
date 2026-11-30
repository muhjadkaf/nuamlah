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
  const groups = [['Top', notes?.top], ['Heart', notes?.heart], ['Base', notes?.base]];
  return groups
    .filter(([, values]) => values?.length)
    .map(([label, values]) => `<div><span>${label}</span><strong>${values.join(' · ')}</strong></div>`)
    .join('');
}

function esc(s) { return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
function qrImgUrl(data, size = 220) { return `https://api.qrserver.com/v1/create-qr-code/?size=${size}x${size}&margin=10&data=${encodeURIComponent(data)}`; }

function render(quote) {
  document.querySelector('#quote-id').textContent = `No. ${quote.id}`;
  document.querySelector('#quote-name').textContent = quote.name ?? `Parfum ${brand.wordmark}`;
  document.querySelector('#quote-variant').textContent = `${quote.variant ?? 'EDP'} · ${quote.family ?? 'Parfum'}`;
  document.querySelector('#quote-notes').innerHTML = notesHtml(quote.notes);
  const b = quote.bottle;
  const bottleEl = document.querySelector('#quote-bottle');
  if (bottleEl) {
    if (b) {
      bottleEl.hidden = false;
      const size = [b.volumeMl && `${b.volumeMl} ml`, b.widthCm && b.heightCm && b.depthCm && `${b.widthCm}×${b.heightCm}×${b.depthCm} cm`].filter(Boolean).join(' · ');
      bottleEl.innerHTML = `<div><span>Botol</span><strong>${esc([b.baseId, b.finish, b.capFinish, b.dye].filter(Boolean).join(' · '))}</strong></div>${size ? `<div><span>Ukuran</span><strong>${esc(size)}</strong></div>` : ''}`;
    } else { bottleEl.hidden = true; bottleEl.innerHTML = ''; }
  }
  const desc = document.querySelector('#quote-desc');
  if (desc) { desc.textContent = quote.description || ''; desc.hidden = !quote.description; }
  document.querySelector('#quote-price').textContent = quote.price
    ? `Rp${Number(quote.price).toLocaleString('id-ID')}`
    : 'Hubungi kak';
  document.querySelector('#quote-note').textContent = quote.priceNote ?? '';
  const link = quote.orderUrl || quote.url || '';
  const fullLink = link ? new URL(link, location.origin).toString() : '';
  const qr = quote.qrUrl || (fullLink ? qrImgUrl(fullLink) : '');
  const qrWrap = document.querySelector('#quote-qr-wrap');
  if (qrWrap) {
    qrWrap.hidden = !qr;
    const img = document.querySelector('#quote-qr-img');
    if (img && qr) img.src = qr;
    const a = document.querySelector('#quote-order-link');
    if (a) { a.href = fullLink || '#'; a.textContent = fullLink ? 'Buka tautan pemesanan' : ''; a.hidden = !fullLink; }
  }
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
