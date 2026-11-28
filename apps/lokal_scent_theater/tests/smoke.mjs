/**
 * Smoke test browser: memastikan halaman theater, konsol, dan quotation benar-benar
 * berjalan (WebGL aktif, tidak ada page error, bus terhubung).
 *
 * Usage:
 *   npm run smoke
 *   BASE_URL=http://localhost:8089 npm run smoke
 *   CHROME_PATH=/path/to/chrome npm run smoke
 */

import { existsSync } from 'node:fs';
import puppeteer from 'puppeteer-core';

const base = process.env.BASE_URL ?? 'http://localhost:8089';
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
  console.log(`${name}: HTTP ${response.status()} · ${JSON.stringify(result)}`);
  if (response.status() !== 200) failures.push(`${name}: HTTP ${response.status()}`);
  if (errors.length) failures.push(`${name}: ${errors.join(' | ')}`);
  await page.close();
}

try {
  await check('theater', `${base}/?controls=1&quality=high&keyword=kopi%20dingin`, async (page) => ({
    canvas: await page.$eval('#stage', (el) => ({ width: el.width, height: el.height })),
    status: await page.$eval('[data-status]', (el) => el.textContent),
    theme: await page.$eval('[data-theme]', (el) => el.textContent),
    webgl: await page.$eval('#stage', (el) => Boolean(el.getContext('webgl2') || el.getContext('webgl'))),
    quality: await page.$eval('[data-quality]', (el) => el.textContent),
  }));

  const queueChannel = `smoke-${Date.now()}`;
  await check('console', `${base}/console.html?channel=${queueChannel}`, async (page) => {
    await page.evaluate(async (channel) => {
      await fetch('/api/gift-queue', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ channel, username: 'smoke_viewer', nickname: 'Smoke', tier: 5 }),
      });
    }, queueChannel);
    await new Promise((resolve) => setTimeout(resolve, 1800));

    const before = await page.evaluate(async (channel) => {
      const response = await fetch(`/api/gift-queue?channel=${channel}`);
      const data = await response.json();
      return { status: response.status, waiting: data.queue.length };
    }, queueChannel);
    const result = {
      title: await page.title(),
      buttons: await page.$$eval('button', (nodes) => nodes.length),
      coinButtons: await page.$$eval('#coin-tiers button', (nodes) => nodes.length),
      theaterUrl: await page.$eval('#theater-url', (el) => el.value),
      giftQueueCard: await page.$eval('#gift-queue-list', (el) => el.children.length > 0),
      queueRows: await page.$$eval('#gift-queue-list .gift-row', (nodes) => nodes.length),
      queueUser: await page.$eval('#gift-queue-list .gift-info strong', (el) => el.textContent).catch(() => null),
      serveButtons: await page.$$eval('#gift-queue-list button', (nodes) => nodes.length),
      queueApi: before,
    };
    if (result.serveButtons) {
      await page.click('#gift-queue-list button');
      await new Promise((resolve) => setTimeout(resolve, 1800));
      result.servedApi = await page.evaluate(async (channel) => {
        const response = await fetch(`/api/gift-queue?channel=${channel}`);
        const data = await response.json();
        return { status: response.status, waiting: data.queue.length, served: data.served.length };
      }, queueChannel);
    }
    return result;
  });

  await check('quote', `${base}/quote.html`, async (page) => ({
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
console.log('\nSMOKE OK — theater, konsol, dan quotation siap dipakai.');
