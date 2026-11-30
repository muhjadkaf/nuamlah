/**
 * Katalog digital botol yang benar-benar dijual: tujuh botol asli dari foto
 * (bening/matte, tutup hitam/silver/silver+cincin). 50 SKU rak dibangun hanya
 * dari turunan ketujuh botol itu — ukuran, warna, dan aroma berubah, tetapi
 * silhouette aslinya tidak diubah menjadi bentuk fiktif.
 */
export const EMPTY_SHAPE_COUNT = 50;
export const SHAPE_COUNT = 100;

/** Animasi buka tutup; dipakai renderer untuk menggerakkan tutup. */
export const CAP_TYPES = Object.freeze({
  screw:     { label: 'Ulir',        style: 'spinLift', hint: 'diputar lalu diangkat' },
  crown:     { label: 'Mahkota',     style: 'lift',     hint: 'dilepas tegak lurus' },
  cork:      { label: 'Gabus',       style: 'pop',      hint: 'dicabut dengan sentakan' },
  pump:      { label: 'Pompa',       style: 'press',    hint: 'ditekan berulang' },
  dropper:   { label: 'Pipet',       style: 'liftBulb', hint: 'bulb pipet ditarik' },
  magnetic:  { label: 'Magnet',      style: 'slide',    hint: 'tutup meluncur samping' },
  ball:      { label: 'Bola',        style: 'roll',     hint: 'bola kaca digulingkan' },
  flip:      { label: 'Flip-top',    style: 'flip',     hint: 'dibuka dengan engsel' },
});

/** Pewarna yang bisa diminta penonton; `keys` juga diterima dari chat. */
export const DYE_PRESETS = Object.freeze([
  { id: 'bening',  label: 'Bening Kristal', hex: '#a9dbe4', keys: 'bening,transparan,clear,putih' },
  { id: 'amber',   label: 'Amber Hangat',   hex: '#c8792e', keys: 'amber,orange,jingga' },
  { id: 'rose',    label: 'Rose Pink',      hex: '#d9647f', keys: 'rose,pink,merah,merah muda' },
  { id: 'emerald', label: 'Emerald Hijau',  hex: '#2f9e74', keys: 'emerald,hijau,green' },
  { id: 'azure',   label: 'Azure Biru',     hex: '#2f8fc0', keys: 'azure,biru,blue' },
  { id: 'violet',  label: 'Violet Ungu',    hex: '#8b5fc7', keys: 'violet,ungu,purple' },
  { id: 'gold',    label: 'Emas Cair',      hex: '#d8a848', keys: 'gold,emas,kuning,yellow' },
  { id: 'kopi',    label: 'Kopi Tua',       hex: '#6b4328', keys: 'kopi,coklat,brown,coffee' },
  { id: 'smoky',   label: 'Smoky Grey',     hex: '#4b5a62', keys: 'smoky,abu,hitam,grey,gray,black' },
  { id: 'pearl',   label: 'Pearl Glow',     hex: '#e5d7c3', keys: 'pearl,mutiara,cream' },
]);

export const BOTTLE_FINISHES = Object.freeze([
  { id: 'clear', label: 'Bening' },
  { id: 'matte', label: 'Matte' },
]);

export const CAP_FINISHES = Object.freeze([
  { id: 'black',     label: 'Hitam' },
  { id: 'silver',    label: 'Silver' },
  { id: 'silverRing', label: 'Silver + cincin' },
  { id: 'blackRim',  label: 'Hitam tekstur + rim' },
]);

/**
 * Tujuh botol asli dari foto. `silhouette` hanya empat keluarga geometri:
 * diamond (tabung bertekstur berlian), cylinder, squircle (kotak berujung
 * membulat), dan bevelRect (persegi dengan pinggir miring).
 */
export const REAL_BOTTLE_BASES = Object.freeze([
  {
    id: 'diamond', name: 'Diamond Slim', label: 'Diamond',
    silhouette: 'diamond', finish: 'clear', capFinish: 'black',
    width: 0.34, height: 0.66, depth: 0.22, radius: 0.018, neck: 0.13,
  },
  {
    id: 'squircleClear', name: 'Kotak Lembut Bening', label: 'Kotak Lembut',
    silhouette: 'squircle', finish: 'clear', capFinish: 'black',
    width: 0.48, height: 0.52, depth: 0.26, radius: 0.09, neck: 0.13,
  },
  {
    id: 'tallCylinder', name: 'Silinder Panjang', label: 'Silinder Panjang',
    silhouette: 'cylinder', finish: 'clear', capFinish: 'silver',
    width: 0.30, height: 1.12, depth: 0.30, radius: 0.015, neck: 0.10,
  },
  {
    id: 'cylinderClear', name: 'Silinder Bening', label: 'Silinder',
    silhouette: 'cylinder', finish: 'clear', capFinish: 'black',
    width: 0.38, height: 0.70, depth: 0.38, radius: 0.015, neck: 0.12,
  },
  {
    id: 'cylinderMatte', name: 'Silinder Matte', label: 'Silinder Matte',
    silhouette: 'cylinder', finish: 'matte', capFinish: 'black',
    width: 0.38, height: 0.70, depth: 0.38, radius: 0.015, neck: 0.12,
  },
  {
    id: 'squircleMatte', name: 'Kotak Lembut Matte', label: 'Kotak Lembut Matte',
    silhouette: 'squircle', finish: 'matte', capFinish: 'silver',
    width: 0.48, height: 0.52, depth: 0.26, radius: 0.09, neck: 0.13,
  },
  {
    id: 'bevelRect', name: 'Persegi Bevel', label: 'Persegi Bevel',
    silhouette: 'bevelRect', finish: 'clear', capFinish: 'silverRing',
    width: 0.48, height: 0.54, depth: 0.26, radius: 0.012, neck: 0.13,
  },
  {
    id: 'frameSquare', name: 'Frame Kotak', label: 'Frame Kotak',
    silhouette: 'frameSquare', finish: 'clear', capFinish: 'blackRim',
    width: 0.52, height: 0.64, depth: 0.26, radius: 0.018, neck: 0.13,
  },
  {
    id: 'frameTall', name: 'Frame Tinggi', label: 'Frame Tinggi',
    silhouette: 'frameTall', finish: 'clear', capFinish: 'blackRim',
    width: 0.42, height: 0.92, depth: 0.24, radius: 0.016, neck: 0.12,
  },
  {
    id: 'facetedTall', name: 'Facet Hitam', label: 'Facet Hitam',
    silhouette: 'facetedTall', finish: 'matte', capFinish: 'blackRim', dye: 'smoky',
    width: 0.38, height: 0.92, depth: 0.26, radius: 0.012, neck: 0.12,
  },
]);

export const SHAPE_FAMILIES = Object.freeze(
  REAL_BOTTLE_BASES.map(({ id, label }) => ({ id, label })),
);

const SIZE_LABELS = Object.freeze([
  'Mini', '10 ml', '15 ml', '20 ml', '30 ml', '50 ml', '100 ml', 'Travel',
]);

const AROMA_PRESETS = Object.freeze([
  { name: 'Fresh Citrus',      top: 'Bergamot',    heart: 'Lemon',      base: 'White Musk', smell: 'Segar bersih seperti kulit jeruk pagi hari.' },
  { name: 'Aquatic Cool',      top: 'Sea Salt',    heart: 'Mint',       base: 'Ambergris',  smell: 'Angin laut dingin dengan ujung mint.' },
  { name: 'Woody Smoke',       top: 'Black Pepper', heart: 'Cedar',     base: 'Vetiver',    smell: 'Kayu gelap berasap dan sedikit lada.' },
  { name: 'Pink Bouquet',      top: 'Peony',       heart: 'Rose',       base: 'Vanilla',    smell: 'Bunga mawar manis dengan vanilla lembut.' },
  { name: 'Golden Gourmand',   top: 'Saffron',     heart: 'Caramel',    base: 'Sandalwood', smell: 'Karamel hangat berselimut kayu nilam.' },
  { name: 'Classic Amber',     top: 'Cardamom',    heart: 'Jasmine',    base: 'Amber',      smell: 'Amber klasik, hangat, sedikit rempah.' },
  { name: 'Clean Cotton',      top: 'Aldehyde',    heart: 'Cotton',     base: 'Sand',       smell: 'Seperti kemeja baru diangin-anginkan.' },
  { name: 'Violet Powder',     top: 'Violet',      heart: 'Iris',       base: 'Musk',       smell: 'Bedak wangi ungu yang lembut dan kering.' },
  { name: 'Coffee Leather',    top: 'Coffee',      heart: 'Leather',    base: 'Tonka',      smell: 'Kopi hitam dengan sentuhan kulit.' },
  { name: 'Green Tea',         top: 'Green Tea',   heart: 'Fig',        base: 'Bamboo',     smell: 'Teh hijau segar dan bambu basah.' },
]);

/** Setiap SKU tetap mengikuti ukuran asli botol; hanya skala kecil yang beda. */
function geometryFor(index, base) {
  const step = Math.floor(index / REAL_BOTTLE_BASES.length);
  const size = 0.88 + step * 0.035;
  return {
    width: base.width * size,
    height: base.height * size,
    depth: base.depth * size,
    radius: base.radius,
    neck: base.neck * size,
    shoulder: 0.72,
    waist: 0.82,
    facets: 6,
    flutes: 10,
  };
}

function labelZFor(base, geometry) {
  if (base.silhouette === 'diamond' || base.silhouette === 'squircle'
    || base.silhouette === 'bevelRect' || base.silhouette === 'frameSquare'
    || base.silhouette === 'frameTall' || base.silhouette === 'facetedTall') {
    return geometry.depth / 2 + 0.016;
  }
  return geometry.width / 2 + 0.016;
}

function buildModel(index) {
  const base = REAL_BOTTLE_BASES[index % REAL_BOTTLE_BASES.length];
  const step = Math.floor(index / REAL_BOTTLE_BASES.length);
  const geometry = geometryFor(index, base);
  const capKeys = Object.keys(CAP_TYPES);
  const capKey = capKeys[index % capKeys.length];
  const cap = CAP_TYPES[capKey];
  const dye = (base.dye && DYE_PRESETS.find((item) => item.id === base.dye))
    ?? DYE_PRESETS[index % DYE_PRESETS.length];
  const accent = DYE_PRESETS[(index + 4) % DYE_PRESETS.length];
  const aroma = AROMA_PRESETS[index % AROMA_PRESETS.length];
  return {
    number: index + 1,
    name: `${base.name} · ${SIZE_LABELS[step]}`,
    baseId: base.id,
    family: base.id,
    label: base.label,
    silhouette: base.silhouette,
    finish: base.finish,
    capFinish: base.capFinish,
    capType: capKey,
    capLabel: cap.label,
    capHint: cap.hint,
    dye: dye.id,
    dyeName: dye.label,
    liquid: dye.hex,
    color: dye.hex,
    accent: accent.hex,
    aroma: aroma.name,
    notes: { top: aroma.top, heart: aroma.heart, base: aroma.base },
    smell: aroma.smell,
    ...geometry,
    labelZ: labelZFor(base, geometry),
    custom: false,
  };
}

export const BOTTLE_MODELS = Object.freeze(
  Array.from({ length: EMPTY_SHAPE_COUNT }, (_, index) => buildModel(index)),
);

export function normalizeShapeNumber(value, fallback = 1) {
  const number = Number(value);
  if (!Number.isFinite(number)) return fallback;
  return Math.min(SHAPE_COUNT, Math.max(1, Math.round(number)));
}

/** Pola angka yang diterima sebagai pilihan bentuk, bukan keyword aroma. */
export function parseBottleNumber(comment, { min = 1, max = SHAPE_COUNT } = {}) {
  const text = String(comment ?? '').trim();
  const match = text.match(/^(?:botol|bottle|bentuk|desain|no|nomor|opsi|#)?\s*#?(\d{1,3})\s*$/i);
  if (!match) return null;
  const number = Number(match[1]);
  return number >= min && number <= max ? number : null;
}

/** Spesifikasi lengkap untuk satu nomor botol (1..100), semua dari botol asli. */
export function shapeForNumber(value) {
  const number = normalizeShapeNumber(value);
  if (number <= EMPTY_SHAPE_COUNT) return BOTTLE_MODELS[number - 1];
  const base = BOTTLE_MODELS[(number - 1) % EMPTY_SHAPE_COUNT];
  return {
    ...base,
    number,
    name: `${base.name} Custom ${String(number).padStart(2, '0')}`,
    custom: true,
    accent: DYE_PRESETS[number % DYE_PRESETS.length].hex,
  };
}

/** Cari preset pewarna dari nama warna, id, heks, atau kalimat chat. */
export function resolveDye(value) {
  if (!value) return null;
  const raw = String(value).trim().toLowerCase();
  if (!raw) return null;
  const hex = raw.match(/^#?([0-9a-f]{6})$/i);
  if (hex) {
    return {
      id: `custom-${hex[1]}`, label: `#${hex[1].toUpperCase()}`, hex: `#${hex[1].toLowerCase()}`, keys: '',
    };
  }
  for (const preset of DYE_PRESETS) {
    const keys = [preset.id, ...preset.keys.split(',')].map((key) => key.trim().toLowerCase());
    if (keys.includes(raw)) return preset;
    if (keys.some((key) => key.length > 3 && raw.includes(key))) return preset;
  }
  return null;
}

/** Ringkasan singkat untuk papan LED / status konsol. */
export function describeBottle(value) {
  const shape = shapeForNumber(value);
  return {
    number: shape.number,
    model: shape.name,
    baseId: shape.baseId,
    silhouette: shape.silhouette,
    finish: shape.finish,
    cap: shape.capType,
    capFinish: shape.capFinish,
    capLabel: shape.capLabel,
    capHint: shape.capHint,
    dye: shape.dye,
    dyeName: shape.dyeName,
    liquid: shape.liquid,
    aroma: shape.aroma,
    notes: shape.notes,
    smell: shape.smell,
  };
}
