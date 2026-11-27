/**
 * Backfill foto produk ke Odoo PRODUKSI (https://namlah.lokal.or.id — db "namlah", user admin).
 *
 * Sumber URL foto: import_normalized.json (field `image`, hasil scrape Alfagift/Klik Indomaret).
 * Produk tanpa URL foto (Amigoo & MitraMart) DILEWATI — tidak ada sumber fotonya.
 *
 * Perilaku:
 *  - Hanya produk yang BELUM punya image_1920 yang diisi (idempoten, aman di-rerun).
 *  - Foto di-resize ke maks 512px & di-encode JPEG q72 agar ringan.
 *  - Gagal download/write dicatat ke backfill_failed.json (retry dengan --retry-failed).
 *
 * Pakai:
 *   node backfill_images.cjs                 -> dry-run (tanpa tulis ke Odoo)
 *   node backfill_images.cjs --live          -> eksekusi penuh
 *   node backfill_images.cjs --live --limit=25        -> tes 25 produk dulu
 *   node backfill_images.cjs --live --retry-failed    -> ulangi yang gagal saja
 *   node backfill_images.cjs --live --concurrency=4   -> atur paralelisme (default 6)
 */
const fs = require('fs');
const path = require('path');

const URL = "http://127.0.0.1:8069";;
const DB = process.env.ODOO_DB || 'namlah', USER = 'admin';
const PASS = process.env.ODOO_PASSWORD;
if (!PASS) { console.error('Set env ODOO_PASSWORD (password XML-RPC Odoo).'); process.exit(1); }

const args = process.argv.slice(2);
const LIVE = args.includes('--live');
const RETRY_FAILED = args.includes('--retry-failed');
const numArg = (name, def) => {
  const hit = args.find(a => a.startsWith(`--${name}=`));
  const v = hit ? Number(hit.split('=')[1]) : def;
  return Number.isFinite(v) && v > 0 ? Math.floor(v) : def;
};
const LIMIT = numArg('limit', Infinity);
const CONCURRENCY = numArg('concurrency', 6);

const xmlrpc = require('C:/Users/semua/Desktop/Lokalmart/namlah-odoo-addons/node_modules/xmlrpc');
const sharp = require('C:/Users/semua/Desktop/Lokalmart/namlah-odoo-addons/node_modules/sharp');

const common = xmlrpc.createClient({ url: URL + '/xmlrpc/2/common' });
const obj = xmlrpc.createClient({ url: URL + '/xmlrpc/2/object' });
const call = (c, m, p) => new Promise((res, rej) => c.methodCall(m, p, (e, v) => e ? rej(e) : res(v)));
const kw = (uid, model, method, a, kwargs) => call(obj, 'execute_kw', [DB, uid, PASS, model, method, a, kwargs || {}]);

const log = (...a) => console.log(new Date().toISOString().slice(11, 19), ...a);

async function downloadAndEncode(imageUrl) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 20000);
  try {
    const resp = await fetch(imageUrl, {
      signal: controller.signal,
      redirect: 'follow',
      headers: {
        'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36',
        'accept': 'image/avif,image/webp,image/jpeg,image/png,image/*,*/*;q=0.8',
      },
    });
    if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
    const buf = Buffer.from(await resp.arrayBuffer());
    if (buf.length < 200) throw new Error(`file terlalu kecil (${buf.length}b)`);
    const out = await sharp(buf, { failOn: 'none' })
      .rotate()
      .resize({ width: 512, height: 512, fit: 'inside', withoutEnlargement: true })
      .flatten({ background: '#ffffff' })
      .jpeg({ quality: 72, mozjpeg: true })
      .toBuffer();
    return out.toString('base64');
  } finally {
    clearTimeout(timer);
  }
}

(async () => {
  // ---------- sumber data ----------
  const normalized = JSON.parse(fs.readFileSync(path.join(__dirname, '..', '..', 'import_normalized.json'), 'utf8'));
  let candidates = normalized
    .map(p => ({ sku: String(p.sku || '').trim(), name: String(p.name || ''), image: String(p.image || '').trim() }))
    .filter(p => p.sku && /^https?:\/\//i.test(p.image));
  if (RETRY_FAILED) {
    const failedPath = path.join(__dirname, '..', '..', 'backfill_failed.json');
    if (!fs.existsSync(failedPath)) { console.log('Tidak ada backfill_failed.json — tidak ada yang perlu di-retry.'); process.exit(0); }
    const failedSkus = new Set(JSON.parse(fs.readFileSync(failedPath, 'utf8')).map(f => f.sku));
    candidates = candidates.filter(p => failedSkus.has(p.sku));
    log(`Mode retry-failed: ${candidates.length} produk dari backfill_failed.json`);
  }
  log(`Kandidat dengan URL foto: ${candidates.length}`);

  const uid = await call(common, 'authenticate', [DB, USER, PASS, {}]);
  if (!uid) throw new Error('Autentikasi Odoo gagal');
  log('AUTH uid=', uid);

  // ---------- petakan SKU -> id produk Odoo yang BELUM punya foto ----------
  const skuToItem = new Map(candidates.map(p => [p.sku, p]));
  const skus = [...skuToItem.keys()];
  const targets = []; // { odooId, sku, name, image }
  const BATCH = 1000;
  for (let i = 0; i < skus.length; i += BATCH) {
    const batch = skus.slice(i, i + BATCH);
    const rows = await kw(uid, 'product.template', 'search_read', [
      [['default_code', 'in', batch], ['image_1920', '=', false]],
    ], { fields: ['id', 'default_code'], limit: batch.length });
    for (const r of rows) {
      const item = skuToItem.get(String(r.default_code || ''));
      if (item) targets.push({ odooId: r.id, ...item });
    }
    log(`scan ${Math.min(i + BATCH, skus.length)}/${skus.length} -> produk tanpa foto terkumpul: ${targets.length}`);
  }
  const sliced = targets.slice(0, LIMIT);
  log(`Produk yang akan diisi fotonya: ${sliced.length} (dari ${targets.length} yang belum punya foto)`);

  if (!LIVE) {
    log('DRY-RUN. Tambahkan --live untuk eksekusi ke Odoo.');
    process.exit(0);
  }

  // ---------- unduh + tulis ke Odoo ----------
  const failed = [];
  let done = 0, written = 0;
  const queue = [...sliced];
  async function worker() {
    while (queue.length) {
      const item = queue.shift();
      try {
        let b64 = null, lastErr = null;
        for (let attempt = 1; attempt <= 3; attempt++) {
          try { b64 = await downloadAndEncode(item.image); break; }
          catch (e) { lastErr = e; await new Promise(r => setTimeout(r, 1200 * attempt)); }
        }
        if (!b64) throw lastErr || new Error('download gagal');
        await kw(uid, 'product.template', 'write', [[item.odooId], { image_1920: b64 }]);
        written++;
      } catch (e) {
        failed.push({ sku: item.sku, name: item.name, image: item.image, error: String(e.message || e).slice(0, 300) });
      }
      done++;
      if (done % 100 === 0 || done === sliced.length) log(`progress ${done}/${sliced.length} (tertulis=${written}, gagal=${failed.length})`);
      if (done % 500 === 0) fs.writeFileSync(path.join(__dirname, '..', '..', 'backfill_failed.json'), JSON.stringify(failed, null, 1));
    }
  }
  await Promise.all(Array.from({ length: CONCURRENCY }, worker));

  fs.writeFileSync(path.join(__dirname, '..', '..', 'backfill_failed.json'), JSON.stringify(failed, null, 1));
  const reportPath = path.join(__dirname, '..', '..', 'backfill_report.json');
  fs.writeFileSync(reportPath, JSON.stringify({ finishedAt: new Date().toISOString(), attempted: sliced.length, written, failed: failed.length }, null, 1));
  log(`SELESAI. tertulis=${written} gagal=${failed.length}. Detail gagal: backfill_failed.json`);
  process.exit(0);
})().catch(e => { console.error('FATAL', e.message || e); process.exit(1); });
