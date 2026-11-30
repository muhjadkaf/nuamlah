/**
 * Ambil bukti visual SOP peracikan theater dalam frame 9:16 (390×844).
 *
 * Contoh:
 *   node tools/capture-sop.mjs
 *   BASE_URL=https://scent.lokal.or.id CAPTURE_DIR=/tmp/opencode node tools/capture-sop.mjs
 *
 * Tool ini memakai Chromium headless, mengirim perintah `process` lalu
 * `processStage` untuk enam tahap, dan menyimpan satu PNG per tahap beserta
 * status DOM-nya. Cocok untuk verifikasi OBS/TikTok LIVE sebelum siaran.
 */
import { existsSync, mkdirSync } from 'node:fs';
import { join } from 'node:path';
import puppeteer from 'puppeteer-core';

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
const base = process.env.BASE_URL ?? 'http://127.0.0.1:8089';
const outputDir = process.env.CAPTURE_DIR ?? '/tmp/opencode';
const quality = process.env.QUALITY ?? 'low';
const executablePath = process.env.CHROME_PATH
  ?? ['/usr/bin/google-chrome', '/usr/bin/chromium'].find((path) => existsSync(path));

if (!executablePath) throw new Error('Chrome/Chromium tidak ditemukan. Set CHROME_PATH.');
mkdirSync(outputDir, { recursive: true });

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

try {
  const page = await browser.newPage();
  await page.setViewport({ width: 390, height: 844, deviceScaleFactor: 1 });
  page.setDefaultTimeout(30_000);
  page.setDefaultNavigationTimeout(60_000);
  const errors = [];
  page.on('pageerror', (error) => errors.push(`pageerror: ${error}`));
  page.on('console', (message) => {
    if (message.type() === 'error') errors.push(`console: ${message.text()}`);
  });

  const channel = `capture-${Date.now()}`;
  await page.goto(
    `${base}/?channel=${channel}&orientation=vertical&controls=1&quality=${quality}`,
    { waitUntil: 'domcontentloaded', timeout: 60_000 },
  );
  for (let attempt = 0; attempt < 300; attempt += 1) {
    const ready = await page.evaluate(() => Boolean(document.querySelector('[data-status]')));
    if (ready) break;
    await sleep(100);
  }

  const post = (command, payload) => page.evaluate(async ({ base, channel, command, payload }) => {
    const response = await fetch(`${base}/control`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ channel, command, payload, source: 'capture-sop' }),
      signal: AbortSignal.timeout(15_000),
    });
    if (!response.ok) throw new Error(`${command}: HTTP ${response.status}`);
  }, { base, channel, command, payload });

  async function waitStatus(needle, timeoutMs = 10_000) {
    const deadline = Date.now() + timeoutMs;
    let last = '';
    while (Date.now() < deadline) {
      last = await page.evaluate(() => document.querySelector('[data-status]')?.textContent.trim() ?? '');
      if (last.includes(needle)) return last;
      await sleep(100);
    }
    throw new Error(`status ${needle} tidak muncul; terakhir: ${last}`);
  }

  const stages = ['formula', 'dose', 'blend', 'macerate', 'filter', 'qc'];
  await post('process', { number: 12, username: 'visual_viewer' });
  await waitStatus('process-formula');

  const shots = [];
  for (const [index, name] of stages.entries()) {
    for (let attempt = 1; attempt <= 3; attempt += 1) {
      await post('processStage', { stage: index });
      try {
        await waitStatus(`process-${name}`);
        break;
      } catch (error) {
        if (attempt === 3) throw error;
      }
    }
    await sleep(900);
    const info = await page.evaluate(() => ({
      status: document.querySelector('[data-status]')?.textContent.trim(),
      sop: document.querySelector('[data-process-stage]')?.textContent.trim(),
      batch: document.querySelector('[data-batch]')?.textContent.trim(),
      aroma: document.querySelector('[data-aroma]')?.textContent.trim(),
      layout: document.querySelector('[data-layout]')?.textContent.trim(),
      canvas: (() => {
        const canvas = document.querySelector('canvas');
        return canvas ? { width: canvas.width, height: canvas.height } : null;
      })(),
    }));
    const path = join(outputDir, `sop-${String(index + 1).padStart(2, '0')}-${name}.png`);
    await page.screenshot({ path });
    shots.push({ name, path, ...info });
  }

  console.log(JSON.stringify({ base, outputDir, shots, errors }, null, 2));
  if (errors.length) process.exitCode = 1;
} finally {
  await browser.close();
}
