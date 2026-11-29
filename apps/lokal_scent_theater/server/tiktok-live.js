/**
 * Jembatan opsional ke TikTok LIVE via `tiktok-live-connector`.
 *
 * PROYEK TIDAK RESMI / reverse-engineering, berlisensi AGPL-3.0-only. TikTok
 * dapat mengubah protokol tanpa pemberitahuan. Tanpa TIKTOK_LIVE_ENABLED=1 dan
 * TIKTOK_USERNAME, modul ini tidak melakukan apa pun dan aplikasi tetap memakai
 * konsol simulasi.
 */

import { normalizeUser } from './gift-queue.js';

const RECONNECT_DELAY = 5000;
let liveStatus = { enabled: false, connected: false, reason: 'belum dimulai' };

export function getLiveStatus() {
  return { ...liveStatus };
}

function asUser(event = {}) {
  if (event.user) return normalizeUser(event.user);
  // Format legacy hasil `simplifyObject` memindahkan atribut user ke root event.
  return normalizeUser({
    idStr: event.userId,
    displayId: event.uniqueId,
    nickname: event.nickname,
    profilePictureUrl: event.profilePictureUrl,
  });
}

/** Chat event → payload bus. Mengembalikan null bila bukan chat yang valid. */
export function normalizeChatEvent(event = {}) {
  const comment = String(event.content ?? event.comment ?? '').trim();
  if (!comment) return null;
  return {
    type: 'chat',
    channel: event.channel ?? 'live',
    eventId: String(event.msgId ?? event.eventId ?? event.id ?? ''),
    ...asUser(event),
    comment,
  };
}

/**
 * Gift event → payload antrian. Streak tipe 1 hanya dihitung saat repeatEnd,
 * supaya tidak double count. Kompatibel dengan event protobuf v3 dan legacy.
 */
export function normalizeGiftEvent(event = {}) {
  const gift = event.gift ?? event.giftDetails ?? {};
  const details = event.extendedGiftInfo ?? {};
  const giftType = Number(gift.type ?? gift.giftType ?? event.giftType ?? 0);
  const repeatEnd = event.repeatEnd === true || Number(event.repeatEnd) === 1;
  if (giftType === 1 && !repeatEnd) return null;

  const count = Math.max(1, Number(event.repeatCount ?? gift.repeat_count ?? 1) || 1);
  const perGift = Math.max(0, Number(
    gift.diamondCount ?? gift.diamond_count ?? gift.cost ?? details.diamondCount ?? event.diamondCount ?? 0,
  ) || 0);
  const giftName = String(
    gift.name ?? gift.giftName ?? details.name ?? `Gift ${event.giftId ?? gift.id ?? ''}`,
  ).trim() || 'Gift';

  return {
    type: 'gift',
    channel: event.channel ?? 'live',
    eventId: String(event.msgId ?? event.eventId ?? event.id ?? ''),
    ...asUser(event),
    giftName,
    diamonds: perGift * count,
    count,
  };
}

export async function startTikTokLive({ channel = 'live', onEvent = () => {}, logger = console } = {}) {
  const enabled = process.env.TIKTOK_LIVE_ENABLED === '1';
  const username = (process.env.TIKTOK_USERNAME ?? '').trim().replace(/^@/, '');
  if (!enabled || !username) {
    liveStatus = {
      enabled: false,
      connected: false,
      reason: !enabled ? 'TIKTOK_LIVE_ENABLED tidak diset' : 'TIKTOK_USERNAME kosong',
    };
    return {
      enabled: false,
      reason: liveStatus.reason,
      stop() {},
    };
  }

  let connector;
  try {
    connector = await import('tiktok-live-connector');
  } catch (error) {
    logger.error('[tiktok-live] paket tidak tersedia:', error.message);
    liveStatus = { enabled: false, connected: false, reason: 'paket tiktok-live-connector belum terinstall' };
    return { enabled: false, reason: liveStatus.reason, stop() {} };
  }

  const { TikTokLiveConnection, WebcastEvent, ControlEvent } = connector;
  const options = { enableExtendedGiftInfo: true };
  const signApiKey = (process.env.TIKTOK_SIGN_API_KEY ?? '').trim();
  if (signApiKey) options.signApiKey = signApiKey;

  let connection = null;
  let stopped = false;
  let reconnectTimer = null;
  liveStatus = { enabled: true, connected: false, username, reason: 'menghubungkan' };

  function register(instance) {
    instance.on(WebcastEvent.CHAT, (event) => {
      const payload = normalizeChatEvent({ ...event, channel });
      if (payload) onEvent(payload);
    });

    instance.on(WebcastEvent.GIFT, (event) => {
      const payload = normalizeGiftEvent({ ...event, channel });
      if (payload) onEvent(payload);
    });

    instance.on(ControlEvent.ERROR, ({ info, exception } = {}) => {
      logger.warn('[tiktok-live] error:', info ?? exception?.message ?? 'tanpa detail');
    });

    instance.on(ControlEvent.DISCONNECTED, () => {
      liveStatus = { ...liveStatus, connected: false, reason: 'terputus' };
      if (!stopped) scheduleReconnect();
    });
  }

  function scheduleReconnect() {
    if (reconnectTimer || stopped) return;
    reconnectTimer = setTimeout(() => {
      reconnectTimer = null;
      void connect();
    }, RECONNECT_DELAY);
    reconnectTimer.unref?.();
  }

  async function connect() {
    try {
      await connection?.disconnect();
      connection = new TikTokLiveConnection(username, options);
      register(connection);
      const state = await connection.connect();
      liveStatus = { enabled: true, connected: true, username, roomId: state.roomId };
      logger.log(`[tiktok-live] terhubung ke @${username} (room ${state.roomId})`);
    } catch (error) {
      liveStatus = { enabled: true, connected: false, username, reason: error.message };
      logger.warn('[tiktok-live] gagal terhubung:', error.message);
      scheduleReconnect();
    }
  }

  void connect();

  return {
    enabled: true,
    username,
    get connected() { return Boolean(connection?.isConnected); },
    stop() {
      stopped = true;
      liveStatus = { ...liveStatus, connected: false, reason: 'dihentikan' };
      if (reconnectTimer) clearTimeout(reconnectTimer);
      void connection?.disconnect();
    },
  };
}
