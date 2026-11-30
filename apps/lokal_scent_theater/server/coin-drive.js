/**
 * Coin Drive — akuisisi penonton baru untuk theater LOKAL.
 *
 * Koin/diamonds adalah label SIMULASI, bukan konversi TikTok resmi dan bukan
 * pembayaran. Tidak ada auto-DM: semua CTA tetap dimulai oleh viewer.
 * State disimpan in-memory per channel.
 */

import { coinsFromDiamonds, normalizeUser } from './gift-queue.js';

export const PROMPT_KINDS = Object.freeze(['welcome', 'coinPrompt', 'thankYou', 'goal']);

const DEFAULT_GOAL = 50;
const DEFAULT_COOLDOWN_MS = 45_000;

function usernameOf(value) {
  if (typeof value === 'string') {
    return value.trim().replace(/^@+/, '') || 'viewer';
  }
  const user = normalizeUser(value ?? {});
  return String(user.username ?? 'viewer').trim().replace(/^@+/, '') || 'viewer';
}

function tierOf(tier, diamonds) {
  const explicit = Number(tier);
  if (Number.isFinite(explicit) && explicit > 0) return Math.floor(explicit);
  return coinsFromDiamonds(diamonds);
}

export function formatCoinPrompt(kind, {
  username = 'viewer',
  tier = 1,
  progress = 0,
  goal = DEFAULT_GOAL,
} = {}) {
  switch (kind) {
    case 'welcome':
      return `Halo @${username}! Kirim 1/2/5/10/20 koin untuk bantu isi rak parfum.`;
    case 'thankYou':
      return `Makasih @${username}! ${tier} koin masuk. Botol kamu masuk rak terisi.`;
    case 'goal':
      return `Rak penuh! ${goal} koin terkumpul. Koin berikutnya jadi mode showcase.`;
    case 'coinPrompt':
    default:
      return `Rak ${progress}/${goal} terisi. Kirim koin 1 untuk preview botol #12, atau 5 koin untuk pilih bentuk.`;
  }
}

export function createCoinDrive({
  goal = DEFAULT_GOAL,
  promptCooldownMs = DEFAULT_COOLDOWN_MS,
  now = () => Date.now(),
} = {}) {
  const numericGoal = Number(goal);
  const targetGoal = Number.isFinite(numericGoal) ? Math.max(0, Math.floor(numericGoal)) : DEFAULT_GOAL;
  const numericCooldown = Number(promptCooldownMs);
  const cooldownMs = Number.isFinite(numericCooldown)
    ? Math.max(0, numericCooldown)
    : DEFAULT_COOLDOWN_MS;
  const channels = new Map();

  function bucket(channel) {
    const key = String(channel ?? 'live');
    if (!channels.has(key)) {
      channels.set(key, {
        progress: 0,
        viewers: new Set(),
        coinsByUser: new Map(),
        lastTierByUser: new Map(),
        cooldowns: new Map(),
        welcomed: new Set(),
        updatedAt: now(),
      });
    }
    return channels.get(key);
  }

  return {
    /** Chat pertama dari username mencatat viewer baru; berikutnya tidak. */
    observeChat(channel, user) {
      const state = bucket(channel);
      const username = usernameOf(user);
      const isNew = !state.viewers.has(username);
      if (isNew) {
        state.viewers.add(username);
        state.updatedAt = now();
      }
      return { isNew, username, newViewers: state.viewers.size };
    },

    /** Koin masuk (cap untuk progress), leaderboard memakai total asli per user. */
    recordGift(channel, entry = {}) {
      const state = bucket(channel);
      const username = usernameOf(entry.username ?? entry.user ?? entry);
      const tier = tierOf(entry.tier ?? entry.coins, entry.diamonds);
      const previous = state.progress;
      state.progress = Math.min(targetGoal, previous + tier);
      state.coinsByUser.set(username, (state.coinsByUser.get(username) ?? 0) + tier);
      state.lastTierByUser.set(username, tier);
      state.updatedAt = now();
      return {
        username,
        tier,
        added: tier,
        progress: state.progress,
        capped: state.progress === previous && previous >= targetGoal,
      };
    },

    state(channel) {
      const state = bucket(channel);
      const leaderboard = [...state.coinsByUser]
        .map(([user, coins]) => ({ username: user, coins }))
        .sort((a, b) => b.coins - a.coins || a.username.localeCompare(b.username))
        .slice(0, 5)
        .map((item, index) => ({ ...item, rank: index + 1 }));
      return {
        channel: String(channel ?? 'live'),
        goal: targetGoal,
        progress: state.progress,
        percent: targetGoal === 0 ? 0 : Math.min(100, Math.round((state.progress / targetGoal) * 100)),
        leaderboard,
        newViewers: state.viewers.size,
        prompt: formatCoinPrompt('coinPrompt', { progress: state.progress, goal: targetGoal }),
        updatedAt: state.updatedAt,
      };
    },

    /**
     * Cooldown 45 detik per username+kind. Sapaan welcome hanya sekali.
     * Cooldown TIDAK memotong koin yang sudah masuk lewat recordGift().
     */
    prompt(channel, options = {}) {
      const state = bucket(channel);
      const username = usernameOf(options.username ?? 'viewer');
      const kind = PROMPT_KINDS.includes(options.kind) ? options.kind : 'coinPrompt';
      const lastTier = state.lastTierByUser.get(username) ?? 1;
      const tier = options.tier !== undefined ? tierOf(options.tier, lastTier) : lastTier;
      const stamp = now();
      const key = `${username}|${kind}`;
      const last = state.cooldowns.get(key);
      const alreadyWelcomed = kind === 'welcome' && state.welcomed.has(username);

      if (alreadyWelcomed || (last !== undefined && stamp - last < cooldownMs)) {
        return {
          allowed: false,
          reason: 'cooldown',
          kind,
          username,
          prompt: null,
          command: null,
        };
      }

      state.cooldowns.set(key, stamp);
      if (kind === 'welcome') state.welcomed.add(username);
      const text = formatCoinPrompt(kind, {
        username,
        tier,
        progress: state.progress,
        goal: targetGoal,
      });
      return {
        allowed: true,
        kind,
        username,
        prompt: text,
        command: {
          command: 'engagement',
          payload: {
            kind,
            username,
            text,
            tier: kind === 'thankYou' ? tier : 1,
            progress: state.progress,
            goal: targetGoal,
          },
        },
      };
    },
  };
}
