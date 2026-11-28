/**
 * API lokal untuk bus kontrol konsol ↔ theater dan quotation statis.
 * Node stdlib saja. Data disimpan in-memory; ini adalah fondasi demo/simulasi,
 * BUKAN integrasi TikTok dan BUKAN pengganti endpoint /internal/* yang diamankan.
 */

import { readFileSync } from 'node:fs';

import { matchProducts } from '../src/matcher.js';

const products = JSON.parse(readFileSync(new URL('../data/products.json', import.meta.url), 'utf8'));
const themes = JSON.parse(readFileSync(new URL('../data/themes.json', import.meta.url), 'utf8'));
const startedAt = Date.now();
const channels = new Map();
const quotes = new Map();

function getChannel(name = 'live') {
  if (!channels.has(name)) channels.set(name, { commands: [], state: {}, nextId: 1 });
  return channels.get(name);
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
    send(res, 200, { ok: true, service: 'lokal-scent-theater', products: products.length, themes: themes.length, uptimeMs: Date.now() - startedAt });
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
      const channel = getChannel(body.channel ?? 'live');
      const command = {
        id: channel.nextId++,
        source: body.source ?? 'lokal-console',
        command: body.command ?? 'chat',
        payload: body.payload ?? {},
        ts: Date.now(),
      };
      channel.commands.push(command);
      if (channel.commands.length > 200) channel.commands.shift();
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

  send(res, 404, { error: 'Endpoint tidak ditemukan' });
  return true;
}
