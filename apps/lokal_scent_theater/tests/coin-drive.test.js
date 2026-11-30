import test from 'node:test';
import assert from 'node:assert/strict';

import {
  createCoinDrive,
  formatCoinPrompt,
  PROMPT_KINDS,
} from '../server/coin-drive.js';

test('viewer baru hanya dihitung sekali per channel', () => {
  const drive = createCoinDrive({ now: () => 1000 });

  assert.deepEqual(drive.observeChat('live', 'viewer_baru'), {
    isNew: true,
    username: 'viewer_baru',
    newViewers: 1,
  });
  assert.equal(drive.observeChat('live', '@viewer_baru').isNew, false);
  assert.equal(drive.observeChat('live', 'viewer_lain').isNew, true);
  assert.equal(drive.state('live').newViewers, 2);
  assert.equal(drive.state('lain').newViewers, 0);
});

test('gift menaikkan progress, leaderboard, dan tidak melewati goal', () => {
  let clock = 2000;
  const drive = createCoinDrive({ goal: 10, now: () => clock });

  drive.recordGift('live', { username: 'royal', tier: 5, diamonds: 50 });
  drive.recordGift('live', { username: 'viewer', tier: 10, diamonds: 200 });
  drive.recordGift('live', { username: 'royal', tier: 1, diamonds: 5 });
  drive.recordGift('live', { username: 'late', tier: 20, diamonds: 1000 });

  const state = drive.state('live');
  assert.equal(state.goal, 10);
  assert.equal(state.progress, 10, 'progress di-cap sesuai goal');
  assert.equal(state.percent, 100);
  assert.deepEqual(state.leaderboard, [
    { username: 'late', coins: 20, rank: 1 },
    { username: 'viewer', coins: 10, rank: 2 },
    { username: 'royal', coins: 6, rank: 3 },
  ]);
  assert.match(state.prompt, /Rak 10\/10 terisi/);
  assert.equal(typeof state.updatedAt, 'number');
});

test('tier diturunkan dari diamonds bila tidak dikirim eksplisit', () => {
  const drive = createCoinDrive({ goal: 50, now: () => 3000 });
  const gift = drive.recordGift('live', { username: 'viewer', diamonds: 1000 });
  assert.equal(gift.tier, 20);
  assert.equal(drive.state('live').progress, 20);
});

test('cooldown 45 detik per username+kind, koin tetap masuk', () => {
  let clock = 4000;
  const drive = createCoinDrive({ promptCooldownMs: 45_000, now: () => clock });

  const welcome = drive.prompt('live', { username: 'viewer', kind: 'welcome' });
  assert.equal(welcome.allowed, true);
  assert.equal(welcome.command.command, 'engagement');
  assert.equal(welcome.command.payload.kind, 'welcome');
  assert.equal(welcome.prompt, formatCoinPrompt('welcome', { username: 'viewer' }));

  const cooldown = drive.prompt('live', { username: 'viewer', kind: 'welcome' });
  assert.equal(cooldown.allowed, false);
  assert.equal(cooldown.reason, 'cooldown');
  assert.equal(cooldown.command, null);

  const prompt = drive.prompt('live', { username: 'viewer', kind: 'coinPrompt' });
  assert.equal(prompt.allowed, true, 'cooldown welcome tidak memblokir kind lain');

  clock += 45_000;
  assert.equal(
    drive.prompt('live', { username: 'viewer', kind: 'welcome' }).allowed,
    false,
    'sapaan viewer baru cukup sekali walau cooldown lewat',
  );
  assert.equal(drive.prompt('live', { username: 'viewer', kind: 'coinPrompt' }).allowed, true);

  drive.recordGift('live', { username: 'viewer', tier: 5 });
  assert.equal(drive.prompt('live', { username: 'viewer', kind: 'thankYou' }).allowed, true);
  drive.recordGift('live', { username: 'viewer', tier: 5 });
  assert.equal(drive.prompt('live', { username: 'viewer', kind: 'thankYou' }).allowed, false);
  assert.equal(drive.state('live').progress, 10, 'cooldown tidak memotong koin');
});

test('keempat kind prompt mengikuti contoh kontrak', () => {
  const drive = createCoinDrive({ goal: 50, now: () => 5000 });
  assert.deepEqual(PROMPT_KINDS, ['welcome', 'coinPrompt', 'thankYou', 'goal']);
  assert.equal(
    drive.prompt('live', { username: 'viewer', kind: 'welcome' }).prompt,
    'Halo @viewer! Kirim 1/2/5/10/20 koin untuk bantu isi rak parfum.',
  );
  assert.equal(
    drive.prompt('live', { username: 'viewer', kind: 'coinPrompt' }).prompt,
    'Rak 0/50 terisi. Kirim koin 1 untuk preview botol #12, atau 5 koin untuk pilih bentuk.',
  );
  drive.recordGift('live', { username: 'viewer', tier: 5 });
  assert.equal(
    drive.prompt('live', { username: 'viewer', kind: 'thankYou' }).prompt,
    'Makasih @viewer! 5 koin masuk. Botol kamu masuk rak terisi.',
  );
  assert.equal(
    drive.prompt('live', { username: 'viewer', kind: 'goal' }).prompt,
    'Rak penuh! 50 koin terkumpul. Koin berikutnya jadi mode showcase.',
  );
});
