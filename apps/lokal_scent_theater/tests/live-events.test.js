import test from 'node:test';
import assert from 'node:assert/strict';

import { createLiveEventFeed } from '../server/live-events.js';
import { handleApi, ingestLiveEvent } from '../server/api.js';

test('event duplikat ditolak berdasarkan id, lalu berdasarkan sidik jari', () => {
  let clock = 1000;
  const feed = createLiveEventFeed({ now: () => clock });
  const base = { type: 'chat', channel: 'dedupe', username: 'viewer', comment: 'kopi dingin', eventId: 'msg-1' };

  assert.ok(feed.ingest(base));
  assert.equal(feed.ingest({ ...base, comment: ' Beda ' }), null, 'id yang sama tetap duplikat');
  clock += 300;
  assert.equal(feed.ingest({ ...base, eventId: 'msg-2' }), null, 'chat identik dalam jendela singkat duplikat');
  clock += 800;
  assert.ok(feed.ingest({ ...base, eventId: 'msg-3' }), 'setelah jendela berlalu diterima lagi');
  assert.equal(feed.list('dedupe').stats.received, 2);
});

test('gift dicatat dengan tier, diamonds, dan sumber yang berbeda', () => {
  const feed = createLiveEventFeed({ now: () => 5000 });
  const gift = {
    type: 'gift', channel: 'gifts', username: 'royal', giftName: 'Crown',
    diamonds: 250, count: 1, source: 'tiktok-live',
  };
  const item = feed.ingest(gift);
  assert.equal(item.tier, 10);
  assert.equal(item.diamonds, 250);
  assert.equal(item.channel, 'gifts');

  const simulated = feed.ingest({ ...gift, source: 'lokal-live-console' });
  assert.ok(simulated, 'sumber berbeda bukan duplikat');
  assert.equal(simulated.source, 'lokal-live-console');

  const stats = feed.list('gifts').stats;
  assert.deepEqual(
    { received: stats.received, gifts: stats.gifts, diamonds: stats.diamonds },
    { received: 2, gifts: 2, diamonds: 500 },
  );
});

test('log dibatasi dan cursor hanya mengembalikan event baru', () => {
  const feed = createLiveEventFeed({ now: () => 7000, maxEvents: 3 });
  for (let index = 0; index < 5; index += 1) {
    feed.ingest({ type: 'chat', channel: 'cursor', username: 'viewer', comment: `pesan ${index}` });
  }
  const first = feed.list('cursor');
  assert.equal(first.buffered, 3);
  assert.deepEqual(first.events.map((item) => item.id), [3, 4, 5]);
  assert.equal(first.cursor, 5);
  assert.equal(first.stats.received, 5);
  assert.deepEqual(feed.list('cursor', 3).events.map((item) => item.id), [4, 5]);
});

function mockResponse() {
  return {
    statusCode: 0,
    body: '',
    setHeader() {},
    end(body) { this.body = body; },
  };
}

test('ingestLiveEvent dan endpoint /api/live-events memakai feed yang sama', async () => {
  const channel = `feed-api-${Date.now()}`;
  const event = {
    type: 'gift', channel, username: 'api_viewer', giftName: 'Rose',
    diamonds: 50, count: 1, eventId: `api-${Date.now()}`,
  };
  assert.ok(ingestLiveEvent(event));
  assert.equal(ingestLiveEvent(event), null, 'replay tidak masuk antrian dua kali');

  const res = mockResponse();
  const handled = await handleApi(
    { method: 'GET', headers: { host: 'localhost' } },
    res,
    new URL(`http://localhost/api/live-events?channel=${channel}`),
  );
  assert.equal(handled, true);
  const payload = JSON.parse(res.body);
  assert.equal(payload.stats.gifts, 1);
  assert.equal(payload.events.length, 1);
  assert.equal(payload.events[0].username, 'api_viewer');
});
