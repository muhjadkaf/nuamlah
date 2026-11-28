import test from 'node:test';
import assert from 'node:assert/strict';

import { COIN_TIERS, findCoinTier } from '../src/coin-tiers.js';

test('papan memuat lima paket koin sesuai alur LIVE', () => {
  assert.deepEqual(COIN_TIERS.map((tier) => tier.coins), [1, 2, 5, 10, 20]);
  for (const tier of COIN_TIERS) {
    assert.ok(tier.title && tier.detail && tier.effect, `paket ${tier.coins} tidak lengkap`);
  }
});

test('findCoinTier menerima angka atau string', () => {
  assert.equal(findCoinTier(5).title, 'Pilih bentuk botol');
  assert.equal(findCoinTier('20').title, 'Aroma khusus');
  assert.equal(findCoinTier(7), null);
});
