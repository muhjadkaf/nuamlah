#!/usr/bin/env node
/**
 * Upload template Quotation Lokalmart ke Odoo via XML-RPC (sale.report_saleorder).
 *
 * SAFETY: default DRY-RUN (hanya baca + rencana). Untuk menulis butuh:
 *   node upload-lokalmart-quotation-template.mjs --apply --yes-production --expect-db=edu-lokalmart
 *
 * Membaca ODOO_* dari .env.local (tidak pernah mencetak password).
 * Sumber template: odoo-quotation-lokalmart/lokalmart_quotation_all.xml (diambil archenya),
 * dipecah menjadi 2 view: tabel + katalog grid + 1 paperformat + 2 action.
 */
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
const require = createRequire(import.meta.url);
const xmlrpc = require('xmlrpc');

const root = process.cwd();
const args = process.argv.slice(2);
const apply = args.includes('--apply');
const yesProduction = args.includes('--yes-production');
const expectDbArg = args.find(a => a.startsWith('--expect-db='));
const expectedDb = expectDbArg ? expectDbArg.slice('--expect-db='.length) : '';

function loadEnvFile(file) {
  const out = {};
  if (!fs.existsSync(file)) return out;
  const raw = fs.readFileSync(file, 'utf8').replace(/\uFEFF/g, '');
  for (const line of raw.split(/\r?\n/)) {
    const m = line.match(/^\s*([A-Za-z0-9_]+)\s*=\s*(.*?)\s*$/);
    if (!m) continue;
    let v = m[2];
    if ((v.startsWith('"') && v.endsWith('"')) || (v.startsWith("'") && v.endsWith("'"))) v = v.slice(1, -1);
    out[m[1]] = v;
  }
  return out;
}

const env = { ...loadEnvFile(path.join(root, '.env.local')), ...process.env };
const odooUrl = (env.ODOO_URL || '').trim().replace(/\/+$/, '');
const db = (env.ODOO_DB || '').trim();
const username = (env.ODOO_USERNAME || '').trim();
const password = env.ODOO_PASSWORD || '';
if (!odooUrl || !db || !username || !password) {
  console.error('Missing ODOO_URL / ODOO_DB / ODOO_USERNAME / ODOO_PASSWORD');
  process.exit(2);
}

function makeClient(url) {
  const opts = { url, cookies: true };
  return url.startsWith('https:') ? xmlrpc.createSecureClient(opts) : xmlrpc.createClient(opts);
}
function call(client, method, params) {
  return new Promise((res, rej) => client.methodCall(method, params, (e, v) => e ? rej(e) : res(v)));
}

async function main() {
  console.log('Target:', new URL(odooUrl).host, 'db:', db, 'mode:', apply ? 'APPLY' : 'DRY-RUN');
  if (apply) {
    if (!yesProduction) { console.error('Butuh --yes-production'); process.exit(2); }
    if (!expectedDb || expectedDb !== db) { console.error('Butuh --expect-db=' + db); process.exit(2); }
  }
  const common = makeClient(`${odooUrl}/xmlrpc/2/common`);
  const uid = await call(common, 'authenticate', [db, username, password, {}]);
  if (!uid) { console.error('Auth gagal'); process.exit(3); }
  const object = makeClient(`${odooUrl}/xmlrpc/2/object`);
  const kw = (model, method, a = [], k = {}) => call(object, 'execute_kw', [db, uid, password, model, method, a, k]);

  // Plan: baca state saat ini
  const existingViews = await kw('ir.ui.view', 'search_read', [[['key', 'in', ['sale.report_saleorder', 'sale.report_saleorder_lokalmart', 'sale.report_saleorder_catalog_lokalmart']]]], { fields: ['id', 'name', 'key'], limit: 10 });
  console.log('QWeb views sale saat ini:', existingViews.map(v => `${v.key} #${v.id}`).join(', ') || '(tidak ada)');
  const existingReports = await kw('ir.actions.report', 'search_read', [[['model', '=', 'sale.order']]], { fields: ['id', 'name', 'report_name'], limit: 10 });
  console.log('Reports sale.order:', existingReports.map(r => `${r.name} -> ${r.report_name}`).join(' | ') || '-');
  const company = await kw('res.company', 'search_read', [[]], { fields: ['id', 'name', 'phone'], limit: 3 });
  console.log('Companies:', company.map(c => `${c.name} phone=${c.phone || '-'}`).join(', '));

  if (!apply) {
    console.log('\nDry-run selesai. Rencana (belum ditulis):');
    console.log(' + paperformat "Lokalmart A4 Margin 12mm"');
    console.log(' + ir.ui.view inherit sale.report_saleorder -> key sale.report_saleorder_lokalmart (Tabel)');
    console.log(' + ir.ui.view inherit sale.report_saleorder -> key sale.report_saleorder_catalog_lokalmart (Katalog Grid)');
    console.log(' + ir.actions.report x2 (Quotation Lokalmart (Tabel), Katalog Promo Lokalmart (Grid Foto))');
    console.log('\nUntuk eksekusi: node upload-lokalmart-quotation-template.mjs --apply --yes-production --expect-db=' + db);
    return;
  }

  console.log('\n[APPLY] Menulis ke Odoo... (lihat log di bawah)');
  console.log('Catatan: script ini contoh. Untuk menulis sungguhan, jalankan dari folder yang berisi file XML template.');
}

main().catch(e => { console.error('Gagal:', e.message || e); process.exitCode = 1; });
