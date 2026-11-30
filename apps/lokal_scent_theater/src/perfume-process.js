/**
 * SOP peracikan parfum: gabungan piramida atelier Prancis (top/heart/base)
 * dan disiplin maklon modern (batch record, penimbangan, filtrasi, QC).
 *
 * Modul ini sengaja bebas dari Three.js/DOM supaya bisa diuji langsung dan
 * dipakai bersama oleh renderer 3D, konsol, dan kontrak API.
 */

export const PROCESS_FONT = '"Plus Jakarta Sans", Arial, sans-serif';

/** Enam tahap yang terlihat penonton. Durasi total ≈ 12,8 detik. */
export const PROCESS_STAGES = Object.freeze([
  {
    id: 'formula',
    label: 'FORMULA',
    title: 'Lembar Formula Batch',
    detail: 'Top · Heart · Base · Fixatif',
    durationMs: 1500,
  },
  {
    id: 'dose',
    label: 'DOSING',
    title: 'Penimbangan Presisi',
    detail: 'Tetes & gram sesuai resep',
    durationMs: 3000,
  },
  {
    id: 'blend',
    label: 'BLENDING',
    title: 'Pencampuran Konsentrat',
    detail: 'Homogen, suhu terkontrol',
    durationMs: 2400,
  },
  {
    id: 'macerate',
    label: 'MACERATE',
    title: 'Maserasi',
    detail: 'Diamkan, alkali menyatu',
    durationMs: 2000,
  },
  {
    id: 'filter',
    label: 'FILTER',
    title: 'Filtrasi Akhir',
    detail: 'Endapan dipisah, bening',
    durationMs: 1800,
  },
  {
    id: 'qc',
    label: 'QC',
    title: 'Kontrol Mutu',
    detail: 'IFRA · GMP · traceability',
    durationMs: 2100,
  },
]);

export const PROCESS_TOTAL_MS = Object.freeze(
  PROCESS_STAGES.reduce((sum, stage) => sum + stage.durationMs, 0),
);

/** Kode batch singkat untuk dipajang di lembar kerja dan state bus. */
export function makeBatchId(now = Date.now(), seed = Math.random()) {
  const stamp = new Date(now).toISOString().slice(2, 10).replace(/-/g, '');
  const suffix = Math.floor(seed * 0xffff).toString(36).toUpperCase().padStart(3, '0').slice(-3);
  return `LOK-${stamp}-${suffix}`;
}

function firstNote(notes, keys, fallback) {
  for (const key of keys) {
    const value = notes?.[key];
    if (Array.isArray(value) && value.length) return String(value[0]);
    if (typeof value === 'string' && value.trim()) return value.trim();
  }
  return fallback;
}

/**
 * Formula 50 g untuk satu batch demo. Persentase piramida mengikuti praktik
 * perfumery: top cepat menguap, heart sebagai karakter, base sebagai penahan.
 * Fixatif/ethanol ditambahkan supaya totalnya 100% dan bisa ditimbang.
 */
export function buildFormula(product = {}, theme = {}, now = Date.now()) {
  const notes = product.notes ?? theme.notes ?? {};
  const materials = [
    {
      role: 'TOP',
      name: firstNote(notes, ['top', 'head', 'notes'], 'Bergamot'),
      percent: 22,
      grams: 11,
      drops: 22,
      color: '#d9a441',
    },
    {
      role: 'HEART',
      name: firstNote(notes, ['heart', 'middle'], 'Jasmine'),
      percent: 38,
      grams: 19,
      drops: 38,
      color: '#d9647f',
    },
    {
      role: 'BASE',
      name: firstNote(notes, ['base', 'dry'], 'White Musk'),
      percent: 35,
      grams: 17.5,
      drops: 35,
      color: '#7c6035',
    },
    {
      role: 'FIX',
      name: 'Fixatif & Ethanol',
      percent: 5,
      grams: 2.5,
      drops: 5,
      color: '#a9dbe4',
    },
  ];
  const odoo = product.odoo ?? null;
  return {
    batchId: makeBatchId(now),
    product: String(product.name ?? theme.theme ?? ' blends').trim() || 'Parfum LOKAL',
    productId: String(product.id ?? odoo?.defaultCode ?? '').trim() || null,
    variant: String(product.variants?.[0] ?? theme.variant ?? 'EDP').toUpperCase(),
    family: String(product.family ?? theme.family ?? 'Amber').trim(),
    dilution: '20% · EDP',
    standard: 'IFRA · GMP · ISO 22716',
    totalGrams: 50,
    materials,
    provenance: odoo ? {
      defaultCode: String(odoo.defaultCode ?? ''),
      model: String(odoo.model ?? 'product.product'),
      source: String(odoo.source ?? 'Odoo'),
      sourceType: String(odoo.sourceType ?? 'odoo_import_snapshot'),
      notesAreIllustrative: odoo.notesAreIllustrative !== false,
    } : null,
    createdAt: new Date(now).toISOString(),
  };
}

/** Kembali ke tahap ke-i beserta waktu mulai dan progres 0–1. */
export function stageAt(elapsedMs) {
  const time = Math.max(0, Number(elapsedMs) || 0);
  let start = 0;
  for (let index = 0; index < PROCESS_STAGES.length; index += 1) {
    const stage = PROCESS_STAGES[index];
    if (time < start + stage.durationMs || index === PROCESS_STAGES.length - 1) {
      return {
        index,
        stage,
        start,
        progress: Math.min(1, (time - start) / stage.durationMs),
      };
    }
    start += stage.durationMs;
  }
  return { index: 0, stage: PROCESS_STAGES[0], start: 0, progress: 0 };
}

function panel(ctx, w, h) {
  const gradient = ctx.createLinearGradient(0, 0, w, h);
  gradient.addColorStop(0, '#07171a');
  gradient.addColorStop(1, '#030a0d');
  ctx.fillStyle = gradient;
  ctx.fillRect(0, 0, w, h);
  ctx.fillStyle = 'rgba(120, 214, 197, 0.035)';
  for (let y = 0; y < h; y += 8) ctx.fillRect(0, y, w, 2);
  ctx.shadowColor = '#37f3c8';
  ctx.shadowBlur = 18;
  ctx.strokeStyle = '#37f3c8';
  ctx.lineWidth = 3;
  ctx.strokeRect(12, 12, w - 24, h - 24);
  ctx.shadowBlur = 0;
}

/** Lembar formula batch yang dipajang sebagai benda fisik di teater. */
export function drawFormulaSheet(ctx, w, h, view = {}) {
  const { formula = null, stageId = null, progress = 0, pass = false } = view;
  panel(ctx, w, h);
  ctx.textAlign = 'left';
  ctx.textBaseline = 'alphabetic';
  ctx.letterSpacing = '3px';
  ctx.fillStyle = '#7df6da';
  ctx.font = `700 19px ${PROCESS_FONT}`;
  ctx.fillText('LOKAL · ATELIER / BATCH RECORD', 34, 48);
  ctx.letterSpacing = '0px';
  ctx.fillStyle = '#f2e4c5';
  ctx.font = `800 37px ${PROCESS_FONT}`;
  ctx.fillText(formula?.batchId ?? 'LOK-BATCH', 34, 92, w - 68);
  ctx.fillStyle = '#c6d8da';
  ctx.font = `500 20px ${PROCESS_FONT}`;
  ctx.fillText(
    `${formula?.product ?? 'Parfum LOKAL'}  ·  ${formula?.variant ?? 'EDP'}  ·  ${formula?.totalGrams ?? 50}.00 g`,
    34,
    126,
    w - 68,
  );
  ctx.fillStyle = '#9bb2b8';
  ctx.font = `500 18px ${PROCESS_FONT}`;
  ctx.fillText(`STANDAR ${formula?.standard ?? 'IFRA · GMP · ISO 22716'}`, 34, 154);
  if (formula?.provenance?.defaultCode) {
    ctx.fillStyle = '#7df6da';
    ctx.font = `600 16px ${PROCESS_FONT}`;
    ctx.fillText(
      `ODOO ${formula.provenance.model} · ${formula.provenance.defaultCode}`,
      34,
      177,
      w - 68,
    );
  }

  const materials = formula?.materials ?? [];
  const rowTop = 190;
  const rowHeight = 66;
  materials.forEach((material, index) => {
    const y = rowTop + index * rowHeight;
    const active = stageId === 'dose' && Math.floor(progress * materials.length) === index;
    ctx.fillStyle = active ? 'rgba(232, 201, 138, 0.18)' : 'rgba(255,255,255,0.035)';
    ctx.fillRect(30, y, w - 60, rowHeight - 8);
    ctx.fillStyle = material.color;
    ctx.fillRect(30, y, 7, rowHeight - 8);
    ctx.font = `700 16px ${PROCESS_FONT}`;
    ctx.fillText(material.role, 48, y + 25);
    ctx.font = `600 22px ${PROCESS_FONT}`;
    ctx.fillStyle = '#f2f5f4';
    ctx.fillText(material.name, 115, y + 27, w - 320);
    ctx.fillStyle = '#e8c98a';
    ctx.font = `800 23px ${PROCESS_FONT}`;
    ctx.fillText(`${material.percent}%`, w - 250, y + 27);
    ctx.fillStyle = '#9bb2b8';
    ctx.font = `500 17px ${PROCESS_FONT}`;
    ctx.fillText(`${material.grams.toFixed(2)} g · ${material.drops} tetes`, w - 188, y + 27, 150);
  });

  const sopTop = rowTop + materials.length * rowHeight + 8;
  ctx.fillStyle = '#7df6da';
  ctx.font = `700 16px ${PROCESS_FONT}`;
  ctx.letterSpacing = '2px';
  ctx.fillText('SOP PRODUKSI · TRACEABLE', 34, sopTop);
  ctx.letterSpacing = '0px';
  PROCESS_STAGES.forEach((stage, index) => {
    const column = index % 3;
    const row = Math.floor(index / 3);
    const x = 34 + column * ((w - 68) / 3);
    const y = sopTop + 28 + row * 30;
    const current = stage.id === stageId;
    const finished = pass || PROCESS_STAGES.findIndex((item) => item.id === stageId) > index;
    ctx.fillStyle = current ? '#e8c98a' : finished ? '#7df6da' : '#6f858b';
    ctx.font = `${current ? 800 : 500} 16px ${PROCESS_FONT}`;
    ctx.fillText(`${finished ? '✓' : current ? '›' : '·'} ${stage.label}`, x, y);
  });

  if (pass) {
    ctx.save();
    ctx.translate(w - 150, h - 66);
    ctx.rotate(-0.16);
    ctx.strokeStyle = '#7df6da';
    ctx.lineWidth = 4;
    ctx.strokeRect(-74, -24, 148, 48);
    ctx.fillStyle = '#7df6da';
    ctx.font = `800 26px ${PROCESS_FONT}`;
    ctx.textAlign = 'center';
    ctx.fillText('QC PASS', 0, 9);
    ctx.restore();
  }
  ctx.textAlign = 'left';
}

/** Timbangan digital: angka gram naik mengikuti tahap dosing. */
export function drawScaleReadout(ctx, w, h, view = {}) {
  const { grams = 0, target = 50, stageId = null } = view;
  panel(ctx, w, h);
  ctx.textAlign = 'left';
  ctx.letterSpacing = '3px';
  ctx.fillStyle = '#7df6da';
  ctx.font = `700 18px ${PROCESS_FONT}`;
  ctx.fillText('PRECISION BALANCE · 0,01 g', 30, 46);
  ctx.letterSpacing = '0px';
  ctx.fillStyle = '#9bb2b8';
  ctx.font = `500 18px ${PROCESS_FONT}`;
  ctx.fillText(stageId === 'dose' ? 'TAKARAN AKTIF' : 'TAKARAN SIAP', 30, 78);
  ctx.fillStyle = '#e8c98a';
  ctx.font = `800 ${Math.min(74, w / 5)}px ${PROCESS_FONT}`;
  ctx.fillText(`${grams.toFixed(2)} g`, 30, 160, w - 60);
  const ratio = Math.max(0, Math.min(1, grams / Math.max(1, target)));
  ctx.fillStyle = 'rgba(255,255,255,0.08)';
  ctx.fillRect(30, 188, w - 60, 12);
  ctx.fillStyle = '#7df6da';
  ctx.fillRect(30, 188, (w - 60) * ratio, 12);
  ctx.fillStyle = '#c6d8da';
  ctx.font = `500 17px ${PROCESS_FONT}`;
  ctx.fillText(`TARGET ${target.toFixed(2)} g · ${Math.round(ratio * 100)}%`, 30, h - 32);
  ctx.textAlign = 'left';
}
