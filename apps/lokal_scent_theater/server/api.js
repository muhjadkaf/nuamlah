/**
 * API lokal untuk bus kontrol konsol ↔ theater dan quotation statis.
 * Node stdlib saja. Data disimpan in-memory; ini adalah fondasi demo/simulasi,
 * BUKAN integrasi TikTok dan BUKAN pengganti endpoint /internal/* yang diamankan.
 *
 * Satu engine melayani dua brand: jalur /api → katalog Lokal, jalur
 * /alkaff/api → katalog Alkaff (dari CSV katalog Odoo toko-alkaf).
 */

import { readFileSync, statSync } from 'node:fs';

import { getBrand, resolveBrandId } from '../src/brand.js';
import {
  BOTTLE_FINISHES, BOTTLE_MODELS, CAP_FINISHES, CAP_TYPES, DYE_PRESETS,
  EMPTY_SHAPE_COUNT, REAL_BOTTLE_BASES, SHAPE_COUNT,
} from '../src/bottle-shapes.js';
import { COIN_TIERS } from '../src/coin-tiers.js';
import { matchProducts } from '../src/matcher.js';
import { QUALITY_PRESETS } from '../src/quality.js';
import { PROCESS_STAGES, PROCESS_TOTAL_MS } from '../src/perfume-process.js';
import { createCoinDrive } from './coin-drive.js';
import { createGiftQueueStore, DIAMONDS_FOR_COIN } from './gift-queue.js';
import { createLiveEventFeed } from './live-events.js';
import { getLiveStatus, startLive, stopLive } from './tiktok-live.js';

const CATALOGS = Object.freeze({
  lokal: {
    products: new URL('../data/products.json', import.meta.url),
    themes: new URL('../data/themes.json', import.meta.url),
  },
  alkaff: {
    products: new URL('../data/alkaff/products.json', import.meta.url),
    themes: new URL('../data/alkaff/themes.json', import.meta.url),
  },
});
const CATALOG_SOURCES = Object.freeze({
  lokal: {
    type: 'curated_lokal_catalog',
    label: 'Katalog LOKAL (internal)',
    productSource: 'data/products.json',
    themeSource: 'data/themes.json',
  },
  alkaff: {
    type: 'odoo_import_snapshot',
    label: 'Odoo katalog parfum Alkaff',
    productSource: 'toko-alkaf/data/katalog-alkaff-odoo/katalog_parfum_alkaff_odoo.csv',
    themeSource: 'data/pengetahuan-parfum/05_tema_layanan.csv',
    model: 'product.product',
    templateModel: 'product.template',
  },
});
const catalogCache = new Map();
const startedAt = Date.now();
const channels = new Map();
const quotes = new Map();
const giftQueues = createGiftQueueStore();
const liveFeed = createLiveEventFeed();
const coinDrive = createCoinDrive();
const AVATAR_HOSTS = ['.tiktokcdn.com', '.tiktokcdn-us.com', '.byteimg.com', '.bytedance.com', '.tiktok.com'];

// Deskripsi statis untuk gateway konsol. Angka/daftar ini mengikuti konstanta
// engine yang sama dengan UI, supaya konsol tidak perlu menekan jumlah aset.
const CAPABILITY_COMMANDS = Object.freeze([
  'chat', 'keyword', 'scene', 'viewer', 'bottle', 'bottleExit',
  'zoom', 'zoomOut', 'racks', 'cameraZoomIn', 'cameraZoomOut',
  'shape', 'previewBottle', 'fillBottle', 'play', 'reset',
  'split', 'clearChat', 'gift', 'serveGift', 'variant', 'engagement',
  'inject', 'shake', 'dye', 'cap', 'aroma', 'showcase',
  'process', 'processStage',
]);
const CAPABILITY_SCENES = Object.freeze([
  'boot', 'scan', 'mix', 'analyze', 'result', 'bottle', 'racks',
  'inject', 'shake', 'process',
]);
const CAPABILITY_PROCESS_STAGES = Object.freeze(
  PROCESS_STAGES.map(({ id, label, title, detail, durationMs }) => ({
    id, label, title, detail, durationMs,
  })),
);
const CAPABILITY_CAP_TYPES = Object.freeze(
  Object.entries(CAP_TYPES).map(([id, { label, style, hint }]) => ({ id, label, style, hint })),
);
const CAPABILITY_DYE_PRESETS = Object.freeze(
  DYE_PRESETS.map(({ id, label, hex }) => ({ id, label, hex })),
);
const CAPABILITY_BOTTLE_FINISHES = Object.freeze(
  BOTTLE_FINISHES.map(({ id, label }) => ({ id, label })),
);
const CAPABILITY_CAP_FINISHES = Object.freeze(
  CAP_FINISHES.map(({ id, label }) => ({ id, label })),
);
// Kontrak kapabilitas memakai 50 model rak; BOTTLE_MODELS adalah sumber katalog.
const CAPABILITY_BOTTLE_MODEL_COUNT = Math.max(BOTTLE_MODELS.length, EMPTY_SHAPE_COUNT);
const CAPABILITY_COIN_TIERS = Object.freeze(COIN_TIERS.map(({ coins }) => coins));
const CAPABILITY_QUALITY = Object.freeze(['auto', ...Object.keys(QUALITY_PRESETS)]);
const CAPABILITY_ORIENTATIONS = Object.freeze(['auto', 'vertical', 'horizontal']);
const CAPABILITY_LIMITS = Object.freeze({
  commandsPerChannel: 200,
  liveEventsPerChannel: 80,
  giftQueue: 100,
  avatarBytes: 2_000_000,
  bodyBytes: 262_144,
});

function buildCapabilities(brand) {
  const state = brand.stateMode; // 'nested' untuk Lokal, 'flat' untuk Alkaff.
  const contract = {
    state,
    cursorStart: brand.cursorStart,
    controlPath: brand.control,
    statePath: `${brand.control}/state`,
  };
  // Satu-satunya sumber keputusan fitur LOKAL-only adalah brand: alias
  // /alkaff/* tetap false walaupun env connector TikTok aktif di proses ini.
  const liveOnly = brand.liveQueue === true;
  return {
    ok: true,
    brand: brand.id,
    service: `${brand.id}-scent-theater`,
    liveQueue: liveOnly,
    // `contract` nested dipakai gateway; dua field flat memudahkan client lama.
    contract,
    contractState: state,
    stateMode: state,
    cursorStart: brand.cursorStart,
    features: {
      chat: true,
      scene: true,
      coinTiers: true,
      bottleShapes: true,
      bottlePreview: true,
      racks: true,
      zoom: true,
      quote: true,
      variant: true,
      giftQueue: liveOnly,
      liveEvents: liveOnly,
      avatarProxy: liveOnly,
      liveConnector: liveOnly,
      liveQueue: liveOnly,
      catalog: true,
      batch: true,
      presets: true,
      injection: true,
      shaking: true,
      dyeing: true,
      aromaBoard: true,
      capMechanisms: true,
      bottleModels50: true,
      perfumeryProcess: true,
    },
    commands: [...CAPABILITY_COMMANDS],
    scenes: [...CAPABILITY_SCENES],
    perfumeryProcess: {
      standard: 'IFRA · GMP · ISO 22716',
      batchGrams: 50,
      dilution: '20% · EDP',
      pyramid: { top: 22, heart: 38, base: 35, fix: 5 },
      totalDurationMs: PROCESS_TOTAL_MS,
      stages: CAPABILITY_PROCESS_STAGES.map((item) => ({ ...item })),
    },
    coinTiers: [...CAPABILITY_COIN_TIERS],
    capTypes: CAPABILITY_CAP_TYPES.map((item) => ({ ...item })),
    capFinishes: CAPABILITY_CAP_FINISHES.map((item) => ({ ...item })),
    bottleFinishes: CAPABILITY_BOTTLE_FINISHES.map((item) => ({ ...item })),
    realBottleBaseCount: REAL_BOTTLE_BASES.length,
    dyePresets: CAPABILITY_DYE_PRESETS.map((item) => ({ ...item })),
    bottleModelCount: CAPABILITY_BOTTLE_MODEL_COUNT,
    shapeCount: SHAPE_COUNT,
    emptyRackCount: EMPTY_SHAPE_COUNT,
    quality: [...CAPABILITY_QUALITY],
    orientations: [...CAPABILITY_ORIENTATIONS],
    limits: { ...CAPABILITY_LIMITS },
    catalogSource: catalogMeta(brand, [], []),
  };
}

function loadCatalog(brandId) {
  const id = CATALOGS[brandId] ? brandId : 'lokal';
  if (!catalogCache.has(id)) {
    const paths = CATALOGS[id];
    catalogCache.set(id, {
      products: JSON.parse(readFileSync(paths.products, 'utf8')),
      themes: JSON.parse(readFileSync(paths.themes, 'utf8')),
    });
  }
  return catalogCache.get(id);
}

function modifiedAt(path) {
  try {
    return statSync(path).mtime.toISOString();
  } catch {
    return null;
  }
}

/** Provenansi katalog: dari file mana data produk/theater berasal. */
function catalogMeta(brand, products, themes) {
  const source = CATALOG_SOURCES[brand.id] ?? CATALOG_SOURCES.lokal;
  const paths = CATALOGS[brand.id] ?? CATALOGS.lokal;
  return {
    brand: brand.id,
    ...source,
    productCount: products.length,
    themeCount: themes.length,
    odooLinkedCount: products.filter((item) => item.odoo?.defaultCode).length,
    generatedAt: modifiedAt(paths.products),
    themeGeneratedAt: modifiedAt(paths.themes),
  };
}

function getChannel(name = 'live') {
  if (!channels.has(name)) channels.set(name, { commands: [], state: {}, nextId: 1 });
  return channels.get(name);
}

function pushCommand(channelName, command, payload = {}, source = 'lokal-console') {
  const channel = getChannel(channelName);
  const item = {
    id: channel.nextId++,
    source,
    command,
    payload,
    ts: Date.now(),
  };
  channel.commands.push(item);
  if (channel.commands.length > 200) channel.commands.shift();
  return item;
}

/** Satu jalur akuisisi untuk chat LIVE maupun simulasi konsol. */
function observeChatForCoinDrive(channelName, username, source) {
  const observed = coinDrive.observeChat(channelName, username);
  if (!observed.isNew) return observed;

  liveFeed.ingest({
    type: 'viewer-new',
    channel: channelName,
    username: observed.username,
    newViewers: observed.newViewers,
    source: 'coin-drive',
  });
  const prompt = coinDrive.prompt(channelName, { username: observed.username, kind: 'welcome' });
  if (prompt.allowed) pushCommand(channelName, 'engagement', prompt.command.payload, source);
  return observed;
}

/** Cooldown hanya menahan prompt; koin tetap dihitung. */
function recordGiftForCoinDrive(channelName, entry, source) {
  const contribution = coinDrive.recordGift(channelName, entry);
  const prompt = coinDrive.prompt(channelName, {
    username: contribution.username,
    kind: 'thankYou',
    tier: contribution.tier,
  });
  if (prompt.allowed) pushCommand(channelName, 'engagement', prompt.command.payload, source);
  return contribution;
}

/** Dipanggil oleh server/index.js saat connector TikTok LIVE menerima event. */
export function ingestLiveEvent(event = {}) {
  // Dedupe event replay/duplikat sebelum masuk antrian maupun log konsol.
  const recorded = liveFeed.ingest({ ...event, source: event.source ?? 'tiktok-live' });
  if (!recorded) return null;
  const { channel, type } = recorded;
  if (type === 'chat') {
    pushCommand(channel, 'chat', {
      username: recorded.username,
      nickname: recorded.nickname,
      avatar: recorded.avatar,
      comment: recorded.comment,
    }, 'tiktok-live');
    observeChatForCoinDrive(channel, recorded.username, 'tiktok-live');
    return null;
  }
  const item = giftQueues.enqueue(channel, recorded);
  pushCommand(channel, 'gift', {
    tier: item.tier,
    username: item.username,
    nickname: item.nickname,
    avatar: item.avatar,
    giftName: item.giftName,
    diamonds: item.diamonds,
    queueId: item.id,
  }, 'tiktok-live');
  recordGiftForCoinDrive(channel, {
    username: item.username,
    tier: item.tier,
    diamonds: item.diamonds,
  }, 'tiktok-live');
  return item;
}

/** Endpoint LOKAL-only tetap 200 agar UI bisa menampilkan placeholder. */
function sendUnsupported(res, brand) {
  send(res, 200, {
    ok: true,
    supported: false,
    target: brand.id,
    reason: 'brand.liveQueue=false',
  });
}

function send(res, status, payload) {
  const body = JSON.stringify(payload);
  res.statusCode = status;
  res.setHeader('Content-Type', 'application/json; charset=utf-8');
  res.setHeader('Cache-Control', 'no-store');
  res.end(body);
}

function readBody(req) {
  return new Promise((resolve, reject) => {
    const chunks = [];
    req.on('data', (chunk) => chunks.push(chunk));
    req.on('end', () => {
      const raw = Buffer.concat(chunks).toString('utf8');
      try {
        resolve(raw ? JSON.parse(raw) : {});
      } catch (error) {
        reject(error);
      }
    });
    req.on('error', reject);
  });
}

function makeQuote(body, brand, products) {
  const product = products.find((item) => item.id === body.productId) ?? products[0];
  const effectiveVariant = body.variant ?? product.variants?.[0] ?? 'EDT';
  const price = Object.hasOwn(body, 'price') ? body.price : (product.price ?? null);
  const id = `${brand.quotePrefix}-${Date.now().toString(36).toUpperCase()}-${Math.random().toString(36).slice(2, 6).toUpperCase()}`;
  const quote = {
    id,
    productId: product.id,
    product: body.name ?? product.fullName ?? product.name,
    name: body.name ?? product.name,
    variant: effectiveVariant,
    family: body.family ?? product.family,
    notes: body.notes ?? product.notes,
    price,
    priceNote: price === null
      ? 'Harga belum tersedia di katalog; silakan DM kak untuk harga resmi.'
      : 'Harga eceran referensi katalog — wajib diverifikasi sebelum transaksi.',
    cta: body.cta ?? 'QUOTE',
    userId: body.userId ?? 'guest',
    brand: brand.id,
    createdAt: new Date().toISOString(),
    url: `/quote/${id}?brand=${brand.id}`,
    description: body.description ?? '',
    bottle: body.bottle ?? null,
    qrUrl: body.qrUrl ?? null,
    orderUrl: body.orderUrl ?? null,
  };
  quotes.set(id, quote);
  if (quotes.size > 200) quotes.delete(quotes.keys().next().value);
  return quote;
}

/** Alias /alkaff/* memungkinkan satu server dipakai kedua brand saat dev. */
function normalizePath(path) {
  if (path.startsWith('/alkaff/api')) return path.slice('/alkaff'.length);
  if (path.startsWith('/alkaff/control')) return path.slice('/alkaff'.length);
  return path;
}

/**
 * @returns {Promise<boolean>} true bila request sudah ditangani.
 */
export async function handleApi(req, res, url) {
  const rawPath = url.pathname;
  const isControl = rawPath.startsWith('/control') || rawPath.startsWith('/alkaff/control');
  const isApi = rawPath.startsWith('/api/') || rawPath.startsWith('/alkaff/api/');
  if (!isControl && !isApi) return false;

  const brandId = rawPath.startsWith('/alkaff/')
    ? 'alkaff'
    : resolveBrandId({ search: url.search, hostname: String(req.headers.host ?? '').split(':')[0] });
  const brand = getBrand(brandId);
  const { products, themes } = loadCatalog(brand.id);
  const path = normalizePath(rawPath);

  if (path === '/api/health' && req.method === 'GET') {
    send(res, 200, {
      ok: true,
      service: `${brand.id}-scent-theater`,
      brand: brand.id,
      products: products.length,
      themes: themes.length,
      uptimeMs: Date.now() - startedAt,
      live: brand.id === 'lokal' ? getLiveStatus() : { enabled: false, connected: false },
    });
    return true;
  }

  if (path === '/api/capabilities' && req.method === 'GET') {
    send(res, 200, buildCapabilities(brand));
    return true;
  }

  if (path === '/api/catalog' && req.method === 'GET') {
    send(res, 200, {
      ok: true,
      brand: brand.id,
      provenance: catalogMeta(brand, products, themes),
      products,
      themes,
    });
    return true;
  }

  if (path.startsWith('/api/live/')) {
    if (brand.id !== 'lokal') {
      sendUnsupported(res, brand);
      return true;
    }
    if (path === '/api/live/status' && req.method === 'GET') {
      send(res, 200, { ok: true, live: getLiveStatus(), supported: true });
      return true;
    }
    if (path === '/api/live/start' && req.method === 'POST') {
      try {
        const body = await readBody(req);
        // onEvent eksplisit supaya event connector masuk feed/command/coin drive
        // walaupun start dipicu dari konsol, bukan dari boot server/index.js.
        const handle = startLive({
          username: body.username,
          channel: body.channel ?? 'live',
          signApiKey: body.signApiKey,
          onEvent: ingestLiveEvent,
        });
        const status = await handle.ready;
        if (status.reason === 'username tidak valid') {
          send(res, 400, { ok: false, error: 'Username tidak valid', live: getLiveStatus() });
          return true;
        }
        const live = getLiveStatus();
        const message = !live.enabled
          ? live.reason
          : live.connected ? 'LIVE terhubung' : 'LIVE diaktifkan; mencoba menyambung';
        send(res, 200, { ok: true, live, message });
      } catch {
        send(res, 400, { error: 'Body JSON tidak valid' });
      }
      return true;
    }
    if (path === '/api/live/stop' && req.method === 'POST') {
      const live = stopLive();
      send(res, 200, { ok: true, live, message: 'LIVE dihentikan' });
      return true;
    }
  }

  if (path.startsWith('/api/coin-drive/')) {
    if (brand.id !== 'lokal') {
      sendUnsupported(res, brand);
      return true;
    }
    if (path === '/api/coin-drive/state' && req.method === 'GET') {
      const channelName = url.searchParams.get('channel') ?? 'live';
      send(res, 200, { ok: true, ...coinDrive.state(channelName) });
      return true;
    }
    if (path === '/api/coin-drive/prompt' && req.method === 'POST') {
      try {
        const body = await readBody(req);
        const channelName = body.channel ?? 'live';
        const result = coinDrive.prompt(channelName, { username: body.username, kind: body.kind });
        if (!result.allowed) {
          send(res, 200, {
            ok: true,
            command: null,
            prompt: null,
            allowed: false,
            reason: result.reason,
          });
          return true;
        }
        const command = pushCommand(channelName, 'engagement', result.command.payload, brand.source);
        send(res, 200, { ok: true, command, prompt: result.prompt, allowed: true });
      } catch {
        send(res, 400, { error: 'Body JSON tidak valid' });
      }
      return true;
    }
  }

  if (path === '/api/recommendations' && req.method === 'GET') {
    const keyword = url.searchParams.get('keyword') ?? '';
    const result = matchProducts(keyword, products, themes);
    send(res, 200, {
      keyword,
      brand: brand.id,
      theme: result.theme
        ? { name: result.theme.theme, cta: result.theme.cta, notes: result.theme.notes, caveat: result.theme.caveat }
        : null,
      products: result.candidates.map(({ product, score }) => ({
        id: product.id,
        name: product.name,
        fullName: product.fullName,
        family: product.family,
        notes: product.notes,
        variants: product.variants,
        color: product.color,
        odoo: product.odoo ?? null,
        score,
      })),
    });
    return true;
  }

  if (path === '/api/quote' && req.method === 'POST') {
    try {
      send(res, 200, makeQuote(await readBody(req), brand, products));
    } catch {
      send(res, 400, { error: 'Body JSON tidak valid' });
    }
    return true;
  }

  if (path === '/api/namlah-qr' && req.method === 'POST') {
    try {
      const body = await readBody(req);
      const upstream = process.env.NAMLHA_QR_URL || 'https://namlah.lokal.or.id/api/qr';
      const headers = { 'Content-Type': 'application/json' };
      const cookie = process.env.NAMLHA_QR_COOKIE;
      const auth = process.env.NAMLHA_QR_AUTH;
      if (cookie) headers.Cookie = cookie;
      if (auth) headers.Authorization = auth;
      const upstreamRes = await fetch(upstream, { method: 'POST', headers, body: JSON.stringify(body) });
      const text = await upstreamRes.text();
      let data;
      try { data = JSON.parse(text); } catch { data = { ok: false, error: text.slice(0, 300) }; }
      send(res, upstreamRes.status, data);
    } catch (error) {
      send(res, 502, { ok: false, error: 'Gagal menghubungi API Namlah QR', detail: String(error) });
    }
    return true;
  }

  const quoteMatch = path.match(/^\/api\/quote\/([A-Za-z0-9-]+)$/);
  if (quoteMatch && req.method === 'GET') {
    const quote = quotes.get(quoteMatch[1]);
    if (!quote) send(res, 404, { error: 'Quotation tidak ditemukan' });
    else send(res, 200, quote);
    return true;
  }

  if (path === '/control' && req.method === 'POST') {
    try {
      const body = await readBody(req);
      const channelName = body.channel ?? 'live';
      const command = pushCommand(
        channelName,
        body.command ?? 'chat',
        body.payload ?? {},
        body.source ?? brand.source,
      );
      if (command.command === 'chat') {
        liveFeed.ingest({
          type: 'chat',
          channel: channelName,
          username: body.payload?.username,
          comment: body.payload?.comment,
          source: body.source ?? brand.source,
        });
        observeChatForCoinDrive(channelName, body.payload?.username, body.source ?? brand.source);
      }
      send(res, 200, { ok: true, command });
    } catch {
      send(res, 400, { error: 'Body JSON tidak valid' });
    }
    return true;
  }

  if (path === '/control' && req.method === 'GET') {
    const channel = getChannel(url.searchParams.get('channel') ?? 'live');
    const since = Number(url.searchParams.get('since') ?? 0);
    const commands = channel.commands.filter((command) => command.id > since);
    send(res, 200, { commands, cursor: commands.at(-1)?.id ?? since });
    return true;
  }

  if (path === '/control/state' && req.method === 'POST') {
    try {
      const body = await readBody(req);
      const channel = getChannel(body.channel ?? 'live');
      const incoming = body.state ?? body;
      const { channel: _ignored, state: _envelope, ...fields } = incoming;
      channel.state = { ...fields, updatedAt: Date.now() };
      send(res, 200, { ok: true });
    } catch {
      send(res, 400, { error: 'Body JSON tidak valid' });
    }
    return true;
  }

  if (path === '/control/state' && req.method === 'GET') {
    const channel = getChannel(url.searchParams.get('channel') ?? 'live');
    send(res, 200, channel.state);
    return true;
  }

  if (path === '/api/gift-queue' && req.method === 'GET') {
    send(res, 200, giftQueues.list(url.searchParams.get('channel') ?? 'live'));
    return true;
  }

  if (path === '/api/live-events' && req.method === 'GET') {
    send(res, 200, liveFeed.list(
      url.searchParams.get('channel') ?? 'live',
      Number(url.searchParams.get('since') ?? 0),
    ));
    return true;
  }

  // Simulasi dari tombol koin konsol. Bukan pembayaran dan bukan event TikTok asli.
  if (path === '/api/gift-queue' && req.method === 'POST') {
    try {
      const body = await readBody(req);
      const channelName = body.channel ?? 'live';
      const coins = Number(body.tier ?? body.coins ?? 1);
      const item = giftQueues.enqueue(channelName, {
        username: body.username ?? 'viewer_demo',
        nickname: body.nickname ?? '',
        avatar: body.avatar ?? '',
        giftName: body.giftName ?? `Simulasi ${coins} koin`,
        diamonds: DIAMONDS_FOR_COIN[coins] ?? Math.max(0, coins),
      });
      pushCommand(channelName, 'gift', {
        tier: item.tier,
        username: item.username,
        nickname: item.nickname,
        avatar: item.avatar,
        giftName: item.giftName,
        diamonds: item.diamonds,
        queueId: item.id,
      }, brand.source);
      liveFeed.ingest({
        type: 'gift',
        channel: channelName,
        username: item.username,
        nickname: item.nickname,
        avatar: item.avatar,
        giftName: item.giftName,
        diamonds: item.diamonds,
        source: brand.source,
      });
      recordGiftForCoinDrive(channelName, {
        username: item.username,
        tier: item.tier,
        diamonds: item.diamonds,
      }, brand.source);
      send(res, 200, { ok: true, item });
    } catch {
      send(res, 400, { error: 'Body JSON tidak valid' });
    }
    return true;
  }

  if (path === '/api/gift-queue/serve' && req.method === 'POST') {
    try {
      const body = await readBody(req);
      const served = giftQueues.serve(body.channel ?? 'live', body.id);
      if (!served) send(res, 404, { error: 'Antrian tidak ditemukan' });
      else {
        pushCommand(body.channel ?? 'live', 'serveGift', { id: served.id, tier: served.tier, username: served.username }, brand.source);
        send(res, 200, { ok: true, served });
      }
    } catch {
      send(res, 400, { error: 'Body JSON tidak valid' });
    }
    return true;
  }

  if (path === '/api/avatar' && req.method === 'GET') {
    const raw = url.searchParams.get('url') ?? '';
    let allowed = false;
    try {
      const target = new URL(raw);
      allowed = target.protocol === 'https:' && AVATAR_HOSTS.some(
        (host) => target.hostname === host.slice(1) || target.hostname.endsWith(host),
      );
    } catch {
      allowed = false;
    }
    if (!allowed) {
      send(res, 400, { error: 'URL avatar tidak diizinkan' });
      return true;
    }
    try {
      const upstream = await fetch(raw, { signal: AbortSignal.timeout(8000) });
      const type = upstream.headers.get('content-type') ?? '';
      if (!upstream.ok || !type.startsWith('image/')) {
        send(res, 502, { error: 'Gagal mengambil avatar' });
        return true;
      }
      const bytes = Buffer.from(await upstream.arrayBuffer());
      if (bytes.length > 2_000_000) {
        send(res, 413, { error: 'Avatar terlalu besar' });
        return true;
      }
      res.statusCode = 200;
      res.setHeader('Content-Type', type);
      res.setHeader('Cache-Control', 'public, max-age=3600');
      res.end(bytes);
    } catch {
      send(res, 502, { error: 'Gagal mengambil avatar' });
    }
    return true;
  }

  send(res, 404, { error: 'Endpoint tidak ditemukan' });
  return true;
}
