/**
 * Normalisasi resep parfum hasil konsultasi LIVE sebelum dikirim ke Namlah.
 *
 * Modul ini sengaja murni (tanpa I/O) supaya bisa diuji tanpa Odoo:
 * alias penonton bukan userId TikTok, klaim kosmetik/medik ditolak, dan nama
 * penonton hanya dipakai bila ada opt-in.
 */

const ALIAS_RE = /^[A-Za-z0-9._-]{1,32}$/;
const BOTTLE_TYPES = new Set(['rollon', 'spray', 'usap']);
const ALLOWED_INTENTS = new Set(['auto', 'existing', 'custom']);
const CLAIM_BLOCKLIST = [
  '24 jam', 'bebas alergi', 'afrodisiak', 'menghangatkan tubuh',
  'formula produksi', 'komposisi resmi', 'gratis', 'diskon',
  'auto-dm', 'auto dm', 'obat', 'menyembuhkan', 'dijamin',
  'halal tanpa bukti', 'halal',
];

export class RecipeError extends Error {
  constructor(code, message, status = 422) {
    super(message);
    this.name = 'RecipeError';
    this.code = code;
    this.status = status;
  }
}

function cleanText(value, max = 1000) {
  return String(value ?? '').replace(/\s+/g, ' ').trim().slice(0, max);
}

function flattenNotes(notes) {
  if (Array.isArray(notes)) return notes.map((item) => cleanText(item, 80)).filter(Boolean).join(' · ');
  if (notes && typeof notes === 'object') {
    return Object.values(notes)
      .flatMap((values) => (Array.isArray(values) ? values : [values]))
      .map((item) => cleanText(item, 80))
      .filter(Boolean)
      .join(' · ');
  }
  return cleanText(notes);
}

function assertClaims(...values) {
  const combined = values.filter(Boolean).join(' ').toLowerCase();
  const blocked = CLAIM_BLOCKLIST.find((phrase) => combined.includes(phrase));
  if (blocked) throw new RecipeError('CLAIM_NOT_ALLOWED', `Klaim tidak diizinkan: "${blocked}".`);
}

/**
 * @param {object} body payload dari theater/konsol.
 * @returns {{alias:string, themeRef:string, notesAman:string, bottleType:string,
 *   variant:string, productRef:string, productName:string, family:string,
 *   labelName:string, consentOptIn:boolean, intent:string, price:number|null,
 *   quoteId:string}}
 */
export function buildRecipe(body = {}) {
  const alias = cleanText(body.alias ?? body.userId ?? body.username ?? 'viewer_demo', 32);
  if (!ALIAS_RE.test(alias)) {
    throw new RecipeError('INVALID_ALIAS', 'Alias harus 1-32 karakter A-Z, a-z, 0-9, titik, underscore, atau dash.');
  }

  const themeRef = cleanText(body.themeRef ?? body.theme ?? body.family, 80);
  if (!themeRef) throw new RecipeError('MISSING_THEME', 'Tema atau keluarga aroma wajib diisi.');

  const notesAman = flattenNotes(body.notesAman ?? body.notes);
  if (!notesAman) throw new RecipeError('MISSING_NOTES', 'Catatan aroma wajib diisi.');

  const consentOptIn = body.consentOptIn === true;
  const labelName = consentOptIn ? cleanText(body.labelName, 32) : '';
  assertClaims(themeRef, notesAman, labelName, body.productName);

  const bottleTypeRaw = String(body.bottleType ?? 'spray').toLowerCase().trim();
  const bottleType = BOTTLE_TYPES.has(bottleTypeRaw) ? bottleTypeRaw : 'spray';
  const intent = ALLOWED_INTENTS.has(String(body.intent ?? 'custom')) ? String(body.intent) : 'custom';
  const variant = cleanText(body.variant ?? 'EDP', 16).toUpperCase() || 'EDP';
  const productRef = cleanText(body.productRef ?? body.productId, 64);
  const productName = cleanText(body.productName ?? body.name ?? themeRef, 120);
  const family = cleanText(body.family, 80);
  const priceRaw = body.price;
  const price = priceRaw === null || priceRaw === undefined || priceRaw === ''
    ? null
    : Number(priceRaw);
  if (price !== null && (!Number.isFinite(price) || price < 0)) {
    throw new RecipeError('INVALID_PRICE', 'Harga tidak valid.');
  }
  const quoteId = cleanText(body.quoteId, 64);

  return {
    alias,
    themeRef,
    notesAman,
    bottleType,
    variant,
    productRef,
    productName,
    family,
    labelName,
    consentOptIn,
    intent,
    price,
    quoteId,
  };
}
