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
    button.addEventListener('click', () => {
      void bus.sendCommand('gift', { tier: button.dataset.gift }, 'lokal-live-console');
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

setup();
setInterval(() => {
  void bus.readState().then(renderState);
}, 1000);
void bus.readState().then(renderState);
