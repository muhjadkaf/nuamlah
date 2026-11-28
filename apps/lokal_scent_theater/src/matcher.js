/**
 * Matcher ringan untuk komentar LIVE.
 * Prioritas: theme alias → product alias → nama produk → fuzzy (Levenshtein ≤ 2).
 * Maksimal tiga kandidat, sesuai dokumentasi interaksi LIVE Alkaff.
 */

export function normalize(text) {
  return String(text ?? '')
    .toLowerCase()
    .replace(/[^a-z0-9\s]/g, ' ')
    .replace(/\s+/g, ' ')
    .trim();
}

export function levenshtein(a, b) {
  if (a === b) return 0;
  if (!a.length) return b.length;
  if (!b.length) return a.length;
  let previous = Array.from({ length: b.length + 1 }, (_, index) => index);
  for (let i = 1; i <= a.length; i += 1) {
    const current = [i];
    for (let j = 1; j <= b.length; j += 1) {
      const cost = a[i - 1] === b[j - 1] ? 0 : 1;
      current[j] = Math.min(current[j - 1] + 1, previous[j] + 1, previous[j - 1] + cost);
    }
    previous = current;
  }
  return previous[b.length];
}

function fuzzyScore(query, product) {
  const haystack = [product.name, product.fullName, product.brand, ...(product.aliases ?? [])]
    .map(normalize)
    .join(' ');
  const words = query.split(' ').filter((word) => word.length >= 4);
  if (!words.length) return 0;
  const tokens = haystack.split(' ').filter((word) => word.length >= 4);
  let best = 0;
  for (const word of words) {
    for (const token of tokens) {
      const distance = levenshtein(word, token);
      const tolerance = word.length >= 6 ? 2 : 1;
      if (distance <= tolerance) best = Math.max(best, 45 - distance * 8);
    }
  }
  return best;
}

function scoreProduct(query, product) {
  const aliases = (product.aliases ?? []).map(normalize);
  if (aliases.includes(query)) return 95;
  if (aliases.some((alias) => alias.length >= 3 && alias.split(' ').every((word) => query.includes(word)))) return 86;
  const fullName = normalize(product.fullName ?? product.name);
  if (fullName === query) return 92;
  if (fullName.includes(query) && query.length >= 3) return 70;
  if (aliases.some((alias) => query.includes(alias) && alias.length >= 3)) return 66;
  return fuzzyScore(query, product);
}

export function findTheme(query, themes = []) {
  const normalized = normalize(query);
  if (!normalized) return null;
  const match = themes.find((theme) =>
    [theme.keyword, ...(theme.aliases ?? [])]
      .map(normalize)
      .some((alias) => alias === normalized || (alias.length >= 4 && normalized.includes(alias))),
  );
  return match ?? null;
}

/**
 * @returns {{query: string, theme: object|null, candidates: Array<{product: object, score: number}>}}
 */
export function matchProducts(comment, products = [], themes = [], limit = 3) {
  const query = normalize(comment);
  const theme = findTheme(query, themes);
  const byId = new Map(products.map((product) => [product.id, product]));
  const scored = [];

  if (theme) {
    theme.products.forEach((id, index) => {
      const product = byId.get(id);
      if (product) scored.push({ product, score: 100 - index });
    });
  }

  for (const product of products) {
    const score = scoreProduct(query, product);
    if (score > 0) scored.push({ product, score });
  }

  const seen = new Set();
  const candidates = scored
    .sort((a, b) => b.score - a.score)
    .filter(({ product }) => {
      if (seen.has(product.id)) return false;
      seen.add(product.id);
      return true;
    })
    .slice(0, limit);

  return { query, theme, candidates };
}

export function parseChoice(comment) {
  const text = normalize(comment);
  const direct = text.match(/^(?:pilih|nomor|no|opsi)?\s*([123])(?:\s|$)/);
  return direct ? Number(direct[1]) : null;
}

export function isQuoteIntent(comment) {
  return /\b(quote|QUOTE|quo)\b/i.test(String(comment ?? '')) && !/^(?:pilih|no)\s/i.test(String(comment ?? ''));
}
