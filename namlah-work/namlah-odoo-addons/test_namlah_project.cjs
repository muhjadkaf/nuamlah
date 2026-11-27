/**
 * Uji namlah_project: guard stage lipat + compute needs_validation.
 * Jalankan dari namlah-superapp: node ..\namlah-odoo-addons\test_namlah_project.cjs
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

(async () => {
  const uid = await call(common, 'authenticate', [db, ODOO_USERNAME, ODOO_PASSWORD, {}]);
  console.log('uid', uid);
  const kw = (model, method, args = [], kwargs = {}) => call(object, 'execute_kw', [db, uid, ODOO_PASSWORD, model, method, args, kwargs]);

  // stage lipat yang ada di DB (sample project punya stage "Done")
  const foldStages = await kw('project.task.type', 'search_read', [[['fold', '=', true]]], { fields: ['id', 'name', 'fold'], limit: 3 });
  console.log('fold stages:', foldStages.map((s) => `${s.id}:${s.name}`).join(' | '));
  const openStage = (await kw('project.task.type', 'search_read', [[['fold', '=', false]]], { fields: ['id', 'name'], limit: 1 }))[0];
  const foldStage = foldStages[0];
  if (!openStage || !foldStage) { console.error('Butuh stage non-fold + fold (install project dulu).'); process.exit(2); }

  const projectId = await kw('project.project', 'create', [{ name: 'Namlah Guard Test', x_namlah_plan_code: 'TEST.local', x_namlah_koloni_code: 'koloni_test' }]);
  console.log('project test id', projectId);

  // task proof=required -> pindah ke stage lipat HARUS GAGAL
  const taskId = await kw('project.task', 'create', [{ name: 'Guard Test Task', project_id: projectId, stage_id: openStage.id, x_namlah_proof_status: 'required', x_namlah_mobile_status: 'submitted', x_namlah_plan_code: 'TEST.local' }]);
  console.log('task test id', taskId);
  let blocked = false;
  try {
    await kw('project.task', 'write', [[taskId], { stage_id: foldStage.id }]);
  } catch (e) {
    blocked = true;
    console.log('  guard menolak (benar):', String(e.message).split('\n')[0].slice(0, 100));
  }
  console.log('guard fold saat proof required:', blocked ? 'OK — diblokir' : 'GAGAL — tidak diblokir!');

  // setelah proof submitted, boleh masuk stage lipat
  await kw('project.task', 'write', [[taskId], { x_namlah_proof_status: 'submitted' }]);
  await kw('project.task', 'write', [[taskId], { stage_id: foldStage.id }]);
  console.log('pindah ke stage lipat setelah proof submitted: OK');

  const t = await kw('project.task', 'read', [[taskId], ['x_namlah_needs_validation', 'stage_id']]);
  console.log('x_namlah_needs_validation:', JSON.stringify(t[0]));

  // cleanup
  await kw('project.task', 'unlink', [[taskId]]);
  await kw('project.project', 'unlink', [[projectId]]);
  console.log('cleanup OK');
  process.exit(0);
})().catch((e) => { console.error('FATAL', e.message); process.exit(1); });
