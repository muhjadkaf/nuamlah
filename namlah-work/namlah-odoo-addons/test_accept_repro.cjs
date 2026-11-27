/** Repro handle untuk bug accept 500. */
const xmlrpc = require('xmlrpc');
const url = process.env.ODOO_URL || 'http://127.0.0.1:8069';
const db = process.env.ODOO_DB || 'namlah';
const KURIR_LOGIN = process.env.NAMLAH_PILOT_KURIR_LOGIN || 'kurir.pilot@namlah.local';
const KURIR_PASSWORD = process.env.NAMLAH_PILOT_KURIR_PASSWORD;
if (!KURIR_PASSWORD) { console.error('Set env NAMLAH_PILOT_KURIR_PASSWORD'); process.exit(1); }
const common = xmlrpc.createClient({ url: url + '/xmlrpc/2/common' });
const object = xmlrpc.createClient({ url: url + '/xmlrpc/2/object' });
const call = (client, method, params) => new Promise((res, rej) => client.methodCall(method, params, (e, v) => (e ? rej(e) : res(v))));

(async () => {
  const uid = await call(common, 'authenticate', [db, KURIR_LOGIN, KURIR_PASSWORD, {}]);
  console.log('kurir uid', uid);
  const kw = (model, method, args = [], kwargs = {}) => call(object, 'execute_kw', [db, uid, KURIR_PASSWORD, model, method, args, kwargs]);

  const tasks = await kw('project.task', 'search_read', [[['name', '=', 'Jemput Ibu Ratna ke Pasar Gerung']]], { fields: ['id', 'name', 'user_ids', 'stage_id', 'project_id'], limit: 1 });
  console.log('task:', JSON.stringify(tasks));
  const t = tasks[0];
  try {
    const res = await kw('project.task', 'write', [[t.id], { user_ids: [[4, uid]] }]);
    console.log('write user_ids OK', res);
  } catch (e) { console.log('write user_ids FAIL:', String(e.message).split('\n').slice(-3).join(' | ').slice(0, 300)); }
  try {
    const res = await kw('project.task', 'write', [[t.id], { x_namlah_mobile_status: 'driver_enroute' }]);
    console.log('write mobile_status OK', res);
  } catch (e) { console.log('write mobile_status FAIL:', String(e.message).split('\n').slice(-3).join(' | ').slice(0, 300)); }
  process.exit(0);
})().catch((e) => { console.error('FATAL', e); process.exit(1); });
