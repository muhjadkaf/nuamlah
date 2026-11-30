import test, { after } from 'node:test';
import assert from 'node:assert/strict';
import { EventEmitter } from 'node:events';

import { handleApi } from '../server/api.js';
import {
  getLiveStatus,
  normalizeChatEvent,
  reconnectDelayForAttempt,
  setLiveConnectorLoader,
  setLiveLogger,
  startLive,
  stopLive,
} from '../server/tiktok-live.js';

const instances = [];

class FakeConnection {
  constructor(username, options) {
    this.username = username;
    this.options = options;
    this.handlers = new Map();
    this.disconnects = 0;
    instances.push(this);
  }

  on(event, handler) {
    this.handlers.set(event, handler);
    return this;
  }

  emit(event, payload) {
    this.handlers.get(event)?.(payload);
  }

  async connect() {
    return { roomId: 'room-42' };
  }

  async disconnect() {
    this.disconnects += 1;
  }
}

const fakeConnector = {
  TikTokLiveConnection: FakeConnection,
  WebcastEvent: { CHAT: 'chat', GIFT: 'gift' },
  ControlEvent: { ERROR: 'error', DISCONNECTED: 'disconnected' },
};

const logged = [];
const silentLogger = {
  log: (...parts) => logged.push(parts.join(' ')),
  warn: (...parts) => logged.push(parts.join(' ')),
  error: (...parts) => logged.push(parts.join(' ')),
};

const previousLoader = setLiveConnectorLoader(async () => fakeConnector);
const previousLogger = setLiveLogger(silentLogger);
after(() => {
  stopLive();
  setLiveConnectorLoader(previousLoader);
  setLiveLogger(previousLogger);
});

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
  return { status: res.statusCode, json: JSON.parse(res.body) };
}

test('startLive menormalkan username dan stopLive memutus koneksi', async () => {
  const events = [];
  const handle = startLive({
    username: '@akun_live',
    channel: 'live',
    signApiKey: 'rahasia-xyz',
    onEvent: (event) => events.push(event),
    logger: silentLogger,
  });
  const status = await handle.ready;

  assert.equal(status.enabled, true);
  assert.equal(status.connected, true);
  assert.equal(status.username, 'akun_live');
  assert.equal(getLiveStatus().roomId, 'room-42');

  const connection = instances.at(-1);
  assert.equal(connection.username, 'akun_live');
  assert.equal(connection.options.signApiKey, 'rahasia-xyz');

  connection.emit('chat', {
    common: { msgId: 'chat-1' },
    user: { displayId: 'viewer_baru' },
    content: 'halo',
  });
  connection.emit('gift', {
    msgId: 'gift-1',
    gift: { name: 'Rose', type: 0, diamondCount: 50 },
    user: { displayId: 'viewer_baru' },
  });

  assert.deepEqual(events.map((event) => event.eventId), ['chat-1', 'gift-1']);
  assert.equal(getLiveStatus().eventCount, 2);
  assert.ok(getLiveStatus().lastEventAt);

  const stopped = stopLive();
  assert.equal(stopped.enabled, false);
  assert.equal(stopped.connected, false);
  assert.equal(stopped.reason, 'dihentikan');
  assert.equal(connection.disconnects, 1, 'stopLive memanggil disconnect');

  connection.emit('chat', { msgId: 'chat-2', content: 'setelah stop' });
  assert.equal(getLiveStatus().eventCount, 2, 'event setelah stop tidak dihitung');
  assert.ok(!logged.join(' ').includes('rahasia-xyz'), 'signApiKey tidak boleh muncul di log');
  assert.ok(!JSON.stringify(getLiveStatus()).includes('rahasia-xyz'), 'signApiKey tidak boleh muncul di status');
});

test('username tidak valid ditolak tanpa menyambung', async () => {
  const before = instances.length;
  const handle = startLive({ username: '@nama dengan spasi', logger: silentLogger });
  const status = await handle.ready;
  assert.equal(status.enabled, false);
  assert.equal(status.reason, 'username tidak valid');
  assert.equal(instances.length, before);
});

test('eventId protobuf v3 dan backoff reconnect sesuai kontrak', () => {
  assert.equal(normalizeChatEvent({ common: { msgId: 'common-1' }, content: 'halo' }).eventId, 'common-1');
  assert.equal(normalizeChatEvent({ msgId: 'root-1', eventId: 'e-1', content: 'halo' }).eventId, 'root-1');
  assert.equal(normalizeChatEvent({ eventId: 'e-1', content: 'halo' }).eventId, 'e-1');
  assert.equal(normalizeChatEvent({ id: 'i-1', content: 'halo' }).eventId, 'i-1');

  assert.equal(reconnectDelayForAttempt(0, () => 0), 5000);
  assert.equal(reconnectDelayForAttempt(1, () => 0), 10000);
  assert.equal(reconnectDelayForAttempt(2, () => 0), 20000);
  assert.equal(reconnectDelayForAttempt(3, () => 0), 30000);
  assert.equal(reconnectDelayForAttempt(9, () => 0), 30000);
  assert.ok(reconnectDelayForAttempt(0, () => 0.5) > 5000, 'ada jitter kecil');
});

test('endpoint /api/live/start, /status, dan /stop lewat handleApi', async () => {
  const started = await request('/api/live/start', {
    method: 'POST',
    body: { username: '@live_user', channel: 'live', signApiKey: 'secret-key' },
  });
  assert.equal(started.status, 200);
  assert.equal(started.json.ok, true);
  assert.equal(started.json.live.enabled, true);
  assert.equal(started.json.live.username, 'live_user');
  assert.ok(!JSON.stringify(started.json).includes('secret-key'));

  const status = await request('/api/live/status?channel=live');
  assert.equal(status.json.ok, true);
  assert.equal(status.json.supported, true);
  assert.equal(status.json.live.connected, true);

  const stopped = await request('/api/live/stop', { method: 'POST', body: {} });
  assert.equal(stopped.status, 200);
  assert.equal(stopped.json.ok, true);
  assert.equal(stopped.json.live.enabled, false);
  assert.equal(stopped.json.live.reason, 'dihentikan');

  const alias = await request('/alkaff/api/live/status');
  assert.equal(alias.status, 200);
  assert.deepEqual(alias.json, {
    ok: true,
    supported: false,
    target: 'alkaff',
    reason: 'brand.liveQueue=false',
  });
  const aliasStart = await request('/alkaff/api/live/start', {
    method: 'POST',
    body: { username: 'live_user' },
  });
  assert.equal(aliasStart.status, 200);
  assert.equal(aliasStart.json.supported, false);
});

test('endpoint coin-drive state/prompt lewat handleApi', async () => {
  const channel = `coin-api-${Date.now()}`;
  const state = await request(`/api/coin-drive/state?channel=${channel}`);
  assert.equal(state.status, 200);
  assert.equal(state.json.ok, true);
  assert.equal(state.json.goal, 50);
  assert.equal(state.json.progress, 0);

  const prompt = await request('/api/coin-drive/prompt', {
    method: 'POST',
    body: { channel, username: 'prompt_user', kind: 'welcome' },
  });
  assert.equal(prompt.status, 200);
  assert.equal(prompt.json.allowed, true);
  assert.equal(prompt.json.command.command, 'engagement');
  assert.match(prompt.json.prompt, /Halo @prompt_user/);

  const again = await request('/api/coin-drive/prompt', {
    method: 'POST',
    body: { channel, username: 'prompt_user', kind: 'welcome' },
  });
  assert.equal(again.json.allowed, false);
  assert.equal(again.json.command, null);
  assert.equal(again.json.reason, 'cooldown');

  const alias = await request('/alkaff/api/coin-drive/state');
  assert.equal(alias.status, 200);
  assert.equal(alias.json.supported, false);
  assert.equal(alias.json.target, 'alkaff');
});

test('simulasi /control chat dan /api/gift-queue ikut mengisi coin drive', async () => {
  const channel = `sim-coin-${Date.now()}`;
  await request('/control', {
    method: 'POST',
    body: {
      channel,
      command: 'chat',
      payload: { username: 'sim_viewer', comment: 'halo dari simulasi' },
    },
  });

  const feed = await request(`/api/live-events?channel=${channel}`);
  assert.ok(feed.json.events.some((event) => event.type === 'viewer-new' && event.newViewers === 1));
  assert.equal(feed.json.stats.newViewers, 1);

  const bus = await request(`/control?channel=${channel}`);
  assert.ok(bus.json.commands.some((item) => (
    item.command === 'engagement' && item.payload.kind === 'welcome'
  )));

  await request('/api/gift-queue', {
    method: 'POST',
    body: { channel, username: 'sim_viewer', tier: 5 },
  });
  const state = await request(`/api/coin-drive/state?channel=${channel}`);
  assert.equal(state.json.progress, 5);
  assert.deepEqual(state.json.leaderboard, [{ username: 'sim_viewer', coins: 5, rank: 1 }]);

  const afterGift = await request(`/control?channel=${channel}`);
  assert.ok(afterGift.json.commands.some((item) => (
    item.command === 'engagement' && item.payload.kind === 'thankYou'
  )));
});
