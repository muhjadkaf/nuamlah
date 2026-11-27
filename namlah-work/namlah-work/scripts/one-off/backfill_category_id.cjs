/**
 * Backfill x_category_id (Many2one product.category) dari x_category (Char complete_name).
 * Jalankan SETELAH module namlah_core di-update (field x_category_id harus sudah ada).
 *
 * Pakai:
 *   node backfill_category_id.cjs          -> dry-run (hanya hitung)
 *   node backfill_category_id.cjs --apply  -> tulis ke Odoo
 */
const xmlrpc = require('xmlrpc');
const URL = 'https://namlah.lokal.or.id';
const DB = process.env.ODOO_DB || 'namlah', USER = 'admin';
const PASS = process.env.ODOO_PASSWORD;
if (!PASS) { console.error('Set env ODOO_PASSWORD (password XML-RPC Odoo).'); process.exit(1); }
const APPLY = process.argv.includes('--apply');
const common = xmlrpc.createSecureClient({ url: URL + '/xmlrpc/2/common' });
const obj = xmlrpc.createSecureClient({ url: URL + '/xmlrpc/2/object' });
const call = (c, m, p) => new Promise((res, rej) => c.methodCall(m, p, (e, v) => (e ? rej(e) : res(v))));
const kw = (uid, model, method, args, kwargs) =>
  call(obj, 'execute_kw', [DB, uid, PASS, model, method, args, kwargs || {}]);

(async () => {
  const uid = await call(common, 'authenticate', [DB, USER, PASS, {}]);
  console.log('auth uid=', uid, '| mode:', APPLY ? 'APPLY' : 'DRY-RUN');

  // 1) peta complete_name -> id
  const cats = await kw(uid, 'product.category', 'search_read', [[]], {
    fields: ['name', 'parent_id', 'complete_name'],
    limit: 10000,
  });
  const byPath = new Map();
  for (const c of cats) {
    if (c.complete_name) byPath.set(String(c.complete_name).trim(), c.id);
  }
  console.log('kategori di Odoo:', byPath.size);

  // 2) ambil semua submission yang punya teks kategori tapi belum punya id
  const subs = await kw(
    uid,
    'x_namlah.product.submission',
    'search_read',
    [[['x_category', '!=', false]]],
    { fields: ['id', 'x_category', 'x_category_id'], limit: 20000 },
  );
  console.log('submission dgn x_category:', subs.length);

  const chunks = new Map(); // category_id -> [submission ids]
  let already = 0, unmatched = new Map();
  for (const s of subs) {
    if (Array.isArray(s.x_category_id) && s.x_category_id[0]) { already++; continue; }
    const raw = String(s.x_category || '').trim();
    let id = byPath.get(raw);
    if (!id) {
      // fallback: separator '>' (format import lama) -> ' / '
      const alt = raw.split('>').map((p) => p.trim()).filter(Boolean).join(' / ');
      id = byPath.get(alt);
    }
    if (!id) {
      unmatched.set(raw, (unmatched.get(raw) || 0) + 1);
      continue;
    }
    if (!chunks.has(id)) chunks.set(id, []);
    chunks.get(id).push(s.id);
  }

  let willUpdate = 0;
  for (const ids of chunks.values()) willUpdate += ids.length;
  console.log('sudah punya x_category_id:', already);
  console.log('akan diisi:', willUpdate);
  console.log('tidak ketemu kategorinya:', [...unmatched.values()].reduce((a, b) => a + b, 0));
  for (const [path, n] of [...unmatched.entries()].sort((a, b) => b[1] - a[1])) {
    console.log('   MISS', n, 'x', path);
  }

  if (!APPLY) {
    console.log('\nDRY-RUN — jalankan dengan --apply untuk menulis.');
    process.exit(0);
  }
  let updated = 0;
  for (const [catId, ids] of chunks) {
    for (let i = 0; i < ids.length; i += 500) {
      await kw(uid, 'x_namlah.product.submission', 'write', [ids.slice(i, i + 500), { x_category_id: catId }]);
      updated += Math.min(500, ids.length - i);
    }
  }
  console.log('DONE updated:', updated);
  process.exit(0);
})().catch((e) => {
  console.error('FATAL', e.message);
  process.exit(1);
});
