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
async function check(name, url, verify) {
  const page = await browser.newPage();
  await page.setViewport({ width: 1600, height: 900 });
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
    if (expectLiveQueue && result.liveIndicator?.hidden) failures.push('theater: indikator LIVE tersembunyi');
    if (!expectLiveQueue && !result.liveIndicator?.hidden) failures.push('theater: indikator LIVE harus disembunyikan');
    if (!result.bottleButton) failures.push('theater: tombol zoom botol tidak ada');
    if (result.bottleOverlay?.hidden) failures.push('theater: overlay zoom botol tidak aktif');
    if (!result.bottleOverlay?.user?.includes('smoke_viewer')) {
      failures.push('theater: label zoom tidak menampilkan username penonton');
    }
  }
  if (name === 'console' && result.mechanismSteps < 5) {
    failures.push('console: penjelasan mekanisme kurang lengkap');
  }
  if (name === 'console' && expectLiveQueue) {
    if (result.eventCardHidden) failures.push('console: panel event LIVE tersembunyi');
    if (!result.eventRows) failures.push('console: tidak ada baris event LIVE');
  }
  if (name === 'console' && !expectLiveQueue && !result.eventCardHidden) {
    failures.push('console: panel event LIVE harus disembunyikan');
  }
  if (errors.length) failures.push(`${name}: ${errors.join(' | ')}`);
  await page.close();
}

try {
  const controlPath = brand === 'alkaff' ? '/alkaff/control' : '/control';
  await check('theater', pageUrl('/', { controls: '1', quality: 'high', keyword }), async (page) => {
    // Set identitas penonton lalu zoom: label dan overlay harus mengikuti perintah bus.
    await page.evaluate(async (control) => {
      const post = (command, payload) => fetch(control, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ channel: 'live', command, payload, source: 'smoke' }),
      });
      await post('viewer', { username: 'smoke_viewer', avatar: '' });
      await post('bottle', {});
    }, controlPath);
    await new Promise((resolve) => setTimeout(resolve, 1500));
    return {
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
      liveIndicator: await page.$eval('#live-indicator', (el) => ({
        hidden: el.hidden,
        state: el.dataset.state,
        text: el.textContent.trim(),
      })),
    };
  });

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
      labelField: await page.$eval('#status-label', (el) => Boolean(el)),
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
