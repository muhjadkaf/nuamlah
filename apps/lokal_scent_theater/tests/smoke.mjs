/**
 * Smoke test browser: memastikan halaman theater, konsol, dan quotation benar-benar
 * berjalan (WebGL aktif, tidak ada page error, bus terhubung).
 *
 * Usage:
 *   npm run smoke
 *   BRAND=alkaff npm run smoke
 *   BASE_URL=http://localhost:8089 npm run smoke
 *   CHROME_PATH=/path/to/chrome npm run smoke
 */

import { existsSync } from 'node:fs';
import puppeteer from 'puppeteer-core';

const base = process.env.BASE_URL ?? 'http://localhost:8089';
const brand = (process.env.BRAND ?? 'lokal').toLowerCase() === 'alkaff' ? 'alkaff' : 'lokal';
const expectLiveQueue = brand === 'lokal'; // Alkaff sengaja tanpa connector/antrian gift TikTok.
const keyword = process.env.KEYWORD ?? (brand === 'alkaff' ? 'kopi' : 'kopi dingin');
const candidates = [
  process.env.CHROME_PATH,
  'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
  'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',
  '/usr/bin/google-chrome',
  '/usr/bin/chromium',
].filter(Boolean);
const executablePath = candidates.find((path) => existsSync(path));

if (!executablePath) {
  console.error('Chrome/Chromium tidak ditemukan. Set CHROME_PATH.');
  process.exit(1);
}

const browser = await puppeteer.launch({
  executablePath,
  headless: true,
  args: [
    '--no-sandbox',
    '--disable-dev-shm-usage',
    '--use-gl=angle',
    '--use-angle=swiftshader',
    '--enable-unsafe-swiftshader',
    '--window-size=1600,900',
  ],
});

function pageUrl(pathname, params = {}) {
  const url = new URL(pathname, base);
  for (const [key, value] of Object.entries(params)) url.searchParams.set(key, value);
  if (brand !== 'lokal') url.searchParams.set('brand', brand);
  return url.toString();
}

async function readBrand(page) {
  const wordmark = await page.$eval('[data-brand-wordmark]', (el) => el.textContent.trim())
    .catch(() => null);
  if (wordmark) return /alkaff/i.test(wordmark) ? 'alkaff' : 'lokal';
  return /alkaff/i.test(await page.title()) ? 'alkaff' : 'lokal';
}

const failures = [];
async function check(name, url, verify, viewport = { width: 1600, height: 900 }) {
  const page = await browser.newPage();
  await page.setViewport(viewport);
  const errors = [];
  page.on('pageerror', (error) => errors.push(String(error)));
  page.on('console', (message) => {
    if (message.type() === 'error') errors.push(message.text());
  });
  // Polling bus kontrol berjalan terus, jadi networkidle tidak reliable di sini.
  const response = await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 30_000 });
  await new Promise((resolve) => setTimeout(resolve, 3500));
  const result = await verify(page);
  console.log(`${name} [${brand}]: HTTP ${response.status()} · ${JSON.stringify(result)}`);
  if (response.status() !== 200) failures.push(`${name}: HTTP ${response.status()}`);
  if (result.brand !== brand) failures.push(`${name}: brand ${result.brand} ≠ ${brand}`);
  if (result.theaterUrl && !result.theaterUrl.includes(`brand=${brand}`)) {
    failures.push(`${name}: theater URL tidak memakai brand=${brand}`);
  }
  if (name === 'theater') {
    if (expectLiveQueue && !result.engagementBanner) failures.push('theater: overlay #engagement-banner tidak ada');
    if (expectLiveQueue && !result.coinGoal) failures.push('theater: panel #coin-goal tidak ada');
    if (expectLiveQueue && result.coinGoalHidden) failures.push('theater: panel #coin-goal tersembunyi');
    if (expectLiveQueue && result.liveIndicator?.hidden) failures.push('theater: indikator LIVE tersembunyi');
    if (!expectLiveQueue && !result.liveIndicator?.hidden) failures.push('theater: indikator LIVE harus disembunyikan');
    if (!result.bottleButton) failures.push('theater: tombol zoom botol tidak ada');
    if (result.bottleOverlay?.hidden) failures.push('theater: overlay zoom botol tidak aktif');
    if (!result.bottleOverlay?.user?.includes('smoke_viewer')) {
      failures.push('theater: label zoom tidak menampilkan username penonton');
    }
    if (result.shape !== '#12') failures.push(`theater: bentuk botol ${result.shape} ≠ #12`);
    if (!result.bottleOverlayShape?.includes('12')) {
      failures.push('theater: overlay zoom tidak menampilkan nomor desain 12');
    }
    if (!result.racksButton) failures.push('theater: tombol semua botol tidak ada');
    if (!result.layout?.includes('vertikal')) failures.push(`theater: layout ${result.layout} ≠ vertikal`);
    if (!result.sceneAfter?.includes('racks')) failures.push('theater: adegan racks tidak aktif');
    if (!(Number.parseFloat(result.cameraZoom) > 1)) failures.push('theater: zoom out tidak berubah');
  }
  if (name === 'console' && result.mechanismSteps < 8) {
    failures.push('console: penjelasan mekanisme kurang lengkap');
  }
  if (name === 'console' && (!result.shapeField || !result.bottlePreview || !result.bottleFill)) {
    failures.push('console: kontrol nomor botol tidak lengkap');
  }
  if (name === 'console' && (!result.layoutField || !result.zoomField)) {
    failures.push('console: status tata letak/zoom tidak ada');
  }
  if (name === 'console' && expectLiveQueue) {
    if (result.eventCardHidden) failures.push('console: panel event LIVE tersembunyi');
    if (!result.eventRows) failures.push('console: tidak ada baris event LIVE');
    if (!result.liveStart || !result.coinProgress || !result.copyCoinPrompt) {
      failures.push('console: kontrol akuisisi koin LIVE tidak lengkap');
    }
    if (!result.coinProgressText) failures.push('console: progress koin kosong setelah simulasi chat/koin');
  }
  if (name === 'console' && !expectLiveQueue && !result.eventCardHidden) {
    failures.push('console: panel event LIVE harus disembunyikan');
  }
  if (errors.length) failures.push(`${name}: ${errors.join(' | ')}`);
  await page.close();
}

try {
  const controlPath = brand === 'alkaff' ? '/alkaff/control' : '/control';
  await check('theater', pageUrl('/', {
    controls: '1', quality: 'high', keyword, orientation: 'vertical',
  }), async (page) => {
    // Set identitas penonton lalu zoom: label dan overlay harus mengikuti perintah bus.
    await page.evaluate(async (control) => {
      const post = (command, payload) => fetch(control, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ channel: 'live', command, payload, source: 'smoke' }),
      });
      await post('viewer', { username: 'smoke_viewer', avatar: '' });
      await post('shape', { number: 12, username: 'smoke_viewer' });
      await post('bottle', {});
    }, controlPath);
    await new Promise((resolve) => setTimeout(resolve, 1500));
    const before = {
      brand: await readBrand(page),
      canvas: await page.$eval('#stage', (el) => ({ width: el.width, height: el.height })),
      status: await page.$eval('[data-status]', (el) => el.textContent),
      theme: await page.$eval('[data-theme]', (el) => el.textContent),
      webgl: await page.$eval('#stage', (el) => Boolean(el.getContext('webgl2') || el.getContext('webgl'))),
      quality: await page.$eval('[data-quality]', (el) => el.textContent),
      bottleButton: await page.$eval('[data-scene="bottle"]', (el) => Boolean(el)),
      bottleOverlay: await page.$eval('#bottle-focus', (el) => ({
        hidden: el.hidden,
        user: el.querySelector('[data-bottle-user]').textContent.trim(),
      })),
      fill: await page.$eval('[data-fill]', (el) => el.textContent),
      shape: await page.$eval('[data-shape]', (el) => el.textContent.trim()),
      bottleOverlayShape: await page.$eval('#bottle-focus [data-bottle-shape]', (el) => el.textContent.trim()),
      liveIndicator: await page.$eval('#live-indicator', (el) => ({
        hidden: el.hidden,
        state: el.dataset.state,
        text: el.textContent.trim(),
      })),
      engagementBanner: await page.$eval('#engagement-banner', (el) => Boolean(el)),
      coinGoal: await page.$eval('#coin-goal', (el) => Boolean(el)),
      coinGoalHidden: await page.$eval('#coin-goal', (el) => el.hidden),
    };
    // Layout vertikal + adegan semua botol + zoom dolly harus aktif di viewport HP.
    await page.evaluate(async (control) => {
      const post = (command, payload) => fetch(control, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ channel: 'live', command, payload, source: 'smoke' }),
      });
      await post('scene', { scene: 'racks' });
      await post('cameraZoomOut', {});
    }, controlPath);
    await new Promise((resolve) => setTimeout(resolve, 1200));
    return {
      ...before,
      layout: await page.$eval('[data-layout]', (el) => el.textContent.trim()),
      sceneAfter: await page.$eval('[data-status]', (el) => el.textContent.trim()),
      cameraZoom: await page.$eval('[data-zoom]', (el) => el.textContent.trim()),
      racksButton: await page.$eval('[data-scene="racks"]', (el) => Boolean(el)),
    };
  }, { width: 390, height: 844 });

  const queueChannel = `smoke-${Date.now()}`;
  const apiBase = brand === 'alkaff' ? '/alkaff/api' : '/api';
  const liveQueue = expectLiveQueue;
  await check('console', pageUrl('/console.html', { channel: queueChannel }), async (page) => {
    if (liveQueue) {
      await page.evaluate(async ({ channel, api }) => {
        await fetch(`${api}/gift-queue`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ channel, username: 'smoke_viewer', nickname: 'Smoke', tier: 5 }),
        });
      }, { channel: queueChannel, api: apiBase });
      await new Promise((resolve) => setTimeout(resolve, 1800));
    }

    const before = liveQueue
      ? await page.evaluate(async ({ channel, api }) => {
        const response = await fetch(`${api}/gift-queue?channel=${encodeURIComponent(channel)}`);
        if (!response.ok) return { status: response.status, waiting: 0, skipped: true };
        const data = await response.json();
        return { status: response.status, waiting: data.queue.length };
      }, { channel: queueChannel, api: apiBase })
      : { status: 0, waiting: 0, skipped: true };

    if (liveQueue) {
      // Simulasi chat + koin sebelum membaca progress akuisisi.
      await page.evaluate(() => {
        document.querySelector('#chat-user').value = 'smoke_viewer';
        document.querySelector('#chat-comment').value = 'kopi dingin';
        document.querySelector('#chat-form').requestSubmit();
        document.querySelector('#coin-tiers button[data-gift="5"]')?.click();
      });
      await new Promise((resolve) => setTimeout(resolve, 1200));
    }

    const result = {
      brand: await readBrand(page),
      title: await page.title(),
      buttons: await page.$$eval('button', (nodes) => nodes.length),
      coinButtons: await page.$$eval('#coin-tiers button', (nodes) => nodes.length),
      theaterUrl: await page.$eval('#theater-url', (el) => el.value),
      giftQueueCard: await page.$eval('#gift-queue-list', (el) => el.children.length > 0),
      queueRows: await page.$$eval('#gift-queue-list .gift-row', (nodes) => nodes.length),
      queueUser: await page.$eval('#gift-queue-list .gift-info strong', (el) => el.textContent).catch(() => null),
      serveButtons: await page.$$eval('#gift-queue-list button', (nodes) => nodes.length),
      queueApi: before,
      eventCardHidden: await page.$eval('#live-events-card', (el) => el.hidden),
      eventRows: await page.$$eval('#live-event-list .event-row', (nodes) => nodes.length),
      eventStats: await page.$eval('#live-event-stats', (el) => el.textContent.trim()),
      mechanismSteps: await page.$$eval('#mechanism-card li', (nodes) => nodes.length),
      fillField: await page.$eval('#status-fill', (el) => Boolean(el)),
      shapeField: await page.$eval('#status-shape', (el) => Boolean(el)),
      bottleNumber: await page.$eval('#bottle-number', (el) => Number(el.value)),
      bottlePreview: await page.$eval('#bottle-preview', (el) => Boolean(el)),
      bottleFill: await page.$eval('#bottle-fill', (el) => Boolean(el)),
      labelField: await page.$eval('#status-label', (el) => Boolean(el)),
      layoutField: await page.$eval('#status-layout', (el) => Boolean(el)),
      zoomField: await page.$eval('#status-zoom', (el) => Boolean(el)),
      liveStart: await page.$eval('#live-start', (el) => Boolean(el)),
      coinProgress: await page.$eval('#coin-progress', (el) => Boolean(el)),
      coinProgressText: await page.$eval('#coin-progress', (el) => el.textContent.trim()),
      copyCoinPrompt: await page.$eval('#copy-coin-prompt', (el) => Boolean(el)),
    };
    if (liveQueue && before.status === 200 && result.serveButtons) {
      await page.evaluate(() => document.querySelector('#gift-queue-list button')?.click());
      await new Promise((resolve) => setTimeout(resolve, 1800));
      result.servedApi = await page.evaluate(async ({ channel, api }) => {
        const response = await fetch(`${api}/gift-queue?channel=${encodeURIComponent(channel)}`);
        const data = await response.json();
        return { status: response.status, waiting: data.queue.length, served: data.served.length };
      }, { channel: queueChannel, api: apiBase });
    }
    return result;
  });

  await check('quote', pageUrl('/quote.html'), async (page) => ({
    brand: await readBrand(page),
    title: await page.title(),
    heading: await page.$eval('#quote-name', (el) => el.textContent),
  }));
} finally {
  await browser.close();
}

if (failures.length) {
  console.error('\nSMOKE GAGAL:\n' + failures.join('\n'));
  process.exit(1);
}
console.log(`\nSMOKE OK — theater, konsol, dan quotation brand ${brand} siap dipakai.`);
