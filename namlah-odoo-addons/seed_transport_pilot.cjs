/**
 * Seed pilot moda transportasi untuk uji Namlah API / portal pengemudi (idempotent).
 * Membuat 8 akun pilot (partner portal + membership active) di koloni_localpilot:
 *   ojek, becak, taxi, angkot, buskota, kereta, shuttle, antarkota
 *
 * Prasyarat: seed_driver_pilot.cjs sudah dijalankan (koloni_localpilot ada).
 *
 * Env:
 *   ODOO_PASSWORD                    (wajib) password XML-RPC Odoo, default user admin
 *   NAMLAH_PILOT_TRANSPORT_PASSWORD  (opsional) password dipakai SEMUA pilot bila tidak diset per role
 *   NAMLAH_PILOT_<ROLE>_PASSWORD     (opsional, per role, mengalahkan nilai di atas)
 *     contoh: NAMLAH_PILOT_OJEK_PASSWORD, NAMLAH_PILOT_ANTARKOTA_PASSWORD
 *
 * Contoh run (PowerShell):
 *   $env:ODOO_PASSWORD = '...'
 *   $env:NAMLAH_PILOT_TRANSPORT_PASSWORD = 'pilot1234'
 *   node namlah-odoo-addons\seed_transport_pilot.cjs
 */
const xmlrpc = require('xmlrpc');
const url = process.env.ODOO_URL || 'http://127.0.0.1:8069';
const db = process.env.ODOO_DB || 'namlah';
const common = xmlrpc.createClient({ url: url + '/xmlrpc/2/common' });
const object = xmlrpc.createClient({ url: url + '/xmlrpc/2/object' });
const call = (client, method, params) => new Promise((res, rej) => client.methodCall(method, params, (e, v) => (e ? rej(e) : res(v))));
const ODOO_USERNAME = process.env.ODOO_USERNAME || 'admin';
const ODOO_PASSWORD = process.env.ODOO_PASSWORD;
if (!ODOO_PASSWORD) { console.error('Set env ODOO_PASSWORD (password XML-RPC Odoo).'); process.exit(1); }

const KOLONI = process.env.NAMLAH_PILOT_KOLONI || 'koloni_localpilot';
const KURIR_COURSE_NAME = 'Onboarding Wajib Kurir & Angkutan';

// role-id -> (label tampilan, nama partner, prefix semut-id, login, suffix telepon)
const ROLES = [
  { role: 'ojek', label: 'Ojek', name: 'Ojek Pilot', semut: 'SMT-OJEK-LOCAL', login: 'ojek.pilot@namlah.local', phone: '081234568001' },
  { role: 'becak', label: 'Becak', name: 'Becak Pilot', semut: 'SMT-BECAK-LOCAL', login: 'becak.pilot@namlah.local', phone: '081234568002' },
  { role: 'taxi', label: 'Taxi', name: 'Taxi Pilot', semut: 'SMT-TAXI-LOCAL', login: 'taxi.pilot@namlah.local', phone: '081234568003' },
  { role: 'angkot', label: 'Angkot', name: 'Angkot Pilot', semut: 'SMT-ANGKOT-LOCAL', login: 'angkot.pilot@namlah.local', phone: '081234568004' },
  { role: 'buskota', label: 'Bus Kota', name: 'Bus Kota Pilot', semut: 'SMT-BUSKOTA-LOCAL', login: 'buskota.pilot@namlah.local', phone: '081234568005' },
  { role: 'kereta', label: 'Kereta', name: 'Kereta Pilot', semut: 'SMT-KERETA-LOCAL', login: 'kereta.pilot@namlah.local', phone: '081234568006' },
  { role: 'shuttle', label: 'Shuttle', name: 'Shuttle Pilot', semut: 'SMT-SHUTTLE-LOCAL', login: 'shuttle.pilot@namlah.local', phone: '081234568007' },
  { role: 'antarkota', label: 'Bus Antar Kota', name: 'Bus Antar Kota Pilot', semut: 'SMT-ANTARKOTA-LOCAL', login: 'antarkota.pilot@namlah.local', phone: '081234568008' },
];

const SHARED_PASSWORD = process.env.NAMLAH_PILOT_TRANSPORT_PASSWORD || '';

(async () => {
  const uid = await call(common, 'authenticate', [db, ODOO_USERNAME, ODOO_PASSWORD, {}]);
  const kw = (model, method, args = [], kwargs = {}) => call(object, 'execute_kw', [db, uid, ODOO_PASSWORD, model, method, args, kwargs]);
  const searchId = async (model, domain) => (await kw(model, 'search', [domain], { limit: 1 }))[0] || null;

  const koloniPartnerId = await searchId('res.partner', [['x_namlah_koloni_code', '=', KOLONI], ['x_namlah_is_koloni', '=', true]]);
  if (!koloniPartnerId) {
    console.error(`koloni "${KOLONI}" tidak ditemukan — jalankan seed_driver_pilot.cjs dulu.`);
    process.exit(1);
  }

  // Kursus onboarding (opsional; pilot dienroll 'joined', BUKAN ditandai lulus)
  let courseId = null;
  try {
    const courses = await kw('slide.channel', 'search', [[['name', '=', KURIR_COURSE_NAME]]], { limit: 1 });
    courseId = courses[0] || null;
    console.log('kursus onboarding:', courseId || 'tidak ada — dilewati');
  } catch (e) {
    console.log('kursus onboarding tidak bisa dicari — dilewati (', String(e).slice(0, 80), ')');
  }

  const portalGroups = await kw('res.groups', 'search_read', [[['name', 'ilike', 'Portal']]], { fields: ['id'], limit: 1 });
  const portalGid = portalGroups[0]?.id;

  const results = [];
  for (const def of ROLES) {
    const roleEnvKey = `NAMLAH_PILOT_${def.role.toUpperCase()}_PASSWORD`;
    const password = process.env[roleEnvKey] || SHARED_PASSWORD;
    if (!password) {
      console.error(`lewati ${def.role}: set ${roleEnvKey} atau NAMLAH_PILOT_TRANSPORT_PASSWORD`);
      continue;
    }

    // 1. Partner pilot
    let partnerId = await searchId('res.partner', [['ref', '=', def.semut]]);
    if (!partnerId) {
      partnerId = await kw('res.partner', 'create', [{
        name: def.name, ref: def.semut,
        x_namlah_semut_id: def.semut, x_namlah_role_code: def.role,
        x_namlah_koloni_code: KOLONI, x_namlah_partner_kind: 'semut',
        phone: def.phone,
      }]);
      console.log(`partner ${def.role} dibuat`, partnerId);
    } else {
      await kw('res.partner', 'write', [[partnerId], {
        x_namlah_role_code: def.role, x_namlah_koloni_code: KOLONI, x_namlah_semut_id: def.semut,
      }]);
      console.log(`partner ${def.role} sudah ada`, partnerId);
    }

    // 2. Portal user pilot
    let userId = await searchId('res.users', [['login', '=', def.login]]);
    if (!userId) {
      userId = await kw('res.users', 'create', [{
        name: def.name, login: def.login, password,
        partner_id: partnerId, group_ids: [[6, 0, portalGid ? [portalGid] : []]],
      }]);
      console.log(`user ${def.role} dibuat`, userId);
    } else {
      await kw('res.users', 'write', [[userId], { password }]);
      console.log(`user ${def.role} sudah ada`, userId);
    }

    // 3. Membership active — BYPASS SEED / FIXTURE DB LOKAL-UJI SAJA,
    // BUKAN jalur pendaftaran produksi. create x_status='active' di bawah
    // melewati gate ADR-002 request_semut → action_approve (fee/course/approval).
    // Disetujui hanya untuk seed pilot; produksi WAJIB pending → Ratu/admin.
    const existing = await kw('x_namlah.membership', 'search', [
      [['x_partner_id', '=', partnerId], ['x_role_code', '=', def.role], ['x_status', '=', 'active']],
    ]);
    if (!existing.length) {
      await kw('x_namlah.membership', 'create', [{
        x_partner_id: partnerId, x_user_id: userId, x_koloni_partner_id: koloniPartnerId,
        x_koloni_code: KOLONI, x_semut_id: def.semut, x_role_code: def.role,
        x_status: 'active', x_active: true,
      }]);
      console.log(`membership ${def.role} dibuat`);
    } else {
      console.log(`membership ${def.role} sudah ada`);
    }

    // 4. Enroll ke kursus onboarding (status 'joined' — BUKAN lulus)
    if (courseId) {
      try {
        const rows = await kw('slide.channel.partner', 'search', [
          [['channel_id', '=', courseId], ['partner_id', '=', partnerId]],
        ]);
        if (!rows.length) {
          await kw('slide.channel.partner', 'create', [{
            channel_id: courseId, partner_id: partnerId, member_status: 'joined',
          }]);
          console.log(`enrolled ${def.role} -> kursus onboarding (joined)`);
        } else {
          console.log(`enroll kursus ${def.role} sudah ada`);
        }
      } catch (e) {
        console.log(`enroll kursus ${def.role} gagal (non-fatal):`, String(e).slice(0, 120));
      }
    }

    results.push({ role: def.role, login: def.login, partnerId, userId });
  }

  console.log('\nSEED TRANSPORT SELESAI');
  for (const r of results) {
    console.log(`  ${r.role.padEnd(9)} login: ${r.login}  partnerId: ${r.partnerId}  userId: ${r.userId}`);
  }
  process.exit(0);
})().catch((e) => { console.error('FATAL', e); process.exit(1); });
