/**
 * Import produk LokalMart dari import_plan.json ke Odoo PRODUKSI
 * (https://namlah.lokal.or.id — db "namlah", user admin).
 *
 * Hanya produk price > 0. Kategori dirapikan ke tree 2-3 level.
 * Produk ber-barcode valid ditandai tag "Bandingkan Harga" (kandidat bandingkan harga dipasaran).
 *
 * Pakai:
 *   node import_lokalmart.cjs          -> dry-run lokal (tanpa tulis ke Odoo)
 *   node import_lokalmart.cjs --live   -> eksekusi import ke Odoo
 */
const fs = require('fs');
const path = require('path');

const URL = 'https://namlah.lokal.or.id';
const DB = process.env.ODOO_DB || 'namlah', USER = 'admin';
const PASS = process.env.ODOO_PASSWORD;
if (!PASS) { console.error('Set env ODOO_PASSWORD (password XML-RPC Odoo).'); process.exit(1); }
const UOM_UNITS = 1;
const TAG_NAME = 'Bandingkan Harga';

// ---------- normalisasi kategori ----------

// kategori 1-level (single segment) -> path rapi
const SINGLE = {
  'Alat Masak': ['Rumah Tangga', 'Dapur & Masak', 'Alat Masak'],
  'Panci & Grill': ['Rumah Tangga', 'Dapur & Masak', 'Panci & Grill'],
  'Kompor & Regulator': ['Rumah Tangga', 'Dapur & Masak', 'Kompor & Regulator'],
  'Alat Makan': ['Rumah Tangga', 'Makan & Minum', 'Alat Makan'],
  'Alat Minum': ['Rumah Tangga', 'Makan & Minum', 'Alat Minum'],
  'Termos & Teko': ['Rumah Tangga', 'Makan & Minum', 'Termos & Teko'],
  'Elektronik': ['Rumah Tangga', 'Elektronik & Listrik', 'Elektronik'],
  'Lampu & Listrik': ['Rumah Tangga', 'Elektronik & Listrik', 'Lampu & Listrik'],
  'Alat Mesin': ['Rumah Tangga', 'Elektronik & Listrik', 'Alat Mesin'],
  'Speaker': ['Rumah Tangga', 'Elektronik & Listrik', 'Speaker'],
  'Timbangan': ['Rumah Tangga', 'Elektronik & Listrik', 'Timbangan'],
  'Alat Mandi': ['Kebutuhan Rumah', 'Perlengkapan Kamar Mandi', 'Peralatan Mandi'],
  'Penyimpanan': ['Rumah Tangga', 'Penyimpanan & Organizer', 'Penyimpanan'],
  'Rak Serbaguna': ['Rumah Tangga', 'Penyimpanan & Organizer', 'Rak Serbaguna'],
  'Keranjang': ['Rumah Tangga', 'Penyimpanan & Organizer', 'Keranjang'],
  'Lemari': ['Rumah Tangga', 'Penyimpanan & Organizer', 'Lemari'],
  'Kursi & Meja': ['Rumah Tangga', 'Furnitur & Dekorasi', 'Kursi & Meja'],
  'Karpet & Keset': ['Rumah Tangga', 'Furnitur & Dekorasi', 'Karpet & Keset'],
  'Dekorasi': ['Rumah Tangga', 'Furnitur & Dekorasi', 'Dekorasi'],
  'Alat Tidur': ['Rumah Tangga', 'Furnitur & Dekorasi', 'Alat Tidur'],
  'Payung': ['Rumah Tangga', 'Furnitur & Dekorasi', 'Payung'],
  'Kebersihan': ['Kebutuhan Rumah', 'Perawatan & Pembersih', 'Pembersih Lainnya'],
  'Mainan Anak': ['Lifestyle', 'Mainan & Hiburan', 'Mainan Anak'],
  'Sayur': ['Produk Segar & Beku', 'Makanan Segar', 'Sayur'],
  'Buah': ['Produk Segar & Beku', 'Makanan Segar', 'Buah'],
  'Daging': ['Produk Segar & Beku', 'Makanan Segar', 'Daging & Olahan'],
  'Ikan': ['Produk Segar & Beku', 'Makanan Segar', 'Ikan & Seafood'],
  'Bumbu': ['Kebutuhan Dapur', 'Bahan Masakan', 'Bumbu & Pelengkap Masakan'],
  'pokok': ['Kebutuhan Dapur', 'Bahan Masakan', 'Bahan Masakan Lainnya'],
};
// raw yang dianggap "sampah uom/brand" -> infer dari nama
const JUNK_FULL = new Set([
  'null', 'zLain-Lain', 'Lainnya', 'Pelengkap', 'Pelengkap > kering', 'Pelengkap > Pabrikan',
  'Cemilan & Biskuit', 'Bumbu > kering', 'Sayur > segar', 'Daging > 0,5 kg', 'Buah > Buah',
  'Ikat', 'Minuman', '0,05 kg', '0,2 kg', '',
]);
// brand prefix Amigoo "*N Brand"
const BRAND = {
  '*1 Philips': ['Rumah Tangga', 'Elektronik & Listrik', 'Elektronik'],
  '*2 Miyako': ['Rumah Tangga', 'Elektronik & Listrik', 'Elektronik'],
  '*3 Rinnai': ['Rumah Tangga', 'Dapur & Masak', 'Kompor & Regulator'],
  '*4 Cosmos': ['Rumah Tangga', 'Elektronik & Listrik', 'Elektronik'],
  '*5 Maspion': ['Rumah Tangga', 'Dapur & Masak', 'Alat Masak'],
  '*6 GBU Plastik': ['Rumah Tangga', 'Penyimpanan & Organizer', 'Penyimpanan'],
  '*7 Fashion Sandal': ['Lifestyle', 'Fashion'],
};
// rewrite segmen pertama untuk path multi-level
const TOP_REWRITE = {
  'Kebutuhan Ibu, Bayi, & Anak': 'Kebutuhan Ibu & Anak',
  'Pet Care': 'Pet Foods',
  'Alat Tulis, Hiburan, & Otomotif': 'Lifestyle',
  'Produk Segar': 'Produk Segar & Beku',
};
const COLLAPSE_DUP = true; // "Pet Foods > Makanan Kucing > Makanan Kucing" -> 2 level

// keyword inference dari nama produk (urutan = prioritas)
const INFER = [
  [/keripik|kerupuk|opak|peyek|stick chip|potato/i, ['Makanan', 'Makanan Ringan', 'Keripik & Kerupuk']],
  [/rokok|kretek|sigaret|sampoerna|djarum|marlboro|gudang garam|esse/i, ['Rokok & Tembakau', 'Rokok']],
  [/terea|tembakau|vape|iqos|heets|filter rokok/i, ['Rokok & Tembakau', 'Rokok']],
  [/juice/i, ['Minuman', 'Minuman Ringan', 'Jus & Sari Buah']],
  [/battery|baterai/i, ['Kebutuhan Rumah', 'Perlengkapan Rumah', 'Senter & Baterai']],
  [/kaos|t-?shirt|shirt/i, ['Lifestyle', 'Fashion']],
  [/cereal|sereal/i, ['Makanan', 'Roti, Selai, & Sereal', 'Sereal & Oatmeal']],
  [/yoghurt/i, ['Minuman', 'Produk Olahan Susu', 'Yogurt']],
  [/noodle|ramen|instant noodle/i, ['Makanan', 'Makanan Instan', 'Mie & Bihun Instan']],
  [/cologne/i, ['Personal Care', 'Parfum & Cologne']],
  [/kondom|condom/i, ['Kebutuhan Kesehatan', 'Alat Kesehatan', 'Alat Kontrasepsi']],
  [/pencuci piring|cuci piring|dish/i, ['Kebutuhan Rumah', 'Perawatan & Pembersih', 'Pembersih Dapur']],
  [/piring|plate/i, ['Rumah Tangga', 'Makan & Minum', 'Alat Makan']],
  [/freshener/i, ['Kebutuhan Rumah', 'Pengharum Ruangan & Anti Lembab']],
  [/nivea/i, ['Personal Care', 'Perawatan Wajah', 'Pelembab & Serum Wajah']],
  [/scrub/i, ['Personal Care', 'Perawatan Wajah', 'Pembersih Wajah']],
  [/razor|cukur/i, ['Personal Care', 'Perawatan Pria', 'Perlengkapan Cukur Pria']],
  [/masker wajah/i, ['Personal Care', 'Perawatan Wajah', 'Masker Wajah']],
  [/sabun cuci tangan|hand wash/i, ['Personal Care', 'Perawatan Tubuh', 'Sabun Cuci Tangan']],
  [/sabun (mandi|body|shower)|body (wash|soap)|shower (gel|wash)/i, ['Personal Care', 'Perawatan Tubuh', 'Sabun Mandi']],
  [/permen|candy|lollipop|lolipop/i, ['Makanan', 'Makanan Ringan', 'Permen']],
  [/cokelat|coklat|chocolate|choco/i, ['Makanan', 'Makanan Ringan', 'Cokelat']],
  [/wafer/i, ['Makanan', 'Makanan Ringan', 'Wafer & Snackbar']],
  [/biskuit|craker|biscuit|cookies|crackers/i, ['Makanan', 'Makanan Ringan', 'Biskuit & Crakers']],
  [/popcorn/i, ['Makanan', 'Makanan Ringan', 'Popcorn']],
  [/marshmallow/i, ['Makanan', 'Makanan Ringan', 'Marshmallow']],
  [/kacang|kuaci|almond|mete/i, ['Makanan', 'Makanan Ringan', 'Kacang & Kuaci']],
  [/mie|bihun|misoa/i, ['Makanan', 'Makanan Instan', 'Mie & Bihun Instan']],
  [/pasta|spageti|spaghetti|macaron/i, ['Makanan', 'Makanan Instan', 'Pasta']],
  [/snack/i, ['Makanan', 'Makanan Ringan', 'Makanan Ringan Lainnya']],
  [/roti|kue|cake/i, ['Makanan', 'Roti, Selai, & Sereal', 'Roti & Kue']],
  [/selai|\\bjam\\b|topping/i, ['Makanan', 'Roti, Selai, & Sereal', 'Selai & Topping']],
  [/sereal|oatmeal/i, ['Makanan', 'Roti, Selai, & Sereal', 'Sereal & Oatmeal']],
  [/susu bubuk|milk powder/i, ['Minuman', 'Produk Olahan Susu', 'Susu Bubuk']],
  [/susu|milk/i, ['Minuman', 'Produk Olahan Susu', 'Susu Cair']],
  [/yogurt/i, ['Minuman', 'Produk Olahan Susu', 'Yogurt']],
  [/cheese|keju/i, ['Kebutuhan Dapur', 'Bahan Roti & Kue', 'Keju & Mentega']],
  [/kopi|coffee|nescafe|torabika|good day|kapal api/i, ['Minuman', 'Minuman Instan', 'Kopi & Krimer']],
  [/\\bteh\\b|\\btea\\b|sariwangi|sosro|poci/i, ['Minuman', 'Minuman Instan', 'Teh']],
  [/sirup/i, ['Minuman', 'Minuman Instan', 'Sirup']],
  [/air mineral|aqua|vit |le minerale|\\bwater\\b(?!melon)/i, ['Minuman', 'Minuman Ringan', 'Air Mineral']],
  [/jus|sari buah|fruat/i, ['Minuman', 'Minuman Ringan', 'Jus & Sari Buah']],
  [/^minuman$|drink|minuman/i, ['Minuman', 'Minuman Ringan', 'Minuman Kesehatan']],
  [/es krim|ice cream/i, ['Produk Segar & Beku', 'Es Krim']],
  [/cetakan|cetak/i, ['Kebutuhan Dapur', 'Perlengkapan Dapur & Ruang Makan', 'Peralatan & Aksesori Dapur']],
  [/agar|jelly|puding/i, ['Kebutuhan Dapur', 'Bahan Puding & Agar-Agar', 'Bahan Agar-Agar']],
  [/beras/i, ['Kebutuhan Dapur', 'Bahan Masakan', 'Beras']],
  [/minyak.*(goreng|masak|sayur|kelapa)/i, ['Kebutuhan Dapur', 'Bahan Masakan', 'Minyak Masak']],
  [/tepung|terigu|kanji|tapioka|maizena|meizena|panir/i, ['Kebutuhan Dapur', 'Bahan Roti & Kue', 'Tepung']],
  [/gula/i, ['Kebutuhan Dapur', 'Bahan Masakan', 'Bumbu & Pelengkap Masakan']],
  [/garam|kecap|saos|saus|sambal|terasi|cuka|lada|merica|ketumbar|kunyit|jahe|lengkuas|bawang|rempah|bumbu|kaldu|micin|totole|masako|royco|penyedap|vetsin/i, ['Kebutuhan Dapur', 'Bahan Masakan', 'Bumbu & Pelengkap Masakan']],
  [/mentega|margarin/i, ['Kebutuhan Dapur', 'Bahan Roti & Kue', 'Keju & Mentega']],
  [/telur/i, ['Produk Segar & Beku', 'Makanan Segar', 'Telur']],
  [/tempe|oncom/i, ['Produk Segar & Beku', 'Makanan Segar', 'Tempe & Tahu']],
  [/(^|\s)tahu(\s|$| goreng| kuning| putih| pedas)/i, ['Produk Segar & Beku', 'Makanan Segar', 'Tempe & Tahu']],
  [/sawi|kangkung|wortel|terong|timun|bayam|buncis|kol|kentang|tomat|cabai|lombok|selada|seledri|pare|labu|taoge|tewel|nangka muda|melinjo|brokoli|jagung|daun bawang/i, ['Produk Segar & Beku', 'Makanan Segar', 'Sayur']],
  [/semangka|pisang|apel|jeruk|mangga|salak|pepaya|melon|stroberi|strawberry|anggur|sirsak|jambu|kelengkeng|rambutan|durian|blewah|nanas|kurma/i, ['Produk Segar & Beku', 'Makanan Segar', 'Buah']],
  [/ayam|sapi|kambing|bebek|domba|sosis|bakso|kornet|tetelan|daging|rendang|nugget/i, ['Produk Segar & Beku', 'Makanan Segar', 'Daging & Olahan']],
  [/ikan|udang|cumi|tongkol|tenggiri|salmon|rebon|lele|bandeng|patin|teri|kakap|nila|gurame|tuna|cakalang|kepiting/i, ['Produk Segar & Beku', 'Makanan Segar', 'Ikan & Seafood']],
  [/kresek|kantong plastik|plastik/i, ['Rumah Tangga', 'Penyimpanan & Organizer', 'Penyimpanan']],
  [/hanger|gantungan/i, ['Rumah Tangga', 'Penyimpanan & Organizer', 'Penyimpanan']],
  [/keranjang/i, ['Rumah Tangga', 'Penyimpanan & Organizer', 'Keranjang']],
  [/toples|stoples/i, ['Rumah Tangga', 'Penyimpanan & Organizer', 'Penyimpanan']],
  [/lakban|selotip|solasi/i, ['Lifestyle', 'Perlengkapan Kantor & Sekolah', 'Perlengkapan Kantor & Sekolah Lainnya']],
  [/asbak/i, ['Rumah Tangga', 'Furnitur & Dekorasi', 'Dekorasi']],
  [/terpal/i, ['Rumah Tangga', 'Furnitur & Dekorasi', 'Dekorasi']],
  [/celengan|mainan|truck|boneka/i, ['Lifestyle', 'Mainan & Hiburan', 'Mainan & Sticker']],
  [/gelas metrik/i, ['Kebutuhan Dapur', 'Perlengkapan Dapur & Ruang Makan', 'Peralatan & Aksesori Dapur']],
  [/waskom|baskom/i, ['Kebutuhan Rumah', 'Perlengkapan Kamar Mandi', 'Peralatan Mandi']],
  [/sampo|shampoo/i, ['Personal Care', 'Perawatan Rambut', 'Sampo']],
  [/hair (band|clip|tie)|hairband|hairclip|jepit/i, ['Lifestyle', 'Fashion']],
  [/sabun/i, ['Personal Care', 'Perawatan Tubuh', 'Sabun Mandi']],
  [/pasta gigi|odol/i, ['Personal Care', 'Perawatan Gigi & Mulut', 'Pasta Gigi']],
  [/sikat gigi/i, ['Personal Care', 'Perawatan Gigi & Mulut', 'Sikat Gigi']],
  [/pembalut|charm|puffs|pantyliner/i, ['Personal Care', 'Pembalut & Popok Dewasa', 'Pembalut']],
  [/lotion|pelembab|serum|glow|bright|acne|facial|micellar|cleanser|sunscreen|sunblock|garnier|wardah|skincare/i, ['Personal Care', 'Perawatan Wajah', 'Pelembab & Serum Wajah']],
  [/face wash|facial wash|foam/i, ['Personal Care', 'Perawatan Wajah', 'Pembersih Wajah']],
  [/krim|cream/i, ['Personal Care', 'Perawatan Tubuh', 'Krim Perawatan Tubuh']],
  [/powder|bedak/i, ['Personal Care', 'Perawatan Tubuh', 'Bedak']],
  [/deodorant|deodoran/i, ['Personal Care', 'Perawatan Tubuh', 'Deodoran']],
  [/hair/i, ['Personal Care', 'Perawatan Rambut', 'Penataan Rambut']],
  [/lipstik|lip cream|lip matte/i, ['Personal Care', 'Riasan Wajah & Tubuh', 'Liquid Lip']],
  [/parfum/i, ['Personal Care', 'Parfum & Cologne']],
  [/popok|diapers|\bpants\b/i, ['Kebutuhan Ibu & Anak', 'Popok Bayi & Anak', 'Popok Celana']],
  [/baby|bayi/i, ['Kebutuhan Ibu & Anak', 'Perlengkapan Mandi & Perawatan Anak', 'Perawatan Anak Lainnya']],
  [/tisu|tissue/i, ['Kebutuhan Rumah', 'Tisu', 'Tisu Wajah']],
  [/detergen|deterjen|daia|attack|rinso|molto|boom|soklin|colek/i, ['Kebutuhan Rumah', 'Perawatan & Pembersih', 'Perawatan & Pembersih Kain']],
  [/pembersih|cleaner|pencuci/i, ['Kebutuhan Rumah', 'Perawatan & Pembersih', 'Pembersih Lainnya']],
  [/pewangi|stella|glade|soklin lantai/i, ['Kebutuhan Rumah', 'Pengharum Ruangan & Anti Lembab']],
  [/hit |baygon|autan|repellent|nyamuk|pembasmi/i, ['Kebutuhan Rumah', 'Pembasmi Hama & Serangga', 'Pembasmi Nyamuk & Serangga']],
  [/vitam|supl/i, ['Kebutuhan Kesehatan', 'Vitamin & Suplemen', 'Vitamin']],
  [/obat/i, ['Kebutuhan Kesehatan', 'Obat-Obatan', 'Obat-Obatan Lainnya']],
  [/masker/i, ['Kebutuhan Kesehatan', 'Alat Kesehatan', 'Masker Kesehatan']],
  [/susu formula|sgm|morinaga|frisolac|bebelove|nutriben|lactogen/i, ['Kebutuhan Ibu & Anak', 'Susu Formula Bayi & Anak', 'Susu Anak Usia 1-3 Tahun']],
  [/beras|minyak|tepung|gula|telur/i, ['Kebutuhan Dapur', 'Bahan Masakan', 'Bahan Masakan Lainnya']],
];

function inferFromName(name, fallback) {
  for (const [re, pathArr] of INFER) {
    if (re.test(name)) return pathArr.slice();
  }
  return fallback ? fallback.slice() : ['Lainnya'];
}

function normalize(p) {
  const raw = (p.category || '').trim();
  // brand Amigoo
  if (raw.startsWith('*')) {
    if (BRAND[raw]) {
      const def = BRAND[raw];
      // Maspion & GBU Plastik: infer dulu, default ke def
      if (raw === '*5 Maspion' || raw === '*6 GBU Plastik') return inferFromName(p.name, def);
      return def.slice();
    }
    return inferFromName(p.name, ['Lainnya']);
  }
  // full-junk -> infer dari nama
  if (JUNK_FULL.has(raw)) {
    const fb = raw === 'Cemilan & Biskuit' ? ['Makanan', 'Makanan Ringan', 'Makanan Ringan Lainnya'] : null;
    return inferFromName(p.name, fb);
  }
  // single segment -> tabel atau infer
  if (!raw.includes('>')) {
    if (SINGLE[raw]) return SINGLE[raw].slice();
    return inferFromName(p.name, ['Lainnya']);
  }
  // multi-level: rewrite top, collapse dup segmen
  let segs = raw.split('>').map(s => s.trim()).filter(Boolean);
  if (TOP_REWRITE[segs[0]]) segs[0] = TOP_REWRITE[segs[0]];
  if (COLLAPSE_DUP) {
    const out = [];
    for (const s of segs) { if (out.length && out[out.length - 1].toLowerCase() === s.toLowerCase()) continue; out.push(s); }
    segs = out;
  }
  return segs;
}

// ---------- load & normalize ----------
const plan = JSON.parse(fs.readFileSync(path.join(__dirname, '..', '..', 'import_plan.json'), 'utf8'));
const priced = plan.filter(p => Number(p.price) > 0);
for (const p of priced) { p._path = normalize(p); }

const pathCount = new Map();
for (const p of priced) pathCount.set(p._path.join(' > '), (pathCount.get(p._path.join(' > ')) || 0) + 1);
const sortedPaths = [...pathCount.entries()].sort((a, b) => a[0].localeCompare(b[0]));

const fallback = priced.filter(p => p._path.length === 1 && p._path[0] === 'Lainnya').length;
console.log(`Produk price>0: ${priced.length}`);
console.log(`Kategori rapi unik: ${sortedPaths.length}`);
console.log(`Fallback "Lainnya": ${fallback}`);
console.log('\n--- tree ---');
for (const [k, n] of sortedPaths) console.log(String(n).padStart(5), '|', k);

fs.writeFileSync(path.join(__dirname, '..', '..', 'import_normalized.json'), JSON.stringify(
  priced.map(p => ({ sku: p.sku, name: p.name, price: p.price, barcode: p.barcode, uom: p.uom, source: p.source, sourceLabel: p.sourceLabel, image: p.image, notes: p.notes, path: p._path })),
  null, 0));
console.log('\nDitulis: import_normalized.json');

if (!process.argv.includes('--live')) {
  console.log('\nDRY-RUN. Tambahkan --live untuk eksekusi ke Odoo.');
  process.exit(0);
}

// ---------- eksekusi live ----------
const xmlrpc = require('xmlrpc');
const common = xmlrpc.createSecureClient({ url: URL + '/xmlrpc/2/common' });
const obj = xmlrpc.createSecureClient({ url: URL + '/xmlrpc/2/object' });
const call = (c, m, p) => new Promise((res, rej) => c.methodCall(m, p, (e, v) => e ? rej(e) : res(v)));
const kw = (uid, model, method, args, kwargs) => call(obj, 'execute_kw', [DB, uid, PASS, model, method, args, kwargs || {}]);
const validBarcode = b => { b = String(b || '').replace(/[\s-]/g, ''); return /^(\d{8}|\d{12}|\d{13}|\d{14})$/.test(b) ? b : ''; };

(async () => {
  const uid = await call(common, 'authenticate', [DB, USER, PASS, {}]);
  console.log('AUTH uid=', uid);

  // 1) tag Bandingkan Harga
  let tagId;
  const found = await kw(uid, 'product.tag', 'search_read', [[['name', '=', TAG_NAME]]], { fields: ['id'], limit: 1 });
  if (found.length) tagId = found[0].id; else tagId = await kw(uid, 'product.tag', 'create', [{ name: TAG_NAME }]);
  console.log('Tag "' + TAG_NAME + '" id=', tagId);

  // 2) kategori tree
  const catCache = new Map(); // path key -> id
  const catKey = a => a.join(' > ');
  const existing = await kw(uid, 'product.category', 'search_read', [[]], { fields: ['name', 'parent_id'], limit: 5000 });
  const byParent = new Map();
  for (const c of existing) {
    const pid = c.parent_id ? c.parent_id[0] : 0;
    if (!byParent.has(pid)) byParent.set(pid, new Map());
    byParent.get(pid).set(c.name, c.id);
  }
  async function ensurePath(segs) {
    let pid = 0, prefix = [];
    for (const seg of segs) {
      prefix.push(seg);
      const key = catKey(prefix);
      if (!catCache.has(key)) {
        const siblings = byParent.get(pid) || new Map();
        let id = siblings.get(seg);
        if (!id) {
          id = await kw(uid, 'product.category', 'create', [{ name: seg, parent_id: pid || false, x_namlah_status: 'approved' }]);
          siblings.set(seg, id);
        }
        byParent.set(pid, siblings);
        catCache.set(key, id);
      }
      pid = catCache.get(key);
    }
    return pid;
  }
  const uniquePaths = [...new Set(priced.map(p => catKey(p._path)))].sort((a, b) => a.split(' > ').length - b.split(' > ').length || a.localeCompare(b));
  console.log('Membuat/memakai', uniquePaths.length, 'kategori...');
  for (const up of uniquePaths) await ensurePath(up.split(' > '));
  console.log('Kategori siap:', catCache.size);

  // 3) buat produk per kategori (chunk 250)
  const byCat = new Map();
  for (const p of priced) { const k = catKey(p._path); if (!byCat.has(k)) byCat.set(k, []); byCat.get(k).push(p); }
  const report = { created: 0, failed: [], tagged: 0, perCategory: {} };
  let processed = 0;
  const barcodeIds = [];
  for (const [cat, items] of [...byCat.entries()].sort()) {
    const categId = catCache.get(cat);
    const valsList = items.map(p => {
      const v = {
        name: String(p.name || '').trim().slice(0, 300),
        default_code: String(p.sku || '').trim() || false,
        list_price: Number(p.price) || 0,
        categ_id: categId,
        uom_id: UOM_UNITS,
        type: 'consu',
        sale_ok: true,
        purchase_ok: true,
        description: `${p.sourceLabel} | sku=${p.sku} | uom=${p.uom || '-'}${p.notes ? '\n' + String(p.notes).slice(0, 2000) : ''}`,
      };
      const bc = validBarcode(p.barcode);
      if (bc) v.barcode = bc;
      return v;
    });
    for (let i = 0; i < valsList.length; i += 250) {
      const chunk = valsList.slice(i, i + 250);
      try {
        const ids = await kw(uid, 'product.template', 'create', [chunk]);
        report.created += ids.length;
        for (let j = 0; j < chunk.length; j++) { if (chunk[j].barcode) barcodeIds.push(ids[j]); }
      } catch (e) {
        // fallback satu-satu agar produk bermasalah tidak menggagalkan chunk
        for (const v of chunk) {
          try { const id = await kw(uid, 'product.template', 'create', [v]); report.created++; if (v.barcode) barcodeIds.push(id); }
          catch (e2) { report.failed.push({ sku: v.default_code, name: v.name, error: e2.message }); }
        }
      }
      processed += chunk.length;
      if (processed % 2000 < 250) console.log(`  progress: ${processed}/${priced.length} (created=${report.created}, failed=${report.failed.length})`);
    }
    report.perCategory[cat] = items.length;
  }

  // 4) tag produk barcode valid -> "Bandingkan Harga" (bulk write per 1000)
  for (let i = 0; i < barcodeIds.length; i += 1000) {
    const chunk = barcodeIds.slice(i, i + 1000);
    await kw(uid, 'product.template', 'write', [chunk, { product_tag_ids: [[6, 0, [tagId]]] }]);
    report.tagged += chunk.length;
  }

  fs.writeFileSync(path.join(__dirname, '..', '..', 'import_report.json'), JSON.stringify(report, null, 1));
  console.log('\nSELESAI. created=', report.created, 'failed=', report.failed.length, 'tagged(Bandingkan Harga)=', report.tagged);
  if (report.failed.length) console.log('Contoh gagal:', JSON.stringify(report.failed.slice(0, 10), null, 1));
})().catch(e => { console.error('FATAL', e.message); process.exit(1); });
