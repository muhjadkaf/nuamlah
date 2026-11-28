import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

import { completeMix, createStore, getSession, setVariant, submitChat } from '../src/session.js';

const load = (name) => JSON.parse(readFileSync(new URL(`../data/${name}.json`, import.meta.url), 'utf8'));
const products = load('products');
const themes = load('themes');

function storeAt(start) {
  let clock = start;
  return {
    clock: () => clock,
    advance: (ms) => { clock += ms; },
    store: createStore({ now: () => clock }),
  };
}

test('alur lengkap Idle → WaitingChoice → Mixing → QuoteReady → DMCaptured', () => {
  const { store } = storeAt(0);
  const found = submitChat(store, { userId: 'viewer-1', comment: 'kopi', products, themes });
  assert.equal(found.kind, 'match');
  assert.equal(found.scene, 'scan');
  assert.equal(found.session.state, 'choice');
  assert.equal(found.candidates.length, 3);

  const chosen = submitChat(store, { userId: 'viewer-1', comment: '2', products, themes });
  assert.equal(chosen.kind, 'choice');
  assert.equal(chosen.scene, 'mix');
  assert.equal(chosen.product.id, 'ALK-L-023');
  assert.equal(chosen.variant, 'EDT');

  const mixed = completeMix(store, 'viewer-1');
  assert.equal(mixed.scene, 'result');
  assert.equal(mixed.session.state, 'quote');
  assert.equal(mixed.cta, 'COFFEE');

  const dm = submitChat(store, { userId: 'viewer-1', comment: 'DM QUOTE COFFEE', products, themes });
  assert.equal(dm.kind, 'dm');
  assert.equal(dm.session.state, 'dm');
});

test('TTL 60 detik habis dan sesi dihapus', () => {
  const { store, advance } = storeAt(1000);
  submitChat(store, { userId: 'viewer-2', comment: 'marbella', products, themes });
  advance(60_000);
  assert.equal(getSession(store, 'viewer-2'), null);
});

test('interaksi memperpanjang sesi 15 detik', () => {
  const { store, advance } = storeAt(1000);
  const first = submitChat(store, { userId: 'viewer-3', comment: 'marbella', products, themes });
  const original = first.session.expireAt;
  advance(50_000);
  submitChat(store, { userId: 'viewer-3', comment: '1', products, themes });
  const session = getSession(store, 'viewer-3');
  assert.ok(session.expireAt > original);
  assert.equal(session.state, 'mixing');
});

test('ganti produk di tengah sesi kembali ke WaitingChoice', () => {
  const { store } = storeAt(0);
  submitChat(store, { userId: 'viewer-4', comment: 'attar', products, themes });
  const changed = submitChat(store, { userId: 'viewer-4', comment: 'fruity', products, themes });
  assert.equal(changed.kind, 'match');
  assert.equal(changed.session.state, 'choice');
});

test('variant bisa diubah sebelum quotation', () => {
  const { store } = storeAt(0);
  submitChat(store, { userId: 'viewer-5', comment: 'marbella', products, themes });
  submitChat(store, { userId: 'viewer-5', comment: '1', products, themes });
  const updated = setVariant(store, 'viewer-5', 'EXTRAIT');
  assert.equal(updated.variant, 'EXTRAIT');
  assert.equal(completeMix(store, 'viewer-5').variant, 'EXTRAIT');
});
