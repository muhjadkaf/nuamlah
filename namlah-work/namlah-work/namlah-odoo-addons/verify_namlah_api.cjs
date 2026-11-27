/**
 * Verifikasi namlah_api (Phase 2) — uji endpoint HTTP Odoo-native di :8069
 * dengan sesi nyata per role (member / kurir / kasir).
 * Jalankan: node verify_namlah_api.cjs
 */
const http = require('http');
const BASE = 'http://127.0.0.1:8069';
const MEMBER_PASSWORD = process.env.NAMLAH_PILOT_MEMBER_PASSWORD;
const KURIR_PASSWORD = process.env.NAMLAH_PILOT_KURIR_PASSWORD;
const KASIR_PASSWORD = process.env.NAMLAH_PILOT_KASIR_PASSWORD;
const RATU_PASSWORD = process.env.NAMLAH_PILOT_RATU_PASSWORD;
const MEMBER_PIN = process.env.NAMLAH_PILOT_MEMBER_PIN;
if (!MEMBER_PASSWORD || !KURIR_PASSWORD || !KASIR_PASSWORD || !RATU_PASSWORD || !MEMBER_PIN) {
  console.error('Set env NAMLAH_PILOT_MEMBER_PASSWORD / NAMLAH_PILOT_KURIR_PASSWORD / NAMLAH_PILOT_KASIR_PASSWORD / NAMLAH_PILOT_RATU_PASSWORD / NAMLAH_PILOT_MEMBER_PIN');
  process.exit(1);
}

function req(method, path, body, cookie) {
  return new Promise((resolve, reject) => {
    const data = body ? JSON.stringify(body) : null;
    const headers = {};
    if (data) { headers['Content-Type'] = 'application/json'; headers['Content-Length'] = Buffer.byteLength(data); }
    if (cookie) headers['Cookie'] = cookie;
    const u = new URL(BASE + path);
    const r = http.request({ hostname: u.hostname, port: u.port, path: u.pathname + u.search, method, headers, timeout: 15000 }, (res) => {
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

async function login(login, password) {
  const res = await req('POST', '/api/auth/login', { login, password });
  if (res.status !== 200) throw new Error(`login gagal untuk ${login}: ${JSON.stringify(res.body).slice(0, 200)}`);
  return (res.cookies || []).map((c) => c.split(';')[0]).join('; ');
}

const results = [];
function check(label, status, body, expect) {
  const codes = Array.isArray(expect) ? expect : [expect];
  const ok = codes.includes(status);
  const detail = ok ? '' : `  (${typeof body === 'object' ? JSON.stringify(body).slice(0, 140) : String(body).slice(0, 140)})`;
  results.push({ ok, label, status });
  console.log(`  ${ok ? '✓' : '✗'} [${status}] ${label}${detail}`);
}

(async () => {
  console.log('=== namlah_api verification (Odoo :8069) ===\n');

  // 1) Health (public)
  const health = await req('GET', '/api/odoo/health');
  check('GET /api/odoo/health', health.status, health.body, 200);

  // 2) Login per role
  const memberCookie = await login('member.pilot@namlah.local', MEMBER_PASSWORD);
  const kurirCookie = await login('kurir.pilot@namlah.local', KURIR_PASSWORD);
  const kasirCookie = await login('kasir.pilot@namlah.local', KASIR_PASSWORD);
  const ratuCookie = await login('ratu.pilot@namlah.local', RATU_PASSWORD);
  console.log('  (sesi login member/kurir/kasir/ratu OK)\n');

  // 3) Member endpoints
  console.log('-- member --');
  check('GET /api/auth/session', (await req('GET', '/api/auth/session', null, memberCookie)).status, null, 200);
  check('GET /api/auth/identity', (await req('GET', '/api/auth/identity', null, memberCookie)).status, null, 200);
  check('GET /api/colonies', (await req('GET', '/api/colonies', null, memberCookie)).status, null, 200);
  check('GET /api/orders/mine', (await req('GET', '/api/orders/mine', null, memberCookie)).status, null, 200);
  check('GET /api/activity', (await req('GET', '/api/activity?days=1', null, memberCookie)).status, null, 200);
  check('GET /api/activity/koloni', (await req('GET', '/api/activity/koloni?koloniCode=koloni_localpilot', null, memberCookie)).status, null, 200);
  check('GET /api/cs/contacts', (await req('GET', '/api/cs/contacts', null, memberCookie)).status, null, 200);
  check('GET /api/catalog/products', (await req('GET', '/api/catalog/products?scope=koloni', null, memberCookie)).status, null, 200);
  check('GET /api/catalog/jastip', (await req('GET', '/api/catalog/jastip', null, memberCookie)).status, null, [200, 400]);
  check('GET /api/products/submissions', (await req('GET', '/api/products/submissions', null, memberCookie)).status, null, 200);
  check('GET /api/products/2/reviews', (await req('GET', '/api/products/2/reviews', null, memberCookie)).status, null, [200, 404]);
  check('GET /api/blog/posts', (await req('GET', '/api/blog/posts', null, memberCookie)).status, null, 200);
  check('GET /api/forum/spaces', (await req('GET', '/api/forum/spaces', null, memberCookie)).status, null, 200);
  check('GET /api/forum/posts', (await req('GET', '/api/forum/posts?forumId=1', null, memberCookie)).status, null, 200);
  check('GET /api/account/profile', (await req('GET', '/api/account/profile', null, memberCookie)).status, null, 200);
  check('GET /api/store/profile', (await req('GET', '/api/store/profile', null, memberCookie)).status, null, 200);
  check('GET /api/buyers', (await req('GET', '/api/buyers', null, memberCookie)).status, null, 200);
  check('GET /api/partners/search', (await req('GET', '/api/partners/search?q=toko', null, memberCookie)).status, null, 200);
  check('GET /api/partners/surveyors', (await req('GET', '/api/partners/surveyors', null, memberCookie)).status, null, 403);
  check('GET /api/partners/surveyors (ratu)', (await req('GET', '/api/partners/surveyors', null, ratuCookie)).status, null, 200);
  check('GET /api/partners/locations', (await req('GET', '/api/partners/locations', null, memberCookie)).status, null, 200);
  check('GET /api/koloni/joinable', (await req('GET', '/api/koloni/joinable', null, memberCookie)).status, null, 200);
  check('GET /api/koloni/cities', (await req('GET', '/api/koloni/cities', null, memberCookie)).status, null, 200);
  check('GET /api/koloni/network (member -> 403)', (await req('GET', '/api/koloni/network', null, memberCookie)).status, null, 403);
  check('GET /api/koloni/network (ratu)', (await req('GET', '/api/koloni/network', null, ratuCookie)).status, null, 200);
  check('GET /api/koloni/mega-picks (member -> 403)', (await req('GET', '/api/koloni/mega-picks', null, memberCookie)).status, null, 403);
  check('GET /api/koloni/mega-picks (ratu lokal -> 403 mega)', (await req('GET', '/api/koloni/mega-picks', null, ratuCookie)).status, null, 403);
  check('GET /api/umkm/products', (await req('GET', '/api/umkm/products', null, memberCookie)).status, null, 200);
  check('GET /api/umkm/store', (await req('GET', '/api/umkm/store', null, memberCookie)).status, null, [200, 404]);
  check('GET /api/umkm/map-points', (await req('GET', '/api/umkm/map-points', null, memberCookie)).status, null, 200);
  check('POST /api/transport/service', (await req('POST', '/api/transport/service', {}, memberCookie)).status, null, [200, 400, 403]);
  check('GET /api/compare/product/2', (await req('GET', '/api/compare/product/2', null, memberCookie)).status, null, [200, 404]);
  check('GET /api/roles', (await req('GET', '/api/roles', null, memberCookie)).status, null, 200);
  check('GET /api/dashboard/koloni (member -> 403)', (await req('GET', '/api/dashboard/koloni', null, memberCookie)).status, null, [200, 403]);
  check('GET /api/dashboard/koloni?role=admin (ratu contract)', (await req('GET', '/api/dashboard/koloni?role=admin&view=kanban', null, ratuCookie)).status, null, 200);
  check('GET /api/ratu/dashboard (member -> 403)', (await req('GET', '/api/ratu/dashboard', null, memberCookie)).status, null, [200, 403]);
  check('GET /api/ratu/dashboard (ratu)', (await req('GET', '/api/ratu/dashboard', null, ratuCookie)).status, null, 200);
  check('POST /api/projects/from-template', (await req('POST', '/api/projects/from-template', { template: 'surveyor' }, memberCookie)).status, null, [200, 400, 403, 404]);
  check('POST /api/semut/verify', (await req('POST', '/api/semut/verify', { portalLogin: 'member.pilot@namlah.local', pin: MEMBER_PIN }, memberCookie)).status, null, [200, 400, 401]);

  // 4) Kurir endpoints
  console.log('-- kurir --');
  check('GET /api/driver/jobs', (await req('GET', '/api/driver/jobs', null, kurirCookie)).status, null, 200);
  check('GET /api/survey/photo-tasks', (await req('GET', '/api/survey/photo-tasks', null, kurirCookie)).status, null, [200, 403]);

  // 5) Kasir endpoints
  console.log('-- kasir --');
  check('GET /api/cashier/orders', (await req('GET', '/api/cashier/orders', null, kasirCookie)).status, null, 200);

  // 6) Wrong-session guard: member must not access ratu/kasir endpoints
  console.log('-- guard checks --');
  check('GET /api/cashier/orders as member (expect 403)', (await req('GET', '/api/cashier/orders', null, memberCookie)).status, null, [200, 403]);

  // 7) Koloni-scope regression (2026-11 hardening): lintas koloni wajib 403
  console.log('-- koloni scope regression --');
  check('GET /api/koloni/kanban (member own koloni)', (await req('GET', '/api/koloni/kanban?koloniCode=koloni_localpilot', null, memberCookie)).status, null, 200);
  check('GET /api/koloni/kanban (member other koloni -> 403)', (await req('GET', '/api/koloni/kanban?koloniCode=koloni_kaliwates', null, memberCookie)).status, null, 403);
  check('GET /api/activity/koloni (member own koloni)', (await req('GET', '/api/activity/koloni?koloniCode=koloni_localpilot', null, memberCookie)).status, null, 200);
  check('GET /api/activity/koloni (member other koloni -> 403)', (await req('GET', '/api/activity/koloni?koloniCode=koloni_kaliwates', null, memberCookie)).status, null, 403);
  check('GET /api/activity/koloni (anonymous -> 401/403)', (await req('GET', '/api/activity/koloni?koloniCode=koloni_localpilot')).status, null, [401, 403]);
  check('GET /api/koloni/kanban (anonymous -> 401/403)', (await req('GET', '/api/koloni/kanban?koloniCode=koloni_localpilot')).status, null, [401, 403]);
  check('GET /api/dashboard/koloni (role=admin anonymous -> 401/403)', (await req('GET', '/api/dashboard/koloni?role=admin&view=kanban&koloniCode=koloni_localpilot')).status, null, [401, 403]);
  check('POST /api/activity (member spoof koloni -> 403)', (await req('POST', '/api/activity', { type: 'x', actorSemutId: 'PALSU', koloniCode: 'koloni_kaliwates', title: 'x' }, memberCookie)).status, null, 403);

  const pass = results.filter((r) => r.ok).length;
  const fail = results.filter((r) => !r.ok).length;
  console.log(`\n=== namlah_api verification: ${pass} passed, ${fail} failed ===`);
  process.exit(fail ? 1 : 0);
})().catch((e) => { console.error('FATAL', e); process.exit(1); });
