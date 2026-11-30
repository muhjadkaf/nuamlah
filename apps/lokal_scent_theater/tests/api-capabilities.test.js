import test from 'node:test';
import assert from 'node:assert/strict';
import { EventEmitter } from 'node:events';

import { handleApi } from '../server/api.js';

function makeRes() {
  return {
    statusCode: 200,
    headers: {},
    body: undefined,
    setHeader(name, value) {
      this.headers[name.toLowerCase()] = value;
    },
    end(body) {
      this.body = body;
    },
  };
}

async function request(path, { method = 'GET', host = 'scent.lokal.or.id', body } = {}) {
  const url = new URL(path, 'http://localhost');
  const req = new EventEmitter();
  req.method = method;
  req.headers = { host };
  const res = makeRes();

  const pending = handleApi(req, res, url);
  if (body !== undefined) {
    process.nextTick(() => {
      req.emit('data', Buffer.from(JSON.stringify(body)));
      req.emit('end');
    });
  }
  const handled = await pending;
  assert.equal(handled, true, `route tidak ditangani: ${path}`);
  assert.equal(typeof res.body, 'string', `response kosong: ${path}`);
  return { status: res.statusCode, headers: res.headers, json: JSON.parse(res.body) };
}

const LIVE_ONLY_FEATURES = ['giftQueue', 'liveEvents', 'avatarProxy', 'liveConnector', 'liveQueue'];
const THEATER_COMMANDS = [
  'viewer', 'bottle', 'zoom', 'bottleExit', 'zoomOut', 'racks',
  'cameraZoomIn', 'cameraZoomOut', 'shape', 'previewBottle', 'fillBottle',
  'serveGift', 'engagement',
];

test('GET /api/capabilities menggambarkan brand Lokal dengan kontrak nested', async () => {
  const { status, headers, json } = await request('/api/capabilities');

  assert.equal(status, 200);
  assert.equal(headers['cache-control'], 'no-store');
  assert.equal(json.ok, true);
  assert.equal(json.brand, 'lokal');
  assert.equal(json.service, 'lokal-scent-theater');
  assert.equal(json.liveQueue, true);
  assert.deepEqual(json.contract, {
    state: 'nested',
    cursorStart: 0,
    controlPath: '/control',
    statePath: '/control/state',
  });
  assert.equal(json.contractState, 'nested');
  assert.equal(json.stateMode, 'nested');
  assert.equal(json.cursorStart, 0);

  for (const key of LIVE_ONLY_FEATURES) assert.equal(json.features[key], true, key);
  for (const key of ['chat', 'scene', 'coinTiers', 'bottleShapes', 'bottlePreview',
    'racks', 'zoom', 'quote', 'variant', 'catalog', 'batch', 'presets',
    'injection', 'shaking', 'dyeing', 'aromaBoard', 'capMechanisms', 'bottleModels50',
    'perfumeryProcess']) {
    assert.equal(json.features[key], true, key);
  }

  for (const command of THEATER_COMMANDS) assert.ok(json.commands.includes(command), command);
  for (const command of ['inject', 'shake', 'dye', 'cap', 'aroma', 'showcase',
    'process', 'processStage']) {
    assert.ok(json.commands.includes(command), command);
  }
  assert.deepEqual(json.scenes, [
    'boot', 'scan', 'mix', 'analyze', 'result', 'bottle', 'racks', 'inject', 'shake', 'process',
  ]);
  assert.equal(json.perfumeryProcess.standard, 'IFRA · GMP · ISO 22716');
  assert.equal(json.perfumeryProcess.batchGrams, 50);
  assert.deepEqual(json.perfumeryProcess.pyramid, { top: 22, heart: 38, base: 35, fix: 5 });
  assert.deepEqual(json.perfumeryProcess.stages.map((stage) => stage.id), [
    'formula', 'dose', 'blend', 'macerate', 'filter', 'qc',
  ]);
  assert.equal(
    json.perfumeryProcess.totalDurationMs,
    json.perfumeryProcess.stages.reduce((sum, stage) => sum + stage.durationMs, 0),
  );
  assert.deepEqual(json.coinTiers, [1, 2, 5, 10, 20]);
  assert.equal(json.shapeCount, 100);
  assert.equal(json.emptyRackCount, 50);
  assert.equal(json.bottleModelCount, 50);
  assert.equal(json.realBottleBaseCount, 10);
  assert.deepEqual(json.bottleFinishes, [
    { id: 'clear', label: 'Bening' },
    { id: 'matte', label: 'Matte' },
  ]);
  assert.deepEqual(json.capFinishes, [
    { id: 'black', label: 'Hitam' },
    { id: 'silver', label: 'Silver' },
    { id: 'silverRing', label: 'Silver + cincin' },
    { id: 'blackRim', label: 'Hitam tekstur + rim' },
  ]);
  assert.equal(json.capTypes.length, 8);
  assert.equal(json.dyePresets.length, 10);
  for (const { id, label, style, hint } of json.capTypes) {
    assert.ok(id && label && style && hint, `cap ${id}`);
  }
  for (const { id, label, hex } of json.dyePresets) {
    assert.ok(id && label && /^#[0-9a-f]{6}$/i.test(hex), `dye ${id}`);
  }
  assert.deepEqual(json.quality, ['auto', 'low', 'medium', 'high', 'ultra']);
  assert.deepEqual(json.orientations, ['auto', 'vertical', 'horizontal']);
  assert.deepEqual(json.limits, {
    commandsPerChannel: 200,
    liveEventsPerChannel: 80,
    giftQueue: 100,
    avatarBytes: 2_000_000,
    bodyBytes: 262_144,
  });
});

test('alias /alkaff/api/capabilities tetap flat dan menonaktifkan fitur LOKAL-only', async () => {
  const previousEnabled = process.env.TIKTOK_LIVE_ENABLED;
  const previousUsername = process.env.TIKTOK_USERNAME;
  process.env.TIKTOK_LIVE_ENABLED = '1';
  process.env.TIKTOK_USERNAME = 'viewer_demo';
  try {
    const { status, json } = await request('/alkaff/api/capabilities');
    assert.equal(status, 200);
    assert.equal(json.ok, true);
    assert.equal(json.brand, 'alkaff');
    assert.equal(json.service, 'alkaff-scent-theater');
    assert.equal(json.liveQueue, false);
    assert.deepEqual(json.contract, {
      state: 'flat',
      cursorStart: -1,
      controlPath: '/alkaff/control',
      statePath: '/alkaff/control/state',
    });
    assert.equal(json.contractState, 'flat');
    assert.equal(json.stateMode, 'flat');
    assert.equal(json.cursorStart, -1);
    for (const key of LIVE_ONLY_FEATURES) assert.equal(json.features[key], false, key);
    assert.equal(json.features.catalog, true);
    assert.equal(json.features.batch, true);
    assert.equal(json.features.presets, true);
    for (const command of THEATER_COMMANDS) assert.ok(json.commands.includes(command), command);
    assert.equal(json.shapeCount, 100);
    assert.equal(json.emptyRackCount, 50);

    // Brand dari ?brand= juga menentukan kapabilitas, bukan hanya prefix path.
    const viaQuery = await request('/api/capabilities?brand=alkaff');
    assert.equal(viaQuery.json.brand, 'alkaff');
    assert.equal(viaQuery.json.cursorStart, -1);
    assert.equal(viaQuery.json.features.liveConnector, false);
  } finally {
    if (previousEnabled === undefined) delete process.env.TIKTOK_LIVE_ENABLED;
    else process.env.TIKTOK_LIVE_ENABLED = previousEnabled;
    if (previousUsername === undefined) delete process.env.TIKTOK_USERNAME;
    else process.env.TIKTOK_USERNAME = previousUsername;
  }
});

test('katalog Alkaff mengumumkan provenansi snapshot Odoo', async () => {
  const catalog = await request('/alkaff/api/catalog');
  assert.equal(catalog.status, 200);
  assert.equal(catalog.json.brand, 'alkaff');
  assert.equal(catalog.json.provenance.type, 'odoo_import_snapshot');
  assert.equal(catalog.json.provenance.model, 'product.product');
  assert.equal(catalog.json.provenance.templateModel, 'product.template');
  assert.equal(catalog.json.provenance.productSource, 'toko-alkaf/data/katalog-alkaff-odoo/katalog_parfum_alkaff_odoo.csv');
  assert.equal(catalog.json.provenance.productCount, catalog.json.products.length);
  assert.equal(catalog.json.provenance.odooLinkedCount, catalog.json.products.length);
  assert.ok(catalog.json.products.every((item) => item.odoo?.defaultCode === item.id));

  const recommendations = await request('/alkaff/api/recommendations?keyword=kopi');
  assert.equal(recommendations.status, 200);
  assert.ok(recommendations.json.products.length > 0);
  assert.ok(recommendations.json.products.every((item) => item.odoo?.defaultCode));
});

test('endpoint lama tidak berubah perilakunya', async () => {
  const health = await request('/api/health');
  assert.equal(health.json.ok, true);
  assert.equal(health.json.brand, 'lokal');
  assert.equal(health.json.service, 'lokal-scent-theater');
  assert.equal(typeof health.json.products, 'number');
  assert.equal(typeof health.json.live.eventCount, 'number');
  assert.ok('lastEventAt' in health.json.live);

  const recommendations = await request('/api/recommendations?keyword=kopi');
  assert.equal(recommendations.json.keyword, 'kopi');
  assert.equal(recommendations.json.brand, 'lokal');
  assert.ok(Array.isArray(recommendations.json.products));

  const posted = await request('/control', {
    method: 'POST',
    body: {
      channel: 'capabilities-compat',
      source: 'compat-test',
      command: 'scene',
      payload: { scene: 'racks' },
    },
  });
  assert.equal(posted.json.ok, true);
  assert.equal(posted.json.command.command, 'scene');
  assert.equal(posted.json.command.source, 'compat-test');

  const polled = await request('/control?channel=capabilities-compat');
  assert.equal(polled.json.cursor, 1);
  assert.deepEqual(polled.json.commands.map((item) => item.command), ['scene']);

  const saved = await request('/control/state', {
    method: 'POST',
    body: {
      channel: 'capabilities-compat',
      state: { scene: 'racks', bottleShape: 12 },
    },
  });
  assert.equal(saved.json.ok, true);

  const state = await request('/control/state?channel=capabilities-compat');
  assert.equal(state.json.scene, 'racks');
  assert.equal(state.json.bottleShape, 12);
  assert.equal(typeof state.json.updatedAt, 'number');
});
