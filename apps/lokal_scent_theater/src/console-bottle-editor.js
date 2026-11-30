import * as THREE from 'three';
import { REAL_BOTTLE_BASES, DYE_PRESETS, BOTTLE_FINISHES, CAP_FINISHES } from './bottle-shapes.js';

const DYE_HEX = {
  bening: 0xe8f4f8, amber: 0xd97706, rose: 0xfb7185, emerald: 0x34d399,
  azure: 0x60a5fa, violet: 0xa78bfa, gold: 0xfbbf24, kopi: 0x92400e,
  smoky: 0x94a3b8, pearl: 0xf5e7c6,
};

function $(id) { return document.getElementById(id); }
function rupiah(n) { return 'Rp' + Number(n || 0).toLocaleString('id-ID'); }
function qrImgUrl(data, size = 220) {
  return `https://api.qrserver.com/v1/create-qr-code/?size=${size}x${size}&margin=10&data=${encodeURIComponent(data)}`;
}

function makeBottleGeometry(base) {
  const w = base.width, h = base.height, d = base.depth;
  if (base.silhouette === 'diamond') {
    const g = new THREE.CylinderGeometry(w * 0.42, w * 0.42, h, 8, 1);
    g.scale(1, 1, d / w); return g;
  }
  if (base.silhouette === 'squircle' || base.silhouette === 'bevelRect' || base.silhouette === 'frameSquare') {
    const r = base.silhouette === 'bevelRect' ? 0.02 : 0.08;
    const shape = new THREE.Shape();
    const hw = w / 2, hh = h / 2, rr = Math.min(r, hw, hh);
    shape.moveTo(-hw + rr, -hh); shape.lineTo(hw - rr, -hh); shape.quadraticCurveTo(hw, -hh, hw, -hh + rr);
    shape.lineTo(hw, hh - rr); shape.quadraticCurveTo(hw, hh, hw - rr, hh);
    shape.lineTo(-hw + rr, hh); shape.quadraticCurveTo(-hw, hh, -hw, hh - rr);
    shape.lineTo(-hw, -hh + rr); shape.quadraticCurveTo(-hw, -hh, -hw + rr, -hh);
    const g = new THREE.ExtrudeGeometry(shape, { depth: d, bevelEnabled: true, bevelThickness: 0.015, bevelSize: 0.015, bevelSegments: 2 });
    g.center(); return g;
  }
  if (base.silhouette === 'frameTall') {
    return new THREE.BoxGeometry(w * 0.88, h * 1.08, d * 0.92);
  }
  if (base.silhouette === 'facetedTall') {
    const g = new THREE.CylinderGeometry(w * 0.48, w * 0.52, h, 8, 1);
    g.scale(1, 1, Math.max(0.5, d / w)); return g;
  }
  return new THREE.CylinderGeometry(w * 0.45, w * 0.48, h, 32, 1);
}

function makeCapMaterial(capFinish) {
  if (capFinish === 'silver' || capFinish === 'silverRing') return new THREE.MeshStandardMaterial({ color: 0xc7d0d2, metalness: 0.95, roughness: 0.24 });
  if (capFinish === 'blackRim') return new THREE.MeshStandardMaterial({ color: 0x161a1d, metalness: 0.65, roughness: 0.42 });
  return new THREE.MeshStandardMaterial({ color: 0x1b2226, metalness: 0.85, roughness: 0.28 });
}

export function initBottleEditor({ bus, brand, channel, apiBase }) {
  const canvas = $('be-canvas');
  if (!canvas) return;
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  renderer.setSize(canvas.clientWidth || 420, canvas.clientHeight || 520, false);
  renderer.outputColorSpace = THREE.SRGBColorSpace;

  const scene = new THREE.Scene();
  scene.fog = new THREE.Fog(0x0b1418, 2.5, 6);
  const camera = new THREE.PerspectiveCamera(35, (canvas.clientWidth || 420) / (canvas.clientHeight || 520), 0.1, 20);
  camera.position.set(0, 0.9, 2.6); camera.lookAt(0, 0.55, 0);
  scene.add(new THREE.HemisphereLight(0xfff1d6, 0x223344, 1.1));
  const key = new THREE.DirectionalLight(0xfff2d8, 2.2); key.position.set(2, 3, 2); scene.add(key);
  const rim = new THREE.DirectionalLight(0x88ccee, 1.0); rim.position.set(-2, 2, -2); scene.add(rim);

  const floor = new THREE.Mesh(new THREE.CircleGeometry(1.3, 48), new THREE.MeshStandardMaterial({ color: 0x0f1a1f, roughness: 0.95 }));
  floor.rotation.x = -Math.PI / 2; scene.add(floor);

  const group = new THREE.Group(); scene.add(group);
  let bottleMesh, liquidMesh, capMesh, neckMesh;

  function currentBase() {
    const id = $('be-base').value;
    return REAL_BOTTLE_BASES.find((b) => b.id === id) || REAL_BOTTLE_BASES[0];
  }
  function readForm() {
    const base = currentBase();
    return {
      base, baseId: base.id, baseName: base.name, silhouette: base.silhouette,
      finish: $('be-finish').value, capFinish: $('be-cap').value, dye: $('be-dye').value,
      fill: Math.max(0, Math.min(100, Number($('be-fill').value) || 0)),
      perfumeName: $('be-perfume-name').value.trim() || 'Parfum Baru',
      perfumeDesc: $('be-perfume-desc').value.trim(),
      top: $('be-note-top').value.trim(), heart: $('be-note-heart').value.trim(), baseNote: $('be-note-base').value.trim(),
      volumeMl: Math.max(1, Number($('be-volume').value) || 30),
      widthCm: Math.max(0.1, Number($('be-width').value) || 4),
      heightCm: Math.max(0.1, Number($('be-height').value) || 8),
      depthCm: Math.max(0.1, Number($('be-depth').value) || 3),
      price: Math.max(0, Number($('be-price').value) || 0),
      sku: $('be-sku').value.trim(),
    };
  }

  function rebuild() {
    const f = readForm();
    [bottleMesh, liquidMesh, capMesh, neckMesh].forEach((m) => { if (m) { group.remove(m); m.geometry?.dispose(); m.material?.dispose?.(); } });
    const g = makeBottleGeometry(f.base);
    const glass = new THREE.MeshPhysicalMaterial({
      color: f.finish === 'matte' ? 0xdde5ea : 0xffffff,
      metalness: 0, roughness: f.finish === 'matte' ? 0.45 : 0.04,
      transmission: f.finish === 'matte' ? 0.2 : 0.92, thickness: 0.5,
      transparent: true, opacity: f.finish === 'matte' ? 0.95 : 1,
    });
    bottleMesh = new THREE.Mesh(g, glass);
    bottleMesh.position.y = f.base.height / 2 + 0.08;
    group.add(bottleMesh);

    const fillH = f.base.height * (f.fill / 100) * 0.92;
    if (fillH > 0.01) {
      const lg = new THREE.CylinderGeometry(f.base.width * 0.38, f.base.width * 0.40, fillH, 24);
      liquidMesh = new THREE.Mesh(lg, new THREE.MeshPhysicalMaterial({ color: DYE_HEX[f.dye] || 0xd97706, roughness: 0.12, transmission: 0.25, transparent: true, opacity: 0.88 }));
      liquidMesh.position.y = 0.08 + fillH / 2 + 0.02;
      group.add(liquidMesh);
    }
    const neckY = 0.08 + f.base.height + 0.02;
    neckMesh = new THREE.Mesh(new THREE.CylinderGeometry(f.base.width * 0.16, f.base.width * 0.20, 0.1, 24), glass);
    neckMesh.position.y = neckY + 0.05; group.add(neckMesh);
    const capH = f.capFinish === 'silver' ? 0.22 : f.capFinish === 'blackRim' ? 0.18 : 0.14;
    capMesh = new THREE.Mesh(new THREE.CylinderGeometry(f.base.width * 0.22, f.base.width * 0.23, capH, 24), makeCapMaterial(f.capFinish));
    capMesh.position.y = neckY + 0.1 + capH / 2; group.add(capMesh);

    $('be-meta-model').textContent = `${f.baseName} · ${f.finish === 'matte' ? 'Matte' : 'Bening'} · ${f.capFinish}`;
    $('be-meta-size').textContent = `${f.volumeMl} ml · ${f.widthCm}×${f.heightCm}×${f.depthCm} cm`;
  }

  const baseSel = $('be-base');
  REAL_BOTTLE_BASES.forEach((b) => { const o = document.createElement('option'); o.value = b.id; o.textContent = b.name; baseSel.append(o); });
  baseSel.addEventListener('change', () => { const b = currentBase(); $('be-finish').value = b.finish; $('be-cap').value = b.capFinish; if (b.dye) $('be-dye').value = b.dye; rebuild(); });
  ['be-finish','be-cap','be-dye','be-fill','be-volume','be-width','be-height','be-depth'].forEach((id) => $(id)?.addEventListener('input', rebuild));
  $('be-finish').value = currentBase().finish; $('be-cap').value = currentBase().capFinish;
  rebuild();

  let raf;
  const clock = new THREE.Clock();
  function animate() { raf = requestAnimationFrame(animate); group.rotation.y += clock.getDelta() * 0.45; renderer.render(scene, camera); }
  animate();
  new ResizeObserver(() => { const w = canvas.clientWidth || 420, h = canvas.clientHeight || 520; renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix(); }).observe(canvas);

  function productPayload() {
    const f = readForm();
    const code = f.sku || `LKL-${f.baseId.toUpperCase()}-${f.volumeMl}ML-${Date.now().toString(36).toUpperCase()}`;
    const notes = [f.top, f.heart, f.baseNote].filter(Boolean);
    const desc = [
      f.perfumeDesc,
      `Botol: ${f.baseName} (${f.finish}, tutup ${f.capFinish}, pewarna ${f.dye})`,
      `Ukuran: ${f.volumeMl} ml · ${f.widthCm}×${f.heightCm}×${f.depthCm} cm`,
      notes.length ? `Notes: Top ${f.top || '-'}; Heart ${f.heart || '-'}; Base ${f.baseNote || '-'}` : '',
    ].filter(Boolean).join('\n');
    return { ...f, code, notes, description: desc };
  }

  function renderCard(p, { qrUrl = '', qrStatus = 'Belum dibuat', link = '' } = {}) {
    $('be-product-card').hidden = false;
    $('be-card-brand').textContent = brand.wordmark || 'LOKAL';
    $('be-card-name').textContent = p.perfumeName;
    $('be-card-desc').textContent = p.perfumeDesc || '—';
    $('be-card-bottle').textContent = `${p.baseName} · ${p.finish} · ${p.capFinish} · ${p.dye}`;
    $('be-card-size').textContent = `${p.volumeMl} ml · ${p.widthCm}×${p.heightCm}×${p.depthCm} cm`;
    $('be-card-notes').textContent = p.notes.length ? `Top ${p.top || '-'} · Heart ${p.heart || '-'} · Base ${p.baseNote || '-'}` : '—';
    $('be-card-price').textContent = rupiah(p.price);
    $('be-card-qr-status').textContent = qrStatus;
    const linkEl = $('be-card-link');
    linkEl.href = link || '#'; linkEl.textContent = link || p.code;
    const img = $('be-card-qr');
    if (qrUrl) { img.src = qrUrl; img.hidden = false; } else { img.removeAttribute('src'); img.hidden = true; }
    $('be-card-code').textContent = p.code;
  }

  async function createQuote() {
    const p = productPayload();
    $('be-status').textContent = 'Membuat quote...';
    try {
      const body = {
        channel, brand: brand.id, source: 'console-bottle-editor',
        name: p.perfumeName, variant: `${p.volumeMl} ml`, family: p.baseName,
        notes: { top: p.top ? [p.top] : [], heart: p.heart ? [p.heart] : [], base: p.baseNote ? [p.baseNote] : [] },
        price: p.price, cta: p.code, description: p.description,
        bottle: { baseId: p.baseId, finish: p.finish, capFinish: p.capFinish, dye: p.dye, volumeMl: p.volumeMl, widthCm: p.widthCm, heightCm: p.heightCm, depthCm: p.depthCm },
      };
      const res = await fetch(`${apiBase}/quote`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(data.error || `HTTP ${res.status}`);
      const quote = data.quote || data;
      const url = quote.url ? new URL(quote.url, location.origin).toString() : '';
      const qrUrl = url ? qrImgUrl(url) : '';
      renderCard(p, { qrUrl, qrStatus: url ? 'QR quote siap — tampil di LIVE' : 'Quote dibuat', link: url || p.code });
      sendProductToLive(p, { url, qrUrl, orderUrl: url });
      $('be-status').textContent = url ? `Quote dibuat & dikirim ke LIVE: ${url}` : 'Quote dibuat.';
    } catch (err) {
      $('be-status').textContent = `Gagal membuat quote: ${err.message}`;
    }
  }

  async function createNamlahQr() {
    const p = productPayload();
    $('be-status').textContent = 'Membuat QR Namlah...';
    try {
      const body = {
        name: `${p.perfumeName} · ${p.volumeMl}ml`,
        kind: 'custom',
        status: 'active',
        title: p.perfumeName,
        body: `${p.description}\nHarga: ${rupiah(p.price)}`,
        ctaLabel: 'Lihat produk',
        ctaUrl: location.origin,
      };
      const res = await fetch(`${apiBase}/namlah-qr`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(data.error || data.message || `HTTP ${res.status}`);
      const item = data.item || data;
      const url = item.url || (item.code ? `https://namlah.lokal.or.id/q/${item.code}` : '');
      const qrUrl = url ? qrImgUrl(url) : '';
      renderCard(p, { qrUrl, qrStatus: 'QR Namlah aktif — tampil di LIVE', link: url });
      sendProductToLive(p, { url, qrUrl, orderUrl: url });
      $('be-status').textContent = url ? `QR Namlah dibuat & dikirim ke LIVE: ${url}` : 'QR Namlah dibuat.';
    } catch (err) {
      $('be-status').textContent = `QR Namlah gagal: ${err.message}. Quote lokal tetap bisa dipakai.`;
    }
  }

  function sendProductToLive(p, extra = {}) {
    const payload = {
      product: {
        name: p.perfumeName, price: p.price, description: p.description, cta: p.code,
        variant: `${p.volumeMl} ml`, family: p.baseName,
        notes: { top: p.top ? [p.top] : [], heart: p.heart ? [p.heart] : [], base: p.baseNote ? [p.baseNote] : [] },
        bottle: { baseId: p.baseId, baseName: p.baseName, finish: p.finish, capFinish: p.capFinish, dye: p.dye, volumeMl: p.volumeMl, widthCm: p.widthCm, heightCm: p.heightCm, depthCm: p.depthCm },
        ...extra,
      },
      username: 'editor',
    };
    void bus.sendCommand('product', payload, brand.source);
  }

  $('be-apply-live')?.addEventListener('click', () => {
    const p = productPayload();
    sendProductToLive(p);
    renderCard(p, { qrStatus: 'Membuat quote untuk QR LIVE...' });
    $('be-status').textContent = 'Produk dikirim ke LIVE, membuat quote+QR...';
    void createQuote();
  });
  $('be-create-quote')?.addEventListener('click', () => { void createQuote(); });
  $('be-create-namlah-qr')?.addEventListener('click', () => { void createNamlahQr(); });
}
