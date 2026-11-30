/**
 * Seed pilot kurir untuk uji Namlah API lokal (idempotent).
 * Jalankan dari namlah-superapp: node ..\namlah-odoo-addons\seed_driver_pilot.cjs
 */
const xmlrpc = require('xmlrpc');
const url = 'http://127.0.0.1:8069';
const db = 'namlah';
const common = xmlrpc.createClient({ url: url + '/xmlrpc/2/common', cookies: true, encoding: 'utf-8' });
const object = xmlrpc.createClient({ url: url + '/xmlrpc/2/object', cookies: true, encoding: 'utf-8' });
const call = (client, method, params) => new Promise((res, rej) => client.methodCall(method, params, (e, v) => (e ? rej(e) : res(v))));
const ODOO_USERNAME = process.env.ODOO_USERNAME || 'admin';
const ODOO_PASSWORD = process.env.ODOO_PASSWORD;
if (!ODOO_PASSWORD) { console.error('Set env ODOO_PASSWORD (password XML-RPC Odoo).'); process.exit(1); }

const KOLONI = 'koloni_localpilot';
const KOLONI_NAME = 'Koloni Local Pilot';
const KURIR_LOGIN = 'kurir.pilot@namlah.local';
const KURIR_PASSWORD = process.env.NAMLAH_PILOT_KURIR_PASSWORD;
if (!KURIR_PASSWORD) { console.error('Set env NAMLAH_PILOT_KURIR_PASSWORD'); process.exit(1); }
const KURIR_SEMUT = 'SMT-KURIR-LOCAL';

(async () => {
  const uid = await call(common, 'authenticate', [db, ODOO_USERNAME, ODOO_PASSWORD, {}]);
  const kw = (model, method, args = [], kwargs = {}) => call(object, 'execute_kw', [db, uid, ODOO_PASSWORD, model, method, args, kwargs]);
  const id1 = async (model, domain) => (await kw(model, 'search', [domain], { limit: 1 }))[0] || null;

  // ── 1. Koloni partner ──────────────────────────────────────────────
  let koloniPartnerId = await id1('res.partner', [['x_namlah_koloni_code', '=', KOLONI], ['x_namlah_is_koloni', '=', true]]);
  if (!koloniPartnerId) {
    koloniPartnerId = await kw('res.partner', 'create', [{
      name: KOLONI_NAME, x_namlah_is_koloni: true, x_namlah_koloni_code: KOLONI,
      ref: 'KOLONI-LOCALPILOT', x_namlah_partner_kind: 'koloni',
    }]);
    console.log('koloni partner dibuat', koloniPartnerId);
  } else console.log('koloni partner sudah ada', koloniPartnerId);

  // ── 2. Partner kurir ───────────────────────────────────────────────
  let kurirPartnerId = await id1('res.partner', [['ref', '=', KURIR_SEMUT]]);
  if (!kurirPartnerId) {
    kurirPartnerId = await kw('res.partner', 'create', [{
      name: 'Kurir Pilot', ref: KURIR_SEMUT,
      x_namlah_semut_id: KURIR_SEMUT, x_namlah_role_code: 'kurir',
      x_namlah_koloni_code: KOLONI, phone: '081234567891',
    }]);
    console.log('kurir partner dibuat', kurirPartnerId);
  } else {
    await kw('res.partner', 'write', [[kurirPartnerId], { x_namlah_role_code: 'kurir', x_namlah_koloni_code: KOLONI, x_namlah_semut_id: KURIR_SEMUT }]);
    console.log('kurir partner sudah ada', kurirPartnerId);
  }

  // ── 3. Portal user kurir (group portal) ────────────────────────────
  let kurirUserId = await id1('res.users', [['login', '=', KURIR_LOGIN]]);
  if (!kurirUserId) {
    const portalGroups = await kw('res.groups', 'search_read', [[['name', 'ilike', 'Portal']]], { fields: ['id'], limit: 1 });
    const gid = portalGroups[0]?.id;
    kurirUserId = await kw('res.users', 'create', [{
      name: 'Kurir Pilot', login: KURIR_LOGIN, password: KURIR_PASSWORD,
      partner_id: kurirPartnerId, group_ids: [[6, 0, gid ? [gid] : []]],
    }]);
    console.log('kurir user dibuat', kurirUserId);
  } else {
    await kw('res.users', 'write', [[kurirUserId], { password: KURIR_PASSWORD }]);
    console.log('kurir user sudah ada', kurirUserId);
  }

  // ── 4. Project driver_jobs + 3 stage ───────────────────────────────
  let projectId = await id1('project.project', [['x_namlah_template_code', '=', 'driver_jobs'], ['x_namlah_koloni_code', '=', KOLONI]]);
  if (!projectId) {
    projectId = await kw('project.project', 'create', [{
      name: 'Ojek & Kurir Koloni LocalPilot',
      x_namlah_koloni_code: KOLONI, x_namlah_template_code: 'driver_jobs',
      x_namlah_plan_code: 'driver_jobs.' + KOLONI,
    }]);
    console.log('project dibuat', projectId);
  } else console.log('project sudah ada', projectId);

  const stageDefs = [
    { name: 'Menunggu', sequence: 10, step: 'driver_waiting', fold: false },
    { name: 'Diantar', sequence: 20, step: 'driver_enroute', fold: false },
    { name: 'Sampai', sequence: 30, step: 'driver_done', fold: true },
  ];
  for (const def of stageDefs) {
    const rows = await kw('project.task.type', 'search_read', [[['name', '=', def.name], ['project_ids', 'in', [projectId]]]], { fields: ['id'], limit: 1 });
    if (rows.length) { console.log('stage sudah ada', def.name); continue; }
    await kw('project.task.type', 'create', [{
      name: def.name, sequence: def.sequence, fold: def.fold,
      project_ids: [[6, 0, [projectId]]],
      x_namlah_sop_step_code: def.step, x_namlah_mobile_hint: def.step === 'driver_done' ? 'Selesai.' : 'Terima order yang masuk.',
    }]);
    console.log('stage dibuat', def.name);
  }
  const stages = await kw('project.task.type', 'search_read', [[['project_ids', 'in', [projectId]]]], { fields: ['id', 'name', 'x_namlah_sop_step_code'] });
  const stageId = Object.fromEntries(stages.map((s) => [s.x_namlah_sop_step_code, s.id]));
  console.log('stage map:', JSON.stringify(stageId));

  // ── 5. Membership kurir ────────────────────────────────────────────
  // BYPASS SEED / FIXTURE DB LOKAL-UJI SAJA (bukan jalur pendaftaran produksi).
  // create x_status='active' di bawah melewati gate ADR-002 request_semut →
  // action_approve (fee/course/approval). Disetujui hanya untuk seed ini
  // supaya task pilot bisa dijalankan; produksi WAJIB pending → Ratu/admin.
  const existing = await kw('x_namlah.membership', 'search', [[['x_partner_id', '=', kurirPartnerId], ['x_role_code', '=', 'kurir'], ['x_status', '=', 'active']]]);
  if (!existing.length) {
    await kw('x_namlah.membership', 'create', [{ x_partner_id: kurirPartnerId, x_user_id: kurirUserId, x_koloni_partner_id: koloniPartnerId, x_koloni_code: KOLONI, x_semut_id: KURIR_SEMUT, x_role_code: 'kurir', x_status: 'active', x_active: true }]);
    console.log('membership dibuat');
  } else console.log('membership sudah ada');

  // ── 5b. Pastikan sample tasks tidak auto-assign ke manager (untuk demo antrean) ──
  const allPilotTasks = await kw('project.task', 'search', [[['project_id', '=', projectId], ['x_namlah_template_code', '=', 'driver_jobs']]]);
  if (allPilotTasks.length) {
    await kw('project.task', 'write', [allPilotTasks, { user_ids: [[5]] }]);
    console.log('task assignee dikosongkan:', allPilotTasks.length);
  }

  // ── 6. Sample tugas ────────────────────────────────────────────────
  const taskDefs = [
    { name: 'Jemput Ibu Ratna ke Pasar Gerung', kind: 'ojek_lokal', fare: 15000, pickup: 'Jl. Mawar 12', dropoff: 'Pasar Gerung', passenger: 'Ibu Ratna' },
    { name: 'Antar paket belanja ke Toko Sigit', kind: 'kurir', fare: 10000, pickup: 'Toko Berkah', dropoff: 'Toko Sigit', passenger: 'Toko Sigit' },
  ];
  for (const def of taskDefs) {
    const found = await kw('project.task', 'search', [[['project_id', '=', projectId], ['name', '=', def.name]]]);
    if (found.length) { console.log('task sudah ada:', def.name); continue; }
    await kw('project.task', 'create', [{
      name: def.name, project_id: projectId, stage_id: stageId.driver_waiting,
      user_ids: [[6, 0, []]],
      x_namlah_koloni_code: KOLONI, x_namlah_template_code: 'driver_jobs',
      x_namlah_plan_code: 'driver_jobs.' + KOLONI, x_namlah_job_kind: def.kind,
      x_namlah_fare: def.fare, x_namlah_pickup: def.pickup, x_namlah_dropoff: def.dropoff,
      x_namlah_passenger: def.passenger, x_namlah_mobile_status: 'submitted', x_namlah_proof_status: 'required',
    }]);
    console.log('task dibuat:', def.name);
  }

  console.log('\nSEED SELESAI');
  console.log('login:', KURIR_LOGIN);
  process.exit(0);
})().catch((e) => { console.error('FATAL', e); process.exit(1); });
