/**
 * State machine sesi viewer, mengikuti dokumentasi LIVE:
 * Idle → ProductShown → WaitingChoice → Mixing → QuoteReady → DMCaptured.
 * Satu userId hanya punya satu sesi aktif; TTL 60 detik, +15 detik per interaksi.
 */

import { isQuoteIntent, matchProducts, parseChoice } from './matcher.js';

export const STATES = Object.freeze({
  IDLE: 'idle',
  PRODUCT: 'product',
  CHOICE: 'choice',
  MIXING: 'mixing',
  QUOTE: 'quote',
  DM: 'dm',
});

export const SCENES = Object.freeze({
  [STATES.IDLE]: 'boot',
  [STATES.PRODUCT]: 'scan',
  [STATES.CHOICE]: 'scan',
  [STATES.MIXING]: 'mix',
  [STATES.QUOTE]: 'result',
  [STATES.DM]: 'result',
});

export function createStore({ ttlMs = 60_000, extendMs = 15_000, now = () => Date.now() } = {}) {
  return { sessions: new Map(), ttlMs, extendMs, now };
}

function touch(store, session, fresh = false) {
  session.expireAt = fresh
    ? store.now() + store.ttlMs
    : Math.max(session.expireAt ?? 0, store.now() + store.extendMs);
  return session;
}

function sessionView(session) {
  if (!session) return null;
  return {
    userId: session.userId,
    state: session.state,
    scene: SCENES[session.state] ?? 'boot',
    candidates: session.candidates.map(({ product, score }) => ({ id: product.id, name: product.name, score })),
    selected: session.selected?.id ?? null,
    variant: session.variant,
    theme: session.theme?.theme ?? null,
    cta: session.theme?.cta ?? null,
    expireAt: session.expireAt,
  };
}

export function expireSessions(store) {
  const now = store.now();
  for (const [userId, session] of store.sessions) {
    if (now >= session.expireAt) store.sessions.delete(userId);
  }
}

export function submitChat(store, { userId, comment, products = [], themes = [] }) {
  if (!userId || !comment) return { ok: false, reason: 'missing', session: null };
  expireSessions(store);
  let session = store.sessions.get(userId);
  const choice = parseChoice(comment);

  if (isQuoteIntent(comment)) {
    const fresh = !session;
    if (!session) session = { userId, state: STATES.IDLE, candidates: [], selected: null, variant: null, theme: null };
    session.state = STATES.DM;
    store.sessions.set(userId, touch(store, session, fresh));
    return { ok: true, kind: 'dm', scene: 'result', session: sessionView(session) };
  }

  if (session && session.state === STATES.CHOICE && choice && session.candidates[choice - 1]) {
    session.selected = session.candidates[choice - 1].product;
    session.variant = session.selected.variants?.[0] ?? 'EDT';
    session.state = STATES.MIXING;
    store.sessions.set(userId, touch(store, session));
    return {
      ok: true,
      kind: 'choice',
      scene: 'mix',
      product: session.selected,
      variant: session.variant,
      session: sessionView(session),
    };
  }

  const { theme, candidates } = matchProducts(comment, products, themes);
  if (!candidates.length) {
    if (session) session.state = STATES.IDLE;
    return {
      ok: false,
      reason: 'no-match',
      scene: 'boot',
      theme,
      candidates: [],
      session: sessionView(session),
    };
  }

  session = {
    userId,
    state: STATES.CHOICE,
    candidates,
    selected: null,
    variant: null,
    theme,
    expireAt: 0,
  };
  store.sessions.set(userId, touch(store, session, true));
  return {
    ok: true,
    kind: 'match',
    scene: 'scan',
    theme,
    candidates: candidates.map(({ product, score }) => ({ product, id: product.id, name: product.name, score })),
    prompt: 'Komentar 1 / 2 / 3 untuk pilih botolnya',
    session: sessionView(session),
  };
}

export function completeMix(store, userId) {
  const session = store.sessions.get(userId);
  if (!session || session.state !== STATES.MIXING) return { ok: false, reason: 'not-mixing' };
  session.state = STATES.QUOTE;
  store.sessions.set(userId, touch(store, session));
  return {
    ok: true,
    scene: 'result',
    product: session.selected,
    variant: session.variant,
    cta: session.theme?.cta ?? 'QUOTE',
    session: sessionView(session),
  };
}

export function setVariant(store, userId, variant) {
  const session = store.sessions.get(userId);
  if (!session || !variant) return { ok: false, reason: 'no-session' };
  session.variant = variant;
  store.sessions.set(userId, touch(store, session));
  return { ok: true, variant, session: sessionView(session) };
}

export function getSession(store, userId) {
  expireSessions(store);
  return sessionView(store.sessions.get(userId));
}
