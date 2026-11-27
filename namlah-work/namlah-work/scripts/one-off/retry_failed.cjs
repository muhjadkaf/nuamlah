/**
 * Retry import produk yang gagal di import_lokalmart.cjs (transient "Invalid XML-RPC message").
 * - Skip produk yang sudah ada di Odoo (default_code == sku), jadi aman dijalankan berulang.
 * - Chunk kecil + delay agar tidak membanjiri Odoo/tunnel.
 * - Tag "Bandingkan Harga" diterapkan ke produk barcode valid yang (re)dibuat.
 */
const fs = require('fs');
const path = require('path');
const xmlrpc = require('xmlrpc');

const URL = 'https://namlah.lokal.or.id';
const DB = process.env.ODOO_DB || 'namlah', USER = 'admin';
const PASS = process.env.ODOO_PASSWORD;
if (!PASS) { console.error('Set env ODOO_PASSWORD (password XML-RPC Odoo).'); process.exit(1); }
const UOM_UNITS = 1;
const TAG_NAME = 'Bandingkan Harga';
const sleep = ms => new Promise(r => setTimeout(r, ms));
const validBarcode = b => { b = String(b || '').replace(/[\s-]/g, ''); return /^(\d{8}|\d{12}|\d{13}|\d{14})$/.test(b) ? b : ''; };

const report = JSON.parse(fs.readFileSync(path.join(__dirname, '..', '..', 'import_report.json'), 'utf8'));
const failedSkus = new Set(report.failed.map(f => f.sku));
const normalized = JSON.parse(fs.readFileSync(path.join(__dirname, '..', '..', 'import_normalized.json'), 'utf8'));
const items = normalized.filter(p => failedSkus.has(p.sku));
console.log('Akan diretry:', items.length, 'produk (dari', failedSkus.size, 'gagal)');

const common = xmlrpc.createSecureClient({ url: URL + '/xmlrpc/2/common' });
const obj = xmlrpc.createSecureClient({ url: URL + '/xmlrpc/2/object' });
const call = (c, m, p) => new Promise((res, rej) => c.methodCall(m, p, (e, v) => e ? rej(e) : res(v)));
const kw = (uid, model, method, args, kwargs) => call(obj, 'execute_kw', [DB, uid, PASS, model, method, args, kwargs || {}]);

(async () => {
  const uid = await call(common, 'authenticate', [DB, USER, PASS, {}]);
  console.log('AUTH uid=', uid);

  const foundTags = await kw(uid, 'product.tag', 'search_read', [[['name', '=', TAG_NAME]]], { fields: ['id'], limit: 1 });
  const tagId = foundTags[0].id;

  // kategori existing -> map path key
  const catCache = new Map();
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
        if (!id) id = await kw(uid, 'product.category', 'create', [{ name: seg, parent_id: pid || false, x_namlah_status: 'approved' }]);
        siblings.set(seg, id);
        byParent.set(pid, siblings);
        catCache.set(key, id);
      }
      pid = catCache.get(key);
    }
    return pid;
  }

  // filter yang sudah ada
  const existingSkus = new Set();
  const skus = items.map(p => p.sku);
  for (let i = 0; i < skus.length; i += 200) {
    const chunk = skus.slice(i, i + 200);
    const found = await kw(uid, 'product.template', 'search_read', [[['default_code', 'in', chunk]]], { fields: ['default_code'], limit: 300 });
    for (const f of found) existingSkus.add(f.default_code);
  }
  const todo = items.filter(p => !existingSkus.has(p.sku));
  console.log('Sudah ada (dilewati):', existingSkus.size, '| akan dibuat:', todo.length);

  const barcodeIds = [];
  let created = 0;
  const stillFailed = [];
  for (let i = 0; i < todo.length; i += 25) {
    const chunk = todo.slice(i, i + 25);
    const valsList = [];
    for (const p of chunk) {
      await ensurePath(p.path);
      const v = {
        name: String(p.name || '').trim().slice(0, 300),
        default_code: String(p.sku || '').trim() || false,
        list_price: Number(p.price) || 0,
        categ_id: catCache.get(catKey(p.path)),
        uom_id: UOM_UNITS,
        type: 'consu',
        sale_ok: true,
        purchase_ok: true,
        description: `${p.sourceLabel} | sku=${p.sku} | uom=${p.uom || '-'}${p.notes ? '\n' + String(p.notes).slice(0, 2000) : ''}`,
      };
      const bc = validBarcode(p.barcode);
      if (bc) v.barcode = bc;
      valsList.push(v);
    }
    let ok = false;
    for (let attempt = 1; attempt <= 3 && !ok; attempt++) {
      try {
        const ids = await kw(uid, 'product.template', 'create', [valsList]);
        created += ids.length;
        for (let j = 0; j < valsList.length; j++) if (valsList[j].barcode) barcodeIds.push(ids[j]);
        ok = true;
      } catch (e) {
        console.log(`  chunk ${i}/${todo.length} attempt ${attempt} gagal: ${e.message}`);
        await sleep(1500);
      }
    }
    if (!ok) {
      // satu-satu dengan jeda
      for (const v of valsList) {
        let done = false;
        for (let attempt = 1; attempt <= 3 && !done; attempt++) {
          try { const id = await kw(uid, 'product.template', 'create', [v]); created++; if (v.barcode) barcodeIds.push(id); done = true; }
          catch (e) { await sleep(1200); }
        }
        if (!done) stillFailed.push({ sku: v.default_code, name: v.name });
      }
    }
    await sleep(250);
    if (i % 500 === 0) console.log(`  progress ${i}/${todo.length} created=${created} failed=${stillFailed.length}`);
  }

  for (let i = 0; i < barcodeIds.length; i += 1000) {
    const chunk = barcodeIds.slice(i, i + 1000);
    await kw(uid, 'product.template', 'write', [chunk, { product_tag_ids: [[6, 0, [tagId]]] }]);
  }

  const out = { created, tagged: barcodeIds.length, stillFailed, skippedExisting: existingSkus.size };
  fs.writeFileSync(path.join(__dirname, '..', '..', 'import_retry_report.json'), JSON.stringify(out, null, 1));
  console.log('\nSELESAI retry. created=', created, 'tagged=', barcodeIds.length, 'stillFailed=', stillFailed.length, 'skipped=', existingSkus.size);
})().catch(e => { console.error('FATAL', e.message); process.exit(1); });
