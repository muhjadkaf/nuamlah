// Buat project "Namlah Institute — Rencana & Milestones" di Odoo Project (idempotent).
// Jalankan: $env:NODE_PATH = "$PWD\namlah-superapp\node_modules"; node ..\namlah-odoo-addons\seed_institute_roadmap.cjs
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

const PROJECT_NAME = 'Namlah Institute — Rencana & Milestones';

const MILESTONES = [
  { name: 'M1 — Fondasi & Cutover Pilot (arah Odoo-Only)', sequence: 10, deadline: '2026-11-30',
    reached: true,
    tasks: [
      ['Install suite namlah_* (core/security/views/project/hr/api/portal*/catalog/whatsapp) & OCA 20.0 (account_usability, account_move_line_tax_editable, account_invoice_triple_discount)', true],
      ['Fix /namlah/ratu 500 (QWeb tuple t-foreach, modul -u namlah_portal_ratu)', true],
      ['Company #1 -> Namlah Institute, currency IDR, l10n_id + l10n_id_efaktur_coretax terpasang', true],
      ['Department tree: Namlah Institute -> Koloni Pilot (id 2/3/4) & employee pilot (8 semut) tertaut', true],
      ['Seed gudang per koloni + PT LKB (TDC01/UJT01/PTLKB) & lokasi virtual + Dalam Kurir (Titipan — kontrakan)', true],
      ['Alur kurasi: submission UMKM app -> Project per koloni -> task -> Terbitkan Master (ratu)', true],
      ['WhatsApp connector (dry-run) + log + template-ready; catalog categories moderasi; jasa template 6', true],
      ['Ratu bisa kurasi via app (namlah-umkm tab Kurasi; /api/kurasi/queue|approve|reject)', true],
    ] },
  { name: 'M2 — Fresh Start: SaaS Sunset & Onboarding', sequence: 20, deadline: '2026-12-31',
    tasks: [
      ['Umumkan ke 2 member SaaS: sistem pindah ke namlah lokal; SaaS dibiarkan (read-only arsip)', false],
      ['Mahdi Alkaff: buat user (login + password/PIN), koloni penugasan, training backend Odoo & kurasi katalog', false],
      ['Onboarding semut baru via app (semut/register + semut/verify) sepenuhnya di lokal', false],
      ['Bersih data dummy/testing sisa (seed & artefak lokal)', false],
      ['Docs operasional: siapa meng-approve katalog (ratu), siapa admin institute', false],
    ] },
  { name: 'M3 — Produksi Aman (Domain + TLS + Backup)', sequence: 30, deadline: '2027-01-31',
    tasks: [
      ['Putuskan domain (mis. namlah.lokal.or.id) + reverse proxy (nginx/Caddy/CF Tunnel) + Let\'s Encrypt', false],
      ['HTTPS forced redirect; app default base URL Flutter ganti dari LAN IP ke domain', false],
      ['Backup harian pg_dump + filestore tar, restore test berkala; retensi 14/30 hari', false],
      ['Monitoring uptime + alert log Odoo; rotasi & ganti admin password (sudah admin/admin!)', false],
      ['Rate-limit login di reverse proxy (nginx limit_req / Cloudflare rule)', false],
    ] },
  { name: 'M4 — Akuntansi & Pajak (namlah_account)', sequence: 40, deadline: '2027-02-28',
    tasks: [
      ['Konsultasi pajak PT: status PKP/non-PKP, PPh Final UMKM vs PPh Badan; SAK EMKM vs lengkap', false],
      ['CoA Indonesia (template id) + aktivasi chart; jurnal bank/kas/penyesuaian; NPWP/NPPKP', false],
      ['Analytic multi-level "Koloni" (Institute -> koloni -> sub) + distribusi otomatis dari sale/POS', false],
      ['POS/kasir & checkout member -> invoice otomatis dengan analytic koloni', false],
      ['PPN input/output + e-Faktur via l10n_id_efaktur_coretax (coba ekspor percobaan)', false],
      ['Tutup buku bulanan + lock dates; laporan laba rugi per koloni (sampai OCA 20.0 siap / alternatif)', false],
    ] },
  { name: 'M5 — Jejaring & Aliansi Mega (PT LKB)', sequence: 50, deadline: '2027-03-31',
    tasks: [
      ['PT LKB: lengkapi partner (NPWP, alamat, telp) — is_company otomatis saat NPWP valid', false],
      ['Aktivasi aliansi ratu lintas koloni pilot (Toko Demo <-> Uji Coba Timur) di produksi', false],
      ['Kurasi nyata oleh ratu (via app) + WA notify semut pengusul saat terbit/ditolak', false],
      ['Dashboard ratu/admin lintas koloni (oversight tanpa approval) + evaluasi kurasi', false],
      ['Laporan stok per koloni & per rekanan kontrakan (Titipan, Dalam Kurir)', false],
    ] },
  { name: 'M6 — Multi-Level & Literasi Koloni', sequence: 60, deadline: '2027-05-31',
    tasks: [
      ['Desain koloni level 3 (anak-koloni): departemen + partner + gudang secara teratur', false],
      ['SOP koloni v1 (tugas ratu, kasir, kurir, surveyor) di blog/portal (SOP Namlah Koloni)', false],
      ['Program benefit member & loyality (via pos/membership) + WA sapaan broadcast', false],
      ['Evaluasi infrastruktur: RAM/disk, odoo versi upgrade path, windows update', false],
    ] },
  { name: 'M7 — Audit & Standar Koloni v1', sequence: 70, deadline: '2027-07-31',
    tasks: [
      ['Audit data: partner ganda, produk duplikat, semut tanpa koloni, stok titipan', false],
      ['Audit akuntansi 6 bulan pertama: kesesuaian jurnal, pajak, tutup buku', false],
      ['Standar Koloni v1 (bentuk baku department/partner/gudang/kurasi) + dokumentasi', false],
      ['OCA pull 20.0 (mis_builder saat installable; bug-fix transparan ke OCA)', false],
      ['Roadmap 2027 H2: scale koloni baru & integrasi cerdas', false],
    ] },
];

(async () => {
  const uid = await call(common, 'authenticate', ['namlah', ODOO_USERNAME, ODOO_PASSWORD, {}]);
  if (!uid) throw new Error('login gagal');
  const exec = (model, method, args, kwargs) =>
    call(object, 'execute_kw', ['namlah', uid, ODOO_PASSWORD, model, method, args, kwargs || {}]);

  // Project (idempotent)
  const foundProj = await exec('project.project', 'search_read',
    [[['name', '=', PROJECT_NAME]]], { fields: ['id'], limit: 1 });
  let projectId = foundProj.length ? foundProj[0].id : await exec('project.project', 'create', [{
    name: PROJECT_NAME,
    x_namlah_koloni_code: 'namlah_institute',
    x_namlah_plan_code: 'institute_roadmap',
    allow_milestones: true,
    privacy_visibility: 'followers',
  }]);
  console.log('project:', projectId);

  // Stages? biarkan default global. Milestones + tasks
  for (const m of MILESTONES) {
    const foundMs = await exec('project.milestone', 'search_read',
      [[['name', '=', m.name], ['project_id', '=', projectId]]], { fields: ['id'], limit: 1 });
    const msId = foundMs.length ? foundMs[0].id : await exec('project.milestone', 'create', [{
      name: m.name, sequence: m.sequence, project_id: projectId,
      deadline: m.deadline,
      is_reached: Boolean(m.reached),
    }]);
    console.log(foundMs.length ? 'SKIP milestone' : 'CREATE milestone', m.name);
    for (const [taskName, done] of m.tasks) {
      const foundTask = await exec('project.task', 'search_read',
        [[['name', '=', taskName], ['project_id', '=', projectId]]], { fields: ['id'], limit: 1 });
      if (foundTask.length) { continue; }
      const stageName = done ? 'Done' : 'In Progress';
      const stages = await exec('project.task.type', 'search_read',
        [[['name', 'ilike', done ? 'done' : 'in progress']]], { fields: ['id', 'name', 'fold'], limit: 5 });
      const stage = stages.find(s => s.name.toLowerCase().includes(done ? 'done' : 'progress'));
      await exec('project.task', 'create', [{
        name: taskName,
        project_id: projectId,
        milestone_id: msId,
        x_namlah_koloni_code: 'namlah_institute',
        x_namlah_plan_code: 'institute_roadmap',
        stage_id: stage ? stage.id : undefined,
        x_namlah_proof_status: 'none',
      }]);
    }
  }
  const counts = await exec('project.task', 'search_count', [[['project_id', '=', projectId]]]);
  const msCounts = await exec('project.milestone', 'search_count', [[['project_id', '=', projectId]]]);
  console.log(`\nROADMAP OK — project ${projectId}, milestones ${msCounts}, tasks ${counts}`);
  console.log(`Buka: ${url}/odoo/project/${projectId}`);
  process.exit(0);
})().catch((err) => {
  console.error('GAGAL:', err.message || err);
  process.exit(1);
});
