import test from 'node:test';
import assert from 'node:assert/strict';

import { QUALITY_PRESETS, resolveQuality } from '../src/quality.js';

test('auto memakai kualitas penuh pada PC yang mampu', () => {
  assert.equal(resolveQuality('auto', { hardwareConcurrency: 12, deviceMemory: 16 }), 'high');
});

test('auto menurunkan profil hanya pada perangkat sangat lemah', () => {
  assert.equal(resolveQuality('auto', { hardwareConcurrency: 2, deviceMemory: 2 }), 'low');
  assert.equal(resolveQuality('auto', { hardwareConcurrency: 4, deviceMemory: 4 }), 'medium');
});

test('profil eksplisit tersedia termasuk ultra', () => {
  for (const name of ['low', 'medium', 'high', 'ultra']) {
    assert.equal(resolveQuality(name), name);
    assert.ok(QUALITY_PRESETS[name].fps > 0);
  }
  assert.ok(QUALITY_PRESETS.ultra.shadowMap > QUALITY_PRESETS.high.shadowMap);
});
