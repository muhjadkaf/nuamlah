import test from 'node:test';
import assert from 'node:assert/strict';

import {
  BOTTLE_FINISHES,
  BOTTLE_MODELS,
  CAP_FINISHES,
  CAP_TYPES,
  DYE_PRESETS,
  EMPTY_SHAPE_COUNT,
  REAL_BOTTLE_BASES,
  SHAPE_COUNT,
  SHAPE_FAMILIES,
  describeBottle,
  normalizeShapeNumber,
  parseBottleNumber,
  resolveDye,
  shapeForNumber,
} from '../src/bottle-shapes.js';

test('katalog 50 SKU hanya berasal dari sepuluh botol asli', () => {
  assert.equal(EMPTY_SHAPE_COUNT, 50);
  assert.equal(SHAPE_COUNT, 100);
  assert.equal(BOTTLE_MODELS.length, 50);
  assert.equal(REAL_BOTTLE_BASES.length, 10);
  assert.equal(SHAPE_FAMILIES.length, 10);
  assert.equal(BOTTLE_FINISHES.length, 2);
  assert.equal(CAP_FINISHES.length, 4);
  assert.equal(Object.keys(CAP_TYPES).length, 8);
  assert.equal(DYE_PRESETS.length, 10);

  const names = new Set(BOTTLE_MODELS.map((model) => model.name));
  assert.equal(names.size, 50, 'nama model harus unik');

  const signatures = new Set(BOTTLE_MODELS.map((model) => [
    model.silhouette, model.capFinish, model.dye, model.finish,
    model.width.toFixed(3), model.height.toFixed(3), model.depth.toFixed(3),
  ].join('|')));
  assert.equal(signatures.size, 50, 'kombinasi asli/ukuran harus unik per model');

  const silhouettes = new Set(BOTTLE_MODELS.map((model) => model.silhouette));
  assert.deepEqual([...silhouettes].sort(), [
    'bevelRect', 'cylinder', 'diamond', 'facetedTall',
    'frameSquare', 'frameTall', 'squircle',
  ]);

  const bases = new Set(BOTTLE_MODELS.map((model) => model.baseId));
  assert.deepEqual([...bases].sort(), REAL_BOTTLE_BASES.map((base) => base.id).sort());

  const finishes = new Set(BOTTLE_MODELS.map((model) => model.finish));
  assert.deepEqual([...finishes].sort(), ['clear', 'matte']);

  const capFinishes = new Set(BOTTLE_MODELS.map((model) => model.capFinish));
  assert.deepEqual([...capFinishes].sort(), ['black', 'blackRim', 'silver', 'silverRing']);

  const caps = new Set(BOTTLE_MODELS.map((model) => model.capType));
  assert.equal(caps.size, 8, 'delapan gaya animasi tutup tetap terpakai');
});

test('setiap model punya aroma, pewarna, dan petunjuk tutup', () => {
  for (const model of BOTTLE_MODELS) {
    assert.ok(model.aroma, model.name);
    assert.ok(model.smell, model.name);
    assert.ok(model.capHint, model.name);
    assert.ok(['clear', 'matte'].includes(model.finish), model.name);
    assert.ok(['black', 'blackRim', 'silver', 'silverRing'].includes(model.capFinish), model.name);
    assert.ok(REAL_BOTTLE_BASES.some((base) => base.id === model.baseId), model.name);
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
  assert.equal(first.baseId, 'diamond');
  assert.equal(first.finish, 'clear');
  assert.equal(twelfth.baseId, 'squircleClear');
  assert.equal(seventySeventh.baseId, 'bevelRect');
  assert.ok([...REAL_BOTTLE_BASES].some((base) => base.id === seventySeventh.baseId));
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
  assert.equal(info.cap, shapeForNumber(3).capType);
  assert.equal(info.capLabel, shapeForNumber(3).capLabel);
  assert.equal(info.finish, shapeForNumber(3).finish);
  assert.equal(info.capFinish, shapeForNumber(3).capFinish);
  assert.ok(info.capHint);
  assert.ok(info.notes.top && info.notes.heart && info.notes.base);
  assert.ok(info.smell);
});
