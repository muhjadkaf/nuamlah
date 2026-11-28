/**
 * Paket koin yang dijelaskan pada papan LIVE.
 *
 * Ini adalah label simulasi untuk bus kontrol: tidak ada pembayaran, auto-DM,
 * atau integrasi gift TikTok. Harga tetap dikonfirmasi lewat DM viewer.
 */
export const COIN_TIERS = Object.freeze([
  {
    coins: 1,
    title: 'Botol spray',
    detail: '1 botol parfum spray · merk @username',
    effect: 'sparkle',
  },
  {
    coins: 2,
    title: 'Logo dalam botol',
    detail: 'Foto @username jadi logo di dalam botol',
    effect: 'sparkle',
  },
  {
    coins: 5,
    title: 'Pilih bentuk botol',
    detail: 'Dilayani pilih bentuk · puluhan varian',
    effect: 'scan',
  },
  {
    coins: 10,
    title: 'Kostum botol custom',
    detail: '100 tipe botol · logo + nama custom',
    effect: 'premium',
  },
  {
    coins: 20,
    title: 'Aroma khusus',
    detail: 'Konsultasi & racikan dari katalog + robot',
    effect: 'analyze',
  },
]);

export function findCoinTier(value) {
  const coins = Number(value);
  return COIN_TIERS.find((tier) => tier.coins === coins) ?? null;
}
