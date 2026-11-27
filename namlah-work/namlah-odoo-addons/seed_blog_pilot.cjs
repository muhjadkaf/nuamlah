/** Seed: blog untuk uji komentar artikel. */
const xmlrpc = require('xmlrpc');
const url = 'http://127.0.0.1:8069';
const db = 'namlah';
const common = xmlrpc.createClient({ url: url + '/xmlrpc/2/common' });
const object = xmlrpc.createClient({ url: url + '/xmlrpc/2/object' });
const call = (client, method, params) => new Promise((res, rej) => client.methodCall(method, params, (e, v) => (e ? rej(e) : res(v))));
const ODOO_USERNAME = process.env.ODOO_USERNAME || 'admin';
const ODOO_PASSWORD = process.env.ODOO_PASSWORD;
if (!ODOO_PASSWORD) { console.error('Set env ODOO_PASSWORD (password XML-RPC Odoo).'); process.exit(1); }
(async () => {
  const uid = await call(common, 'authenticate', [db, ODOO_USERNAME, ODOO_PASSWORD, {}]);
  const kw = (model, method, args = [], kwargs = {}) => call(object, 'execute_kw', [db, uid, ODOO_PASSWORD, model, method, args, kwargs]);
  let blogs = await kw('blog.blog', 'search_read', [[]], { fields: ['id', 'name'], limit: 1 });
  if (!blogs.length) {
    const id = await kw('blog.blog', 'create', [{ name: 'Namlah Pilot' }]);
    blogs = [{ id }];
  }
  const blogId = blogs[0].id;
  const existing = await kw('blog.post', 'search_read', [[['name', '=', 'SOP Pilot: Cara Kirim Barang']]], { fields: ['id'], limit: 1 });
  if (existing.length) { console.log('post sudah ada id', existing[0].id); process.exit(0); }
  const pid = await kw('blog.post', 'create', [{ name: 'SOP Pilot: Cara Kirim Barang', blog_id: blogId, content: '<p>Langkah kirim barang…</p>' }]);
  console.log('post id', pid);
  process.exit(0);
})().catch((e) => { console.error('ERR', e); process.exit(1); });
