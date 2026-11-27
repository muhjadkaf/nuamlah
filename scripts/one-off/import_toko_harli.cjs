/**
 * Onboarding Toko Harli (Harli Home Cook, Jember) sebagai toko jastip di Odoo PRODUKSI
 * (https://namlah.lokal.or.id — db "namlah", user admin).
 *
 * Sumber data: scripts/one-off/toko_harli_products.json (dikumpulkan dari postingan
 * publik FB/X/IG/Shopee, 18 Nov 2026). Sebagian besar harga SUDAH USANG — masuk
 * sebagai submission PENDING, bukan published.
 *
 * Yang dilakukan saat --live:
 *   1. res.partner "Toko Harli (Harli Home Cook)" (ref TOKO-HARLI, kind toko_jastip)
 *      — dibuat NONAKTIF (x_jastip_active=false, permit='none') sampai izin toko
 *      tercatat. SKRIP INI TIDAK PERNAH mengaktifkan toko / mengubah status izin.
 *   2. x_namlah.product.submission per produk: x_kind='jastip',
 *      x_sell_on_lokalmart=false, x_koloni_code=false, x_submitted_by_partner_id=toko,
 *      x_reviewed_by_partner_id=false.
 *      KENAPA DUA FASE (pola MR DIY, mrdiy_household_import.py): hook kurasi
 *      `_namlah_ensure_task()` hanya jalan saat create bila x_status=='pending'
 *      → membuat N task kurasi + N pesan WA ke Ratu. Jadi dibuat sebagai
 *      'rejected' (sentinel x_rejection_reason) lalu write ke 'pending' —
 *      write() tidak memicu side effect.
 *   3. Dedup by nama (case-insensitive) per toko — aman dijalankan ulang.
 *
 * Pakai:
 *   node import_toko_harli.cjs          -> dry-run (tanpa tulis ke Odoo)
 *   node import_toko_harli.cjs --live   -> eksekusi ke Odoo (butuh ODOO_PASSWORD)
 *
 * Env var: ODOO_URL (default https://namlah.lokal.or.id), ODOO_DB (default namlah),
 *          ODOO_USERNAME (default admin), ODOO_PASSWORD (wajib untuk --live).
 */
const fs = require('fs');
const path = require('path');

const DATA = JSON.parse(fs.readFileSync(path.join(__dirname, 'toko_harli_products.json'), 'utf8'));
const URL = process.env.ODOO_URL || 'https://namlah.lokal.or.id';
const DB = process.env.ODOO_DB || 'namlah';
const USER = process.env.ODOO_USERNAME || 'admin';
const PASS = process.env.ODOO_PASSWORD;
const LIVE = process.argv.includes('--live');
const VENDOR = DATA.vendor;

if (LIVE && !PASS) {
  console.error('Set env ODOO_PASSWORD (password XML-RPC Odoo) untuk --live.');
  process.exit(1);
}

const norm = s => String(s || '').trim().toLowerCase().replace(/\s+/g, ' ');

if (!LIVE) {
  console.log('DRY-RUN — tidak ada yang ditulis ke Odoo.\n');
  console.log('Vendor yang akan didaftarkan:');
  console.log(JSON.stringify(VENDOR, null, 2));
  console.log(`\n${DATA.products.length} produk (semua x_kind=jastip, x_status=pending):`);
  for (const p of DATA.products) {
    console.log(`  - ${p.name} — Rp ${p.price.toLocaleString('id-ID')} / ${p.uom}  [sumber ${p.price_date}${p.stale ? ', USANG' : ''}]`);
  }
  console.log('\nCatatan:');
  for (const n of DATA._notes) console.log('  *', n);
  console.log('\nJalankan dengan --live untuk menulis ke Odoo.');
  process.exit(0);
}

const xmlrpc = require('xmlrpc');
const common = xmlrpc.createSecureClient({ url: URL + '/xmlrpc/2/common' });
const obj = xmlrpc.createSecureClient({ url: URL + '/xmlrpc/2/object' });
const call = (c, m, p) => new Promise((res, rej) => c.methodCall(m, p, (e, v) => e ? rej(e) : res(v)));
const kw = (uid, model, method, args, kwargs) => call(obj, 'execute_kw', [DB, uid, PASS, model, method, args, kwargs || {}]);

(async () => {
  const uid = await call(common, 'authenticate', [DB, USER, PASS, {}]);
  if (!uid) throw new Error('Autentikasi gagal — periksa ODOO_USERNAME/ODOO_PASSWORD.');
  console.log('AUTH uid=', uid);

  // state Jawa Timur & negara Indonesia (untuk alamat partner)
  const states = await kw(uid, 'res.country.state', 'search_read', [[['name', 'ilike', 'Jawa Timur']]], { fields: ['id'], limit: 1 });
  const stateId = states[0] ? states[0].id : false;
  const countries = await kw(uid, 'res.country', 'search_read', [[['code', '=', 'ID']]], { fields: ['id'], limit: 1 });
  const countryId = countries[0] ? countries[0].id : false;

  // 1) partner Toko Harli (cari by ref, lalu by nama) — JANGAN aktifkan jastip
  let partnerId;
  const byRef = await kw(uid, 'res.partner', 'search_read', [[['ref', '=', VENDOR.ref]]], { fields: ['id', 'name'], limit: 1 });
  if (byRef.length) {
    partnerId = byRef[0].id;
    console.log('Partner sudah ada (ref TOKO-HARLI), id=', partnerId);
  } else {
    const byName = await kw(uid, 'res.partner', 'search_read', [[['name', 'ilike', 'Toko Harli']]], { fields: ['id', 'name'], limit: 1 });
    if (byName.length) {
      partnerId = byName[0].id;
      console.log('Partner ditemukan by nama:', byName[0].name, 'id=', partnerId);
    } else {
      partnerId = await kw(uid, 'res.partner', 'create', [{
        name: VENDOR.name,
        ref: VENDOR.ref,
        is_company: true,
        supplier_rank: VENDOR.supplier_rank,
        street: VENDOR.street,
        street2: VENDOR.street2,
        city: VENDOR.city,
        zip: VENDOR.zip,
        state_id: stateId,
        country_id: countryId,
        phone: VENDOR.phone,
        x_namlah_partner_kind: VENDOR.x_namlah_partner_kind,
        x_namlah_is_koloni: false,
        x_jastip_chain: VENDOR.x_jastip_chain,
        x_jastip_store_code: VENDOR.x_jastip_store_code,
        // sengaja TIDAK di-set: x_jastip_active (default False) & x_jastip_permit_status (default 'none')
        // → toko tidak bisa dipakai jastip sampai izin tercatat & diaktifkan manual.
        // catatan: Odoo ini tidak punya field 'mobile' di res.partner — nomor HP digabung ke comment
        comment: `${VENDOR._comment} Telp/WA toko: ${VENDOR.phone} / HP ${VENDOR.mobile}.`,
      }]);
      console.log('Partner dibuat, id=', partnerId);
    }
  }

  // 2) submissions produk jastip (dedup by nama per toko)
  const existing = await kw(uid, 'x_namlah.product.submission', 'search_read',
    [[['x_store_partner_id', '=', partnerId]]], { fields: ['x_name'], limit: 1000 });
  const seen = new Set(existing.map(r => norm(r.x_name)));
  console.log('Submission existing untuk toko ini:', seen.size);

  const report = { partnerId, created: [], skipped: [], failed: [] };
  for (const p of DATA.products) {
    const key = norm(p.name);
    if (seen.has(key)) { report.skipped.push(p.name); continue; }
    const noteParts = [
      `Onboarding jastip Toko Harli — sumber: ${p.source} (harga ${p.price_date}${p.stale ? ', SUDAH USANG, konfirmasi ke toko' : ''}).`,
      `Kategori saran: ${p.category_text}.`,
      'Telp/WA toko: 0331-424222 (Jember).',
    ];
    if (p.note) noteParts.push(`Catatan: ${p.note}`);
    try {
      const id = await kw(uid, 'x_namlah.product.submission', 'create', [{
        x_name: p.name,
        x_price: p.price,
        x_uom: p.uom || 'Unit',
        x_category: p.category_text,
        x_notes: noteParts.join('\n'),
        x_kind: 'jastip',
        x_sell_on_lokalmart: false,
        x_koloni_code: false,
        x_store_partner_id: partnerId,
        x_submitted_by_partner_id: partnerId,
        x_reviewed_by_partner_id: false,
        // FASE 1: 'rejected' + sentinel -> hook kurasi tidak memicu task/WA.
        x_status: 'rejected',
        x_rejection_reason: '__import_toko_harli_pending__',
      }]);
      report.created.push({ id, name: p.name });
      seen.add(key);
    } catch (e) {
      report.failed.push({ name: p.name, error: e.message });
    }
  }

  // FASE 2 — ubah jadi pending (write() tidak memicu hook kurasi/WA)
  const createdIds = report.created.map(r => r.id);
  for (let i = 0; i < createdIds.length; i += 100) {
    await kw(uid, 'x_namlah.product.submission', 'write', [createdIds.slice(i, i + 100), {
      x_status: 'pending',
      x_rejection_reason: false,
    }]);
  }
  if (createdIds.length) console.log(`FASE 2: ${createdIds.length} submission diubah ke pending.`);

  const out = path.join(__dirname, '..', '..', 'toko_harli_import_report.json');
  fs.writeFileSync(out, JSON.stringify(report, null, 1));
  console.log(`\nSELESAI. created=${report.created.length} skipped=${report.skipped.length} failed=${report.failed.length}`);
  console.log('Partner id=', partnerId, '(NONAKTIF — aktifkan manual setelah izin toko tercatat di form Jastip)');
  console.log('Report:', out);
  if (report.failed.length) console.log('Gagal:', JSON.stringify(report.failed, null, 1));
})().catch(e => { console.error('FATAL', e.message); process.exit(1); });
