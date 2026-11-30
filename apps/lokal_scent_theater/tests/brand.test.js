import test from 'node:test';
import assert from 'node:assert/strict';

import { BRANDS, getBrand, resolveBrandId } from '../src/brand.js';

test('brand default tetap Lokal untuk menjaga perilaku lama', () => {
  assert.equal(resolveBrandId(), 'lokal');
  assert.equal(getBrand('tidak-ada').id, 'lokal');
});

test('hostname alkaf memilih brand Alkaff', () => {
  assert.equal(resolveBrandId({ hostname: 'alkaf.lokal.or.id' }), 'alkaff');
  assert.equal(resolveBrandId({ hostname: 'alkaff.lokal.or.id:443' }), 'alkaff');
  assert.equal(resolveBrandId({ hostname: 'scent.lokal.or.id' }), 'lokal');
});

test('query brand menang atas hostname', () => {
  assert.equal(resolveBrandId({ search: '?brand=lokal', hostname: 'alkaf.lokal.or.id' }), 'lokal');
  assert.equal(resolveBrandId({ search: '?brand=alkaff', hostname: 'scent.lokal.or.id' }), 'alkaff');
});

test('kontrak bus kedua brand berbeda sesuai host', () => {
  assert.equal(BRANDS.lokal.control, '/control');
  assert.equal(BRANDS.lokal.stateMode, 'nested');
  assert.equal(BRANDS.alkaff.control, '/alkaff/control');
  assert.equal(BRANDS.alkaff.api, '/alkaff/api');
  assert.equal(BRANDS.alkaff.stateMode, 'flat');
  assert.equal(BRANDS.alkaff.cursorStart, -1);
  assert.equal(BRANDS.lokal.liveQueue, true);
  assert.equal(BRANDS.alkaff.liveQueue, false);
});

test('judul konsol generic dan chip retro tersedia di Alkaff', () => {
  assert.equal(BRANDS.lokal.consoleTitle, 'Scent Live Console');
  assert.equal(BRANDS.alkaff.consoleTitle, 'Scent Live Console');
  assert.ok(BRANDS.alkaff.quickKeywords.includes('retro'));
});
