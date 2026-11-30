import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

import { matchProducts, parseChoice } from '../src/matcher.js';
import { completeMix, createStore, submitChat } from '../src/session.js';

const load = (name) => JSON.parse(readFileSync(new URL(`../data/${name}`, import.meta.url), 'utf8'));
const products = load('alkaff/products.json');
const themes = load('alkaff/themes.json');

test('katalog Alkaff berasal dari CSV katalog Odoo dan siap dipakai matcher', () => {
  assert.ok(products.length > 100);
  assert.ok(themes.length >= 20);
  const required = ['id', 'name', 'fullName', 'aliases', 'family', 'notes', 'variants', 'price', 'color', 'liquid', 'accent'];
  for (const product of products) {
    for (const key of required) assert.ok(Object.hasOwn(product, key), `${product.id} kehilangan ${key}`);
    assert.deepEqual(Object.keys(product.notes).sort(), ['base', 'heart', 'top']);
  }
  for (const theme of themes) {
    assert.ok(theme.products.length > 0 && theme.products.length <= 3);
    for (const id of theme.products) assert.ok(products.some((item) => item.id === id), `${id} tidak ada di katalog`);
  }
});

test('tema katalog Alkaff menghasilkan tiga kandidat tanpa harga tersembunyi', () => {
  const result = matchProducts('kopi', products, themes);
  assert.equal(result.candidates.length, 3);
  assert.equal(result.theme.cta, 'COFFEE');
  assert.ok(result.candidates.every(({ product }) => Object.hasOwn(product, 'price')));
});

test('Retro Alkaff dikenali lewat keyword retro dan memakai SOP yang sama', () => {
  assert.equal(themes.length, 41);
  const retro = matchProducts('retro alkaff', products, themes);
  assert.equal(retro.theme.cta, 'RETRO');
  assert.equal(retro.theme.theme, 'Retro Alkaff');
  assert.equal(retro.candidates.length, 3);
  assert.deepEqual(retro.theme.products, ['ALK-P-006', 'SRT009', 'ESEN0009']);

  const store = createStore();
  const first = submitChat(store, { userId: 'viewer-retro', comment: 'retro', products, themes });
  assert.equal(first.kind, 'match');
  submitChat(store, { userId: 'viewer-retro', comment: '1', products, themes });
  const done = completeMix(store, 'viewer-retro');
  assert.equal(done.cta, 'RETRO');
});

test('alur penuh memakai produk katalog Alkaff', () => {
  const store = createStore();
  const first = submitChat(store, { userId: 'viewer-alkaff', comment: 'office', products, themes });
  assert.equal(first.kind, 'match');
  assert.equal(first.candidates.length, 3);

  const choice = submitChat(store, { userId: 'viewer-alkaff', comment: '2', products, themes });
  assert.equal(choice.kind, 'choice');
  assert.equal(choice.scene, 'mix');
  assert.equal(parseChoice('pilih 3'), 3);

  const done = completeMix(store, 'viewer-alkaff');
  assert.equal(done.scene, 'result');
  assert.equal(done.cta, 'OFFICE');
});
