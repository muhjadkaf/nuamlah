/**
 * Log event LIVE terbaru + dedupe ringan. Dipakai panel "Event LIVE" di konsol.
 *
 * CATATAN: event berasal dari connector pihak ketiga atau simulasi konsol.
 * Bukan API TikTok resmi, bukan pembayaran, dan tidak pernah mengirim DM.
 */

import { coinsFromDiamonds, normalizeUser } from './gift-queue.js';

const MAX_EVENTS = 80;
const MAX_IDS = 1000;
const MAX_SIGNATURES = 500;
const SIGNATURE_WINDOW_MS = 750;

function eventKey(event = {}) {
  return String(event.eventId ?? event.msgId ?? event.common?.msgId ?? event.messageId ?? event.id ?? '');
}

/** Sidik jari untuk event tanpa id: chat/gift identik dalam jendela singkat dianggap duplikat. */
function signature(event = {}) {
  const user = normalizeUser(event.user ?? event);
  const username = String(event.username ?? user.username ?? '').trim();
  const type = event.type === 'gift'
    ? 'gift'
    : event.type === 'viewer-new' ? 'viewer-new' : 'chat';
  const source = event.source ?? 'tiktok-live';
  if (type === 'viewer-new') return [type, source, username].join('|');
  if (type === 'gift') {
    const gift = event.gift ?? {};
    return [
      type,
      source,
      username,
      String(event.giftName ?? gift.name ?? gift.giftName ?? ''),
      Number(event.diamonds ?? gift.diamondCount ?? 0) || 0,
      Number(event.count ?? event.repeatCount ?? 1) || 1,
    ].join('|');
  }
  return [type, source, username, String(event.comment ?? '').trim()].join('|');
}

export function createLiveEventFeed({
  maxEvents = MAX_EVENTS,
  signatureWindowMs = SIGNATURE_WINDOW_MS,
  now = () => Date.now(),
} = {}) {
  const channels = new Map();
  const seenIds = new Set();
  const idOrder = [];
  const signatures = new Map();

  function bucket(channel) {
    if (!channels.has(channel)) {
      channels.set(channel, {
        events: [],
        nextId: 1,
        stats: { received: 0, chats: 0, gifts: 0, viewerNew: 0, newViewers: 0, diamonds: 0, lastAt: 0 },
      });
    }
    return channels.get(channel);
  }

  function isDuplicate(event, stamp) {
    const id = eventKey(event);
    if (id && seenIds.has(id)) return true;
    const key = signature(event);
    if (stamp - (signatures.get(key) ?? -Infinity) < signatureWindowMs) return true;

    if (id) {
      seenIds.add(id);
      idOrder.push(id);
      if (idOrder.length > MAX_IDS) seenIds.delete(idOrder.shift());
    }
    signatures.set(key, stamp);
    if (signatures.size > MAX_SIGNATURES) {
      for (const [oldKey, oldStamp] of signatures) {
        if (stamp - oldStamp >= signatureWindowMs) signatures.delete(oldKey);
      }
    }
    return false;
  }

  return {
    /**
     * Menerima event chat/gift (tervalidasi maupun format mentah).
     * Mengembalikan item yang tersimpan, atau null baca duplikat/tidak dikenal.
     */
    ingest(event = {}) {
      const type = ['gift', 'chat', 'viewer-new'].includes(event.type) ? event.type : null;
      const channel = String(event.channel ?? 'live');
      const stamp = now();
      if (!type || isDuplicate(event, stamp)) return null;

      const state = bucket(channel);
      const user = normalizeUser(event.user ?? event);
      const username = String(event.username ?? user.username ?? 'viewer');
      const nickname = String(event.nickname ?? user.nickname ?? '');
      const avatar = String(event.avatar ?? user.avatar ?? '');
      const diamonds = Math.max(0, Number(event.diamonds ?? 0) || 0);
      const newViewers = Math.max(0, Number(event.newViewers ?? 0) || 0);
      const item = {
        id: state.nextId++,
        channel,
        type,
        source: event.source ?? 'tiktok-live',
        username,
        nickname,
        avatar,
        comment: type === 'chat' ? String(event.comment ?? '') : '',
        giftName: type === 'gift' ? String(event.giftName ?? 'Gift') : '',
        newViewers: type === 'viewer-new' ? newViewers : 0,
        diamonds,
        tier: type === 'gift' ? coinsFromDiamonds(diamonds) : 0,
        count: Math.max(1, Number(event.count ?? 1) || 1),
        ts: stamp,
      };
      state.events.push(item);
      if (state.events.length > maxEvents) state.events.shift();
      state.stats.received += 1;
      if (type === 'gift') state.stats.gifts += 1;
      else if (type === 'chat') state.stats.chats += 1;
      else state.stats.viewerNew += 1;
      state.stats.newViewers = Math.max(state.stats.newViewers, newViewers);
      state.stats.diamonds += diamonds;
      state.stats.lastAt = stamp;
      return item;
    },

    /** Event dengan id lebih besar dari `since` untuk polling konsol. */
    list(channel = 'live', since = 0) {
      const state = bucket(channel);
      const cursor = Math.max(0, Number(since) || 0);
      const events = state.events.filter((item) => item.id > cursor);
      return {
        channel: String(channel),
        events,
        cursor: events.at(-1)?.id ?? cursor,
        buffered: state.events.length,
        stats: { ...state.stats },
      };
    },

    reset(channel = 'live') {
      channels.delete(String(channel));
    },
  };
}
