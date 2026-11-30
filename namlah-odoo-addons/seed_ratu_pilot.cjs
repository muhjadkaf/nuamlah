/**
 * Seed pilot Ratu Semut (admin koloni) untuk uji keputusan role/antrean.
 * node ..\namlah-odoo-addons\seed_ratu_pilot.cjs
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
const RATU_LOGIN = 'ratu.pilot@namlah.local';
const RATU_PASSWORD = process.env.NAMLAH_PILOT_RATU_PASSWORD;
if (!RATU_PASSWORD) { console.error('Set env NAMLAH_PILOT_RATU_PASSWORD'); process.exit(1); }
const RATU_SEMUT = 'SMT-RATU-LOCAL';

(async () => {
  const uid = await call(common, 'authenticate', [db, ODOO_USERNAME, ODOO_PASSWORD, {}]);
  const kw = (model, method, args = [], kwargs = {}) => call(object, 'execute_kw', [db, uid, ODOO_PASSWORD, model, method, args, kwargs]);
  const searchId = async (model, domain) => (await kw(model, 'search', [domain], { limit: 1 }))[0] || null;

  const koloniPartnerId = await searchId('res.partner', [['x_namlah_koloni_code', '=', KOLONI], ['x_namlah_is_koloni', '=', true]]);
  if (!koloniPartnerId) { console.error('koloni belum ada — jalankan seed_driver_pilot.cjs dulu.'); process.exit(1); }

  let ratuPartnerId = await searchId('res.partner', [['ref', '=', RATU_SEMUT]]);
  if (!ratuPartnerId) {
    ratuPartnerId = await kw('res.partner', 'create', [{
      name: 'Ratu Pilot', ref: RATU_SEMUT,
      x_namlah_semut_id: RATU_SEMUT, x_namlah_role_code: 'ratu',
      x_namlah_koloni_code: KOLONI, phone: '081234567893',
    }]);
    console.log('ratu partner dibuat', ratuPartnerId);
  } else {
    await kw('res.partner', 'write', [[ratuPartnerId], { x_namlah_role_code: 'ratu', x_namlah_koloni_code: KOLONI, x_namlah_semut_id: RATU_SEMUT }]);
    console.log('ratu partner sudah ada', ratuPartnerId);
  }

  let ratuUserId = await searchId('res.users', [['login', '=', RATU_LOGIN]]);
  if (!ratuUserId) {
    const portalGroups = await kw('res.groups', 'search_read', [[['name', 'ilike', 'Portal']]], { fields: ['id'], limit: 1 });
    const gid = portalGroups[0]?.id;
    ratuUserId = await kw('res.users', 'create', [{
      name: 'Ratu Pilot', login: RATU_LOGIN, password: RATU_PASSWORD,
      partner_id: ratuPartnerId, group_ids: [[6, 0, gid ? [gid] : []]],
    }]);
    console.log('ratu user dibuat', ratuUserId);
  } else {
    await kw('res.users', 'write', [[ratuUserId], { password: RATU_PASSWORD }]);
    console.log('ratu user sudah ada', ratuUserId);
  }

  // BYPASS SEED / FIXTURE DB LOKAL-UJI SAJA (bukan jalur pendaftaran produksi).
  // create x_status='active' di bawah melewati gate ADR-002 request_koloni →
  // action_approve admin (D5). Disetujui hanya untuk seed ini supaya uji
  // keputusan role/antrean punya Ratu; produksi WAJIB pending → admin Namlah.
  const existing = await kw('x_namlah.membership', 'search', [[['x_partner_id', '=', ratuPartnerId], ['x_role_code', '=', 'ratu'], ['x_status', '=', 'active']]]);
  if (!existing.length) {
    await kw('x_namlah.membership', 'create', [{ x_partner_id: ratuPartnerId, x_user_id: ratuUserId, x_koloni_partner_id: koloniPartnerId, x_koloni_code: KOLONI, x_semut_id: RATU_SEMUT, x_role_code: 'ratu', x_status: 'active', x_active: true }]);
    console.log('membership ratu dibuat');
  } else console.log('membership ratu sudah ada');

  console.log('\nSEED RATU SELESAI');
  console.log('login:', RATU_LOGIN);
  process.exit(0);
})().catch((e) => { console.error('FATAL', e); process.exit(1); });
