/**
 * Scent Theater rendering, reused for the bottle editor.
 *
 * Same renderer setup, environment, lighting, floor, wall and podium as
 * apps/lokal_scent_theater/src/world.js. No click/scroll scene switching:
 * the only pointer interaction is freehand rotation of the hero bottle.
 *
 * Scale: 1 scene unit = 10 cm, so 1 cm = 0.1 unit. Bottle dimensions in
 * bottle-shapes.js therefore map directly to real-world centimetres.
 */

import * as THREE from 'three';
import { RGBELoader } from 'three/addons/loaders/RGBELoader.js';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';

const ASSETS = '/assets/polyhaven';
const PODIUM_TOP = 1.065;
const CM = 0.1;
const HERO_LABEL_Z = 0.182;
const RULER_CM = 14;

const clamp = (value, min, max) => Math.min(max, Math.max(min, value));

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

/** Diamond facet bump, identical to the scent theater. */
function makeDiamondTexture() {
  const { texture } = makeTexture(256, 256, (ctx, w, h) => {
    ctx.fillStyle = '#ffffff';
    ctx.fillRect(0, 0, w, h);
    ctx.strokeStyle = 'rgba(110,140,150,0.5)';
    ctx.lineWidth = 3;
    for (let offset = -h; offset < w + h; offset += 26) {
      ctx.beginPath(); ctx.moveTo(offset, 0); ctx.lineTo(offset + h, h); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(offset + h, 0); ctx.lineTo(offset, h); ctx.stroke();
    }
  });
  texture.wrapS = THREE.RepeatWrapping;
  texture.wrapT = THREE.RepeatWrapping;
  texture.repeat.set(2, 3);
  return texture;
}

function squircleGeometry(width, height, depth, radius = 0.08) {
  const r = clamp(radius, 0.02, Math.min(width * 0.38, height * 0.38));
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

/**
 * Lathe profile. shoulder/waist (from bottle-shapes.js) are wired in here so
 * the fine sliders actually change the silhouette instead of being inert.
 */
function latheProfile(shape, height, inset) {
  const w = Math.max(0.12, shape.width - inset * 1.3);
  const h = height;
  const half = h / 2;
  const neck = clamp(shape.neck - inset * 0.4, 0.06, w * 0.9);
  const shoulder = clamp(shape.shoulder ?? 0.72, 0.3, 1.2);
  const waist = clamp(shape.waist ?? 0.82, 0.3, 1.2);
  const v = (r, y) => new THREE.Vector2(Math.max(0.02, r), y);
  const upper = (value) => half * clamp(value * shoulder, -0.98, 0.98);

  switch (shape.silhouette) {
    case 'tapered':
      return [
        v(w * 0.42 * waist, -half), v(w * 0.52 * waist, upper(-0.82)),
        v(w * 0.36 * waist, 0), v(w * 0.25, upper(0.7)), v(neck, half),
      ];
    case 'teardrop':
      return [
        v(w * 0.16, -half), v(w * 0.48 * waist, upper(-0.72)),
        v(w * 0.5 * waist, upper(-0.22)), v(w * 0.32, upper(0.46)), v(neck, half),
      ];
    case 'oval':
      return [
        v(w * 0.18, -half), v(w * 0.44 * waist, upper(-0.72)),
        v(w * 0.5 * waist, 0), v(w * 0.44, upper(0.7)), v(neck, half),
      ];
    case 'sphere': {
      const points = [];
      for (let index = 0; index <= 12; index += 1) {
        const angle = -Math.PI / 2 + (index / 12) * Math.PI;
        points.push(v(w * (0.18 + 0.32 * Math.cos(angle)) * waist, half * Math.sin(angle)));
      }
      points.push(v(neck, half));
      return points;
    }
    case 'crown':
      return [
        v(w * 0.4, -half), v(w * 0.5 * waist, upper(-0.8)),
        v(w * 0.5 * waist, upper(0.32)), v(w * 0.58, upper(0.52)),
        v(w * 0.42, upper(0.78)), v(neck, half),
      ];
    case 'fluted': {
      const points = [];
      const flutes = clamp(Math.round(shape.flutes ?? 10), 2, 24);
      for (let index = 0; index <= 20; index += 1) {
        const t = index / 20;
        const y = -half + t * h * 0.82;
        const rib = 1 + Math.sin(t * Math.PI * flutes) * 0.055 * waist;
        points.push(v(w * 0.46 * rib, y));
      }
      points.push(v(w * 0.34, half * 0.88), v(neck, half));
      return points;
    }
    case 'decanter':
    case 'amphora':
      return [
        v(w * 0.28, -half), v(w * 0.52 * waist, upper(-0.64)),
        v(w * 0.46 * waist, upper(-0.08)), v(w * 0.24, upper(0.46)),
        v(w * 0.2, upper(0.72)), v(w * 0.32, upper(0.88)), v(neck, half),
      ];
    case 'gourd':
      return [
        v(w * 0.2, -half), v(w * 0.46 * waist, upper(-0.68)),
        v(w * 0.5 * waist, upper(-0.38)), v(w * 0.3, upper(-0.04)),
        v(w * 0.48 * waist, upper(0.34)), v(w * 0.32, upper(0.72)), v(neck, half),
      ];
    case 'sculptural':
      return [
        v(w * 0.24, -half), v(w * 0.46 * waist, upper(-0.7)),
        v(w * 0.32 * waist, upper(-0.18)), v(w * 0.5, upper(0.28)),
        v(w * 0.3, upper(0.72)), v(neck, half),
      ];
    case 'cylinder':
      // Flat base, straight wall and a short shoulder into the neck.
      return [
        v(w * 0.46, -half), v(w * 0.5, -half * 0.96),
        v(w * 0.5 * waist, -half * 0.2),
        v(w * 0.5 * waist, upper(0.78)),
        v(w * 0.42, upper(0.88)), v(neck, half),
      ];
    case 'cylindrical':
    default:
      return [
        v(w * 0.42, -half), v(w * 0.5 * waist, upper(-0.88)),
        v(w * 0.5 * waist, upper(0.66)), v(w * 0.44, upper(0.86)), v(neck, half),
      ];
  }
}

function makeBottleGeometry(shape, inset = 0, heightOverride = null) {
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
      return new THREE.CylinderGeometry(
        width * 0.46, width * 0.5, height, clamp(Math.round(shape.facets ?? 6), 3, 24), 1,
      );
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
    default:
      return new THREE.LatheGeometry(latheProfile(shape, height, inset), 48);
  }
}

function makeCapGeometry(shape) {
  const finish = shape.capFinish ?? 'black';
  if (finish === 'silver') return new THREE.CylinderGeometry(0.105, 0.112, 0.42, 24);
  if (finish === 'silverRing') return new THREE.CylinderGeometry(0.11, 0.11, 0.2, 24);
  return new THREE.CylinderGeometry(0.11, 0.12, 0.16, 20);
}

function makeContactShadow() {
  const art = makeTexture(256, 256, (ctx, w, h) => {
    const glow = ctx.createRadialGradient(w / 2, h / 2, 10, w / 2, h / 2, w / 2);
    glow.addColorStop(0, 'rgba(0,0,0,0.62)');
    glow.addColorStop(1, 'rgba(0,0,0,0)');
    ctx.fillStyle = glow;
    ctx.fillRect(0, 0, w, h);
  });
  const mesh = new THREE.Mesh(
    new THREE.PlaneGeometry(0.92, 0.92),
    new THREE.MeshBasicMaterial({ map: art.texture, transparent: true, depthWrite: false }),
  );
  mesh.rotation.x = -Math.PI / 2;
  mesh.position.y = PODIUM_TOP + 0.002;
  return mesh;
}

/** Vertical + horizontal centimetre ruler, aligned to the podium surface. */
function makeRuler() {
  const group = new THREE.Group();

  const vertical = makeTexture(256, RULER_CM * 100, (ctx, w, h) => {
    ctx.fillStyle = '#f4efe2';
    ctx.fillRect(0, 0, w, h);
    ctx.fillStyle = '#d8cbb0';
    ctx.fillRect(w - 12, 0, 12, h);
    ctx.fillStyle = '#223038';
    ctx.font = '700 26px Arial, sans-serif';
    ctx.textAlign = 'center';
    ctx.fillText('cm', w / 2, 34);
    for (let mm = 0; mm <= RULER_CM * 10; mm += 1) {
      const y = h - mm * 10;
      const major = mm % 10 === 0;
      const medium = mm % 5 === 0;
      ctx.strokeStyle = major ? '#16242b' : medium ? '#4b5c63' : '#8a9498';
      ctx.lineWidth = major ? 4 : medium ? 2.5 : 1.5;
      ctx.beginPath();
      ctx.moveTo(w - (major ? 84 : medium ? 58 : 40), y);
      ctx.lineTo(w - 12, y);
      ctx.stroke();
      if (major) {
        ctx.fillStyle = '#16242b';
        ctx.font = '700 24px Arial, sans-serif';
        ctx.textAlign = 'right';
        ctx.fillText(String(mm / 10), w - 92, y + 8);
      }
    }
  });
  const verticalMesh = new THREE.Mesh(
    new THREE.PlaneGeometry(0.17, RULER_CM * CM),
    new THREE.MeshBasicMaterial({ map: vertical.texture, transparent: true, side: THREE.DoubleSide }),
  );
  verticalMesh.position.set(-0.78, PODIUM_TOP + (RULER_CM * CM) / 2, 0.52);
  verticalMesh.rotation.y = 0.18;
  group.add(verticalMesh);

  const horizontal = makeTexture(RULER_CM * 100, 256, (ctx, w, h) => {
    ctx.fillStyle = '#e8e0cf';
    ctx.fillRect(0, 0, w, h);
    ctx.fillStyle = '#c8b99b';
    ctx.fillRect(0, h - 12, w, 12);
    for (let mm = 0; mm <= RULER_CM * 10; mm += 1) {
      const x = mm * 10;
      const major = mm % 10 === 0;
      const medium = mm % 5 === 0;
      ctx.strokeStyle = major ? '#16242b' : medium ? '#4b5c63' : '#8a9498';
      ctx.lineWidth = major ? 4 : medium ? 2.5 : 1.5;
      ctx.beginPath();
      ctx.moveTo(x, h - (major ? 84 : medium ? 58 : 40));
      ctx.lineTo(x, h - 12);
      ctx.stroke();
      if (major) {
        ctx.fillStyle = '#16242b';
        ctx.font = '700 24px Arial, sans-serif';
        ctx.textAlign = 'center';
        ctx.fillText(String(mm / 10), x, h - 94);
      }
    }
  });
  const horizontalMesh = new THREE.Mesh(
    new THREE.PlaneGeometry(RULER_CM * CM, 0.17),
    new THREE.MeshBasicMaterial({ map: horizontal.texture, transparent: true, side: THREE.DoubleSide }),
  );
  horizontalMesh.rotation.x = -Math.PI / 2;
  horizontalMesh.position.set(-RULER_CM * CM / 2, PODIUM_TOP + 0.006, 0.76);
  group.add(horizontalMesh);

  const base = new THREE.Mesh(
    new THREE.BoxGeometry(0.19, 0.02, RULER_CM * CM + 0.1),
    new THREE.MeshStandardMaterial({ color: 0x1a252a, roughness: 0.7, metalness: 0.2 }),
  );
  base.position.set(-0.78, PODIUM_TOP + 0.004, 0.52);
  group.add(base);
  return group;
}

function makeLabelTexture(shape) {
  return makeTexture(512, 288, (ctx, w, h) => {
    const gradient = ctx.createLinearGradient(0, 0, w, h);
    gradient.addColorStop(0, '#fbf7ec');
    gradient.addColorStop(1, '#ddd2b9');
    ctx.fillStyle = gradient;
    ctx.fillRect(0, 0, w, h);
    ctx.strokeStyle = '#9d7c42';
    ctx.lineWidth = 12;
    ctx.strokeRect(16, 16, w - 32, h - 32);
    ctx.textAlign = 'center';
    ctx.fillStyle = '#5f4a27';
    ctx.font = '800 40px Arial, sans-serif';
    ctx.fillText('ATELIER AROMA', w / 2, 66);
    ctx.fillStyle = '#142026';
    ctx.font = '800 34px Arial, sans-serif';
    const name = String(shape.name ?? 'Bottle').slice(0, 30);
    ctx.fillText(name.toUpperCase(), w / 2, 150, w - 60);
    ctx.fillStyle = '#8a7046';
    ctx.font = '700 24px Arial, sans-serif';
    ctx.fillText(`#${shape.number} · ${shape.baseId}`, w / 2, 204);
    ctx.font = '600 18px Arial, sans-serif';
    ctx.fillText(`${shape.finish} · ${shape.capFinish}`, w / 2, 244);
    ctx.font = '600 16px Arial, sans-serif';
    ctx.fillText(String(shape.aroma ?? '').toUpperCase(), w / 2, 270, w - 60);
  });
}

export function createStage(canvas) {
  const renderer = new THREE.WebGLRenderer({
    canvas, antialias: true, alpha: false, powerPreference: 'high-performance',
    preserveDrawingBuffer: true,
  });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.8));
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.05;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  renderer.localClippingEnabled = true;
  renderer.setClearColor(0x070c10, 1);

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x070c10);
  scene.fog = new THREE.FogExp2(0x070c10, 0.03);

  const camera = new THREE.PerspectiveCamera(38, 1, 0.1, 80);
  camera.position.set(0.16, 2.04, 3.45);
  camera.lookAt(0, 1.76, 0);

  // Same studio lighting as the scent theater.
  scene.add(new THREE.AmbientLight(0x7d97a3, 0.35));
  scene.add(new THREE.HemisphereLight(0xc7e0e8, 0x1d140d, 0.6));
  const key = new THREE.SpotLight(0xffd6a3, 110, 16, 0.58, 0.85, 2);
  key.position.set(2.6, 5.2, 3.4);
  key.target.position.set(0, 1.3, 0);
  key.castShadow = true;
  key.shadow.mapSize.set(1024, 1024);
  key.shadow.bias = -0.0003;
  scene.add(key, key.target);
  const fill = new THREE.PointLight(0x4fa8c6, 26, 12, 2);
  fill.position.set(-3.2, 2.4, 2.2);
  scene.add(fill);
  const rim = new THREE.SpotLight(0xffad5e, 65, 14, 0.7, 0.9, 2);
  rim.position.set(0.4, 3.4, -3.2);
  rim.target.position.set(0, 1.4, 0);
  scene.add(rim, rim.target);

  // Same concrete floor, dark wall and brass slats.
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
    new THREE.MeshStandardMaterial({
      map: floorMap, roughnessMap: floorRough, normalMap: floorNormal,
      roughness: 0.95, color: 0x6d7477,
    }),
  );
  floor.rotation.x = -Math.PI / 2;
  floor.receiveShadow = true;
  scene.add(floor);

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

  // Same plinth + podium + brass ring.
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
  const ring = new THREE.Mesh(
    new THREE.TorusGeometry(1.02, 0.014, 8, 96),
    new THREE.MeshBasicMaterial({ color: 0xd9a85f }),
  );
  ring.rotation.x = Math.PI / 2;
  ring.position.y = PODIUM_TOP;
  scene.add(ring);
  scene.add(makeContactShadow());

  const ruler = makeRuler();
  scene.add(ruler);
  const grid = new THREE.GridHelper(3.6, 36, 0x3a5b64, 0x20333a);
  grid.position.y = PODIUM_TOP + 0.008;
  grid.visible = false;
  scene.add(grid);

  // HDRI from the scent theater, loaded after first frame like the original.
  const requestIdle = (task) => {
    if (typeof requestIdleCallback === 'function') requestIdleCallback(task, { timeout: 2500 });
    else setTimeout(task, 600);
  };
  requestIdle(() => {
    new RGBELoader().load(`${ASSETS}/hdri/studio_small_09_1k.hdr`, (hdr) => {
      const pmrem = new THREE.PMREMGenerator(renderer);
      scene.environment = pmrem.fromEquirectangular(hdr).texture;
      hdr.dispose();
      pmrem.dispose();
    }, undefined, () => {});
  });

  // Hero bottle group.
  const hero = new THREE.Group();
  scene.add(hero);

  const glassMaterial = new THREE.MeshPhysicalMaterial({
    color: 0x9fd7e2, transmission: 0.94, roughness: 0.06, thickness: 0.45,
    ior: 1.46, metalness: 0.02, clearcoat: 1, clearcoatRoughness: 0.06,
    envMapIntensity: 1.4, transparent: true,
  });
  const matteMaterial = new THREE.MeshPhysicalMaterial({
    color: 0xdfe7e6, transmission: 0.32, roughness: 0.72, thickness: 0.38,
    ior: 1.45, metalness: 0.02, clearcoat: 0.15, clearcoatRoughness: 0.6,
    envMapIntensity: 0.9, transparent: true, opacity: 0.96,
  });
  const diamondTexture = makeDiamondTexture();

  const liquidClip = new THREE.Plane(new THREE.Vector3(0, -1, 0), 0);
  const liquidMaterial = new THREE.MeshPhysicalMaterial({
    color: 0x14566a, transmission: 0.35, roughness: 0.14, metalness: 0.05,
    transparent: true, opacity: 0.92, envMapIntensity: 1.1,
    clippingPlanes: [liquidClip], side: THREE.DoubleSide,
  });

  const capMaterial = new THREE.MeshStandardMaterial({ color: 0x1b2226, metalness: 0.9, roughness: 0.22 });
  const silverCapMaterial = new THREE.MeshStandardMaterial({ color: 0xc7d0d2, metalness: 0.95, roughness: 0.24 });
  const corkMaterial = new THREE.MeshStandardMaterial({ color: 0xb8905d, roughness: 0.85, metalness: 0.05 });

  let body = new THREE.Mesh(new THREE.BoxGeometry(0.4, 0.6, 0.24), glassMaterial);
  body.castShadow = true;
  hero.add(body);
  const foot = new THREE.Mesh(
    new THREE.CylinderGeometry(0.3, 0.315, 0.062, 32),
    new THREE.MeshStandardMaterial({ color: 0x233137, metalness: 0.78, roughness: 0.3 }),
  );
  foot.castShadow = true;
  hero.add(foot);
  const footRimMaterial = brass.clone();
  const footRim = new THREE.Mesh(new THREE.TorusGeometry(0.307, 0.008, 8, 40), footRimMaterial);
  footRim.rotation.x = Math.PI / 2;
  hero.add(footRim);

  let liquid = new THREE.Mesh(new THREE.BoxGeometry(0.3, 0.5, 0.2), liquidMaterial);
  hero.add(liquid);
  const liquidSurface = new THREE.Mesh(
    new THREE.CylinderGeometry(0.25, 0.25, 0.012, 40),
    new THREE.MeshStandardMaterial({
      color: 0x2f93a5, roughness: 0.08, metalness: 0.12,
      emissive: new THREE.Color(0x14566a), emissiveIntensity: 0.18,
      transparent: true, opacity: 0.95, side: THREE.DoubleSide,
    }),
  );
  hero.add(liquidSurface);

  const capGroup = new THREE.Group();
  hero.add(capGroup);
  let capMoving = new THREE.Group();
  let capBaseY = 0.8;
  let capStyle = 'spinLift';

  let label = new THREE.Mesh(
    new THREE.PlaneGeometry(0.3, 0.17),
    new THREE.MeshStandardMaterial({ map: makeLabelTexture({ name: 'Bottle', number: 1, baseId: 'diamond', finish: 'clear', capFinish: 'black' }).texture, roughness: 0.7, transparent: true }),
  );
  hero.add(label);

  const signatures = { geometry: '', cap: '', label: '' };
  let current = null;

  function rebuildCap(shape) {
    capGroup.traverse((child) => {
      if (child.isMesh && child.geometry) child.geometry.dispose();
    });
    capGroup.clear();
    const finish = shape.capFinish ?? 'black';
    const neckY = shape.height / 2 + 0.11;
    capBaseY = neckY + (finish === 'silver' ? 0.3 : 0.18);
    const neckMat = shape.finish === 'matte' ? matteMaterial : glassMaterial;
    const neck = new THREE.Mesh(new THREE.CylinderGeometry(0.085, 0.11, 0.18, 24), neckMat);
    neck.position.y = neckY;
    capGroup.add(neck);
    const collar = new THREE.Mesh(new THREE.CylinderGeometry(0.122, 0.122, 0.05, 24), brass);
    collar.position.y = neckY + 0.095;
    capGroup.add(collar);

    capMoving = new THREE.Group();
    capMoving.position.y = capBaseY;
    const material = finish === 'black' ? capMaterial : finish === 'silverRing' ? silverCapMaterial : silverCapMaterial;
    const capBody = new THREE.Mesh(makeCapGeometry(shape), material);
    capBody.castShadow = true;
    capMoving.add(capBody);
    if (finish === 'silver') {
      for (let index = 0; index < 12; index += 1) {
        const angle = (index / 12) * Math.PI * 2;
        const rib = new THREE.Mesh(new THREE.BoxGeometry(0.006, 0.36, 0.006), silverCapMaterial);
        rib.position.set(Math.cos(angle) * 0.108, 0, Math.sin(angle) * 0.108);
        rib.rotation.y = -angle;
        capMoving.add(rib);
      }
    } else if (finish === 'silverRing') {
      const metalRing = new THREE.Mesh(new THREE.TorusGeometry(0.112, 0.012, 8, 28), brass);
      metalRing.rotation.x = Math.PI / 2;
      metalRing.position.y = -0.11;
      capMoving.add(metalRing);
    }
    const type = shape.capType ?? 'screw';
    capStyle = {
      screw: 'spinLift', crown: 'lift', cork: 'pop', pump: 'press',
      dropper: 'liftBulb', magnetic: 'slide', ball: 'roll', flip: 'flip',
    }[type] ?? 'lift';
    if (type === 'cork') capBody.material = corkMaterial;
    if (type === 'dropper') {
      const bulb = new THREE.Mesh(new THREE.SphereGeometry(0.07, 20, 16), corkMaterial);
      bulb.position.y = 0.19;
      capMoving.add(bulb);
    }
    if (type === 'ball') {
      const ball = new THREE.Mesh(new THREE.SphereGeometry(0.1, 24, 18), silverCapMaterial);
      ball.position.y = 0.08;
      capMoving.add(ball);
    }
    if (type === 'pump') {
      const nozzle = new THREE.Mesh(new THREE.CylinderGeometry(0.02, 0.02, 0.14, 12), silverCapMaterial);
      nozzle.position.set(0.055, 0.16, 0);
      capMoving.add(nozzle);
    }
    if (type === 'flip') {
      const hinge = new THREE.Mesh(new THREE.BoxGeometry(0.22, 0.03, 0.05), brass);
      hinge.position.y = 0.09;
      capMoving.add(hinge);
    }
    capGroup.add(capMoving);
  }

  function apply(shape, opts) {
    current = { shape: { ...shape }, opts: { ...opts } };
    const geoKey = [
      shape.silhouette, shape.width, shape.height, shape.depth, shape.radius,
      shape.neck, shape.shoulder, shape.waist, shape.facets, shape.flutes,
    ].join('|');

    if (signatures.geometry !== geoKey) {
      signatures.geometry = geoKey;
      body.geometry.dispose();
      body.geometry = makeBottleGeometry(shape);
      liquid.geometry.dispose();
      liquid.geometry = makeBottleGeometry(shape, 0.08, Math.max(0.2, shape.height - 0.08));
    }

    const matte = shape.finish === 'matte' || shape.finishVariant === 'transparentMatte' || shape.finishVariant === 'coloredMatte';
    const activeMaterial = matte ? matteMaterial : glassMaterial;
    body.material = activeMaterial;
    activeMaterial.color.set(shape.color ?? '#9fd7e2');
    activeMaterial.roughness = opts.roughness ?? activeMaterial.roughness;
    activeMaterial.transmission = opts.transmission ?? activeMaterial.transmission;
    activeMaterial.thickness = opts.thickness ?? activeMaterial.thickness;
    activeMaterial.clearcoat = opts.clearcoat ?? activeMaterial.clearcoat;
    activeMaterial.opacity = opts.opacity ?? activeMaterial.opacity;
    activeMaterial.envMapIntensity = opts.envMapIntensity ?? activeMaterial.envMapIntensity;
    activeMaterial.bumpMap = shape.silhouette === 'diamond' || opts.diamondBump ? diamondTexture : null;
    activeMaterial.bumpScale = activeMaterial.bumpMap ? 0.022 : 0;
    activeMaterial.wireframe = !!opts.wireframe;
    activeMaterial.needsUpdate = true;
    glassMaterial.needsUpdate = true;
    matteMaterial.needsUpdate = true;

    liquidMaterial.color.set(shape.liquid ?? '#14566a');
    liquidMaterial.roughness = clamp((opts.roughness ?? 0.14) * 0.7, 0.02, 1);
    liquidMaterial.opacity = opts.opacity ?? 0.92;
    liquidMaterial.wireframe = !!opts.wireframe;
    liquidMaterial.needsUpdate = true;
    const fill = clamp(opts.fillLevel ?? 0.35, 0, 1);
    const bottom = -shape.height / 2 + 0.05;
    const top = shape.height / 2 - 0.05;
    const surfaceY = bottom + (top - bottom) * fill;
    liquidClip.constant = surfaceY;
    liquid.position.y = 0;
    liquidSurface.visible = !!opts.showLiquid && fill > 0.02;
    liquidSurface.position.y = surfaceY;
    liquidSurface.scale.set(
      Math.min(1, shape.width / 0.62), 1, Math.min(1, shape.depth / 0.34),
    );
    liquidSurface.material.color.set(new THREE.Color(shape.liquid ?? '#14566a').lerp(new THREE.Color(0xffffff), 0.3));
    liquidSurface.material.emissive.set(shape.liquid ?? '#14566a');
    liquid.visible = !!opts.showLiquid;

    const capKey = `${shape.capFinish}|${shape.capType}|${shape.finish}|${shape.height}`;
    if (signatures.cap !== capKey) {
      signatures.cap = capKey;
      rebuildCap(shape);
    }
    capGroup.visible = !!opts.showCap;
    body.visible = true;

    const labelKey = `${shape.name}|${shape.number}|${shape.baseId}|${shape.finish}|${shape.capFinish}|${shape.aroma}`;
    if (signatures.label !== labelKey) {
      signatures.label = labelKey;
      label.material.map.dispose();
      label.material.map = makeLabelTexture(shape).texture;
      label.material.needsUpdate = true;
    }
    label.visible = !!opts.showLabel;
    label.position.set(0, -shape.height * 0.04, shape.labelZ ?? HERO_LABEL_Z);
    label.scale.set(
      clamp(shape.width / 0.48, 0.4, 1.6),
      clamp(shape.height / 0.6, 0.4, 1.6),
      1,
    );

    foot.visible = !!opts.showFoot;
    footRim.visible = !!opts.showFoot;
    footRimMaterial.color.set(shape.accent ?? '#d9a85f');
    foot.scale.set(clamp(shape.width / 0.62, 0.4, 1.8), 1, clamp(shape.depth / 0.34, 0.4, 1.8));
    footRim.scale.set(clamp(shape.width / 0.62, 0.4, 1.8), clamp(shape.depth / 0.34, 0.4, 1.8), 1);
    foot.position.y = -shape.height / 2 - 0.01;
    footRim.position.y = -shape.height / 2 - 0.045;

    ruler.visible = !!opts.showRuler;
    grid.visible = !!opts.showGrid;

    applyRotation(shape, opts);
  }

  function applyRotation(shape, opts) {
    const rx = THREE.MathUtils.degToRad(opts.rotX ?? 0);
    const ry = THREE.MathUtils.degToRad(opts.rotY ?? 0);
    const rz = THREE.MathUtils.degToRad(opts.rotZ ?? 0);
    hero.rotation.set(rx, ry, rz);
    const halfH = shape.height / 2;
    const halfW = Math.max(shape.width, shape.depth) / 2;
    const verticalHalf =
      Math.abs(Math.cos(rz) * Math.cos(rx)) * halfH +
      Math.abs(Math.sin(rz)) * halfW +
      Math.abs(Math.sin(rx) * Math.sin(rz)) * halfW;
    hero.position.y = PODIUM_TOP + verticalHalf + 0.02;
  }

  function rotateBy(dx, dy) {
    if (!current) return null;
    current.opts.rotY = ((current.opts.rotY ?? 0) + dx * 0.6) % 360;
    current.opts.rotX = clamp((current.opts.rotX ?? 0) + dy * 0.6, -180, 180);
    applyRotation(current.shape, current.opts);
    return { rotX: current.opts.rotX, rotY: current.opts.rotY };
  }

  function resize() {
    const width = canvas.clientWidth || 1;
    const height = canvas.clientHeight || 1;
    renderer.setSize(width, height, false);
    camera.aspect = width / height;
    camera.updateProjectionMatrix();
  }

  const clock = new THREE.Clock();
  function frame() {
    const dt = Math.min(clock.getDelta(), 0.1);
    if (current) {
      const opts = current.opts;
      const open = clamp(opts.capOpen ?? 0, 0, 1);
      capMoving.position.set(0, capBaseY, 0);
      capMoving.rotation.set(0, 0, 0);
      capMoving.scale.setScalar(1);
      switch (capStyle) {
        case 'spinLift':
          capMoving.rotation.y = open * Math.PI * 2.4;
          capMoving.position.y += open * 0.44;
          break;
        case 'pop':
          capMoving.position.y += Math.sin(open * Math.PI * 0.5) * 0.58;
          break;
        case 'press':
          capMoving.position.y -= Math.sin(open * Math.PI * 4) * 0.07 * (1 - open);
          capMoving.position.y += open * 0.12;
          break;
        case 'liftBulb':
          capMoving.position.y += open * 0.5;
          capMoving.scale.setScalar(1 + open * 0.12);
          break;
        case 'slide':
          capMoving.position.x += open * 0.42;
          capMoving.position.y += open * 0.08;
          break;
        case 'roll':
          capMoving.rotation.z += open * Math.PI * 2.2;
          capMoving.position.x += Math.sin(open * Math.PI * 2) * 0.1;
          capMoving.position.y += open * 0.36;
          break;
        case 'flip':
          capMoving.rotation.z = -open * 1.9;
          capMoving.position.x += open * 0.06;
          break;
        default:
          capMoving.position.y += open * 0.5;
          break;
      }
      if (opts.autoRotate) {
        current.opts.rotY = ((current.opts.rotY ?? 0) + dt * 12) % 360;
        applyRotation(current.shape, current.opts);
      }
    }
    renderer.render(scene, camera);
    requestAnimationFrame(frame);
  }

  new ResizeObserver(resize).observe(canvas);
  resize();
  requestAnimationFrame(frame);

  return {
    apply,
    rotateBy,
    resize,
    getState: () => current,
  };
}
