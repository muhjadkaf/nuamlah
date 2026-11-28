/** Antrian saweran + normalisasi payload LIVE. Tidak ada pembayaran/auto-DM. */

/** Pemetaan simulasi diamonds TikTok → label koin di papan. Bukan konversi resmi. */
export const COIN_THRESHOLDS = Object.freeze([
  [1000, 20],
  [200, 10],
  [50, 5],
  [10, 2],
  [0, 1],
]);

/** Representative diamonds untuk simulasi dari tombol koin konsol. */
export const DIAMONDS_FOR_COIN = Object.freeze({
  1: 5,
  2: 10,
  5: 50,
  10: 200,
  20: 1000,
});

export function coinsFromDiamonds(diamonds) {
  const value = Math.max(0, Number(diamonds) || 0);
  return COIN_THRESHOLDS.find(([minimum]) => value >= minimum)[1];
}

/** Menerima format protobuf baru maupun payload legacy yang sudah di-flatten. */
export function normalizeUser(user = {}) {
  const pickAvatar = (image) => image?.urlList?.[0] ?? image?.url ?? '';
  return {
    id: String(user.idStr ?? user.userId ?? user.id ?? ''),
    username: String(user.displayId ?? user.uniqueId ?? user.nickname ?? 'viewer'),
    nickname: String(user.nickname ?? user.displayId ?? user.uniqueId ?? ''),
    avatar: pickAvatar(user.avatarLarge)
      || pickAvatar(user.avatarLarger)
      || pickAvatar(user.avatarMedium)
      || pickAvatar(user.avatarThumb)
      || String(user.profilePictureUrl ?? ''),
  };
}

export function createGiftQueueStore() {
  const channels = new Map();

  function bucket(channel) {
    if (!channels.has(channel)) channels.set(channel, { waiting: [], served: [], nextId: 1 });
    return channels.get(channel);
  }

  return {
    enqueue(channel, entry) {
      const state = bucket(channel);
      const item = {
        id: state.nextId++,
        username: entry.username ?? 'viewer',
        nickname: entry.nickname ?? '',
        avatar: entry.avatar ?? '',
        tier: coinsFromDiamonds(entry.diamonds),
        giftName: entry.giftName ?? 'Gift',
        diamonds: Number(entry.diamonds) || 0,
        createdAt: Date.now(),
        status: 'waiting',
      };
      state.waiting.push(item);
      if (state.waiting.length > 100) state.waiting.shift();
      return item;
    },

    list(channel) {
      const state = bucket(channel);
      return {
        queue: state.waiting.slice(),
        served: state.served.slice(-20),
      };
    },

    serve(channel, id) {
      const state = bucket(channel);
      const index = state.waiting.findIndex((item) => item.id === Number(id));
      if (index < 0) return null;
      const [item] = state.waiting.splice(index, 1);
      const served = { ...item, status: 'served', servedAt: Date.now() };
      state.served.push(served);
      if (state.served.length > 20) state.served.shift();
      return served;
    },

    clear(channel) {
      channels.delete(channel);
    },
  };
}
