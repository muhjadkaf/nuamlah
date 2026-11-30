/**
 * Penyajian produksi: static build/Vite dist + API bus kontrol.
 * Jalankan: npm run build && npm start
 */

import { createServer } from 'node:http';
import { createReadStream, existsSync, statSync } from 'node:fs';
import { extname, join, normalize } from 'node:path';
import { fileURLToPath } from 'node:url';

import { handleApi, ingestLiveEvent } from './api.js';
import { startLive } from './tiktok-live.js';

const root = fileURLToPath(new URL('../dist/', import.meta.url));
const port = Number(process.env.PORT ?? 8089);

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.woff2': 'font/woff2',
  '.wasm': 'application/wasm',
  '.pck': 'application/octet-stream',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.png': 'image/png',
  '.hdr': 'application/octet-stream',
  '.bin': 'application/octet-stream',
  '.gltf': 'model/gltf+json',
  '.svg': 'image/svg+xml',
  '.ico': 'image/x-icon',
};

function resolveFile(pathname) {
  const clean = normalize(decodeURIComponent(pathname)).replace(/^([/\\]|\.\.[/\\])+/, '');
  let candidate = join(root, clean);
  // Direktori (mis. /godot/) melayani index.html di dalamnya.
  if (existsSync(candidate) && statSync(candidate).isDirectory()) candidate = join(candidate, 'index.html');
  if (candidate.startsWith(root) && existsSync(candidate) && statSync(candidate).isFile()) return candidate;
  if (pathname.startsWith('/quote/')) return join(root, 'quote.html');
  if (!extname(pathname)) return join(root, 'index.html');
  return null;
}

const server = createServer(async (req, res) => {
  const url = new URL(req.url ?? '/', 'http://localhost');
  try {
    const handled = await handleApi(req, res, url);
    if (handled) return;
  } catch (error) {
    res.statusCode = 500;
    res.end('API error');
    return;
  }

  const file = resolveFile(url.pathname === '/' ? '/index.html' : url.pathname);
  if (!file) {
    res.statusCode = 404;
    res.end('Not found');
    return;
  }
  res.statusCode = 200;
  res.setHeader('Content-Type', MIME[extname(file)] ?? 'application/octet-stream');
  // Aset sudah di-hash oleh Vite. Jangan simpan salinan lama di edge/CDN:
  // versi lama bisa balik ke origin yang sudah diperbarui dan mem-cache 404.
  res.setHeader('Cache-Control', 'no-store');
  createReadStream(file).pipe(res);
});

// Handle manager disimpan (bukan dibuang) agar siklus hidup connector bisa
// diganti/dihentikan lewat API tanpa restart proses.
let liveHandle = null;

server.listen(port, '0.0.0.0', () => {
  console.log(`LOKAL Scent Theater siap di http://localhost:${port}`);
  console.log('Theater: /  |  Konsol: /console.html  |  Quote: /quote/<id>');

  if (process.env.TIKTOK_LIVE_ENABLED === '1' && process.env.TIKTOK_USERNAME) {
    liveHandle = startLive({
      username: process.env.TIKTOK_USERNAME,
      channel: process.env.TIKTOK_CHANNEL ?? 'live',
      signApiKey: process.env.TIKTOK_SIGN_API_KEY,
      onEvent: ingestLiveEvent,
    });
    void liveHandle.ready.then((status) => {
      if (status.enabled) {
        const room = status.roomId ? ` (room ${status.roomId})` : '';
        console.log(`[tiktok-live] aktif untuk @${status.username}${room}`);
      } else {
        console.log(`[tiktok-live] nonaktif (${status.reason}) — pakai konsol simulasi`);
      }
    });
  } else {
    console.log('[tiktok-live] nonaktif — pakai konsol simulasi');
  }
});
