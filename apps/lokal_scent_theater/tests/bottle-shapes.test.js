import test from 'node:test';
import assert from 'node:assert/strict';

import {
  EMPTY_SHAPE_COUNT,
  SHAPE_COUNT,
  SHAPE_FAMILIES,
  normalizeShapeNumber,
  parseBottleNumber,
  shapeForNumber,
} from '../src/bottle-shapes.js';

test('katalog memuat 50 desain kosong dan 100 desain total', () => {
  assert.equal(EMPTY_SHAPE_COUNT, 50);
  assert.equal(SHAPE_COUNT, 100);
  assert.equal(SHAPE_FAMILIES.length, 10);
});

test('normalizeShapeNumber membatasi nilai ke rentang 1–100', () => {
  assert.equal(normalizeShapeNumber(1), 1);
  assert.equal(normalizeShapeNumber(77), 77);
  assert.equal(normalizeShapeNumber(100), 100);
  assert.equal(normalizeShapeNumber(0), 1);
  assert.equal(normalizeShapeNumber(101), 100);
  assert.equal(normalizeShapeNumber('abc', 12), 12);
  assert.equal(normalizeShapeNumber(7.6), 8);
});

test('parseBottleNumber menerima angka polos dan awalan desain', () => {
  assert.equal(parseBottleNumber('12'), 12);
  assert.equal(parseBottleNumber(' 77 '), 77);
  assert.equal(parseBottleNumber('botol 5'), 5);
  assert.equal(parseBottleNumber('nomor #100'), 100);
  assert.equal(parseBottleNumber('desain 1'), 1);
  assert.equal(parseBottleNumber('kopi dingin'), null);
  assert.equal(parseBottleNumber('101'), null);
  assert.equal(parseBottleNumber('0'), null);
});

test('parseBottleNumber bisa dibatasi ke rak kosong 1–50', () => {
  assert.equal(parseBottleNumber('50', { max: EMPTY_SHAPE_COUNT }), 50);
  assert.equal(parseBottleNumber('51', { max: EMPTY_SHAPE_COUNT }), null);
});

test('shapeForNumber menghasilkan spesifikasi unik per nomor', () => {
  const first = shapeForNumber(1);
  const twelfth = shapeForNumber(12);
  const seventySeventh = shapeForNumber(77);
  assert.equal(first.number, 1);
  assert.equal(first.family, 'silinder');
  assert.equal(twelfth.family, 'kotak');
  assert.equal(seventySeventh.family, 'leher');
  assert.notEqual(first.name, twelfth.name);
  assert.ok(twelfth.width > 0 && twelfth.height > 0 && twelfth.labelZ > 0);
});
