import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

import { findTheme, isQuoteIntent, matchProducts, normalize, parseChoice } from '../src/matcher.js';

const load = (name) => JSON.parse(readFileSync(new URL(`../data/${name}.json`, import.meta.url), 'utf8'));
const products = load('products');
const themes = load('themes');

test('normalisasi membuang tanda baca dan mengecilkan huruf', () => {
  assert.equal(normalize('  Marbella, Air Laut! '), 'marbella air laut');
});

test('10 keyword positif menghasilkan kandidat', () => {
  const keywords = [
    'kopi dingin', 'office', 'segar', 'marbella', 'night',
    'hadiah', 'urban', 'attar', 'racik', 'fruity',
  ];
  for (const keyword of keywords) {
    const result = matchProducts(keyword, products, themes);
    assert.ok(result.candidates.length > 0, `tidak ada kandidat untuk ${keyword}`);
    assert.ok(result.candidates.length <= 3, `kandidat lebih dari tiga untuk ${keyword}`);
  }
});

test('5 keyword negatif tidak menghasilkan kandidat', () => {
  for (const keyword of ['xyzq', 'halo kak', '12345', '', '???']) {
    const result = matchProducts(keyword, products, themes);
    assert.equal(result.candidates.length, 0, `kandidat tak terduga untuk ${keyword}`);
  }
});

test('tema kopi memetakan ke tiga produk gourmand', () => {
  const result = matchProducts('kopi dingin', products, themes);
  assert.equal(result.theme.cta, 'COFFEE');
  assert.deepEqual(result.candidates.map(({ product }) => product.id), [
    'ALK-L-004', 'ALK-L-023', 'ALK-L-043',
  ]);
});

test('fuzzy ringan menemukan nama yang salah ketik', () => {
  const result = matchProducts('marbelaa', products, themes);
  assert.equal(result.candidates[0].product.id, 'ALK-L-001');
});

test('pilihan 1/2/3 dan niat QUOTE dikenali', () => {
  assert.equal(parseChoice('2'), 2);
  assert.equal(parseChoice('pilih 3'), 3);
  assert.equal(parseChoice('kopi'), null);
  assert.equal(isQuoteIntent('DM QUOTE COFFEE'), true);
  assert.equal(isQuoteIntent('kopi dingin'), false);
});

test('findTheme memakai alias', () => {
  assert.equal(findTheme('kado', themes).cta, 'GIFT');
  assert.equal(findTheme('tidak ada', themes), null);
});
