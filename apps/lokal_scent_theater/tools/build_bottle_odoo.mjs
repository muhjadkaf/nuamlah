/**
 * Bangun 50 product.template botol di modul Odoo aktif dari katalog botol
 * theater, lalu tulis snapshot yang dipakai bersama oleh theater dan editor.
 *
 * Sumber kanonik tetap src/bottle-shapes.js. Snapshot Odoo berisi id template,
 * id variant, external id, dan default_code yang benar-benar ada di DB.
 *
 * Jalankan:
 *   node tools/build_bottle_odoo.mjs
 */
import { execFileSync } from 'node:child_process';
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

import { BOTTLE_MODELS } from '../src/bottle-shapes.js';

const APP = new URL('../', import.meta.url);
const ACTIVE_ADDON = new URL('../../../namlah-work/toko-alkaf-addons/alkaff_catalog/', import.meta.url);
const SOURCE_ADDON = new URL('../../../toko-alkaf/odoo/addons/alkaff_catalog/', import.meta.url);
const EDITOR = new URL('../../../../bottle-editor/', import.meta.url);
const XML_NAME = 'data/bottle_templates.xml';
const MANIFEST_VERSION = '20.0.5.2.0';

const PSQL = process.env.PSQL
  ?? '/home/mintbag/odoo-dev/venv/lib/python3.12/site-packages/pgserver/pginstall/bin/psql';
const DB_HOST = process.env.ODOO_DB_HOST ?? '/home/mintbag/odoo-dev/pgdata';
const DB_USER = process.env.ODOO_DB_USER ?? 'odoo';
const DB_NAME = process.env.ODOO_DB_NAME ?? 'nml';

function xml(value) {
  return String(value ?? '')
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
    .replaceAll("'", '&apos;');
}

function defaultCode(index) {
  return `BTL-${String(index + 1).padStart(3, '0')}`;
}

function externalId(index) {
  return `bottle_shape_${String(index + 1).padStart(3, '0')}`;
}

function buildXml(models) {
  const lines = [
    '<?xml version="1.0" encoding="utf-8"?>',
    '<odoo>',
    '    <!-- 50 template botol kanonik untuk theater TikTok LIVE dan bottle editor. -->',
    // Kategori baru tidak dibuat: product.category di DB nml punya kolom wajib
    // x_namlah_status dari modul lain yang tidak ada di dependency alkaff_catalog.
    // Pakai kategori existing agar upgrade tidak mengubah modul Namlah.
  ];
  models.forEach((model, index) => {
    const notes = [model.notes?.top, model.notes?.heart, model.notes?.base]
      .filter(Boolean).join(' · ');
    lines.push(
      `    <record id="${externalId(index)}" model="product.template">`,
      `        <field name="name">${xml(model.name)}</field>`,
      `        <field name="default_code">${defaultCode(index)}</field>`,
      '        <field name="categ_id" ref="category_parfum"/>',
      '        <field name="type">consu</field>',
      '        <field name="sale_ok" eval="True"/>',
      '        <field name="purchase_ok" eval="True"/>',
      '        <field name="active" eval="True"/>',
      `        <field name="description">${xml(
        `${model.name} · shape #${model.number} · base ${model.baseId}. ` +
        `Siluet ${model.silhouette}, finish ${model.finish}, tutup ${model.capType}/${model.capFinish}. ` +
        `Ukuran ${model.width}×${model.height}×${model.depth}. Aroma ${notes}.`,
      )}</field>`,
      `        <field name="bottle_shape_number">${model.number}</field>`,
      `        <field name="bottle_shape_base">${xml(model.baseId)}</field>`,
      `        <field name="bottle_silhouette">${xml(model.silhouette)}</field>`,
      `        <field name="bottle_finish">${xml(model.finish)}</field>`,
      `        <field name="bottle_cap_finish">${xml(model.capFinish)}</field>`,
      `        <field name="bottle_cap_type">${xml(model.capType)}</field>`,
      `        <field name="bottle_dye">${xml(model.dye)}</field>`,
      '    </record>',
    );
  });
  lines.push('</odoo>', '');
  return lines.join('\n');
}

function readTemplateIds(codes) {
  if (!existsSync(PSQL)) {
    console.warn(`psql tidak ditemukan di ${PSQL}; templateId snapshot sengaja null.`);
    return new Map();
  }
  const inList = codes.map((code) => `'${code}'`).join(',');
  const sql = `SELECT t.id, p.id, t.default_code FROM product_template t `
    + `JOIN product_product p ON p.product_tmpl_id = t.id `
    + `WHERE t.default_code IN (${inList})`;
  try {
    const output = execFileSync(PSQL, [
      '-h', DB_HOST, '-U', DB_USER, '-d', DB_NAME, '-P', 'pager=off', '-tAF', '\t', '-c', sql,
    ], { encoding: 'utf8' });
    const map = new Map();
    for (const line of output.trim().split('\n')) {
      const [templateId, productId, code] = line.trim().split('\t');
      if (templateId && productId && code) {
        map.set(code, { templateId: Number(templateId), productId: Number(productId) });
      }
    }
    return map;
  } catch (error) {
    console.warn(`Gagal membaca id template Odoo: ${error.message}`);
    return new Map();
  }
}

function buildSnapshot(models, ids) {
  const entries = models.map((model, index) => {
    const code = defaultCode(index);
    const id = ids.get(code) ?? { templateId: null, productId: null };
    return {
      shapeNumber: model.number,
      externalId: `alkaff_catalog.${externalId(index)}`,
      defaultCode: code,
      templateId: id.templateId,
      productId: id.productId,
      templateModel: 'product.template',
      productModel: 'product.product',
      database: DB_NAME,
      name: model.name,
      baseId: model.baseId,
      silhouette: model.silhouette,
      finish: model.finish,
      capFinish: model.capFinish,
      capType: model.capType,
      dye: model.dye,
      width: model.width,
      height: model.height,
      depth: model.depth,
    };
  });
  return `/**
 * Snapshot product.template botol Odoo. GENERATED — jangan edit manual.
 * Sumber: apps/lokal_scent_theater/src/bottle-shapes.js → modul alkaff_catalog.
 */
export const BOTTLE_ODOO_SOURCE = Object.freeze({
  type: 'odoo_product_template_snapshot',
  model: 'product.template',
  variantModel: 'product.product',
  database: '${DB_NAME}',
  module: 'alkaff_catalog',
  xml: 'alkaff_catalog/${XML_NAME}',
  count: ${entries.length},
});

export const ODOO_BOTTLE_CATALOG = Object.freeze(${JSON.stringify(entries, null, 2)});

/** Provenansi Odoo untuk satu nomor shape theater (1–50). */
export function odooBottleForNumber(value) {
  const number = Math.round(Number(value));
  return ODOO_BOTTLE_CATALOG[number - 1] ?? null;
}
`;
}

function write(addonUrl, content) {
  if (!existsSync(addonUrl)) return false;
  mkdirSync(new URL('data/', addonUrl), { recursive: true });
  writeFileSync(new URL(XML_NAME, addonUrl), content);
  return true;
}

function updateManifest(addonUrl) {
  const target = new URL('__manifest__.py', addonUrl);
  if (!existsSync(target)) return false;
  let source = readFileSync(fileURLToPath(target), 'utf8');
  source = source.replace(/'version': '[^']+'/, `'version': '${MANIFEST_VERSION}'`);
  if (!source.includes("'data/bottle_templates.xml'")) {
    if (source.includes("        'data/products.xml',")) {
      source = source.replace(
        "        'data/products.xml',",
        "        'data/bottle_templates.xml',\n        'data/products.xml',",
      );
    } else {
      source = source.replace(
        "        'data/product_tag_icons.xml',",
        "        'data/product_tag_icons.xml',\n        'data/bottle_templates.xml',",
      );
    }
  }
  writeFileSync(fileURLToPath(target), source);
  return true;
}

function main() {
  const models = BOTTLE_MODELS.map((model) => ({ ...model }));
  const codes = models.map((_, index) => defaultCode(index));
  const ids = readTemplateIds(codes);
  const xml = buildXml(models);
  const written = [ACTIVE_ADDON, SOURCE_ADDON].filter((addon) => write(addon, xml));
  [ACTIVE_ADDON, SOURCE_ADDON].forEach((addon) => updateManifest(addon));

  const snapshot = buildSnapshot(models, ids);
  const targets = [
    new URL('src/odoo-bottle-catalog.js', APP),
    new URL('src/odoo-bottle-catalog.js', EDITOR),
  ];
  targets.forEach((target) => {
    mkdirSync(new URL('./', target), { recursive: true });
    writeFileSync(target, snapshot);
  });

  const linked = [...ids.values()].filter((item) => item.templateId).length;
  console.log(
    `Bottle Odoo: ${written.length} addon XML, ${targets.length} snapshot, ` +
    `${linked}/${codes.length} template ids terhubung.`,
  );
}

main();
