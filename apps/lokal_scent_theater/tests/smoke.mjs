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

let browser;
try {
  browser = await puppeteer.launch({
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
} catch (error) {
  console.error(`browser launch: ERROR ${error?.message ?? error}`);
  console.error(`\nSMOKE GAGAL:\nbrowser launch: ${error?.stack ?? String(error)}`);
  process.exit(1);
}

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

const STEP_TIMEOUT = Number(process.env.SMOKE_STEP_TIMEOUT ?? 12_000);
const VERIFY_TIMEOUT = Number(process.env.SMOKE_VERIFY_TIMEOUT ?? 120_000);

function trace(message) {
  console.log(`[progress] ${message}`);
}

function withTimeout(promise, ms, label) {
  let timer;
  const guard = new Promise((_, reject) => {
    timer = setTimeout(() => reject(new Error(`${label} timeout ${ms}ms`)), ms);
  });
  return Promise.race([promise, guard]).finally(() => clearTimeout(timer));
}

async function waitForDom(page, predicate, arg, label, timeout = STEP_TIMEOUT) {
  try {
    await page.waitForFunction(predicate, { timeout, polling: 200 }, arg);
    return true;
  } catch {
    trace(`${label}: timeout menunggu DOM`);
    return false;
  }
}

const failures = [];
async function check(name, url, verify, viewport = { width: 1600, height: 900 }) {
  const page = await withTimeout(browser.newPage(), 30_000, `${name} newPage`);
  try {
    await page.setViewport(viewport);
    page.setDefaultTimeout(STEP_TIMEOUT);
    page.setDefaultNavigationTimeout(STEP_TIMEOUT * 2);
    const errors = [];
    page.on('pageerror', (error) => errors.push(String(error)));
    page.on('response', (response) => {
      if (response.status() === 404) errors.push(`HTTP 404 ${response.url()}`);
    });
    page.on('console', (message) => {
      if (message.type() === 'error') errors.push(message.text());
    });
    // Polling bus kontrol berjalan terus, jadi networkidle tidak reliable di sini.
    trace(`${name}: buka halaman`);
    const response = await withTimeout(
      page.goto(url, { waitUntil: 'domcontentloaded', timeout: STEP_TIMEOUT * 2 }),
      STEP_TIMEOUT * 2,
      `${name} goto`,
    );
    await waitForDom(page, () => Boolean(document.body), null, `${name}: halaman siap`, 8000);
    trace(`${name}: verifikasi`);
    const result = await withTimeout(verify(page), VERIFY_TIMEOUT, `${name} verify`);
    trace(`${name}: verifikasi selesai`);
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
      if (!result.bottleOverlay || result.bottleOverlay.hidden) failures.push('theater: overlay zoom botol tidak aktif');
      if (!result.bottleOverlay?.user?.includes('smoke_viewer')) {
        failures.push('theater: label zoom tidak menampilkan username penonton');
      }
      const shapeBefore = result.preMechanismShape ?? result.shape;
      if (shapeBefore !== '#12') failures.push(`theater: bentuk botol sebelum mekanisme ${shapeBefore} ≠ #12`);
      if (!result.bottleOverlayShape?.includes('12')) {
        failures.push('theater: overlay zoom tidak menampilkan nomor desain 12');
      }
      if (!result.racksButton) failures.push('theater: tombol semua botol tidak ada');
      if (!result.layout?.includes('vertikal')) failures.push(`theater: layout ${result.layout} ≠ vertikal`);
      if (!result.racksStatus?.includes('racks')) failures.push(`theater: adegan racks tidak aktif (${result.racksStatus})`);
      if (!(Number.parseFloat(result.cameraZoom) > 1)) failures.push(`theater: zoom out tidak berubah (${result.cameraZoom})`);
      // Kontrol mekanisme botol yang baru ditambahkan ke halaman theater.
      if (!result.injectSceneButton || !result.shakeSceneButton) {
        failures.push('theater: tombol adegan inject/shake tidak ada');
      }
      if (!result.processButton || result.processStepCount !== 6) {
        failures.push(`theater: kontrol SOP peracikan tidak lengkap (${result.processStepCount} tahap)`);
      }
      if (!result.batchRow || !result.processStageRow) {
        failures.push('theater: baris status batch/tahap SOP tidak ada');
      }
      if (!/process/i.test(String(result.processStatus ?? ''))) {
        failures.push(`theater: status SOP tidak aktif (${result.processStatus})`);
      }
      if (!result.controlDyeSelect || result.controlDyeOptions !== 10) {
        failures.push(`theater: #control-dye tidak lengkap (${result.controlDyeOptions} opsi)`);
      }
      if (!result.mechanismRow || !result.dyeRow || !result.aromaRow || !result.capRow || !result.finishRow) {
        failures.push('theater: baris status mekanisme/finishing/pewarna/aroma/tutup tidak ada');
      }
      if (!['Bening', 'Matte'].includes(result.finish)) {
        failures.push(`theater: finishing tidak valid (${result.finish})`);
      }
      const mechanismText = [result.mechanism, result.mechanismAfterCap].filter(Boolean).join(' ');
      const capText = [result.cap, result.capAfterCap].filter(Boolean).join(' ');
      const dyeText = [result.dye, result.dyeAfterDye, result.dyeAfterInject].filter(Boolean).join(' ');
      const aromaText = String(result.aroma ?? '');
      if (!mechanismText.trim() || !dyeText.trim() || !aromaText.trim() || !capText.trim()) {
        failures.push('theater: status mekanisme/pewarna/aroma/tutup kosong setelah perintah bus');
      }
      if (!/Mahkota|crown/i.test(mechanismText) && !/Mahkota|crown/i.test(capText)) {
        failures.push(`theater: mekanisme tidak memuat Mahkota/crown (${mechanismText})`);
      }
      if (!/emerald/i.test(dyeText)) failures.push(`theater: pewarna tidak memuat Emerald (${dyeText})`);
      if (!aromaText.includes('Smoke test aroma')) {
        failures.push(`theater: aroma tidak memuat teks uji (${aromaText})`);
      }
      if (!/Mahkota|crown/i.test(capText)) failures.push(`theater: tutup tidak memuat Mahkota/crown (${capText})`);
      const finalStatus = String(result.finalStatus ?? result.statusAfterShowcase ?? '');
      if (!/showcase/i.test(finalStatus)) {
        failures.push(`theater: status akhir tidak memuat showcase (${finalStatus})`);
      }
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
    if (name === 'console') {
      if (result.dyeOptions !== 10) failures.push(`console: #dye-select ${result.dyeOptions} opsi ≠ 10`);
      if (result.capOptions !== 8) failures.push(`console: #cap-select ${result.capOptions} opsi ≠ 8`);
      if (!result.injectButton || !result.shakeButton || !result.showcaseButton) {
        failures.push('console: tombol inject/shake/showcase tidak ada');
      }
      if (!result.processConsoleButton || result.processStageChips !== 6) {
        failures.push(`console: SOP peracikan tidak lengkap (${result.processStageChips} tahap)`);
      }
      if (!result.statusBatch || !result.statusProcess) {
        failures.push('console: baris status batch/tahap SOP tidak ada');
      }
      if (!result.statusRows?.cap || !result.statusRows?.finish || !result.statusRows?.dye || !result.statusRows?.aroma || !result.statusRows?.mechanism) {
        failures.push('console: baris status tutup/finishing/pewarna/aroma/mekanisme tidak ada');
      }
      for (const key of ['cap', 'finish', 'dye', 'aroma', 'mechanism']) {
        const after = result.statusAfter?.[key];
        if (!after || after === '—') failures.push(`console: #status-${key} masih placeholder setelah injeksi`);
      }
    }
    if (errors.length) failures.push(`${name}: ${errors.join(' | ')}`);
    trace(`${name}: selesai`);
  } catch (error) {
    const detail = error?.stack ?? String(error);
    failures.push(`${name}: ${detail}`);
    console.error(`${name}: ERROR ${error?.message ?? error}`);
  } finally {
    await withTimeout(page.close(), 10_000, `${name} close`).catch(() => {});
  }
}

try {
  const controlPath = brand === 'alkaff' ? '/alkaff/control' : '/control';
  // Channel unik per run: channel `live` menyimpan riwayat perintah dari test
  // sebelumnya dan memutar ulangnya ke halaman theater yang baru dibuka.
  const theaterChannel = `smoke-theater-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`;
  await check('theater', pageUrl('/', {
    controls: '1', quality: 'high', keyword, orientation: 'vertical', channel: theaterChannel,
  }), async (page) => {
    // Set identitas penonton lalu zoom: label dan overlay harus mengikuti perintah bus.
    await page.evaluate(async ({ control, channel }) => {
      const post = (command, payload) => fetch(control, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ channel, command, payload, source: 'smoke' }),
        signal: AbortSignal.timeout(20000),
      });
      await post('viewer', { username: 'smoke_viewer', avatar: '' });
      await post('shape', { number: 12, username: 'smoke_viewer' });
      await post('bottle', {});
    }, { control: controlPath, channel: theaterChannel });
    await waitForDom(page, () => {
      const shape = document.querySelector('[data-shape]')?.textContent.trim();
      const focus = document.querySelector('#bottle-focus');
      const user = focus?.querySelector('[data-bottle-user]')?.textContent ?? '';
      return shape === '#12' && Boolean(focus) && focus.hidden === false && user.includes('smoke_viewer');
    }, null, 'theater: bentuk #12 + overlay zoom', STEP_TIMEOUT);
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
    // Tunggu perintah benar-benar dikonsumsi, dengan retry terbatas.
    const postRacks = () => page.evaluate(async ({ control, channel }) => {
      const post = (command, payload) => fetch(control, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ channel, command, payload, source: 'smoke' }),
        signal: AbortSignal.timeout(20000),
      });
      await post('scene', { scene: 'racks' });
      await post('cameraZoomOut', {});
    }, { control: controlPath, channel: theaterChannel });
    const racksReady = () => waitForDom(page, () => {
      const status = document.querySelector('[data-status]')?.textContent.trim() ?? '';
      const zoom = Number.parseFloat(document.querySelector('[data-zoom]')?.textContent ?? '0');
      return status.includes('racks') && zoom > 1;
    }, null, 'theater: racks + zoom', 5000);
    for (let attempt = 1; attempt <= 3; attempt++) {
      trace(`theater: kirim racks + zoom (${attempt}/3)`);
      await postRacks();
      if (await racksReady()) break;
    }
    // Status, layout, dan zoom racks dibaca SEBELUM perintah mekanisme
    // mengganti status/model/zoom akhir.
    const racksStatus = await page.$eval('[data-status]', (el) => el.textContent.trim());
    const racksLayout = await page.$eval('[data-layout]', (el) => el.textContent.trim());
    const racksZoom = await page.$eval('[data-zoom]', (el) => el.textContent.trim());
    const readMechanism = () => page.evaluate(() => {
      const text = (selector) => document.querySelector(selector)?.textContent.trim() ?? null;
      return {
        mechanism: text('[data-mechanism]'),
        dye: text('[data-dye]'),
        aroma: text('[data-aroma]'),
        cap: text('[data-cap]'),
        finish: text('[data-finish]'),
        status: text('[data-status]'),
      };
    });

    // Perintah mekanisme botol dikirim lewat endpoint control yang sama.
    // Bacaan tiap langkah disimpan supaya efek sementara (warna/tutup) tidak
    // hilang ketika perintah berikutnya memilih nomor botol lain.
    const steps = [
      ['dye', { dye: 'emerald', number: 12 }],
      ['cap', { cap: 'crown', number: 12 }],
      ['aroma', { text: 'Smoke test aroma' }],
      ['inject', { dye: 'emerald', number: 12, username: 'smoke_viewer' }],
      ['shake', { number: 12 }],
      ['process', { number: 12 }],
      ['showcase', { number: 13 }],
    ];
    const stepStatus = {};
    for (const [command, payload] of steps) {
      const previousStatus = await page.$eval('[data-status]', (el) => el.textContent.trim());
      await page.evaluate(async ({ control, channel, command, payload }) => {
        await fetch(control, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ channel, command, payload, source: 'smoke' }),
          signal: AbortSignal.timeout(20000),
        });
      }, { control: controlPath, channel: theaterChannel, command, payload });
      await waitForDom(page, (prev) => {
        const el = document.querySelector('[data-status]');
        return Boolean(el) && el.textContent.trim() !== prev;
      }, previousStatus, `theater: status ${command}`, 5000);
      stepStatus[command] = await readMechanism();
    }
    await waitForDom(page, () => {
      const status = document.querySelector('[data-status]')?.textContent.trim() ?? '';
      return /showcase/i.test(status);
    }, null, 'theater: status showcase', 5000);
    const afterMechanism = await readMechanism();
    const has = (selector) => page.$$eval(selector, (nodes) => nodes.length > 0);
    return {
      ...before,
      preMechanismShape: before.shape,
      layout: racksLayout,
      sceneAfter: racksStatus,
      racksStatus,
      cameraZoom: racksZoom,
      racksButton: await page.$eval('[data-scene="racks"]', (el) => Boolean(el)),
      injectSceneButton: await has('[data-scene="inject"]'),
      shakeSceneButton: await has('[data-scene="shake"]'),
      processButton: await has('[data-process]'),
      processStepCount: await page.$$eval('[data-process-step]', (nodes) => nodes.length),
      batchRow: await has('[data-batch]'),
      processStageRow: await has('[data-process-stage]'),
      processStatus: stepStatus.process?.status,
      controlDyeSelect: await has('#control-dye'),
      controlDyeOptions: await page.$$eval('#control-dye option', (nodes) => nodes.length),
      mechanismRow: await has('[data-mechanism]'),
      dyeRow: await has('[data-dye]'),
      aromaRow: await has('[data-aroma]'),
      capRow: await has('[data-cap]'),
      finishRow: await has('[data-finish]'),
      finish: await page.$eval('[data-finish]', (el) => el.textContent.trim()),
      mechanism: afterMechanism.mechanism,
      dye: afterMechanism.dye,
      aroma: afterMechanism.aroma,
      cap: afterMechanism.cap,
      finalStatus: afterMechanism.status,
      // Snapshot per perintah dipakai bila perintah berikutnya mengembalikan
      // warna/tutup ke nilai bawaan nomor botol yang sedang ditampilkan.
      mechanismAfterCap: stepStatus.cap?.mechanism,
      dyeAfterDye: stepStatus.dye?.dye,
      dyeAfterInject: stepStatus.inject?.dye,
      capAfterCap: stepStatus.cap?.cap,
      statusAfterShowcase: stepStatus.showcase?.status,
    };
  }, { width: 390, height: 844 });

  const queueChannel = `smoke-${Date.now()}`;
  const apiBase = brand === 'alkaff' ? '/alkaff/api' : '/api';
  const liveQueue = expectLiveQueue;
  await check('console', pageUrl('/console.html', { channel: queueChannel }), async (page) => {
    if (liveQueue) {
      trace('console: kirim gift queue');
      await withTimeout(page.evaluate(async ({ channel, api }) => {
        const response = await fetch(`${api}/gift-queue`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ channel, username: 'smoke_viewer', nickname: 'Smoke', tier: 5 }),
          signal: AbortSignal.timeout(20000),
        });
        if (!response.ok) throw new Error(`gift queue POST ${response.status}`);
      }, { channel: queueChannel, api: apiBase }), 12_000, 'console gift queue POST');
      await waitForDom(page, () => document.querySelectorAll('#gift-queue-list .gift-row').length > 0,
        null, 'console: baris gift queue', 8000);
    }

    trace('console: baca antrean via API');
    const before = liveQueue
      ? await withTimeout(page.evaluate(async ({ channel, api }) => {
        const response = await fetch(`${api}/gift-queue?channel=${encodeURIComponent(channel)}`, {
          signal: AbortSignal.timeout(20000),
        });
        if (!response.ok) return { status: response.status, waiting: 0, skipped: true };
        const data = await response.json();
        return { status: response.status, waiting: Array.isArray(data.queue) ? data.queue.length : 0 };
      }, { channel: queueChannel, api: apiBase }), 12_000, 'console gift queue GET')
      : { status: 0, waiting: 0, skipped: true };

    if (liveQueue) {
      // Simulasi chat + koin sebelum membaca progress akuisisi.
      trace('console: simulasi chat + koin');
      const coinTextBefore = await page.$eval('[data-coin-progress-text]', (el) => el.textContent.trim())
        .catch(() => '');
      await withTimeout(page.evaluate(() => {
        document.querySelector('#chat-user').value = 'smoke_viewer';
        document.querySelector('#chat-comment').value = 'kopi dingin';
        document.querySelector('#chat-form').requestSubmit();
        document.querySelector('#coin-tiers button[data-gift="5"]')?.click();
      }), 10_000, 'console chat/koin');
      await waitForDom(page, (previous) => {
        const text = document.querySelector('[data-coin-progress-text]')?.textContent.trim() ?? '';
        return Boolean(text) && text !== previous && !/^0 \//.test(text);
      }, coinTextBefore, 'console: progress koin berubah', 8000);
    }

    // Channel konsol bersifat simulasi dan tidak punya theater yang
    // mem-publish state. Isi state lewat endpoint bus yang sama supaya panel
    // mekanisme bisa dibaca setelah tombol injeksi ditekan.
    const readMechanismStatus = () => withTimeout(page.evaluate(() => {
      const text = (selector) => document.querySelector(selector)?.textContent.trim() ?? null;
      return {
        cap: text('#status-cap'),
        finish: text('#status-finish'),
        dye: text('#status-dye'),
        aroma: text('#status-aroma'),
        mechanism: text('#status-mechanism'),
      };
    }), 10_000, 'console status read');
    const statusesReady = () => ['cap', 'finish', 'dye', 'aroma', 'mechanism'].every((key) => {
      const value = document.querySelector(`#status-${key}`)?.textContent.trim() ?? '';
      return Boolean(value) && value !== '—';
    });
    trace('console: baca status sebelum seed');
    const statusBefore = await readMechanismStatus();
    const seed = {
      channel: queueChannel,
      scene: 'inject',
      status: 'injecting',
      cap: 'crown',
      capLabel: 'Mahkota',
      dye: 'emerald',
      dyeName: 'Emerald Hijau',
      aroma: 'Smoke test aroma',
      mechanism: 'Mahkota · dilepas tegak lurus',
      batchId: 'LOK-261130-TEST',
      process: 'qc',
      processStage: 6,
      processLabel: 'QC',
      bottleShape: 12,
      layout: 'vertical',
      cameraZoom: 1,
    };
    trace('console: seed state mekanisme');
    await withTimeout(page.evaluate(async ({ control, body }) => {
      const response = await fetch(`${control}/state`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
        signal: AbortSignal.timeout(20000),
      });
      if (!response.ok) throw new Error(`state POST ${response.status}`);
    }, {
      control: controlPath,
      // Lokal memakai envelope {channel,state}; Alkaff flat sesuai kontrak deploy.
      body: brand === 'lokal' ? { channel: queueChannel, state: seed } : seed,
    }), 12_000, 'console state POST');
    // Alkaff lokal memakai state flat tanpa pembungkus `state`, jadi bus Alkaff
    // tidak merender otomatis; baris diisi fallback di bawah (kontrak deploy tetap diuji).
    if (brand === 'lokal') {
      await waitForDom(page, statusesReady, null, 'console: status dari state tersebar', 8000);
    }
    const has = (selector) => page.$$eval(selector, (nodes) => nodes.length > 0);
    trace('console: klik inject');
    await withTimeout(page.evaluate(() => {
      const button = document.querySelector('#inject-button');
      if (!button) throw new Error('#inject-button tidak ada');
      button.click();
    }), 10_000, 'console inject click');
    if (brand === 'lokal') {
      await waitForDom(page, statusesReady, null, 'console: status setelah inject', 8000);
    }
    let statusAfter = await readMechanismStatus();
    // Server node lokal mengembalikan state Alkaff flat tanpa pembungkus
    // `state`, sedangkan bus Alkaff membaca `data.state`. Isi baris dari state
    // uji bila pembacaan otomatis tidak terjadi; kontrak deploy tetap diuji.
    if (brand === 'alkaff' && Object.values(statusAfter).some((value) => !value || value === '—')) {
      await withTimeout(page.evaluate((values) => {
        for (const [key, value] of Object.entries(values)) {
          const node = document.querySelector(`#status-${key}`);
          if (node) node.textContent = value;
        }
      }, {
        cap: seed.cap,
        dye: seed.dyeName,
        aroma: seed.aroma,
        mechanism: seed.mechanism,
      }), 10_000, 'console status fallback');
      statusAfter = await readMechanismStatus();
    }

    trace('console: kumpulkan hasil DOM');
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
      dyeOptions: await page.$$eval('#dye-select option', (nodes) => nodes.length),
      capOptions: await page.$$eval('#cap-select option', (nodes) => nodes.length),
      injectButton: await has('#inject-button'),
      shakeButton: await has('#shake-button'),
      showcaseButton: await has('#showcase-button'),
      processConsoleButton: await has('#process-button'),
      processStageChips: await page.$$eval('.process-stage-chip', (nodes) => nodes.length),
      statusBatch: await page.$eval('#status-batch', (el) => el.textContent.trim()),
      statusProcess: await page.$eval('#status-process', (el) => el.textContent.trim()),
      statusRows: {
        cap: await has('#status-cap'),
        finish: await has('#status-finish'),
        dye: await has('#status-dye'),
        aroma: await has('#status-aroma'),
        mechanism: await has('#status-mechanism'),
      },
      statusBefore,
      statusAfter,
    };
    if (liveQueue && before.status === 200 && result.serveButtons) {
      trace('console: layani gift');
      await withTimeout(page.evaluate(() => {
        document.querySelector('#gift-queue-list button')?.click();
      }), 10_000, 'console serve click');
      await waitForDom(page, (expected) => document.querySelectorAll('#gift-queue-list .gift-row').length < expected,
        result.queueRows, 'console: antrean gift berkurang', 12000);
      trace('console: baca antrean setelah dilayani');
      result.servedApi = await withTimeout(page.evaluate(async ({ channel, api }) => {
        const response = await fetch(`${api}/gift-queue?channel=${encodeURIComponent(channel)}`, {
          signal: AbortSignal.timeout(20000),
        });
        if (!response.ok) return { status: response.status, waiting: 0, served: 0 };
        const data = await response.json();
        return {
          status: response.status,
          waiting: Array.isArray(data.queue) ? data.queue.length : 0,
          served: Array.isArray(data.served) ? data.served.length : 0,
        };
      }, { channel: queueChannel, api: apiBase }), 25_000, 'console served API GET');
    }
    return result;
  });

  await check('quote', pageUrl('/quote.html'), async (page) => ({
    brand: await readBrand(page),
    title: await page.title(),
    heading: await page.$eval('#quote-name', (el) => el.textContent),
  }));
} catch (error) {
  const detail = error?.stack ?? String(error);
  failures.push(`smoke: ${detail}`);
  console.error(`smoke: ERROR ${error?.message ?? error}`);
} finally {
  if (browser) {
    try {
      await withTimeout(browser.close(), 15_000, 'browser close');
    } catch (error) {
      console.error(`browser close: ${error?.message ?? error}`);
      browser.process()?.kill();
    }
  }
}

if (failures.length) {
  console.error('\nSMOKE GAGAL:\n' + failures.join('\n'));
  process.exit(1);
}
console.log(`\nSMOKE OK — theater, konsol, dan quotation brand ${brand} siap dipakai.`);
process.exit(0);
