/**
 * Klien endpoint internal Namlah (Odoo) untuk Scent Theater.
 *
 * Integrasi ini sengaja lewat `/api/*` Namlah — BUKAN XML-RPC langsung.
 * Kredensial dan URL pemesanan hanya dibaca dari environment; tidak pernah
 * dari body request theater/konsol. Request keluar tanpa header Origin/Referer
 * supaya lolos guard allowlist browser (klien non-browser memang diizinkan).
 *
 * Alur: login + cookie → submission produk → publish → QR aktif `/q/<kode>`.
 */

import { createHash } from 'node:crypto';

const DEFAULT_BASE_URL = 'https://namlah.lokal.or.id';
const REQUEST_TIMEOUT_MS = 8000;
const SESSION_TTL_MS = 6 * 24 * 60 * 60 * 1000;

export class NamlahError extends Error {
  constructor(code, message, status = 502) {
    super(message);
    this.name = 'NamlahError';
    this.code = code;
    this.status = status;
  }
}

const sessions = new Map();
const loginInflight = new Map();

function clean(value, max = 200) {
  return String(value ?? '').replace(/\s+/g, ' ').trim().slice(0, max);
}

function readConfig() {
  const rawBase = clean(process.env.NAMLAH_BASE_URL || DEFAULT_BASE_URL, 500);
  const rawPublicBase = clean(process.env.NAMLAH_PUBLIC_BASE_URL || rawBase, 500);
  const login = clean(process.env.NAMLAH_LOGIN, 120);
  const password = process.env.NAMLAH_PASSWORD ?? '';
  const storeRaw = clean(process.env.NAMLAH_STORE_PARTNER_ID, 40);
  const orderRaw = clean(process.env.NAMLAH_ORDER_URL, 1000);
  const categoryRaw = clean(process.env.NAMLAH_QR_CATEGORY_ID, 40);

  const missing = [];
  if (!login) missing.push('NAMLAH_LOGIN');
  if (!password) missing.push('NAMLAH_PASSWORD');
  if (!storeRaw) missing.push('NAMLAH_STORE_PARTNER_ID');
  if (!orderRaw) missing.push('NAMLAH_ORDER_URL');
  if (missing.length) {
    throw new NamlahError(
      'NOT_CONFIGURED',
      `Konfigurasi Namlah belum lengkap: ${missing.join(', ')}.`,
      503,
    );
  }

  let base;
  try {
    base = new URL(rawBase);
  } catch {
    throw new NamlahError('NOT_CONFIGURED', 'NAMLAH_BASE_URL bukan URL valid.', 503);
  }
  if (!['http:', 'https:'].includes(base.protocol)) {
    throw new NamlahError('NOT_CONFIGURED', 'NAMLAH_BASE_URL harus http/https.', 503);
  }

  const storePartnerId = Number(storeRaw);
  if (!Number.isInteger(storePartnerId) || storePartnerId <= 0) {
    throw new NamlahError('NOT_CONFIGURED', 'NAMLAH_STORE_PARTNER_ID harus bilangan bulat positif.', 503);
  }

  let orderUrl;
  try {
    orderUrl = new URL(orderRaw);
  } catch {
    throw new NamlahError('NOT_CONFIGURED', 'NAMLAH_ORDER_URL bukan URL valid.', 503);
  }
  if (!['http:', 'https:'].includes(orderUrl.protocol)) {
    throw new NamlahError('NOT_CONFIGURED', 'NAMLAH_ORDER_URL harus http/https.', 503);
  }

  let categoryId = null;
  if (categoryRaw) {
    categoryId = Number(categoryRaw);
    if (!Number.isInteger(categoryId) || categoryId <= 0) {
      throw new NamlahError('NOT_CONFIGURED', 'NAMLAH_QR_CATEGORY_ID harus bilangan bulat positif.', 503);
    }
  }

  let publicBase;
  try {
    publicBase = new URL(rawPublicBase);
  } catch {
    throw new NamlahError('NOT_CONFIGURED', 'NAMLAH_PUBLIC_BASE_URL bukan URL valid.', 503);
  }
  if (!['http:', 'https:'].includes(publicBase.protocol)) {
    throw new NamlahError('NOT_CONFIGURED', 'NAMLAH_PUBLIC_BASE_URL harus http/https.', 503);
  }

  const root = new URL(base.href.endsWith('/') ? base.href : `${base.href}/`);
  const publicRoot = new URL(
    publicBase.href.endsWith('/') ? publicBase.href : `${publicBase.href}/`,
  );
  return {
    base,
    root,
    publicRoot,
    login,
    password,
    storePartnerId,
    orderUrl: orderUrl.toString(),
    categoryId,
  };
}

/** Dipakai endpoint /api/recipe untuk memberi respons fallback yang jelas. */
export function isNamlahConfigured() {
  try {
    readConfig();
    return true;
  } catch {
    return false;
  }
}

function sessionKey(cfg) {
  return `${cfg.base.origin}|${cfg.login}`;
}

async function fetchJson(cfg, path, { method = 'GET', body, cookie = '' } = {}) {
  const url = new URL(path.replace(/^\//, ''), cfg.root);
  const headers = { Accept: 'application/json' };
  if (body !== undefined) headers['Content-Type'] = 'application/json';
  if (cookie) headers.Cookie = cookie;

  let response;
  try {
    response = await fetch(url, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
      signal: AbortSignal.timeout(REQUEST_TIMEOUT_MS),
      redirect: 'manual',
      referrerPolicy: 'no-referrer',
    });
  } catch {
    throw new NamlahError('NAMLAH_OFFLINE', 'Endpoint internal Namlah tidak dapat dihubungi.', 502);
  }

  let data = {};
  try {
    const text = await response.text();
    if (text) data = JSON.parse(text);
  } catch {
    data = {};
  }
  return { status: response.status, data, response };
}

function extractSessionCookie(headers) {
  const lines = typeof headers?.getSetCookie === 'function'
    ? headers.getSetCookie()
    : [headers?.get?.('set-cookie') ?? ''];
  const pairs = [];
  for (const line of lines) {
    for (const match of String(line).matchAll(/(?:^|;\s*)(session_id|session_token)=([^;,\s]+)/gi)) {
      pairs.push(`${match[1].toLowerCase()}=${match[2]}`);
    }
  }
  return [...new Set(pairs)].join('; ');
}

async function authenticate(cfg, { force = false } = {}) {
  const key = sessionKey(cfg);
  if (!force) {
    const cached = sessions.get(key);
    if (cached && cached.expiresAt > Date.now()) return cached;
  }
  if (loginInflight.has(key)) return loginInflight.get(key);

  const task = (async () => {
    const { status, data, response } = await fetchJson(cfg, '/api/auth/login', {
      method: 'POST',
      body: { login: cfg.login, password: cfg.password },
    });
    if (status !== 200 || data?.ok !== true || data?.authenticated !== true) {
      throw new NamlahError('AUTH_FAILED', clean(data?.error) || 'Login Namlah gagal.', 502);
    }
    const cookie = extractSessionCookie(response.headers);
    if (!cookie) {
      throw new NamlahError('AUTH_FAILED', 'Namlah tidak mengembalikan cookie sesi.', 502);
    }
    const record = { cookie, expiresAt: Date.now() + SESSION_TTL_MS };
    sessions.set(key, record);
    return record;
  })();

  loginInflight.set(key, task);
  try {
    return await task;
  } finally {
    loginInflight.delete(key);
  }
}

async function apiRequest(cfg, path, { method = 'GET', body, code }) {
  let session = await authenticate(cfg);
  let result = await fetchJson(cfg, path, { method, body, cookie: session.cookie });

  if (result.status === 401) {
    sessions.delete(sessionKey(cfg));
    session = await authenticate(cfg, { force: true });
    result = await fetchJson(cfg, path, { method, body, cookie: session.cookie });
  }

  if (result.status >= 400 || result.data?.ok !== true) {
    const upstream = clean(result.data?.error) || `Namlah API ${result.status}`;
    throw new NamlahError(result.status === 401 ? 'AUTH_FAILED' : code, upstream, 502);
  }
  return result.data;
}

function recipeSku(recipe) {
  const material = [
    recipe.themeRef,
    recipe.notesAman,
    recipe.bottleType,
    recipe.variant,
    recipe.productRef,
    recipe.intent,
  ].join('|');
  return `SCENT-${createHash('sha256').update(material).digest('hex').slice(0, 12).toUpperCase()}`;
}

function productName(recipe) {
  const base = clean(recipe.productName || recipe.themeRef, 120) || recipe.themeRef;
  const variant = clean(recipe.variant || 'EDP', 16) || 'EDP';
  if (base.toLowerCase().endsWith(variant.toLowerCase())) return base.slice(0, 120);
  return `${base} · ${variant}`.slice(0, 120);
}

function productNotes(recipe, sku) {
  const parts = [
    'Resep otomatis Scent Theater.',
    // Username TikTok dipakai sebagai referensi internal Odoo, bukan label publik.
    `Username TikTok: @${recipe.alias}`,
    `Tema: ${recipe.themeRef}`,
    `Aroma: ${recipe.notesAman}`,
    `Bentuk: ${recipe.bottleType}; varian: ${recipe.variant}`,
  ];
  // Nama penonton hanya masuk bila ada opt-in eksplisit.
  if (recipe.consentOptIn && recipe.labelName) parts.push(`Label: ${recipe.labelName}`);
  if (recipe.quoteId) parts.push(`Quote: ${recipe.quoteId}`);
  parts.push(`SKU: ${sku}`);
  return parts.join('\n').slice(0, 900);
}

function qrBody(recipe) {
  const lines = [
    recipe.notesAman,
    `${recipe.bottleType} · ${recipe.variant}`,
  ];
  if (recipe.consentOptIn && recipe.labelName) lines.push(`Label: ${recipe.labelName}`);
  lines.push('Buka halaman Namlah untuk memesan resep ini.');
  return lines.join('\n').slice(0, 4000);
}

function safeQrUrl(cfg, value, code) {
  // Odoo bisa mengembalikan URL dengan host internal (127.0.0.1:8071).
  // Ambil hanya path /q/<kode> dan petakan ke host publik Namlah.
  try {
    const parsed = new URL(String(value ?? ''));
    if (
      ['http:', 'https:'].includes(parsed.protocol)
      && /^\/q\/[^/]+\/?$/.test(parsed.pathname)
    ) {
      return new URL(`${parsed.pathname}${parsed.search}`, cfg.publicRoot).toString();
    }
  } catch {
    // Pakai fallback dari kode resmi di bawah.
  }
  return new URL(`q/${encodeURIComponent(code)}`, cfg.publicRoot).toString();
}

/**
 * Buat produk + QR aktif di Odoo lewat endpoint internal Namlah.
 * @param {object} recipe hasil buildRecipe() dari server/recipe.js.
 */
export async function createProductAndQr(recipe = {}) {
  const cfg = readConfig();
  const sku = recipeSku(recipe);

  const submission = await apiRequest(cfg, '/api/products/submissions', {
    method: 'POST',
    code: 'PRODUCT_FAILED',
    body: {
      kind: 'survey',
      name: productName(recipe),
      category: 'Custom',
      price: recipe.price ?? 0,
      storePartnerId: cfg.storePartnerId,
      sku,
      notes: productNotes(recipe, sku),
    },
  });
  const submissionId = submission?.id;
  if (!submissionId) {
    throw new NamlahError('PRODUCT_FAILED', 'Namlah tidak mengembalikan id submission.', 502);
  }

  const published = await apiRequest(cfg, `/api/products/submissions/${encodeURIComponent(submissionId)}`, {
    method: 'PATCH',
    code: 'PRODUCT_FAILED',
    body: { action: 'publish' },
  });
  const productId = published?.productId ?? null;

  // QR sengaja dibuat tanpa productId: publish mengembalikan id product.product,
  // sedangkan /api/qr memvalidasi productId sebagai product.template.
  const qrPayload = {
    name: `QR ${sku}`.slice(0, 200),
    kind: 'custom',
    status: 'active',
    title: `Resep ${recipe.themeRef}`.slice(0, 200),
    body: qrBody(recipe),
    ctaLabel: 'Pesan di Namlah',
    ctaUrl: cfg.orderUrl,
  };
  if (cfg.categoryId) qrPayload.categoryId = cfg.categoryId;

  const qr = await apiRequest(cfg, '/api/qr', {
    method: 'POST',
    code: 'QR_FAILED',
    body: qrPayload,
  });
  const item = qr?.item ?? {};
  const qrCode = clean(item.code, 64);
  if (!qrCode) {
    throw new NamlahError('QR_FAILED', 'Namlah tidak mengembalikan kode QR.', 502);
  }

  return {
    status: 'created',
    qrUrl: safeQrUrl(cfg, item.url, qrCode),
    qrCode,
    qrId: item.id ?? null,
    productId,
    productRef: recipe.productRef || sku,
    submissionId,
  };
}

/** Hanya untuk test: buang cookie yang tersimpan. */
export function resetNamlahSessions() {
  sessions.clear();
  loginInflight.clear();
}
