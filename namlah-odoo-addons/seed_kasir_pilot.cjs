/**
 * Seed pilot kasir untuk uji /api/cashier/orders (idempotent).
 * node ..\namlah-odoo-addons\seed_kasir_pilot.cjs
 */
const xmlrpc = require('xmlrpc');
const url = 'http://127.0.0.1:8069';
const db = 'namlah';
const common = xmlrpc.createClient({ url: url + '/xmlrpc/2/common' });
const object = xmlrpc.createClient({ url: url + '/xmlrpc/2/object' });
const call = (client, method, params) => new Promise((res, rej) => client.methodCall(method, params, (e, v) => (e ? rej(e) : res(v))));
const ODOO_USERNAME = process.env.ODOO_USERNAME || 'admin';
const ODOO_PASSWORD = process.env.ODOO_PASSWORD;
if (!ODOO_PASSWORD) { console.error('Set env ODOO_PASSWORD (password XML-RPC Odoo).'); process.exit(1); }

const KOLONI = 'koloni_localpilot';
const KASIR_LOGIN = 'kasir.pilot@namlah.local';
const KASIR_PASSWORD = process.env.NAMLAH_PILOT_KASIR_PASSWORD;
if (!KASIR_PASSWORD) { console.error('Set env NAMLAH_PILOT_KASIR_PASSWORD'); process.exit(1); }
const KASIR_SEMUT = 'SMT-KASIR-LOCAL';

(async () => {
  const uid = await call(common, 'authenticate', [db, ODOO_USERNAME, ODOO_PASSWORD, {}]);
  const kw = (model, method, args = [], kwargs = {}) => call(object, 'execute_kw', [db, uid, ODOO_PASSWORD, model, method, args, kwargs]);
  const searchId = async (model, domain) => (await kw(model, 'search', [domain], { limit: 1 }))[0] || null;

  const koloniPartnerId = await searchId('res.partner', [['x_namlah_koloni_code', '=', KOLONI], ['x_namlah_is_koloni', '=', true]]);
  if (!koloniPartnerId) { console.error('koloni_localpilot tidak ditemukan — jalankan seed_driver_pilot.cjs dulu.'); process.exit(1); }

  let kasirPartnerId = await searchId('res.partner', [['ref', '=', KASIR_SEMUT]]);
  if (!kasirPartnerId) {
    kasirPartnerId = await kw('res.partner', 'create', [{
      name: 'Kasir Pilot', ref: KASIR_SEMUT,
      x_namlah_semut_id: KASIR_SEMUT, x_namlah_role_code: 'kasir',
      x_namlah_koloni_code: KOLONI, phone: '081234567892',
    }]);
    console.log('kasir partner dibuat', kasirPartnerId);
  } else {
    await kw('res.partner', 'write', [[kasirPartnerId], { x_namlah_role_code: 'kasir', x_namlah_koloni_code: KOLONI, x_namlah_semut_id: KASIR_SEMUT }]);
    console.log('kasir partner sudah ada', kasirPartnerId);
  }

  let kasirUserId = await searchId('res.users', [['login', '=', KASIR_LOGIN]]);
  if (!kasirUserId) {
    const portalGroups = await kw('res.groups', 'search_read', [[['name', 'ilike', 'Portal']]], { fields: ['id'], limit: 1 });
    const gid = portalGroups[0]?.id;
    kasirUserId = await kw('res.users', 'create', [{
      name: 'Kasir Pilot', login: KASIR_LOGIN, password: KASIR_PASSWORD,
      partner_id: kasirPartnerId, group_ids: [[6, 0, gid ? [gid] : []]],
    }]);
    console.log('kasir user dibuat', kasirUserId);
  } else {
    await kw('res.users', 'write', [[kasirUserId], { password: KASIR_PASSWORD }]);
    console.log('kasir user sudah ada', kasirUserId);
  }

  // BYPASS SEED / FIXTURE DB LOKAL-UJI SAJA (bukan jalur pendaftaran produksi).
  // create x_status='active' di bawah melewati gate ADR-002 request_semut →
  // action_approve (fee/course/approval). Disetujui hanya untuk seed ini
  // supaya uji /api/cashier/orders punya role aktif; produksi WAJIB pending → Ratu/admin.
  const existing = await kw('x_namlah.membership', 'search', [[['x_partner_id', '=', kasirPartnerId], ['x_role_code', '=', 'kasir'], ['x_status', '=', 'active']]]);
  if (!existing.length) {
    await kw('x_namlah.membership', 'create', [{ x_partner_id: kasirPartnerId, x_user_id: kasirUserId, x_koloni_partner_id: koloniPartnerId, x_koloni_code: KOLONI, x_semut_id: KASIR_SEMUT, x_role_code: 'kasir', x_status: 'active', x_active: true }]);
    console.log('membership kasir dibuat');
  } else console.log('membership kasir sudah ada');

  // produk demo untuk baris transaksi
  let prodId = await searchId('product.product', [['default_code', '=', 'PILOT-PROD-001']]);
  if (!prodId) {
    prodId = await kw('product.product', 'create', [{
      name: 'Keripik Singkong Pilot', default_code: 'PILOT-PROD-001',
      type: 'consu', sale_ok: true, list_price: 15000,
    }]);
    console.log('produk pilot dibuat', prodId);
  } else console.log('produk pilot sudah ada', prodId);

  console.log('\nSEED KASIR SELESAI');
  console.log('login:', KASIR_LOGIN, '| product id:', prodId);
  process.exit(0);
})().catch((e) => { console.error('FATAL', e); process.exit(1); });
