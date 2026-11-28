import test from 'node:test';
import assert from 'node:assert/strict';

import {
  coinsFromDiamonds,
  createGiftQueueStore,
  normalizeUser,
} from '../server/gift-queue.js';
import { normalizeChatEvent, normalizeGiftEvent } from '../server/tiktok-live.js';

test('diamonds dipetakan ke lima label koin simulasi', () => {
  const cases = [
    [0, 1], [9, 1], [10, 2], [49, 2], [50, 5],
    [199, 5], [200, 10], [999, 10], [1000, 20], [5000, 20],
  ];
  for (const [diamonds, coins] of cases) {
    assert.equal(coinsFromDiamonds(diamonds), coins, `${diamonds} diamonds`);
  }
  assert.equal(coinsFromDiamonds('80'), 5);
  assert.equal(coinsFromDiamonds(null), 1);
});

test('normalisasi user menerima format protobuf dan legacy', () => {
  assert.deepEqual(normalizeUser({
    idStr: '123',
    displayId: 'lokal_user',
    nickname: 'Kak Lokal',
    avatarLarge: { urlList: ['https://p16.tiktokcdn.com/a.webp'] },
  }), {
    id: '123',
    username: 'lokal_user',
    nickname: 'Kak Lokal',
    avatar: 'https://p16.tiktokcdn.com/a.webp',
  });

  const legacy = normalizeUser({
    userId: '456',
    uniqueId: 'viewer_legacy',
    nickname: 'Viewer',
    profilePictureUrl: 'https://p16.tiktokcdn.com/b.webp',
  });
  assert.equal(legacy.username, 'viewer_legacy');
  assert.equal(legacy.avatar, 'https://p16.tiktokcdn.com/b.webp');

  assert.equal(normalizeUser().username, 'viewer');
  assert.equal(normalizeUser().avatar, '');
});

test('antrian menyimpan, mengurutkan, dan melayani gift', () => {
  const store = createGiftQueueStore();
  store.enqueue('live', { username: 'a', diamonds: 5, giftName: 'Rose' });
  const b = store.enqueue('live', { username: 'b', diamonds: 250, giftName: 'Crown' });

  assert.deepEqual(store.list('live').queue.map((item) => item.username), ['a', 'b']);
  assert.deepEqual(store.list('live').queue.map((item) => item.tier), [1, 10]);
  assert.equal(store.list('other').queue.length, 0);

  const served = store.serve('live', b.id);
  assert.equal(served.username, 'b');
  assert.equal(served.status, 'served');
  assert.deepEqual(store.list('live').queue.map((item) => item.username), ['a']);
  assert.equal(store.list('live').served[0].id, b.id);
  assert.equal(store.serve('live', b.id), null);
});

test('chat event memakai username, nickname, dan avatar dari payload LIVE', () => {
  const event = normalizeChatEvent({
    user: {
      displayId: 'kopi_lover',
      nickname: 'Kopi Lover',
      avatarThumb: { urlList: ['https://p16.tiktokcdn.com/c.webp'] },
    },
    content: 'kopi dingin',
  });
  assert.equal(event.type, 'chat');
  assert.equal(event.username, 'kopi_lover');
  assert.equal(event.nickname, 'Kopi Lover');
  assert.equal(event.avatar, 'https://p16.tiktokcdn.com/c.webp');
  assert.equal(event.comment, 'kopi dingin');
  assert.equal(normalizeChatEvent({ content: '   ' }), null);
});

test('gift streak tidak dihitung dua kali', () => {
  const base = {
    gift: { name: 'Rose', type: 1, diamondCount: 10 },
    user: { displayId: 'streak_user' },
    repeatCount: 3,
  };
  assert.equal(normalizeGiftEvent({ ...base, repeatEnd: 0 }), null);
  const done = normalizeGiftEvent({ ...base, repeatEnd: 1 });
  assert.equal(done.username, 'streak_user');
  assert.equal(done.giftName, 'Rose');
  assert.equal(done.diamonds, 30);
  assert.equal(done.count, 3);
});

test('gift non-streak dan format legacy tetap masuk antrian', () => {
  const modern = normalizeGiftEvent({
    gift: { name: 'Crown', type: 0, diamondCount: 200 },
    user: { displayId: 'royal', avatarLarge: { urlList: ['https://p16.tiktokcdn.com/d.webp'] } },
  });
  assert.equal(modern.giftName, 'Crown');
  assert.equal(modern.avatar, 'https://p16.tiktokcdn.com/d.webp');
  assert.equal(modern.diamonds, 200);

  const legacy = normalizeGiftEvent({
    uniqueId: 'legacy_gift',
    profilePictureUrl: 'https://p16.tiktokcdn.com/e.webp',
    giftDetails: { giftName: 'Star', giftType: 0, diamondCount: 50 },
    repeatCount: 2,
  });
  assert.equal(legacy.username, 'legacy_gift');
  assert.equal(legacy.giftName, 'Star');
  assert.equal(legacy.diamonds, 100);
});
