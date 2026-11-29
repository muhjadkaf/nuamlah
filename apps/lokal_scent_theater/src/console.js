import './styles.css';

import { getBrand, resolveBrandId } from './brand.js';
import { createBus } from './bus.js';
import { COIN_TIERS } from './coin-tiers.js';

const params = new URLSearchParams(location.search);
const brand = getBrand(resolveBrandId({ search: location.search, hostname: location.hostname }));
const channel = params.get('channel') || 'live';
const apiBase = params.get('api') || brand.api;
const bus = createBus({
  channel,
  api: params.get('api') || brand.api,
  control: params.get('control') || brand.control,
  stateMode: brand.stateMode,
  cursorStart: brand.cursorStart,
  source: brand.source,
});

const SCENES = ['boot', 'scan', 'mix', 'analyze', 'result', 'bottle', 'racks'];
let eventCursor = 0;
const eventLog = [];

function theaterUrl() {
  // Default mengikuti LIVE TikTok di HP (9:16). Buka manual dengan
  // orientation=horizontal bila OBS memakai scene landscape.
  const orientation = params.get('orientation') ?? 'vertical';
  const query = new URLSearchParams({ brand: brand.id, channel, orientation });
  return `${location.origin}/?${query.toString()}`;
}

function applyBrandLabels() {
  document.title = brand.consoleTitle;
  document.querySelectorAll('[data-brand-wordmark]').forEach((node) => {
    node.textContent = brand.wordmark;
  });
  document.querySelectorAll('[data-brand-subtitle]').forEach((node) => {
    node.textContent = `${brand.subtitle} · LIVE CONSOLE`;
  });
  const placeholder = document.querySelector('#chat-comment');
  if (placeholder) placeholder.placeholder = brand.quickKeywords.join(', ');
}

function setup() {
  applyBrandLabels();
  const eventCard = document.querySelector('#live-events-card');
  if (eventCard) eventCard.hidden = !brand.liveQueue;
  document.querySelector('#status-channel').textContent = channel;
  document.querySelector('#theater-url').value = theaterUrl();

  const coinHost = document.querySelector('#coin-tiers');
  COIN_TIERS.forEach((tier) => {
    const button = document.createElement('button');
    button.type = 'button';
    button.dataset.gift = String(tier.coins);
    button.title = tier.detail;
    button.textContent = `${tier.coins} koin`;
    coinHost.append(button);
  });

  const quick = document.querySelector('#quick-keywords');
  brand.quickKeywords.forEach((keyword) => {
    const button = document.createElement('button');
    button.type = 'button';
    button.textContent = keyword;
    button.addEventListener('click', () => {
      document.querySelector('#chat-comment').value = keyword;
      document.querySelector('#chat-form').requestSubmit();
    });
    quick.append(button);
  });

  const sceneGrid = document.querySelector('#scene-buttons');
  SCENES.forEach((scene) => {
    const button = document.createElement('button');
    button.type = 'button';
    button.textContent = scene === 'bottle' ? 'bottle · zoom' : scene === 'racks' ? 'racks · semua botol' : scene;
    button.addEventListener('click', () => {
      void bus.sendCommand('scene', { scene }, brand.source);
    });
    sceneGrid.append(button);
  });

  document.querySelector('#chat-form').addEventListener('submit', (event) => {
    event.preventDefault();
    const username = document.querySelector('#chat-user').value.trim() || 'viewer_demo';
    const comment = document.querySelector('#chat-comment').value.trim();
    if (!comment) return;
    void bus.sendCommand('chat', { username, comment }, brand.source);
    document.querySelector('#chat-comment').value = '';
  });

  document.querySelectorAll('[data-gift]').forEach((button) => {
    button.addEventListener('click', async () => {
      const username = document.querySelector('#chat-user').value.trim() || 'viewer_demo';
      const tier = button.dataset.gift;
      // 1 koin boleh membawa nomor botol 1–100 dari kolom pilih bentuk.
      const number = tier === '1' ? Number(document.querySelector('#bottle-number').value) || null : null;
      // Dua jalur: efek teater lewat bus + antrean simulasi di papan gift.
      void bus.sendCommand('gift', { tier, username, ...(number ? { number } : {}) }, brand.source);
      if (!brand.liveQueue || !/^\d+$/.test(tier)) return; // Alkaff: efek bus saja, tanpa antrian TikTok
      try {
        await fetch(`${apiBase}/gift-queue`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ channel, username, tier }),
        });
        await refreshGiftQueue();
      } catch {
        /* konsol tetap bisa memicu efek walau bus offline */
      }
    });
  });

  document.querySelectorAll('[data-action]').forEach((button) => {
    button.addEventListener('click', () => {
      void bus.sendCommand(button.dataset.action, {}, brand.source);
    });
  });

  document.querySelector('#variant-send').addEventListener('click', () => {
    const username = document.querySelector('#chat-user').value.trim() || 'viewer_demo';
    void bus.sendCommand('variant', {
      userId: username,
      variant: document.querySelector('#variant-select').value,
    }, brand.source);
  });

  const sendBottle = (command, zoom) => {
    const username = document.querySelector('#chat-user').value.trim() || 'viewer_demo';
    const number = Number(document.querySelector('#bottle-number').value) || 1;
    void bus.sendCommand(command, { number, username, zoom }, brand.source);
  };
  document.querySelector('#bottle-preview').addEventListener('click', () => sendBottle('previewBottle', true));
  document.querySelector('#bottle-fill').addEventListener('click', () => sendBottle('fillBottle', false));

  document.querySelector('#channel-apply').addEventListener('click', () => {
    const next = document.querySelector('#channel-input').value.trim() || 'live';
    const query = new URLSearchParams({ brand: brand.id, channel: next });
    location.search = query.toString();
  });

  document.querySelector('#open-theater').addEventListener('click', () => {
    window.open(theaterUrl(), `${brand.id}-theater`, 'popup');
  });
}

function renderState(state) {
  const set = (id, value) => {
    document.querySelector(`#status-${id}`).textContent = value ?? '—';
  };
  set('scene', state.scene);
  set('state', state.status);
  set('theme', state.theme);
  set('cta', state.cta ? `DM ${state.cta}` : '—');
  set('products', state.products ?? 0);
  set('quote', state.quoteUrl ?? '—');
  set('fill', state.mixFill == null ? '—' : `${state.mixFill}%`);
  set('shape', state.bottleShape == null ? '—' : `#${String(state.bottleShape).padStart(2, '0')}/100`);
  set('label', state.labelUser ? `@${String(state.labelUser).replace(/^@/, '')}` : '—');
  set('layout', state.layout === 'vertical' ? 'vertikal · 9:16' : state.layout === 'horizontal' ? 'horizontal' : '—');
  set('zoom', state.cameraZoom == null ? '—' : `${Number(state.cameraZoom).toFixed(2)}×`);
  set('updated', state.updatedAt ? new Date(state.updatedAt).toLocaleTimeString('id-ID') : '—');
}

async function refreshGiftQueue() {
  try {
    const response = await fetch(`${apiBase}/gift-queue?channel=${encodeURIComponent(channel)}`);
    if (!response.ok) return;
    const data = await response.json();
    const host = document.querySelector('#gift-queue-list');
    const queue = data.queue ?? [];
    host.replaceChildren();
    if (!queue.length) {
      const empty = document.createElement('li');
      empty.className = 'muted';
      empty.textContent = 'Belum ada gift masuk.';
      host.append(empty);
      return;
    }
    for (const item of queue) {
      const row = document.createElement('li');
      row.className = 'gift-row';
      const avatar = document.createElement('img');
      avatar.className = 'gift-avatar';
      avatar.alt = '';
      avatar.src = item.avatar
        ? `/api/avatar?url=${encodeURIComponent(item.avatar)}`
        : `data:image/svg+xml,${encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" width="48" height="48"><rect width="48" height="48" fill="#14232a"/></svg>')}`;
      const info = document.createElement('span');
      info.className = 'gift-info';
      const name = document.createElement('strong');
      name.textContent = `@${item.username}`;
      const detail = document.createElement('small');
      detail.textContent = `${item.tier} koin · ${item.giftName} · ${item.diamonds} diamonds`;
      info.append(name, detail);
      const serve = document.createElement('button');
      serve.type = 'button';
      serve.textContent = 'Layani';
      serve.addEventListener('click', async () => {
        await fetch(`${apiBase}/gift-queue/serve`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ channel, id: item.id }),
        });
        // Stiker botol mengikuti penerima gift yang baru dilayani.
        void bus.sendCommand('viewer', {
          username: item.username,
          avatar: item.avatar ?? '',
        }, brand.source);
        await refreshGiftQueue();
      });
      row.append(avatar, info, serve);
      host.append(row);
    }
  } catch {
    /* konsol tetap bisa dipakai saat bus offline */
  }
}

async function refreshLiveSource() {
  const host = document.querySelector('#live-source');
  if (!brand.liveQueue) {
    host.className = 'live-source offline';
    host.textContent = 'Sumber: konsol simulasi. Brand ini tidak memakai connector TikTok LIVE.';
    return;
  }
  try {
    const response = await fetch(`${apiBase}/health`);
    const live = (await response.json()).live ?? {};
    if (live.connected) {
      host.className = 'live-source online';
      host.textContent = `Sumber: TikTok LIVE @${live.username ?? '?'} · event dibaca otomatis`;
    } else if (live.enabled) {
      host.className = 'live-source waiting';
      host.textContent = `Sumber: connector @${live.username ?? '?'} · menunggu LIVE (${live.reason ?? 'connecting'})`;
    } else {
      host.className = 'live-source offline';
      host.textContent = 'Sumber: konsol simulasi. Aktifkan connector untuk data TikTok asli.';
    }
  } catch {
    host.className = 'live-source offline';
    host.textContent = 'Sumber: konsol simulasi (health check tidak tersedia).';
  }
}

function clockTime(ts) {
  return ts ? new Date(ts).toLocaleTimeString('id-ID') : '—';
}

function renderEventStats(stats = {}) {
  const host = document.querySelector('#live-event-stats');
  host.replaceChildren();
  const chips = [
    `Diterima ${stats.received ?? 0}`,
    `Chat ${stats.chats ?? 0}`,
    `Gift ${stats.gifts ?? 0}`,
    `${stats.diamonds ?? 0} diamonds`,
    `Terakhir ${clockTime(stats.lastAt)}`,
  ];
  for (const text of chips) {
    const chip = document.createElement('span');
    chip.textContent = text;
    host.append(chip);
  }
}

function renderEventRows(events) {
  const host = document.querySelector('#live-event-list');
  host.replaceChildren();
  if (!events.length) {
    const empty = document.createElement('li');
    empty.className = 'muted';
    empty.textContent = 'Belum ada event masuk.';
    host.append(empty);
    return;
  }
  for (const item of events.slice(-12).reverse()) {
    const row = document.createElement('li');
    row.className = `event-row ${item.type}`;
    const tag = document.createElement('span');
    tag.className = 'event-tag';
    tag.textContent = item.type === 'gift' ? 'GIFT' : 'CHAT';
    const avatar = document.createElement('img');
    avatar.className = 'gift-avatar';
    avatar.alt = '';
    avatar.src = item.avatar
      ? `/api/avatar?url=${encodeURIComponent(item.avatar)}`
      : `data:image/svg+xml,${encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" width="48" height="48"><rect width="48" height="48" fill="#14232a"/></svg>')}`;
    const info = document.createElement('span');
    info.className = 'gift-info';
    const name = document.createElement('strong');
    name.textContent = `@${item.username}`;
    const detail = document.createElement('small');
    detail.textContent = item.type === 'gift'
      ? `${item.giftName} · ${item.diamonds} diamonds · ${item.tier} koin`
      : item.comment;
    info.append(name, detail);
    const meta = document.createElement('span');
    meta.className = 'event-meta';
    meta.textContent = `${item.source === 'tiktok-live' ? 'LIVE' : 'sim'} · ${clockTime(item.ts)}`;
    row.append(tag, avatar, info, meta);
    host.append(row);
  }
}

function renderLiveEvents(data) {
  renderEventStats(data.stats);
  // Poll inkremental: baris lama dipertahankan walau response berikutnya kosong.
  const incoming = data.events ?? [];
  const known = new Set(eventLog.map((item) => item.id));
  let added = false;
  for (const item of incoming) {
    if (known.has(item.id)) continue;
    known.add(item.id);
    eventLog.push(item);
    added = true;
  }
  if (added) {
    if (eventLog.length > 60) eventLog.splice(0, eventLog.length - 60);
    renderEventRows(eventLog);
  } else if (!eventLog.length) {
    renderEventRows([]);
  }
}

async function refreshLiveEvents() {
  const card = document.querySelector('#live-events-card');
  if (!brand.liveQueue) {
    card.hidden = true;
    return;
  }
  try {
    const response = await fetch(`${apiBase}/live-events?channel=${encodeURIComponent(channel)}&since=${eventCursor}`);
    if (!response.ok) return;
    const data = await response.json();
    renderLiveEvents(data);
    eventCursor = data.cursor ?? eventCursor;
  } catch {
    /* konsol tetap bisa dipakai saat bus offline */
  }
}

setup();
setInterval(() => {
  void bus.readState().then(renderState);
}, 1000);
if (brand.liveQueue) {
  setInterval(() => {
    void refreshGiftQueue();
    void refreshLiveEvents();
  }, 1500);
}
setInterval(() => {
  void refreshLiveSource();
}, 5000);
void bus.readState().then(renderState);
if (brand.liveQueue) {
  void refreshGiftQueue();
  void refreshLiveEvents();
}
void refreshLiveSource();
