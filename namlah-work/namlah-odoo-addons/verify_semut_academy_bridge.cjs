/**
 * Verifikasi HTTP untuk Semut Academy Bridge (Q1-Q9).
 *
 * Menjalankan: node namlah-odoo-addons/verify_semut_academy_bridge.cjs
 *
 * Environment:
 *   NAMLAH_PILOT_MEMBER_PIN       wajib - PIN portal anggota pilot
 *   NAMLAH_PILOT_MEMBER_PASSWORD  wajib - password Odoo anggota pilot
 *   NAMLAH_BASE_URL               opsional - default http://127.0.0.1:8069
 *   NAMLAH_PILOT_MEMBER_LOGIN     opsional - default member.pilot@namlah.local
 *   NAMLAH_LEGACY_TOKEN           opsional - token format lama uid:exp untuk Q5;
 *                                 bila kosong, check itu dilewati dengan jelas.
 *
 * Rahasia tidak pernah dicetak maupun ditulis ke file. Semua detail kegagalan
 * disaring sebelum ditampilkan.
 */
const http = require('http');

const BASE = process.env.NAMLAH_BASE_URL || 'http://127.0.0.1:8069';
const MEMBER_LOGIN = process.env.NAMLAH_PILOT_MEMBER_LOGIN || 'member.pilot@namlah.local';
const MEMBER_PASSWORD = process.env.NAMLAH_PILOT_MEMBER_PASSWORD;
const MEMBER_PIN = process.env.NAMLAH_PILOT_MEMBER_PIN;
const LEGACY_TOKEN = process.env.NAMLAH_LEGACY_TOKEN;

const BELAJAR = 'https://belajar.lokal.or.id';
const AKADEMI = 'https://akademi.lokal.or.id';
const ASING = 'https://luar.lokal.or.id';
const LOGIN_PATH = '/api/semut/academy/login';
const SYNC_PATH = '/api/semut/academy/sync';
const SENSITIVE = new Set(['token', 'password', 'pin', 'secret', 'authorization', 'cookie']);

if (!MEMBER_PASSWORD || !MEMBER_PIN) {
  console.error('Set env NAMLAH_PILOT_MEMBER_PASSWORD dan NAMLAH_PILOT_MEMBER_PIN terlebih dahulu.');
  process.exit(1);
}

function scrub(value) {
  if (Array.isArray(value)) return value.map(scrub);
  if (value && typeof value === 'object') {
    const out = {};
    for (const key of Object.keys(value)) {
      out[key] = SENSITIVE.has(key.toLowerCase()) ? '[redacted]' : scrub(value[key]);
    }
    return out;
  }
  return value;
}

function detail(body) {
  try {
    return JSON.stringify(scrub(body)).slice(0, 180);
  } catch (e) {
    return String(body).slice(0, 180);
  }
}

function req(method, path, body, opts = {}) {
  return new Promise((resolve, reject) => {
    const data = body === undefined || body === null ? null : JSON.stringify(body);
    const headers = Object.assign({}, opts.headers || {});
    if (data) {
      headers['Content-Type'] = 'application/json';
      headers['Content-Length'] = Buffer.byteLength(data);
    }
    if (opts.origin) headers['Origin'] = opts.origin;
    if (opts.cookie) headers['Cookie'] = opts.cookie;
    const u = new URL(BASE + path);
    const r = http.request({
      hostname: u.hostname,
      port: u.port,
      path: u.pathname + u.search,
      method,
      headers,
      timeout: 15000,
    }, (res) => {
      let raw = '';
      res.on('data', (chunk) => { raw += chunk; });
      res.on('end', () => {
        let json = null;
        try { json = JSON.parse(raw); } catch (e) { json = raw; }
        resolve({
          status: res.statusCode,
          body: json,
          headers: res.headers || {},
          cookies: res.headers['set-cookie'] || [],
        });
      });
    });
    r.on('error', reject);
    if (data) r.write(data);
    r.end();
  });
}

function preflight(origin, path) {
  return req('OPTIONS', path, null, {
    origin,
    headers: {
      'Access-Control-Request-Method': 'POST',
      'Access-Control-Request-Headers': 'content-type',
    },
  });
}

function loginBridge(origin) {
  return req('POST', LOGIN_PATH, { login: MEMBER_LOGIN, pin: MEMBER_PIN }, { origin });
}

function envelope(res) {
  const body = res && res.body;
  if (!body || typeof body !== 'object') return false;
  return body.ok === true
    && typeof body.karmaAwarded === 'number'
    && Array.isArray(body.badgesGranted)
    && typeof body.totalKarma === 'number';
}

function sync(body, origin) {
  return req('POST', SYNC_PATH, body, { origin });
}

const results = [];
function check(label, ok, info) {
  results.push({ label, ok: !!ok, skipped: false });
  console.log('  ' + (ok ? 'PASS' : 'FAIL') + ' [' + label + ']' + (info ? ' - ' + info : ''));
}
function skip(label, reason) {
  results.push({ label, ok: false, skipped: true });
  console.log('  ' + reason + ' (' + label + ')');
}

(async () => {
  console.log('=== Semut Academy Bridge verification (Q1-Q9) ===');
  console.log('base: ' + BASE);
  const runId = Date.now().toString(36) + Math.random().toString(36).slice(2, 7);

  // Q8 - smoke kesehatan Odoo dan sesi anggota (password Odoo native).
  const health = await req('GET', '/api/odoo/health');
  check('Q8 health Odoo', health.status === 200, 'status ' + health.status);
  const session = await req('POST', '/api/auth/login', {
    login: MEMBER_LOGIN, password: MEMBER_PASSWORD,
  });
  const cookie = (session.cookies || []).map((c) => c.split(';')[0]).join('; ');
  check('Q8 login sesi anggota', session.status === 200 && !!cookie,
    'status ' + session.status + (session.status === 200 ? '' : ' ' + detail(session.body)));
  if (!cookie) throw new Error('sesi anggota tidak tersedia, test bridge dibatalkan');

  // Q3 - preflight dua route, dua origin allowlist, plus origin asing.
  for (const path of [LOGIN_PATH, SYNC_PATH]) {
    for (const origin of [BELAJAR, AKADEMI]) {
      const res = await preflight(origin, path);
      const allowed = res.headers['access-control-allow-origin'];
      check('Q3 OPTIONS ' + path + ' <- ' + origin,
        res.status === 204 && allowed === origin,
        'status ' + res.status + ', ACAO=' + String(allowed));
    }
    const foreign = await preflight(ASING, path);
    check('Q3 OPTIONS ' + path + ' <- origin asing', foreign.status === 403,
      'status ' + foreign.status);
  }

  // Q4 - POST login nyata dari kedua origin; token dipakai test berikutnya.
  const loginBelajar = await loginBridge(BELAJAR);
  check('Q4 POST login dari ' + BELAJAR,
    loginBelajar.status === 200 && !!(loginBelajar.body || {}).token
      && loginBelajar.headers['access-control-allow-origin'] === BELAJAR,
    'status ' + loginBelajar.status + (loginBelajar.status === 200
      ? '' : ' ' + detail(loginBelajar.body)));
  const loginAkademi = await loginBridge(AKADEMI);
  check('Q4 POST login dari ' + AKADEMI,
    loginAkademi.status === 200 && !!(loginAkademi.body || {}).token
      && loginAkademi.headers['access-control-allow-origin'] === AKADEMI,
    'status ' + loginAkademi.status + (loginAkademi.status === 200
      ? '' : ' ' + detail(loginAkademi.body)));
  const tokenBelajar = (loginBelajar.body || {}).token;
  const tokenAkademi = (loginAkademi.body || {}).token;
  if (!tokenBelajar || !tokenAkademi) {
    throw new Error('token bridge tidak tersedia, test lanjutan dibatalkan');
  }

  // Q5 - token format lama uid:exp masih diterima (bila disediakan).
  if (LEGACY_TOKEN) {
    const legacy = await sync({
      token: LEGACY_TOKEN, client: 'semut', totalXp: 1,
      events: [{ kind: 'lesson', id: 'qa-legacy-token-' + runId, xp: 1 }],
    }, BELAJAR);
    check('Q5 token format lama diterima', legacy.status === 200 && envelope(legacy),
      'status ' + legacy.status + (legacy.status === 200 ? '' : ' ' + detail(legacy.body)));
  } else {
    skip('Q5 token format lama', 'SKIP: NAMLAH_LEGACY_TOKEN belum diset');
  }
  // Q5 - aud salah: token ber-aud akademi dipakai sebagai client semut dari
  // origin akademi (origin diizinkan) harus ditolak 401 karena audiens beda.
  const audSalah = await sync({
    token: tokenAkademi, client: 'semut', totalXp: 1, events: [],
  }, AKADEMI);
  check('Q5 aud salah ditolak', audSalah.status === 401, 'status ' + audSalah.status);

  // Q1/Q7/Q9 - payload lama lesson/song/badge dan envelope kontrak.
  const legacyEvents = [
    { kind: 'lesson', id: 'qa-legacy-lesson-' + runId, xp: 20 },
    { kind: 'song', id: 'qa-legacy-song-' + runId, xp: 10 },
    { kind: 'badge', id: 'first' },
  ];
  const legacyPayload = {
    token: tokenBelajar, client: 'semut', totalXp: 1234, events: legacyEvents,
  };
  const firstSync = await sync(legacyPayload, BELAJAR);
  check('Q9 envelope payload lama', firstSync.status === 200 && envelope(firstSync),
    'status ' + firstSync.status + (firstSync.status === 200
      ? '' : ' ' + detail(firstSync.body)));
  check('Q1 karma pertama > 0', firstSync.status === 200
    && (firstSync.body || {}).karmaAwarded > 0,
  'karmaAwarded=' + String((firstSync.body || {}).karmaAwarded));

  // Q1/Q6/Q7 - replay 2x/3x dengan totalXp berbeda dan occurredAt mundur.
  const replay2 = await sync(Object.assign({}, legacyPayload, {
    totalXp: 999999,
    events: legacyEvents.map((e) => Object.assign({}, e, { occurredAt: '2020-01-01T00:00:00Z' })),
  }), BELAJAR);
  const replay3 = await sync(Object.assign({}, legacyPayload, { totalXp: 888888 }), BELAJAR);
  const baseKarma = (firstSync.body || {}).totalKarma;
  const replayOk = [replay2, replay3].every((res) => res.status === 200
    && envelope(res) && res.body.karmaAwarded === 0
    && res.body.totalKarma === baseKarma
    && res.body.totalKarma !== 999999 && res.body.totalKarma !== 888888);
  check('Q1/Q6/Q7 replay 2x-3x tidak stale', replayOk,
    'karma=' + String((replay2.body || {}).karmaAwarded) + '/'
    + String((replay3.body || {}).karmaAwarded)
    + ', total=' + String((replay2.body || {}).totalKarma) + '/'
    + String((replay3.body || {}).totalKarma));

  // Q1 - event baru diterima, replay event baru tidak memberi karma lagi.
  const newEvents = [
    { kind: 'quiz_answered', id: 'qa-quiz-' + runId, xp: 20, correct: true },
    { kind: 'course_mastered', id: 'qa-mastery-' + runId, xp: 10 },
    { kind: 'forum_post', id: 'qa-forum-' + runId, xp: 5 },
  ];
  const newPayload = {
    token: tokenAkademi, client: 'akademi', totalXp: 4321, events: newEvents,
  };
  const firstNew = await sync(newPayload, AKADEMI);
  check('Q1 event baru diterima', firstNew.status === 200 && envelope(firstNew),
    'status ' + firstNew.status + (firstNew.status === 200
      ? '' : ' ' + detail(firstNew.body)));
  const againNew = await sync(Object.assign({}, newPayload, { totalXp: 777777 }), AKADEMI);
  check('Q1 replay event baru nol karma', againNew.status === 200
    && envelope(againNew) && againNew.body.karmaAwarded === 0
    && againNew.body.totalKarma === (firstNew.body || {}).totalKarma,
  'karma=' + String((againNew.body || {}).karmaAwarded));

  // Q2 - dua sync paralel untuk uid sama, id event sama: hanya satu yang award.
  const parallelEvents = [{
    kind: 'quiz_answered', id: 'qa-parallel-' + runId, xp: 20, correct: true,
  }];
  const parallelPayload = {
    token: tokenBelajar, client: 'semut', totalXp: 5555, events: parallelEvents,
  };
  const parallel = await Promise.all([
    sync(parallelPayload, BELAJAR), sync(parallelPayload, BELAJAR),
  ]);
  const awards = parallel.map((res) => (res.body || {}).karmaAwarded);
  check('Q2 sync paralel sekali award', parallel.every((res) => res.status === 200
    && envelope(res)) && awards.filter((n) => n > 0).length === 1,
  'karma=' + awards.join('/'));

  // Q9 - lima PIN salah berturut, lalu percobaan ke-enam harus 429 + Retry-After.
  // Percobaan ke-enam sengaja ditambah karena guard menghitung 5 entri sebelum
  // menolak; bila implementasi lebih ketat, 429 sudah muncul pada percobaan ke-5.
  const wrong = [];
  for (let i = 0; i < 6; i += 1) {
    wrong.push(await req('POST', LOGIN_PATH, {
      login: MEMBER_LOGIN, pin: 'pin-salah-qa-' + i,
    }, { origin: BELAJAR }));
  }
  const afterFive = wrong.slice(0, 5);
  const last = wrong[wrong.length - 1];
  check('Q9 5 PIN salah -> 429 + Retry-After',
    last.status === 429 && !!last.headers['retry-after']
      && !wrong.some((res) => res.status === 200),
    'status=' + wrong.map((res) => res.status).join(',')
    + ',status5=' + String(afterFive[4] && afterFive[4].status)
    + ',Retry-After=' + String(last.headers['retry-after']));

  const passed = results.filter((r) => r.ok).length;
  const failed = results.filter((r) => !r.ok && !r.skipped).length;
  const skipped = results.filter((r) => r.skipped).length;
  console.log('\n=== Semut Academy Bridge: ' + passed + ' passed, ' + failed
    + ' failed, ' + skipped + ' skipped ===');
  process.exit(failed ? 1 : 0);
})().catch((err) => {
  console.error('FATAL ' + String(err && err.message ? err.message : err));
  process.exit(1);
});
