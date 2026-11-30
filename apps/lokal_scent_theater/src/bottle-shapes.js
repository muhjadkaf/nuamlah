/**
 * Katalog bentuk botol simulasi: 50 model berbeda di rak, 100 nomor kostum
 * yang bisa dipreview lewat koin 1. Nomor selalu 1-based dan dibatasi 1..100.
 *
 * Model dibuat prosedural supaya ringan untuk WebGL/OBS dan tidak perlu 50 aset
 * GLTF. Setiap model punya silhouette, jenis tutup, warna pewarna, dan deskripsi
 * aroma sendiri — semuanya dipakai engine 3D dan papan LED di meja.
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

/** Cara tutup dibuka engine. Dipakai juga oleh papan LED sebagai penjelasan. */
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

/** Pewarna yang bisa diminta penonton; `key` juga diterima dari chat. */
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

/**
 * 50 model dasar. Format tiap baris:
 * [nama model, silhouette, tutup, pewarna, aroma, top|heart|base, deskripsi bau]
 */
const MODEL_SEEDS = [
  ['Silinder Signature', 'cylindrical', 'screw',   'bening',  'Fresh Citrus',      'Bergamot|Lemon|White Musk',        'Segar bersih seperti kulit jeruk pagi hari.'],
  ['Silinder Rush',      'cylindrical', 'flip',    'azure',   'Aquatic Cool',      'Sea Salt|Mint|Ambergris',           'Angin laut dingin dengan ujung mint.'],
  ['Silinder Noir',      'cylindrical', 'magnetic', 'smoky',   'Woody Smoke',       'Black Pepper|Cedar|Vetiver',        'Kayu gelap berasap dan sedikit lada.'],
  ['Silinder Bloom',     'cylindrical', 'crown',    'rose',    'Pink Bouquet',      'Peony|Rose|Vanilla',                'Bunga mawar manis dengan vanilla lembut.'],
  ['Silinder Gold Line', 'cylindrical', 'pump',     'gold',    'Golden Gourmand',   'Saffron|Caramel|Sandalwood',       'Karamel hangat berselimut kayu nilam.'],

  ['Kotak Heritage',     'square',      'cork',     'amber',   'Classic Amber',     'Cardamom|Jasmine|Amber',           'Amber klasik, hangat, sedikit rempah.'],
  ['Kotak Office',       'rectangular', 'screw',    'bening',  'Clean Cotton',      'Aldehyde|Cotton|Sand',             'Seperti kemeja baru diangin-anginkan.'],
  ['Kotak Slimline',     'slim',        'magnetic', 'violet',  'Violet Powder',     'Violet|Iris|Musk',                 'Bedak wangi ungu yang lembut dan kering.'],
  ['Kotak Peti',         'square',      'ball',     'kopi',    'Coffee Leather',    'Coffee|Leather|Tonka',             'Kopi hitam dengan sentuhan kulit.'],
  ['Kotak Prism',        'prism',       'flip',     'emerald', 'Green Tea',         'Green Tea|Fig|Bamboo',             'Teh hijau segar dan bambu basah.'],

  ['Oval Classic',       'oval',        'crown',    'pearl',   'Soft Powder',       'Neroli|Powder|Musk',               'Wanginya bedak bayi dan bunga jeruk.'],
  ['Oval Dawn',          'oval',        'dropper',  'rose',    'Morning Rose',      'Lychee|Rose|Blonde Wood',          'Mawar segar dengan buah lychee.'],
  ['Bulat Moon',         'sphere',      'ball',     'bening',  'Moonlight Musk',    'Pear|White Musk|Cashmere',         'Musk bersih seperti kain katun malam.'],
  ['Bulat Globe',        'sphere',      'cork',     'amber',   'Spice Globe',       'Cinnamon|Nutmeg|Resin',            'Rempah hangat yang pelan-pelan manis.'],
  ['Bulat Peach',        'oval',        'flip',     'rose',    'Peach Nectar',      'Peach|Freesia|Vanilla',            'Persik matang dan bunga putih manis.'],

  ['Heksagon Facet',     'faceted',     'magnetic', 'azure',   'Crystal Air',       'Bergamot|Air Note|Musk',           'Udara dingin berkilau seperti kaca.'],
  ['Heksagon Emerald',   'faceted',     'screw',    'emerald', 'Emerald Leaf',      'Galbanum|Violet Leaf|Oakmoss',     'Daun hijau pahit segar setelah hujan.'],
  ['Heksagon Honeycomb', 'faceted',     'crown',    'gold',    'Honey Gold',        'Honey|Beeswax|Almond',             'Madu hangat dengan almond panggang.'],
  ['Heksagon Frost',     'faceted',     'dropper',  'bening',  'Frosted Mint',      'Mint|Eucalyptus|Snow',             'Mint dingin dengan sensasi es.'],
  ['Heksagon Amethyst',  'faceted',     'ball',     'violet',  'Amethyst Bloom',    'Plum|Lavender|Musk',              'Plum manis dan lavender tenang.'],

  ['Kerucut Ascend',     'tapered',     'screw',    'amber',   'Warm Ascend',       'Ginger|Cardamom|Amber',            'Jahe hangat naik perlahan jadi amber.'],
  ['Kerucut Ember',      'tapered',     'cork',     'kopi',    'Smoked Coffee',     'Roast Coffee|Guaiac|Tonka',        'Kopi panggang dengan kayu berasap.'],
  ['Kerucut Petal',      'teardrop',    'dropper',  'rose',    'Petal Dew',         'Dew|Rose|Lychee',                  'Embun pagi di kelopak mawar.'],
  ['Kerucut Slim',       'slim',        'pump',     'bening',  'Pure Air',          'Lemon|Linen|White Musk',           'Cucian bersih dengan perasan lemon.'],
  ['Kerucut Crown',      'crown',       'crown',    'gold',    'Royal Oud',         'Saffron|Oud|Vanilla',              'Oud mewah dengan vanilla dan saffron.'],

  ['Gelas Lab',          'fluted',      'dropper',  'azure',   'Lab Cool',          'Cucumber|Aloe|Ice',                'Mentimun dan lidah buaya yang dingin.'],
  ['Gelas Soda',         'fluted',      'flip',     'pearl',   'Sparkling Pear',    'Pear|Champagne|Musk',              'Busa pir manis seperti minuman bersoda.'],
  ['Gelas Ribbed',       'fluted',      'screw',    'emerald', 'Ribbed Green',      'Lime|Basil|Vetiver',               'Jeruk limau daun kemangi.'],
  ['Gelas Tumbler',      'cylindrical', 'magnetic', 'smoky',   'Night Tumbler',     'Black Tea|Smoke|Cedar',            'Teh hitam dan kayu di malam hari.'],
  ['Gelas Crystal',      'faceted',     'crown',    'bening',  'Crystal Floral',    'Freesia|Jasmine|Crystal Musk',     'Bunga putih berkilau transparan.'],

  ['Tekan Pump',         'rectangular', 'pump',     'bening',  'Fresh Pump',        'Citrus|Soap|Musk',                 'Sabun tangan wangi jeruk segar.'],
  ['Tekan Daily',        'slim',        'pump',     'rose',    'Daily Pink',        'Peach|Rose|Musk',                  'Routine harian yang manis dan ringan.'],
  ['Tekan Sport',        'cylindrical', 'flip',     'azure',   'Sport Cool',        'Mint|Sea Salt|Musk',               'Keringat segera diganti angin laut.'],
  ['Tekan Studio',       'square',      'screw',    'violet',  'Studio Iris',       'Iris|Chalk|Suede',                 'Iris kering seperti ruang studio.'],
  ['Tekan Ritual',       'oval',        'dropper',  'amber',   'Ritual Amber',      'Resin|Frankincense|Vanilla',       'Dupa hangat dan resin manis.'],

  ['Leher Panjang',      'slim',        'dropper',  'bening',  'Long Neck Fresh',   'Bergamot|Neroli|Musk',             'Semprotan segar yang tahan lama.'],
  ['Leher Anggun',       'tapered',     'crown',    'rose',    'Elegant Rose',      'Rose|Iris|Cashmere',               'Mawar anggun dengan iris lembut.'],
  ['Leher Kaca',         'cylindrical', 'magnetic', 'pearl',   'Glass Pearl',       'Pear|Musk|Blonde Wood',            'Pear mutiara dengan kayu cerah.'],
  ['Leher Gelap',        'slim',        'cork',     'smoky',   'Dark Veil',         'Pepper|Leather|Vetiver',           'Keraman gelap dari kulit dan lada.'],
  ['Leher Embun',        'teardrop',    'flip',     'emerald', 'Green Dew',         'Dew|Green Tea|Fig',                'Embun teh hijau yang manis tipis.'],

  ['Punding Klasik',     'gourd',       'cork',     'amber',   'Gourmand Classic',  'Almond|Caramel|Vanilla',           'Almond karamel yang hangat dan manis.'],
  ['Punding Cinta',      'heart',       'crown',    'rose',    'Sweet Heart',       'Strawberry|Rose|Musk',             'Stroberi manis dengan kelopak mawar.'],
  ['Punding Amphora',    'amphora',     'cork',     'kopi',    'Ancient Coffee',    'Coffee|Date|Oud',                  'Kopi dan kurma seperti resep kuno.'],
  ['Punding Decanter',   'decanter',    'ball',     'gold',    'Golden Decanter',   'Honey|Saffron|Oak',                'Madu dan kayu oak dengan kilau emas.'],
  ['Punding Sculpt',     'sculptural',  'magnetic', 'violet',  'Sculpted Plum',     'Plum|Lavender|Musk',               'Plum manis berbalut lavender.'],

  ['Kapsul Pocket',      'capsule',     'flip',     'bening',  'Pocket Fresh',      'Lemon|Mint|White Musk',            'Kantong segar dengan lemon dan mint.'],
  ['Kapsul Travel',      'capsule',     'screw',    'azure',   'Travel Blue',       'Sea Air|Bergamot|Musk',            'Angin laut dalam ukuran perjalanan.'],
  ['Kapsul Daily',       'capsule',     'pump',     'rose',    'Daily Bloom',       'Peach|Rose|Musk',                  'Bunga harian yang ringan dan manis.'],
  ['Kapsul Night',       'capsule',     'magnetic', 'smoky',   'Night Capsule',     'Pepper|Cedar|Vetiver',             'Kayu gelap yang pas dipakai malam.'],
  ['Kapsul Legacy',      'capsule',     'cork',     'amber',   'Legacy Amber',      'Almond|Amber|Vanilla',             'Amber hangat dengan almond klasik.'],
];

/** Turunkan spesifikasi geometri yang benar-benar berbeda tiap model. */
function geometryFor(index, silhouette) {
  const band = index % 5;
  const base = {
    width: 0.5 + (index % 4) * 0.035 + (band === 0 ? 0.04 : 0),
    height: 0.9 + (index % 6) * 0.018,
    depth: 0.28 + (index % 3) * 0.025,
    radius: 0.02 + (index % 3) * 0.012,
    shoulder: 0.62 + (index % 4) * 0.05,
    waist: 0.72 + (index % 5) * 0.035,
    neck: 0.16 + (index % 3) * 0.02,
    facets: 5 + (index % 4),
    flutes: 8 + (index % 5) * 2,
  };
  if (silhouette === 'slim') { base.width -= 0.08; base.height += 0.12; }
  if (silhouette === 'square') { base.depth = base.width * 0.92; base.radius = 0.012; }
  if (silhouette === 'rectangular') { base.width += 0.06; base.depth -= 0.03; }
  if (silhouette === 'sphere' || silhouette === 'oval') { base.height = Math.max(base.height, base.width * 1.12); }
  if (silhouette === 'decanter' || silhouette === 'amphora' || silhouette === 'gourd') { base.width += 0.08; }
  if (silhouette === 'heart') { base.width += 0.04; base.depth = Math.max(0.16, base.depth - 0.08); }
  return base;
}

function buildModel(seed, index) {
  const [name, silhouette, capType, dye, aroma, notes, smell] = seed;
  const geometry = geometryFor(index, silhouette);
  const dyePreset = DYE_PRESETS.find((item) => item.id === dye) ?? DYE_PRESETS[0];
  const accentIndex = index % DYE_PRESETS.length;
  const accent = DYE_PRESETS[(accentIndex + 4) % DYE_PRESETS.length].hex;
  const familyIndex = index >= 45 ? 9 : Math.floor(index / 10);
  const family = SHAPE_FAMILIES[familyIndex].id;
  const labelZ = ['square', 'rectangular', 'slim', 'heart'].includes(silhouette)
    ? geometry.depth / 2 + 0.014
    : ['decanter', 'amphora', 'gourd'].includes(silhouette)
      ? geometry.width * 0.4
      : geometry.width / 2 + 0.014;
  const [top, heart, base] = notes.split('|');
  return {
    number: index + 1,
    name,
    family,
    label: SHAPE_FAMILIES[familyIndex].label,
    silhouette,
    capType,
    capLabel: CAP_TYPES[capType]?.label ?? capType,
    capHint: CAP_TYPES[capType]?.hint ?? '',
    dye,
    dyeName: dyePreset.label,
    liquid: dyePreset.hex,
    color: dyePreset.hex,
    accent,
    aroma,
    notes: { top, heart, base },
    smell,
    ...geometry,
    labelZ,
    custom: false,
  };
}

export const BOTTLE_MODELS = Object.freeze(MODEL_SEEDS.map(buildModel));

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

/** Spesifikasi lengkap untuk satu nomor botol (1..100). */
export function shapeForNumber(value) {
  const number = normalizeShapeNumber(value);
  if (number <= EMPTY_SHAPE_COUNT) return BOTTLE_MODELS[number - 1];
  // Nomor 51–100 memakai model dasar yang sama dengan gaya kostum berbeda:
  // keluarga mengikuti peta lama supaya kontrak API tidak berubah.
  const base = BOTTLE_MODELS[(number - 1) % EMPTY_SHAPE_COUNT];
  const family = SHAPE_FAMILIES[Math.floor((number - 1) / 10)];
  return {
    ...base,
    number,
    name: `${base.name} Custom ${String(number).padStart(2, '0')}`,
    family: family.id,
    label: family.label,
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
    silhouette: shape.silhouette,
    cap: shape.capType,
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
