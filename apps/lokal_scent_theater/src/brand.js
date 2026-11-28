/**
 * Satu engine teater 3D, dua brand: LOKAL (scent.lokal.or.id) dan ALKAFF
 * (alkaf.lokal.or.id). Brand dipilih dari `?brand=` atau hostname; default
 * tetap `lokal` supaya perilaku lama tidak berubah.
 *
 * Bus Alkaff memakai kontrak deploy/serve.py: state dikirim "flat" dan cursor
 * awal -1 (tanpa replay). Bus Lokal memakai server/api.js: state dibungkus
 * `{ channel, state }` dan cursor awal 0.
 */

export const BRANDS = Object.freeze({
  lokal: Object.freeze({
    id: 'lokal',
    wordmark: 'LOKAL',
    subtitle: 'SCENT THEATER',
    consoleTitle: 'LOKAL Live Console',
    quoteLabel: 'QUOTATION · LOKAL',
    coinBoardTitle: 'PAKET KOIN LOKAL',
    defaultKeyword: 'kopi dingin',
    quickKeywords: ['kopi dingin', 'marbella', 'office', 'hadiah', 'attar', 'urban', 'fruity'],
    api: '/api',
    control: '/control',
    stateMode: 'nested',
    cursorStart: 0,
    quotePrefix: 'LOK',
    liveQueue: true,
    // Theater SCENT disajikan portrait 9:16 untuk TikTok LIVE.
    portrait: true,
    source: 'lokal-live-console',
    theaterSource: 'lokal-theater-controls',
  }),
  alkaff: Object.freeze({
    id: 'alkaff',
    wordmark: 'ALKAFF',
    subtitle: 'SCENT THEATER',
    consoleTitle: 'ALKAFF Live Console',
    quoteLabel: 'QUOTATION · ALKAFF',
    coinBoardTitle: 'PAKET KOIN ALKAFF',
    defaultKeyword: 'kopi',
    quickKeywords: ['kopi', 'vanilla', 'marbella', 'office', 'attar', 'floral', 'gift', 'oud'],
    api: '/alkaff/api',
    control: '/alkaff/control',
    stateMode: 'flat',
    cursorStart: -1,
    quotePrefix: 'ALK',
    // Alkaff memakai konsol simulasi; tidak ada connector/antrian gift TikTok.
    liveQueue: false,
    // Warisan ALKAFF tetap landscape penuh sampai diminta diubah.
    portrait: false,
    source: 'namlah-alkaff-console',
    theaterSource: 'alkaff-scent-theater',
  }),
});

/** Hostname boleh membawa port; cukup cek substring merek. */
export function resolveBrandId({ search = '', hostname = '' } = {}) {
  const requested = new URLSearchParams(search).get('brand')?.toLowerCase().trim();
  if (requested && Object.hasOwn(BRANDS, requested)) return requested;
  if (/alkaf/i.test(String(hostname))) return 'alkaff';
  return 'lokal';
}

export function getBrand(id) {
  return BRANDS[id] ?? BRANDS.lokal;
}
