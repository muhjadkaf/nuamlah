/**
 * Dunia 3D LOKAL Scent Theater (Three.js).
 * Teater ini menempelkan teks pada benda fisik (plakat, label botol, monitor QC,
 * panel quotation), bukan teks mengambang — mengikuti pagar visual Alkaff.
 */

import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { RGBELoader } from 'three/addons/loaders/RGBELoader.js';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';

import { COIN_TIERS } from './coin-tiers.js';
import { QUALITY_PRESETS } from './quality.js';
import {
  CAP_TYPES,
  DYE_PRESETS,
  EMPTY_SHAPE_COUNT,
  SHAPE_COUNT,
  describeBottle,
  normalizeShapeNumber,
  resolveDye,
  shapeForNumber,
} from './bottle-shapes.js';
import {
  PROCESS_STAGES, PROCESS_TOTAL_MS, buildFormula, drawFormulaSheet, drawScaleReadout, stageAt,
} from './perfume-process.js';

const ASSETS = '/assets/polyhaven';
const FONT = '"Plus Jakarta Sans", Arial, sans-serif';
// Permukaan podium berada di y=1.065; kaki botol harus bersentuhan dengan situ.
const HERO_Y = 1.6;
const HERO_LABEL_Z = 0.182;

const DEFAULT_VISUAL = Object.freeze({
  wordmark: 'LOKAL',
  subtitle: 'SCENT THEATER',
  quoteLabel: 'QUOTATION · LOKAL',
  coinBoardTitle: 'PAKET KOIN LOKAL',
});

function visualFromBrand(brand) {
  if (!brand) return DEFAULT_VISUAL;
  return {
    wordmark: brand.wordmark ?? DEFAULT_VISUAL.wordmark,
    subtitle: brand.subtitle ?? DEFAULT_VISUAL.subtitle,
    quoteLabel: brand.quoteLabel ?? DEFAULT_VISUAL.quoteLabel,
    coinBoardTitle: brand.coinBoardTitle ?? DEFAULT_VISUAL.coinBoardTitle,
  };
}

const CAMERA_WIDE = {
  boot:    { position: [0, 2.5, 7.6], target: [0, 1.78, 0], fov: 38 },
  scan:    { position: [0, 2.08, 6.1], target: [0, 1.7, 0], fov: 38 },
  mix:     { position: [0.15, 2.3, 4.5], target: [0, 1.95, 0], fov: 36 },
  inject:  { position: [0.35, 2.62, 3.5], target: [0, 2.05, 0], fov: 35 },
  shake:   { position: [0, 2.2, 3.9], target: [0, 1.75, 0], fov: 37 },
  process: { position: [0.16, 2.62, 4.9], target: [0, 2.06, 0], fov: 39 },
  analyze: { position: [2.4, 2.18, 4.6], target: [0.3, 1.85, 0], fov: 37 },
  result:  { position: [0.9, 2.13, 5.9], target: [0.5, 1.85, 0], fov: 38 },
  premium: { position: [0.2, 2.08, 4.9], target: [0.2, 1.88, 0], fov: 36 },
  bottle:  { position: [0, 1.98, 2.7], target: [0, 1.72, 0], fov: 33 },
  racks:   { position: [0, 2.15, 8.6], target: [0, 2.05, -2.78], fov: 38 },
};

/** TikTok LIVE di HP: frame sempit, rak ditumpuk, kamera lebih jauh & fov lebih lebar. */
const CAMERA_TALL = {
  boot:    { position: [0, 2.35, 9.2], target: [0, 1.8, 0], fov: 42 },
  scan:    { position: [0, 2.2, 7.6], target: [0, 1.72, 0], fov: 42 },
  mix:     { position: [0.08, 2.45, 5.6], target: [0, 1.98, 0], fov: 40 },
  inject:  { position: [0.22, 2.78, 4.7], target: [0, 2.08, 0], fov: 41 },
  shake:   { position: [0, 2.42, 5.3], target: [0, 1.78, 0], fov: 42 },
  process: { position: [0.12, 2.82, 6.1], target: [0, 2.14, 0], fov: 43 },
  analyze: { position: [1.1, 2.3, 5.8], target: [0, 1.86, 0], fov: 40 },
  result:  { position: [0.45, 2.3, 7.2], target: [0.1, 1.86, 0], fov: 42 },
  premium: { position: [0.15, 2.25, 6.2], target: [0, 1.9, 0], fov: 40 },
  bottle:  { position: [0, 2.0, 2.55], target: [0, 1.74, 0], fov: 36 },
  racks:   { position: [0, 2.25, 7.0], target: [0, 2.25, -2.78], fov: 42 },
};

function makeTexture(width, height, draw) {
  const canvas = document.createElement('canvas');
  canvas.width = width;
  canvas.height = height;
  const ctx = canvas.getContext('2d');
  draw(ctx, width, height);
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.anisotropy = 8;
  return { texture, canvas, ctx };
}

/** Tekstur berlian untuk botol Diamond Slim dari foto asli. */
function makeDiamondTexture() {
  const { texture } = makeTexture(256, 256, (ctx, w, h) => {
    ctx.fillStyle = '#ffffff';
    ctx.fillRect(0, 0, w, h);
    ctx.strokeStyle = 'rgba(110,140,150,0.5)';
    ctx.lineWidth = 3;
    for (let offset = -h; offset < w + h; offset += 26) {
      ctx.beginPath();
      ctx.moveTo(offset, 0);
      ctx.lineTo(offset + h, h);
      ctx.stroke();
      ctx.beginPath();
      ctx.moveTo(offset + h, 0);
      ctx.lineTo(offset, h);
      ctx.stroke();
    }
  });
  texture.wrapS = THREE.RepeatWrapping;
  texture.wrapT = THREE.RepeatWrapping;
  texture.repeat.set(2, 3);
  return texture;
}

/** Tekstur timbul pada tutup hitam berimpi dari foto botol Frame/Facet. */
function makeCapKnurlTexture() {
  const { texture } = makeTexture(128, 128, (ctx, w, h) => {
    ctx.fillStyle = '#161a1d';
    ctx.fillRect(0, 0, w, h);
    ctx.fillStyle = 'rgba(255,255,255,0.14)';
    for (let y = 0; y < h; y += 8) {
      for (let x = 0; x < w; x += 8) {
        ctx.fillRect(x + ((y / 8) % 2 ? 4 : 0), y, 3, 3);
      }
    }
  });
  texture.wrapS = THREE.RepeatWrapping;
  texture.wrapT = THREE.RepeatWrapping;
  texture.repeat.set(3, 2);
  return texture;
}

/** Bingkai timbul bertingkat pada botol Frame Kotak / Frame Tinggi. */
function drawBottleFrame(ctx, w, h) {
  ctx.clearRect(0, 0, w, h);
  const ratio = h / w;
  for (let index = 0; index < 4; index += 1) {
    const inset = w * (0.08 + index * 0.075);
    const x = inset;
    const y = inset * ratio;
    const frameW = w - inset * 2;
    const frameH = h - y * 2;
    ctx.lineWidth = w * 0.018;
    ctx.strokeStyle = index % 2 === 0
      ? 'rgba(255,255,255,0.34)' : 'rgba(0,0,0,0.30)';
    roundRect(ctx, x, y, frameW, frameH, w * 0.04);
    ctx.stroke();
    ctx.lineWidth = w * 0.006;
    ctx.strokeStyle = 'rgba(255,255,255,0.22)';
    roundRect(ctx, x + w * 0.008, y + w * 0.008, frameW - w * 0.016, frameH - w * 0.016, w * 0.035);
    ctx.stroke();
  }
}

/** Persegi dengan sudut membulat (squircle) sesuai botel Kotak Lembut. */
function squircleGeometry(width, height, depth, radius = 0.08) {
  const r = Math.max(0.02, Math.min(radius, width * 0.38, height * 0.38));
  const x = width / 2;
  const y = height / 2;
  const shape2d = new THREE.Shape();
  shape2d.moveTo(-x + r, -y);
  shape2d.lineTo(x - r, -y);
  shape2d.quadraticCurveTo(x, -y, x, -y + r);
  shape2d.lineTo(x, y - r);
  shape2d.quadraticCurveTo(x, y, x - r, y);
  shape2d.lineTo(-x + r, y);
  shape2d.quadraticCurveTo(-x, y, -x, y - r);
  shape2d.lineTo(-x, -y + r);
  shape2d.quadraticCurveTo(-x, -y, -x + r, -y);
  const bevel = Math.min(0.018, r * 0.4);
  const geometry = new THREE.ExtrudeGeometry(shape2d, {
    depth: Math.max(0.1, depth),
    bevelEnabled: true,
    bevelSize: bevel,
    bevelThickness: bevel,
    bevelSegments: 3,
    curveSegments: 12,
  });
  geometry.translate(0, 0, -depth / 2);
  return geometry;
}

function roundRect(ctx, x, y, width, height, radius) {
  ctx.beginPath();
  ctx.moveTo(x + radius, y);
  ctx.arcTo(x + width, y, x + width, y + height, radius);
  ctx.arcTo(x + width, y + height, x, y + height, radius);
  ctx.arcTo(x, y + height, x, y, radius);
  ctx.arcTo(x, y, x + width, y, radius);
  ctx.closePath();
}

/**
 * Profil putaran untuk silhouette bulat. Tiap model punya profil berbeda;
 * model kotak/prisma/hati ditangani terpisah dengan ekstrusi/box.
 */
function latheProfile(shape, height, inset) {
  const w = Math.max(0.12, shape.width - inset * 1.3);
  const h = height;
  const half = h / 2;
  const neck = Math.max(0.06, shape.neck - inset * 0.4);
  const v = (r, y) => new THREE.Vector2(Math.max(0.02, r), y);
  switch (shape.silhouette) {
    case 'tapered':
      return [v(w * 0.42, -half), v(w * 0.52, -half * 0.82), v(w * 0.36, 0), v(w * 0.25, half * 0.7), v(neck, half)];
    case 'teardrop':
      return [v(w * 0.16, -half), v(w * 0.48, -half * 0.72), v(w * 0.5, -half * 0.22), v(w * 0.32, half * 0.46), v(neck, half)];
    case 'oval':
      return [v(w * 0.18, -half), v(w * 0.44, -half * 0.72), v(w * 0.5, 0), v(w * 0.44, half * 0.7), v(neck, half)];
    case 'sphere': {
      const points = [];
      for (let index = 0; index <= 12; index += 1) {
        const angle = -Math.PI / 2 + (index / 12) * Math.PI;
        points.push(v(w * (0.18 + 0.32 * Math.cos(angle)), half * Math.sin(angle)));
      }
      points.push(v(neck, half));
      return points;
    }
    case 'crown':
      return [v(w * 0.4, -half), v(w * 0.5, -half * 0.8), v(w * 0.5, half * 0.32), v(w * 0.58, half * 0.52), v(w * 0.42, half * 0.78), v(neck, half)];
    case 'fluted': {
      const points = [];
      for (let index = 0; index <= 20; index += 1) {
        const t = index / 20;
        const y = -half + t * h * 0.82;
        const rib = 1 + Math.sin(t * Math.PI * (shape.flutes ?? 10)) * 0.055;
        points.push(v(w * 0.46 * rib, y));
      }
      points.push(v(w * 0.34, half * 0.88), v(neck, half));
      return points;
    }
    case 'decanter':
    case 'amphora':
      return [v(w * 0.28, -half), v(w * 0.52, -half * 0.64), v(w * 0.46, -half * 0.08), v(w * 0.24, half * 0.46), v(w * 0.2, half * 0.72), v(w * 0.32, half * 0.88), v(neck, half)];
    case 'gourd':
      return [v(w * 0.2, -half), v(w * 0.46, -half * 0.68), v(w * 0.5, -half * 0.38), v(w * 0.3, -half * 0.04), v(w * 0.48, half * 0.34), v(w * 0.32, half * 0.72), v(neck, half)];
    case 'sculptural':
      return [v(w * 0.24, -half), v(w * 0.46, -half * 0.7), v(w * 0.32, -half * 0.18), v(w * 0.5, half * 0.28), v(w * 0.3, half * 0.72), v(neck, half)];
    case 'cylinder':
      // Tabung lurus dari foto: dasar rata, dinding tegak, bahu pendek ke leher.
      return [v(w * 0.46, -half), v(w * 0.5, -half * 0.96), v(w * 0.5, half * 0.78), v(w * 0.42, half * 0.88), v(neck, half)];
    case 'cylindrical':
    default:
      return [v(w * 0.42, -half), v(w * 0.5, -half * 0.88), v(w * 0.5, half * 0.66), v(w * 0.44, half * 0.86), v(neck, half)];
  }
}

function heartGeometry(width, height, depth) {
  const shape2d = new THREE.Shape();
  shape2d.moveTo(0, -height * 0.42);
  shape2d.bezierCurveTo(-width * 0.58, -height * 0.02, -width * 0.42, height * 0.48, 0, height * 0.26);
  shape2d.bezierCurveTo(width * 0.42, height * 0.48, width * 0.58, -height * 0.02, 0, -height * 0.42);
  const geometry = new THREE.ExtrudeGeometry(shape2d, {
    depth: Math.max(0.08, depth), bevelEnabled: true, bevelSize: 0.018,
    bevelThickness: 0.018, bevelSegments: 2, curveSegments: 12,
  });
  geometry.translate(0, 0, -depth / 2);
  return geometry;
}

/** Geometri hero mengikuti 50 model: silhouette benar-benar berbeda, bukan satu box. */
function makeHeroBottleGeometry(shape, inset = 0, heightOverride = null) {
  const height = heightOverride ?? Math.max(0.5, shape.height - inset);
  const width = Math.max(0.26, shape.width - inset * 0.7);
  const depth = Math.max(0.12, shape.depth - inset * 0.6);
  const radius = Math.max(0.012, shape.radius ?? 0.02);
  switch (shape.silhouette) {
    case 'square':
      return new RoundedBoxGeometry(width, height, Math.max(width * 0.82, depth), 4, 0.012);
    case 'rectangular':
      return new RoundedBoxGeometry(width * 1.06, height * 0.96, depth, 4, radius);
    case 'slim':
      return new RoundedBoxGeometry(width * 0.82, height * 1.08, depth * 0.9, 4, radius * 0.8);
    case 'prism': {
      const geometry = new THREE.CylinderGeometry(width * 0.34, width * 0.5, height, 5, 1);
      geometry.rotateY(Math.PI / 5);
      return geometry;
    }
    case 'faceted':
      return new THREE.CylinderGeometry(width * 0.46, width * 0.5, height, shape.facets ?? 6, 1);
    case 'heart':
      return heartGeometry(width, height, depth);
    case 'capsule':
      return new THREE.CapsuleGeometry(width * 0.42, Math.max(0.08, height - width * 0.84), 6, 24);
    case 'diamond':
      return new RoundedBoxGeometry(width * 0.86, height, depth, 4, 0.018);
    case 'squircle':
      return squircleGeometry(width, height, depth, shape.radius ?? 0.08);
    case 'bevelRect':
      return new RoundedBoxGeometry(width, height, depth, 4, 0.012);
    case 'frameSquare':
      return new RoundedBoxGeometry(width, height, depth, 4, 0.018);
    case 'frameTall':
      return new RoundedBoxGeometry(width * 0.88, height * 1.16, depth * 0.92, 4, 0.016);
    case 'facetedTall': {
      const geometry = new THREE.CylinderGeometry(width * 0.5, width * 0.52, height, 8, 1);
      geometry.rotateY(Math.PI / 8);
      geometry.scale(1, 1, Math.max(0.5, depth / width));
      return geometry;
    }
    default:
      return new THREE.LatheGeometry(latheProfile(shape, height, inset), 32);
  }
}

/** Versi kecil untuk rak; tetap memakai silhouette model yang bersangkutan. */
function makeBottleGeometry(shape, inset = 0) {
  return makeHeroBottleGeometry({
    ...shape,
    width: shape.width * 0.33,
    height: shape.height * 0.34,
    depth: shape.depth * 0.36,
    radius: shape.radius * 0.5,
  }, inset * 0.35);
}

function makeCapGeometry(shape) {
  const finish = shape.capFinish ?? 'black';
  if (finish === 'silver') return new THREE.CylinderGeometry(0.105, 0.112, 0.42, 24);
  if (finish === 'silverRing') return new THREE.CylinderGeometry(0.11, 0.11, 0.2, 24);
  if (finish === 'blackRim') return new THREE.CylinderGeometry(0.115, 0.115, 0.3, 24);
  return new THREE.CylinderGeometry(0.11, 0.12, 0.16, 20);
}

function drawAvatar(ctx, entry, x, y, radius, label = '?', ringWidth = null) {
  ctx.save();
  ctx.beginPath();
  ctx.arc(x, y, radius, 0, Math.PI * 2);
  ctx.fillStyle = '#1a2d34';
  ctx.fill();
  ctx.clip();
  if (entry?.ready && entry.image.complete) {
    ctx.drawImage(entry.image, x - radius, y - radius, radius * 2, radius * 2);
  } else {
    ctx.fillStyle = '#78d6c5';
    ctx.font = `700 ${Math.round(radius)}px ${FONT}`;
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(String(label).replace(/^@/, '').slice(0, 1).toUpperCase(), x, y + 1);
  }
  ctx.restore();
  ctx.beginPath();
  ctx.arc(x, y, radius, 0, Math.PI * 2);
  ctx.strokeStyle = '#b89054';
  ctx.lineWidth = ringWidth ?? Math.max(2, radius * 0.045);
  ctx.stroke();
}

/** Kecilkan font sampai benar-benar muat; username panjang tidak boleh terpotong. */
function drawFitted(ctx, text, x, y, maxWidth, size, weight = 700, minSize = 20) {
  const value = String(text ?? '');
  let fontSize = size;
  while (fontSize > minSize) {
    ctx.font = `${weight} ${fontSize}px ${FONT}`;
    if (ctx.measureText(value).width <= maxWidth) break;
    fontSize -= 2;
  }
  ctx.fillText(value, x, y, maxWidth);
}

function drawLabel(ctx, w, h, product, variant, visual = DEFAULT_VISUAL, viewer = {}, avatarFor = () => null) {
  ctx.clearRect(0, 0, w, h);
  const gradient = ctx.createLinearGradient(0, 0, w, h);
  gradient.addColorStop(0, '#fbf7ec');
  gradient.addColorStop(1, '#ddd2b9');
  ctx.fillStyle = gradient;
  ctx.fillRect(0, 0, w, h);

  ctx.strokeStyle = '#9d7c42';
  ctx.lineWidth = 10;
  ctx.strokeRect(14, 14, w - 28, h - 28);
  ctx.strokeStyle = '#c5a870';
  ctx.lineWidth = 2;
  ctx.strokeRect(30, 30, w - 60, h - 60);

  ctx.textAlign = 'center';
  ctx.textBaseline = 'alphabetic';
  ctx.fillStyle = '#5f4a27';
  ctx.font = `800 ${Math.round(w * 0.062)}px ${FONT}`;
  ctx.letterSpacing = '10px';
  ctx.fillText(visual.wordmark, w / 2, h * 0.11);
  ctx.font = `600 ${Math.round(w * 0.026)}px ${FONT}`;
  ctx.letterSpacing = '6px';
  ctx.fillText(visual.subtitle, w / 2, h * 0.16);
  ctx.letterSpacing = '0px';
  ctx.strokeStyle = '#a4844d';
  ctx.lineWidth = 3;
  ctx.beginPath();
  ctx.moveTo(w * 0.09, h * 0.2); ctx.lineTo(w * 0.91, h * 0.2); ctx.stroke();

  const shapeNumber = normalizeShapeNumber(viewer.shape ?? 1);
  ctx.textAlign = 'right';
  ctx.fillStyle = '#a07b3e';
  ctx.font = `800 ${Math.round(w * 0.024)}px ${FONT}`;
  ctx.fillText(`DESAIN ${String(shapeNumber).padStart(2, '0')}/${SHAPE_COUNT}`, w - 52, h * 0.12);

  const username = `@${String(viewer.username ?? 'penonton').replace(/^@/, '')}`;
  const rightX = w * 0.35;
  const rightWidth = w * 0.58;
  ctx.textAlign = 'left';
  ctx.fillStyle = '#8a7046';
  ctx.font = `700 ${Math.round(w * 0.024)}px ${FONT}`;
  ctx.fillText('DIBUAT UNTUK', rightX, h * 0.35);
  ctx.fillStyle = '#142026';
  drawFitted(ctx, username, rightX, h * 0.45, rightWidth, Math.round(w * 0.062), 800, 26);
  drawAvatar(ctx, avatarFor(viewer.avatar), w * 0.19, h * 0.49, w * 0.125, username, 9);

  ctx.fillStyle = '#8a7046';
  ctx.font = `700 ${Math.round(w * 0.024)}px ${FONT}`;
  ctx.fillText('AROMA PILIHAN', rightX, h * 0.56);
  ctx.fillStyle = '#1d2328';
  drawFitted(ctx, (product?.name ?? 'LOKAL').toUpperCase(), rightX, h * 0.65, rightWidth, Math.round(w * 0.045), 800, 24);
  ctx.fillStyle = '#6b542e';
  ctx.font = `600 ${Math.round(w * 0.024)}px ${FONT}`;
  drawFitted(
    ctx,
    `${variant ?? product?.variants?.[0] ?? 'EDP'} · ${product?.family ?? 'Parfum'}`,
    rightX, h * 0.72, rightWidth, Math.round(w * 0.024), 600, 18,
  );

  ctx.textAlign = 'center';
  ctx.fillStyle = '#5f4a27';
  ctx.font = `500 ${Math.round(w * 0.021)}px ${FONT}`;
  drawFitted(
    ctx,
    Object.values(product?.notes ?? {}).flat().slice(0, 4).join(' · '),
    w / 2, h * 0.87, w - 120, Math.round(w * 0.021), 500, 15,
  );
  ctx.fillStyle = '#947746';
  ctx.font = `700 ${Math.round(w * 0.018)}px ${FONT}`;
  ctx.fillText('SIMULASI LIVE · HARGA & TRANSAKSI VIA DM', w / 2, h * 0.94);
}

function drawRackBoard(ctx, w, h, { title, subtitle, numbers = false, filled = [] }) {
  const gradient = ctx.createLinearGradient(0, 0, 0, h);
  gradient.addColorStop(0, '#17262c');
  gradient.addColorStop(1, '#081115');
  ctx.fillStyle = gradient;
  ctx.fillRect(0, 0, w, h);
  ctx.strokeStyle = '#a7844b';
  ctx.lineWidth = 6;
  ctx.strokeRect(12, 12, w - 24, h - 24);

  ctx.textAlign = 'left';
  ctx.fillStyle = '#e8c98a';
  ctx.font = `800 34px ${FONT}`;
  ctx.letterSpacing = '5px';
  ctx.fillText(title, 38, 58);
  ctx.letterSpacing = '0px';
  ctx.fillStyle = '#8fb0b7';
  ctx.font = `500 18px ${FONT}`;
  ctx.fillText(subtitle, 38, 84);

  const cellW = (w - 76) / 10;
  const cellH = (h - 116) / 5;
  for (let index = 0; index < 50; index += 1) {
    const col = index % 10;
    const row = Math.floor(index / 10);
    const x = 38 + col * cellW;
    const y = 96 + row * cellH;
    ctx.fillStyle = row % 2 ? 'rgba(255,255,255,0.025)' : 'rgba(0,0,0,0.12)';
    ctx.fillRect(x, y, cellW - 5, cellH - 6);
    ctx.strokeStyle = 'rgba(168,132,75,0.35)';
    ctx.lineWidth = 1.5;
    ctx.strokeRect(x, y, cellW - 5, cellH - 6);
    ctx.textAlign = 'center';
    if (numbers) {
      ctx.fillStyle = '#f1dcae';
      ctx.font = `800 ${Math.round(cellH * 0.46)}px ${FONT}`;
      ctx.fillText(String(index + 1), x + (cellW - 5) / 2, y + cellH * 0.6);
      ctx.fillStyle = '#66818a';
      ctx.font = `600 11px ${FONT}`;
      ctx.fillText('PILIH', x + (cellW - 5) / 2, y + cellH * 0.82);
    } else {
      const entry = filled[index];
      if (entry) {
        ctx.fillStyle = '#78d6c5';
        ctx.font = `800 17px ${FONT}`;
        drawFitted(ctx, `@${entry.username}`, x + (cellW - 5) / 2, y + cellH * 0.45, cellW - 12, 17, 800, 11);
        ctx.fillStyle = '#c8a66d';
        ctx.font = `600 12px ${FONT}`;
        ctx.fillText(`#${String(entry.number).padStart(2, '0')}`, x + (cellW - 5) / 2, y + cellH * 0.78);
      } else {
        ctx.fillStyle = '#3d555d';
        ctx.font = `600 15px ${FONT}`;
        ctx.fillText('—', x + (cellW - 5) / 2, y + cellH * 0.58);
      }
    }
  }
}

function drawPlaque(ctx, w, h, subtitle, visual = DEFAULT_VISUAL) {
  const gradient = ctx.createLinearGradient(0, 0, 0, h);
  gradient.addColorStop(0, '#1a2328');
  gradient.addColorStop(1, '#0a1014');
  ctx.fillStyle = gradient;
  ctx.fillRect(0, 0, w, h);
  ctx.strokeStyle = '#9a7643';
  ctx.lineWidth = 5;
  ctx.strokeRect(10, 10, w - 20, h - 20);
  ctx.textAlign = 'center';
  ctx.fillStyle = '#e8c98a';
  ctx.font = `800 74px ${FONT}`;
  ctx.letterSpacing = '14px';
  ctx.fillText(visual.wordmark, w / 2, 92);
  ctx.font = `600 27px ${FONT}`;
  ctx.letterSpacing = '8px';
  ctx.fillText(visual.subtitle, w / 2, 138);
  ctx.fillStyle = '#9fb6bd';
  ctx.font = `500 23px ${FONT}`;
  ctx.letterSpacing = '2px';
  ctx.fillText(subtitle, w / 2, 194);
}

function drawCoinBoard(ctx, w, h, visual = DEFAULT_VISUAL) {
  const gradient = ctx.createLinearGradient(0, 0, 0, h);
  gradient.addColorStop(0, '#1b2a30');
  gradient.addColorStop(1, '#080f13');
  ctx.fillStyle = gradient;
  ctx.fillRect(0, 0, w, h);
  ctx.strokeStyle = '#b89054';
  ctx.lineWidth = 6;
  ctx.strokeRect(12, 12, w - 24, h - 24);
  ctx.textAlign = 'left';
  ctx.fillStyle = '#e8c98a';
  ctx.font = `800 46px ${FONT}`;
  ctx.letterSpacing = '6px';
  ctx.fillText(visual.coinBoardTitle, 48, 74);
  ctx.fillStyle = '#8fb0b7';
  ctx.font = `500 20px ${FONT}`;
  ctx.letterSpacing = '2px';
  ctx.fillText('Buat penonton baru · baca sebelum kirim koin', 48, 108);
  ctx.letterSpacing = '0px';

  const rowHeight = 104;
  COIN_TIERS.forEach((tier, index) => {
    const y = 150 + index * rowHeight;
    ctx.fillStyle = index % 2 ? '#101c21' : '#14232a';
    ctx.fillRect(42, y, w - 84, rowHeight - 12);
    ctx.fillStyle = '#d8ae6a';
    ctx.font = `800 34px ${FONT}`;
    ctx.fillText(`${tier.coins} KOIN`, 62, y + 44);
    ctx.fillStyle = '#f2f5f4';
    ctx.font = `700 25px ${FONT}`;
    ctx.fillText(tier.title, 230, y + 40);
    ctx.fillStyle = '#a9c1c6';
    ctx.font = `500 20px ${FONT}`;
    ctx.fillText(tier.detail, 230, y + 72, w - 300);
  });

  ctx.fillStyle = '#c39a5d';
  ctx.font = `600 17px ${FONT}`;
  ctx.fillText('Simulasi LIVE · bukan alat pembayaran · harga & transaksi via DM', 48, h - 36);
}

function drawGiftQueue(ctx, w, h, queue, avatarFor = () => null, feedback = null) {
  const gradient = ctx.createLinearGradient(0, 0, 0, h);
  gradient.addColorStop(0, '#16252b');
  gradient.addColorStop(1, '#080f13');
  ctx.fillStyle = gradient;
  ctx.fillRect(0, 0, w, h);
  ctx.strokeStyle = '#b89054';
  ctx.lineWidth = 6;
  ctx.strokeRect(12, 12, w - 24, h - 24);
  ctx.textAlign = 'left';
  ctx.fillStyle = '#e8c98a';
  ctx.font = `800 42px ${FONT}`;
  ctx.letterSpacing = '4px';
  ctx.fillText('ANTRIAN GIFT LIVE', 34, 66);
  ctx.letterSpacing = '0px';
  ctx.fillStyle = feedback ? (feedback.ok ? '#78d6c5' : '#e0765c') : '#8fb0b7';
  ctx.font = `600 18px ${FONT}`;
  ctx.fillText(feedback
    ? `${feedback.ok ? 'DILAYANI' : 'GAGAL MELAYANI'} · @${feedback.username || 'viewer'}`
    : 'Klik baris untuk layani · username & foto dari event LIVE', 34, 94);

  const top = 112;
  const rowHeight = 90;
  const rows = queue.slice(0, 4);
  if (!rows.length) {
    ctx.fillStyle = '#5c737a';
    ctx.font = `600 28px ${FONT}`;
    ctx.textAlign = 'center';
    ctx.fillText('Belum ada gift masuk.', w / 2, 250);
  }
  rows.forEach((item, index) => {
    const y = top + index * rowHeight;
    ctx.fillStyle = index % 2 ? '#101c21' : '#14232a';
    roundRect(ctx, 32, y, w - 64, rowHeight - 10, 10);
    ctx.fill();
    if (feedback?.id === item.id) {
      ctx.fillStyle = feedback.ok ? 'rgba(120, 214, 197, 0.18)' : 'rgba(224, 118, 92, 0.18)';
      roundRect(ctx, 32, y, w - 64, rowHeight - 10, 10);
      ctx.fill();
      ctx.strokeStyle = feedback.ok ? '#78d6c5' : '#e0765c';
      ctx.lineWidth = 3;
      ctx.stroke();
    }
    drawAvatar(ctx, avatarFor(item.avatar), 78, y + 38, 27, item.username);
    ctx.textAlign = 'left';
    ctx.fillStyle = '#f2f5f4';
    ctx.font = `700 25px ${FONT}`;
    ctx.fillText(`@${item.username}`, 118, y + 34, w - 260);
    ctx.fillStyle = '#a9c1c6';
    ctx.font = `500 18px ${FONT}`;
    ctx.fillText(`${item.giftName} · ${item.diamonds} diamonds`, 118, y + 63, w - 260);
    ctx.textAlign = 'right';
    ctx.fillStyle = '#d8ae6a';
    ctx.font = `800 28px ${FONT}`;
    ctx.fillText(`${item.tier} KOIN`, w - 48, y + 38);
    ctx.fillStyle = '#78d6c5';
    ctx.font = `600 16px ${FONT}`;
    ctx.fillText('LAYANI', w - 48, y + 65);
  });

  ctx.textAlign = 'right';
  ctx.fillStyle = '#8fb0b7';
  ctx.font = `500 16px ${FONT}`;
  if (queue.length > rows.length) ctx.fillText(`+${queue.length - rows.length} antrean lagi`, w - 34, 104);
  ctx.textAlign = 'left';
  ctx.fillStyle = '#c39a5d';
  ctx.font = `600 15px ${FONT}`;
  ctx.fillText('Simulasi · bukan pembayaran · harga & transaksi via DM', 34, h - 26);
}

function drawMonitor(ctx, w, h, lines, avatarFor = () => null) {
  ctx.fillStyle = '#081217';
  ctx.fillRect(0, 0, w, h);
  ctx.fillStyle = '#12252d';
  ctx.fillRect(0, 0, w, 54);
  ctx.fillStyle = '#e8c98a';
  ctx.font = `700 24px ${FONT}`;
  ctx.textAlign = 'left';
  ctx.textBaseline = 'alphabetic';
  ctx.fillText('LIVE CHAT · SIMULASI', 24, 37);
  lines.slice(-5).forEach((line, index) => {
    const y = 92 + index * 52;
    drawAvatar(ctx, avatarFor(line.avatar), 48, y - 8, 16, line.user);
    ctx.fillStyle = '#74d4c4';
    ctx.font = `600 19px ${FONT}`;
    ctx.fillText(`${line.user}:`, 76, y - 2, w - 100);
    ctx.fillStyle = '#dfeaec';
    ctx.font = `500 19px ${FONT}`;
    ctx.fillText(line.text, 76, y + 22, w - 100);
  });
  if (!lines.length) {
    ctx.fillStyle = '#5c737a';
    ctx.font = `500 21px ${FONT}`;
    ctx.fillText('Menunggu komentar...', 24, 100);
  }
}

function drawQuote(ctx, w, h, quote, visual = DEFAULT_VISUAL) {
  const gradient = ctx.createLinearGradient(0, 0, w, h);
  gradient.addColorStop(0, '#111c22');
  gradient.addColorStop(1, '#070d11');
  ctx.fillStyle = gradient;
  ctx.fillRect(0, 0, w, h);
  ctx.strokeStyle = '#a7844b';
  ctx.lineWidth = 4;
  ctx.strokeRect(10, 10, w - 20, h - 20);
  ctx.fillStyle = '#e8c98a';
  ctx.font = `700 22px ${FONT}`;
  ctx.letterSpacing = '4px';
  ctx.fillText(visual.quoteLabel, 44, 62);
  ctx.fillStyle = '#f2f5f4';
  ctx.font = `800 40px ${FONT}`;
  ctx.letterSpacing = '0px';
  ctx.fillText(quote.name ?? 'Pilih parfum', 44, 126, w - 88);
  ctx.fillStyle = '#9bb2b8';
  ctx.font = `500 22px ${FONT}`;
  ctx.fillText(`${quote.variant ?? 'EDP'}  ·  ${quote.family ?? 'Parfum'}`, 44, 166);
  ctx.fillStyle = '#d8e2e3';
  ctx.font = `500 21px ${FONT}`;
  const notes = Object.values(quote.notes ?? {}).flat().join(' · ');
  ctx.fillText(notes, 44, 210, w - 88);
  ctx.fillStyle = '#e8c98a';
  ctx.font = `800 46px ${FONT}`;
  ctx.fillText(quote.price ? `Rp${quote.price.toLocaleString('id-ID')}` : 'Hubungi kak', 44, 286);
  ctx.fillStyle = '#f6f1e4';
  ctx.font = `800 27px ${FONT}`;
  ctx.fillText(`DM KATA KUNCI ${quote.cta ?? 'QUOTE'}`, 44, h - 62);
  ctx.fillStyle = '#7f959b';
  ctx.font = `400 15px ${FONT}`;
  ctx.fillText('Harga contoh · wajib diverifikasi sebelum transaksi', 44, h - 32);
}

export function drawWrapped(ctx, text, x, y, maxWidth, lineHeight, maxLines = 3) {
  const words = String(text ?? '').split(/\s+/).filter(Boolean);
  const lines = [];
  let current = '';
  for (const word of words) {
    const candidate = current ? `${current} ${word}` : word;
    if (ctx.measureText(candidate).width > maxWidth && current) {
      lines.push(current);
      current = word;
      if (lines.length === maxLines) break;
    } else {
      current = candidate;
    }
  }
  if (current && lines.length < maxLines) lines.push(current);
  lines.forEach((line, index) => ctx.fillText(line, x, y + index * lineHeight));
  return lines.length;
}

/** Papan meja bergaya LED: penjelasan bau, pewarna, dan cara buka tutup. */
function drawAromaBoard(ctx, w, h, info = {}) {
  const gradient = ctx.createLinearGradient(0, 0, w, h);
  gradient.addColorStop(0, '#04110f');
  gradient.addColorStop(1, '#02090c');
  ctx.fillStyle = gradient;
  ctx.fillRect(0, 0, w, h);
  ctx.fillStyle = 'rgba(88, 255, 218, 0.035)';
  for (let y = 0; y < h; y += 7) ctx.fillRect(0, y, w, 2);

  ctx.shadowColor = '#37f3c8';
  ctx.shadowBlur = 22;
  ctx.strokeStyle = '#37f3c8';
  ctx.lineWidth = 4;
  ctx.strokeRect(14, 14, w - 28, h - 28);
  ctx.shadowBlur = 0;

  ctx.textAlign = 'left';
  ctx.textBaseline = 'alphabetic';
  ctx.fillStyle = '#7df6da';
  ctx.font = `700 20px ${FONT}`;
  ctx.letterSpacing = '5px';
  ctx.fillText(`LED AROMA · MODEL #${String(info.number ?? 1).padStart(2, '0')}`, 42, 60);
  ctx.letterSpacing = '0px';

  ctx.shadowColor = '#ffd48a';
  ctx.shadowBlur = 18;
  ctx.fillStyle = '#ffd48a';
  ctx.font = `800 38px ${FONT}`;
  ctx.fillText('AKAN BERBAU SEPERTI', 42, 116);
  ctx.shadowBlur = 0;

  ctx.shadowColor = '#37f3c8';
  ctx.shadowBlur = 14;
  ctx.fillStyle = '#d6fff3';
  ctx.font = `700 27px ${FONT}`;
  const used = drawWrapped(ctx, info.smell ?? 'Aroma menunggu pilihan penonton.', 42, 164, w - 84, 36, 2);
  ctx.shadowBlur = 0;

  const notesTop = 164 + used * 36 + 16;
  const notes = info.notes ?? {};
  const rows = [
    ['TOP', notes.top ?? '—'],
    ['HEART', notes.heart ?? '—'],
    ['BASE', notes.base ?? '—'],
  ];
  rows.forEach(([label, value], index) => {
    const y = notesTop + index * 38;
    ctx.fillStyle = '#123a35';
    ctx.fillRect(42, y - 24, w - 84, 34);
    ctx.fillStyle = '#7df6da';
    ctx.font = `800 18px ${FONT}`;
    ctx.fillText(label, 58, y);
    ctx.fillStyle = '#e8fff8';
    ctx.font = `600 21px ${FONT}`;
    ctx.fillText(value, 158, y, w - 220);
  });

  const footY = h - 108;
  ctx.fillStyle = new THREE.Color(info.liquid ?? '#37f3c8').getStyle();
  ctx.beginPath();
  ctx.arc(64, footY + 6, 20, 0, Math.PI * 2);
  ctx.fill();
  ctx.strokeStyle = '#d6fff3';
  ctx.lineWidth = 2;
  ctx.stroke();
  ctx.fillStyle = '#d6fff3';
  ctx.font = `700 20px ${FONT}`;
  ctx.fillText(`PEWARNA: ${info.dyeName ?? 'Bening Kristal'}`, 98, footY - 2);
  ctx.fillStyle = '#9fd8cb';
  ctx.font = `500 17px ${FONT}`;
  const finishLabel = info.finish === 'matte' ? 'Matte' : 'Bening';
  const capFinishLabel = info.capFinish === 'silver' ? 'Silver'
    : info.capFinish === 'silverRing' ? 'Silver + cincin'
      : info.capFinish === 'blackRim' ? 'Hitam tekstur + rim' : 'Hitam';
  ctx.fillText(
    `${finishLabel} · TUTUP ${capFinishLabel} · ${info.capHint ?? 'diputar lalu diangkat'}`,
    98, footY + 26,
  );
  ctx.fillStyle = '#5e9c90';
  ctx.font = `500 15px ${FONT}`;
  ctx.fillText(`${info.model ?? 'Diamond Slim'} · ${info.aroma ?? 'Fresh Citrus'} · simulasi LIVE`, 42, h - 34);
}

export function createWorld(canvas, {
  transparent = false,
  quality = 'medium',
  brand = null,
  apiBase = '/api',
  onGiftServe = null,
  onBottleZoom = null,
  onShapeSelect = null,
  orientation = 'auto',
} = {}) {
  const visual = visualFromBrand(brand);
  const qualityName = QUALITY_PRESETS[quality] ? quality : 'medium';
  const preset = QUALITY_PRESETS[qualityName];
  let pixelRatio = Math.min(window.devicePixelRatio || 1, preset.pixelRatio);
  const renderer = new THREE.WebGLRenderer({
    canvas, antialias: preset.pixelRatio > 1, alpha: transparent, powerPreference: 'high-performance',
  });
  renderer.setPixelRatio(pixelRatio);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.05;
  renderer.shadowMap.enabled = preset.shadows;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  // Cairan dipotong bidang datar agar permukaannya tetap rata saat volumenya naik.
  renderer.localClippingEnabled = true;
  if (!transparent) {
    renderer.setClearColor(0x070c10, 1);
  } else {
    renderer.setClearColor(0x000000, 0);
  }

  const scene = new THREE.Scene();
  if (!transparent) {
    scene.background = new THREE.Color(0x070c10);
    scene.fog = new THREE.FogExp2(0x070c10, 0.03);
  }

  // TikTok LIVE di HP memakai frame 9:16. `orientation=vertical` memaksa layout
  // vertikal walau browser host sedang landscape (pratinjau OBS di desktop).
  let portrait = false;
  function detectOrientation() {
    if (orientation === 'vertical') return true;
    if (orientation === 'horizontal') return false;
    const width = canvas.clientWidth || window.innerWidth || 1;
    const height = canvas.clientHeight || window.innerHeight || 1;
    return height > width;
  }
  portrait = detectOrientation();
  let goals = portrait ? CAMERA_TALL : CAMERA_WIDE;

  const camera = new THREE.PerspectiveCamera(goals.boot.fov, 1, 0.1, 80);
  camera.position.set(...goals.boot.position);
  const goal = {
    position: new THREE.Vector3(...goals.boot.position),
    target: new THREE.Vector3(...goals.boot.target),
    fov: goals.boot.fov,
  };
  const lookAt = goal.target.clone();

  // Pencahayaan studio yang hangat dengan rim dingin.
  scene.add(new THREE.AmbientLight(0x7d97a3, 0.35));
  scene.add(new THREE.HemisphereLight(0xc7e0e8, 0x1d140d, 0.6));
  const key = new THREE.SpotLight(0xffd6a3, 110, 16, 0.58, 0.85, 2);
  key.position.set(2.6, 5.2, 3.4);
  key.target.position.set(0, 1.3, 0);
  key.castShadow = preset.shadows;
  key.shadow.mapSize.set(preset.shadowMap, preset.shadowMap);
  key.shadow.bias = -0.0003;
  scene.add(key, key.target);
  const fill = new THREE.PointLight(0x4fa8c6, 26, 12, 2);
  fill.position.set(-3.2, 2.4, 2.2);
  scene.add(fill);
  const rim = new THREE.SpotLight(0xffad5e, 65, 14, 0.7, 0.9, 2);
  rim.position.set(0.4, 3.4, -3.2);
  rim.target.position.set(0, 1.4, 0);
  scene.add(rim, rim.target);

  // Lantai beton dari tekstur CC0 Poly Haven.
  const textureLoader = new THREE.TextureLoader();
  const floorMap = textureLoader.load(`${ASSETS}/textures/concrete_floor_02_diff_1k.jpg`);
  const floorRough = textureLoader.load(`${ASSETS}/textures/concrete_floor_02_rough_1k.jpg`);
  const floorNormal = textureLoader.load(`${ASSETS}/textures/concrete_floor_02_nor_gl_1k.jpg`);
  for (const texture of [floorMap, floorRough, floorNormal]) {
    texture.wrapS = THREE.RepeatWrapping;
    texture.wrapT = THREE.RepeatWrapping;
    texture.repeat.set(4, 4);
  }
  floorMap.colorSpace = THREE.SRGBColorSpace;
  const floor = new THREE.Mesh(
    new THREE.PlaneGeometry(18, 18),
    new THREE.MeshStandardMaterial({ map: floorMap, roughnessMap: floorRough, normalMap: floorNormal, roughness: 0.95, color: 0x6d7477 }),
  );
  floor.rotation.x = -Math.PI / 2;
  floor.receiveShadow = true;
  scene.add(floor);

  // Dinding gelap dengan rel kuningan.
  const wall = new THREE.Mesh(
    new THREE.PlaneGeometry(18, 7),
    new THREE.MeshStandardMaterial({ color: 0x0e171b, roughness: 0.92, metalness: 0.05 }),
  );
  wall.position.set(0, 3, -4.2);
  wall.receiveShadow = true;
  scene.add(wall);
  const brass = new THREE.MeshStandardMaterial({ color: 0x7c6035, metalness: 0.92, roughness: 0.28 });
  const slatGeometry = new THREE.BoxGeometry(0.028, 6.8, 0.045);
  for (let index = 0; index < 26; index += 1) {
    const slat = new THREE.Mesh(slatGeometry, brass);
    slat.position.set(-4.8 + index * 0.385, 3, -4.14);
    scene.add(slat);
  }

  // Plinth + podium.
  const plinth = new THREE.Mesh(
    new THREE.CylinderGeometry(0.88, 0.98, 0.9, 64),
    new THREE.MeshStandardMaterial({ color: 0x151d21, roughness: 0.7, metalness: 0.2 }),
  );
  plinth.position.y = 0.45;
  plinth.castShadow = true;
  plinth.receiveShadow = true;
  scene.add(plinth);
  const podium = new THREE.Mesh(
    new THREE.CylinderGeometry(1.08, 1.04, 0.16, 64),
    new THREE.MeshStandardMaterial({ color: 0x26333a, roughness: 0.28, metalness: 0.75 }),
  );
  podium.position.y = 0.98;
  podium.castShadow = true;
  scene.add(podium);
  const ring = new THREE.Mesh(new THREE.TorusGeometry(1.02, 0.014, 8, 96), new THREE.MeshBasicMaterial({ color: 0xd9a85f }));
  ring.rotation.x = Math.PI / 2;
  ring.position.y = 1.065;
  scene.add(ring);

  // Plakat identitas (teks menempel pada benda).
  const plaqueArt = makeTexture(1024, 256, (ctx, w, h) => drawPlaque(ctx, w, h, `ATELIER AROMA · ${visual.wordmark}`, visual));
  const plaque = new THREE.Mesh(
    new THREE.PlaneGeometry(3.5, 0.875),
    new THREE.MeshStandardMaterial({ map: plaqueArt.texture, roughness: 0.65, metalness: 0.25 }),
  );
  plaque.position.set(0, 2.85, -4.08);
  scene.add(plaque);

  // Papan paket koin untuk penonton baru — teks menempel pada papan fisik.
  const coinArt = makeTexture(1024, 768, (ctx, w, h) => drawCoinBoard(ctx, w, h, visual));
  const coinBoard = new THREE.Group();
  coinBoard.position.set(-3.15, 1.95, 0.6);
  coinBoard.rotation.y = 0.42;
  const coinFrame = new THREE.Mesh(new THREE.BoxGeometry(2.35, 1.8, 0.07), brass);
  coinBoard.add(coinFrame);
  const coinFace = new THREE.Mesh(
    new THREE.PlaneGeometry(2.23, 1.68),
    new THREE.MeshBasicMaterial({ map: coinArt.texture }),
  );
  coinFace.position.z = 0.041;
  coinBoard.add(coinFace);
  scene.add(coinBoard);

  // Papan antrian gift: daftar viewer yang sudah saweran, bisa diklik untuk "Layani".
  const queueArt = makeTexture(768, 512, (ctx, w, h) => drawGiftQueue(ctx, w, h, []));
  const queueBoard = new THREE.Group();
  queueBoard.position.set(3.25, 1.9, 1.15);
  queueBoard.rotation.y = -0.42;
  const queueFrame = new THREE.Mesh(new THREE.BoxGeometry(2.45, 1.7, 0.07), brass);
  queueBoard.add(queueFrame);
  const queueFace = new THREE.Mesh(
    new THREE.PlaneGeometry(2.33, 1.58),
    new THREE.MeshBasicMaterial({ map: queueArt.texture }),
  );
  queueFace.position.z = 0.041;
  queueBoard.add(queueFace);
  scene.add(queueBoard);

  // Botol hero berbahan kaca dengan cairan di dalamnya.
  let currentShape = shapeForNumber(1);
  // Pilihan manual konsol dipertahankan saat nomor botol berganti. Tanpa ini,
  // suntik/kocok/showcase dengan nomor mengembalikan tutup & warna ke bawaan model.
  let capOverride = null;
  let dyeOverride = null;
  const hero = new THREE.Group();
  hero.position.y = HERO_Y;
  scene.add(hero);
  const glassMaterial = preset.transmission
    ? new THREE.MeshPhysicalMaterial({
      color: 0x9fd7e2, transmission: 0.94, roughness: 0.06, thickness: 0.45,
      ior: 1.46, metalness: 0.02, clearcoat: 1, clearcoatRoughness: 0.06,
      envMapIntensity: 1.4, transparent: true,
    })
    : new THREE.MeshStandardMaterial({
      color: 0x9fd7e2, roughness: 0.16, metalness: 0.18,
      envMapIntensity: 1.2, transparent: true, opacity: 0.72,
    });
  // Botol matte/frosted dari foto: transmisi rendah, permukaan buram.
  const matteGlassMaterial = preset.transmission
    ? new THREE.MeshPhysicalMaterial({
      color: 0xdfe7e6, transmission: 0.32, roughness: 0.72, thickness: 0.38,
      ior: 1.45, metalness: 0.02, clearcoat: 0.15, clearcoatRoughness: 0.6,
      envMapIntensity: 0.9, transparent: true, opacity: 0.96,
    })
    : new THREE.MeshStandardMaterial({
      color: 0xdfe7e6, roughness: 0.82, metalness: 0.05,
      envMapIntensity: 0.8, transparent: true, opacity: 0.94,
    });
  const diamondTexture = makeDiamondTexture();
  const body = new THREE.Mesh(makeHeroBottleGeometry(currentShape), glassMaterial);
  body.castShadow = true;
  hero.add(body);

  // Kaki botol + cincin dasar: contact area yang jelas di atas podium, bukan potongan tajam.
  const foot = new THREE.Mesh(
    new THREE.CylinderGeometry(0.3, 0.315, 0.062, 32),
    new THREE.MeshStandardMaterial({ color: 0x233137, metalness: 0.78, roughness: 0.3 }),
  );
  foot.position.y = -0.505;
  foot.castShadow = true;
  hero.add(foot);
  const footRim = new THREE.Mesh(new THREE.TorusGeometry(0.307, 0.008, 8, 40), brass);
  footRim.rotation.x = Math.PI / 2;
  footRim.position.y = -0.534;
  hero.add(footRim);
  const contactArt = makeTexture(256, 256, (ctx, w, h) => {
    const glow = ctx.createRadialGradient(w / 2, h / 2, 10, w / 2, h / 2, w / 2);
    glow.addColorStop(0, 'rgba(0,0,0,0.62)');
    glow.addColorStop(1, 'rgba(0,0,0,0)');
    ctx.fillStyle = glow;
    ctx.fillRect(0, 0, w, h);
  });
  const contactShadow = new THREE.Mesh(
    new THREE.PlaneGeometry(0.92, 0.92),
    new THREE.MeshBasicMaterial({ map: contactArt.texture, transparent: true, depthWrite: false }),
  );
  contactShadow.rotation.x = -Math.PI / 2;
  contactShadow.position.y = 1.067;
  scene.add(contactShadow);

  const liquidClip = new THREE.Plane(new THREE.Vector3(0, -1, 0), 0);
  const LIQUID_BOTTOM = -0.38;
  const LIQUID_HEIGHT = 0.68;
  const liquidMaterial = preset.transmission
    ? new THREE.MeshPhysicalMaterial({
      color: 0x14566a, transmission: 0.35, roughness: 0.14, metalness: 0.05,
      transparent: true, opacity: 0.92, envMapIntensity: 1.1,
      clippingPlanes: [liquidClip],
    })
    : new THREE.MeshStandardMaterial({
      color: 0x14566a, roughness: 0.22, metalness: 0.08,
      transparent: true, opacity: 0.94, envMapIntensity: 1,
      clippingPlanes: [liquidClip],
    });
  // Geometri penuh dipotong bidang datar; hanya ketinggian bidang yang berubah.
  const liquid = new THREE.Mesh(makeHeroBottleGeometry(currentShape, 0.08, LIQUID_HEIGHT), liquidMaterial);
  liquid.position.y = LIQUID_BOTTOM + LIQUID_HEIGHT / 2;
  hero.add(liquid);
  const liquidSurface = new THREE.Mesh(
    new RoundedBoxGeometry(0.535, 0.012, 0.255, 3, 0.005),
    new THREE.MeshStandardMaterial({
      color: 0x2f93a5, roughness: 0.08, metalness: 0.12,
      emissive: new THREE.Color(0x14566a), emissiveIntensity: 0.18,
      transparent: true, opacity: 0.95,
    }),
  );
  liquidSurface.visible = false;
  hero.add(liquidSurface);

  // Rak tutup: delapan mekanisme berbeda (ulir, mahkota, gabus, pompa, pipet,
  // magnet, bola, flip-top). Bagian yang bergerak dikumpulkan di capMoving.
  const capGroup = new THREE.Group();
  hero.add(capGroup);
  const capMaterial = new THREE.MeshStandardMaterial({ color: 0x1b2226, metalness: 0.9, roughness: 0.22 });
  const blackRimCapMaterial = new THREE.MeshStandardMaterial({
    color: 0x161a1d, metalness: 0.65, roughness: 0.42,
    bumpMap: makeCapKnurlTexture(), bumpScale: 0.018,
  });
  const silverCapMaterial = new THREE.MeshStandardMaterial({ color: 0xc7d0d2, metalness: 0.95, roughness: 0.24 });
  const steelRingMaterial = new THREE.MeshStandardMaterial({ color: 0xb9c2c4, metalness: 0.95, roughness: 0.18 });
  const corkMaterial = new THREE.MeshStandardMaterial({ color: 0xb8905d, roughness: 0.85, metalness: 0.05 });
  const pearlMaterial = new THREE.MeshStandardMaterial({
    color: 0xd9eef0, metalness: 0.35, roughness: 0.12, transparent: true, opacity: 0.9,
  });
  let capMoving = new THREE.Group();
  let capBaseY = 0.8;
  let capNeckY = 0.56;
  const capState = { style: 'spinLift', t: 0, target: 0, type: 'screw' };

  function buildCapAssembly(shape) {
    capGroup.traverse((child) => {
      if (child.isMesh && child.geometry) child.geometry.dispose();
    });
    capGroup.clear();
    const finish = shape.capFinish ?? 'black';
    capNeckY = shape.height / 2 + 0.11;
    capBaseY = capNeckY + (finish === 'silver' ? 0.3 : 0.18);
    const neck = new THREE.Mesh(
      new THREE.CylinderGeometry(0.085, 0.11, 0.18, 24),
      shape.finish === 'matte' ? matteGlassMaterial : glassMaterial,
    );
    neck.position.y = capNeckY;
    capGroup.add(neck);
    const collar = new THREE.Mesh(new THREE.CylinderGeometry(0.122, 0.122, 0.05, 24), brass);
    collar.position.y = capNeckY + 0.095;
    capGroup.add(collar);

    capMoving = new THREE.Group();
    capMoving.position.y = capBaseY;
    const type = shape.capType ?? 'screw';
    const material = finish === 'black' ? capMaterial
      : finish === 'blackRim' ? blackRimCapMaterial : silverCapMaterial;
    const capBody = new THREE.Mesh(makeCapGeometry(shape), material);
    capBody.castShadow = true;
    capMoving.add(capBody);

    if (finish === 'silver') {
      // Tutup silver tinggi dari foto: garis-garis vertikal halus.
      for (let index = 0; index < 12; index += 1) {
        const angle = (index / 12) * Math.PI * 2;
        const rib = new THREE.Mesh(new THREE.BoxGeometry(0.006, 0.36, 0.006), steelRingMaterial);
        rib.position.set(Math.cos(angle) * 0.108, 0, Math.sin(angle) * 0.108);
        rib.rotation.y = -angle;
        capMoving.add(rib);
      }
    } else if (finish === 'silverRing') {
      // Tutup silver pendek dengan cincin logam di leher.
      const ring = new THREE.Mesh(new THREE.TorusGeometry(0.112, 0.012, 8, 28), brass);
      ring.rotation.x = Math.PI / 2;
      ring.position.y = -0.11;
      capMoving.add(ring);
    } else if (finish === 'blackRim') {
      // Tutup hitam bertekstur dengan rim logam di atas dan bawah.
      for (const y of [-0.15, 0.15]) {
        const ring = new THREE.Mesh(new THREE.TorusGeometry(0.116, 0.012, 8, 28), brass);
        ring.rotation.x = Math.PI / 2;
        ring.position.y = y;
        capMoving.add(ring);
      }
    }
    capGroup.add(capMoving);
    capState.style = CAP_TYPES[type]?.style ?? 'lift';
    capState.type = type;
    capState.t = 0;
    capState.target = 0;
    capMoving.position.set(0, capBaseY, 0);
    capMoving.rotation.set(0, 0, 0);
  }
  buildCapAssembly(currentShape);

  let capTimer = null;
  function openCap() {
    if (capTimer) clearTimeout(capTimer);
    capState.target = 1;
  }
  function closeCap() { capState.target = 0; }
  function closeCapAfter(ms) {
    if (capTimer) clearTimeout(capTimer);
    capTimer = setTimeout(() => { closeCap(); capTimer = null; }, ms);
  }

  /**
   * Delapan mekanisme tutup benar-benar bergerak berbeda: ulir diputar,
   * mahkota diangkat, gabus dicabut, pompa ditekan, pipet ditarik, magnet
   * meluncur, bola digulingkan, flip-top berengsel.
   */
  function animateCap(dt) {
    const ease = 1 - Math.exp(-6 * dt);
    capState.t += (capState.target - capState.t) * ease;
    const t = THREE.MathUtils.clamp(capState.t, 0, 1);
    const lift = t * t * (3 - 2 * t);
    capMoving.position.set(0, capBaseY, 0);
    capMoving.rotation.set(0, 0, 0);
    switch (capState.style) {
      case 'spinLift':
        capMoving.rotation.y = lift * Math.PI * 2.4;
        capMoving.position.y += lift * 0.44;
        break;
      case 'pop':
        capMoving.position.y += Math.sin(lift * Math.PI * 0.5) * 0.58;
        break;
      case 'press':
        capMoving.position.y -= Math.sin(t * Math.PI * 4) * 0.07 * (1 - t);
        capMoving.position.y += lift * 0.12;
        break;
      case 'liftBulb':
        capMoving.position.y += lift * 0.5;
        capMoving.scale.setScalar(1 + lift * 0.12);
        break;
      case 'slide':
        capMoving.position.x += lift * 0.42;
        capMoving.position.y += lift * 0.08;
        break;
      case 'roll':
        capMoving.rotation.z += t * Math.PI * 2.2;
        capMoving.position.x += Math.sin(t * Math.PI * 2) * 0.1;
        capMoving.position.y += lift * 0.36;
        break;
      case 'flip':
        capMoving.rotation.z = -lift * 1.9;
        capMoving.position.x += lift * 0.06;
        break;
      case 'lift':
      default:
        capMoving.position.y += lift * 0.5;
        break;
    }
  }
  const labelArt = makeTexture(1024, 768, (ctx, w, h) => {
    ctx.fillStyle = '#eee7d7'; ctx.fillRect(0, 0, w, h);
  });
  const label = new THREE.Mesh(
    new THREE.PlaneGeometry(0.5, 0.375),
    new THREE.MeshStandardMaterial({ map: labelArt.texture, roughness: 0.82, metalness: 0 }),
  );
  label.position.set(0, -0.02, HERO_LABEL_Z);
  hero.add(label);
  const frameArt = makeTexture(512, 640, drawBottleFrame);
  const framePanel = new THREE.Mesh(
    new THREE.PlaneGeometry(1, 1),
    new THREE.MeshBasicMaterial({
      map: frameArt.texture, transparent: true, opacity: 0.8,
      depthWrite: false, side: THREE.DoubleSide,
    }),
  );
  framePanel.visible = false;
  hero.add(framePanel);

  // Tiga kandidat botol untuk babak scan.
  const candidates = new THREE.Group();
  candidates.visible = false;
  scene.add(candidates);
  const candidateMeshes = [];
  for (let index = 0; index < 3; index += 1) {
    const pedestal = new THREE.Mesh(
      new THREE.CylinderGeometry(0.42, 0.46, 0.16, 32),
      new THREE.MeshStandardMaterial({ color: 0x1b262b, metalness: 0.7, roughness: 0.35 }),
    );
    pedestal.position.set(-1.85 + index * 1.85, 0.42, 1.35);
    candidates.add(pedestal);
    const mini = new THREE.Group();
    // Pedestal atas y=0.50; dasar mini (0.95×0.62/2) bersentuhan di situ.
    mini.position.set(pedestal.position.x, 0.795, 1.35);
    mini.scale.setScalar(0.62);
    mini.add(new THREE.Mesh(new RoundedBoxGeometry(0.62, 0.95, 0.34, 4, 0.07), glassMaterial.clone()));
    const miniLiquid = new THREE.Mesh(new RoundedBoxGeometry(0.54, 0.5, 0.26, 4, 0.05), liquidMaterial.clone());
    // Botol mini punya posisi sendiri; jangan memakai bidang potong botol hero.
    miniLiquid.material.clippingPlanes = [];
    miniLiquid.position.y = -0.2;
    mini.add(miniLiquid);
    const miniCap = new THREE.Mesh(new THREE.CylinderGeometry(0.155, 0.155, 0.2, 24), capMaterial);
    miniCap.position.y = 0.59;
    mini.add(miniCap);
    const numberArt = makeTexture(128, 128, (ctx, w, h) => {
      ctx.fillStyle = '#0e171b'; ctx.fillRect(0, 0, w, h);
      ctx.strokeStyle = '#d9a85f'; ctx.lineWidth = 6; ctx.strokeRect(6, 6, w - 12, h - 12);
      ctx.fillStyle = '#f2e4c5'; ctx.font = `800 76px ${FONT}`; ctx.textAlign = 'center';
      ctx.fillText(String(index + 1), w / 2, 92);
    });
    const number = new THREE.Mesh(new THREE.PlaneGeometry(0.22, 0.22), new THREE.MeshBasicMaterial({ map: numberArt.texture, transparent: true }));
    number.position.set(pedestal.position.x, 0.84, 1.66);
    candidates.add(number);
    candidates.add(mini);
    candidateMeshes.push({ mini, miniLiquid });
  }

  // Rig pencampur: cincin berputar + tetesan bahan.
  const mixer = new THREE.Group();
  mixer.visible = false;
  scene.add(mixer);
  const mixerRing = new THREE.Mesh(new THREE.TorusGeometry(0.72, 0.018, 8, 96), new THREE.MeshBasicMaterial({ color: 0xe2b46a }));
  mixerRing.rotation.x = Math.PI / 2;
  mixerRing.position.y = 2.95;
  mixer.add(mixerRing);
  for (let index = 0; index < 3; index += 1) {
    const nozzle = new THREE.Mesh(
      new THREE.CylinderGeometry(0.035, 0.055, 0.28, 16),
      new THREE.MeshStandardMaterial({ color: 0xb99a63, metalness: 0.9, roughness: 0.25 }),
    );
    nozzle.position.set(-0.36 + index * 0.36, 2.82, 0);
    mixer.add(nozzle);
  }
  const dropCount = preset.drops;
  const drops = new THREE.InstancedMesh(
    new THREE.SphereGeometry(0.016, 8, 8),
    new THREE.MeshBasicMaterial({ color: 0xf1d39a, transparent: true, opacity: 0.85 }),
    dropCount,
  );
  mixer.add(drops);
  const dropState = Array.from({ length: dropCount }, () => ({
    x: (Math.random() - 0.5) * 0.7,
    z: (Math.random() - 0.5) * 0.4,
    speed: 0.6 + Math.random() * 1.2,
    phase: Math.random(),
  }));
  const dummy = new THREE.Object3D();

  // Gelembung halus menunjukkan cairan benar-benar bergerak saat mixing.
  const bubbleCount = qualityName === 'low' ? 8 : qualityName === 'medium' ? 14 : 22;
  const bubbleMaterial = new THREE.MeshBasicMaterial({
    color: 0xa9edf5, transparent: true, opacity: 0.5, depthWrite: false,
  });
  const bubbles = new THREE.InstancedMesh(new THREE.SphereGeometry(0.012, 8, 6), bubbleMaterial, bubbleCount);
  bubbles.visible = false;
  bubbles.frustumCulled = false;
  hero.add(bubbles);
  const bubbleState = Array.from({ length: bubbleCount }, () => ({
    x: (Math.random() - 0.5) * 0.42,
    z: (Math.random() - 0.5) * 0.18,
    speed: 0.16 + Math.random() * 0.32,
    phase: Math.random(),
    size: 0.45 + Math.random() * 0.9,
  }));

  // Mesin suntik: rel atas, syringe dengan plunger + jarum, dan aliran cairan.
  const injector = new THREE.Group();
  injector.visible = false;
  scene.add(injector);
  const machineMetal = new THREE.MeshStandardMaterial({ color: 0xa8c6cc, metalness: 0.92, roughness: 0.2 });
  const machineDark = new THREE.MeshStandardMaterial({ color: 0x16262c, metalness: 0.8, roughness: 0.3 });
  for (const dx of [-0.66, 0.66]) {
    const post = new THREE.Mesh(new THREE.CylinderGeometry(0.045, 0.055, 1.6, 16), machineDark);
    post.position.set(dx, 2.25, 0);
    injector.add(post);
  }
  const crossbar = new THREE.Mesh(new THREE.BoxGeometry(1.5, 0.1, 0.16), machineMetal);
  crossbar.position.y = 3.0;
  injector.add(crossbar);
  const syringe = new THREE.Group();
  syringe.position.y = 2.68;
  injector.add(syringe);
  const barrel = new THREE.Mesh(
    new THREE.CylinderGeometry(0.12, 0.12, 0.46, 20),
    new THREE.MeshPhysicalMaterial({
      color: 0xcfe9ef, transmission: 0.55, roughness: 0.08, transparent: true,
      opacity: 0.72, metalness: 0.05, thickness: 0.1,
    }),
  );
  syringe.add(barrel);
  const plunger = new THREE.Mesh(new THREE.CylinderGeometry(0.1, 0.1, 0.24, 16), machineMetal);
  plunger.position.y = 0.32;
  syringe.add(plunger);
  const plungerHead = new THREE.Mesh(new THREE.BoxGeometry(0.26, 0.035, 0.26), machineMetal);
  plungerHead.position.y = 0.45;
  syringe.add(plungerHead);
  const needle = new THREE.Mesh(new THREE.CylinderGeometry(0.011, 0.014, 0.44, 10), machineMetal);
  needle.position.y = -0.45;
  syringe.add(needle);
  const injectorRim = new THREE.Mesh(new THREE.TorusGeometry(0.16, 0.012, 8, 32), brass);
  injectorRim.rotation.x = Math.PI / 2;
  injectorRim.position.y = 2.92;
  injector.add(injectorRim);
  const injectStream = new THREE.Mesh(
    new THREE.CylinderGeometry(0.015, 0.008, 0.6, 10),
    new THREE.MeshBasicMaterial({ color: 0x8adfec, transparent: true, opacity: 0.8 }),
  );
  injectStream.visible = false;
  injector.add(injectStream);
  const injectDropCount = 12;
  const injectDrops = new THREE.InstancedMesh(
    new THREE.SphereGeometry(0.014, 8, 6),
    new THREE.MeshBasicMaterial({ color: 0x8adfec, transparent: true, opacity: 0.9 }),
    injectDropCount,
  );
  injector.add(injectDrops);
  const injectState = { t: 0, active: false, duration: 3.2 };

  // Mesin kocok: penjepit, cincin giroskop, dan percikan dramatis.
  const shaker = new THREE.Group();
  shaker.visible = false;
  scene.add(shaker);
  for (const dx of [-0.82, 0.82]) {
    const arm = new THREE.Mesh(new THREE.BoxGeometry(0.08, 0.62, 0.12), machineMetal);
    arm.position.set(dx, 1.6, 0);
    shaker.add(arm);
    const pad = new THREE.Mesh(new THREE.BoxGeometry(0.05, 0.16, 0.2), machineDark);
    pad.position.set(dx * 0.93, 1.6, 0);
    shaker.add(pad);
  }
  const gyroA = new THREE.Mesh(new THREE.TorusGeometry(0.6, 0.014, 8, 48), brass);
  gyroA.position.y = 1.62;
  gyroA.rotation.x = 1.1;
  shaker.add(gyroA);
  const gyroB = new THREE.Mesh(new THREE.TorusGeometry(0.68, 0.014, 8, 48), machineMetal);
  gyroB.position.y = 1.62;
  gyroB.rotation.z = 0.9;
  shaker.add(gyroB);
  const sparkCount = preset.particles;
  const sparks = new THREE.InstancedMesh(
    new THREE.SphereGeometry(0.012, 6, 5),
    new THREE.MeshBasicMaterial({
      color: 0xffd48a, transparent: true, opacity: 0.85,
      blending: THREE.AdditiveBlending, depthWrite: false,
    }),
    sparkCount,
  );
  sparks.frustumCulled = false;
  shaker.add(sparks);
  const sparkState = Array.from({ length: sparkCount }, () => ({
    angle: Math.random() * Math.PI * 2,
    radius: 0.45 + Math.random() * 0.5,
    speed: 1.6 + Math.random() * 3.4,
    phase: Math.random(),
  }));
  const shakeState = { t: 0, active: false, duration: 4.4, intensity: 0 };
  const colorTween = {
    active: false, t: 0, duration: 2.8,
    from: new THREE.Color(0x14566a), to: new THREE.Color(0x14566a),
  };

  // Bangku peracikan standar maklon: empat ampul esensial, timbangan presisi,
  // lembar formula batch, kolom filtrasi, dan lampu QC. Semua jadi benda fisik
  // di dalam frame, bukan teks mengambang (pagar visual teater tetap terjaga).
  const lab = new THREE.Group();
  lab.visible = false;
  scene.add(lab);
  const labGlass = new THREE.MeshPhysicalMaterial({
    color: 0xd6f0f2, transmission: 0.72, roughness: 0.06, transparent: true,
    opacity: 0.58, metalness: 0.02, thickness: 0.08,
  });
  const labRail = new THREE.Mesh(new THREE.BoxGeometry(2.35, 0.06, 0.16), machineMetal);
  labRail.position.set(0, 3.02, 0.12);
  lab.add(labRail);
  for (const dx of [-1.12, 1.12]) {
    const post = new THREE.Mesh(new THREE.CylinderGeometry(0.028, 0.034, 1.12, 12), machineDark);
    post.position.set(dx, 2.5, 0.12);
    lab.add(post);
  }

  const vialColors = ['#d9a441', '#d9647f', '#7c6035', '#a9dbe4'];
  const vials = vialColors.map((hex, index) => {
    const group = new THREE.Group();
    const x = -0.87 + index * 0.58;
    const baseY = 2.72;
    group.position.set(x, baseY, 0.12);
    const tube = new THREE.Mesh(new THREE.CylinderGeometry(0.075, 0.075, 0.36, 16), labGlass);
    group.add(tube);
    const essence = new THREE.Mesh(
      new THREE.CylinderGeometry(0.062, 0.062, 0.24, 16),
      new THREE.MeshBasicMaterial({ color: hex, transparent: true, opacity: 0.88 }),
    );
    essence.position.y = -0.05;
    group.add(essence);
    const neck = new THREE.Mesh(new THREE.CylinderGeometry(0.028, 0.028, 0.12, 12), labGlass);
    neck.position.y = 0.24;
    group.add(neck);
    const dropper = new THREE.Mesh(new THREE.CylinderGeometry(0.045, 0.045, 0.08, 12), brass);
    dropper.position.y = 0.32;
    group.add(dropper);
    lab.add(group);
    return { group, x, baseY };
  });

  const processDropCount = 48;
  const processDrops = new THREE.InstancedMesh(
    new THREE.SphereGeometry(0.013, 8, 6),
    new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.92 }),
    processDropCount,
  );
  processDrops.frustumCulled = false;
  processDrops.visible = false;
  for (let index = 0; index < processDropCount; index += 1) {
    processDrops.setColorAt(index, new THREE.Color(vialColors[index % vialColors.length]));
  }
  if (processDrops.instanceColor) processDrops.instanceColor.needsUpdate = true;
  lab.add(processDrops);

  const formulaArt = makeTexture(768, 512, (ctx, w, h) => drawFormulaSheet(ctx, w, h, {}));
  const formulaPanel = new THREE.Group();
  formulaPanel.position.set(-1.55, 2.05, -0.15);
  formulaPanel.rotation.y = 0.34;
  const formulaFrame = new THREE.Mesh(new THREE.BoxGeometry(1.7, 1.18, 0.06), brass);
  formulaPanel.add(formulaFrame);
  const formulaScreen = new THREE.Mesh(
    new THREE.PlaneGeometry(1.58, 1.06),
    new THREE.MeshBasicMaterial({ map: formulaArt.texture }),
  );
  formulaScreen.position.z = 0.035;
  formulaPanel.add(formulaScreen);
  lab.add(formulaPanel);

  const scaleArt = makeTexture(640, 360, (ctx, w, h) => drawScaleReadout(ctx, w, h, {}));
  const scalePanel = new THREE.Group();
  scalePanel.position.set(1.5, 2.02, -0.1);
  scalePanel.rotation.y = -0.34;
  const scaleFrame = new THREE.Mesh(new THREE.BoxGeometry(1.42, 0.86, 0.06), brass);
  scalePanel.add(scaleFrame);
  const scaleScreen = new THREE.Mesh(
    new THREE.PlaneGeometry(1.3, 0.74),
    new THREE.MeshBasicMaterial({ map: scaleArt.texture }),
  );
  scaleScreen.position.z = 0.035;
  scalePanel.add(scaleScreen);
  lab.add(scalePanel);

  // Filtrasi: corong + kertas filter + labu takar di sisi kanan botol hero.
  const filterRig = new THREE.Group();
  filterRig.position.set(0.9, 1.42, 0.42);
  const funnel = new THREE.Mesh(new THREE.ConeGeometry(0.2, 0.26, 20, 1, true), labGlass);
  funnel.rotation.x = Math.PI;
  funnel.position.y = 0.32;
  filterRig.add(funnel);
  const filterPaper = new THREE.Mesh(
    new THREE.CircleGeometry(0.17, 20),
    new THREE.MeshBasicMaterial({ color: 0xe5d7c3, side: THREE.DoubleSide }),
  );
  filterPaper.rotation.x = -Math.PI / 2;
  filterPaper.position.y = 0.2;
  filterRig.add(filterPaper);
  const flask = new THREE.Mesh(new THREE.SphereGeometry(0.19, 20, 14), labGlass);
  flask.position.y = -0.08;
  filterRig.add(flask);
  const flaskLiquid = new THREE.Mesh(
    new THREE.SphereGeometry(0.16, 18, 12),
    new THREE.MeshBasicMaterial({ color: 0x2fa9c4, transparent: true, opacity: 0.75 }),
  );
  flaskLiquid.position.y = -0.11;
  flaskLiquid.scale.y = 0.7;
  filterRig.add(flaskLiquid);
  const filterStream = new THREE.Mesh(
    new THREE.CylinderGeometry(0.008, 0.008, 0.24, 8),
    new THREE.MeshBasicMaterial({ color: 0xa9dbe4, transparent: true, opacity: 0.8 }),
  );
  filterStream.position.y = 0.08;
  filterStream.visible = false;
  filterRig.add(filterStream);
  lab.add(filterRig);

  // Lampu UV QC menyapu botol saat tahap kontrol mutu.
  const qcLamp = new THREE.Group();
  qcLamp.position.set(-0.95, 2.5, 0.55);
  qcLamp.add(new THREE.Mesh(new THREE.CylinderGeometry(0.1, 0.14, 0.2, 16), machineDark));
  const lampBeam = new THREE.Mesh(
    new THREE.ConeGeometry(0.5, 1.5, 24, 1, true),
    new THREE.MeshBasicMaterial({
      color: 0x8adfec, transparent: true, opacity: 0.13,
      blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide,
    }),
  );
  lampBeam.position.y = -0.85;
  lampBeam.visible = false;
  qcLamp.add(lampBeam);
  lab.add(qcLamp);

  const processRing = new THREE.Mesh(
    new THREE.TorusGeometry(0.78, 0.016, 8, 64),
    new THREE.MeshBasicMaterial({ color: 0xe2b46a, transparent: true, opacity: 0.55 }),
  );
  processRing.rotation.x = Math.PI / 2;
  processRing.position.y = 2.32;
  processRing.visible = false;
  lab.add(processRing);

  const processSparkCount = preset.particles;
  const processSparks = new THREE.InstancedMesh(
    new THREE.SphereGeometry(0.012, 6, 5),
    new THREE.MeshBasicMaterial({
      color: 0xffd48a, transparent: true, opacity: 0.9,
      blending: THREE.AdditiveBlending, depthWrite: false,
    }),
    processSparkCount,
  );
  processSparks.frustumCulled = false;
  processSparks.visible = false;
  lab.add(processSparks);
  const processSparkState = Array.from({ length: processSparkCount }, () => ({
    angle: Math.random() * Math.PI * 2,
    radius: 0.4 + Math.random() * 0.55,
    speed: 1.4 + Math.random() * 2.6,
    phase: Math.random(),
  }));

  const processArtState = {
    formula: null, stageId: null, progress: 0, pass: false,
    grams: 0, lastGrams: -1, rowKey: '',
  };
  const processState = {
    active: false, t: 0, startedAt: 0, timer: null, stageIndex: -1, onStage: null, onDone: null,
  };
  function redrawFormulaSheet() {
    formulaArt.ctx.clearRect(0, 0, formulaArt.canvas.width, formulaArt.canvas.height);
    drawFormulaSheet(formulaArt.ctx, formulaArt.canvas.width, formulaArt.canvas.height, {
      formula: processArtState.formula,
      stageId: processArtState.stageId,
      progress: processArtState.progress,
      pass: processArtState.pass,
    });
    formulaArt.texture.needsUpdate = true;
  }
  function redrawScale(force = false) {
    const grams = Math.round(processArtState.grams * 10) / 10;
    if (!force && grams === processArtState.lastGrams) return;
    processArtState.lastGrams = grams;
    scaleArt.ctx.clearRect(0, 0, scaleArt.canvas.width, scaleArt.canvas.height);
    drawScaleReadout(scaleArt.ctx, scaleArt.canvas.width, scaleArt.canvas.height, {
      grams,
      target: processArtState.formula?.totalGrams ?? 50,
      stageId: processArtState.stageId,
    });
    scaleArt.texture.needsUpdate = true;
  }

  function clearProcessTimer() {
    if (processState.timer !== null) {
      clearInterval(processState.timer);
      processState.timer = null;
    }
  }

  /** Selesaikan SOP sekali saja, termasuk saat render WebGL sedang lambat. */
  function finishProcess() {
    if (!processState.active) return;
    processArtState.pass = true;
    processArtState.progress = 1;
    processArtState.grams = processArtState.formula?.totalGrams ?? 50;
    redrawFormulaSheet();
    redrawScale(true);
    processState.active = false;
    processState.startedAt = 0;
    clearProcessTimer();
    processDrops.visible = false;
    processSparks.visible = false;
    filterStream.visible = false;
    lampBeam.visible = false;
    processRing.visible = false;
    closeCap();
    if (processAromaActive) {
      processAromaActive = false;
      processAroma = '';
      redrawAromaBoard();
    }
    if (typeof processState.onDone === 'function') {
      processState.onDone({ batchId: processArtState.formula?.batchId });
    }
  }

  /**
   * Jalan-logika SOP memakai waktu nyata, bukan dt render. Render headless atau
   * PC lambat boleh lambat menggambar, tetapi status enam tahap tetap tepat.
   */
  function syncProcessState() {
    if (!processState.active) return null;
    processState.t = Math.min(
      PROCESS_TOTAL_MS,
      Math.max(0, performance.now() - processState.startedAt),
    );
    const { index, stage, progress } = stageAt(processState.t);
    if (index !== processState.stageIndex) {
      processState.stageIndex = index;
      processArtState.stageId = stage.id;
      processArtState.pass = false;
      redrawFormulaSheet();
      if (typeof processState.onStage === 'function') {
        processState.onStage({ ...stage, index, batchId: processArtState.formula?.batchId });
      }
    }
    const rowCount = processArtState.formula?.materials.length ?? 4;
    const rowKey = `${stage.id}:${Math.floor(progress * rowCount)}`;
    if (rowKey !== processArtState.rowKey) {
      processArtState.rowKey = rowKey;
      redrawFormulaSheet();
    }
    processArtState.progress = progress;
    // Angka timbangan mengikuti jam nyata, bukan kecepatan frame WebGL.
    const materials = processArtState.formula?.materials ?? [];
    if (stage.id === 'dose') {
      const span = progress * materials.length;
      processArtState.grams = materials.reduce((sum, material, materialIndex) => (
        sum + material.grams * Math.max(0, Math.min(1, span - materialIndex))
      ), 0);
    } else if (index > 1) {
      processArtState.grams = processArtState.formula?.totalGrams ?? 50;
    }
    redrawScale();
    if (index >= 2) closeCap();
    if (processState.t >= PROCESS_TOTAL_MS) {
      finishProcess();
      return null;
    }
    return { index, stage, progress };
  }

  // Partikel aroma.
  const particleCount = preset.particles;
  const positions = new Float32Array(particleCount * 3);
  for (let index = 0; index < particleCount; index += 1) {
    const angle = Math.random() * Math.PI * 2;
    const radius = 0.65 + Math.random() * 0.85;
    positions[index * 3] = Math.cos(angle) * radius;
    positions[index * 3 + 1] = 1.1 + Math.random() * 2.1;
    positions[index * 3 + 2] = Math.sin(angle) * radius;
  }
  const particleGeometry = new THREE.BufferGeometry();
  particleGeometry.setAttribute('position', new THREE.BufferAttribute(positions, 3));
  const particleMaterial = new THREE.PointsMaterial({
    color: 0x8adfec, size: 0.028, transparent: true, opacity: 0.6,
    blending: THREE.AdditiveBlending, depthWrite: false,
  });
  const particles = new THREE.Points(particleGeometry, particleMaterial);
  scene.add(particles);

  // Monitor QC (chat simulasi) dan panel quotation: keduanya benda fisik.
  const monitorArt = makeTexture(768, 384, (ctx, w, h) => drawMonitor(ctx, w, h, []));
  const monitor = new THREE.Group();
  monitor.position.set(-2.75, 1.65, -1.6);
  monitor.rotation.y = 0.5;
  monitor.visible = false;
  const monitorFrame = new THREE.Mesh(new THREE.BoxGeometry(1.86, 1.06, 0.08), brass);
  monitor.add(monitorFrame);
  const monitorScreen = new THREE.Mesh(
    new THREE.PlaneGeometry(1.72, 0.92),
    new THREE.MeshBasicMaterial({ map: monitorArt.texture }),
  );
  monitorScreen.position.z = 0.046;
  monitor.add(monitorScreen);
  scene.add(monitor);

  const quoteArt = makeTexture(768, 512, (ctx, w, h) => drawQuote(ctx, w, h, {}, visual));
  const quotePanel = new THREE.Group();
  quotePanel.position.set(2.65, 1.72, -0.15);
  quotePanel.rotation.y = -0.42;
  quotePanel.visible = false;
  const quoteFrame = new THREE.Mesh(new THREE.BoxGeometry(2.06, 1.4, 0.07), brass);
  quotePanel.add(quoteFrame);
  const quoteScreen = new THREE.Mesh(
    new THREE.PlaneGeometry(1.94, 1.28),
    new THREE.MeshBasicMaterial({ map: quoteArt.texture }),
  );
  quoteScreen.position.z = 0.041;
  quotePanel.add(quoteScreen);
  scene.add(quotePanel);

  // Meja QC untuk model mikroskop dari Poly Haven.
  const tableTop = new THREE.Mesh(
    new THREE.BoxGeometry(2.0, 0.08, 0.9),
    new THREE.MeshStandardMaterial({ color: 0x39474d, metalness: 0.7, roughness: 0.35 }),
  );
  tableTop.position.set(3.1, 0.94, -2.5);
  tableTop.castShadow = true;
  scene.add(tableTop);
  for (const dx of [-0.85, 0.85]) {
    for (const dz of [-0.35, 0.35]) {
      const leg = new THREE.Mesh(new THREE.CylinderGeometry(0.035, 0.035, 0.9, 12), brass);
      leg.position.set(3.1 + dx, 0.45, -2.5 + dz);
      scene.add(leg);
    }
  }

  // Papan LED di meja: menjelaskan seperti apa bau akhirnya, warna pewarna,
  // dan cara mekanisme tutup dibuka. Self-lit + lampu hijau sekitar papan.
  const aromaArt = makeTexture(768, 512, (ctx, w, h) => drawAromaBoard(ctx, w, h, describeBottle(1)));
  const aromaBoard = new THREE.Group();
  aromaBoard.position.set(3.05, 1.43, -2.13);
  aromaBoard.rotation.y = -0.34;
  const aromaFrame = new THREE.Mesh(
    new THREE.BoxGeometry(1.94, 1.32, 0.06),
    new THREE.MeshStandardMaterial({
      color: 0x123a35, emissive: 0x1fa889, emissiveIntensity: 0.7,
      metalness: 0.55, roughness: 0.32,
    }),
  );
  aromaBoard.add(aromaFrame);
  const aromaFace = new THREE.Mesh(
    new THREE.PlaneGeometry(1.82, 1.2),
    new THREE.MeshBasicMaterial({ map: aromaArt.texture }),
  );
  aromaFace.position.z = 0.036;
  aromaBoard.add(aromaFace);
  const aromaGlow = new THREE.PointLight(0x37f3c8, 6, 3.4, 2);
  aromaGlow.position.set(0, 0, 0.6);
  aromaBoard.add(aromaGlow);
  scene.add(aromaBoard);

  let customAroma = '';
  // Teks formula hanya dipajang selama SOP; aroma pilihan host tetap tersimpan
  // dan kembali muncul begitu adegan peracikan selesai atau diganti.
  let processAroma = '';
  let processAromaActive = false;
  function aromaInfo() {
    const base = describeBottle(currentShape.number);
    return {
      ...base,
      model: currentShape.name,
      finish: currentShape.finish ?? base.finish,
      capFinish: currentShape.capFinish ?? base.capFinish,
      capLabel: currentShape.capLabel ?? base.capLabel,
      capHint: currentShape.capHint ?? base.capHint,
      dyeName: currentShape.dyeName ?? base.dyeName,
      liquid: currentShape.liquid ?? base.liquid,
      smell: processAromaActive ? processAroma : (customAroma || base.smell),
    };
  }
  function redrawAromaBoard() {
    aromaArt.ctx.clearRect(0, 0, aromaArt.canvas.width, aromaArt.canvas.height);
    drawAromaBoard(aromaArt.ctx, aromaArt.canvas.width, aromaArt.canvas.height, aromaInfo());
    aromaArt.texture.needsUpdate = true;
    aromaGlow.color.set(currentShape.liquid ?? '#37f3c8');
  }

  // Dua rak di latar: kiri 50 desain kosong bernomor, kanan botol pesanan yang terisi.
  const RACK_COLS = 10;
  const RACK_ROWS = 5;
  const RACK_Z = -2.78;
  const RACK_COL_STEP = 0.292;
  const RACK_ROW_STEP = 0.34;
  const RACK_BOARD_OFFSET = 0.77;

  // Setiap rak adalah satu group; layout landscape/vertikal tinggal memindahkan
  // group, tanpa membangun ulang 100 instance botol.
  const rackGroups = { empty: new THREE.Group(), filled: new THREE.Group() };
  scene.add(rackGroups.empty, rackGroups.filled);

  function rackSlot(index, side = 'empty') {
    return {
      x: ((index % RACK_COLS) - (RACK_COLS - 1) / 2) * RACK_COL_STEP,
      y: -RACK_BOARD_OFFSET + 0.14 + Math.floor(index / RACK_COLS) * RACK_ROW_STEP,
      z: 0,
    };
  }

  function worldSlot(index, side) {
    const local = rackSlot(index, side);
    const group = rackGroups[side];
    return {
      x: group.position.x + local.x * group.scale.x,
      y: group.position.y + local.y * group.scale.y,
      z: group.position.z + local.z * group.scale.z,
    };
  }

  function makeRackFrame(group) {
    for (const dx of [-1.44, 1.44]) {
      const post = new THREE.Mesh(new THREE.BoxGeometry(0.07, 2.0, 0.56), brass);
      post.position.set(dx, 0, 0);
      group.add(post);
    }
    for (let row = 0; row < RACK_ROWS; row += 1) {
      const board = new THREE.Mesh(new THREE.BoxGeometry(3.0, 0.045, 0.56), tableTop.material);
      board.position.set(0, -RACK_BOARD_OFFSET - 0.03 + row * RACK_ROW_STEP, 0);
      group.add(board);
    }
  }
  makeRackFrame(rackGroups.empty);
  makeRackFrame(rackGroups.filled);

  const emptyBoardArt = makeTexture(1024, 640, (ctx, w, h) => {
    drawRackBoard(ctx, w, h, {
      title: 'Rak botol kosong · 1–50',
      subtitle: 'Kirim nomor 1–50 untuk pilih desain · stiker mengikuti penonton',
      numbers: true,
    });
  });
  const emptyBoard = new THREE.Mesh(
    new THREE.PlaneGeometry(3.02, 1.89),
    new THREE.MeshBasicMaterial({ map: emptyBoardArt.texture }),
  );
  emptyBoard.position.set(0, 0, -0.1);
  rackGroups.empty.add(emptyBoard);

  const filledEntries = [];
  const filledBoardArt = makeTexture(1024, 640, (ctx, w, h) => {
    drawRackBoard(ctx, w, h, {
      title: 'Rak botol terisi · pesanan LIVE',
      subtitle: 'Botol pindah dari rak kosong saat pesanan selesai',
      filled: filledEntries,
    });
  });
  const filledBoard = new THREE.Mesh(
    new THREE.PlaneGeometry(3.02, 1.89),
    new THREE.MeshBasicMaterial({ map: filledBoardArt.texture }),
  );
  filledBoard.position.set(0, 0, -0.1);
  rackGroups.filled.add(filledBoard);

  function redrawFilledBoard() {
    filledBoardArt.ctx.clearRect(0, 0, filledBoardArt.canvas.width, filledBoardArt.canvas.height);
    drawRackBoard(
      filledBoardArt.ctx, filledBoardArt.canvas.width, filledBoardArt.canvas.height,
      {
        title: 'Rak botol terisi · pesanan LIVE',
        subtitle: 'Botol pindah dari rak kosong saat pesanan selesai',
        filled: filledEntries,
      },
    );
    filledBoardArt.texture.needsUpdate = true;
  }

  const rackBodyGeometry = new RoundedBoxGeometry(0.15, 0.24, 0.09, 2, 0.02);
  const rackCapGeometry = new THREE.CylinderGeometry(0.045, 0.045, 0.05, 12);
  const emptyBottleMaterial = new THREE.MeshStandardMaterial({
    color: 0x9fd7e2, roughness: 0.22, metalness: 0.12, transparent: true, opacity: 0.62,
  });
  const filledBottleMaterial = new THREE.MeshStandardMaterial({
    color: 0xffffff, roughness: 0.24, metalness: 0.14, emissive: 0x0b1b20, emissiveIntensity: 0.2,
  });
  const emptyRackMeshes = [];
  const filledRackMeshes = [];
  const filledRackContainer = new THREE.Group();
  rackGroups.filled.add(filledRackContainer);

  /**
   * Rak memakai 50 botol individual, bukan instance satu bentuk: tiap nomor
   * benar-benar punya silhouette dan tutup sesuai katalog model.
   */
  function makeRackBottle(shape, { filled = false, color = '' } = {}) {
    const group = new THREE.Group();
    const body = new THREE.Mesh(
      makeBottleGeometry(shape),
      filled ? filledBottleMaterial.clone() : emptyBottleMaterial,
    );
    if (filled) body.material.color.set(color || shape.liquid);
    body.castShadow = true;
    body.userData.shapeNumber = shape.number;
    const cap = new THREE.Mesh(makeCapGeometry(shape), brass);
    cap.scale.setScalar(0.42);
    cap.position.y = shape.height * 0.34 / 2 + 0.045;
    cap.castShadow = true;
    cap.userData.shapeNumber = shape.number;
    group.add(body, cap);
    return { group, body, cap };
  }

  for (let index = 0; index < EMPTY_SHAPE_COUNT; index += 1) {
    const shape = shapeForNumber(index + 1);
    const slot = rackSlot(index, 'empty');
    const bottle = makeRackBottle(shape);
    bottle.group.position.set(slot.x, slot.y, slot.z);
    rackGroups.empty.add(bottle.group);
    emptyRackMeshes.push(bottle.body, bottle.cap);
  }

  function clearRackContainer() {
    for (const child of [...filledRackContainer.children]) {
      child.traverse((node) => {
        if (!node.isMesh) return;
        node.geometry.dispose?.();
        if (node.material !== brass && node.material !== filledBottleMaterial) {
          node.material.dispose?.();
        }
      });
      filledRackContainer.remove(child);
    }
    filledRackMeshes.length = 0;
  }

  function renderFilledRack() {
    clearRackContainer();
    filledEntries.slice(0, EMPTY_SHAPE_COUNT).forEach((entry, index) => {
      const shape = shapeForNumber(entry.number);
      const slot = rackSlot(index, 'filled');
      const bottle = makeRackBottle(shape, { filled: true, color: entry.color });
      bottle.group.position.set(slot.x, slot.y, slot.z);
      filledRackContainer.add(bottle.group);
      filledRackMeshes.push(bottle.body, bottle.cap);
    });
    redrawFilledBoard();
  }
  renderFilledRack();

  const selectionHighlight = new THREE.Mesh(
    new THREE.PlaneGeometry(0.28, 0.35),
    new THREE.MeshBasicMaterial({ color: 0xe8c98a, transparent: true, opacity: 0.32, depthWrite: false }),
  );

  function moveSelectionHighlight(number) {
    const value = normalizeShapeNumber(number);
    const index = value <= EMPTY_SHAPE_COUNT ? value - 1 : (value - EMPTY_SHAPE_COUNT - 1);
    const side = value <= EMPTY_SHAPE_COUNT ? 'empty' : 'filled';
    rackGroups[side].add(selectionHighlight);
    const slot = rackSlot(index, side);
    selectionHighlight.position.set(slot.x, slot.y, -0.07);
  }

  // 9:16: panel formula/timbangan dirapikan ke tengah supaya tidak terpotong.
  let labLayoutKey = '';
  function applyLabLayout() {
    const key = portrait ? 'tall' : 'wide';
    if (key === labLayoutKey) return;
    labLayoutKey = key;
    if (portrait) {
      formulaPanel.position.set(-1.16, 2.38, -0.12);
      formulaPanel.rotation.y = 0.16;
      formulaPanel.scale.setScalar(0.7);
      scalePanel.position.set(1.14, 2.36, -0.08);
      scalePanel.rotation.y = -0.16;
      scalePanel.scale.setScalar(0.68);
      labRail.scale.x = 0.86;
      filterRig.position.set(0.98, 1.28, 0.42);
      qcLamp.position.set(-0.96, 2.6, 0.55);
    } else {
      formulaPanel.position.set(-1.55, 2.05, -0.15);
      formulaPanel.rotation.y = 0.34;
      formulaPanel.scale.setScalar(1);
      scalePanel.position.set(1.5, 2.02, -0.1);
      scalePanel.rotation.y = -0.34;
      scalePanel.scale.setScalar(1);
      labRail.scale.x = 1;
      filterRig.position.set(0.9, 1.42, 0.42);
      qcLamp.position.set(-0.95, 2.5, 0.55);
    }
  }

  let rackLayoutKey = '';
  function applyRackLayout() {
    const key = portrait ? 'tall' : 'wide';
    if (key === rackLayoutKey) return;
    rackLayoutKey = key;
    goals = portrait ? CAMERA_TALL : CAMERA_WIDE;
    const cameraGoal = goals[sceneName] ?? goals.boot;
    goal.position.set(...cameraGoal.position);
    goal.target.set(...cameraGoal.target);
    goal.fov = cameraGoal.fov;
    if (portrait) {
      // 9:16: dua rak ditumpuk di tengah supaya 100 botol muat tanpa dipangkas.
      rackGroups.empty.position.set(0, 3.34, RACK_Z);
      rackGroups.filled.position.set(0, 1.16, RACK_Z);
      rackGroups.empty.scale.setScalar(0.78);
      rackGroups.filled.scale.setScalar(0.78);
    } else {
      rackGroups.empty.position.set(-3.05, 2.05, RACK_Z);
      rackGroups.filled.position.set(3.1, 2.05, RACK_Z);
      rackGroups.empty.scale.setScalar(1);
      rackGroups.filled.scale.setScalar(1);
    }
    moveSelectionHighlight(currentShape.number);
    applyLabLayout();
  }

  // Satu botol "pindah" dipakai ulang untuk animasi rak kosong → rak terisi.
  const transferGroup = new THREE.Group();
  transferGroup.visible = false;
  const transferBody = new THREE.Mesh(rackBodyGeometry, filledBottleMaterial.clone());
  const transferCap = new THREE.Mesh(rackCapGeometry, brass);
  transferCap.position.y = 0.15;
  transferGroup.add(transferBody, transferCap);
  scene.add(transferGroup);

  function commitFilledBottle(entry) {
    filledEntries.push(entry);
    if (filledEntries.length > EMPTY_SHAPE_COUNT) filledEntries.shift();
    renderFilledRack();
  }
  [
    { username: 'viewer_01', number: 3 },
    { username: 'viewer_02', number: 7 },
    { username: 'viewer_03', number: 12 },
    { username: 'viewer_04', number: 18 },
    { username: 'viewer_05', number: 25 },
    { username: 'viewer_06', number: 31 },
  ].forEach(commitFilledBottle);

  // Aset berat dimuat saat browser idle, tidak menghalangi frame pertama.
  const defer = (task) => {
    if (typeof requestIdleCallback === 'function') requestIdleCallback(task, { timeout: 2500 });
    else setTimeout(task, 600);
  };

  if (preset.hdri) {
    defer(() => {
      new RGBELoader().load(`${ASSETS}/hdri/studio_small_09_1k.hdr`, (hdr) => {
        const pmrem = new THREE.PMREMGenerator(renderer);
        scene.environment = pmrem.fromEquirectangular(hdr).texture;
        hdr.dispose();
        pmrem.dispose();
      }, undefined, () => { /* tanpa HDRI pencahayaan lokal tetap berfungsi */ });
    });
  }

  function fitModel(root, targetWidth, position, rotationY = 0) {
    root.rotation.y = rotationY;
    root.scale.setScalar(1);
    let box = new THREE.Box3().setFromObject(root);
    const size = box.getSize(new THREE.Vector3());
    const scale = targetWidth / Math.max(size.x, 0.001);
    root.scale.setScalar(scale);
    box = new THREE.Box3().setFromObject(root);
    const center = box.getCenter(new THREE.Vector3());
    root.position.set(position.x - center.x, position.y - center.y, position.z - center.z);
    root.traverse((child) => {
      if (child.isMesh) {
        child.castShadow = true;
        child.receiveShadow = true;
      }
    });
    scene.add(root);
  }

  if (preset.models) {
    defer(() => {
      const gltfLoader = new GLTFLoader();
      // Rak botol prosedural menggantikan model wine bottles agar nomor 1–50 tetap terbaca.
      // Pipa industri yang besar sengaja dihapus: menutupi rak dan membuat
      // teater vertikal terasa session. Satu mikroskop kecil cukup sebagai prop.
      gltfLoader.load(`${ASSETS}/models/industrial_microscope/industrial_microscope_1k.gltf`, ({ scene: root }) => {
        fitModel(root, 0.72, { x: 3.35, y: 0.88, z: -2.5 }, -0.45);
      }, undefined, () => {});
    });
  }

  // State teater.
  let sceneName = 'boot';
  let sceneTime = 0;
  let mixProgress = 0.35;
  let targetFill = 0.35;
  let currentProduct = null;
  let premiumPulse = 0;
  let lastQuote = {};
  let chatLines = [];
  let giftQueueRows = [];
  let serveFeedback = null;
  let viewerIdentity = { username: 'penonton', avatar: '', shape: 1 };
  let previousScene = null;
  let transferState = null;
  let lastFillKey = '';
  let lastFillAt = 0;
  const avatarCache = new Map();

  // Posisi rak akhir baru dipakai setelah state adegan tersedia.
  applyRackLayout();

  function getAvatar(url) {
    const raw = String(url ?? '');
    if (!raw) return null;
    const src = raw.startsWith('/') || raw.startsWith('data:')
      ? raw
      : `${apiBase}/avatar?url=${encodeURIComponent(raw)}`;
    if (!avatarCache.has(src)) {
      const entry = { image: new Image(), ready: false, failed: false };
      entry.image.onload = () => {
        entry.ready = true;
        redrawMonitor();
        redrawGiftQueue();
        redrawLabel();
      };
      entry.image.onerror = () => {
        entry.failed = true;
        redrawMonitor();
        redrawGiftQueue();
        redrawLabel();
      };
      avatarCache.set(src, entry);
      entry.image.src = src;
    }
    return avatarCache.get(src);
  }

  function redrawMonitor() {
    monitorArt.ctx.clearRect(0, 0, monitorArt.canvas.width, monitorArt.canvas.height);
    drawMonitor(monitorArt.ctx, monitorArt.canvas.width, monitorArt.canvas.height, chatLines, getAvatar);
    monitorArt.texture.needsUpdate = true;
  }

  function redrawGiftQueue() {
    queueArt.ctx.clearRect(0, 0, queueArt.canvas.width, queueArt.canvas.height);
    drawGiftQueue(queueArt.ctx, queueArt.canvas.width, queueArt.canvas.height, giftQueueRows, getAvatar, serveFeedback);
    queueArt.texture.needsUpdate = true;
  }

  function setGiftQueue(queue = []) {
    giftQueueRows = queue.slice(0, 4);
    redrawGiftQueue();
  }

  /** Konfirmasi singkat di papan saat baris diklik / konsol menekan Layani. */
  function flashServed(id, ok = true, username = '') {
    serveFeedback = { id: Number(id), ok: Boolean(ok), username: String(username ?? ''), at: Date.now() };
    redrawGiftQueue();
  }

  function redrawLabel() {
    if (!currentProduct) return;
    labelArt.ctx.clearRect(0, 0, labelArt.canvas.width, labelArt.canvas.height);
    drawLabel(
      labelArt.ctx, labelArt.canvas.width, labelArt.canvas.height,
      currentProduct, currentProduct.variant, visual, viewerIdentity, getAvatar,
    );
    labelArt.texture.needsUpdate = true;
  }

  /** Identitas penonton yang tampil besar di stiker botol (foto + @username). */
  function setViewer({ username = 'penonton', avatar = '', shape = viewerIdentity.shape } = {}) {
    viewerIdentity = {
      username: String(username ?? 'penonton').replace(/^@/, ''),
      avatar: String(avatar ?? ''),
      shape: normalizeShapeNumber(shape, viewerIdentity.shape),
    };
    if (viewerIdentity.avatar) getAvatar(viewerIdentity.avatar);
    redrawLabel();
  }

  function setProduct(product, variant, candidates = []) {
    currentProduct = { ...product, variant: variant ?? product.variants?.[0] ?? 'EDP' };
    const liquidColor = new THREE.Color(product.liquid ?? '#14566a');
    const accentColor = new THREE.Color(product.accent ?? '#8adfec');
    glassMaterial.color.set(product.color ?? '#9fd7e2');
    liquidMaterial.color.copy(liquidColor);
    liquidSurface.material.color.copy(liquidColor.clone().lerp(new THREE.Color(0xffffff), 0.3));
    liquidSurface.material.emissive.copy(liquidColor);
    bubbleMaterial.color.copy(accentColor.clone().lerp(new THREE.Color(0xffffff), 0.35));
    particleMaterial.color.copy(accentColor);
    drops.material.color.copy(accentColor);
    mixProgress = 0.35;
    targetFill = 0.35;
    redrawLabel();
    candidateMeshes.forEach(({ miniLiquid }, index) => {
      const candidate = candidates[index] ?? product;
      miniLiquid.material.color.set(candidate.liquid ?? '#14566a');
      miniLiquid.material.emissive?.set(candidate.accent ?? '#000000');
      miniLiquid.material.emissiveIntensity = index === 0 ? 0.12 : 0;
    });
  }

  /** Gabungkan pilihan manual konsol ke spesifikasi model bawaan. */
  function withOverrides(shape) {
    const cap = capOverride && Object.hasOwn(CAP_TYPES, capOverride)
      ? {
        capType: capOverride,
        capLabel: CAP_TYPES[capOverride].label,
        capHint: CAP_TYPES[capOverride].hint,
      }
      : {};
    const dye = dyeOverride
      ? {
        dye: dyeOverride.id,
        dyeName: dyeOverride.label,
        liquid: dyeOverride.hex,
        color: dyeOverride.hex,
      }
      : {};
    return { ...shape, ...cap, ...dye };
  }

  /** Ganti geometri botol hero sesuai nomor 1–100. */
  function applyBottleShape(baseShape) {
    const shape = withOverrides(baseShape);
    currentShape = shape;
    body.geometry.dispose();
    body.geometry = makeHeroBottleGeometry(shape);
    liquid.geometry.dispose();
    liquid.geometry = makeHeroBottleGeometry(shape, 0.08, LIQUID_HEIGHT);
    label.position.z = (shape.labelZ ?? HERO_LABEL_Z) + 0.012;
    const framed = shape.silhouette === 'frameSquare' || shape.silhouette === 'frameTall';
    framePanel.visible = framed;
    if (framed) {
      framePanel.scale.set(shape.width * 0.82, shape.height * 0.86, 1);
      framePanel.position.set(0, 0, (shape.labelZ ?? HERO_LABEL_Z) + 0.004);
    }
    buildCapAssembly(shape);
    foot.scale.set(shape.width / 0.62, 1, shape.depth / 0.34);
    // Torus sudah diputar 90°: sumbu lokal y menjadi kedalaman dunia.
    footRim.scale.set(shape.width / 0.62, shape.depth / 0.34, 1);
    liquidSurface.scale.set(
      Math.min(1, shape.width / 0.62), 1, Math.min(1, shape.depth / 0.34),
    );
    contactShadow.scale.set(shape.width / 0.62, shape.depth / 0.34, 1);
    const matte = shape.finish === 'matte';
    body.material = matte ? matteGlassMaterial : glassMaterial;
    const activeGlass = matte ? matteGlassMaterial : glassMaterial;
    activeGlass.color.set(shape.color);
    activeGlass.bumpMap = shape.silhouette === 'diamond' ? diamondTexture : null;
    activeGlass.bumpScale = shape.silhouette === 'diamond' ? 0.022 : 0;
    activeGlass.needsUpdate = true;
    liquidMaterial.color.set(shape.liquid);
    liquidSurface.material.color.set(new THREE.Color(shape.liquid).lerp(new THREE.Color(0xffffff), 0.3));
    liquidSurface.material.emissive.set(shape.liquid);
    bubbleMaterial.color.set(new THREE.Color(shape.accent).lerp(new THREE.Color(0xffffff), 0.35));
    injectStream.material.color.set(shape.liquid);
    injectDrops.material.color.set(shape.liquid);
    viewerIdentity.shape = shape.number;
    moveSelectionHighlight(shape.number);
    redrawLabel();
    redrawAromaBoard();
  }

  function selectBottleShape(value, { username, avatar, zoom = false } = {}) {
    const shape = shapeForNumber(value);
    if (username || avatar) {
      setViewer({
        username: username ?? viewerIdentity.username,
        avatar: avatar ?? '',
        shape: shape.number,
      });
    } else {
      viewerIdentity.shape = shape.number;
      redrawLabel();
    }
    applyBottleShape(shape);
    if (zoom) setScene('bottle');
    return shape;
  }

  /** Ubah warna cairan secara bertahap, lalu tuliskan ulang papan LED. */
  function setDye(value) {
    const preset = resolveDye(value);
    if (!preset) return null;
    dyeOverride = preset;
    colorTween.from.copy(liquidMaterial.color);
    colorTween.to.set(preset.hex);
    colorTween.t = 0;
    colorTween.active = true;
    currentShape = withOverrides(currentShape);
    redrawAromaBoard();
    return preset;
  }

  /** Ganti mekanisme tutup hero tanpa mengubah model botolnya. */
  function setCap(type) {
    const key = String(type ?? '').toLowerCase();
    if (!Object.hasOwn(CAP_TYPES, key)) return null;
    capOverride = key;
    currentShape = withOverrides(currentShape);
    buildCapAssembly(currentShape);
    redrawAromaBoard();
    return { type: key, ...CAP_TYPES[key] };
  }

  /** Kalimat aroma.custom dipakai papan LED; kosongkan untuk kembali ke deskripsi model. */
  function setAroma(text) {
    customAroma = String(text ?? '').trim().slice(0, 180);
    redrawAromaBoard();
    return customAroma;
  }

  function clamp01(v){ return Math.max(0, Math.min(1, Number(v)||0)); }
  // ---- Custom parfum / master plan commands (additive, backward-compatible) ----
  let stickerState = null;
  let backgroundState = null;
  const sceneProps = new Map();
  let customProductState = null;
  const gltfLoader = new GLTFLoader();
  const gltfCache = new Map();
  let bottleAssetGroup = null;
  let currentBottleAssetUrl = '';
  let gltfMixer = null;
  let gltfActions = [];
  let gltfClips = [];
  const scriptedAnims = []; // {t,dur,update,done}
  const heroAnimOffset = new THREE.Vector3(0, 0, 0);
  let stickerMesh = null;
  function ensureStickerMesh() {
    if (stickerMesh) return stickerMesh;
    const geo = new THREE.PlaneGeometry(0.42, 0.18);
    const mat = new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.0, side: THREE.DoubleSide });
    stickerMesh = new THREE.Mesh(geo, mat);
    stickerMesh.position.set(0, 0.1, 0.36);
    stickerMesh.name = 'bottle-sticker';
    hero.add(stickerMesh);
    return stickerMesh;
  }
  function easeInOut(t){ return t<.5 ? 2*t*t : 1 - Math.pow(-2*t+2,2)/2; }
  function animateRackToTable(opts = {}) {
    const dur = Math.max(0.3, Number(opts.duration ?? 1.6));
    const from = { x: -2.6, y: -0.25, z: -0.8 };
    const to = { x: 0, y: 0, z: 0 };
    heroAnimOffset.set(from.x, from.y, from.z);
    scriptedAnims.push({
      t: 0, dur,
      update: (k) => {
        const e = easeInOut(k);
        heroAnimOffset.x = from.x + (to.x - from.x) * e;
        heroAnimOffset.z = from.z + (to.z - from.z) * e;
        heroAnimOffset.y = from.y + (to.y - from.y) * e + Math.sin(k * Math.PI) * 0.35;
        hero.rotation.y += 0.02;
      },
      done: () => { heroAnimOffset.set(0,0,0); },
    });
    return { ok: true, animation: 'rack-to-table', duration: dur };
  }
  function animateSticker(payload = {}) {
    const m = ensureStickerMesh();
    const dur = Math.max(0.2, Number(payload.duration ?? 0.9));
    const img = payload.assetUrl ?? payload.imageUrl ?? payload.url;
    m.material.opacity = 0;
    m.visible = true;
    m.position.set(Number(payload.x ?? 0) * 0.3, 0.05 + Number(payload.y ?? 0.18) * 0.5, 0.36);
    const sc = Number(payload.scale ?? 1);
    m.scale.set(sc, sc, 1);
    m.rotation.z = ((Number(payload.rotation ?? 0) * Math.PI) / 180);
    const applyTex = () => {
      if (img) {
        const checked = sanitizeAssetUrl(img, { allowModel: false, allowImage: true });
        if (checked.ok) {
          try {
            const tl = new THREE.TextureLoader();
            if (/^https?:/i.test(checked.url)) tl.setCrossOrigin('anonymous');
            tl.load(checked.url, (tex)=>{ tex.colorSpace=THREE.SRGBColorSpace; m.material.map=tex; m.material.needsUpdate=true; }, undefined, (err)=>{ console.warn('Sticker texture load failed', err); });
          } catch (e) { console.warn('Sticker texture error', e); }
        } else { console.warn('Blocked sticker asset URL', checked.error); }
      }
      if (payload.text) {
        try {
          const c = document.createElement('canvas'); c.width=512; c.height=220;
          const ctx = c.getContext('2d');
          ctx.fillStyle = 'rgba(255,255,255,0.92)'; ctx.fillRect(0,0,c.width,c.height);
          ctx.fillStyle = '#1a1a1a'; ctx.font = 'bold 48px Arial'; ctx.textAlign='center'; ctx.textBaseline='middle';
          ctx.fillText(String(payload.text).slice(0,24), c.width/2, c.height/2);
          const tex = new THREE.CanvasTexture(c); tex.colorSpace = THREE.SRGBColorSpace;
          m.material.map = tex; m.material.needsUpdate = true;
        } catch {}
      }
    };
    applyTex();
    scriptedAnims.push({
      t: 0, dur,
      update: (k) => { m.material.opacity = k; m.position.z = 0.46 - 0.1 * easeInOut(k); },
      done: () => { m.material.opacity = 0.98; m.position.z = 0.36; },
    });
    return { ok: true, animation: 'sticker-apply', duration: dur };
  }

  function ensureBottleAssetGroup() {
    if (bottleAssetGroup) return bottleAssetGroup;
    bottleAssetGroup = new THREE.Group();
    bottleAssetGroup.name = 'bottle-asset';
    hero.add(bottleAssetGroup);
    return bottleAssetGroup;
  }
  function clearBottleAsset() {
    if (gltfMixer) { gltfMixer.stopAllAction(); gltfMixer = null; }
    gltfActions = []; gltfClips = [];
    if (bottleAssetGroup) {
      bottleAssetGroup.traverse((o) => { if (o.isMesh) { o.geometry?.dispose?.(); if (Array.isArray(o.material)) o.material.forEach(m=>m.dispose?.()); else o.material?.dispose?.(); } });
      bottleAssetGroup.clear();
    }
    currentBottleAssetUrl = '';
    body.visible = true; liquid.visible = true; liquidSurface.visible = true; capGroup.visible = true;
  }
  function sanitizeAssetUrl(raw, { allowModel = true, allowImage = true } = {}) {
    const v = String(raw ?? '').trim();
    if (!v) return { ok: false, error: 'empty' };
    if (v.length > 6_000_000) return { ok: false, error: 'too-large' }; // ~4.5MB binary as data URL
    const lower = v.toLowerCase();
    if (lower.startsWith('javascript:') || lower.startsWith('vbscript:') || lower.startsWith('file:')) return { ok: false, error: 'blocked-scheme' };
    if (lower.startsWith('data:')) {
      const isImage = /^data:image\/(png|jpeg|jpg|webp|gif|svg\+xml);/i.test(v);
      const isModel = /^data:(model\/gltf-binary|model\/gltf\+json|application\/octet-stream|application\/gltf-buffer);base64,/i.test(v);
      if ((allowImage && isImage) || (allowModel && isModel)) return { ok: true, url: v, kind: isImage ? 'data-image' : 'data-model' };
      return { ok: false, error: 'blocked-data-type' };
    }
    if (lower.startsWith('blob:')) return { ok: true, url: v, kind: 'blob' };
    if (lower.startsWith('https://') || lower.startsWith('http://') || lower.startsWith('/')) return { ok: true, url: v, kind: 'url' };
    return { ok: false, error: 'unsupported-url' };
  }

  function loadBottleAsset(url, opts = {}) {
    const checked = sanitizeAssetUrl(url, { allowModel: true, allowImage: false });
    if (!checked.ok) {
      if (checked.error === 'empty') { clearBottleAsset(); return Promise.resolve({ ok: true, cleared: true }); }
      console.warn('Blocked bottle asset URL', checked.error);
      return Promise.resolve({ ok: false, error: checked.error });
    }
    const clean = checked.url;
    if (clean === currentBottleAssetUrl && bottleAssetGroup?.children?.length) return Promise.resolve({ ok: true, cached: true, url: clean });
    const group = ensureBottleAssetGroup();
    const apply = (gltf) => {
      clearBottleAsset();
      const root = gltf.scene || gltf.scenes?.[0];
      if (!root) return { ok: false, error: 'GLTF kosong' };
      root.traverse((o) => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; } });
      // Normalize size/position roughly to hero bottle.
      const box = new THREE.Box3().setFromObject(root);
      const size = new THREE.Vector3(); box.getSize(size);
      const center = new THREE.Vector3(); box.getCenter(center);
      const targetH = opts.targetHeight || 1.45;
      const s = size.y > 0 ? (targetH / size.y) : 1;
      root.scale.setScalar(s);
      root.position.sub(center.multiplyScalar(s));
      root.position.y += 0.2;
      group.add(root);
      body.visible = false; liquid.visible = false; liquidSurface.visible = false; capGroup.visible = false;
      currentBottleAssetUrl = clean;
      gltfClips = (gltf.animations || []).map((c) => c.name || 'clip');
      if (gltf.animations && gltf.animations.length) {
        gltfMixer = new THREE.AnimationMixer(root);
        gltfActions = gltf.animations.map((clip) => { try { const a = gltfMixer.clipAction(clip); a.play(); return a; } catch { return null; } }).filter(Boolean);
      }
      return { ok: true, url: clean, clips: gltfClips.length, clipNames: gltfClips };
    };
    if (gltfCache.has(clean)) {
      try { return Promise.resolve(apply(gltfCache.get(clean))); } catch (e) { return Promise.resolve({ ok: false, error: String(e) }); }
    }
    return new Promise((resolve) => {
      gltfLoader.load(clean, (gltf) => {
        gltfCache.set(clean, gltf);
        try { resolve(apply(gltf)); } catch (e) { resolve({ ok: false, error: String(e) }); }
      }, undefined, (err) => {
        console.warn('GLTF load failed', clean, err);
        resolve({ ok: false, error: String(err?.message || err), url: clean });
      });
    });
  }
  async function setBottleAsset(payload = {}) {
    const url = payload.url ?? payload.assetUrl ?? payload.theater_3d_asset_url ?? payload.glbUrl ?? '';
    const checked = sanitizeAssetUrl(url, { allowModel: true, allowImage: false });
    if (!checked.ok && checked.error !== 'empty') {
      return { ok: false, error: checked.error, url };
    }
    backgroundState = { ...(backgroundState||{}), bottleAsset: url };
    const r = await loadBottleAsset(url, payload);
    return { ok: !!r?.ok, ...r, url: r?.url ?? url };
  }
  function listClips() { return { ok: true, clips: gltfClips.slice(), count: gltfClips.length, url: currentBottleAssetUrl }; }
  function playClip(payload = {}) {
    const name = String(payload.name ?? payload.clip ?? '').trim();
    if (!gltfMixer || !gltfActions.length) return { ok: false, error: 'no-clips', clips: gltfClips.slice() };
    let played = 0;
    gltfActions.forEach((a, i) => {
      const clipName = gltfClips[i] || a._clip?.name || '';
      const match = !name || clipName === name;
      try {
        if (match) { a.reset(); a.paused = false; a.play(); played++; }
        else if (payload.solo) { a.stop(); }
      } catch {}
    });
    return { ok: played > 0, played, clip: name || '*', clips: gltfClips.slice() };
  }
  function stopClips() { if (gltfMixer) gltfMixer.stopAllAction(); return { ok: true }; }
  function setMaterial(payload = {}) {
    const target = String(payload.target ?? 'bottle');
    const color = payload.color ?? payload.baseColor;
    const metalness = payload.metalness;
    const roughness = payload.roughness;
    const opacity = payload.opacity;
    const emissive = payload.emissive;
    const uvOffset = payload.uvOffset;
    const uvScale = payload.uvScale;
    const uvRotation = payload.uvRotation;
    const applyUv = (mat) => {
      const texKeys = ['map','normalMap','roughnessMap','metalnessMap','emissiveMap','alphaMap','aoMap','bumpMap'];
      texKeys.forEach((k) => {
        const t = mat?.[k];
        if (!t) return;
        try { if (uvOffset && Array.isArray(uvOffset)) { t.offset.set(Number(uvOffset[0] ?? 0), Number(uvOffset[1] ?? 0)); } } catch {}
        try { if (uvScale && Array.isArray(uvScale)) { t.repeat.set(Number(uvScale[0] ?? 1), Number(uvScale[1] ?? 1)); } } catch {}
        try { if (uvRotation != null) { t.rotation = Number(uvRotation); } } catch {}
        t.needsUpdate = true;
      });
    };
    const applyToMat = (mat) => {
      if (!mat) return;
      try { if (color) mat.color?.set?.(color); } catch {}
      try { if (metalness != null && 'metalness' in mat) mat.metalness = Number(metalness); } catch {}
      try { if (roughness != null && 'roughness' in mat) mat.roughness = Number(roughness); } catch {}
      try { if (opacity != null) { mat.transparent = Number(opacity) < 1; mat.opacity = Number(opacity); } } catch {}
      try { if (emissive && mat.emissive?.set) mat.emissive.set(emissive); } catch {}
      if (uvOffset || uvScale || uvRotation != null) applyUv(mat);
      mat.needsUpdate = true;
    };
    let count = 0;
    const applyObj = (obj) => obj?.traverse?.((o) => {
      if (!o.isMesh) return;
      const mats = Array.isArray(o.material) ? o.material : [o.material];
      mats.forEach((m) => { applyToMat(m); count++; });
    });
    if (target === 'bottle' || target === 'all') {
      if (bottleAssetGroup?.children?.length) applyObj(bottleAssetGroup);
      else { applyToMat(body.material); applyToMat(liquidMaterial); count += 2; }
    }
    if (target === 'cap' || target === 'all') applyObj(capGroup);
    if (target === 'sticker' || target === 'all') { if (stickerMesh) applyToMat(stickerMesh.material); }
    if (target === 'banner' || target === 'all') { if (bannerMesh) applyToMat(bannerMesh.material); }
    return { ok: true, target, count, applied: { color, metalness, roughness, opacity, emissive, uvOffset, uvScale, uvRotation } };
  }
  async function playSequence(payload = {}) {
    const steps = [];
    const bottle = payload.bottle ?? {};
    const mixPayload = payload.mix ?? payload;
    const sticker = payload.sticker ?? { text: payload.stickerText ?? 'CUSTOM', assetUrl: payload.stickerAssetUrl };
    const assetUrl = payload.assetUrl ?? payload.bottleAssetUrl ?? payload.theater_3d_asset_url ?? bottle.assetUrl ?? bottle.theater_3d_asset_url;
    if (assetUrl) {
      try { const r = await loadBottleAsset(assetUrl, { bottle }); steps.push({ ok: !!r?.ok, step: 'setBottleAsset', url: assetUrl, clips: r?.clips ?? 0, clipNames: r?.clipNames ?? [] }); }
      catch(e){ steps.push({ok:false,step:'setBottleAsset',error:String(e)}); }
    }
    try { steps.push({ ...pickBottle({ ...bottle, animate: true }), step: 'pickBottle' }); } catch(e){ steps.push({ok:false,step:'pickBottle',error:String(e)}); }
    await new Promise(r=>setTimeout(r, Number(payload.pickMs ?? 900)));
    try { steps.push({ ...openCapCommand(payload.cap ?? {}), step: 'openCap' }); } catch(e){ steps.push({ok:false,step:'openCap',error:String(e)}); }
    await new Promise(r=>setTimeout(r, Number(payload.openMs ?? 500)));
    try { steps.push({ ...pour({ ...mixPayload, closeAfterMs: payload.closeAfterMs ?? 2200 }), step: 'pour' }); } catch(e){ steps.push({ok:false,step:'pour',error:String(e)}); }
    await new Promise(r=>setTimeout(r, Number(payload.pourMs ?? 1200)));
    try { steps.push({ ...mix({ ...mixPayload }), step: 'mix' }); } catch(e){ steps.push({ok:false,step:'mix',error:String(e)}); }
    await new Promise(r=>setTimeout(r, Number(payload.mixMs ?? 1200)));
    try { steps.push({ ...closeCapCommand(payload.cap ?? {}), step: 'closeCap' }); } catch(e){ steps.push({ok:false,step:'closeCap',error:String(e)}); }
    await new Promise(r=>setTimeout(r, Number(payload.closeMs ?? 500)));
    try { steps.push({ ...applySticker({ ...sticker }), step: 'applySticker' }); } catch(e){ steps.push({ok:false,step:'applySticker',error:String(e)}); }
    const clipInfo = listClips();
    return { ok: true, sequence: 'rack-pour-mix-cap-sticker', assetUrl: assetUrl || null, clips: clipInfo, steps };
  }

  function pickBottle(payload = {}) {
    const number = payload.number ?? payload.shape ?? payload.bottleShape ?? currentShape.number;
    const shape = selectBottleShape(number, { username: payload.username, avatar: payload.avatar, zoom: payload.zoom !== false });
    setScene('bottle');
    const anim = payload.animate === false ? null : animateRackToTable(payload);
    return { ok: true, number: shape.number, baseId: shape.baseId, name: shape.name, animation: anim?.animation ?? null };
  }

  function openCapCommand(payload = {}) {
    if (payload.capType || payload.cap) setCap(payload.capType ?? payload.cap);
    openCap();
    return { ok: true, capOpen: true, cap: currentShape.capType };
  }

  function closeCapCommand(payload = {}) {
    if (payload.capType || payload.cap) setCap(payload.capType ?? payload.cap);
    closeCap();
    return { ok: true, capOpen: false, cap: currentShape.capType };
  }

  function pour(payload = {}) {
    if (processState.active) stopProcess();
    const color = resolveDye(payload.color ?? payload.dye ?? payload.liquidColor ?? payload.hex);
    if (color) {
      dyeOverride = color;
      colorTween.from.copy(liquidMaterial.color);
      colorTween.to.set(color.hex);
      colorTween.t = 0;
      colorTween.active = true;
      currentShape = withOverrides(currentShape);
    }
    const ml = Number(payload.ml ?? payload.amountMl ?? 0);
    const vol = Number(payload.volumeMl ?? payload.bottleVolumeMl ?? 30);
    if (Number.isFinite(ml) && ml > 0 && Number.isFinite(vol) && vol > 0) {
      targetFill = clamp01(targetFill + (ml / vol));
    } else if (payload.fillRatio != null) {
      targetFill = clamp01(Number(payload.fillRatio));
    } else {
      targetFill = clamp01(Math.max(targetFill, 0.85));
    }
    openCap();
    closeCapAfter(Number(payload.closeAfterMs ?? 2800));
    injector.visible = true;
    shaker.visible = false;
    injectState.t = 0;
    injectState.active = true;
    const hex = color?.hex ?? currentShape.liquid;
    injectStream.material.color.set(hex);
    injectDrops.material.color.set(hex);
    // scripted pour tilt
    const dur = Math.max(0.4, Number(payload.duration ?? 1.8));
    scriptedAnims.push({ t:0, dur, update:(k)=>{ hero.rotation.z = Math.sin(k*Math.PI) * -0.18; }, done:()=>{ hero.rotation.z = 0; } });
    setScene('inject');
    redrawAromaBoard();
    return { ok: true, color: hex, fillRatio: targetFill, ml: Number.isFinite(ml) ? ml : null, animation:'pour' };
  }

  function mix(payload = {}) {
    if (processState.active) stopProcess();
    const ingredients = Array.isArray(payload.ingredients) ? payload.ingredients : [];
    let resultHex = payload.resultColor ?? payload.color ?? null;
    if (!resultHex && ingredients.length) {
      // Weighted RGB blend by ml/ratio.
      let r=0,g=0,b=0,total=0;
      for (const ing of ingredients) {
        const c = resolveDye(ing.color ?? ing.liquidColor ?? ing.dye ?? ing.hex);
        const hex = c?.hex ?? ing.color ?? ing.liquidColor;
        if (!hex) continue;
        const w = Number(ing.ml ?? ing.ratio ?? ing.parts ?? 1) || 1;
        const m = /^#?([0-9a-f]{6})$/i.exec(String(hex));
        if (!m) continue;
        const int = parseInt(m[1], 16);
        r += ((int>>16)&255) * w; g += ((int>>8)&255) * w; b += (int&255) * w; total += w;
      }
      if (total > 0) resultHex = `#${[r,g,b].map(v=>Math.round(v/total).toString(16).padStart(2,'0')).join('')}`;
    }
    if (resultHex) {
      const preset = resolveDye(resultHex) ?? { id: 'custom-mix', label: 'Mix', hex: String(resultHex) };
      dyeOverride = preset.hex ? { ...preset, hex: preset.hex } : preset;
      colorTween.from.copy(liquidMaterial.color);
      colorTween.to.set(preset.hex);
      colorTween.t = 0;
      colorTween.active = true;
      currentShape = withOverrides(currentShape);
    }
    closeCap();
    shaker.visible = true;
    shakeState.t = 0;
    shakeState.active = true;
    sparks.visible = true;
    // scripted mix shake
    const dur = Math.max(0.4, Number(payload.duration ?? 1.6));
    scriptedAnims.push({ t:0, dur, update:(k)=>{ hero.rotation.z = Math.sin(k*Math.PI*10) * 0.12 * (1-k); hero.position.y = (HERO_Y + Math.sin(sceneTime * 1.1) * 0.012 + heroAnimOffset.y) + Math.abs(Math.sin(k*Math.PI*8))*0.03; }, done:()=>{ hero.rotation.z = 0; } });
    setScene('shake');
    redrawAromaBoard();
    return { ok: true, resultColor: resultHex, ingredients: ingredients.length, fillRatio: targetFill, animation:'mix-shake' };
  }

  function applySticker(payload = {}) {
    stickerState = { ...payload, appliedAt: Date.now() };
    if (payload.text && viewerIdentity) {
      viewerIdentity.username = String(payload.text).slice(0, 32);
      redrawLabel();
    }
    const anim = animateSticker(payload);
    redrawAromaBoard();
    return { ok: true, sticker: stickerState, animation: anim.animation };
  }

  let bannerMesh = null;
  function ensureBanner() {
    if (bannerMesh) return bannerMesh;
    const geo = new THREE.PlaneGeometry(4.5, 1.2);
    const mat = new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.95, side: THREE.DoubleSide });
    bannerMesh = new THREE.Mesh(geo, mat);
    bannerMesh.position.set(0, 4.2, -3.8);
    bannerMesh.name = 'theater-banner';
    scene.add(bannerMesh);
    return bannerMesh;
  }
  function setSceneProp(payload = {}) {
    const id = String(payload.id ?? payload.propId ?? payload.name ?? 'prop');
    sceneProps.set(id, { ...payload, id });
    // Minimal built-in prop handling.
    if (id.includes('rack') || id === 'racks') {
      rackGroups.empty.visible = payload.visible !== false; rackGroups.filled.visible = payload.visible !== false;
      if (payload.position) {
        for (const g of [rackGroups.empty, rackGroups.filled]) { if (payload.position.x!=null) g.position.x=Number(payload.position.x); if (payload.position.y!=null) g.position.y=Number(payload.position.y); if (payload.position.z!=null) g.position.z=Number(payload.position.z); }
      }
      if (payload.scale != null) {
        const s = Number(payload.scale) || 1;
        rackGroups.empty.scale.setScalar(s); rackGroups.filled.scale.setScalar(s);
      }
    }
    if (id === 'banner') {
      const m = ensureBanner();
      m.visible = payload.visible !== false;
      if (payload.position) { if (payload.position.x!=null) m.position.x=Number(payload.position.x); if (payload.position.y!=null) m.position.y=Number(payload.position.y); if (payload.position.z!=null) m.position.z=Number(payload.position.z); }
      if (payload.scale != null) { const s=Number(payload.scale)||1; m.scale.set(s, s, 1); }
      const img = payload.imageUrl ?? payload.assetUrl ?? payload.url;
      if (img) {
        const checked = sanitizeAssetUrl(img, { allowModel: false, allowImage: true });
        if (checked.ok) {
          try {
            const tl = new THREE.TextureLoader();
            if (/^https?:/i.test(checked.url)) tl.setCrossOrigin('anonymous');
            tl.load(checked.url, (tex)=>{ tex.colorSpace=THREE.SRGBColorSpace; m.material.map=tex; m.material.needsUpdate=true; }, undefined, (err)=>{ console.warn('Banner texture load failed', err); });
          } catch (e) { console.warn('Banner texture error', e); }
        } else { console.warn('Blocked banner asset URL', checked.error); }
      }
    }
    if (id === 'bottleAsset') {
      const url = payload.assetUrl ?? payload.url ?? payload.theater_3d_asset_url ?? '';
      setBottleAsset({ ...payload, url });
    }
    return { ok: true, id, prop: sceneProps.get(id) };
  }

  function setBackground(payload = {}) {
    backgroundState = { ...payload };
    const color = payload.color ?? payload.backgroundColor;
    const imageUrl = payload.imageUrl ?? payload.assetUrl ?? payload.url ?? payload.hdrUrl;
    if (imageUrl) {
      const checked = sanitizeAssetUrl(imageUrl, { allowModel: false, allowImage: true });
      if (checked.ok) {
        try {
          const loader = new THREE.TextureLoader();
          if (/^https?:/i.test(checked.url)) loader.setCrossOrigin('anonymous');
          loader.load(checked.url, (tex) => {
            tex.colorSpace = THREE.SRGBColorSpace;
            scene.background = tex;
          }, undefined, () => { if (color) try { scene.background = new THREE.Color(color); } catch {} });
        } catch { if (color) try { scene.background = new THREE.Color(color); } catch {} }
      } else {
        console.warn('Blocked background URL', checked.error);
        if (color) try { scene.background = new THREE.Color(color); } catch {}
      }
    } else if (color) {
      try { scene.background = new THREE.Color(color); } catch {}
    }
    if (payload.fogColor) {
      try { scene.fog.color.set(payload.fogColor); } catch {}
    }
    return { ok: true, background: backgroundState };
  }

  function createCustomProduct(payload = {}) {
    customProductState = {
      ...payload,
      createdAt: new Date().toISOString(),
      batchId: payload.batchId ?? processArtState.formula?.batchId ?? null,
      bottle: payload.bottle ?? { baseId: currentShape.baseId, shape: currentShape.number, finish: currentShape.finish, capFinish: currentShape.capFinish, capType: currentShape.capType },
      mix: payload.mix ?? payload.ingredients ?? [],
      resultColor: payload.resultColor ?? payload.color ?? currentShape.liquid,
      sticker: payload.sticker ?? stickerState,
    };
    if (payload.name) {
      setQuote({ name: payload.name, price: payload.price, family: payload.family, notes: payload.notes, variant: payload.variant });
    }
    setScene('result');
    return { ok: true, product: customProductState };
  }


  /** Suntik pewarna: tutup dibuka, jarum turun, cairan berubah warna. */
  function inject({ dye, number } = {}) {
    if (processState.active) stopProcess();
    if (number != null) selectBottleShape(number);
    const preset = dye ? setDye(dye) : null;
    openCap();
    closeCapAfter(3600);
    injector.visible = true;
    shaker.visible = false;
    injectState.t = 0;
    injectState.active = true;
    const color = preset?.hex ?? currentShape.liquid;
    injectStream.material.color.set(color);
    injectDrops.material.color.set(color);
    targetFill = 1;
    setScene('inject');
    return { ok: true, dye: preset?.id ?? currentShape.dye, cap: currentShape.capType };
  }

  /** Kocok dramatis: giroskop berputar, botol bergoyang, percikan meledak. */
  function shake({ dye, number } = {}) {
    if (processState.active) stopProcess();
    // Jangan membangun ulang botol yang sama: itu akan mengembalikan cairan
    // ke warna bawaan dan membatalkan pewarna yang baru disuntikkan.
    if (number != null && normalizeShapeNumber(number) !== currentShape.number) {
      selectBottleShape(number);
    }
    // Pewarna boleh diminta langsung saat mengocok: warna ikut berubah saat
    // botol diguncang, bukan hanya saat jarum suntik turun.
    const preset = dye ? setDye(dye) : null;
    closeCap();
    injector.visible = false;
    shaker.visible = true;
    shakeState.t = 0;
    shakeState.active = true;
    sparks.visible = true;
    setScene('shake');
    return {
      ok: true,
      dye: preset?.id ?? currentShape.dye,
      aroma: customAroma || currentShape.aroma,
    };
  }

  /** Rangkaian singkat: pilih model, suntik warna, lalu kocok. */
  function showcase({ dye, number } = {}) {
    const next = number != null ? normalizeShapeNumber(number) : (currentShape.number % EMPTY_SHAPE_COUNT) + 1;
    selectBottleShape(next);
    const result = inject({ dye, number: next });
    setTimeout(() => shake({ number: next }), 3600);
    return { ...result, number: next };
  }

  /**
   * SOP peracikan lengkap: formula → dosing → blending → maceration →
   * filtration → QC. Dipakai otomatis saat pesanan selesai dan bisa dipicu
   * manual dari konsol lewat perintah `process`.
   */
  function runProcess(formulaInput, { onStage, onDone } = {}) {
    const formula = formulaInput?.materials
      ? formulaInput
      : buildFormula(currentProduct ?? {}, {});
    processArtState.formula = formula;
    processArtState.stageId = null;
    processArtState.progress = 0;
    processArtState.pass = false;
    processArtState.grams = 0;
    processArtState.lastGrams = -1;
    processArtState.rowKey = '';
    clearProcessTimer();
    processState.active = true;
    processState.t = 0;
    processState.startedAt = performance.now();
    processState.stageIndex = -1;
    processState.onStage = typeof onStage === 'function' ? onStage : null;
    processState.onDone = typeof onDone === 'function' ? onDone : null;
    redrawFormulaSheet();
    redrawScale(true);
    processAroma = `${formula.product} · ${formula.family} · ${formula.dilution}`;
    processAromaActive = true;
    redrawAromaBoard();
    openCap();
    colorTween.from.copy(liquidMaterial.color);
    colorTween.to.set(currentShape.liquid);
    colorTween.t = 0;
    colorTween.active = true;
    targetFill = 1;
    injector.visible = false;
    shaker.visible = false;
    setScene('process');
    // Status dan lembar kerja berjalan menurut jam nyata, terlepas dari fps WebGL.
    processState.timer = setInterval(() => { syncProcessState(); }, 50);
    return { ok: true, batchId: formula.batchId, durationMs: PROCESS_TOTAL_MS };
  }

  /** Hentikan SOP bila ada perintah lain yang mengambil alih adegan. */
  function stopProcess() {
    clearProcessTimer();
    processState.active = false;
    processState.startedAt = 0;
    processState.stageIndex = -1;
    processState.onStage = null;
    processState.onDone = null;
    processArtState.stageId = null;
    processDrops.visible = false;
    processSparks.visible = false;
    filterStream.visible = false;
    lampBeam.visible = false;
    processRing.visible = false;
    closeCap();
    if (processAromaActive) {
      processAromaActive = false;
      processAroma = '';
      redrawAromaBoard();
    }
  }

  /** Satu tahap SOP dipajang manual (dipakai tombol "langkah" di konsol). */
  function showProcessStage(index) {
    const next = Math.max(0, Math.min(PROCESS_STAGES.length - 1, Number(index) || 0));
    clearProcessTimer();
    processState.active = false;
    processState.startedAt = 0;
    processState.onStage = null;
    processState.onDone = null;
    processState.stageIndex = next;
    processState.t = PROCESS_STAGES.slice(0, next).reduce((sum, item) => sum + item.durationMs, 0);
    processArtState.stageId = PROCESS_STAGES[next].id;
    processArtState.progress = 0.5;
    processArtState.pass = next === PROCESS_STAGES.length - 1;
    processArtState.grams = next >= 3 ? processArtState.formula?.totalGrams ?? 50 : 0;
    redrawFormulaSheet();
    redrawScale(true);
    setScene('process');
    animateProcess(PROCESS_STAGES[next], 0.5, 0);
    return { ...PROCESS_STAGES[next], index: next };
  }

  /** Animasi per tahap; dipanggil dari render loop dengan dt detik. */
  function animateProcess(stage, progress, dt) {
    const id = stage.id;
    processRing.visible = true;
    processRing.rotation.z += dt * (id === 'blend' ? 2.4 : 0.8);
    processRing.position.y = 2.32 + Math.sin(sceneTime * 2) * 0.04;
    processRing.material.opacity = id === 'qc' ? 0.85 : 0.55;

    const doseIndex = Math.min(vials.length - 1, Math.floor(progress * vials.length));
    vials.forEach((vial, index) => {
      const local = progress * vials.length - index;
      const lift = id === 'dose' && local >= 0 && local <= 1
        ? Math.sin(local * Math.PI) * 0.12
        : 0;
      vial.group.position.y = vial.baseY + lift;
    });

    const showDrops = id === 'dose' || id === 'blend';
    processDrops.visible = showDrops;
    if (showDrops) {
      for (let index = 0; index < processDropCount; index += 1) {
        const source = vials[index % vials.length];
        const travel = (sceneTime * 1.6 + index / processDropCount) % 1;
        dummy.position.set(
          THREE.MathUtils.lerp(source.x, 0, travel),
          THREE.MathUtils.lerp(source.group.position.y - 0.18, 2.18, travel),
          0.12 - travel * 0.05,
        );
        dummy.scale.setScalar(0.65 + Math.sin(travel * Math.PI) * (id === 'blend' ? 0.4 : 0.8));
        dummy.updateMatrix();
        processDrops.setMatrixAt(index, dummy.matrix);
      }
      processDrops.instanceMatrix.needsUpdate = true;
    }

    filterStream.visible = id === 'filter';
    if (filterStream.visible) {
      filterStream.scale.y = 0.8 + Math.sin(sceneTime * 18) * 0.2;
      flaskLiquid.material.opacity = 0.55 + Math.sin(sceneTime * 4) * 0.2;
    }
    lampBeam.visible = id === 'qc';
    if (lampBeam.visible) qcLamp.rotation.y = Math.sin(sceneTime * 1.4) * 0.5;
    processSparks.visible = id === 'qc';
    if (processSparks.visible) {
      const burst = Math.sin(progress * Math.PI);
      for (let index = 0; index < processSparkCount; index += 1) {
        const spark = processSparkState[index];
        const angle = spark.angle + sceneTime * spark.speed;
        const radius = spark.radius * (0.35 + burst * 0.65);
        dummy.position.set(
          Math.cos(angle) * radius,
          1.86 + Math.sin(angle * 1.7 + spark.phase) * 0.34 * burst,
          Math.sin(angle) * radius * 0.55,
        );
        dummy.scale.setScalar(0.6 + burst * 1.4);
        dummy.updateMatrix();
        processSparks.setMatrixAt(index, dummy.matrix);
      }
      processSparks.instanceMatrix.needsUpdate = true;
    }
  }

  /** Animasi satu botol pindah dari rak kosong ke rak terisi. */
  function addFilledBottle({ username = 'viewer', number = viewerIdentity.shape, color = '', avatar = '' } = {}) {
    const value = normalizeShapeNumber(number);
    const cleanUser = String(username ?? 'viewer').replace(/^@/, '') || 'viewer';
    const key = `${cleanUser.toLowerCase()}:${value}`;
    const now = Date.now();
    if (key === lastFillKey && now - lastFillAt < 2500) return false;
    lastFillKey = key;
    lastFillAt = now;

    // Transfer sebelumnya belum selesai: simpan dulu agar tidak hilang dari rak.
    if (transferState) {
      commitFilledBottle(transferState.entry);
      transferState = null;
    }
    const shape = shapeForNumber(value);
    const sourceSide = value <= EMPTY_SHAPE_COUNT ? 'empty' : 'filled';
    const sourceIndex = value <= EMPTY_SHAPE_COUNT ? value - 1 : value - EMPTY_SHAPE_COUNT - 1;
    // Slot lokal rak sudah diskalai; posisi dunia harus memakai scale group aktif.
    const from = worldSlot(sourceIndex, sourceSide);
    const to = worldSlot(Math.min(EMPTY_SHAPE_COUNT - 1, filledEntries.length), 'filled');
    const fromScale = new THREE.Vector3(
      shape.width / 0.62 * rackGroups[sourceSide].scale.x * 0.86,
      shape.height / 0.95 * rackGroups[sourceSide].scale.y * 0.86,
      shape.depth / 0.34 * rackGroups[sourceSide].scale.z * 0.86,
    );
    const toScale = new THREE.Vector3(
      shape.width / 0.62 * rackGroups.filled.scale.x * 0.86,
      shape.height / 0.95 * rackGroups.filled.scale.y * 0.86,
      shape.depth / 0.34 * rackGroups.filled.scale.z * 0.86,
    );
    transferBody.material.color.set(color || shape.liquid);
    transferGroup.scale.copy(fromScale);
    transferGroup.position.set(from.x, from.y, from.z);
    transferGroup.rotation.y = 0;
    transferGroup.visible = true;
    transferState = {
      from,
      to,
      fromScale,
      toScale,
      t: 0,
      entry: { username: cleanUser, number: value, color: color || shape.liquid, avatar },
    };
    return true;
  }

  /** Zoom dolly yang mulus; dipakai wheel, tombol konsol, dan perintah bus. */
  let zoomFactor = 1;
  function zoomCamera(factor = 1) {
    if (!Number.isFinite(factor)) return zoomFactor;
    zoomFactor = THREE.MathUtils.clamp(zoomFactor * factor, 0.55, 1.8);
    const base = goals[sceneName] ?? goals.boot;
    const target = new THREE.Vector3(...base.target);
    const offset = new THREE.Vector3(...base.position).sub(target).multiplyScalar(zoomFactor);
    goal.target.copy(target);
    goal.position.copy(target).add(offset);
    goal.fov = base.fov;
    return zoomFactor;
  }

  function setScene(name, payload = {}) {
    const nextScene = goals[name] ? name : 'boot';
    const leavingZoom = sceneName === 'bottle' && nextScene !== 'bottle';
    const leavingProcess = sceneName === 'process' && nextScene !== 'process';
    if (nextScene === 'bottle' && sceneName !== 'bottle') previousScene = sceneName;
    if (leavingProcess) stopProcess();
    sceneName = nextScene;
    sceneTime = 0;
    zoomFactor = 1;
    const cameraGoal = goals[sceneName];
    goal.position.set(...cameraGoal.position);
    goal.target.set(...cameraGoal.target);
    goal.fov = cameraGoal.fov;
    // Stiker hanya terbaca kalau botol berhenti berputar dan menghadap kamera.
    if (sceneName === 'bottle') hero.rotation.y = 0;
    const overview = sceneName === 'racks';
    hero.visible = !overview;
    contactShadow.visible = !overview;
    rackGroups.empty.visible = sceneName !== 'bottle';
    rackGroups.filled.visible = sceneName !== 'bottle';
    candidates.visible = sceneName === 'scan';
    mixer.visible = sceneName === 'mix' || sceneName === 'premium';
    injector.visible = injectState.active || sceneName === 'inject';
    shaker.visible = shakeState.active || sceneName === 'shake';
    // SOP peracikan memakai rig khusus; rig lama disembunyikan supaya frame
    // vertikal tetap rapi dan tidak ada dua mesin yang saling menutupi.
    lab.visible = sceneName === 'process';
    if (lab.visible) applyLabLayout();
    aromaBoard.visible = !overview;
    quotePanel.visible = !overview && (sceneName === 'result' || sceneName === 'premium');
    coinBoard.visible = !overview && (sceneName === 'boot' || sceneName === 'scan');
    queueBoard.visible = !overview && !['result', 'premium', 'bottle', 'process'].includes(sceneName);
    monitor.visible = !overview && ['scan', 'analyze', 'result', 'premium'].includes(sceneName);
    if (sceneName === 'mix' || sceneName === 'premium') targetFill = 1;
    if (leavingZoom) previousScene = null;
    if (payload.product && !currentProduct) setProduct(payload.product, payload.variant);
    if (payload.theme) {
      const subtitle = payload.theme.theme ?? payload.theme.family ?? `ATELIER AROMA · ${visual.wordmark}`;
      const plaqueSubtitle = subtitle.toUpperCase().slice(0, 34);
      plaqueArt.ctx.clearRect(0, 0, plaqueArt.canvas.width, plaqueArt.canvas.height);
      drawPlaque(plaqueArt.ctx, plaqueArt.canvas.width, plaqueArt.canvas.height, plaqueSubtitle, visual);
      plaqueArt.texture.needsUpdate = true;
    }
  }

  /** Kembali dari zoom ke adegan sebelum botol diperbesar. */
  function exitBottleZoom() {
    if (sceneName !== 'bottle') return sceneName;
    const back = previousScene && goals[previousScene] ? previousScene : 'result';
    setScene(back);
    return back;
  }

  function showChat({ username = 'viewer', comment = '', avatar = '' } = {}) {
    chatLines.push({ user: username, text: comment, avatar });
    if (chatLines.length > 8) chatLines.shift();
    redrawMonitor();
  }

  function clearChat() {
    chatLines = [];
    redrawMonitor();
  }

  function setQuote(quote) {
    lastQuote = { ...lastQuote, ...quote };
    quoteArt.ctx.clearRect(0, 0, quoteArt.canvas.width, quoteArt.canvas.height);
    drawQuote(quoteArt.ctx, quoteArt.canvas.width, quoteArt.canvas.height, lastQuote, visual);
    quoteArt.texture.needsUpdate = true;
  }

  function setGift(tier) {
    const coins = COIN_TIERS.find((item) => item.coins === Number(tier));
    if (coins) {
      premiumPulse = coins.coins >= 10 ? 1 : coins.coins === 2 ? 0.5 : 0.2;
      const scene = coins.coins === 1 ? 'boot' : coins.effect;
      setScene(scene);
      return;
    }
    if (tier === 'premium') {
      premiumPulse = 1;
      setScene('premium');
    } else if (tier === 'sparkle') {
      premiumPulse = 0.5;
    } else if (tier === 'mix') {
      setScene('mix');
    }
  }

  function resize() {
    const width = canvas.clientWidth || window.innerWidth;
    const height = canvas.clientHeight || window.innerHeight;
    const nextPortrait = detectOrientation();
    if (nextPortrait !== portrait) {
      portrait = nextPortrait;
      // Transisi kamera + rak berjalan together; tidak ada lompatan layout.
      applyRackLayout();
    }
    renderer.setSize(width, height, false);
    camera.aspect = width / Math.max(height, 1);
    camera.updateProjectionMatrix();
  }

  const clock = new THREE.Clock();
  const frameBudget = 1 / preset.fps;
  const minRatio = Math.max(1, preset.pixelRatio - 0.5);
  let pendingTime = 0;
  let sampleTime = 0;
  let sampleFrames = 0;
  let measuredFps = preset.fps;
  function render() {
    pendingTime += clock.getDelta();
    if (pendingTime < frameBudget) return;
    const frameTime = pendingTime;
    const dt = Math.min(frameTime, 0.05);
    pendingTime = 0;
    sceneTime += dt;
    if (gltfMixer) gltfMixer.update(dt);
    for (let i = scriptedAnims.length - 1; i >= 0; i--) {
      const a = scriptedAnims[i];
      a.t += dt;
      const k = a.dur <= 0 ? 1 : Math.min(1, a.t / a.dur);
      try { a.update(k, dt); } catch {}
      if (k >= 1) { try { a.done?.(); } catch {} scriptedAnims.splice(i, 1); }
    }
    const ease = 1 - Math.exp(-3.2 * dt);
    camera.position.lerp(goal.position, ease);
    lookAt.lerp(goal.target, ease);
    camera.lookAt(lookAt);
    camera.fov += (goal.fov - camera.fov) * ease;
    camera.updateProjectionMatrix();

    const spin = sceneName === 'bottle' ? 0 : sceneName === 'mix' ? 0.55 : sceneName === 'premium' ? 0.4 : 0.2;
    if (spin) hero.rotation.y += dt * spin;
    // Botol "mengapung" 12 mm; kaki tetap menyentuh podium secara visual.
    hero.position.y = HERO_Y + Math.sin(sceneTime * 1.1) * 0.012 + heroAnimOffset.y;
    hero.position.x = heroAnimOffset.x;
    hero.position.z = heroAnimOffset.z;
    animateCap(dt);

    if (injectState.active) {
      injectState.t += dt;
      const t = Math.min(1, injectState.t / injectState.duration);
      const dip = Math.sin(Math.min(1, t * 1.25) * Math.PI);
      syringe.position.y = 2.72 - dip * 0.3;
      plunger.position.y = 0.32 - t * 0.2;
      injectStream.visible = t > 0.16 && t < 0.88;
      injectStream.position.set(0, 1.92, 0);
      injectStream.scale.setScalar(1 + Math.sin(sceneTime * 24) * 0.14);
      for (let index = 0; index < injectDropCount; index += 1) {
        const travel = (sceneTime * 1.9 + index / injectDropCount) % 1;
        dummy.position.set(
          Math.sin(index * 2.7) * 0.03,
          2.05 - travel * 0.38,
          Math.cos(index * 2.7) * 0.03,
        );
        dummy.scale.setScalar(0.7 + Math.sin(travel * Math.PI) * 0.7);
        dummy.updateMatrix();
        injectDrops.setMatrixAt(index, dummy.matrix);
      }
      injectDrops.instanceMatrix.needsUpdate = true;
      if (t >= 1) {
        injectState.active = false;
        injectStream.visible = false;
        closeCapAfter(300);
      }
    } else {
      syringe.position.y = 2.72;
      plunger.position.y = 0.32;
      injectStream.visible = false;
    }

    if (shakeState.active) {
      shakeState.t += dt;
      const t = Math.min(1, shakeState.t / shakeState.duration);
      const burst = Math.sin(Math.PI * t);
      hero.rotation.z = Math.sin(t * 44) * 0.1 * burst;
      hero.position.x = Math.sin(t * 38) * 0.08 * burst;
      hero.position.y += Math.abs(Math.sin(t * 26)) * 0.055 * burst;
      gyroA.rotation.y += dt * 9 * burst;
      gyroB.rotation.x += dt * 11 * burst;
      for (let index = 0; index < sparkCount; index += 1) {
        const spark = sparkState[index];
        const angle = spark.angle + sceneTime * spark.speed;
        const radius = spark.radius * (0.35 + burst * 0.65);
        dummy.position.set(
          Math.cos(angle) * radius,
          1.62 + Math.sin(angle * 1.7 + spark.phase) * 0.36 * burst,
          Math.sin(angle) * radius * 0.55,
        );
        dummy.scale.setScalar(0.6 + burst * 1.4);
        dummy.updateMatrix();
        sparks.setMatrixAt(index, dummy.matrix);
      }
      sparks.instanceMatrix.needsUpdate = true;
      if (t >= 1) {
        shakeState.active = false;
        hero.rotation.z = 0;
        hero.position.x = 0;
      }
    } else {
      sparks.visible = false;
    }

    if (processState.active) {
      const frame = syncProcessState();
      if (frame && processState.active) animateProcess(frame.stage, frame.progress, dt);
    }

    if (colorTween.active) {
      colorTween.t = Math.min(1, colorTween.t + dt / colorTween.duration);
      const t = colorTween.t;
      const eased = t * t * (3 - 2 * t);
      const mixed = colorTween.from.clone().lerp(colorTween.to, eased);
      liquidMaterial.color.copy(mixed);
      liquidSurface.material.color.copy(mixed.clone().lerp(new THREE.Color(0xffffff), 0.3));
      liquidSurface.material.emissive.copy(mixed);
      bubbleMaterial.color.copy(mixed.clone().lerp(new THREE.Color(0xffffff), 0.35));
      injectStream.material.color.copy(mixed);
      injectDrops.material.color.copy(mixed);
      if (t >= 1) colorTween.active = false;
    }

    mixerRing.rotation.z += dt * 1.1;
    mixerRing.position.y = 2.95 + Math.sin(sceneTime * 2.2) * 0.05;
    ring.material.color.setHSL(0.1, 0.65, 0.55 + Math.sin(sceneTime * 1.4) * 0.08);

    // Sorotan nomor di rak berdenyut supaya penonton melihat slot yang dipilih.
    selectionHighlight.material.opacity = 0.2 + (Math.sin(sceneTime * 3.4) + 1) * 0.14;

    // Animasi botol pindah dari rak kosong ke rak terisi.
    if (transferState) {
      transferState.t = Math.min(1, transferState.t + dt / 1.4);
      const t = transferState.t;
      const smooth = t * t * (3 - 2 * t);
      transferGroup.position.set(
        THREE.MathUtils.lerp(transferState.from.x, transferState.to.x, smooth),
        THREE.MathUtils.lerp(transferState.from.y, transferState.to.y, smooth) + Math.sin(t * Math.PI) * 0.42,
        THREE.MathUtils.lerp(transferState.from.z, transferState.to.z - 0.02, smooth),
      );
      transferGroup.scale.lerpVectors(transferState.fromScale, transferState.toScale, smooth);
      transferGroup.rotation.y = t * Math.PI * 2;
      if (t >= 1) {
        commitFilledBottle(transferState.entry);
        transferGroup.visible = false;
        transferState = null;
      }
    }

    // Cairan naik perlahan: bidang potong menentukan permukaan, bukan skala botol.
    mixProgress += (targetFill - mixProgress) * (1 - Math.exp(-1.05 * dt));
    const topLocal = LIQUID_BOTTOM + LIQUID_HEIGHT * mixProgress;
    liquidClip.constant = hero.position.y + topLocal;
    liquidSurface.position.y = topLocal - 0.004;
    liquidSurface.visible = mixProgress > 0.02;
    const filling = targetFill > mixProgress + 0.02;
    bubbles.visible = filling && (mixer.visible || sceneName === 'bottle') && mixProgress > 0.08;
    if (bubbles.visible) {
      bubbleState.forEach((bubble, index) => {
        const travel = (sceneTime * bubble.speed + bubble.phase) % 1;
        const span = Math.max(0.04, topLocal - LIQUID_BOTTOM - 0.08);
        dummy.position.set(bubble.x, LIQUID_BOTTOM + 0.04 + travel * span, bubble.z);
        dummy.scale.setScalar(bubble.size * (0.75 + Math.sin(travel * Math.PI) * 0.35));
        dummy.updateMatrix();
        bubbles.setMatrixAt(index, dummy.matrix);
      });
      bubbles.instanceMatrix.needsUpdate = true;
    }
    candidateMeshes.forEach(({ mini }, index) => {
      mini.rotation.y += dt * (0.3 + index * 0.08);
    });

    if (mixer.visible) {
      dropState.forEach((drop, index) => {
        const t = (sceneTime * drop.speed + drop.phase) % 1;
        dummy.position.set(drop.x, 2.82 - t * 0.85, drop.z);
        dummy.scale.setScalar(0.75 + Math.sin(t * Math.PI) * 0.6);
        dummy.updateMatrix();
        drops.setMatrixAt(index, dummy.matrix);
      });
      drops.instanceMatrix.needsUpdate = true;
    }

    particles.rotation.y += dt * 0.06;
    particleMaterial.opacity = 0.45 + Math.sin(sceneTime * 1.6) * 0.12 + premiumPulse * 0.25;
    premiumPulse = Math.max(0, premiumPulse - dt * 0.35);
    if (serveFeedback && Date.now() - serveFeedback.at > 2200) {
      serveFeedback = null;
      redrawGiftQueue();
    }
    if (sceneName === 'premium' && sceneTime > 3.5) setScene('result');

    renderer.render(scene, camera);

    // Turunkan resolusi otomatis jika PC penonton tidak sanggup mempertahankan fps.
    sampleTime += frameTime;
    sampleFrames += 1;
    if (sampleTime >= 2) {
      measuredFps = sampleFrames / sampleTime;
      sampleTime = 0;
      sampleFrames = 0;
      if (measuredFps < 22 && pixelRatio > minRatio) {
        pixelRatio = Math.max(minRatio, Math.round((pixelRatio - 0.25) * 100) / 100);
        renderer.setPixelRatio(pixelRatio);
        resize();
      }
    }
  }
  // Klik botol untuk zoom; klik papan antrian 3D untuk menandai gift "Layani".
  const raycaster = new THREE.Raycaster();
  const pointer = new THREE.Vector2();
  function handleStageClick(event) {
    const rect = canvas.getBoundingClientRect();
    pointer.set(
      ((event.clientX - rect.left) / Math.max(rect.width, 1)) * 2 - 1,
      -((event.clientY - rect.top) / Math.max(rect.height, 1)) * 2 + 1,
    );
    raycaster.setFromCamera(pointer, camera);
    if (sceneName === 'bottle') {
      if (typeof onBottleZoom === 'function') onBottleZoom(true);
      return;
    }
    if (typeof onBottleZoom === 'function' && raycaster.intersectObjects([label, body], false).length) {
      onBottleZoom(false);
      return;
    }
    // Klik botol di rak mana pun → pilih nomor desain; papan kosong juga bisa diklik.
    if (typeof onShapeSelect === 'function' && !['result', 'premium', 'bottle'].includes(sceneName)) {
      const bottleHit = raycaster.intersectObjects([...emptyRackMeshes, ...filledRackMeshes], false)[0];
      if (bottleHit?.object?.userData?.shapeNumber) {
        onShapeSelect(bottleHit.object.userData.shapeNumber);
        return;
      }
      const boardHit = raycaster.intersectObject(emptyBoard, false)[0];
      if (boardHit?.uv) {
        const cellW = (emptyBoardArt.canvas.width - 76) / 10;
        const cellH = (emptyBoardArt.canvas.height - 116) / 5;
        const col = Math.floor((boardHit.uv.x * emptyBoardArt.canvas.width - 38) / cellW);
        const row = Math.floor(((1 - boardHit.uv.y) * emptyBoardArt.canvas.height - 96) / cellH);
        if (col >= 0 && col < 10 && row >= 0 && row < 5) {
          onShapeSelect(row * 10 + col + 1);
          return;
        }
      }
    }
    if (typeof onGiftServe !== 'function' || !queueBoard.visible || !giftQueueRows.length) return;
    const hit = raycaster.intersectObject(queueFace, false)[0];
    if (!hit?.uv) return;
    const y = (1 - hit.uv.y) * queueArt.canvas.height;
    const index = Math.floor((y - 112) / 90);
    const item = giftQueueRows[index];
    if (item) void onGiftServe(item.id);
  }
  function handleWheel(event) {
    event.preventDefault();
    zoomCamera(event.deltaY > 0 ? 1.12 : 0.89);
  }
  canvas.addEventListener('click', handleStageClick);
  canvas.addEventListener('wheel', handleWheel, { passive: false });

  renderer.setAnimationLoop(render);
  resize();

  // Gambar ulang label setelah font self-hosted tersedia.
  if (document.fonts?.ready) document.fonts.ready.then(redrawLabel);

  return {
    setProduct,
    setScene,
    setViewer,
    showChat,
    clearChat,
    setQuote,
    setGift,
    setGiftQueue,
    flashServed,
    exitBottleZoom,
    selectBottleShape,
    addFilledBottle,
    setDye,
    setCap,
    setAroma,
    pickBottle,
    openCap: openCapCommand,
    closeCap: closeCapCommand,
    pour,
    mix,
    applySticker,
    setSceneProp,
    setBackground,
    setBottleAsset,
    listClips,
    playClip,
    stopClips,
    setMaterial,
    playSequence,
    createCustomProduct,
    inject,
    shake,
    showcase,
    runProcess,
    stopProcess,
    showProcessStage,
    zoomCamera,
    resize,
    getStats() {
      return {
        quality: qualityName,
        pixelRatio: Number(pixelRatio.toFixed(2)),
        fps: Math.round(measuredFps),
        particles: particleCount,
        drops: dropCount,
        bubbles: bubbleCount,
        fill: Math.round(mixProgress * 100),
        shape: currentShape.number,
        shapeName: currentShape.name,
        cap: currentShape.capType,
        capLabel: currentShape.capLabel,
        capHint: currentShape.capHint,
        capStyle: capState.style,
        capFinish: currentShape.capFinish,
        finish: currentShape.finish,
        baseId: currentShape.baseId,
        dye: currentShape.dye,
        dyeName: currentShape.dyeName,
        liquid: currentShape.liquid,
        aroma: customAroma || currentShape.aroma,
        bottleModels: EMPTY_SHAPE_COUNT,
        viewer: viewerIdentity.username,
        layout: portrait ? 'vertical' : 'horizontal',
        zoom: Number(zoomFactor.toFixed(2)),
        process: processState.active || processState.stageIndex >= 0
          ? (processArtState.stageId ?? PROCESS_STAGES[Math.max(0, processState.stageIndex)]?.id)
          : null,
        processStage: processState.stageIndex + 1,
        processLabel: processState.stageIndex >= 0
          ? (PROCESS_STAGES[processState.stageIndex]?.label ?? '')
          : '',
        batchId: processArtState.formula?.batchId ?? null,
        sticker: stickerState,
        background: backgroundState,
        customProduct: customProductState,
        formula: processArtState.formula
          ? {
            product: processArtState.formula.product,
            variant: processArtState.formula.variant,
            totalGrams: processArtState.formula.totalGrams,
            materials: processArtState.formula.materials.map(({ role, name, percent, grams, drops }) => (
              { role, name, percent, grams, drops }
            )),
          }
          : null,
      };
    },
    get scene() { return sceneName; },
    dispose() {
      clearProcessTimer();
      canvas.removeEventListener('click', handleStageClick);
      canvas.removeEventListener('wheel', handleWheel);
      renderer.setAnimationLoop(null);
      renderer.dispose();
    },
  };
}
