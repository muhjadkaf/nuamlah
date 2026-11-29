import './styles.css';

import localProducts from '../data/products.json';
import localThemes from '../data/themes.json';
import alkaffProducts from '../data/alkaff/products.json';
import alkaffThemes from '../data/alkaff/themes.json';
import { getBrand, resolveBrandId } from './brand.js';
import { createBus } from './bus.js';
import { findCoinTier } from './coin-tiers.js';
import { matchProducts } from './matcher.js';
import { completeMix, createStore, setVariant, submitChat } from './session.js';
import { resolveQuality } from './quality.js';
import { detectWebGL } from './webgl.js';
import { createWorld } from './world.js';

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

document.body.classList.toggle('split', mode === 'split');
document.title = `${brand.wordmark} Scent Theater — TikTok LIVE`;

const canvas = document.querySelector('#stage');
const quality = resolveQuality(params.get('quality') || 'auto', navigator);
const webglOk = detectWebGL();
const world = webglOk
  ? createWorld(canvas, { transparent, quality, brand, apiBase, onGiftServe: serveGift })
  : {
    // Fallback: alur teks tetap jalan walau browser tidak mendukung WebGL.
    scene: 'boot',
    setProduct() {}, setScene(name) { this.scene = name; }, showChat() {},
    clearChat() {}, setQuote() {}, setGift() {}, setGiftQueue() {}, flashServed() {}, resize() {},
    getStats() { return { quality, webgl: false }; },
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
  giftQueue: 0,
  auto,
  channel,
  quality,
  webgl: webglOk,
  brand: brand.id,
};

function publish() {
  status.scene = world.scene;
  status.auto = auto;
  status.channel = channel;
  status.brand = brand.id;
  void bus.publishState(status);
  renderControls();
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
}

function startMix({ product, variant, userId, cta }) {
  stopMixTimer();
  auto = false;
  world.setProduct(product, variant, currentProducts);
  world.setScene('mix', { ...currentThemePayload(), product });
  status.status = 'mixing';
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
    status.status = 'quote-ready';
    status.quoteUrl = quote?.url ?? null;
    publish();
  }, 6200);
}

async function handleCommand(command) {
  const payload = command.payload ?? {};
  switch (command.command) {
    case 'chat': {
      const username = payload.username || 'viewer_demo';
      const comment = payload.comment || '';
      world.showChat({ username, comment, avatar: payload.avatar ?? '' });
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
    case 'play':
      stopMixTimer();
      auto = true;
      autoIndex = 0;
      applyKeyword(payload.keyword ?? keyword, { goToScene: SEQUENCE[0] });
      publish();
      break;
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
      if (brand.liveQueue) void refreshGiftQueue();
      publish();
      break;
    }
    case 'serveGift':
      if (brand.liveQueue) {
        world.flashServed?.(payload.id, true, payload.username);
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

async function serveGift(id) {
  const username = giftQueueCache.find((item) => item.id === Number(id))?.username ?? '';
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
    host.title = live.connected ? 'Connector TikTok LIVE tersambung' : (live.reason ?? '');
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

function renderControls() {
  const panel = document.querySelector('#controls');
  if (!panel || !showControls) return;
  panel.querySelector('[data-status]').textContent = `${status.scene} · ${status.status} · ${status.auto ? 'AUTO' : 'MANUAL'}`;
  panel.querySelector('[data-theme]').textContent = status.theme ?? '—';
  panel.querySelector('[data-cta]').textContent = status.cta ? `DM ${status.cta}` : '—';
  panel.querySelector('[data-link]').textContent = status.quoteUrl ?? '—';
  panel.querySelector('[data-offline]').textContent = bus.offline ? 'Api offline — mode lokal' : 'Bus terhubung';
  panel.querySelector('[data-quality]').textContent = `${quality}${webglOk ? '' : ' · tanpa WebGL'}`;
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
      void bus.sendCommand('scene', { scene: button.dataset.scene }, brand.theaterSource);
    });
  });
  panel.querySelector('[data-auto]').addEventListener('click', () => {
    void bus.sendCommand('play', { keyword }, brand.theaterSource);
  });
  panel.querySelector('[data-reset]').addEventListener('click', () => {
    void bus.sendCommand('reset', {}, brand.theaterSource);
  });
}

window.addEventListener('resize', () => world.resize());
document.addEventListener('visibilitychange', () => {
  if (!document.hidden) world.resize();
});

setupControls();
applyKeyword(keyword, { goToScene: 'boot' });
if (brand.liveQueue) {
  void refreshGiftQueue();
  void refreshLiveIndicator();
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
