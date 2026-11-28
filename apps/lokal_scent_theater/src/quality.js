/**
 * Profil kualitas render.
 *
 * Default "auto" tetap memakai tampilan penuh (`high`) pada PC yang mampu,
 * supaya penonton tidak melihat penurunan kualitas. `low`/`medium` hanya dipilih
 * otomatis pada perangkat sangat lemah, atau bisa dipaksa lewat
 * `?quality=low|medium|high|ultra`.
 */
export const QUALITY_PRESETS = Object.freeze({
  low: Object.freeze({
    pixelRatio: 1,
    fps: 30,
    shadows: false,
    shadowMap: 512,
    particles: 90,
    drops: 20,
    transmission: false,
    hdri: false,
    models: false,
  }),
  medium: Object.freeze({
    pixelRatio: 1.5,
    fps: 45,
    shadows: true,
    shadowMap: 512,
    particles: 200,
    drops: 36,
    transmission: true,
    hdri: true,
    models: true,
  }),
  high: Object.freeze({
    pixelRatio: 1.8,
    fps: 60,
    shadows: true,
    shadowMap: 1024,
    particles: 260,
    drops: 48,
    transmission: true,
    hdri: true,
    models: true,
  }),
  ultra: Object.freeze({
    pixelRatio: 2,
    fps: 60,
    shadows: true,
    shadowMap: 2048,
    particles: 320,
    drops: 64,
    transmission: true,
    hdri: true,
    models: true,
  }),
});

export function resolveQuality(requested = 'auto', env = {}) {
  if (Object.hasOwn(QUALITY_PRESETS, requested)) return requested;
  const cores = Number(env.hardwareConcurrency ?? 8);
  const memory = Number(env.deviceMemory ?? 8);
  if (cores <= 2 || memory <= 2) return 'low';
  if (cores <= 4 || memory <= 4) return 'medium';
  return 'high';
}
