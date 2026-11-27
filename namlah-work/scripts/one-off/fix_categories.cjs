/** Perbaikan produk salah kategori (substring false-positive):
 *  - 6x "...Steak ..." -> Teh, padahal daging/ikan
 *  - 5x "...Watermelon/Water..." -> Air Mineral, padahal bukan air mineral
 *  - 10x "...jamur..." -> Selai & Topping, padahal jamur bukan selai
 *  - 1x "Monster Jam ... Truck" -> Selai & Topping, padahal mainan
 */
const xmlrpc = require('xmlrpc');
const URL = 'https://namlah.lokal.or.id';
const DB = process.env.ODOO_DB || 'namlah', USER = 'admin';
const PASS = process.env.ODOO_PASSWORD;
if (!PASS) { console.error('Set env ODOO_PASSWORD (password XML-RPC Odoo).'); process.exit(1); }
const common = xmlrpc.createSecureClient({ url: URL + '/xmlrpc/2/common' });
const obj = xmlrpc.createSecureClient({ url: URL + '/xmlrpc/2/object' });
const call = (c, m, p) => new Promise((res, rej) => c.methodCall(m, p, (e, v) => e ? rej(e) : res(v)));
const kw = (uid, model, method, args, kwargs) => call(obj, 'execute_kw', [DB, uid, PASS, model, method, args, kwargs || {}]);

// sku -> kategori tujuan (path string lengkap, di-resolve by name)
const FIX = {
  'KD-91173': 'Produk Segar & Beku > Makanan Segar > Ikan & Seafood',
  'KD-29565940': 'Produk Segar & Beku > Makanan Segar > Ikan & Seafood',
  'KD-90936': 'Produk Segar & Beku > Makanan Segar > Daging & Olahan',
  'KD-90970': 'Produk Segar & Beku > Makanan Segar > Daging & Olahan',
  'KD-90991': 'Produk Segar & Beku > Makanan Segar > Daging & Olahan',
  'KD-90792': 'Produk Segar & Beku > Makanan Segar > Daging & Olahan',
  'KD-33962977': 'Personal Care > Perawatan Wajah > Pelembab & Serum Wajah',
  'KD-26060102': 'Personal Care > Perawatan Gigi & Mulut > Cairan Pembersih Mulut',
  'KD-27075943': 'Rokok & Tembakau > Rokok',
  'KD-14477425': 'Rokok & Tembakau > Rokok',
  'KD-91422': 'Kebutuhan Ibu & Anak > Perlengkapan Mandi & Perawatan Anak > Tisu Basah Bayi',
  'KD-38685': 'Kebutuhan Kesehatan > Obat-Obatan > Obat Jamur & Gatal',
  'KD-92381': 'Kebutuhan Dapur > Bahan Masakan > Bumbu & Pelengkap Masakan',
  'KD-91792': 'Produk Segar & Beku > Makanan Segar > Sayur',
  'MITRA-266': 'Produk Segar & Beku > Makanan Segar > Sayur',
  'MITRA-264': 'Produk Segar & Beku > Makanan Segar > Sayur',
  'KD-91761': 'Produk Segar & Beku > Makanan Segar > Sayur',
  'MITRA-268': 'Produk Segar & Beku > Makanan Segar > Sayur',
  'KD-34059081': 'Kebutuhan Dapur > Bahan Masakan > Bumbu & Pelengkap Masakan',
  'KD-93064': 'Kebutuhan Dapur > Bahan Masakan > Bumbu & Pelengkap Masakan',
  'KD-29653': 'Kebutuhan Dapur > Bahan Masakan > Bumbu & Pelengkap Masakan',
  'KD-92821': 'Lifestyle > Mainan & Hiburan > Mainan & Sticker',
};

(async () => {
  const uid = await call(common, 'authenticate', [DB, USER, PASS, {}]);
  // resolve path kategori -> id
  const existing = await kw(uid, 'product.category', 'search_read', [[]], { fields: ['name', 'parent_id'], limit: 5000 });
  const byKey = new Map();
  const parentName = new Map();
  const idOf = new Map();
  for (const c of existing) idOf.set(c.id, c);
  // bangun complete path dari parent chain
  function fullPath(c) {
    const parts = [c.name];
    let cur = c;
    while (cur.parent_id) { cur = idOf.get(cur.parent_id[0]); if (!cur) break; parts.unshift(cur.name); }
    return parts.join(' > ');
  }
  for (const c of existing) byKey.set(fullPath(c), c.id);
  const target = {};
  for (const p of Object.values(FIX)) {
    if (!target[p]) {
      const id = byKey.get(p);
      if (!id) throw new Error('Kategori tidak ditemukan: ' + p);
      target[p] = id;
    }
  }
  let moved = 0;
  for (const [sku, path] of Object.entries(FIX)) {
    const found = await kw(uid, 'product.template', 'search_read', [[['default_code', '=', sku]]], { fields: ['id', 'name'], limit: 5 });
    if (!found.length) { console.log('TIDAK ADA:', sku); continue; }
    const ids = found.map(f => f.id);
    await kw(uid, 'product.template', 'write', [ids, { categ_id: target[path] }]);
    console.log('OK', sku, '->', path, '(', ids.length, 'produk )');
    moved += ids.length;
  }
  console.log('\nTotal dipindah:', moved);
})().catch(e => { console.error('FATAL', e.message); process.exit(1); });
