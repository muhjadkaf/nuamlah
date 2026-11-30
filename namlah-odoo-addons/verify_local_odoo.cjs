/**
 * Verifikasi Odoo lokal (namlah @ 127.0.0.1:8069) terhubung & skema namlah_core siap.
 * Jalankan dari folder namlah-superapp (butuh dependency xmlrpc):
 *   node ..\namlah-odoo-addons\verify_local_odoo.mjs
 *
 * Override via env: ODOO_URL / ODOO_DB / ODOO_USERNAME / ODOO_PASSWORD
 */
const xmlrpc = require('xmlrpc');
const url = (process.env.ODOO_URL || 'http://127.0.0.1:8069').replace(/\/+$/, '');
const db = process.env.ODOO_DB || 'namlah';

const isHttps = url.startsWith('https:');
const mk = (path) => (isHttps ? xmlrpc.createSecureClient : xmlrpc.createClient)({ url: url + path, cookies: true, encoding: 'utf-8' });
const common = mk('/xmlrpc/2/common');
const object = mk('/xmlrpc/2/object');
const call = (client, method, params) => new Promise((res, rej) => client.methodCall(method, params, (e, v) => (e ? rej(e) : res(v))));

const REQUIRED = [
  ['res.partner', ['x_namlah_latitude', 'x_namlah_longitude', 'x_namlah_lokasi_gps', 'x_namlah_partner_kind', 'x_namlah_semut_id', 'x_namlah_role_code', 'x_namlah_koloni_code', 'x_lokal_wilayah_code', 'x_namlah_location_source', 'x_namlah_location_updated_at', 'x_namlah_is_koloni', 'x_namlah_open_hours', 'x_namlah_store_description', 'x_namlah_nama_sapaan', 'x_namlah_transport_route', 'x_namlah_transport_active']],
  ['res.users', ['x_namlah_semut_id', 'x_namlah_active_koloni_code', 'x_namlah_koloni_ids', 'x_namlah_pin_hash', 'x_namlah_is_assignable']],
  ['project.project', ['x_namlah_koloni_code', 'x_lokal_wilayah_code', 'x_namlah_source_app', 'x_namlah_template_code', 'x_namlah_plan_code']],
  ['project.task', ['x_namlah_koloni_code', 'x_lokal_wilayah_code', 'x_namlah_source_app', 'x_namlah_template_code', 'x_namlah_plan_code', 'x_namlah_semut_id', 'x_namlah_role_code', 'x_namlah_actor_partner_id', 'x_namlah_actor_user_id', 'x_namlah_mobile_status', 'x_namlah_proof_status', 'x_namlah_sale_order_id', 'x_namlah_product_id', 'x_namlah_photo_kind', 'x_namlah_surveyor_partner_id', 'x_namlah_surveyor_semut_id', 'x_namlah_store_partner_id', 'x_namlah_product_name', 'x_namlah_barcode', 'x_namlah_category', 'x_namlah_price', 'x_namlah_uom', 'x_namlah_photo_notes', 'x_namlah_job_kind', 'x_namlah_fare', 'x_namlah_pickup', 'x_namlah_dropoff', 'x_namlah_passenger', 'x_namlah_assignee_ids']],
  ['project.task.type', ['x_namlah_sop_article_id', 'x_namlah_sop_step_code', 'x_namlah_required_proof', 'x_namlah_checklist_json', 'x_namlah_mobile_hint']],
  ['project.milestone', ['x_namlah_koloni_code', 'x_lokal_wilayah_code', 'x_namlah_source_app', 'x_namlah_template_code', 'x_namlah_plan_code']],
  ['sale.order', ['x_namlah_koloni_code', 'x_lokal_wilayah_code', 'x_namlah_source_app', 'x_namlah_template_code', 'x_namlah_plan_code', 'x_namlah_semut_id', 'x_namlah_role_code', 'x_namlah_actor_partner_id', 'x_namlah_mobile_status', 'x_namlah_proof_status', 'x_namlah_project_id', 'x_namlah_task_id', 'x_namlah_outlet_code', 'x_namlah_cashier_partner_id']],
  ['account.move', ['x_namlah_koloni_code', 'x_lokal_wilayah_code', 'x_namlah_source_app', 'x_namlah_template_code', 'x_namlah_plan_code']],
  ['account.move.line', ['x_namlah_koloni_code', 'x_lokal_wilayah_code', 'x_namlah_source_app', 'x_namlah_template_code', 'x_namlah_plan_code']],
  ['x_namlah.membership', ['x_name', 'x_partner_id', 'x_user_id', 'x_koloni_partner_id', 'x_koloni_code', 'x_semut_id', 'x_role_code', 'x_status', 'x_joined_at', 'x_left_at', 'x_active']],
  ['x_namlah.product.submission', ['x_name', 'x_barcode', 'x_sku', 'x_category', 'x_price', 'x_uom', 'x_notes', 'x_image_1920', 'x_product_id', 'x_store_partner_id', 'x_koloni_code', 'x_kind', 'x_status', 'x_rejection_reason', 'x_submitted_by_partner_id', 'x_reviewed_by_partner_id', 'x_sell_on_lokalmart']],
  ['x_namlah.product.image', ['x_name', 'x_product_id', 'x_submission_id', 'x_task_id', 'x_image_1920', 'x_koloni_code', 'x_source', 'x_uploaded_by_partner_id', 'x_status', 'x_rejection_reason', 'x_approved_by_partner_id', 'x_sequence', 'x_is_main']],
  ['x_namlah.product.review', ['x_name', 'x_product_id', 'x_submission_id', 'x_order_id', 'x_partner_id', 'x_semut_id', 'x_koloni_code', 'x_rating', 'x_comment', 'x_status', 'x_rejection_reason', 'x_reviewed_by_partner_id']],
  ['x_namlah.product.review.image', ['x_name', 'x_review_id', 'x_image_1920', 'x_koloni_code']],
  ['x_namlah.chat.message', ['x_name', 'x_from_partner_id', 'x_to_partner_id', 'x_from_semut_id', 'x_to_semut_id', 'x_body', 'x_koloni_code']],
  ['x_namlah.koloni.link', ['x_name', 'x_from_koloni_code', 'x_from_koloni_partner_id', 'x_from_partner_id', 'x_from_semut_id', 'x_to_koloni_code', 'x_to_koloni_partner_id', 'x_to_partner_id', 'x_message', 'x_status', 'x_rejection_reason', 'x_reviewed_by_partner_id']],
  ['x_namlah.article.comment', ['x_name', 'x_post_id', 'x_from_partner_id', 'x_from_semut_id', 'x_body', 'x_koloni_code']],
  ['x_namlah.mega.catalog.pick', ['x_name', 'x_product_id', 'x_source_koloni_code', 'x_source_submission_id', 'x_active', 'x_picked_by_partner_id']],
];

(async () => {
  const version = await call(common, 'version', []);
  console.log('server_version:', version.server_version);

  // ODOO_PASSWORD wajib dari env — tidak ada fallback credential
  if (!process.env.ODOO_PASSWORD) { console.error('AUTH GAGAL — set env ODOO_PASSWORD (password XML-RPC Odoo).'); process.exit(2); }
  const uid = await call(common, 'authenticate', [db, process.env.ODOO_USERNAME || 'admin', process.env.ODOO_PASSWORD, {}]);
  if (!uid) { console.error('AUTH GAGAL — kredensial Odoo ditolak.'); process.exit(2); }
  console.log('auth ok uid=', uid);

  const kw = (model, method, args = [], kwargs = {}) => call(object, 'execute_kw', [db, uid, process.env.ODOO_PASSWORD, model, method, args, kwargs]);

  const mod = await kw('ir.module.module', 'search_read', [[['name', '=', 'namlah_core']]], { fields: ['state', 'latest_version'] });
  console.log('namlah_core:', JSON.stringify(mod));

  let missingTotal = 0;
  for (const [model, fields] of REQUIRED) {
    let got = {};
    try { got = await kw(model, 'fields_get', [], { attributes: ['type'] }); } catch (e) { console.error('MODEL ERROR', model, e.message); missingTotal += fields.length; continue; }
    const missing = fields.filter((f) => !got[f]);
    if (missing.length) { missingTotal += missing.length; console.log('  MISSING', model, '→', missing.join(', ')); }
    else console.log('  OK     ', model, `(${fields.length} fields)`);
  }

  const mods = await kw('ir.module.module', 'search_read', [[['name', 'in', ['namlah_core', 'namlah_security', 'namlah_views', 'namlah_hr']]]], { fields: ['name', 'state', 'latest_version'] });
  for (const m of mods) console.log('  module', m.name, '→', m.state, m.latest_version);

  const groups = await kw('res.groups', 'search_read', [[['privilege_id.name', '=', 'Namlah Koloni']]], { fields: ['name'] });
  console.log('  grup Namlah:', groups.map((g) => g.name).join(', '));

  const accesses = await kw('ir.access', 'search_read', [[['name', 'ilike', 'portal %']]], { fields: ['name'] });
  const accessesRatu = await kw('ir.access', 'search_read', [[['name', 'ilike', 'ratu %']]], { fields: ['name'] });
  const accessesAdmin = await kw('ir.access', 'search_read', [[['name', 'ilike', 'admin %']]], { fields: ['name'] });
  console.log('  ir.access portal/ratu/admin:', accesses.length, '/', accessesRatu.length, '/', accessesAdmin.length);

  const viewXmlIds = ['view_partner_form_namlah', 'view_users_form_namlah', 'edit_project_namlah', 'view_task_form2_namlah', 'view_task_card_namlah', 'project_task_view_tree_main_base_namlah', 'task_type_edit_namlah', 'project_milestone_view_form_namlah', 'view_order_form_namlah', 'view_move_form_namlah'];
  const viewXmlIdsHr = ['view_department_form_namlah', 'view_department_tree_namlah', 'view_employee_form_namlah', 'hr_employee_list_view_namlah'];
  const viewData = await kw('ir.model.data', 'search_read', [[['model', '=', 'ir.ui.view'], ['module', 'in', ['namlah_views', 'namlah_hr']]]], { fields: ['module', 'name'] });
  const foundViews = new Set(viewData.map((v) => v.module + '.' + v.name));
  const missingViews = [...viewXmlIds.map((id) => 'namlah_views.' + id), ...viewXmlIdsHr.map((id) => 'namlah_hr.' + id)].filter((id) => !foundViews.has(id));
  console.log('  namlah views ditemukan:', foundViews.size - 0, '/', [...viewXmlIds, ...viewXmlIdsHr].length, missingViews.length ? 'HILANG: ' + missingViews.join(',') : '');

  // tulis & hapus membership uji — BYPASS SEED / FIXTURE DB LOKAL-UJI SAJA,
  // BUKAN jalur pendaftaran produksi. x_status='active' dipakai hanya untuk
  // menguji skema (fields_get/create/read/unlink) dan langsung dihapus kembali.
  // Produksi WAJIB lewat request_semut → action_approve (fee/course/approval).
  const testId = await kw('x_namlah.membership', 'create', [{ x_semut_id: 'SMT-TEST-LOCAL', x_koloni_code: 'koloni_test', x_role_code: 'member', x_status: 'active', x_active: true }]);
  const testRec = await kw('x_namlah.membership', 'read', [[testId], ['x_name', 'x_semut_id', 'x_status']]);
  console.log('create membership test:', JSON.stringify(testRec));
  await kw('x_namlah.membership', 'unlink', [[testId]]);
  console.log('membership test dihapus kembali: OK');

  console.log(missingTotal === 0 ? '\nSEMUA FIELD NAMLAH OK ✓' : `\n${missingTotal} field masih hilang`);
  process.exit(missingTotal === 0 ? 0 : 3);
})().catch((e) => { console.error('FATAL', e.message); process.exit(1); });
