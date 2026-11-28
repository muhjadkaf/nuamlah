/**
 * Dunia 3D LOKAL Scent Theater (Three.js).
 * Teater ini menempelkan teks pada benda fisik (plakat, label botol, monitor QC,
 * panel quotation), bukan teks mengambang — mengikuti pagar visual Alkaff.
 */

import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';

import { COIN_TIERS } from './coin-tiers.js';
import { QUALITY_PRESETS } from './quality.js';

const ASSETS = '/assets/polyhaven';
const FONT = '"Plus Jakarta Sans", Arial, sans-serif';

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

const CAMERA_GOALS = {
  boot:    { position: [0, 2.05, 7.6], target: [0, 1.35, 0], fov: 38 },
  scan:    { position: [0, 1.62, 6.1], target: [0, 1.25, 0], fov: 38 },
  mix:     { position: [0.15, 1.85, 4.5], target: [0, 1.5, 0], fov: 36 },
  analyze: { position: [2.4, 1.75, 4.6], target: [0.3, 1.4, 0], fov: 37 },
  result:  { position: [0.9, 1.7, 5.9], target: [0.5, 1.4, 0], fov: 38 },
  premium: { position: [0.2, 1.65, 4.9], target: [0.2, 1.45, 0], fov: 36 },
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

function drawAvatar(ctx, entry, x, y, radius, label = '?') {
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
  ctx.lineWidth = 2;
  ctx.stroke();
}

function drawLabel(ctx, w, h, product, variant, visual = DEFAULT_VISUAL) {
  ctx.clearRect(0, 0, w, h);
  const gradient = ctx.createLinearGradient(0, 0, w, h);
  gradient.addColorStop(0, '#f4efe3');
  gradient.addColorStop(1, '#ded4bd');
  ctx.fillStyle = gradient;
  ctx.fillRect(0, 0, w, h);
  ctx.strokeStyle = '#a4844d';
  ctx.lineWidth = 4;
  ctx.strokeRect(12, 12, w - 24, h - 24);
  ctx.fillStyle = '#6b542e';
  ctx.font = `700 26px ${FONT}`;
  ctx.letterSpacing = '5px';
  ctx.textAlign = 'center';
  ctx.fillText(visual.wordmark, w / 2, 64);
  ctx.font = `600 15px ${FONT}`;
  ctx.letterSpacing = '3px';
  ctx.fillText(visual.subtitle, w / 2, 92);
  ctx.strokeStyle = '#a4844d';
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.moveTo(70, 112); ctx.lineTo(w - 70, 112); ctx.stroke();
  ctx.fillStyle = '#1d2328';
  ctx.font = `800 ${product.name.length > 18 ? 34 : 42}px ${FONT}`;
  ctx.letterSpacing = '0px';
  const words = product.name.toUpperCase().split(' ');
  const lines = words.length > 2 ? [words.slice(0, 2).join(' '), words.slice(2).join(' ')] : [words.join(' ')];
  lines.forEach((line, index) => ctx.fillText(line, w / 2, 172 + index * 42));
  ctx.fillStyle = '#6b542e';
  ctx.font = `500 19px ${FONT}`;
  ctx.fillText(Object.values(product.notes ?? {}).flat().slice(0, 3).join(' · '), w / 2, h - 58);
  ctx.font = `700 18px ${FONT}`;
  ctx.fillText(variant ?? product.variants?.[0] ?? 'EDP', w / 2, h - 28);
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

function drawGiftQueue(ctx, w, h, queue, avatarFor = () => null) {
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
  ctx.fillStyle = '#8fb0b7';
  ctx.font = `500 18px ${FONT}`;
  ctx.fillText('Klik baris untuk layani · username & foto dari event LIVE', 34, 94);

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

function drawQuote(ctx, w, h, quote, visual = DEFAULT_VISUAL, qrImage = null) {
  const gradient = ctx.createLinearGradient(0, 0, w, h);
  gradient.addColorStop(0, '#111c22');
  gradient.addColorStop(1, '#070d11');
  ctx.fillStyle = gradient;
  ctx.fillRect(0, 0, w, h);
  ctx.strokeStyle = '#a7844b';
  ctx.lineWidth = 4;
  ctx.strokeRect(10, 10, w - 20, h - 20);

  // QR Namlah mengambil sisi kanan panel; teks mengikuti lebar yang tersisa.
  const qrSize = qrImage ? 214 : 0;
  const textMax = w - 88 - qrSize;
  ctx.fillStyle = '#e8c98a';
  ctx.font = `700 22px ${FONT}`;
  ctx.letterSpacing = '4px';
  ctx.fillText(visual.quoteLabel, 44, 62);
  ctx.fillStyle = '#f2f5f4';
  ctx.font = `800 40px ${FONT}`;
  ctx.letterSpacing = '0px';
  ctx.fillText(quote.name ?? 'Pilih parfum', 44, 126, textMax);
  ctx.fillStyle = '#9bb2b8';
  ctx.font = `500 22px ${FONT}`;
  ctx.fillText(`${quote.variant ?? 'EDP'}  ·  ${quote.family ?? 'Parfum'}`, 44, 166, textMax);
  ctx.fillStyle = '#d8e2e3';
  ctx.font = `500 21px ${FONT}`;
  const notes = Object.values(quote.notes ?? {}).flat().join(' · ');
  ctx.fillText(notes, 44, 210, textMax);
  ctx.fillStyle = '#e8c98a';
  ctx.font = `800 46px ${FONT}`;
  ctx.fillText(quote.price ? `Rp${quote.price.toLocaleString('id-ID')}` : 'Hubungi kak', 44, 286, textMax);

  if (qrImage) {
    const x = w - qrSize - 44;
    const y = 92;
    ctx.fillStyle = '#fffdf7';
    roundRect(ctx, x, y, qrSize, qrSize, 16);
    ctx.fill();
    ctx.drawImage(qrImage, x + 10, y + 10, qrSize - 20, qrSize - 20);
    ctx.fillStyle = '#0c2f21';
    ctx.font = `800 20px ${FONT}`;
    ctx.letterSpacing = '3px';
    ctx.textAlign = 'center';
    ctx.fillText('NAMLAH QR', x + qrSize / 2, y + qrSize + 34);
    if (quote.qrCode) {
      ctx.fillStyle = '#6b7a6d';
      ctx.font = `500 15px ${FONT}`;
      ctx.letterSpacing = '1px';
      ctx.fillText(String(quote.qrCode).slice(0, 20), x + qrSize / 2, y + qrSize + 58);
    }
    ctx.textAlign = 'left';
    ctx.letterSpacing = '0px';
  }

  ctx.fillStyle = '#f6f1e4';
  ctx.font = `800 27px ${FONT}`;
  ctx.fillText(qrImage ? 'SCAN QR · SIMPAN + PESAN' : `DM KATA KUNCI ${quote.cta ?? 'QUOTE'}`, 44, h - 62, w - 88);
  ctx.fillStyle = '#7f959b';
  ctx.font = `400 15px ${FONT}`;
  ctx.fillText(
    qrImage ? 'QR mengarah ke produk Namlah · scan untuk memesan' : 'Harga contoh · wajib diverifikasi sebelum transaksi',
    44,
    h - 32,
    w - 88,
  );
}

export function createWorld(canvas, { transparent = false, quality = 'medium', brand = null, portrait = false, apiBase = '/api', onGiftServe = null } = {}) {
  const visual = visualFromBrand(brand);
  // Portrait 9:16 mempersempit sudut horizontal. Mundur sejajar arah kamera
  // membuat botol tetap muat tanpa mengubah komposisi adegan landscape.
  const portraitDistance = 1.38;
  const goalPosition = (entry) => {
    if (!portrait) return entry.position;
    const [px, py, pz] = entry.position;
    const [tx, ty, tz] = entry.target;
    return [
      tx + (px - tx) * portraitDistance,
      ty + (py - ty) * portraitDistance,
      tz + (pz - tz) * portraitDistance,
    ];
  };
  const goalFov = (entry) => entry.fov + (portrait ? 2 : 0);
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

  const bootGoal = CAMERA_GOALS.boot;
  const camera = new THREE.PerspectiveCamera(goalFov(bootGoal), 1, 0.1, 80);
  camera.position.set(...goalPosition(bootGoal));
  const goal = {
    position: new THREE.Vector3(...goalPosition(bootGoal)),
    target: new THREE.Vector3(...bootGoal.target),
    fov: goalFov(bootGoal),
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
  const hero = new THREE.Group();
  hero.position.y = 1.06;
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
  const body = new THREE.Mesh(new RoundedBoxGeometry(0.62, 0.95, 0.34, 5, 0.075), glassMaterial);
  body.castShadow = true;
  hero.add(body);
  const liquidMaterial = preset.transmission
    ? new THREE.MeshPhysicalMaterial({
      color: 0x14566a, transmission: 0.35, roughness: 0.14, metalness: 0.05,
      transparent: true, opacity: 0.92, envMapIntensity: 1.1,
    })
    : new THREE.MeshStandardMaterial({
      color: 0x14566a, roughness: 0.22, metalness: 0.08,
      transparent: true, opacity: 0.94, envMapIntensity: 1,
    });
  const liquid = new THREE.Mesh(new RoundedBoxGeometry(0.54, 0.68, 0.26, 4, 0.06), liquidMaterial);
  liquid.scale.y = 0.35;
  liquid.position.y = -0.38 + 0.34 * 0.35;
  hero.add(liquid);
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
  const labelArt = makeTexture(512, 384, (ctx, w, h) => {
    ctx.fillStyle = '#eee7d7'; ctx.fillRect(0, 0, w, h);
  });
  const label = new THREE.Mesh(
    new THREE.PlaneGeometry(0.45, 0.34),
    new THREE.MeshStandardMaterial({ map: labelArt.texture, roughness: 0.85, metalness: 0 }),
  );
  label.position.set(0, -0.02, 0.176);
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
    mini.position.set(pedestal.position.x, 0.5, 1.35);
    mini.scale.setScalar(0.62);
    mini.add(new THREE.Mesh(new RoundedBoxGeometry(0.62, 0.95, 0.34, 4, 0.07), glassMaterial.clone()));
    const miniLiquid = new THREE.Mesh(new RoundedBoxGeometry(0.54, 0.5, 0.26, 4, 0.05), liquidMaterial.clone());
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
    number.position.set(pedestal.position.x, 0.51, 1.66);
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
  mixerRing.position.y = 2.35;
  mixer.add(mixerRing);
  for (let index = 0; index < 3; index += 1) {
    const nozzle = new THREE.Mesh(
      new THREE.CylinderGeometry(0.035, 0.055, 0.28, 16),
      new THREE.MeshStandardMaterial({ color: 0xb99a63, metalness: 0.9, roughness: 0.25 }),
    );
    nozzle.position.set(-0.36 + index * 0.36, 2.2, 0);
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

  // Rak botol di kiri belakang.
  const shelf = new THREE.Mesh(new THREE.BoxGeometry(2.8, 0.08, 0.62), tableTop.material);
  shelf.position.set(-3.0, 1.15, -2.8);
  scene.add(shelf);
  for (const dx of [-1.2, 1.2]) {
    const bracket = new THREE.Mesh(new THREE.BoxGeometry(0.06, 1.1, 0.5), brass);
    bracket.position.set(-3.0 + dx, 0.55, -2.8);
    scene.add(bracket);
  }

  // Aset berat dimuat saat browser idle, tidak menghalangi frame pertama.
  const defer = (task) => {
    if (typeof requestIdleCallback === 'function') requestIdleCallback(task, { timeout: 2500 });
    else setTimeout(task, 600);
  };

  if (preset.hdri) {
    // Loader HDRI diimpor saat idle: frame pertama tidak menunggu addon ini.
    defer(async () => {
      try {
        const { RGBELoader } = await import('three/addons/loaders/RGBELoader.js');
        new RGBELoader().load(`${ASSETS}/hdri/studio_small_09_1k.hdr`, (hdr) => {
          const pmrem = new THREE.PMREMGenerator(renderer);
          scene.environment = pmrem.fromEquirectangular(hdr).texture;
          hdr.dispose();
          pmrem.dispose();
        }, undefined, () => { /* tanpa HDRI pencahayaan lokal tetap berfungsi */ });
      } catch {
        /* addon gagal dimuat — pencahayaan lokal tetap berfungsi */
      }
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
    // Sama dengan HDRI: GLTFLoader tidak masuk bundle awal teater.
    defer(async () => {
      try {
        const { GLTFLoader } = await import('three/addons/loaders/GLTFLoader.js');
        const gltfLoader = new GLTFLoader();
        gltfLoader.load(`${ASSETS}/models/wine_bottles_01/wine_bottles_01_1k.gltf`, ({ scene: root }) => {
          fitModel(root, 2.5, { x: -3.0, y: 1.2, z: -2.8 }, 0.15);
        }, undefined, () => {});
        gltfLoader.load(`${ASSETS}/models/industrial_microscope/industrial_microscope_1k.gltf`, ({ scene: root }) => {
          fitModel(root, 0.85, { x: 3.05, y: 0.98, z: -2.5 }, -0.45);
        }, undefined, () => {});
        gltfLoader.load(`${ASSETS}/models/modular_industrial_pipes_01/modular_industrial_pipes_01_1k.gltf`, ({ scene: root }) => {
          fitModel(root, 7.2, { x: 0, y: 3.45, z: -4.0 }, 0);
        }, undefined, () => {});
      } catch {
        /* model opsional — teater tetap tampil tanpa rak/mikroskop/pipa */
      }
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
  const avatarCache = new Map();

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
      };
      entry.image.onerror = () => {
        entry.failed = true;
        redrawMonitor();
        redrawGiftQueue();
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
    drawGiftQueue(queueArt.ctx, queueArt.canvas.width, queueArt.canvas.height, giftQueueRows, getAvatar);
    queueArt.texture.needsUpdate = true;
  }

  function setGiftQueue(queue = []) {
    giftQueueRows = queue.slice(0, 4);
    redrawGiftQueue();
  }

  function redrawLabel() {
    if (!currentProduct) return;
    labelArt.ctx.clearRect(0, 0, labelArt.canvas.width, labelArt.canvas.height);
    drawLabel(labelArt.ctx, labelArt.canvas.width, labelArt.canvas.height, currentProduct, currentProduct.variant, visual);
    labelArt.texture.needsUpdate = true;
  }

  function setProduct(product, variant, candidates = []) {
    currentProduct = { ...product, variant: variant ?? product.variants?.[0] ?? 'EDP' };
    glassMaterial.color.set(product.color ?? '#9fd7e2');
    liquidMaterial.color.set(product.liquid ?? '#14566a');
    particleMaterial.color.set(product.accent ?? '#8adfec');
    drops.material.color.set(product.accent ?? '#f1d39a');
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

  function setScene(name, payload = {}) {
    sceneName = CAMERA_GOALS[name] ? name : 'boot';
    sceneTime = 0;
    const cameraGoal = CAMERA_GOALS[sceneName];
    goal.position.set(...goalPosition(cameraGoal));
    goal.target.set(...cameraGoal.target);
    goal.fov = goalFov(cameraGoal);
    candidates.visible = sceneName === 'scan';
    mixer.visible = sceneName === 'mix' || sceneName === 'premium';
    quotePanel.visible = sceneName === 'result' || sceneName === 'premium';
    coinBoard.visible = sceneName === 'boot' || sceneName === 'scan';
    queueBoard.visible = !['result', 'premium'].includes(sceneName);
    monitor.visible = ['scan', 'analyze', 'result', 'premium'].includes(sceneName);
    if (sceneName === 'mix' || sceneName === 'premium') targetFill = 1;
    if (payload.product && !currentProduct) setProduct(payload.product, payload.variant);
    if (payload.theme) {
      const subtitle = payload.theme.theme ?? payload.theme.family ?? `ATELIER AROMA · ${visual.wordmark}`;
      const plaqueSubtitle = subtitle.toUpperCase().slice(0, 34);
      plaqueArt.ctx.clearRect(0, 0, plaqueArt.canvas.width, plaqueArt.canvas.height);
      drawPlaque(plaqueArt.ctx, plaqueArt.canvas.width, plaqueArt.canvas.height, plaqueSubtitle, visual);
      plaqueArt.texture.needsUpdate = true;
    }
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

  let qrImage = null;
  let qrSource = '';

  function redrawQuote() {
    quoteArt.ctx.clearRect(0, 0, quoteArt.canvas.width, quoteArt.canvas.height);
    drawQuote(quoteArt.ctx, quoteArt.canvas.width, quoteArt.canvas.height, lastQuote, visual, qrImage);
    quoteArt.texture.needsUpdate = true;
  }

  /** QR dibuat di browser dari URL /q/<kode>; tidak ada permintaan ke layanan pihak ketiga. */
  function loadQr(url) {
    const source = String(url ?? '');
    if (source === qrSource) return;
    qrSource = source;
    qrImage = null;
    if (!source || typeof window.qrcode !== 'function') {
      redrawQuote();
      return;
    }
    try {
      const qr = window.qrcode(0, 'M');
      qr.addData(source, 'Byte');
      qr.make();
      const image = new Image();
      image.onload = () => {
        if (qrSource === source) {
          qrImage = image;
          redrawQuote();
        }
      };
      image.src = qr.createDataURL(4, 4);
    } catch {
      /* URL terlalu panjang atau pustaka QR absen — panel tetap menampilkan quotation */
    }
    redrawQuote();
  }

  function setQuote(quote) {
    lastQuote = { ...lastQuote, ...quote };
    if (Object.hasOwn(quote, 'qrUrl')) loadQr(quote.qrUrl);
    else redrawQuote();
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

    const spin = sceneName === 'mix' ? 0.55 : sceneName === 'premium' ? 0.4 : 0.2;
    hero.rotation.y += dt * spin;
    hero.position.y = 1.06 + Math.sin(sceneTime * 1.1) * 0.012;
    mixerRing.rotation.z += dt * 1.1;
    mixerRing.position.y = 2.35 + Math.sin(sceneTime * 2.2) * 0.05;
    ring.material.color.setHSL(0.1, 0.65, 0.55 + Math.sin(sceneTime * 1.4) * 0.08);

    mixProgress += (targetFill - mixProgress) * (1 - Math.exp(-1.4 * dt));
    liquid.scale.y = mixProgress;
    liquid.position.y = -0.38 + 0.34 * mixProgress;
    candidateMeshes.forEach(({ mini }, index) => {
      mini.rotation.y += dt * (0.3 + index * 0.08);
    });

    if (mixer.visible) {
      dropState.forEach((drop, index) => {
        const t = (sceneTime * drop.speed + drop.phase) % 1;
        dummy.position.set(drop.x, 2.2 - t * 0.85, drop.z);
        dummy.scale.setScalar(0.75 + Math.sin(t * Math.PI) * 0.6);
        dummy.updateMatrix();
        drops.setMatrixAt(index, dummy.matrix);
      });
      drops.instanceMatrix.needsUpdate = true;
    }

    particles.rotation.y += dt * 0.06;
    particleMaterial.opacity = 0.45 + Math.sin(sceneTime * 1.6) * 0.12 + premiumPulse * 0.25;
    premiumPulse = Math.max(0, premiumPulse - dt * 0.35);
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
  // Klik pada baris papan antrian 3D menandai gift sebagai "Layani".
  const raycaster = new THREE.Raycaster();
  const pointer = new THREE.Vector2();
  function handleQueueClick(event) {
    if (typeof onGiftServe !== 'function' || !queueBoard.visible || !giftQueueRows.length) return;
    const rect = canvas.getBoundingClientRect();
    pointer.set(
      ((event.clientX - rect.left) / Math.max(rect.width, 1)) * 2 - 1,
      -((event.clientY - rect.top) / Math.max(rect.height, 1)) * 2 + 1,
    );
    raycaster.setFromCamera(pointer, camera);
    const hit = raycaster.intersectObject(queueFace, false)[0];
    if (!hit?.uv) return;
    const y = (1 - hit.uv.y) * queueArt.canvas.height;
    const index = Math.floor((y - 112) / 90);
    const item = giftQueueRows[index];
    if (item) void onGiftServe(item.id);
  }
  canvas.addEventListener('click', handleQueueClick);

  renderer.setAnimationLoop(render);
  resize();

  // Gambar ulang label setelah font self-hosted tersedia.
  if (document.fonts?.ready) document.fonts.ready.then(redrawLabel);

  return {
    setProduct,
    setScene,
    showChat,
    clearChat,
    setQuote,
    setGift,
    setGiftQueue,
    resize,
    getStats() {
      return {
        quality: qualityName,
        pixelRatio: Number(pixelRatio.toFixed(2)),
        fps: Math.round(measuredFps),
        particles: particleCount,
        drops: dropCount,
      };
    },
    get scene() { return sceneName; },
    dispose() {
      canvas.removeEventListener('click', handleQueueClick);
      renderer.setAnimationLoop(null);
      renderer.dispose();
    },
  };
}
