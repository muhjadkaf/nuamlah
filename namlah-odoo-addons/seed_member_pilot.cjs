/**
 * Seed pilot Member untuk uji onboarding eLearning (idempotent).
 * Rekreasi akun pilot yang dulu ada di DB lama (SMT-MEMBER-LOCAL).
 * node ..\namlah-odoo-addons\seed_member_pilot.cjs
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
const SUR_LOGIN = 'member.pilot@namlah.local';
const SUR_PASSWORD = process.env.NAMLAH_PILOT_MEMBER_PASSWORD;
if (!SUR_PASSWORD) { console.error('Set env NAMLAH_PILOT_MEMBER_PASSWORD'); process.exit(1); }
const SUR_SEMUT = 'SMT-MEMBER-LOCAL';

(async () => {
  const uid = await call(common, 'authenticate', [db, ODOO_USERNAME, ODOO_PASSWORD, {}]);
  const kw = (model, method, args = [], kwargs = {}) => call(object, 'execute_kw', [db, uid, ODOO_PASSWORD, model, method, args, kwargs]);
  const searchId = async (model, domain) => (await kw(model, 'search', [domain], { limit: 1 }))[0] || null;

  const koloniPartnerId = await searchId('res.partner', [['x_namlah_koloni_code', '=', KOLONI], ['x_namlah_is_koloni', '=', true]]);
  if (!koloniPartnerId) { console.error('koloni belum ada — jalankan seed_driver_pilot.cjs dulu.'); process.exit(1); }

  let surPartnerId = await searchId('res.partner', [['ref', '=', SUR_SEMUT]]);
  if (!surPartnerId) {
    surPartnerId = await kw('res.partner', 'create', [{
      name: 'Member Pilot', ref: SUR_SEMUT,
      x_namlah_semut_id: SUR_SEMUT, x_namlah_role_code: 'member',
      x_namlah_koloni_code: KOLONI, phone: '081234567895',
    }]);
    console.log('member partner dibuat', surPartnerId);
  } else {
    await kw('res.partner', 'write', [[surPartnerId], { x_namlah_role_code: 'member', x_namlah_koloni_code: KOLONI, x_namlah_semut_id: SUR_SEMUT }]);
    console.log('member partner sudah ada', surPartnerId);
  }

  let surUserId = await searchId('res.users', [['login', '=', SUR_LOGIN]]);
  if (!surUserId) {
    const portalGroups = await kw('res.groups', 'search_read', [[['name', 'ilike', 'Portal']]], { fields: ['id'], limit: 1 });
    const gid = portalGroups[0]?.id;
    surUserId = await kw('res.users', 'create', [{
      name: 'Member Pilot', login: SUR_LOGIN, password: SUR_PASSWORD,
      partner_id: surPartnerId, group_ids: [[6, 0, gid ? [gid] : []]],
    }]);
    console.log('member user dibuat', surUserId);
  } else {
    await kw('res.users', 'write', [[surUserId], { password: SUR_PASSWORD }]);
    console.log('member user sudah ada', surUserId);
  }

  // BYPASS SEED / FIXTURE DB LOKAL-UJI SAJA (bukan jalur pendaftaran produksi).
  // create x_status='active' di bawah melewati gate ADR-002 request_semut →
  // action_approve (fee/course/approval). Disetujui hanya untuk seed ini
  // supaya uji onboarding eLearning punya member aktif; produksi WAJIB pending → Ratu/admin.
  const existing = await kw('x_namlah.membership', 'search', [[['x_partner_id', '=', surPartnerId], ['x_role_code', '=', 'member'], ['x_status', '=', 'active']]]);
  if (!existing.length) {
    await kw('x_namlah.membership', 'create', [{ x_partner_id: surPartnerId, x_user_id: surUserId, x_koloni_partner_id: koloniPartnerId, x_koloni_code: KOLONI, x_semut_id: SUR_SEMUT, x_role_code: 'member', x_status: 'active', x_active: true }]);
    console.log('membership member dibuat');
  } else console.log('membership member sudah ada');

  console.log('\nSEED MEMBER SELESAI');
  console.log('login:', SUR_LOGIN, '| partnerId:', surPartnerId, '| userId:', surUserId);
  process.exit(0);
})().catch((e) => { console.error('FATAL', e); process.exit(1); });
