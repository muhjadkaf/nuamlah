// Seed fondasi Namlah Institute (fresh start) â€” idempotent.
// 1) Rename company #1 -> Namlah Institute + IDR
// 2) Department tree: Namlah Institute -> koloni (Pilot)
// 3) Employee per semut pilot (link ke user & partner)
// 4) Partner PT Lokal Karya Bakti (Mega, bukan company)
const xmlrpc = require('xmlrpc');
const url = process.env.ODOO_URL || 'http://localhost:8069';
const common = xmlrpc.createClient({ url: `${url}/xmlrpc/2/common` });
const object = xmlrpc.createClient({ url: `${url}/xmlrpc/2/object` });
const call = (client, method, params) =>
  new Promise((resolve, reject) =>
    client.methodCall(method, params, (err, res) => (err ? reject(err) : resolve(res))));

const ODOO_USERNAME = process.env.ODOO_USERNAME || 'admin';
const ODOO_PASSWORD = process.env.ODOO_PASSWORD;
if (!ODOO_PASSWORD) { console.error('Set env ODOO_PASSWORD (password XML-RPC Odoo).'); process.exit(1); }

(async () => {
  const uid = await call(common, 'authenticate', ['namlah', ODOO_USERNAME, ODOO_PASSWORD, {}]);
  if (!uid) throw new Error('login gagal');
  const exec = (model, method, args, kwargs) =>
    call(object, 'execute_kw', ['namlah', uid, ODOO_PASSWORD, model, method, args, kwargs || {}]);
  const findOne = async (model, domain, field) => {
    const r = await exec(model, 'search_read', [domain], { fields: ['id'], limit: 1 });
    return r.length ? r[0].id : false;
  };
  const ensure = async (model, domain, vals, label) => {
    const existing = await findOne(model, domain, 'id');
    if (existing) { console.log('SKIP', label, '(id', existing + ')'); return existing; }
    const id = await exec(model, 'create', [vals]);
    console.log('CREATE', label, 'â†’ id', id);
    return id;
  };

  // â”€â”€ 1. Company rename + IDR â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
  const IDR_ID = 12; // base.IDR (terdaftar tapi inactive)
  await exec('res.currency', 'write', [[IDR_ID], { active: true }]);
  console.log('IDR diaktifkan');
  const company = await exec('res.company', 'read', [[1], ['name', 'currency_id', 'partner_id']]);
  await exec('res.company', 'write', [[1], { name: 'Namlah Institute', currency_id: IDR_ID }]);
  if (company[0].partner_id) {
    await exec('res.partner', 'write', [[company[0].partner_id[0]], { name: 'Namlah Institute' }]);
  }
  console.log('company #1 -> Namlah Institute, IDR');

  // â”€â”€ 2. Department tree â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
  const instituteId = await ensure('hr.department',
    [['x_namlah_koloni_code', '=', 'namlah_institute']],
    { name: 'Namlah Institute', x_namlah_koloni_code: 'namlah_institute' },
    'department Namlah Institute');

  const koloniDeps = [
    { name: 'Toko Demo Koloni', code: 'koloni_localpilot' },
    { name: 'Koloni Uji Coba Timur', code: 'koloni_koloni_uji_coba_timur' },
  ];
  const depByCode = { namlah_institute: instituteId };
  for (const k of koloniDeps) {
    depByCode[k.code] = await ensure('hr.department',
      [['x_namlah_koloni_code', '=', k.code]],
      { name: k.name, x_namlah_koloni_code: k.code, parent_id: instituteId },
      `department ${k.code}`);
  }

  // â”€â”€ 3. Employee per semut pilot â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
  const users = await exec('res.users', 'search_read',
    [[['share', '=', true]]], { fields: ['id', 'name', 'partner_id', 'login'] });
  const adminUser = await exec('res.users', 'read', [[2], ['id', 'name', 'partner_id']]);
  users.push(adminUser[0]);

  const semutByPartner = {};
  const partners = await exec('res.partner', 'search_read',
    [[['x_namlah_koloni_code', '!=', false]]],
    { fields: ['id', 'name', 'x_namlah_semut_id', 'x_namlah_koloni_code', 'x_namlah_role_code', 'x_namlah_is_koloni'] });
  for (const p of partners) semutByPartner[p.id] = p;

  let created = 0, skipped = 0;
  for (const u of users) {
    if (!u.partner_id) continue;
    const p = semutByPartner[u.partner_id[0]];
    const isAdmin = u.id === 2;
    const colony = p ? p.x_namlah_koloni_code : false;
    const role = isAdmin ? 'admin' : (p ? p.x_namlah_role_code : false);
    const semutId = p && p.x_namlah_semut_id ? p.x_namlah_semut_id : (isAdmin ? 'SMT-ADMIN-LOCAL' : false);
    if (!isAdmin && !colony) continue;
    const dept = depByCode[colony] || instituteId;
    const existing = await findOne('hr.employee',
      [['x_namlah_semut_id', '=', semutId || `USER-${u.id}`]], 'id');
    if (existing) { skipped++; continue; }
    await exec('hr.employee', 'create', [{
      name: u.name,
      user_id: u.id,
      department_id: dept,
      x_namlah_semut_id: semutId || `USER-${u.id}`,
      x_namlah_koloni_code: colony || 'namlah_institute',
      x_namlah_role_code: role || 'member',
    }]);
    created++;
    console.log('CREATE employee', u.name, 'â†’ dept', colony || 'institute');
  }
  console.log(`employees: ${created} dibuat, ${skipped} sudah ada`);

  // â”€â”€ 4. PT Lokal Karya Bakti (partner khusus, bukan company) â”€â”€
  await ensure('res.partner',
    [['x_namlah_koloni_code', '=', 'mega_lokalkaryabakti']],
    {
      name: 'PT Lokal Karya Bakti',
      // is_company di Odoo 20 = computed (commercial_partner_id == self & has_vat)
      // -> otomatis True setelah NPWP diisi di form partner.
      x_namlah_partner_kind: 'mega',
      x_namlah_koloni_code: 'mega_lokalkaryabakti',
      x_namlah_is_koloni: true,
      x_namlah_semut_id: 'SMT-PTLKB-0001',
    },
    'partner PT Lokal Karya Bakti');

  console.log('\nSEED INSTITUSI OK');
  process.exit(0);
})().catch((err) => {
  console.error('SEED GAGAL:', err.message || err);
  process.exit(1);
});
