/**
 * Verifikasi Namlah Portal (Phase 3) — login sebagai portal user lalu
 * GET /namlah dan cek isi halaman. Jalankan: node verify_namlah_portal.cjs
 */
const http = require('http');
const BASE = 'http://127.0.0.1:8069';
const DB = 'namlah';
const RATU_PASSWORD = process.env.NAMLAH_PILOT_RATU_PASSWORD;
const KURIR_PASSWORD = process.env.NAMLAH_PILOT_KURIR_PASSWORD;
const KASIR_PASSWORD = process.env.NAMLAH_PILOT_KASIR_PASSWORD;
if (!RATU_PASSWORD || !KURIR_PASSWORD || !KASIR_PASSWORD) {
  console.error('Set env NAMLAH_PILOT_RATU_PASSWORD / NAMLAH_PILOT_KURIR_PASSWORD / NAMLAH_PILOT_KASIR_PASSWORD');
  process.exit(1);
}

function jsonRpc(path, params) {
  const body = JSON.stringify({ jsonrpc: '2.0', id: 1, method: 'call', params });
  return new Promise((resolve, reject) => {
    const req = http.request(BASE + path, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'Content-Length': Buffer.byteLength(body) },
      timeout: 15000,
    }, (res) => {
      let raw = '';
      res.on('data', (c) => raw += c);
      res.on('end', () => {
        const setCookie = res.headers['set-cookie'] || [];
        let json = null;
        try { json = JSON.parse(raw); } catch (e) { json = { __raw: raw }; }
        resolve({ status: res.statusCode, json, cookies: setCookie });
      });
    });
    req.on('error', reject);
    req.write(body);
    req.end();
  });
}

function getPage(path, cookie) {
  return new Promise((resolve, reject) => {
    const req = http.request(BASE + path, {
      method: 'GET',
      headers: cookie ? { Cookie: cookie } : {},
      timeout: 15000,
    }, (res) => {
      let raw = '';
      res.on('data', (c) => raw += c);
      res.on('end', () => resolve({ status: res.statusCode, body: raw }));
    });
    req.on('error', reject);
    req.end();
  });
}

async function loginAndCheck(label, login, password, expectRoleCard) {
  console.log(`\n=== ${label} (${login}) ===`);
  const auth = await jsonRpc('/web/session/authenticate', { db: DB, login, password });
  const uid = auth.json?.result?.uid;
  if (!uid) {
    console.log('  ✗ login gagal:', JSON.stringify(auth.json).slice(0, 200));
    return 1;
  }
  console.log('  ✓ login uid =', uid);
  const cookie = (auth.cookies || []).map((c) => c.split(';')[0]).join('; ');

  for (const path of ['/namlah', '/namlah/aktivitas', '/namlah/segera-hadir?fitur=Driver%20Job']) {
    const page = await getPage(path, cookie);
    const ok = page.status === 200;
    const hasHero = page.body.includes('namlah-hero');
    const hasGrid = page.body.includes('namlah-card');
    const hasBrand = page.body.includes('Namlah');
    console.log(`  ${ok && hasBrand ? '✓' : '✗'} GET ${path} -> ${page.status}` +
      (path === '/namlah' ? ` (hero=${hasHero}, menu=${hasGrid})` : ''));
    if (!ok || !hasBrand) return 1;
  }

  const home = await getPage('/namlah', cookie);
  const checks = [
    ['chip semut / koloni', /koloni/i.test(home.body)],
    ['kolom Menu Namlah', home.body.includes('Menu Namlah')],
    ['feed Aktivitas Koloni', home.body.includes('Aktivitas Koloni')],
    ['kartu Toko/Driver sesuai role', expectRoleCard ? home.body.includes(expectRoleCard) : true],
  ];
  let fail = 0;
  for (const [name, passed] of checks) {
    console.log(`  ${passed ? '✓' : '✗'} ${name}`);
    if (!passed) fail += 1;
  }
  return fail;
}

(async () => {
  let fails = 0;
  fails += await loginAndCheck('Ratu pilot', 'ratu.pilot@namlah.local', RATU_PASSWORD, 'Ratu');
  fails += await loginAndCheck('Kurir pilot', 'kurir.pilot@namlah.local', KURIR_PASSWORD, 'Driver');
  fails += await loginAndCheck('Kasir pilot', 'kasir.pilot@namlah.local', KASIR_PASSWORD, 'Kasir');
  console.log(fails === 0 ? '\n=== Portal verification: PASS ===' : `\n=== Portal verification: ${fails} kegagalan ===`);
  process.exit(fails ? 1 : 0);
})().catch((e) => { console.error('FATAL', e); process.exit(1); });
