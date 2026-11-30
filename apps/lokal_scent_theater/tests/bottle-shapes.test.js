import test from 'node:test';
import assert from 'node:assert/strict';

import {
  BOTTLE_MODELS,
  CAP_TYPES,
  DYE_PRESETS,
  EMPTY_SHAPE_COUNT,
  SHAPE_COUNT,
  SHAPE_FAMILIES,
  describeBottle,
  normalizeShapeNumber,
  parseBottleNumber,
  resolveDye,
  shapeForNumber,
} from '../src/bottle-shapes.js';

test('katalog memuat 50 model berbeda dan 100 desain total', () => {
  assert.equal(EMPTY_SHAPE_COUNT, 50);
  assert.equal(SHAPE_COUNT, 100);
  assert.equal(BOTTLE_MODELS.length, 50);
  assert.equal(SHAPE_FAMILIES.length, 10);
  assert.equal(Object.keys(CAP_TYPES).length, 8);
  assert.equal(DYE_PRESETS.length, 10);

  const names = new Set(BOTTLE_MODELS.map((model) => model.name));
  assert.equal(names.size, 50, 'nama model harus unik');

  const signatures = new Set(BOTTLE_MODELS.map((model) => [
    model.silhouette, model.capType, model.dye,
    model.width.toFixed(3), model.height.toFixed(3), model.depth.toFixed(3),
  ].join('|')));
  assert.equal(signatures.size, 50, 'silhouette/tutup/ukuran harus unik per model');

  const silhouettes = new Set(BOTTLE_MODELS.map((model) => model.silhouette));
  assert.ok(silhouettes.size >= 12, `silhouette hanya ${silhouettes.size} jenis`);

  const caps = new Set(BOTTLE_MODELS.map((model) => model.capType));
  assert.equal(caps.size, 8, 'delapan mekanisme tutup harus terpakai semua');
});

test('setiap model punya aroma, pewarna, dan petunjuk tutup', () => {
  for (const model of BOTTLE_MODELS) {
    assert.ok(model.aroma, model.name);
    assert.ok(model.smell, model.name);
    assert.ok(model.capHint, model.name);
    assert.ok(model.notes.top && model.notes.heart && model.notes.base, model.name);
    assert.match(model.liquid, /^#[0-9a-f]{6}$/i, model.name);
    assert.ok(model.labelZ > 0, model.name);
  }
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
  assert.equal(shapeForNumber(50).number, 50);
  assert.equal(shapeForNumber(100).number, 100);
});

test('resolveDye menerima id, kata kunci chat, dan heks', () => {
  assert.equal(resolveDye('rose')?.id, 'rose');
  assert.equal(resolveDye('warnanya hijau')?.id, 'emerald');
  assert.equal(resolveDye('#AABBCC')?.hex, '#aabbcc');
  assert.equal(resolveDye('tidak ada warnanya'), null);
  assert.equal(resolveDye(''), null);
});

test('describeBottle merangkum data untuk papan LED', () => {
  const info = describeBottle(3);
  assert.equal(info.number, 3);
  assert.equal(info.cap, 'magnetic');
  assert.equal(info.capLabel, 'Magnet');
  assert.ok(info.capHint);
  assert.ok(info.notes.top && info.notes.heart && info.notes.base);
  assert.ok(info.smell);
});
