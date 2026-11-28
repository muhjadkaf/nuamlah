/**
 * API lokal untuk bus kontrol konsol ↔ theater dan quotation statis.
 * Node stdlib saja. Data disimpan in-memory; ini adalah fondasi demo/simulasi,
 * BUKAN integrasi TikTok dan BUKAN pengganti endpoint /internal/* yang diamankan.
 */

import { readFileSync } from 'node:fs';

import { matchProducts } from '../src/matcher.js';
import { createGiftQueueStore, DIAMONDS_FOR_COIN } from './gift-queue.js';
import { getLiveStatus } from './tiktok-live.js';

const products = JSON.parse(readFileSync(new URL('../data/products.json', import.meta.url), 'utf8'));
const themes = JSON.parse(readFileSync(new URL('../data/themes.json', import.meta.url), 'utf8'));
const startedAt = Date.now();
const channels = new Map();
const quotes = new Map();
const giftQueues = createGiftQueueStore();
const AVATAR_HOSTS = ['.tiktokcdn.com', '.tiktokcdn-us.com', '.byteimg.com', '.bytedance.com', '.tiktok.com'];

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

/** Dipanggil oleh server/index.js saat connector TikTok LIVE menerima event. */
export function ingestLiveEvent(event = {}) {
  const channel = event.channel ?? 'live';
  if (event.type === 'chat') {
    pushCommand(channel, 'chat', {
      username: event.username ?? 'viewer',
      nickname: event.nickname ?? '',
      avatar: event.avatar ?? '',
      comment: event.comment ?? '',
    }, 'tiktok-live');
    return null;
  }
  if (event.type === 'gift') {
    const item = giftQueues.enqueue(channel, event);
    pushCommand(channel, 'gift', {
      tier: item.tier,
      username: item.username,
      nickname: item.nickname,
      avatar: item.avatar,
      giftName: item.giftName,
      diamonds: item.diamonds,
      queueId: item.id,
    }, 'tiktok-live');
    return item;
  }
  return null;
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

function makeQuote({ productId, variant, userId, cta }) {
  const product = products.find((item) => item.id === productId) ?? products[0];
  const effectiveVariant = variant ?? product.variants?.[0] ?? 'EDT';
  const id = `LOK-${Date.now().toString(36).toUpperCase()}-${Math.random().toString(36).slice(2, 6).toUpperCase()}`;
  const quote = {
    id,
    productId: product.id,
    product: product.fullName,
    name: product.name,
    variant: effectiveVariant,
    family: product.family,
    notes: product.notes,
    price: product.price,
    priceNote: product.price === null
      ? 'Harga belum tersedia di katalog demo; silakan DM kak untuk harga resmi.'
      : 'Harga eceran referensi katalog — wajib diverifikasi sebelum transaksi.',
    cta: cta ?? 'QUOTE',
    userId: userId ?? 'guest',
    createdAt: new Date().toISOString(),
    url: `/quote/${id}`,
  };
  quotes.set(id, quote);
  if (quotes.size > 200) quotes.delete(quotes.keys().next().value);
  return quote;
}

/**
 * @returns {Promise<boolean>} true bila request sudah ditangani.
 */
export async function handleApi(req, res, url) {
  const path = url.pathname;
  const isControl = path.startsWith('/control');
  const isApi = path.startsWith('/api/');
  if (!isControl && !isApi) return false;

  if (path === '/api/health' && req.method === 'GET') {
    send(res, 200, {
      ok: true,
      service: 'lokal-scent-theater',
      products: products.length,
      themes: themes.length,
      uptimeMs: Date.now() - startedAt,
      live: getLiveStatus(),
    });
    return true;
  }

  if (path === '/api/recommendations' && req.method === 'GET') {
    const keyword = url.searchParams.get('keyword') ?? '';
    const result = matchProducts(keyword, products, themes);
    send(res, 200, {
      keyword,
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
        score,
      })),
    });
    return true;
  }

  if (path === '/api/quote' && req.method === 'POST') {
    try {
      const body = await readBody(req);
      send(res, 200, makeQuote(body));
    } catch {
      send(res, 400, { error: 'Body JSON tidak valid' });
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
      const command = pushCommand(
        body.channel ?? 'live',
        body.command ?? 'chat',
        body.payload ?? {},
        body.source ?? 'lokal-console',
      );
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
      channel.state = { ...body.state, updatedAt: Date.now() };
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
      }, 'lokal-console');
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
        pushCommand(body.channel ?? 'live', 'serveGift', { id: served.id, tier: served.tier, username: served.username }, 'lokal-console');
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
