// Seed pilot: gudang per koloni + gudang PT LKB + lokasi virtual per kontrakan + Dalam Kurir (idempotent).
// Tidak butuh restart server (hanya ORM CRUD). Untuk tombol "Buat Lokasi Titipan" di UI, restart Odoo.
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

const WAREHOUSES = [
  { code: 'TDC01', name: 'Gudang Toko Demo Koloni' },
  { code: 'UJT01', name: 'Gudang Koloni Uji Coba Timur' },
  { code: 'PTLKB', name: 'Gudang PT LKB' },
];

(async () => {
  const uid = await call(common, 'authenticate', ['namlah', ODOO_USERNAME, ODOO_PASSWORD, {}]);
  if (!uid) throw new Error('login gagal');
  const exec = (model, method, args, kwargs) =>
    call(object, 'execute_kw', ['namlah', uid, ODOO_PASSWORD, model, method, args, kwargs || {}]);
  const ensure = async (model, domain, vals, log) => {
    const found = await exec(model, 'search_read', [domain], { fields: ['id', 'name'], limit: 1 });
    if (found.length) { console.log('SKIP', log, '— sudah ada (id', found[0].id + ')'); return found[0].id; }
    const id = await exec(model, 'create', [vals]);
    console.log('CREATE', log, '→ id', id);
    return id;
  };

  for (const wh of WAREHOUSES) {
    await ensure('stock.warehouse', [['code', '=', wh.code]], { name: wh.name, code: wh.code, company_id: 1 }, `gudang ${wh.code}`);
  }

  // Root "Namlah Virtual"
  const rootId = await ensure('stock.location',
    [['name', '=', 'Namlah Virtual'], ['usage', '=', 'view']],
    { name: 'Namlah Virtual', usage: 'view' }, 'lokasi Namlah Virtual');

  const koloniPartners = await exec('res.partner', 'search_read',
    [[['x_namlah_is_koloni', '=', true]]], { fields: ['id', 'name', 'x_namlah_koloni_code'] });

  for (const p of koloniPartners) {
    const code = p.x_namlah_koloni_code;
    const koloniView = await ensure('stock.location',
      [['name', '=', `Virtual — ${code}`], ['usage', '=', 'view'], ['location_id', '=', rootId]],
      { name: `Virtual — ${code}`, usage: 'view', location_id: rootId }, `view Virtual — ${code}`);
    await ensure('stock.location',
      [['name', '=', `Dalam Kurir — ${code}`], ['usage', '=', 'transit']],
      { name: `Dalam Kurir — ${code}`, usage: 'transit', location_id: koloniView }, `Dalam Kurir — ${code}`);
    // Titipan per rekanan koloni (partner kind umkm di koloni ini)
    const kontrakan = await exec('res.partner', 'search_read',
      [[['x_namlah_koloni_code', '=', code], ['x_namlah_partner_kind', '=', 'umkm']]],
      { fields: ['id', 'name'] });
    for (const k of kontrakan) {
      await ensure('stock.location',
        [['name', '=', `Titipan — ${k.name}`], ['usage', '=', 'inventory'], ['location_id', '=', koloniView]],
        { name: `Titipan — ${k.name}`, usage: 'inventory', location_id: koloniView }, `Titipan — ${k.name}`);
    }
  }

  console.log('SEED KURASI WAREHOUSES OK');
  process.exit(0);
})().catch((err) => {
  console.error('SEED GAGAL:', err.message || err);
  process.exit(1);
});
