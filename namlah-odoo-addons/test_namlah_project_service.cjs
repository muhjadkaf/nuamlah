/**
 * Uji Fase 1 — Service API + hook + event milik namlah_project.
 *
 * Jalankan dari folder app dengan Odoo berjalan:
 *   $env:ODOO_PASSWORD = "<password xmlrpc>"
 *   node ..\..\namlah-odoo-addons\test_namlah_project_service.cjs
 *
 * Yang diuji:
 *   - namlah_create_mission -> event misi.dibuat dengan x_asal dari source_app
 *   - namlah_set_stage -> guard fold + event misi.selesai + context force
 *   - namlah_submit_proof -> proof submitted membuka guard
 *   - namlah_assign -> event misi.diambil sekali (idempoten)
 *   - namlah_decide_proof -> stage terminal reject
 *   - namlah_stage_for -> resolver step_code
 */
const xmlrpc = require('xmlrpc');

const url = 'http://127.0.0.1:8069';
const db = 'namlah';
const common = xmlrpc.createClient({ url: url + '/xmlrpc/2/common', cookies: true, encoding: 'utf-8' });
const object = xmlrpc.createClient({ url: url + '/xmlrpc/2/object', cookies: true, encoding: 'utf-8' });
const call = (client, method, params) =>
  new Promise((res, rej) => client.methodCall(method, params, (e, v) => (e ? rej(e) : res(v))));

const ODOO_USERNAME = process.env.ODOO_USERNAME || 'admin';
const ODOO_PASSWORD = process.env.ODOO_PASSWORD;
if (!ODOO_PASSWORD) {
  console.error('Set env ODOO_PASSWORD (password XML-RPC Odoo).');
  process.exit(1);
}

const results = [];

// Odoo XML-RPC mengembalikan recordset dari method custom (namlah_* yang
// mengembalikan self / record) sebagai array [id], sedangkan create() bawaan
// mengembalikan id scalar. Semua id dari Service API dinormalisasi di sini.
const idOf = (v) => (Array.isArray(v) ? v[0] : v);

function check(label, ok, detail = '') {
  results.push(ok);
  console.log(`  [${ok ? 'ok' : 'FAIL'}] ${label}${detail ? ' — ' + detail : ''}`);
}

(async () => {
  const uid = await call(common, 'authenticate', [db, ODOO_USERNAME, ODOO_PASSWORD, {}]);
  if (!uid) throw new Error('Autentikasi XML-RPC gagal.');
  const kw = (model, method, args = [], kwargs = {}) =>
    call(object, 'execute_kw', [db, uid, ODOO_PASSWORD, model, method, args, kwargs]);

  const taskIds = [];
  let projectId = null;
  const stageIds = [];

  try {
    console.log('=== Fase 1 Service API — namlah_project ===\n');

    projectId = await kw('project.project', 'create', [{
      name: 'Namlah Service API Test',
      x_namlah_plan_code: 'SVC.local',
      x_namlah_koloni_code: 'koloni_service_test',
    }]);

    const mkStage = (name, seq, fold, step, requiredProof = false) =>
      kw('project.task.type', 'create', [{
        name, sequence: seq, fold,
        x_namlah_sop_step_code: step,
        x_namlah_required_proof: requiredProof,
        project_ids: [(6, 0, [projectId])],
      }]);

    const openStage = await mkStage('SVC Open', 10, false, 'svc_open');
    const doneStage = await mkStage('SVC Selesai', 20, true, 'svc_done', 'foto struk');
    const rejectStage = await mkStage('SVC Ditolak', 30, true, 'svc_reject');
    stageIds.push(openStage, doneStage, rejectStage);

    // ---- resolver -------------------------------------------------------
    console.log('-- namlah_stage_for --');
    const resolved = idOf(await kw('project.task', 'namlah_stage_for', ['svc_done']));
    check('resolve step_code svc_done', resolved === doneStage, `didapat ${resolved}, diharapkan ${doneStage}`);

    // ---- create + event -------------------------------------------------
    console.log('\n-- namlah_create_mission --');
    const taskId = idOf(await kw('project.task', 'namlah_create_mission', [{
      name: 'SVC Guard Task',
      project_id: projectId,
      stage_id: openStage,
      x_namlah_koloni_code: 'koloni_service_test',
      x_namlah_plan_code: 'SVC.local.1',
      x_namlah_source_app: 'namlah_test',
      x_namlah_proof_status: 'required',
    }]));
    taskIds.push(taskId);
    check('misi dibuat lewat Service API', !!taskId, `task ${taskId}`);

    const evCreated = await kw('x_namlah.event', 'search_read', [[
      ['x_task_id', '=', taskId], ['x_type', '=', 'misi.dibuat'],
    ]], { fields: ['id', 'x_asal', 'x_kunci_idempoten'], limit: 10 });
    check('event misi.dibuat tercatat', evCreated.length === 1, `${evCreated.length} event`);
    check('x_asal memakai x_namlah_source_app',
      evCreated.length === 1 && evCreated[0].x_asal === 'namlah_test',
      evCreated.length ? `x_asal=${evCreated[0].x_asal}` : '-');
    check('kunci idempoten create_<id>',
      evCreated.length === 1 && evCreated[0].x_kunci_idempoten === `create_${taskId}`);

    // ---- guard fold -----------------------------------------------------
    console.log('\n-- guard stage lipat --');
    let blocked = false;
    let blockedMsg = '';
    try {
      await kw('project.task', 'namlah_set_stage', [[taskId], 'svc_done']);
    } catch (e) {
      blocked = true;
      blockedMsg = String(e.message || e).split('\n')[0].slice(0, 90);
    }
    check('set_stage ke fold ditolak saat proof required', blocked, blockedMsg);

    // write() menjalankan guard SETELAH super().write(); lewat XML-RPC setiap
    // panggilan adalah transaksi sendiri, jadi stage ikut berubah walau error.
    // Kembalikan ke stage awal sebelum lanjut menguji event misi.selesai.
    await kw('project.task', 'write', [[taskId], { stage_id: openStage }], {
      context: { namlah_force_fold: true },
    });

    await kw('project.task', 'namlah_submit_proof', [[taskId], 'submitted', 'proof via service']);
    const proofState = await kw('project.task', 'read', [[taskId], ['x_namlah_proof_status']]);
    check('submit_proof menulis status submitted', proofState[0].x_namlah_proof_status === 'submitted');

    await kw('project.task', 'namlah_set_stage', [[taskId], 'svc_done']);
    const afterStage = await kw('project.task', 'read', [[taskId], ['stage_id']]);
    check('set_stage berhasil setelah proof submitted', afterStage[0].stage_id[0] === doneStage);

    const evDone = await kw('x_namlah.event', 'search_count', [[
      ['x_task_id', '=', taskId], ['x_type', '=', 'misi.selesai'],
    ]]);
    check('event misi.selesai tercatat', evDone === 1, `${evDone} event`);

    // ---- assign idempoten ----------------------------------------------
    console.log('\n-- namlah_assign --');
    // Task baru otomatis punya creator sebagai assignee; kosongkan dulu agar
    // transisi "kosong -> terisi" benar-benar terjadi dan event dipublish.
    await kw('project.task', 'write', [[taskId], { user_ids: [[5, 0, 0]] }]);
    await kw('project.task', 'namlah_assign', [[taskId], [[6, 0, [uid]]]]);
    await kw('project.task', 'namlah_assign', [[taskId], [[6, 0, [uid]]]]);
    const evAssign = await kw('x_namlah.event', 'search_count', [[
      ['x_task_id', '=', taskId], ['x_type', '=', 'misi.diambil'],
    ]]);
    check('misi.diambil hanya sekali (idempoten)', evAssign === 1, `${evAssign} event`);

    // ---- force fold -----------------------------------------------------
    console.log('\n-- context force --');
    const forceTask = idOf(await kw('project.task', 'namlah_create_mission', [{
      name: 'SVC Force Task',
      project_id: projectId,
      stage_id: openStage,
      x_namlah_koloni_code: 'koloni_service_test',
      x_namlah_plan_code: 'SVC.local.2',
      x_namlah_source_app: 'namlah_test',
      x_namlah_proof_status: 'required',
    }]));
    taskIds.push(forceTask);
    let forceOk = true;
    try {
      await kw('project.task', 'namlah_set_stage', [[forceTask], 'svc_done', null, null, true]);
    } catch (e) {
      forceOk = false;
      console.log('    error force:', String(e.message || e).split('\n')[0]);
    }
    check('force=True mengizinkan fold walau proof required', forceOk);

    // ---- decide proof ---------------------------------------------------
    console.log('\n-- namlah_decide_proof --');
    const rejectTask = idOf(await kw('project.task', 'namlah_create_mission', [{
      name: 'SVC Reject Task',
      project_id: projectId,
      stage_id: openStage,
      x_namlah_koloni_code: 'koloni_service_test',
      x_namlah_plan_code: 'SVC.local.3',
      x_namlah_source_app: 'namlah_test',
    }]));
    taskIds.push(rejectTask);
    await kw('project.task', 'namlah_decide_proof', [[rejectTask], false, null, null, 'svc_reject']);
    const rejected = await kw('project.task', 'read', [
      [rejectTask], ['x_namlah_proof_status', 'x_namlah_mobile_status', 'stage_id'],
    ]);
    check('decide_proof menolak + stage reject',
      rejected[0].x_namlah_proof_status === 'rejected' &&
      rejected[0].x_namlah_mobile_status === 'done' &&
      rejected[0].stage_id[0] === rejectStage);
  } finally {
    // ---- cleanup --------------------------------------------------------
    if (taskIds.length) {
      await kw('x_namlah.event', 'unlink', [await kw('x_namlah.event', 'search', [[
        ['x_task_id', 'in', taskIds],
      ]])]);
      await kw('project.task', 'unlink', [taskIds]);
    }
    if (stageIds.length) await kw('project.task.type', 'unlink', [stageIds]);
    if (projectId) await kw('project.project', 'unlink', [projectId]);
    console.log('\ncleanup OK');
  }

  const total = results.length;
  const ok = results.filter(Boolean).length;
  console.log(`\nResult: ${ok}/${total} lulus`);
  process.exit(ok === total ? 0 : 1);
})().catch((e) => {
  console.error('FATAL', e.message || e);
  process.exit(1);
});
