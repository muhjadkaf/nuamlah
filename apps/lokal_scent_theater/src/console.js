import './styles.css';

import { createBus } from './bus.js';
import { COIN_TIERS } from './coin-tiers.js';

const params = new URLSearchParams(location.search);
const channel = params.get('channel') || 'live';
const bus = createBus({ channel });

const KEYWORDS = ['kopi dingin', 'marbella', 'office', 'hadiah', 'attar', 'urban', 'fruity'];
const SCENES = ['boot', 'scan', 'mix', 'analyze', 'result'];

function theaterUrl() {
  const base = `${location.origin}/?channel=${encodeURIComponent(channel)}`;
  return base;
}

function setup() {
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
  KEYWORDS.forEach((keyword) => {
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
    button.textContent = scene;
    button.addEventListener('click', () => {
      void bus.sendCommand('scene', { scene }, 'lokal-live-console');
    });
    sceneGrid.append(button);
  });

  document.querySelector('#chat-form').addEventListener('submit', (event) => {
    event.preventDefault();
    const username = document.querySelector('#chat-user').value.trim() || 'viewer_demo';
    const comment = document.querySelector('#chat-comment').value.trim();
    if (!comment) return;
    void bus.sendCommand('chat', { username, comment }, 'lokal-live-console');
    document.querySelector('#chat-comment').value = '';
  });

  document.querySelectorAll('[data-gift]').forEach((button) => {
    button.addEventListener('click', async () => {
      const username = document.querySelector('#chat-user').value.trim() || 'viewer_demo';
      const tier = button.dataset.gift;
      // Dua jalur: efek teater lewat bus + antrean simulasi di papan gift.
      void bus.sendCommand('gift', { tier, username }, 'lokal-live-console');
      if (!/^\d+$/.test(tier)) return; // efek lama bukan paket koin berantai
      try {
        await fetch('/api/gift-queue', {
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
      void bus.sendCommand(button.dataset.action, {}, 'lokal-live-console');
    });
  });

  document.querySelector('#variant-send').addEventListener('click', () => {
    const username = document.querySelector('#chat-user').value.trim() || 'viewer_demo';
    void bus.sendCommand('variant', { userId: username, variant: document.querySelector('#variant-select').value }, 'lokal-live-console');
  });

  document.querySelector('#channel-apply').addEventListener('click', () => {
    const next = document.querySelector('#channel-input').value.trim() || 'live';
    location.search = `?channel=${encodeURIComponent(next)}`;
  });

  document.querySelector('#open-theater').addEventListener('click', () => {
    window.open(theaterUrl(), 'lokal-theater', 'popup');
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
  set('updated', state.updatedAt ? new Date(state.updatedAt).toLocaleTimeString('id-ID') : '—');
}

async function refreshGiftQueue() {
  try {
    const response = await fetch(`/api/gift-queue?channel=${encodeURIComponent(channel)}`);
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
        await fetch('/api/gift-queue/serve', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ channel, id: item.id }),
        });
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
  try {
    const response = await fetch('/api/health');
    const live = (await response.json()).live ?? {};
    if (live.connected) host.textContent = `Sumber: TikTok LIVE @${live.username ?? '?'} · event dibaca otomatis`;
    else if (live.enabled) host.textContent = `Sumber: connector @${live.username ?? '?'} · menunggu LIVE (${live.reason ?? 'connecting'})`;
    else host.textContent = 'Sumber: konsol simulasi. Aktifkan connector untuk data TikTok asli.';
  } catch {
    host.textContent = 'Sumber: konsol simulasi (health check tidak tersedia).';
  }
}

setup();
setInterval(() => {
  void bus.readState().then(renderState);
}, 1000);
setInterval(() => {
  void refreshGiftQueue();
}, 1500);
setInterval(() => {
  void refreshLiveSource();
}, 5000);
void bus.readState().then(renderState);
void refreshGiftQueue();
void refreshLiveSource();
