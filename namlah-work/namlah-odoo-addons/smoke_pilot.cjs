/**
 * Pilot smoke test — cek semua endpoint kritis berurutan.
 * Jalankan: node ..\namlah-odoo-addons\smoke_pilot.cjs
 * Note: superapp lokal HARUS berjalan di port 3000 (https tidak dibutuhkan untuk pilot lokal).
 */
const http = require('http');
const BASE = 'http://127.0.0.1:3000';
// IP unik per run supaya tidak kena rate limit 4 registrasi/jam di endpoint register.
const SMOKE_OCTET = Math.floor(1 + Math.random() * 254);

const SMOKE_PASSWORD = process.env.NAMLAH_SMOKE_PASSWORD || (() => { throw new Error('Set env NAMLAH_SMOKE_PASSWORD'); })();

function req(method, path, body = null, cookies = null) {
  return new Promise((resolve, reject) => {
    const data = body ? JSON.stringify(body) : null;
    const headers = { 'x-forwarded-for': `198.51.100.${SMOKE_OCTET}` };
    if (data) { headers['Content-Type'] = 'application/json'; headers['Content-Length'] = Buffer.byteLength(data); }
    if (cookies) headers['Cookie'] = cookies;

    const parsed = new URL(BASE + path);
    const r = http.request({
      hostname: parsed.hostname,
      port: parsed.port,
      path: parsed.pathname + parsed.search,
      method,
      headers,
      timeout: 15000,
    }, (res) => {
      let raw = '';
      res.on('data', (c) => raw += c);
      res.on('end', () => {
        let json = null;
        try { json = JSON.parse(raw); } catch (e) { json = raw; }
        resolve({ status: res.statusCode, body: json, cookies: res.headers['set-cookie'] || [] });
      });
    });
    r.on('error', reject);
    if (data) r.write(data);
    r.end();
  });
}

async function main() {
  let pass = 0, fail = 0;
  const ok = (name, condition) => {
    if (condition) { pass++; console.log('  ✓', name); }
    else { fail++; console.log('  ✗', name, '— gagal'); }
  };

  console.log('=== Pilot smoke test (Superapp -> Odoo lokal) ===\n');

  // 0) Service discovery
  const home = await req('GET', '/');
  ok('GET / 200', home.status === 200);

  const health = await req('GET', '/api/odoo/health');
  ok('GET /api/odoo/health ok', health.status === 200 && health.body?.ok);

  const audit = await req('GET', '/api/odoo/schema-audit');
  ok('GET /api/odoo/schema-audit ok', audit.status === 200 && audit.body?.ok === true);

  // 1) Register member baru
  const semutId = 'SMT-SMOKE-' + Math.random().toString(36).slice(2, 6).toUpperCase();
  const smokePhone = '0812' + String(Math.floor(10000000 + Math.random() * 89999999));
  const register = await req('POST', '/api/semut/register', {
    displayName: 'Smoke Test User',
    phone: smokePhone,
    koloniCode: 'koloni_localpilot',
    password: SMOKE_PASSWORD,
    semutId,
  });
  ok('POST /api/semut/register 200', register.status === 200 && register.body?.ok);
  const memberCookies = register.cookies?.join('; ') || '';
  console.log('  (member semutId:', semutId, ')');

  // 2) Login
  const login = await req('POST', '/api/auth/login', {
    login: register.body?.portalLogin || `${semutId.toLowerCase()}@portal.namlah.local`,
    password: SMOKE_PASSWORD,
  });
  ok('POST /api/auth/login 200', login.status === 200 && login.body?.ok);
  const authCookies = login.cookies?.join('; ') || '';

  // 3) Auth session + identity
  const session = await req('GET', '/api/auth/session', null, authCookies);
  ok('GET /api/auth/session authenticated', session.body?.authenticated === true);

  const identity = await req('GET', '/api/auth/identity', null, authCookies);
  ok('GET /api/auth/identity ok', identity.body?.ok === true);

  // 4) Koloni list
  const colonies = await req('GET', '/api/colonies?limit=5', null, authCookies);
  ok('GET /api/colonies 200', colonies.status === 200 && colonies.body?.ok);

  // 5) UMKM store location
  const storeLoc = await req('POST', '/api/umkm/store/location', { latitude: -8.17, longitude: 113.70 }, authCookies);
  ok('POST /api/umkm/store/location ok', storeLoc.body?.ok === true);

  // 6) UMKM / catalalo products
  const catalog = await req('GET', '/api/catalog/products?scope=mega', null, authCookies);
  ok('GET /api/catalog/products scope=mega', catalog.status === 200);

  // 7) Orders mine
  const orders = await req('GET', '/api/orders/mine', null, authCookies);
  ok('GET /api/orders/mine 200', orders.status === 200);

  // 8) Activity feed
  const activity = await req('GET', '/api/activity?days=1', null, authCookies);
  ok('GET /api/activity 200', activity.status === 200);

  // 9) CS contacts
  const cs = await req('GET', '/api/cs/contacts', null, authCookies);
  ok('GET /api/cs/contacts 200', cs.status === 200);

  // 10) Role pengajuan (admin)
  const roleApply = await req('POST', '/api/roles/apply', { roleCode: 'umkm' }, authCookies);
  ok('POST /api/roles/apply 201', roleApply.status === 201);

  console.log(`\n=== Hasil: ${pass} passed, ${fail} failed ===`);
  process.exit(fail ? 1 : 0);
}

main().catch((e) => { console.error('FATAL', e); process.exit(1); });
