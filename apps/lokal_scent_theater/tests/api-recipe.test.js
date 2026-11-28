import assert from 'node:assert/strict';
import { EventEmitter } from 'node:events';
import test, { afterEach } from 'node:test';

import { handleApi } from '../server/api.js';
import { resetNamlahSessions } from '../server/namlah.js';

const ENV_KEYS = [
  'NAMLAH_BASE_URL', 'NAMLAH_LOGIN', 'NAMLAH_PASSWORD',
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
  const queue = [...responses];
  globalThis.fetch = async () => {
    const next = queue.shift();
    if (!next) throw new Error('fetch stub habis');
    return next;
  };
}

class FakeReq extends EventEmitter {
  constructor(method, body) {
    super();
    this.method = method;
    this.headers = { host: 'scent.test' };
    this.body = body;
  }
}

class FakeRes extends EventEmitter {
  constructor() {
    super();
    this.statusCode = 200;
    this.headers = {};
    this.body = '';
  }

  setHeader(key, value) {
    this.headers[key] = value;
  }

  end(chunk = '') {
    this.body += String(chunk);
    this.emit('finish');
  }
}

async function callRecipe(body, method = 'POST') {
  const req = new FakeReq(method, body);
  const res = new FakeRes();
  const done = new Promise((resolve) => res.once('finish', resolve));
  const handled = handleApi(req, res, new URL('/api/recipe', 'http://scent.test'));
  process.nextTick(() => {
    req.emit('data', Buffer.from(JSON.stringify(req.body)));
    req.emit('end');
  });
  await handled;
  await done;
  return { status: res.statusCode, body: JSON.parse(res.body), headers: res.headers };
}

afterEach(() => {
  globalThis.fetch = originalFetch;
  resetNamlahSessions();
  for (const [key, value] of savedEnv) {
    if (value === undefined) delete process.env[key];
    else process.env[key] = value;
  }
});

const payload = {
  userId: 'viewer_demo',
  theme: 'Kopi Dingin',
  notes: { top: ['Kopi'] },
  variant: 'EDP',
  productId: 'LOK-1',
  productName: 'Kopi Dingin',
  price: 129000,
};

test('POST /api/recipe mengembalikan QR Namlah dan ringkasan resep', async () => {
  setEnv({
    NAMLAH_BASE_URL: 'https://namlah.test',
    NAMLAH_LOGIN: 'admin',
    NAMLAH_PASSWORD: 'secret',
    NAMLAH_STORE_PARTNER_ID: '42',
    NAMLAH_ORDER_URL: 'https://namlah.test/pesan',
  });
  stubFetch([
    jsonResponse({ ok: true, authenticated: true }, { headers: [['set-cookie', 'session_id=abc']] }),
    jsonResponse({ ok: true, id: 11 }, { status: 201 }),
    jsonResponse({ ok: true, productId: 22 }),
    jsonResponse({ ok: true, item: { id: 33, code: 'QR5566', url: 'https://namlah.test/q/QR5566' } }, { status: 201 }),
  ]);

  const response = await callRecipe(payload);

  assert.equal(response.status, 200);
  assert.equal(response.headers['Cache-Control'], 'no-store');
  assert.equal(response.body.ok, true);
  assert.equal(response.body.status, 'created');
  assert.equal(response.body.qrCode, 'QR5566');
  assert.equal(response.body.qrUrl, 'https://namlah.test/q/QR5566');
  assert.equal(response.body.productId, 22);
  assert.equal(response.body.submissionId, 11);
  assert.equal(response.body.recipe.themeRef, 'Kopi Dingin');
  assert.equal('alias' in response.body.recipe, false);
});

test('POST /api/recipe menolak klaim terlarang sebelum memanggil Namlah', async () => {
  setEnv();
  let calls = 0;
  globalThis.fetch = async () => { calls += 1; throw new Error('tidak boleh dipanggil'); };

  const response = await callRecipe({ ...payload, notes: 'tahan 24 jam' });

  assert.equal(response.status, 422);
  assert.equal(response.body.ok, false);
  assert.equal(response.body.error, 'CLAIM_NOT_ALLOWED');
  assert.equal(calls, 0);
});

test('POST /api/recipe fallback NOT_CONFIGURED bila env Namlah kosong', async () => {
  setEnv();
  let calls = 0;
  globalThis.fetch = async () => { calls += 1; throw new Error('tidak boleh dipanggil'); };

  const response = await callRecipe(payload);

  assert.equal(response.status, 503);
  assert.equal(response.body.ok, false);
  assert.equal(response.body.error, 'NOT_CONFIGURED');
  assert.equal(calls, 0);
});
