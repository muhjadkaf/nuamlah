/**
 * Katalog bentuk botol simulasi: 50 desain kosong di rak, 100 desain kostum
 * yang bisa dip review lewat koin 1. Nomor selalu 1-based dan dibatasi 1..100.
 *
 * Ini bukan identities produk nyata: bentuk dibuat prosedural supaya ringan
 * untuk WebGL/OBS dan tidak perlu 100 aset GLTF.
 */

export const EMPTY_SHAPE_COUNT = 50;
export const SHAPE_COUNT = 100;

export const SHAPE_FAMILIES = Object.freeze([
  { id: 'silinder', label: 'Silinder' },
  { id: 'kotak', label: 'Kotak' },
  { id: 'bulat', label: 'Bulat' },
  { id: 'heksagon', label: 'Heksagon' },
  { id: 'kerucut', label: 'Kerucut' },
  { id: 'gelas', label: 'Gelas' },
  { id: 'tekan', label: 'Tekan' },
  { id: 'leher', label: 'Leher panjang' },
  { id: 'punding', label: 'Punding' },
  { id: 'kapsul', label: 'Kapsul' },
]);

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

/** Spesifikasi geometri ringan untuk satu nomor botol. */
export function shapeForNumber(value) {
  const number = normalizeShapeNumber(value);
  const index = number - 1;
  const family = SHAPE_FAMILIES[Math.floor(index / 10)];
  const variant = (index % 10) + 1;
  const wobble = ((index * 37) % 9) / 100;
  const spec = {
    number,
    family: family.id,
    label: family.label,
    name: `${family.label} ${String(variant).padStart(2, '0')}`,
    width: 0.56 + wobble,
    height: 0.9 + ((index % 5) * 0.022),
    depth: 0.32 + wobble * 0.4,
    radius: 0.03 + (variant % 3) * 0.012,
    labelZ: 0.18,
    color: ['#9fd7e2', '#d8c09a', '#a9d0c4', '#cbb6d8'][index % 4],
    liquid: ['#14566a', '#7b4d2e', '#2f6b50', '#5b3f74'][index % 4],
    accent: ['#8adfec', '#f1d39a', '#8ee2b6', '#c9a7f0'][index % 4],
  };
  if (['silinder', 'heksagon', 'kerucut', 'gelas', 'leher', 'punding'].includes(family.id)) {
    spec.labelZ = spec.width / 2 + 0.012;
  } else if (family.id === 'kapsul') {
    spec.labelZ = spec.width * 0.43;
  } else if (family.id === 'bulat') {
    spec.labelZ = spec.width * 0.5 + 0.01;
  }
  return spec;
}
