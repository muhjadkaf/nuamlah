import assert from 'node:assert/strict';
import test from 'node:test';

import { buildRecipe, RecipeError } from '../server/recipe.js';

test('buildRecipe membersihkan resep dan menghapus label tanpa opt-in', () => {
  const recipe = buildRecipe({
    userId: 'viewer_demo',
    theme: '  Kopi   Dingin  ',
    notes: { top: ['Kopi'], heart: ['Vanilla'], base: ['Cedar'] },
    bottleType: 'ROLLON',
    variant: 'edp',
    productId: 'LOK-1',
    labelName: 'Ratu',
    consentOptIn: false,
    price: '129000',
  });
  assert.equal(recipe.alias, 'viewer_demo');
  assert.equal(recipe.themeRef, 'Kopi Dingin');
  assert.equal(recipe.notesAman, 'Kopi · Vanilla · Cedar');
  assert.equal(recipe.bottleType, 'rollon');
  assert.equal(recipe.variant, 'EDP');
  assert.equal(recipe.labelName, '');
  assert.equal(recipe.consentOptIn, false);
  assert.equal(recipe.price, 129000);
});

test('buildRecipe memakai label hanya dengan opt-in', () => {
  const recipe = buildRecipe({
    alias: 'pembeli_1',
    family: 'Floral',
    notes: 'Mawar, bergamot',
    labelName: '  Nama Saya  ',
    consentOptIn: true,
  });
  assert.equal(recipe.labelName, 'Nama Saya');
  assert.equal(recipe.consentOptIn, true);
});

test('buildRecipe menolak alias invalid, tema kosong, dan klaim terlarang', () => {
  assert.throws(() => buildRecipe({ alias: 'viewer dengan spasi', theme: 'Kopi', notes: 'Kopi' }),
    (error) => error instanceof RecipeError && error.code === 'INVALID_ALIAS');
  assert.throws(() => buildRecipe({ theme: '', notes: 'Kopi' }),
    (error) => error instanceof RecipeError && error.code === 'MISSING_THEME');
  assert.throws(() => buildRecipe({ theme: 'Kopi', notes: 'tahan 24 jam' }),
    (error) => error instanceof RecipeError && error.code === 'CLAIM_NOT_ALLOWED');
});
