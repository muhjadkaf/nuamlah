import './styles.css';

import localProducts from '../data/products.json';
import localThemes from '../data/themes.json';
import alkaffProducts from '../data/alkaff/products.json';
import alkaffThemes from '../data/alkaff/themes.json';
import { getBrand, resolveBrandId } from './brand.js';
import { createBus } from './bus.js';
import { findCoinTier } from './coin-tiers.js';
import { matchProducts } from './matcher.js';
import { completeMix, createStore, getSession, setVariant, submitChat } from './session.js';
import { normalizeShapeNumber, parseBottleNumber, resolveDye, shapeForNumber } from './bottle-shapes.js';
import { resolveQuality } from './quality.js';
import { detectWebGL } from './webgl.js';
import { createWorld } from './world.js';
import { PROCESS_STAGES, PROCESS_TOTAL_MS, buildFormula } from './perfume-process.js';

const params = new URLSearchParams(location.search);
const brand = getBrand(resolveBrandId({ search: location.search, hostname: location.hostname }));
const catalogs = {
  lokal: { products: localProducts, themes: localThemes },
  alkaff: { products: alkaffProducts, themes: alkaffThemes },
};
const { products, themes } = catalogs[brand.id];
const channel = params.get('channel') || 'live';
const apiBase = params.get('api') || brand.api;
let keyword = params.get('keyword') || brand.defaultKeyword;
const showControls = params.get('controls') === '1';
const transparent = params.get('transparent') === '1';
const mode = params.get('mode') === 'split' ? 'split' : 'full';
const orientationParam = params.get('orientation');
const orientation = orientationParam === 'vertical' || orientationParam === 'horizontal'
  ? orientationParam
  : 'auto';

document.body.classList.toggle('split', mode === 'split');
document.title = `${brand.wordmark} Scent Theater — TikTok LIVE`;

const canvas = document.querySelector('#stage');
const quality = resolveQuality(params.get('quality') || 'auto', navigator);
const webglOk = detectWebGL();
const world = webglOk
  ? createWorld(canvas, {
    transparent,
    quality,
    brand,
    apiBase,
    onGiftServe: serveGift,
    orientation,
    // Klik botol / layar saat zoom mengirim perintah balik ke bus bersama.
    onBottleZoom: (exit) => {
      void bus.sendCommand(exit ? 'bottleExit' : 'bottle', {}, brand.theaterSource);
    },
    // Klik botol di rak → pilih desain lewat bus yang sama dengan konsol.
    // Dari adegan "semua botol", langsung zoom ke botol pilihan untuk OBS.
    onShapeSelect: (number) => {
      const overview = world.scene === 'racks';
      void bus.sendCommand(
        overview ? 'previewBottle' : 'shape',
        { number, username: status.labelUser, zoom: overview },
        brand.theaterSource,
      );
    },
  })
  : {
    // Fallback: alur teks tetap jalan walau browser tidak mendukung WebGL.
    scene: 'boot',
    setProduct() {}, setScene(name) { this.scene = name; }, setViewer() {}, showChat() {},
    clearChat() {}, setQuote() {}, setGift() {}, setGiftQueue() {}, flashServed() {}, resize() {},
    exitBottleZoom() { return this.scene; },
    selectBottleShape(value) {
      const shape = shapeForNumber(value);
      this._shape = shape.number;
      return shape;
    },
    addFilledBottle() { return false; },
    setDye(value) { return resolveDye(value); },
    setCap(type) { return { type }; },
    setAroma(text) { return String(text ?? ''); },
    inject(payload = {}) {
      if (payload.dye) this.setDye(payload.dye);
      this.scene = 'inject';
      return { ok: true, dye: payload.dye ?? 'bening' };
    },
    shake() { this.scene = 'shake'; return { ok: true }; },
    showcase(payload = {}) { return this.inject(payload); },
    pickBottle(payload={}) { this.scene='bottle'; this._pick=payload; return {ok:true, ...payload}; },
    openCap(payload={}) { this._capOpen=true; return {ok:true, capOpen:true}; },
    closeCap(payload={}) { this._capOpen=false; return {ok:true, capOpen:false}; },
    pour(payload={}) { if(payload.color) this._liquid=payload.color; this.scene='inject'; return {ok:true, ...payload}; },
    mix(payload={}) { this._mix=payload; this.scene='mix'; return {ok:true, resultColor: payload.resultColor||payload.color||null}; },
    applySticker(payload={}) { this._sticker=payload; return {ok:true}; },
    setSceneProp(payload={}) { this._props={...(this._props||{}), [payload.id||'prop']: payload}; return {ok:true}; },
    setBackground(payload={}) { this._bg=payload; return {ok:true}; },
    createCustomProduct(payload={}) { this._custom=payload; return {ok:true, product: payload}; },
    setBottleAsset(payload={}) { this._bottleAsset=payload; return {ok:true, ...payload}; },
    listClips() { return { ok:true, clips:[], count:0 }; },
    playClip(payload={}) { return { ok:true, ...payload }; },
    stopClips() { return { ok:true }; },
    setMaterial(payload={}) { return { ok:true, ...payload }; },
    async playSequence(payload={}) { return { ok:true, sequence:'rack-pour-mix-cap-sticker', steps:[] }; },
    runProcess(formula) {
      this.scene = 'process';
      this._formula = formula;
      return { ok: true, batchId: formula?.batchId ?? null, durationMs: PROCESS_TOTAL_MS };
    },
    stopProcess() { return false; },
    showProcessStage(index) { return PROCESS_STAGES[Number(index) || 0] ?? PROCESS_STAGES[0]; },
    zoomCamera() { return 1; },
    getStats() {
      const shape = shapeForNumber(this._shape ?? 1);
      return {
        quality, webgl: false, fill: 0, shape: shape.number, shapeName: shape.name,
        cap: shape.capType, capLabel: shape.capLabel, capFinish: shape.capFinish,
        finish: shape.finish, baseId: shape.baseId,
        dye: shape.dye, dyeName: shape.dyeName,
        liquid: shape.liquid, aroma: shape.aroma, bottleModels: 50, viewer: '—',
        layout: orientation === 'vertical' ? 'vertical' : 'horizontal', zoom: 1,
        process: this._formula ? 'qc' : null,
        processStage: this._formula ? PROCESS_STAGES.length : 0,
        processLabel: this._formula ? PROCESS_STAGES.at(-1)?.label ?? '' : '',
        batchId: this._formula?.batchId ?? null,
        formula: this._formula ?? null,
      };
    },
  };
if (!webglOk) {
  document.body.classList.add('no-webgl');
  const fallback = document.querySelector('#webgl-fallback');
  if (fallback) fallback.hidden = false;
}
const bus = createBus({
  channel,
  api: params.get('api') || brand.api,
  control: params.get('control') || brand.control,
  stateMode: brand.stateMode,
  cursorStart: brand.cursorStart,
  source: brand.theaterSource,
});
const store = createStore();

const SEQUENCE = ['boot', 'scan', 'mix', 'analyze', 'result'];
let auto = true;
let autoIndex = 0;
let currentTheme = null;
let currentProducts = [];
let lastQuote = null;
let mixTimer = null;
let polling = false;
let giftQueueCache = [];
let engagementTimer = null;

/** Fallback saat API quotation tidak tersedia: quote disimpan di perangkat ini. */
function saveLocalQuote(detail) {
  const id = `${brand.quotePrefix}-${Date.now().toString(36).toUpperCase()}-${Math.random().toString(36).slice(2, 6).toUpperCase()}`;
  const quote = {
    ...detail,
    id,
    priceNote: detail.price
      ? 'Harga eceran referensi katalog — wajib diverifikasi sebelum transaksi.'
      : 'Harga belum tersedia di katalog; silakan DM kak untuk harga resmi.',
    url: `/quote/${id}?brand=${brand.id}&local=1`,
  };
  try {
    localStorage.setItem(`scent-quote:${brand.id}:${id}`, JSON.stringify(quote));
  } catch {
    // localStorage bisa diblokir; quotation tetap tampil di panel 3D.
  }
  return quote;
}

const status = {
  scene: 'boot',
  status: 'idle',
  theme: null,
  cta: null,
  products: 0,
  quoteUrl: null,
  quoteQr: null,
  quoteName: null,
  quotePrice: null,
  quoteDetail: null,
  orderUrl: null,
  giftQueue: 0,
  mixFill: 35,
  labelUser: 'penonton',
  bottleShape: 1,
  cap: 'screw',
  capLabel: 'Ulir',
  capFinish: 'black',
  finish: 'clear',
  baseId: 'diamond',
  dye: 'bening',
  dyeName: 'Bening Kristal',
  aroma: 'Fresh Citrus',
  mechanism: 'ulir · diputar lalu diangkat',
  process: null,
  processStage: 0,
  processLabel: '',
  batchId: null,
  formula: null,
  bottleModels: 50,
  layout: orientation === 'vertical' ? 'vertical' : 'horizontal',
  cameraZoom: 1,
  auto,
  channel,
  quality,
  webgl: webglOk,
  brand: brand.id,
};

function publish() {
  const stats = world.getStats?.() ?? {};
  status.scene = world.scene;
  status.mixFill = stats.fill ?? 0;
  status.labelUser = stats.viewer ?? 'penonton';
  status.bottleShape = stats.shape ?? status.bottleShape ?? 1;
  status.cap = stats.cap ?? status.cap;
  status.capLabel = stats.capLabel ?? status.capLabel;
  status.capFinish = stats.capFinish ?? status.capFinish;
  status.finish = stats.finish ?? status.finish;
  status.baseId = stats.baseId ?? status.baseId;
  status.dye = stats.dye ?? status.dye;
  status.dyeName = stats.dyeName ?? status.dyeName;
  status.aroma = stats.aroma ?? status.aroma;
  status.mechanism = status.capLabel
    ? `${status.capLabel} · ${stats.capHint ?? 'diputar lalu diangkat'}`
    : status.mechanism;
  status.bottleModels = stats.bottleModels ?? status.bottleModels;
  status.layout = stats.layout ?? status.layout;
  status.cameraZoom = stats.zoom ?? status.cameraZoom ?? 1;
  status.process = stats.process ?? status.process;
  status.processStage = stats.processStage ?? status.processStage;
  status.processLabel = stats.processLabel ?? status.processLabel;
  status.batchId = stats.batchId ?? status.batchId;
  status.formula = stats.formula ?? status.formula;
  status.auto = auto;
  status.channel = channel;
  status.brand = brand.id;
  const focus = document.querySelector('#bottle-focus');
  if (focus) {
    focus.hidden = !(webglOk && status.scene === 'bottle');
    const user = focus.querySelector('[data-bottle-user]');
    if (user) user.textContent = `@${String(status.labelUser ?? 'penonton').replace(/^@/, '')}`;
    const shape = focus.querySelector('[data-bottle-shape]');
    if (shape) shape.textContent = `DESAIN #${String(status.bottleShape ?? 1).padStart(2, '0')}/100`;
  }
  renderProductQrOverlay();
  const statusEl = document.querySelector('[data-status]');
  if (statusEl) statusEl.textContent = status.status ?? '-';
  window.__scentLastStatus = { ...status };
  void bus.publishState(status);
  renderControls();
}


function qrImgUrl(data, size = 220) {
  return `https://api.qrserver.com/v1/create-qr-code/?size=${size}x${size}&margin=10&data=${encodeURIComponent(data)}`;
}

function renderProductQrOverlay() {
  const overlay = document.querySelector('#product-qr-overlay');
  if (!overlay) return;
  const link = status.orderUrl || status.quoteUrl || '';
  const fullLink = link ? new URL(link, location.origin).toString() : '';
  const qr = status.quoteQr || (fullLink ? qrImgUrl(fullLink) : '');
  const show = Boolean(qr && (status.scene === 'result' || status.scene === 'premium' || status.quoteName));
  overlay.hidden = !show;
  if (!show) return;
  const img = overlay.querySelector('#pqo-qr');
  if (img) img.src = qr;
  const brandNode = overlay.querySelector('[data-pqo-brand]');
  if (brandNode) brandNode.textContent = brand.wordmark;
  const name = overlay.querySelector('#pqo-name');
  if (name) name.textContent = status.quoteName || 'Produk';
  const detail = overlay.querySelector('#pqo-detail');
  if (detail) detail.textContent = status.quoteDetail || [status.finish, status.capLabel, status.dyeName].filter(Boolean).join(' · ');
  const price = overlay.querySelector('#pqo-price');
  const priceNum = Number(status.quotePrice);
  if (price) price.textContent = Number.isFinite(priceNum) && priceNum > 0 ? `Rp${priceNum.toLocaleString('id-ID')}` : 'DM untuk harga';
  const urlNode = overlay.querySelector('#pqo-url');
  if (urlNode) urlNode.textContent = fullLink || 'Screenshot QR untuk pesan';
}
function currentThemePayload() {
  return currentTheme ? { theme: currentTheme } : {};
}

function applyKeyword(text, { goToScene = 'scan' } = {}) {
  keyword = text;
  const result = matchProducts(text, products, themes);
  if (!result.candidates.length) return false;
  currentTheme = result.theme;
  currentProducts = result.candidates.map(({ product }) => product);
  world.setProduct(currentProducts[0], currentProducts[0].variants?.[0], currentProducts);
  world.setScene(goToScene, { ...currentThemePayload(), product: currentProducts[0] });
  world.setQuote({
    name: currentProducts[0].name,
    variant: currentProducts[0].variants?.[0],
    family: currentProducts[0].family,
    notes: currentProducts[0].notes,
    price: currentProducts[0].price,
    cta: currentTheme?.cta ?? 'QUOTE',
  });
  status.status = 'scan';
  status.theme = currentTheme?.theme ?? currentProducts[0].family;
  status.cta = currentTheme?.cta ?? 'QUOTE';
  status.products = currentProducts.length;
  publish();
  return true;
}

function stopMixTimer() {
  if (mixTimer) clearTimeout(mixTimer);
  mixTimer = null;
  world.stopProcess?.();
}

function startMix({ product, variant, userId, cta }) {
  const formula = buildFormula(product, currentTheme ?? {});
  stopMixTimer();
  auto = false;
  world.setProduct(product, variant, currentProducts);
  // Pesanan kini otomatis memutar SOP pabrik/atelier: lembar formula, takaran,
  // blending, maserasi, filtrasi, lalu QC. Efek dramatis tidak lagi manual-only.
  const process = world.runProcess?.(formula, {
    onStage: (stage) => {
      status.status = `process-${stage.id}`;
      status.process = stage.id;
      status.processStage = stage.index + 1;
      status.processLabel = stage.label;
      status.batchId = stage.batchId ?? status.batchId;
      publish();
    },
  }) ?? { durationMs: PROCESS_TOTAL_MS, batchId: formula.batchId };
  status.batchId = process.batchId ?? formula.batchId;
  status.formula = formula;
  status.status = 'process-formula';
  status.theme = product.name;
  status.cta = cta ?? 'QUOTE';
  publish();
  mixTimer = setTimeout(async () => {
    const done = completeMix(store, userId);
    if (!done.ok) return;
    let quote = null;
    try {
      quote = await bus.createQuote({
        productId: done.product.id,
        name: done.product.name,
        variant: done.variant,
        family: done.product.family,
        notes: done.product.notes,
        price: done.product.price ?? null,
        cta: done.cta,
        userId,
        brand: brand.id,
      });
    } catch {
      quote = saveLocalQuote({
        productId: done.product.id,
        name: done.product.name,
        variant: done.variant,
        family: done.product.family,
        notes: done.product.notes,
        price: done.product.price ?? null,
        cta: done.cta,
        userId,
        brand: brand.id,
      });
    }
    lastQuote = quote;
    world.setQuote({
      name: done.product.name,
      variant: done.variant,
      family: done.product.family,
      notes: done.product.notes,
      price: done.product.price,
      cta: done.cta,
      url: quote?.url,
    });
    world.setScene('result', { ...currentThemePayload(), product: done.product });
    // Pesanan selesai: satu botol pindah dari rak kosong ke rak terisi.
    world.addFilledBottle?.({
      username: userId,
      number: status.bottleShape,
      color: done.product.liquid,
    });
    status.status = 'quote-ready';
    status.quoteUrl = quote?.url ?? null;
    status.quoteQr = quote?.qrUrl ?? (quote?.url ? qrImgUrl(new URL(quote.url, location.origin).toString()) : status.quoteQr);
    status.quoteName = quote?.name ?? status.quoteName;
    status.quotePrice = quote?.price ?? status.quotePrice;
    status.quoteDetail = quote?.description ? String(quote.description).split('\n')[0] : status.quoteDetail;
    status.orderUrl = quote?.orderUrl ?? status.orderUrl;
    publish();
  }, PROCESS_TOTAL_MS + 400);
}

/** Pilih/preview bentuk botol 1–100; zoom otomatis dipakai untuk gift 1 koin. */
function previewBottle(value, { username, avatar, zoom = false, fill = false } = {}) {
  const shape = world.selectBottleShape?.(value, { username, avatar, zoom }) ?? {
    number: normalizeShapeNumber(value),
  };
  status.bottleShape = shape.number;
  status.status = zoom ? 'bottle' : 'bottle-shape';
  if (fill) {
    world.addFilledBottle?.({
      username: username ?? status.labelUser,
      number: shape.number,
      avatar: avatar ?? '',
    });
  }
  publish();
  return shape;
}

async function handleCommand(command) {
  const payload = command.payload ?? {};
  switch (command.command) {
    case 'chat': {
      const username = payload.username || 'viewer_demo';
      const comment = payload.comment || '';
      // Stiker botol selalu memakai identitas penonton yang sedang berbicara.
      world.setViewer?.({ username, avatar: payload.avatar ?? '' });
      world.showChat({ username, comment, avatar: payload.avatar ?? '' });

      // Angka 1–100 = nomor bentuk botol, kecuali 1/2/3 sedang dipakai sebagai
      // pilihan kandidat di sesi CHOICE (alur lama tetap utuh).
      const shapeNumber = parseBottleNumber(comment);
      const session = getSession(store, username);
      const validChoice = session?.state === 'choice'
        && shapeNumber >= 1 && shapeNumber <= 3
        && shapeNumber <= (session.candidates?.length ?? 0);
      if (shapeNumber && !validChoice) {
        previewBottle(shapeNumber, { username, avatar: payload.avatar ?? '' });
        break;
      }

      const result = submitChat(store, { userId: username, comment, products, themes });
      if (result.kind === 'match') {
        auto = false;
        stopMixTimer();
        currentTheme = result.theme;
        currentProducts = result.candidates.map(({ product: item }) => item);
        world.setProduct(currentProducts[0], currentProducts[0].variants?.[0], currentProducts);
        world.setScene('scan', { ...currentThemePayload(), product: currentProducts[0] });
        status.status = 'waiting-choice';
        status.theme = result.theme?.theme ?? currentProducts[0].family;
        status.cta = result.theme?.cta ?? 'QUOTE';
        status.products = currentProducts.length;
        publish();
      } else if (result.kind === 'choice') {
        startMix({ product: result.product, variant: result.variant, userId: username, cta: currentTheme?.cta });
      } else if (result.kind === 'dm') {
        status.status = 'dm-captured';
        world.setQuote({ cta: currentTheme?.cta ?? 'QUOTE', url: lastQuote?.url, name: lastQuote?.name });
        world.setScene('result', currentThemePayload());
        publish();
      } else if (result.reason === 'no-match' && payload.keyword) {
        applyKeyword(payload.keyword);
      }
      break;
    }
    case 'keyword':
      stopMixTimer();
      auto = true;
      autoIndex = 0;
      applyKeyword(payload.keyword ?? keyword);
      break;
    case 'scene':
      auto = false;
      stopMixTimer();
      world.setScene(payload.scene ?? 'boot', currentThemePayload());
      status.status = payload.scene ?? 'boot';
      publish();
      break;
    case 'engagement': {
      // Sapaan/ajakan koin: identitas penonton di stiker tetap mengikuti payload.
      if (payload.username) {
        world.setViewer?.({
          username: String(payload.username).replace(/^@/, ''),
          avatar: payload.avatar ?? '',
        });
      }
      const text = typeof payload.text === 'string' ? payload.text.trim() : '';
      if (text) showEngagement(text, payload.kind ?? 'welcome');
      break;
    }
    case 'viewer': {
      world.setViewer?.({
        username: payload.username ?? status.labelUser ?? 'penonton',
        avatar: payload.avatar ?? '',
      });
      status.status = 'label-ready';
      publish();
      break;
    }
    case 'bottle':
    case 'zoom': {
      auto = false;
      world.setScene('bottle', currentThemePayload());
      status.status = 'bottle';
      publish();
      break;
    }
    case 'bottleExit':
    case 'zoomOut': {
      auto = false;
      const back = world.exitBottleZoom?.() ?? 'result';
      status.status = back;
      publish();
      break;
    }
    case 'racks': {
      auto = false;
      stopMixTimer();
      world.setScene('racks', currentThemePayload());
      status.status = 'racks';
      publish();
      break;
    }
    case 'cameraZoomIn':
    case 'cameraZoomOut': {
      auto = false;
      const factor = command.command === 'cameraZoomIn' ? 0.82 : 1.22;
      world.zoomCamera?.(factor);
      status.status = command.command === 'cameraZoomIn' ? 'zoom-in' : 'zoom-out';
      publish();
      break;
    }
    case 'shape':
    case 'previewBottle':
    case 'fillBottle': {
      auto = false;
      previewBottle(payload.number ?? payload.shape ?? payload.value ?? 1, {
        username: payload.username ?? status.labelUser,
        avatar: payload.avatar ?? '',
        zoom: command.command !== 'shape' || Boolean(payload.zoom),
        fill: command.command === 'fillBottle' || Boolean(payload.fill),
      });
      break;
    }
    case 'dye': {
      auto = false;
      // Nomor dipilih dulu: previewBottle mengganti geometri/cairan dasar,
      // lalu pewarna diterapkan di atas model tersebut.
      if (payload.number != null) previewBottle(payload.number, { zoom: Boolean(payload.zoom) });
      const preset = world.setDye?.(payload.dye ?? payload.color ?? payload.value);
      status.dye = preset?.id ?? status.dye;
      status.dyeName = preset?.label ?? status.dyeName;
      status.status = `dye-${status.dye}`;
      publish();
      break;
    }
    case 'cap': {
      auto = false;
      if (payload.number != null) previewBottle(payload.number, { zoom: Boolean(payload.zoom) });
      const cap = world.setCap?.(payload.cap ?? payload.type ?? payload.value);
      status.cap = cap?.type ?? status.cap;
      status.capLabel = cap?.label ?? status.capLabel;
      status.status = `cap-${status.cap}`;
      publish();
      break;
    }
    case 'aroma': {
      auto = false;
      const aroma = world.setAroma?.(payload.text ?? payload.aroma ?? payload.value ?? '');
      status.aroma = aroma || status.aroma;
      status.status = 'aroma-board';
      publish();
      break;
    }
    case 'inject': {
      auto = false;
      stopMixTimer();
      if (payload.username) {
        world.setViewer?.({ username: payload.username, avatar: payload.avatar ?? '' });
      }
      const result = world.inject?.(payload) ?? { ok: true };
      status.status = 'injecting';
      status.dye = result.dye ?? status.dye;
      publish();
      break;
    }
    case 'shake': {
      auto = false;
      const result = world.shake?.(payload) ?? { ok: true };
      status.status = 'shaking';
      status.dye = result.dye ?? status.dye;
      status.aroma = result.aroma ?? status.aroma;
      publish();
      break;
    }
    case 'showcase': {
      auto = false;
      const result = world.showcase?.(payload) ?? { ok: true };
      status.bottleShape = result.number ?? status.bottleShape;
      status.status = 'showcase';
      publish();
      break;
    }
    case 'process': {
      auto = false;
      stopMixTimer();
      if (payload.number != null) world.selectBottleShape?.(payload.number);
      if (payload.username) {
        world.setViewer?.({ username: payload.username, avatar: payload.avatar ?? '' });
      }
      const formula = buildFormula(currentProducts[0] ?? {}, currentTheme ?? {});
      const result = world.runProcess?.(formula, {
        onStage: (stage) => {
          status.status = `process-${stage.id}`;
          status.process = stage.id;
          status.processStage = stage.index + 1;
          status.processLabel = stage.label;
          status.batchId = stage.batchId ?? status.batchId;
          publish();
        },
      }) ?? { durationMs: PROCESS_TOTAL_MS, batchId: formula.batchId };
      status.batchId = result.batchId ?? formula.batchId;
      status.formula = formula;
      status.status = 'process-formula';
      publish();
      break;
    }
    case 'processStage': {
      auto = false;
      stopMixTimer();
      const stage = world.showProcessStage?.(payload.stage ?? payload.index ?? 0)
        ?? PROCESS_STAGES[Number(payload.stage ?? payload.index ?? 0) || 0]
        ?? PROCESS_STAGES[0];
      status.process = stage.id;
      status.processStage = stage.index + 1;
      status.processLabel = stage.label;
      status.status = `process-${stage.id}`;
      publish();
      break;
    }
    case 'play':
      stopMixTimer();
      auto = true;
      autoIndex = 0;
      applyKeyword(payload.keyword ?? keyword, { goToScene: SEQUENCE[0] });
      publish();
      break;
    case 'pickBottle': {
      auto = false;
      stopMixTimer();
      const pick = world.pickBottle?.(payload) ?? { ok: true };
      status.status = 'pick-bottle';
      status.bottleShape = pick.number ?? status.bottleShape;
      publish();
      break;
    }
    case 'openCap': {
      auto = false;
      world.openCap?.(payload);
      status.status = 'cap-open';
      publish();
      break;
    }
    case 'closeCap': {
      auto = false;
      world.closeCap?.(payload);
      status.status = 'cap-closed';
      publish();
      break;
    }
    case 'pour': {
      auto = false;
      stopMixTimer();
      const res = world.pour?.(payload) ?? { ok: true };
      status.status = 'pouring';
      if (res.color) status.dye = res.color;
      publish();
      break;
    }
    case 'mix': {
      auto = false;
      stopMixTimer();
      const res = world.mix?.(payload) ?? { ok: true };
      status.status = 'mixing';
      if (res.resultColor) status.dye = res.resultColor;
      publish();
      break;
    }
    case 'applySticker': {
      auto = false;
      world.applySticker?.(payload);
      status.status = 'sticker';
      publish();
      break;
    }
    case 'setSceneProp': {
      auto = false;
      world.setSceneProp?.(payload);
      status.status = 'scene-prop';
      publish();
      break;
    }
    case 'setBackground': {
      auto = false;
      world.setBackground?.(payload);
      status.status = 'background';
      publish();
      break;
    }
    case 'setBottleAsset': {
      auto = false;
      const r = await world.setBottleAsset?.(payload);
      status.status = r?.ok ? 'bottle-asset' : 'bottle-asset-error';
      publish();
      break;
    }
    case 'listClips': {
      const r = world.listClips?.() ?? { ok:false };
      status.status = 'clips';
      publish();
      break;
    }
    case 'playClip': {
      const r = world.playClip?.(payload) ?? { ok:false };
      status.status = r?.ok ? 'clip-playing' : 'clip-error';
      publish();
      break;
    }
    case 'stopClips': {
      world.stopClips?.();
      status.status = 'clips-stopped';
      publish();
      break;
    }
    case 'setMaterial': {
      const r = world.setMaterial?.(payload) ?? { ok:false };
      status.status = r?.ok ? 'material-set' : 'material-error';
      publish();
      break;
    }
    case 'playSequence': {
      auto = false;
      status.status = 'sequence-running';
      publish();
      const r = await world.playSequence?.(payload);
      status.status = r?.ok ? 'sequence-done' : 'sequence-error';
      publish();
      break;
    }
    case 'createCustomProduct': {
      auto = false;
      stopMixTimer();
      const pld = payload.product ?? payload;
      const custom = world.createCustomProduct?.(pld) ?? { ok: true, product: pld };
      status.quoteName = pld.name ?? status.quoteName;
      status.quotePrice = Number(pld.price ?? status.quotePrice ?? 0);
      status.quoteDetail = pld.description ?? status.quoteDetail;
      status.status = 'custom-product';
      publish();
      break;
    }
    case 'product': {
      auto = false;
      stopMixTimer();
      const pld = payload.product ?? payload;
      const bottle = pld.bottle ?? payload.bottle ?? {};
      const name = pld.name ?? pld.perfumeName ?? payload.name ?? 'Produk';
      const price = Number(pld.price ?? payload.price ?? 0);
      const url = pld.url ?? payload.url ?? payload.quoteUrl ?? status.quoteUrl ?? null;
      const qrUrl = pld.qrUrl ?? payload.qrUrl ?? (url ? qrImgUrl(new URL(url, location.origin).toString()) : status.quoteQr);
      const detail = pld.detail ?? payload.detail ?? [bottle.baseName || pld.baseId, bottle.finish, bottle.capFinish, bottle.dye].filter(Boolean).join(' · ');
      if (bottle.baseId) { try { world.selectBottleBase?.(bottle.baseId); } catch {} }
      if (bottle.dye) { try { world.setDye?.(bottle.dye); } catch {} }
      if (bottle.capFinish) { try { world.setCap?.(bottle.capFinish === 'silverRing' ? 'crown' : 'screw'); } catch {} }
      const assetUrl = bottle.theater_3d_asset_url || bottle.assetUrl || bottle.glbUrl || pld.theater_3d_asset_url || pld.assetUrl || pld.glbUrl;
      if (assetUrl) { try { await world.setBottleAsset?.({ url: assetUrl, bottle }); } catch {} }
      if (payload.username) { try { world.setViewer?.({ username: payload.username, avatar: payload.avatar ?? '' }); } catch {} }
      status.quoteName = name;
      status.quotePrice = Number.isFinite(price) ? price : status.quotePrice;
      status.quoteDetail = detail || status.quoteDetail;
      status.quoteUrl = url || status.quoteUrl;
      status.orderUrl = pld.orderUrl ?? payload.orderUrl ?? status.orderUrl;
      status.quoteQr = qrUrl || status.quoteQr;
      status.cta = pld.cta ?? payload.cta ?? status.cta;
      status.theme = pld.family ?? payload.family ?? status.theme;
      status.status = 'product';
      world.setQuote?.({
        name, variant: pld.variant ?? (bottle.volumeMl ? `${bottle.volumeMl} ml` : 'EDP'),
        family: pld.family ?? bottle.baseName ?? 'Parfum',
        notes: pld.notes ?? { top: [], heart: [], base: [] },
        price: Number.isFinite(price) && price > 0 ? price : null,
        cta: pld.cta ?? payload.cta ?? 'QUOTE',
      });
      world.setScene?.('result', { ...currentThemePayload(), product: { name, family: pld.family ?? 'Parfum', notes: pld.notes ?? {}, price } });
      publish();
      break;
    }
    case 'reset':
      stopMixTimer();
      auto = false;
      currentProducts = [];
      currentTheme = null;
      lastQuote = null;
      world.clearChat();
      world.setScene('boot');
      status.status = 'idle';
      status.theme = null;
      status.cta = null;
      status.quoteUrl = null;
      status.quoteQr = null;
      status.quoteName = null;
      status.quotePrice = null;
      status.quoteDetail = null;
      status.orderUrl = null;
      publish();
      break;
    case 'split':
      document.body.classList.toggle('split', Boolean(payload.enabled));
      world.resize();
      break;
    case 'clearChat':
      world.clearChat();
      break;
    case 'gift': {
      const tier = payload.tier ?? 'sparkle';
      const tierInfo = findCoinTier(tier);
      world.setGift(tier);
      status.status = tierInfo ? `koin-${tierInfo.coins}` : `gift-${tier}`;
      // 1 koin + nomor = preview botol 1–100, langsung zoom untuk OBS.
      if (tierInfo?.coins === 1 && payload.number != null) {
        previewBottle(payload.number, {
          username: payload.username ?? status.labelUser,
          avatar: payload.avatar ?? '',
          zoom: true,
        });
      }
      if (brand.liveQueue) void refreshGiftQueue();
      publish();
      break;
    }
    case 'serveGift':
      if (brand.liveQueue) {
        world.flashServed?.(payload.id, true, payload.username);
        world.addFilledBottle?.({
          username: payload.username ?? status.labelUser,
          number: payload.number ?? status.bottleShape,
        });
        void refreshGiftQueue();
      }
      break;
    case 'variant': {
      const updated = setVariant(store, payload.userId || 'viewer_demo', payload.variant);
      if (updated.ok && currentProducts[0]) {
        world.setProduct(currentProducts[0], payload.variant, currentProducts);
        world.setQuote({ variant: payload.variant });
      }
      break;
    }
    default:
      break;
  }
}

async function refreshGiftQueue() {
  try {
    const response = await fetch(`${apiBase}/gift-queue?channel=${encodeURIComponent(channel)}`);
    if (!response.ok) return;
    const data = await response.json();
    const queue = data.queue ?? [];
    giftQueueCache = queue;
    status.giftQueue = queue.length;
    world.setGiftQueue?.(queue);
  } catch {
    /* bus offline — papan tetap menampilkan antrean terakhir */
  }
}

/** Command `engagement`: tampilkan sapaan/prompt ~6 detik di bawah zona kamera. */
function showEngagement(text, kind) {
  const banner = document.querySelector('#engagement-banner');
  if (!banner || !brand.liveQueue) return;
  const label = banner.querySelector('[data-engagement-tag]');
  const body = banner.querySelector('[data-engagement-text]');
  const tag = String(kind ?? 'welcome');
  if (label) label.textContent = tag;
  if (body) body.textContent = text;
  banner.dataset.kind = tag;
  banner.hidden = false;
  if (engagementTimer) clearTimeout(engagementTimer);
  engagementTimer = setTimeout(() => {
    banner.hidden = true;
    engagementTimer = null;
  }, 6000);
}

/** Panel rak koin: state in-memory server; gagal fetch tidak mengganggu teater. */
async function refreshCoinDrive() {
  const panel = document.querySelector('#coin-goal');
  if (!panel || !brand.liveQueue) return;
  panel.hidden = false;
  try {
    const response = await fetch(`${apiBase}/coin-drive/state?channel=${encodeURIComponent(channel)}`);
    if (!response.ok) return;
    const data = await response.json();
    if (data.ok === false || data.supported === false) {
      panel.hidden = true;
      return;
    }
    const goal = Math.max(1, Number(data.goal) || 50);
    const progress = Math.max(0, Number(data.progress) || 0);
    const rawPercent = Number(data.percent);
    const percent = Number.isFinite(rawPercent)
      ? Math.min(100, Math.max(0, rawPercent))
      : Math.min(100, Math.round((progress / goal) * 100));
    const rounded = Math.round(percent);
    const percentNode = panel.querySelector('[data-coin-percent]');
    if (percentNode) percentNode.textContent = `${rounded}%`;
    const fill = panel.querySelector('[data-coin-fill]');
    if (fill) fill.style.width = `${percent}%`;
    const track = panel.querySelector('[data-coin-track]');
    if (track) {
      track.setAttribute('aria-valuenow', String(rounded));
      track.setAttribute('aria-valuetext', `${progress} dari ${goal} koin`);
    }
    const count = panel.querySelector('[data-coin-count]');
    if (count) count.textContent = `${progress} / ${goal} koin · ${Number(data.newViewers) || 0} viewer baru`;
    const board = panel.querySelector('[data-coin-leaderboard]');
    if (board) {
      board.replaceChildren();
      const rows = Array.isArray(data.leaderboard) ? data.leaderboard.slice(0, 5) : [];
      if (!rows.length) {
        const empty = document.createElement('li');
        empty.className = 'muted';
        empty.textContent = 'Belum ada kontributor.';
        board.append(empty);
      } else {
        for (const entry of rows) {
          const row = document.createElement('li');
          const name = document.createElement('span');
          name.textContent = `@${String(entry?.username ?? 'viewer').replace(/^@/, '')}`;
          const coins = document.createElement('strong');
          coins.textContent = String(Number(entry?.coins) || 0);
          row.append(name, coins);
          board.append(row);
        }
      }
    }
  } catch {
    /* bus offline — panel menampilkan nilai terakhir, adegan tetap jalan */
  }
}

async function serveGift(id) {
  const item = giftQueueCache.find((entry) => entry.id === Number(id));
  const username = item?.username ?? '';
  if (item) {
    world.setViewer?.({ username, avatar: item.avatar ?? '' });
    world.addFilledBottle?.({
      username,
      number: item.number ?? status.bottleShape,
      avatar: item.avatar ?? '',
    });
  }
  try {
    const response = await fetch(`${apiBase}/gift-queue/serve`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ channel, id }),
    });
    world.flashServed?.(id, response.ok, username);
    if (response.ok) await refreshGiftQueue();
  } catch {
    world.flashServed?.(id, false, username);
    /* bus offline — antrian berikutnya tetap bisa dilayani dari konsol */
  }
}

/** Indikator koneksi LIVE untuk OBS: hijau tersambung, emas menunggu, abu simulasi. */
async function refreshLiveIndicator() {
  const host = document.querySelector('#live-indicator');
  if (!host) return;
  if (!brand.liveQueue) {
    host.hidden = true;
    return;
  }
  host.hidden = false;
  try {
    const response = await fetch(`${apiBase}/health`);
    const live = (await response.json()).live ?? {};
    host.dataset.state = live.connected ? 'online' : live.enabled ? 'waiting' : 'offline';
    host.querySelector('[data-live-text]').textContent = live.connected
      ? `LIVE @${live.username ?? '?'} · tersambung`
      : live.enabled
        ? `Menunggu LIVE @${live.username ?? '?'}`
        : 'Simulasi konsol';
    const lastEvent = live.lastEventAt
      ? ` · event terakhir ${new Date(live.lastEventAt).toLocaleTimeString('id-ID')}`
      : '';
    host.title = (live.connected ? 'Connector TikTok LIVE tersambung' : (live.reason ?? '')) + lastEvent;
  } catch {
    host.dataset.state = 'offline';
    host.querySelector('[data-live-text]').textContent = 'Simulasi konsol (health offline)';
  }
}

async function poll() {
  if (polling) return;
  polling = true;
  try {
    const commands = await bus.pollCommands();
    for (const command of commands) await handleCommand(command);
  } finally {
    polling = false;
  }
}

window.addEventListener('message', async (e) => {
  const d = e?.data;
  if (!d || d.type !== 'scent-command' || !d.command) return;
  try { await handleCommand({ command: d.command, payload: d.payload || {}, ts: Date.now(), id: 'pm-' + Date.now() }); } catch (err) { console.warn('[scent-command]', err); }
});

function renderControls() {
  const panel = document.querySelector('#controls');
  if (!panel || !showControls) return;
  panel.querySelector('[data-status]').textContent = `${status.scene} · ${status.status} · ${status.auto ? 'AUTO' : 'MANUAL'}`;
  panel.querySelector('[data-theme]').textContent = status.theme ?? '—';
  panel.querySelector('[data-cta]').textContent = status.cta ? `DM ${status.cta}` : '—';
  panel.querySelector('[data-link]').textContent = status.quoteUrl ?? '—';
  panel.querySelector('[data-offline]').textContent = bus.offline ? 'Api offline — mode lokal' : 'Bus terhubung';
  panel.querySelector('[data-quality]').textContent = `${quality}${webglOk ? '' : ' · tanpa WebGL'}`;
  const fill = panel.querySelector('[data-fill]');
  if (fill) fill.textContent = `${status.mixFill ?? 0}%`;
  const label = panel.querySelector('[data-label]');
  if (label) label.textContent = `@${String(status.labelUser ?? 'penonton').replace(/^@/, '')}`;
  const shape = panel.querySelector('[data-shape]');
  if (shape) shape.textContent = `#${String(status.bottleShape ?? 1).padStart(2, '0')}`;
  const layout = panel.querySelector('[data-layout]');
  if (layout) layout.textContent = status.layout === 'vertical' ? 'vertikal · 9:16' : 'horizontal';
  const zoom = panel.querySelector('[data-zoom]');
  if (zoom) zoom.textContent = `${Number(status.cameraZoom ?? 1).toFixed(2)}×`;
  const mechanism = panel.querySelector('[data-mechanism]');
  if (mechanism) mechanism.textContent = status.mechanism ?? '—';
  const dye = panel.querySelector('[data-dye]');
  if (dye) dye.textContent = status.dyeName ?? status.dye ?? '—';
  const aroma = panel.querySelector('[data-aroma]');
  if (aroma) aroma.textContent = status.aroma ?? '—';
  const cap = panel.querySelector('[data-cap]');
  if (cap) cap.textContent = status.capLabel ?? status.cap ?? '—';
  const finish = panel.querySelector('[data-finish]');
  if (finish) finish.textContent = status.finish === 'matte' ? 'Matte' : 'Bening';
  const batch = panel.querySelector('[data-batch]');
  if (batch) batch.textContent = status.batchId ?? '—';
  const stage = panel.querySelector('[data-process-stage]');
  if (stage) {
    stage.textContent = status.processLabel
      ? `${status.processStage}/${PROCESS_STAGES.length} · ${status.processLabel}`
      : '—';
  }
}

function setupControls() {
  const panel = document.querySelector('#controls');
  if (!showControls || !panel) return;
  panel.hidden = false;
  panel.querySelector('#control-keyword').value = keyword;
  panel.querySelector('#control-channel').textContent = channel;
  panel.querySelector('#control-keyword-form').addEventListener('submit', (event) => {
    event.preventDefault();
    const next = event.currentTarget.querySelector('input').value.trim();
    void bus.sendCommand('keyword', { keyword: next }, brand.theaterSource);
  });
  panel.querySelectorAll('[data-scene]').forEach((button) => {
    button.addEventListener('click', () => {
      const scene = button.dataset.scene;
      const number = Number(panel.querySelector('#control-shape')?.value) || 1;
      if (scene === 'inject') {
        void bus.sendCommand('inject', {
          dye: panel.querySelector('#control-dye')?.value ?? 'bening',
          number,
          username: status.labelUser,
        }, brand.theaterSource);
        return;
      }
      if (scene === 'shake') {
        void bus.sendCommand('shake', {
          dye: panel.querySelector('#control-dye')?.value ?? 'bening',
          number,
          username: status.labelUser,
        }, brand.theaterSource);
        return;
      }
      void bus.sendCommand('scene', { scene }, brand.theaterSource);
    });
  });
  panel.querySelector('[data-process]')?.addEventListener('click', () => {
    const number = Number(panel.querySelector('#control-shape')?.value) || 1;
    void bus.sendCommand('process', {
      number,
      dye: panel.querySelector('#control-dye')?.value ?? 'bening',
      username: status.labelUser,
    }, brand.theaterSource);
  });
  panel.querySelectorAll('[data-process-step]').forEach((button) => {
    button.addEventListener('click', () => {
      void bus.sendCommand('processStage', {
        stage: Number(button.dataset.processStep),
      }, brand.theaterSource);
    });
  });
  panel.querySelector('#control-dye')?.addEventListener('change', (event) => {
    const number = Number(panel.querySelector('#control-shape')?.value) || 1;
    void bus.sendCommand('dye', {
      dye: event.currentTarget.value,
      number,
      username: status.labelUser,
    }, brand.theaterSource);
  });
  panel.querySelector('[data-auto]').addEventListener('click', () => {
    void bus.sendCommand('play', { keyword }, brand.theaterSource);
  });
  panel.querySelector('[data-reset]').addEventListener('click', () => {
    void bus.sendCommand('reset', {}, brand.theaterSource);
  });
  panel.querySelector('[data-bottle-back]')?.addEventListener('click', () => {
    void bus.sendCommand('bottleExit', {}, brand.theaterSource);
  });
  panel.querySelector('#control-shape-form')?.addEventListener('submit', (event) => {
    event.preventDefault();
    const number = Number(event.currentTarget.querySelector('input').value);
    void bus.sendCommand('previewBottle', {
      number,
      username: status.labelUser,
      zoom: true,
    }, brand.theaterSource);
  });
}

document.querySelector('#bottle-focus [data-bottle-close]')?.addEventListener('click', () => {
  void bus.sendCommand('bottleExit', {}, brand.theaterSource);
});
window.addEventListener('keydown', (event) => {
  const typing = ['INPUT', 'TEXTAREA', 'SELECT'].includes(event.target?.tagName);
  if (event.key === 'Escape' && world.scene === 'bottle') {
    void bus.sendCommand('bottleExit', {}, brand.theaterSource);
    return;
  }
  if (typing || event.altKey || event.ctrlKey || event.metaKey) return;
  if (event.key === '+' || event.key === '=') {
    void bus.sendCommand('cameraZoomIn', {}, brand.theaterSource);
  } else if (event.key === '-' || event.key === '_') {
    void bus.sendCommand('cameraZoomOut', {}, brand.theaterSource);
  } else if (event.key.toLowerCase() === 'r') {
    void bus.sendCommand('racks', {}, brand.theaterSource);
  }
});

window.addEventListener('resize', () => world.resize());
document.addEventListener('visibilitychange', () => {
  if (!document.hidden) world.resize();
});

setupControls();
applyKeyword(keyword, { goToScene: 'boot' });
if (brand.liveQueue) {
  void refreshGiftQueue();
  void refreshLiveIndicator();
  void refreshCoinDrive();
}
setInterval(() => {
  void poll();
}, 350);
if (brand.liveQueue) {
  setInterval(() => {
    void refreshGiftQueue();
  }, 1500);
  setInterval(() => {
    void refreshLiveIndicator();
  }, 5000);
  setInterval(() => {
    void refreshCoinDrive();
  }, 3000);
}
setInterval(() => {
  if (!auto) return;
  const scene = SEQUENCE[autoIndex % SEQUENCE.length];
  world.setScene(scene, currentThemePayload());
  status.status = scene;
  autoIndex += 1;
  publish();
}, 9000);
setInterval(publish, 2500);
