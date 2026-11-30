/**
 * Jembatan opsional ke TikTok LIVE via `tiktok-live-connector`.
 *
 * PROYEK TIDAK RESMI / reverse-engineering, berlisensi AGPL-3.0-only. TikTok
 * dapat mengubah protokol tanpa pemberitahuan. Konektor hanya dipakai untuk
 * membaca chat & gift; tidak ada auto-DM dan bukan API resmi TikTok.
 *
 * Manager dinamis: startLive()/stopLive() bisa dipanggil dari konsol tanpa
 * restart proses. Tanpa startLive() (atau env lama), modul ini tidak aktif dan
 * aplikasi tetap memakai konsol simulasi.
 */

import { normalizeUser } from './gift-queue.js';

const RECONNECT_BASE_MS = 5000;
const RECONNECT_MAX_MS = 30000;
const RECONNECT_JITTER_MS = 500;
const USERNAME_PATTERN = /^[A-Za-z0-9_.]{1,32}$/;

/** Delay reconnect: 5s → 10s → 20s → maks 30s, plus jitter kecil. */
export function reconnectDelayForAttempt(attempt, random = Math.random) {
  const index = Math.max(0, Number(attempt) || 0);
  const base = Math.min(RECONNECT_MAX_MS, RECONNECT_BASE_MS * 2 ** index);
  const sample = Number(random()) || 0;
  const jitter = Math.max(0, Math.min(
    RECONNECT_JITTER_MS,
    Math.floor(sample * (RECONNECT_JITTER_MS + 1)),
  ));
  return base + jitter;
}

function normalizeUsername(value) {
  const clean = String(value ?? '').trim().replace(/^@+/, '');
  return USERNAME_PATTERN.test(clean) ? clean : '';
}

/** Protobuf v3 menyimpan msgId di `common`, legacy di root. */
export function eventIdOf(event = {}) {
  return String(event.msgId ?? event.common?.msgId ?? event.eventId ?? event.id ?? '');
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
    eventId: eventIdOf(event),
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
    eventId: eventIdOf(event),
    ...asUser(event),
    giftName,
    diamonds: perGift * count,
    count,
  };
}

/** signApiKey tidak boleh bocor lewat log/error, termasuk bila di-echo connector. */
function redact(value, secret) {
  let text = String(value ?? '');
  const candidates = [secret, secret && encodeURIComponent(secret)].filter(Boolean);
  for (const candidate of candidates) text = text.split(candidate).join('[redacted]');
  return text;
}

function writeLog(logger, level, message, secret) {
  const safe = redact(message, secret);
  try {
    logger?.[level]?.(safe);
  } catch {
    // Logger gagal tidak boleh memutus koneksi.
  }
}

function idleStatus(reason = 'belum dimulai') {
  return {
    enabled: false,
    connected: false,
    username: '',
    roomId: null,
    reason,
    lastEventAt: null,
    eventCount: 0,
  };
}

async function safeDisconnect(connection, logger, secret) {
  try {
    await connection?.disconnect?.();
  } catch (error) {
    writeLog(logger, 'warn', `[tiktok-live] gagal disconnect: ${error?.message ?? error}`, secret);
  }
}

let defaultLoadConnector = () => import('tiktok-live-connector');

/**
 * Factory dipakai oleh manager modul dan oleh test. Semua efek samping bisa
 * di-inject: loader connector, logger, jam, jitter, dan timer reconnect.
 */
export function createLiveManager({
  loadConnector = (...args) => defaultLoadConnector(...args),
  logger = console,
  now = () => new Date().toISOString(),
  random = Math.random,
  setTimeoutFn = setTimeout,
  clearTimeoutFn = clearTimeout,
} = {}) {
  let status = idleStatus();
  let generation = 0;
  let active = null;
  let reconnectTimer = null;
  let fallbackOnEvent = () => {};

  const snapshot = () => ({ ...status });

  function isCurrent(session) {
    return Boolean(active && active === session && session.generation === generation && !session.stopped);
  }

  function cancelReconnect() {
    if (!reconnectTimer) return;
    try {
      clearTimeoutFn(reconnectTimer);
    } catch {
      // Timer sudah terbakar.
    }
    reconnectTimer = null;
  }

  function teardown(reason) {
    generation += 1;
    cancelReconnect();
    const previous = active;
    active = null;
    if (previous) previous.stopped = true;
    if (previous?.connection) void safeDisconnect(previous.connection, previous.logger, previous.signApiKey);
    if (reason !== undefined) {
      status = { ...status, enabled: false, connected: false, roomId: null, reason };
    }
    return previous;
  }

  function mark(patch) {
    status = { ...status, ...patch };
  }

  function recordEvent() {
    status = {
      ...status,
      lastEventAt: now(),
      eventCount: Number(status.eventCount || 0) + 1,
    };
  }

  function scheduleReconnect(session) {
    if (reconnectTimer || !isCurrent(session)) return;
    const delay = reconnectDelayForAttempt(session.attempt, random);
    session.attempt += 1;
    reconnectTimer = setTimeoutFn(() => {
      reconnectTimer = null;
      if (!isCurrent(session)) return;
      void connect(session);
    }, delay);
    reconnectTimer?.unref?.();
  }

  function register(connection, session, webcastEvents = {}, controlEvents = {}) {
    connection.on?.(webcastEvents.CHAT ?? 'chat', (event = {}) => {
      if (!isCurrent(session)) return;
      const payload = normalizeChatEvent({ ...event, channel: session.channel });
      if (!payload) return;
      recordEvent();
      try {
        session.onEvent?.(payload);
      } catch (error) {
        writeLog(session.logger, 'warn', `[tiktok-live] onEvent chat gagal: ${error?.message ?? error}`, session.signApiKey);
      }
    });

    connection.on?.(webcastEvents.GIFT ?? 'gift', (event = {}) => {
      if (!isCurrent(session)) return;
      const payload = normalizeGiftEvent({ ...event, channel: session.channel });
      if (!payload) return;
      recordEvent();
      try {
        session.onEvent?.(payload);
      } catch (error) {
        writeLog(session.logger, 'warn', `[tiktok-live] onEvent gift gagal: ${error?.message ?? error}`, session.signApiKey);
      }
    });

    connection.on?.(controlEvents.ERROR ?? 'error', ({ info, exception } = {}) => {
      if (!isCurrent(session)) return;
      const detail = redact(info ?? exception?.message ?? 'tanpa detail', session.signApiKey);
      writeLog(session.logger, 'warn', `[tiktok-live] error: ${detail}`, session.signApiKey);
    });

    connection.on?.(controlEvents.DISCONNECTED ?? 'disconnected', () => {
      if (!isCurrent(session)) return;
      mark({ connected: false, reason: 'terputus' });
      scheduleReconnect(session);
    });
  }

  async function connect(session) {
    if (!isCurrent(session)) return;
    try {
      if (session.connection) await safeDisconnect(session.connection, session.logger, session.signApiKey);
      if (!isCurrent(session)) return;

      const { TikTokLiveConnection, WebcastEvent = {}, ControlEvent = {} } = session.connector ?? {};
      if (typeof TikTokLiveConnection !== 'function') {
        throw new Error('connector tidak menyediakan TikTokLiveConnection');
      }

      const options = { enableExtendedGiftInfo: true };
      if (session.signApiKey) options.signApiKey = session.signApiKey;

      const connection = new TikTokLiveConnection(session.username, options);
      session.connection = connection;
      register(connection, session, WebcastEvent, ControlEvent);

      const state = await connection.connect();
      if (!isCurrent(session)) return;
      session.attempt = 0;
      mark({
        enabled: true,
        connected: true,
        username: session.username,
        roomId: state?.roomId ?? null,
        reason: 'terhubung',
      });
      const room = state?.roomId ?? '-';
      writeLog(session.logger, 'log', `[tiktok-live] terhubung ke @${session.username} (room ${room})`, session.signApiKey);
    } catch (error) {
      if (!isCurrent(session)) return;
      const detail = redact(error?.message ?? error, session.signApiKey) || 'gagal terhubung';
      mark({ enabled: true, connected: false, username: session.username, reason: detail });
      writeLog(session.logger, 'warn', `[tiktok-live] gagal terhubung: ${detail}`, session.signApiKey);
      scheduleReconnect(session);
    }
  }

  async function begin(session) {
    try {
      session.connector = await loadConnector();
      if (!isCurrent(session)) return snapshot();
      await connect(session);
    } catch (error) {
      if (!isCurrent(session)) return snapshot();
      const detail = redact(error?.message ?? error, session.signApiKey)
        || 'paket tiktok-live-connector belum terinstall';
      mark({ enabled: false, connected: false, reason: detail });
      writeLog(session.logger, 'error', `[tiktok-live] connector tidak tersedia: ${detail}`, session.signApiKey);
    }
    return snapshot();
  }

  function makeHandle(session, ready, username) {
    return {
      enabled: Boolean(session),
      username,
      ready,
      get connected() {
        return Boolean(session && isCurrent(session) && status.connected);
      },
      get status() {
        return snapshot();
      },
      stop() {
        if (!session || !isCurrent(session)) return snapshot();
        return stop('dihentikan');
      },
    };
  }

  function start({
    username,
    channel = 'live',
    signApiKey = '',
    onEvent,
    logger: sessionLogger = logger,
  } = {}) {
    const clean = normalizeUsername(username);
    if (!clean) {
      teardown();
      status = { ...idleStatus('username tidak valid') };
      const ready = Promise.resolve(snapshot());
      return makeHandle(null, ready, '');
    }

    // startLive mengganti koneksi lama: batalkan reconnect dan disconnect dulu.
    teardown();
    const session = {
      generation,
      username: clean,
      channel: String(channel ?? 'live'),
      signApiKey: typeof signApiKey === 'string' ? signApiKey : '',
      onEvent: typeof onEvent === 'function' ? onEvent : fallbackOnEvent,
      logger: sessionLogger,
      connector: null,
      connection: null,
      attempt: 0,
      stopped: false,
    };
    active = session;
    status = {
      ...idleStatus('menghubungkan'),
      enabled: true,
      username: clean,
    };
    return makeHandle(session, begin(session), clean);
  }

  function stop(reason = 'dihentikan') {
    teardown(reason);
    return snapshot();
  }

  function setIdle(reason) {
    teardown();
    status = { ...idleStatus(reason) };
    return makeHandle(null, Promise.resolve(snapshot()), '');
  }

  return {
    start,
    stop,
    getStatus: snapshot,
    setIdle,
    setEventHandler(handler) {
      fallbackOnEvent = typeof handler === 'function' ? handler : () => {};
    },
  };
}

let moduleLogger = console;

/** Loader/logger bisa diganti test tanpa mengubah modul connector asli. */
export function setLiveConnectorLoader(loader) {
  const previous = defaultLoadConnector;
  defaultLoadConnector = typeof loader === 'function'
    ? loader
    : () => import('tiktok-live-connector');
  return previous;
}

export function setLiveLogger(logger) {
  const previous = moduleLogger;
  moduleLogger = logger ?? console;
  return previous;
}

const manager = createLiveManager({
  loadConnector: (...args) => defaultLoadConnector(...args),
  logger: {
    log: (...args) => moduleLogger.log(...args),
    warn: (...args) => moduleLogger.warn(...args),
    error: (...args) => moduleLogger.error(...args),
  },
});

/** API/konsol memakai ini. Handle disimpan pemanggil bila perlu di-stop. */
export function startLive(options = {}) {
  return manager.start(options);
}

export function stopLive() {
  return manager.stop();
}

export function getLiveStatus() {
  return manager.getStatus();
}

export function setLiveEventHandler(handler) {
  manager.setEventHandler(handler);
}

/** Kompatibilitas boot lama berbasis environment. */
export async function startTikTokLive({
  channel = 'live',
  onEvent = () => {},
  logger = console,
} = {}) {
  const enabled = process.env.TIKTOK_LIVE_ENABLED === '1';
  const username = String(process.env.TIKTOK_USERNAME ?? '').trim().replace(/^@/, '');
  if (!enabled || !username) {
    return manager.setIdle(!enabled ? 'TIKTOK_LIVE_ENABLED tidak diset' : 'TIKTOK_USERNAME kosong');
  }
  return manager.start({
    username,
    channel,
    signApiKey: process.env.TIKTOK_SIGN_API_KEY ?? '',
    onEvent,
    logger,
  });
}
