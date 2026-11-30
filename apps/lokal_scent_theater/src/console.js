import './styles.css';

import { getBrand, resolveBrandId } from './brand.js';
import { createBus } from './bus.js';
import { COIN_TIERS } from './coin-tiers.js';
import { PROCESS_STAGES } from './perfume-process.js';
import { initBottleEditor } from './console-bottle-editor.js';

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

const SCENES = ['boot', 'scan', 'mix', 'analyze', 'result', 'bottle', 'racks', 'process'];
const PROMPT_KINDS = {
  'copy-coin-prompt': 'coinPrompt',
  'welcome-viewer': 'welcome',
  'thank-viewer': 'thankYou',
};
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

  // Kontrol mekanisme baru: injeksi, kocok, ganti warna/tutup, dan showcase.
  const bottleNumber = () => Number(document.querySelector('#bottle-number').value) || 1;

  document.querySelector('#inject-button')?.addEventListener('click', () => {
    void bus.sendCommand('inject', {
      dye: document.querySelector('#dye-select')?.value ?? 'bening',
      number: bottleNumber(),
    }, brand.source);
  });
  document.querySelector('#shake-button')?.addEventListener('click', () => {
    void bus.sendCommand('shake', {
      dye: document.querySelector('#dye-select')?.value ?? 'bening',
      number: bottleNumber(),
    }, brand.source);
  });
  document.querySelector('#showcase-button')?.addEventListener('click', () => {
    void bus.sendCommand('showcase', {
      dye: document.querySelector('#dye-select')?.value ?? 'bening',
      number: bottleNumber(),
    }, brand.source);
  });
  document.querySelector('#dye-select')?.addEventListener('change', () => {
    void bus.sendCommand('dye', {
      dye: document.querySelector('#dye-select').value,
      number: bottleNumber(),
    }, brand.source);
  });
  document.querySelector('#cap-select')?.addEventListener('change', () => {
    void bus.sendCommand('cap', {
      cap: document.querySelector('#cap-select').value,
      number: bottleNumber(),
    }, brand.source);
  });

  // SOP peracikan: satu tombol menjalankan seluruh tahap di theater.
  const stageHost = document.querySelector('#process-stages');
  if (stageHost) {
    PROCESS_STAGES.forEach((stage, index) => {
      const chip = document.createElement('span');
      chip.className = 'process-stage-chip';
      chip.dataset.stage = stage.id;
      chip.textContent = `${index + 1} · ${stage.label}`;
      chip.title = `${stage.title} — ${stage.detail}`;
      stageHost.append(chip);
    });
  }
  document.querySelector('#process-button')?.addEventListener('click', () => {
    const username = document.querySelector('#chat-user').value.trim() || 'viewer_demo';
    void bus.sendCommand('process', {
      number: Number(document.querySelector('#bottle-number').value) || 1,
      username,
    }, brand.source);
  });

  document.querySelector('#channel-apply').addEventListener('click', () => {
    const next = document.querySelector('#channel-input').value.trim() || 'live';
    const query = new URLSearchParams({ brand: brand.id, channel: next });
    location.search = query.toString();
  });

  document.querySelector('#open-theater').addEventListener('click', () => {
    window.open(theaterUrl(), `${brand.id}-theater`, 'popup');
  });

  setupCoinLive();
}

function renderState(state) {
  const set = (id, value) => {
    const node = document.querySelector(`#status-${id}`);
    if (node) node.textContent = value ?? '—';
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
  set('cap', state.cap ?? state.capType ?? state.capLabel ?? '—');
  set('finish', state.finish === 'matte' ? 'Matte' : 'Bening');
  set('dye', state.dye ?? state.dyeName ?? '—');
  set('aroma', state.aroma ?? state.aromaName ?? '—');
  set('mechanism', state.mechanism ?? state.mechanismLabel ?? state.mechanismName ?? '—');
  set('batch', state.batchId ?? '—');
  const stage = PROCESS_STAGES.find((item) => item.id === state.process) ?? null;
  const stageNumber = Number(state.processStage) || 0;
  set('process', stage || stageNumber
    ? `${stageNumber || PROCESS_STAGES.indexOf(stage) + 1}/${PROCESS_STAGES.length} · ${stage?.label ?? state.processLabel ?? 'SOP'}`
    : '—');
  document.querySelectorAll('.process-stage-chip').forEach((chip, index) => {
    const done = stageNumber > index + 1;
    const active = stage?.id === chip.dataset.stage || stageNumber === index + 1;
    chip.classList.toggle('done', done);
    chip.classList.toggle('active', active);
  });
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

/* ---------- Akuisisi koin LIVE (khusus brand LOKAL) ---------- */

function setLiveStatus(text, tone = '') {
  const host = document.querySelector('#live-status');
  if (!host) return;
  host.textContent = text;
  host.className = `live-status ${tone}`.trim();
  host.dataset.tone = tone || 'idle';
}

function renderLiveStatus(live = {}) {
  if (live.connected) {
    const last = live.lastEventAt ? ` · terakhir ${new Date(live.lastEventAt).toLocaleTimeString('id-ID')}` : '';
    setLiveStatus(`LIVE @${live.username ?? '?'} tersambung · ${live.eventCount ?? 0} event${last}`, 'online');
  } else if (live.enabled) {
    setLiveStatus(`Menunggu LIVE @${live.username ?? '?'} · ${live.reason ?? 'connecting'}`, 'waiting');
  } else {
    setLiveStatus(live.reason ? `Connector mati · ${live.reason}` : 'Connector mati · simulasi konsol aktif');
  }
}

/** Status connector; fallback ke /api/health untuk server lama. */
async function refreshLiveStatus() {
  if (!brand.liveQueue) return;
  try {
    const response = await fetch(`${apiBase}/live/status?channel=${encodeURIComponent(channel)}`);
    if (response.ok) {
      const data = await response.json();
      if (data.supported === false || data.ok === false) {
        setLiveStatus(data.reason ?? 'Endpoint LIVE tidak didukung brand ini');
        return;
      }
      renderLiveStatus(data.live ?? {});
      return;
    }
  } catch {
    /* coba endpoint health kompatibel */
  }
  try {
    const response = await fetch(`${apiBase}/health`);
    if (!response.ok) return;
    const live = (await response.json()).live ?? {};
    renderLiveStatus(live);
  } catch {
    setLiveStatus('Status LIVE tidak tersedia (bus offline)');
  }
}

async function postLive(action, body) {
  if (!brand.liveQueue) return;
  try {
    const response = await fetch(`${apiBase}/live/${action}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok || data.ok === false) {
      setLiveStatus(data.reason ?? data.message ?? `Gagal ${action} (${response.status})`);
      return;
    }
    if (data.supported === false) {
      setLiveStatus(data.reason ?? 'Brand ini tidak mendukung connector LIVE');
      return;
    }
    setLiveStatus(data.message ?? (action === 'start' ? 'Connector diaktifkan' : 'Connector dihentikan'));
    if (data.live) renderLiveStatus(data.live);
    await refreshLiveStatus();
  } catch {
    setLiveStatus(`Gagal ${action}: bus offline`);
  }
}

function promptUsername() {
  const live = document.querySelector('#live-username')?.value.trim().replace(/^@/, '') ?? '';
  if (live) return live;
  return document.querySelector('#chat-user')?.value.trim().replace(/^@/, '') || 'viewer_demo';
}

/** navigator.clipboard dulu; textarea sementara sebagai fallback (http & browser lama). */
async function copyPromptText(text) {
  if (!text) return false;
  if (navigator.clipboard?.writeText) {
    try {
      await navigator.clipboard.writeText(text);
      return true;
    } catch {
      /* lanjut ke fallback */
    }
  }
  const field = document.createElement('textarea');
  field.value = text;
  field.setAttribute('readonly', '');
  field.style.position = 'fixed';
  field.style.top = '-1000px';
  document.body.append(field);
  field.select();
  let copied = false;
  try {
    copied = document.execCommand('copy');
  } catch {
    copied = false;
  }
  field.remove();
  return copied;
}

async function requestPrompt(kind) {
  if (!brand.liveQueue) return;
  try {
    const response = await fetch(`${apiBase}/coin-drive/prompt`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ channel, username: promptUsername(), kind }),
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok || data.ok === false) {
      setLiveStatus(data.reason ?? data.message ?? `Prompt gagal (${response.status})`);
      return;
    }
    if (data.supported === false) {
      setLiveStatus(data.reason ?? 'Prompt tidak didukung brand ini');
      return;
    }
    if (data.allowed === false) {
      setLiveStatus(`Prompt ditunda: ${data.reason ?? 'cooldown'}`);
      return;
    }
    if (!data.prompt) {
      setLiveStatus(data.reason ? `Prompt kosong: ${data.reason}` : 'Prompt kosong dari server');
      return;
    }
    const copied = await copyPromptText(String(data.prompt));
    setLiveStatus(
      copied ? `Prompt ${kind} disalin ke clipboard` : `Prompt ${kind}: ${data.prompt}`,
      copied ? 'online' : 'waiting',
    );
  } catch {
    setLiveStatus('Prompt gagal: bus offline');
  }
}

async function refreshCoinDrive() {
  if (!brand.liveQueue) return;
  try {
    const response = await fetch(`${apiBase}/coin-drive/state?channel=${encodeURIComponent(channel)}`);
    if (!response.ok) return;
    const data = await response.json();
    if (data.ok === false || data.supported === false) return;
    const goal = Math.max(1, Number(data.goal) || 50);
    const progress = Math.max(0, Number(data.progress) || 0);
    const rawPercent = Number(data.percent);
    const percent = Number.isFinite(rawPercent)
      ? Math.min(100, Math.max(0, rawPercent))
      : Math.min(100, Math.round((progress / goal) * 100));
    const rounded = Math.round(percent);
    const host = document.querySelector('#coin-progress');
    if (host) {
      host.setAttribute('aria-valuenow', String(rounded));
      host.dataset.progress = String(rounded);
      const fill = host.querySelector('[data-coin-progress-fill]');
      if (fill) fill.style.width = `${percent}%`;
      const text = host.querySelector('[data-coin-progress-text]');
      if (text) text.textContent = `${progress} / ${goal} koin · ${rounded}% · ${Number(data.newViewers) || 0} viewer baru`;
    }
    const board = document.querySelector('#coin-leaderboard');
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
          const rank = document.createElement('em');
          rank.textContent = `#${Number(entry?.rank) || 0}`;
          const name = document.createElement('span');
          name.textContent = `@${String(entry?.username ?? 'viewer').replace(/^@/, '')}`;
          const coins = document.createElement('strong');
          coins.textContent = `${Number(entry?.coins) || 0} koin`;
          row.append(rank, name, coins);
          board.append(row);
        }
      }
    }
  } catch {
    /* konsol tetap bisa dipakai saat bus offline */
  }
}

function setupCoinLive() {
  const card = document.querySelector('#coin-live-card');
  const unsupported = document.querySelector('#coin-live-unsupported');
  if (!card) return;
  if (!brand.liveQueue) {
    card.hidden = true;
    if (unsupported) unsupported.hidden = false;
    return; // Alkaff: jangan memanggil endpoint LIVE/koin sama sekali.
  }
  if (unsupported) unsupported.hidden = true;

  document.querySelector('#live-start')?.addEventListener('click', () => {
    const username = document.querySelector('#live-username').value.trim().replace(/^@/, '');
    if (!/^[A-Za-z0-9_.]{1,32}$/.test(username)) {
      setLiveStatus('Username TikTok: 1–32 karakter A–Z, 0–9, titik, atau underscore');
      return;
    }
    void postLive('start', { username, channel });
  });
  document.querySelector('#live-stop')?.addEventListener('click', () => {
    void postLive('stop', { channel });
  });
  for (const [id, kind] of Object.entries(PROMPT_KINDS)) {
    document.querySelector(`#${id}`)?.addEventListener('click', () => void requestPrompt(kind));
  }
  void refreshLiveStatus();
  void refreshCoinDrive();
}

setup();
initBottleEditor({ bus, brand, channel, apiBase });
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
  setInterval(() => { void refreshLiveStatus(); }, 5000);
  setInterval(() => { void refreshCoinDrive(); }, 3000);
}
void refreshLiveSource();
