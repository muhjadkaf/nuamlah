import test from 'node:test';
import assert from 'node:assert/strict';

import {
  PROCESS_STAGES, PROCESS_TOTAL_MS, buildFormula, drawFormulaSheet, drawScaleReadout, stageAt,
} from '../src/perfume-process.js';

test('enam tahap SOP terurut dan durasi totalnya konsisten', () => {
  assert.deepEqual(PROCESS_STAGES.map((stage) => stage.id), [
    'formula', 'dose', 'blend', 'macerate', 'filter', 'qc',
  ]);
  assert.equal(PROCESS_TOTAL_MS, PROCESS_STAGES.reduce((sum, item) => sum + item.durationMs, 0));
  assert.ok(PROCESS_TOTAL_MS > 10_000 && PROCESS_TOTAL_MS < 16_000);
  for (const stage of PROCESS_STAGES) {
    assert.ok(stage.label && stage.title && stage.detail && stage.durationMs > 0);
  }
});

test('stageAt memetakan waktu ke tahap yang benar', () => {
  assert.equal(stageAt(0).stage.id, 'formula');
  assert.equal(stageAt(PROCESS_STAGES[0].durationMs + 10).stage.id, 'dose');
  assert.equal(stageAt(PROCESS_TOTAL_MS - 10).stage.id, 'qc');
  assert.equal(stageAt(PROCESS_TOTAL_MS * 2).stage.id, 'qc');
  assert.equal(stageAt(PROCESS_TOTAL_MS * 2).progress, 1);
});

test('formula batch memakai piramida 22/38/35/5 dan catatan produk', () => {
  const formula = buildFormula({
    name: 'Mykonos Marbella',
    variants: ['EDP'],
    notes: { top: ['bergamot'], heart: ['lavender'], base: ['cedar'] },
  }, {}, Date.UTC(2026, 10, 30));

  assert.match(formula.batchId, /^LOK-261130-[A-Z0-9]{3}$/);
  assert.equal(formula.product, 'Mykonos Marbella');
  assert.equal(formula.variant, 'EDP');
  assert.equal(formula.totalGrams, 50);
  assert.equal(formula.materials.length, 4);
  assert.deepEqual(formula.materials.map((item) => item.percent), [22, 38, 35, 5]);
  assert.equal(formula.materials.reduce((sum, item) => sum + item.percent, 0), 100);
  assert.equal(formula.materials.reduce((sum, item) => sum + item.grams, 0), 50);
  assert.deepEqual(formula.materials.slice(0, 3).map((item) => item.name), [
    'bergamot', 'lavender', 'cedar',
  ]);
  assert.ok(/IFRA/.test(formula.standard));
});

test('formula menyimpan provenansi produk parfum Odoo', () => {
  const formula = buildFormula({
    id: 'MCB0001',
    name: '1000 Bunga',
    notes: { top: ['bergamot'], heart: ['mixed flowers'], base: ['amber'] },
    odoo: {
      model: 'product.product',
      defaultCode: 'MCB0001',
      source: 'katalog_parfum_alkaff_odoo.csv',
      sourceType: 'odoo_import_snapshot',
      notesAreIllustrative: true,
    },
  }, {}, Date.UTC(2026, 10, 30));

  assert.equal(formula.productId, 'MCB0001');
  assert.deepEqual(formula.provenance, {
    defaultCode: 'MCB0001',
    model: 'product.product',
    source: 'katalog_parfum_alkaff_odoo.csv',
    sourceType: 'odoo_import_snapshot',
    notesAreIllustrative: true,
  });
});

test('gambar lembar formula dan timbangan tidak melempar error', () => {
  const calls = [];
  const ctx = new Proxy({}, {
    get(_target, key) {
      if (key === 'measureText') return () => ({ width: 10 });
      if (key === 'createLinearGradient') return () => ({ addColorStop() {} });
      if (['font', 'fillStyle', 'strokeStyle', 'lineWidth', 'textAlign', 'textBaseline',
        'letterSpacing', 'shadowColor', 'shadowBlur'].includes(key)) return '';
      return (...args) => calls.push([key, args]);
    },
    set() { return true; },
  });
  const formula = buildFormula({ name: 'Uji' });
  assert.doesNotThrow(() => drawFormulaSheet(ctx, 768, 512, {
    formula, stageId: 'dose', progress: 0.5, pass: false,
  }));
  assert.doesNotThrow(() => drawScaleReadout(ctx, 640, 360, {
    grams: 12.5, target: 50, stageId: 'dose',
  }));
  assert.ok(calls.some(([key]) => key === 'fillText'));
  assert.ok(calls.some(([key]) => key === 'fillRect'));
});
