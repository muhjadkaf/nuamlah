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
import { EMPTY_SHAPE_COUNT, SHAPE_COUNT, normalizeShapeNumber, shapeForNumber } from './bottle-shapes.js';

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
 * Botol hero memakai penampang datar supaya stiker 0.50×0.375 menempel rata;
 * silhouette tetap berubah lewat lebar, tinggi, dan radius sudut per keluarga.
 */
function makeHeroBottleGeometry(shape, inset = 0, heightOverride = null) {
  const width = Math.max(0.32, shape.width - inset);
  const height = heightOverride ?? Math.max(0.5, shape.height - inset);
  const depth = Math.max(0.2, Math.min(0.34, shape.depth - inset));
  const radiusByFamily = {
    silinder: width * 0.24,
    kotak: 0.025,
    bulat: Math.min(width, height) * 0.48,
    heksagon: width * 0.12,
    kerucut: width * 0.08,
    gelas: width * 0.18,
    tekan: width * 0.06,
    leher: width * 0.1,
    punding: width * 0.3,
    kapsul: width * 0.42,
  };
  const radius = Math.max(0.015, radiusByFamily[shape.family] ?? 0.03);
  return new RoundedBoxGeometry(width, height, depth, 5, radius);
}

/** Geometri prosedural untuk 10 keluarga bentuk botol (dipakai di rak). */
function makeBottleGeometry(shape, inset = 0) {
  const width = Math.max(0.12, shape.width - inset);
  const height = Math.max(0.16, shape.height - inset);
  const depth = Math.max(0.1, shape.depth - inset);
  const radius = Math.max(0.015, shape.radius);
  switch (shape.family) {
    case 'silinder':
      return new THREE.CylinderGeometry(width * 0.47, width * 0.5, height, 32);
    case 'heksagon':
      return new THREE.CylinderGeometry(width * 0.48, width * 0.5, height, 6);
    case 'kerucut':
      return new THREE.CylinderGeometry(width * 0.3, width * 0.52, height, 32);
    case 'gelas':
      return new THREE.CylinderGeometry(width * 0.52, width * 0.42, height, 32);
    case 'leher':
      return new THREE.CylinderGeometry(width * 0.36, width * 0.5, height, 24);
    case 'punding':
      return new THREE.LatheGeometry([
        new THREE.Vector2(width * 0.2, -height / 2),
        new THREE.Vector2(width * 0.46, -height * 0.36),
        new THREE.Vector2(width * 0.52, 0),
        new THREE.Vector2(width * 0.44, height * 0.34),
        new THREE.Vector2(width * 0.28, height / 2),
      ], 32);
    case 'bulat': {
      const geometry = new THREE.SphereGeometry(width / 2, 32, 20);
      geometry.scale(1, height / width, depth / width);
      return geometry;
    }
    case 'kapsul':
      return new THREE.CapsuleGeometry(width * 0.42, Math.max(0.05, height - width * 0.84), 6, 24);
    case 'tekan':
      return new RoundedBoxGeometry(width * 1.12, height * 0.86, depth, 4, radius * 1.4);
    case 'kotak':
    default:
      return new RoundedBoxGeometry(width, height, depth, 4, radius);
  }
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

  const neck = new THREE.Mesh(new THREE.CylinderGeometry(0.09, 0.115, 0.17, 32), glassMaterial);
  neck.position.y = 0.56;
  hero.add(neck);
  const collar = new THREE.Mesh(new THREE.CylinderGeometry(0.125, 0.125, 0.055, 32), brass);
  collar.position.y = 0.66;
  hero.add(collar);
  const cap = new THREE.Mesh(
    new THREE.CylinderGeometry(0.155, 0.155, 0.22, 32),
    new THREE.MeshStandardMaterial({ color: 0x1b2226, metalness: 0.9, roughness: 0.22 }),
  );
  cap.position.y = 0.8;
  cap.castShadow = true;
  hero.add(cap);
  for (let index = 0; index < 5; index += 1) {
    const groove = new THREE.Mesh(new THREE.TorusGeometry(0.156, 0.004, 6, 32), brass);
    groove.rotation.x = Math.PI / 2;
    groove.position.y = 0.71 + index * 0.04;
    hero.add(groove);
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
    const miniCap = new THREE.Mesh(new THREE.CylinderGeometry(0.155, 0.155, 0.2, 24), cap.material);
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
  const emptyBottles = new THREE.InstancedMesh(rackBodyGeometry, emptyBottleMaterial, EMPTY_SHAPE_COUNT);
  const emptyCaps = new THREE.InstancedMesh(rackCapGeometry, brass, EMPTY_SHAPE_COUNT);
  const filledBottles = new THREE.InstancedMesh(rackBodyGeometry, filledBottleMaterial, EMPTY_SHAPE_COUNT);
  const filledCaps = new THREE.InstancedMesh(rackCapGeometry, brass, EMPTY_SHAPE_COUNT);
  rackGroups.empty.add(emptyBottles, emptyCaps);
  rackGroups.filled.add(filledBottles, filledCaps);

  function setRackMatrix(mesh, index, slot, shape, cap = false) {
    dummy.position.set(slot.x, slot.y + (cap ? 0.15 : 0), slot.z);
    dummy.scale.set(
      shape.width / 0.62,
      cap ? 1 : shape.height / 0.95,
      shape.depth / 0.34,
    );
    dummy.rotation.set(0, 0, 0);
    dummy.updateMatrix();
    mesh.setMatrixAt(index, dummy.matrix);
  }
  for (let index = 0; index < EMPTY_SHAPE_COUNT; index += 1) {
    const shape = shapeForNumber(index + 1);
    const slot = rackSlot(index, 'empty');
    setRackMatrix(emptyBottles, index, slot, shape);
    setRackMatrix(emptyCaps, index, slot, shape, true);
  }
  emptyBottles.instanceMatrix.needsUpdate = true;
  emptyCaps.instanceMatrix.needsUpdate = true;
  filledBottles.count = 0;
  filledCaps.count = 0;

  function renderFilledInstances() {
    filledBottles.count = Math.min(EMPTY_SHAPE_COUNT, filledEntries.length);
    filledCaps.count = filledBottles.count;
    filledEntries.slice(0, EMPTY_SHAPE_COUNT).forEach((entry, index) => {
      const shape = shapeForNumber(entry.number);
      const slot = rackSlot(index, 'filled');
      setRackMatrix(filledBottles, index, slot, shape);
      setRackMatrix(filledCaps, index, slot, shape, true);
      filledBottles.setColorAt(index, new THREE.Color(entry.color ?? shape.liquid));
    });
    filledBottles.instanceMatrix.needsUpdate = true;
    filledCaps.instanceMatrix.needsUpdate = true;
    if (filledBottles.instanceColor) filledBottles.instanceColor.needsUpdate = true;
    redrawFilledBoard();
  }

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
    renderFilledInstances();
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

  /** Ganti geometri botol hero sesuai nomor 1–100. */
  function applyBottleShape(shape) {
    currentShape = shape;
    body.geometry.dispose();
    body.geometry = makeHeroBottleGeometry(shape);
    liquid.geometry.dispose();
    liquid.geometry = makeHeroBottleGeometry(shape, 0.08, LIQUID_HEIGHT);
    label.position.z = HERO_LABEL_Z;
    foot.scale.set(shape.width / 0.62, 1, shape.depth / 0.34);
    // Torus sudah diputar 90°: sumbu lokal y menjadi kedalaman dunia.
    footRim.scale.set(shape.width / 0.62, shape.depth / 0.34, 1);
    liquidSurface.scale.set(
      Math.min(1, shape.width / 0.62), 1, Math.min(1, shape.depth / 0.34),
    );
    contactShadow.scale.set(shape.width / 0.62, shape.depth / 0.34, 1);
    glassMaterial.color.set(shape.color);
    liquidMaterial.color.set(shape.liquid);
    liquidSurface.material.color.set(new THREE.Color(shape.liquid).lerp(new THREE.Color(0xffffff), 0.3));
    liquidSurface.material.emissive.set(shape.liquid);
    bubbleMaterial.color.set(new THREE.Color(shape.accent).lerp(new THREE.Color(0xffffff), 0.35));
    viewerIdentity.shape = shape.number;
    moveSelectionHighlight(shape.number);
    redrawLabel();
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
    if (nextScene === 'bottle' && sceneName !== 'bottle') previousScene = sceneName;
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
    quotePanel.visible = !overview && (sceneName === 'result' || sceneName === 'premium');
    coinBoard.visible = !overview && (sceneName === 'boot' || sceneName === 'scan');
    queueBoard.visible = !overview && !['result', 'premium', 'bottle'].includes(sceneName);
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
    const ease = 1 - Math.exp(-3.2 * dt);
    camera.position.lerp(goal.position, ease);
    lookAt.lerp(goal.target, ease);
    camera.lookAt(lookAt);
    camera.fov += (goal.fov - camera.fov) * ease;
    camera.updateProjectionMatrix();

    const spin = sceneName === 'bottle' ? 0 : sceneName === 'mix' ? 0.55 : sceneName === 'premium' ? 0.4 : 0.2;
    if (spin) hero.rotation.y += dt * spin;
    // Botol "mengapung" 12 mm; kaki tetap menyentuh podium secara visual.
    hero.position.y = HERO_Y + Math.sin(sceneTime * 1.1) * 0.012;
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
      const bottleHit = raycaster.intersectObjects([emptyBottles, filledBottles], false)[0];
      if (bottleHit && bottleHit.instanceId != null) {
        const number = bottleHit.object === emptyBottles
          ? bottleHit.instanceId + 1
          : filledEntries[bottleHit.instanceId]?.number;
        if (number) {
          onShapeSelect(number);
          return;
        }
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
        viewer: viewerIdentity.username,
        layout: portrait ? 'vertical' : 'horizontal',
        zoom: Number(zoomFactor.toFixed(2)),
      };
    },
    get scene() { return sceneName; },
    dispose() {
      canvas.removeEventListener('click', handleStageClick);
      canvas.removeEventListener('wheel', handleWheel);
      renderer.setAnimationLoop(null);
      renderer.dispose();
    },
  };
}
