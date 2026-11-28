import assert from 'node:assert/strict';
import test from 'node:test';
import { afterEach } from 'node:test';

import { buildRecipe } from '../server/recipe.js';
import { createProductAndQr, isNamlahConfigured, NamlahError, resetNamlahSessions } from '../server/namlah.js';

const ENV_KEYS = [
  'NAMLAH_BASE_URL', 'NAMLAH_PUBLIC_BASE_URL', 'NAMLAH_LOGIN', 'NAMLAH_PASSWORD',
  'NAMLAH_STORE_PARTNER_ID', 'NAMLAH_ORDER_URL', 'NAMLAH_QR_CATEGORY_ID',
];
const savedEnv = new Map(ENV_KEYS.map((key) => [key, process.env[key]]));
const originalFetch = globalThis.fetch;

function setEnv(values = {}) {
  for (const key of ENV_KEYS) delete process.env[key];
  Object.assign(process.env, values);
}

function makeHeaders(pairs = []) {
  return {
    get(name) {
      const found = pairs.filter(([key]) => key.toLowerCase() === name.toLowerCase());
      return found.length ? found.map(([, value]) => value).join(', ') : null;
    },
    getSetCookie() {
      return pairs.filter(([key]) => key.toLowerCase() === 'set-cookie').map(([, value]) => value);
    },
  };
}

function jsonResponse(body, { status = 200, headers = [] } = {}) {
  return { status, headers: makeHeaders(headers), text: async () => JSON.stringify(body) };
}

function stubFetch(responses) {
  const calls = [];
  const queue = [...responses];
  globalThis.fetch = async (url, options) => {
    calls.push({ url: String(url), options });
    const next = queue.shift();
    if (!next) throw new Error('fetch stub habis');
    return next;
  };
  return calls;
}

afterEach(() => {
  globalThis.fetch = originalFetch;
  resetNamlahSessions();
  for (const [key, value] of savedEnv) {
    if (value === undefined) delete process.env[key];
    else process.env[key] = value;
  }
});

const validEnv = {
  NAMLAH_BASE_URL: 'https://namlah.test',
  NAMLAH_LOGIN: 'admin',
  NAMLAH_PASSWORD: 'secret',
  NAMLAH_STORE_PARTNER_ID: '42',
  NAMLAH_ORDER_URL: 'https://namlah.test/pesan/resep',
  NAMLAH_QR_CATEGORY_ID: '7',
};

const recipe = () => buildRecipe({
  userId: 'viewer_demo',
  theme: 'Kopi Dingin',
  notes: { top: ['Kopi'], heart: ['Vanilla'] },
  variant: 'edp',
  productId: 'LOK-1',
  productName: 'Kopi Dingin EDP',
  price: '129000',
  quoteId: 'LOK-ABC123',
  intent: 'auto',
});

test('tanpa konfigurasi, klien gagal dengan NOT_CONFIGURED tanpa memanggil jaringan', async () => {
  setEnv();
  let calls = 0;
  globalThis.fetch = async () => { calls += 1; throw new Error('tidak boleh dipanggil'); };

  assert.equal(isNamlahConfigured(), false);
  await assert.rejects(
    createProductAndQr(recipe()),
    (error) => error instanceof NamlahError && error.code === 'NOT_CONFIGURED' && error.status === 503,
  );
  assert.equal(calls, 0);
});

test('createProductAndQr login, retry 401, publish produk, lalu buat QR aktif', async () => {
  setEnv(validEnv);
  const calls = stubFetch([
    jsonResponse({ ok: true, authenticated: true }, {
      headers: [['set-cookie', 'session_id=old; Path=/; HttpOnly; SameSite=Lax']],
    }),
    jsonResponse({ ok: false, error: 'Sesi tidak aktif.' }, { status: 401 }),
    jsonResponse({ ok: true, authenticated: true }, {
      headers: [['set-cookie', 'session_id=fresh; Path=/; HttpOnly; SameSite=Lax']],
    }),
    jsonResponse({ ok: true, id: 99 }, { status: 201 }),
    jsonResponse({ ok: true, productId: 555 }),
    jsonResponse({ ok: true, item: { id: 77, code: 'NAMLAH777', url: 'https://namlah.test/q/NAMLAH777' } }, { status: 201 }),
  ]);

  const result = await createProductAndQr(recipe());

  assert.equal(calls.length, 6);
  assert.equal(calls[0].url, 'https://namlah.test/api/auth/login');
  assert.equal(calls[0].options.headers.Cookie, undefined);
  assert.equal(calls[0].options.headers.Origin, undefined);
  assert.equal(calls[0].options.headers.Referer, undefined);
  assert.deepEqual(JSON.parse(calls[0].options.body), { login: 'admin', password: 'secret' });

  assert.equal(calls[1].url, 'https://namlah.test/api/products/submissions');
  assert.equal(calls[1].options.method, 'POST');
  assert.equal(calls[1].options.headers.Cookie, 'session_id=old');
  assert.equal(calls[3].options.headers.Cookie, 'session_id=fresh');
  const submission = JSON.parse(calls[3].options.body);
  assert.equal(submission.kind, 'survey');
  assert.equal(submission.category, 'Custom');
  assert.equal(submission.storePartnerId, 42);
  assert.equal(submission.price, 129000);
  assert.match(submission.sku, /^SCENT-[0-9A-F]{12}$/);
  assert.match(submission.notes, /Quote: LOK-ABC123/);
  assert.match(submission.notes, /Username TikTok: @viewer_demo/);

  assert.equal(calls[4].url, 'https://namlah.test/api/products/submissions/99');
  assert.equal(calls[4].options.method, 'PATCH');
  assert.deepEqual(JSON.parse(calls[4].options.body), { action: 'publish' });

  assert.equal(calls[5].url, 'https://namlah.test/api/qr');
  const qr = JSON.parse(calls[5].options.body);
  assert.equal(qr.status, 'active');
  assert.equal(qr.kind, 'custom');
  assert.equal(qr.categoryId, 7);
  assert.equal(qr.ctaUrl, 'https://namlah.test/pesan/resep');
  assert.equal('productId' in qr, false);
  assert.match(qr.body, /Kopi · Vanilla/);
  assert.doesNotMatch(qr.body, /viewer_demo/);

  assert.deepEqual(result, {
    status: 'created',
    qrUrl: 'https://namlah.test/q/NAMLAH777',
    qrCode: 'NAMLAH777',
    qrId: 77,
    productId: 555,
    productRef: 'LOK-1',
    submissionId: 99,
  });
});

test('QR memakai host publik Namlah walau Odoo memakai URL internal', async () => {
  setEnv({
    ...validEnv,
    NAMLAH_BASE_URL: 'http://127.0.0.1:8071',
    NAMLAH_PUBLIC_BASE_URL: 'https://app.lokal.or.id',
  });
  stubFetch([
    jsonResponse({ ok: true, authenticated: true }, { headers: [['set-cookie', 'session_id=abc']] }),
    jsonResponse({ ok: true, id: 12 }, { status: 201 }),
    jsonResponse({ ok: true, productId: 34 }),
    jsonResponse({
      ok: true,
      item: { id: 56, code: 'QRPUB1', url: 'http://127.0.0.1:8071/q/QRPUB1' },
    }, { status: 201 }),
  ]);

  const result = await createProductAndQr(recipe());

  assert.equal(result.qrUrl, 'https://app.lokal.or.id/q/QRPUB1');
});

test('nama penonton masuk ke QR hanya bila opt-in', async () => {
  setEnv(validEnv);
  const calls = stubFetch([
    jsonResponse({ ok: true, authenticated: true }, { headers: [['set-cookie', 'session_id=abc']] }),
    jsonResponse({ ok: true, id: 1 }, { status: 201 }),
    jsonResponse({ ok: true, productId: 2 }),
    jsonResponse({ ok: true, item: { id: 3, code: 'QR123', url: 'https://namlah.test/q/QR123' } }, { status: 201 }),
  ]);

  await createProductAndQr(buildRecipe({
    alias: 'pembeli_1',
    theme: 'Floral',
    notes: 'Mawar',
    labelName: 'Nama Saya',
    consentOptIn: false,
  }));
  assert.match(JSON.parse(calls[1].options.body).notes, /Username TikTok: @pembeli_1/);
  assert.doesNotMatch(JSON.parse(calls[1].options.body).notes, /Nama Saya/);
  assert.doesNotMatch(JSON.parse(calls[3].options.body).body, /Nama Saya/);
});

test('gagal publish diteruskan sebagai PRODUCT_FAILED dan QR tidak dibuat', async () => {
  setEnv(validEnv);
  const calls = stubFetch([
    jsonResponse({ ok: true, authenticated: true }, { headers: [['set-cookie', 'session_id=abc']] }),
    jsonResponse({ ok: true, id: 1 }, { status: 201 }),
    jsonResponse({ ok: false, error: 'Hanya Ratu Semut / admin yang boleh memvalidasi.' }, { status: 403 }),
  ]);

  await assert.rejects(
    createProductAndQr(recipe()),
    (error) => error instanceof NamlahError
      && error.code === 'PRODUCT_FAILED'
      && /Ratu Semut/.test(error.message),
  );
  assert.equal(calls.length, 3);
});
