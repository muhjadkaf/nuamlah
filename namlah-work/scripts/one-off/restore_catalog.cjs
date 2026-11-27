/**
 * Recovery: kembalikan catalog ke Odoo Lokal 127.0.0.1:8069 dari import_normalized.json.
 * Jalankan: cd namlah-odoo-addons && node ../restore_catalog.cjs
 */
const fs = require('fs');
const path = require('path');
const xmlrpc = require('xmlrpc');
const sleep = ms => new Promise(r => setTimeout(r, ms));

const URL = 'http://127.0.0.1:8069';
const DB = process.env.ODOO_DB || 'namlah', USER = 'admin';
const PASS = process.env.ODOO_PASSWORD;
if (!PASS) { console.error('Set env ODOO_PASSWORD (password XML-RPC Odoo).'); process.exit(1); }
const MEGA = 'mega_lokalkaryabakti';
const TAG_NAME = 'Bandingkan Harga';
const log = (...a) => console.log(new Date().toISOString().slice(11, 19), ...a);

const common = xmlrpc.createClient({ url: URL + '/xmlrpc/2/common', cookies: true, encoding: 'utf-8' });
const object = xmlrpc.createClient({ url: URL + '/xmlrpc/2/object', cookies: true, encoding: 'utf-8' });
const call = (client, method, params) => new Promise((res, rej) => client.methodCall(method, params, (e, v) => e ? rej(e) : res(v)));
const kw = (uid, model, method, args, kwargs) => call(object, 'execute_kw', [DB, uid, PASS, model, method, args, kwargs || {}]);
const id1 = async (uid, model, domain) => (await kw(uid, model, 'search', [domain], { limit: 1 }))[0] || null;

const data = JSON.parse(fs.readFileSync(path.join(__dirname, '..', '..', 'import_normalized.json'), 'utf8'));
console.log('data:', data.length, 'products');

// ---- 1. ensure categories ----
const catMap = new Map(); // full path -> id
async function ensureAllCategories() {
  const uniquePaths = [...new Set(data.map(p => p.path.join(' / ')))];
  console.log('unique paths:', uniquePaths.length);
  // For each unique path, find-or-create each level
  for (const pathStr of uniquePaths) {
    const segs = pathStr.split(' / ');
    let parentId = false;
    for (const seg of segs) {
      const key = segs.slice(0, segs.indexOf(seg) + 1).join(' / ');
      if (catMap.has(key)) { parentId = catMap.get(key); continue; }
      // search existing by parent + name
      const domain = [['name', '=', seg], ['parent_id', '=', parentId || false]];
      let existing = await kw(0, 'product.category', 'search', [domain], { limit: 1 });
      if (existing && existing.length) {
        catMap.set(key, existing[0]);
        parentId = existing[0];
      } else {
        const id = await kw(0, 'product.category', 'create', [{ name: seg, parent_id: parentId || false, x_namlah_status: 'approved' }]);
        catMap.set(key, id);
        parentId = id;
      }
    }
  }
  console.log('categories ready:', catMap.size);
}

// ---- 2. create products ----
(async () => {
  const uid = await call(common, 'authenticate', [DB, USER, PASS, {}]);
  if (!uid) { console.error('AUTH FAIL'); process.exit(1); }
  console.log('uid:', uid);

  log('Ensuring categories...');
  await ensureAllCategories();

  // existing skus
  const existing = await kw(uid, 'product.template', 'search_read', [[['default_code', '!=', false]]], { fields: ['default_code'], limit: 30000 });
  const existingSet = new Set(existing.map(e => e.default_code));
  console.log('existing:', existingSet.size, 'will skip');

  const toCreate = data.filter(p => !existingSet.has(p.sku));
  console.log('to create:', toCreate.length);

  // tag
  let tagId = await id1(uid, 'product.tag', [['name', '=', TAG_NAME]]);
  if (!tagId) { tagId = await kw(uid, 'product.tag', 'create', [{ name: TAG_NAME }]); }

  const barcodeIds = [];
  let created = 0, failed = 0;
  const validBarcode = b => { b = String(b || '').replace(/[\s-]/g, ''); return /^(\d{8}|\d{12}|\d{13}|\d{14})$/.test(b) ? b : ''; };

  const BATCH = 200;
  for (let i = 0; i < toCreate.length; i += BATCH) {
    const chunk = toCreate.slice(i, i + BATCH).map(p => {
      const barcode = validBarcode(p.barcode) || false;
      const pathStr = (p.path || []).join(' / ');
      const categId = catMap.get(pathStr) || false;
      return {
        name: p.name, default_code: p.sku,
        list_price: Math.max(0, Math.round(Number(p.price) || 0)),
        barcode, categ_id: categId,
        sale_ok: true, purchase_ok: false, type: 'consu',
      };
    });
    try {
      const ids = await kw(uid, 'product.template', 'create', [chunk]);
      for (let j = 0; j < chunk.length; j++) {
        if (chunk[j].barcode) barcodeIds.push(ids[j]);
        created++;
      }
    } catch (e) {
      for (const v of chunk) {
        try { await kw(uid, 'product.template', 'create', [v]); created++; } catch (e2) { failed++; if (failed <= 5) console.error('  fail:', v.default_code, e2.message); }
      }
    }
    log(`products ${Math.min(i + BATCH, toCreate.length)}/${toCreate.length} created=${created} failed=${failed}`);
    await sleep(150);
  }

  // 3) tag barcode products
  log(`tagging ${barcodeIds.length} products with '${TAG_NAME}'`);
  for (let i = 0; i < barcodeIds.length; i += 1000) {
    await kw(uid, 'product.template', 'write', [barcodeIds.slice(i, i + 1000), { product_tag_ids: [[6, 0, [tagId]]] }]);
  }

  console.log('DONE products created:', created, 'failed:', failed, 'tagged:', barcodeIds.length);

  // 4) Create x_namlah.product.submission for published mega catalog
  log('Creating submissions...');
  const existingSubs = new Set();
  const subs = await kw(uid, 'x_namlah.product.submission', 'search_read', [[['x_status', '=', 'published']]], { fields: ['x_sku'], limit: 30000 });
  for (const s of subs) existingSubs.add(s.x_sku);
  console.log('existing published subs:', existingSubs.size);

  const subsToCreate = data.filter(p => !existingSubs.has(p.sku));
  console.log('submissions to create:', subsToCreate.length);

  let subCreated = 0, subFailed = 0;
  for (let i = 0; i < subsToCreate.length; i += BATCH) {
    const chunk = subsToCreate.slice(i, i + BATCH).map(p => {
      const pathStr = (p.path || []).join(' / ');
      return {
        x_name: p.name, x_sku: p.sku,
        x_barcode: validBarcode(p.barcode) || false,
        x_price: Math.max(0, Number(p.price) || 0),
        x_category: pathStr,
        x_kind: 'koloni',
        x_koloni_code: MEGA,
        x_status: 'published',
        x_sell_on_lokalmart: true,
        x_uom: p.uom || 'Unit',
        x_image_1920: false, // no image for now
      };
    });
    try { await kw(uid, 'x_namlah.product.submission', 'create', [chunk]); subCreated += chunk.length; }
    catch (e) {
      for (const v of chunk) {
        try { await kw(uid, 'x_namlah.product.submission', 'create', [v]); subCreated++; } catch (e2) { subFailed++; if (subFailed <= 5) console.error('  sub fail:', v.x_sku, e2.message); }
      }
    }
    log(`submissions ${Math.min(i + BATCH, subsToCreate.length)}/${subsToCreate.length} created=${subCreated} failed=${subFailed}`);
    await sleep(150);
  }

  console.log('DONE submissions:', subCreated, 'failed:', subFailed);
  process.exit(0);
})().catch(e => { console.error('FATAL', e); process.exit(1); });
