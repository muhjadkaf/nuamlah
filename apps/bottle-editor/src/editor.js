import {
  BOTTLE_MODELS,
  CAP_FINISHES,
  CAP_TYPES,
  DYE_PRESETS,
  SHAPE_COUNT,
} from './bottle-shapes.js';
import { createStage } from './render.js';

const $ = (selector) => document.querySelector(selector);
const clone = (value) => JSON.parse(JSON.stringify(value));
const clampNumber = (value, min, max) => Math.min(max, Math.max(min, Number(value)));

function getPath(object, path) {
  return path.split('.').reduce((acc, key) => (acc == null ? acc : acc[key]), object);
}

function setPath(object, path, value) {
  const keys = path.split('.');
  let target = object;
  for (let index = 0; index < keys.length - 1; index += 1) {
    target = target[keys[index]];
  }
  target[keys[keys.length - 1]] = value;
}

const state = {
  models: BOTTLE_MODELS.map((model) => clone(model)),
  selected: 1,
  shape: clone(BOTTLE_MODELS[0]),
  opts: {},
};

function defaultOpts() {
  return {
    rotationMode: 'vertical',
    rotX: 0, rotY: 0, rotZ: 0,
    roughness: 0.06, transmission: 0.94, thickness: 0.45,
    clearcoat: 1, opacity: 1, envMapIntensity: 1.4,
    fillLevel: 0.35, capOpen: 0,
    wireframe: false,
    showCap: true, showLiquid: true, showLabel: true, showFoot: true,
    showRuler: true, showGrid: false,
    diamondBump: false, autoRotate: false,
  };
}

function materialDefaults(finish) {
  if (finish === 'matte') {
    return { roughness: 0.72, transmission: 0.32, thickness: 0.38, clearcoat: 0.15, opacity: 0.96, envMapIntensity: 0.9 };
  }
  return { roughness: 0.06, transmission: 0.94, thickness: 0.45, clearcoat: 1, opacity: 1, envMapIntensity: 1.4 };
}

const FINISH_VARIANTS = [
  { value: 'standard', label: 'Standard (dari finish)' },
  { value: 'transparentMatte', label: 'Transparent matte' },
  { value: 'coloredMatte', label: 'Colored matte' },
  { value: 'coloredShiny', label: 'Colored shiny' },
];

const SILHOUETTES = [
  'diamond', 'squircle', 'bevelRect', 'cylinder', 'cylindrical', 'tapered',
  'teardrop', 'oval', 'sphere', 'crown', 'fluted', 'decanter', 'amphora',
  'gourd', 'sculptural', 'square', 'rectangular', 'slim', 'prism',
  'faceted', 'heart', 'capsule',
];

function loadShape(number) {
  const model = state.models.find((entry) => Number(entry.number) === Number(number)) || state.models[0];
  state.selected = Number(model.number);
  state.shape = clone(model);
  if (!state.shape.finishVariant) state.shape.finishVariant = 'standard';
  state.opts = defaultOpts();
  Object.assign(state.opts, materialDefaults(state.shape.finish));
}

const canvas = $('#scene');
const stage = createStage(canvas);

/* ------------------------------------------------------------------ *
 * Declarative control tree
 * ------------------------------------------------------------------ */

const sections = [];

function addSection(title, subtitle, fields) {
  sections.push({ title, subtitle, fields });
}

function range(path, label, min, max, step, digits = 3) {
  return { type: 'range', path, label, min, max, step, digits };
}

function select(path, label, options) {
  return { type: 'select', path, label, options };
}

function color(path, label) {
  return { type: 'color', path, label };
}

function toggle(path, label) {
  return { type: 'toggle', path, label };
}

function text(path, label) {
  return { type: 'text', path, label };
}

addSection('Bottle', 'Pilih SKU; id & index ditampilkan langsung.', [
  select('selected', 'Bottle', []),
  { type: 'readout', id: 'id', label: 'id (baseId)' },
  { type: 'readout', id: 'index', label: 'index' },
  { type: 'readout', id: 'number', label: 'number' },
  { type: 'readout', id: 'family', label: 'family' },
  { type: 'readout', id: 'label', label: 'label' },
]);

addSection('Geometry', 'Semua slider bertahap kecil — geser atau ketik angka.', [
  range('shape.width', 'width', 0.10, 1.60, 0.001),
  range('shape.height', 'height', 0.30, 1.80, 0.001),
  range('shape.depth', 'depth', 0.10, 1.60, 0.001),
  range('shape.radius', 'radius', 0.001, 0.30, 0.001),
  range('shape.neck', 'neck', 0.04, 0.40, 0.001),
  range('shape.shoulder', 'shoulder', 0.30, 1.20, 0.001),
  range('shape.waist', 'waist', 0.30, 1.20, 0.001),
  range('shape.facets', 'facets', 3, 24, 1, 0),
  range('shape.flutes', 'flutes', 2, 24, 1, 0),
  range('shape.labelZ', 'labelZ', 0.02, 0.90, 0.001),
]);

addSection('Appearance', 'Bentuk, finishing, tutup, pewarna, dan warna.', [
  select('shape.silhouette', 'silhouette', SILHOUETTES.map((value) => ({ value, label: value }))),
  select('shape.finish', 'finish', [
    { value: 'clear', label: 'clear' },
    { value: 'matte', label: 'matte' },
  ]),
  select('shape.finishVariant', 'finish variant', FINISH_VARIANTS),
  select('shape.capFinish', 'capFinish', CAP_FINISHES.map((item) => ({ value: item.id, label: `${item.id} · ${item.label}` }))),
  select('shape.capType', 'capType', Object.entries(CAP_TYPES).map(([key, item]) => ({ value: key, label: `${key} · ${item.label}` }))),
  select('shape.dye', 'dye preset', [
    ...DYE_PRESETS.map((item) => ({ value: item.id, label: `${item.id} · ${item.label}` })),
    { value: 'custom', label: 'custom' },
  ]),
  color('shape.color', 'glass color'),
  color('shape.liquid', 'liquid color'),
  color('shape.accent', 'accent color'),
]);

addSection('Material', 'Fine tuning — terpisah dari finish preset.', [
  range('opts.roughness', 'roughness', 0, 1, 0.01, 2),
  range('opts.transmission', 'transmission', 0, 1, 0.01, 2),
  range('opts.thickness', 'thickness', 0, 1.5, 0.01, 2),
  range('opts.clearcoat', 'clearcoat', 0, 1, 0.01, 2),
  range('opts.opacity', 'opacity', 0, 1, 0.01, 2),
  range('opts.envMapIntensity', 'envMapIntensity', 0, 3, 0.01, 2),
  range('opts.fillLevel', 'liquid fill', 0, 1, 0.01, 2),
  range('opts.capOpen', 'cap open', 0, 1, 0.01, 2),
]);

addSection('Rotation', 'Preset putaran + freehand (geser botol di kanvas).', [
  select('opts.rotationMode', 'rotation mode', [
    { value: 'vertical', label: 'vertical' },
    { value: 'horizontal', label: 'horizontal (90° Z)' },
    { value: '90', label: '90° (Y)' },
    { value: '180', label: '180° (Y)' },
    { value: 'freehand', label: 'freehand (drag)' },
  ]),
  range('opts.rotX', 'rot X', -180, 180, 1, 0),
  range('opts.rotY', 'rot Y', -360, 360, 1, 0),
  range('opts.rotZ', 'rot Z', -180, 180, 1, 0),
]);

addSection('Display', 'Checkbox tampilan. Tidak ada klik/scroll pindah adegan.', [
  toggle('opts.showLiquid', 'show liquid'),
  toggle('opts.showCap', 'show cap'),
  toggle('opts.showLabel', 'show label'),
  toggle('opts.showFoot', 'show foot'),
  toggle('opts.showRuler', 'show ruler (cm)'),
  toggle('opts.showGrid', 'show grid'),
  toggle('opts.diamondBump', 'diamond bump'),
  toggle('opts.wireframe', 'wireframe'),
  toggle('opts.autoRotate', 'auto rotate'),
]);

addSection('Metadata', 'Ikut diekspor ke bottle-shapes.js.', [
  text('shape.name', 'name'),
  text('shape.dyeName', 'dyeName'),
  text('shape.aroma', 'aroma'),
  text('shape.smell', 'smell'),
  text('shape.notes.top', 'notes.top'),
  text('shape.notes.heart', 'notes.heart'),
  text('shape.notes.base', 'notes.base'),
  { type: 'readout', id: 'capLabel', label: 'capLabel' },
  { type: 'readout', id: 'capHint', label: 'capHint' },
  { type: 'readout', id: 'custom', label: 'custom' },
]);

/* ------------------------------------------------------------------ *
 * DOM construction
 * ------------------------------------------------------------------ */

function element(tag, className, textContent) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (textContent !== undefined) node.textContent = textContent;
  return node;
}

const controls = [];
const readouts = {};

function buildControl(def, parent) {
  const wrapper = element('div', `field field-${def.type}`);
  if (def.type === 'readout') {
    wrapper.append(element('label', '', def.label));
    const value = element('span', 'readout-value', '—');
    wrapper.append(value);
    readouts[def.id] = value;
    parent.append(wrapper);
    return;
  }

  const head = element('div', 'field-head');
  const label = element('label', '', def.label);
  head.append(label);
  wrapper.append(head);

  if (def.type === 'range') {
    const number = element('input', 'num');
    number.type = 'number';
    number.min = String(def.min);
    number.max = String(def.max);
    number.step = String(def.step);
    const slider = element('input', 'slider');
    slider.type = 'range';
    slider.min = String(def.min);
    slider.max = String(def.max);
    slider.step = String(def.step);
    head.append(number);
    wrapper.append(slider);
    label.htmlFor = slider.id = `f-${def.path.replaceAll('.', '-')}`;
    const control = { def, number, slider };
    controls.push(control);
    slider.addEventListener('input', () => {
      number.value = slider.value;
      onControlChange(def, Number(slider.value));
    });
    number.addEventListener('input', () => {
      const value = Number(number.value);
      if (Number.isFinite(value)) {
        slider.value = String(clampNumber(value, def.min, def.max));
        onControlChange(def, clampNumber(value, def.min, def.max));
      }
    });
  } else if (def.type === 'select') {
    const selectNode = element('select');
    for (const option of def.options) {
      const optionNode = element('option', '', option.label);
      optionNode.value = String(option.value);
      selectNode.append(optionNode);
    }
    label.htmlFor = selectNode.id = `f-${def.path.replaceAll('.', '-')}`;
    wrapper.append(selectNode);
    const control = { def, select: selectNode };
    controls.push(control);
    selectNode.addEventListener('change', () => onControlChange(def, selectNode.value));
  } else if (def.type === 'color') {
    const row = element('div', 'color-row');
    const picker = element('input', 'color-picker');
    picker.type = 'color';
    const hex = element('input', 'hex');
    hex.type = 'text';
    hex.spellcheck = false;
    row.append(picker, hex);
    wrapper.append(row);
    label.htmlFor = picker.id = `f-${def.path.replaceAll('.', '-')}`;
    const control = { def, picker, hex };
    controls.push(control);
    picker.addEventListener('input', () => {
      hex.value = picker.value;
      onControlChange(def, picker.value);
    });
    hex.addEventListener('change', () => {
      const value = hex.value.trim();
      if (/^#?[0-9a-fA-F]{6}$/.test(value)) {
        const normalized = value.startsWith('#') ? value.toLowerCase() : `#${value.toLowerCase()}`;
        picker.value = normalized;
        onControlChange(def, normalized);
      } else {
        hex.value = picker.value;
      }
    });
  } else if (def.type === 'toggle') {
    const input = element('input');
    input.type = 'checkbox';
    const line = element('label', 'toggle-line');
    line.append(input, element('span', '', def.label));
    wrapper.replaceChildren(line);
    const control = { def, input };
    controls.push(control);
    input.addEventListener('change', () => onControlChange(def, input.checked));
  } else if (def.type === 'text') {
    const input = element('input', 'text-input');
    input.type = 'text';
    label.htmlFor = input.id = `f-${def.path.replaceAll('.', '-')}`;
    wrapper.append(input);
    const control = { def, input };
    controls.push(control);
    input.addEventListener('change', () => onControlChange(def, input.value));
  }
  parent.append(wrapper);
}

const panel = $('#panel');
for (const section of sections) {
  const details = element('details', 'section');
  details.open = section.title === 'Bottle' || section.title === 'Geometry' || section.title === 'Rotation';
  const summary = element('summary', '', section.title);
  if (section.subtitle) summary.append(element('small', '', section.subtitle));
  details.append(summary);
  const body = element('div', 'section-body');
  for (const def of section.fields) buildControl(def, body);
  details.append(body);
  panel.append(details);
}

// Fill the bottle dropdown from the imported module.
const bottleSelect = controls.find((control) => control.def.path === 'selected').select;
bottleSelect.replaceChildren();
for (const model of state.models) {
  const option = element('option', '', `#${model.number} · ${model.name}`);
  option.value = String(model.number);
  bottleSelect.append(option);
}

/* ------------------------------------------------------------------ *
 * State synchronization
 * ------------------------------------------------------------------ */

function syncControl(control) {
  const value = getPath(state, control.def.path);
  if (control.def.type === 'range') {
    control.slider.value = String(value);
    control.number.value = Number(value).toFixed(control.def.digits);
  } else if (control.def.type === 'select') {
    control.select.value = String(value);
  } else if (control.def.type === 'color') {
    const hex = /^#[0-9a-fA-F]{6}$/.test(String(value)) ? String(value) : '#000000';
    control.picker.value = hex;
    control.hex.value = hex;
  } else if (control.def.type === 'toggle') {
    control.input.checked = !!value;
  } else if (control.def.type === 'text') {
    control.input.value = value ?? '';
  }
}

function setRotationMode(mode) {
  if (mode === 'vertical') Object.assign(state.opts, { rotX: 0, rotY: 0, rotZ: 0 });
  else if (mode === 'horizontal') Object.assign(state.opts, { rotX: 0, rotY: 0, rotZ: 90 });
  else if (mode === '90') Object.assign(state.opts, { rotX: 0, rotY: 90, rotZ: 0 });
  else if (mode === '180') Object.assign(state.opts, { rotX: 0, rotY: 180, rotZ: 0 });
  state.opts.rotationMode = mode;
}

function applyDye(id) {
  if (id === 'custom') {
    state.shape.dye = 'custom';
    state.shape.dyeName = 'Custom';
    return;
  }
  const preset = DYE_PRESETS.find((item) => item.id === id);
  if (!preset) return;
  const accent = DYE_PRESETS[(DYE_PRESETS.indexOf(preset) + 4) % DYE_PRESETS.length];
  Object.assign(state.shape, {
    dye: preset.id, dyeName: preset.label,
    color: preset.hex, liquid: preset.hex, accent: accent.hex,
  });
}

function applyFinishVariant(variant) {
  state.shape.finishVariant = variant;
  if (variant === 'transparentMatte') {
    state.shape.finish = 'matte';
    Object.assign(state.opts, { roughness: 0.72, transmission: 0.32, opacity: 0.96 });
  } else if (variant === 'coloredMatte') {
    state.shape.finish = 'matte';
    Object.assign(state.opts, { roughness: 0.82, transmission: 0.15, opacity: 0.95 });
  } else if (variant === 'coloredShiny') {
    state.shape.finish = 'clear';
    Object.assign(state.opts, { roughness: 0.06, transmission: 0.94, opacity: 1 });
  } else {
    Object.assign(state.opts, materialDefaults(state.shape.finish));
  }
}

function onControlChange(def, value) {
  if (def.path === 'selected') {
    loadShape(Number(value));
    syncUI();
    return;
  }
  if (def.path === 'opts.rotationMode') {
    setRotationMode(String(value));
    syncUI();
    return;
  }
  if (def.path === 'shape.dye') {
    applyDye(String(value));
    state.shape.custom = true;
    syncUI();
    return;
  }
  if (def.path === 'shape.finishVariant') {
    applyFinishVariant(String(value));
    state.shape.custom = true;
    syncUI();
    return;
  }
  if (def.path === 'shape.finish') {
    setPath(state, def.path, value);
    state.shape.finishVariant = 'standard';
    Object.assign(state.opts, materialDefaults(String(value)));
    state.shape.custom = true;
    syncUI();
    return;
  }
  if (def.path === 'shape.capType') {
    setPath(state, def.path, value);
    const cap = CAP_TYPES[value] ?? {};
    state.shape.capLabel = cap.label ?? '';
    state.shape.capHint = cap.hint ?? '';
    state.shape.custom = true;
    syncUI();
    return;
  }
  setPath(state, def.path, value);
  if (def.path.startsWith('shape.')) state.shape.custom = true;
  if (def.path.startsWith('opts.rot')) state.opts.rotationMode = 'freehand';
  syncUI();
}

function syncReadouts() {
  const shape = state.shape;
  const idValue = shape.baseId ?? shape.id ?? '—';
  const indexValue = Number(shape.number) - 1;
  readouts.id.textContent = idValue;
  readouts.index.textContent = String(indexValue);
  readouts.number.textContent = String(shape.number ?? '—');
  readouts.family.textContent = shape.family ?? shape.baseId ?? '—';
  readouts.label.textContent = shape.label ?? '—';
  readouts.capLabel.textContent = shape.capLabel ?? CAP_TYPES[shape.capType]?.label ?? '—';
  readouts.capHint.textContent = shape.capHint ?? CAP_TYPES[shape.capType]?.hint ?? '—';
  readouts.custom.textContent = String(!!shape.custom);

  $('#ident-id').textContent = idValue;
  $('#ident-index').textContent = String(indexValue);
  $('#ident-number').textContent = String(shape.number ?? '—');

  const w = Number(shape.width) * 10;
  const h = Number(shape.height) * 10;
  const d = Number(shape.depth) * 10;
  const ml = Math.round(w * h * d * 0.62);
  $('#status-dims').textContent =
    `${w.toFixed(1)} × ${h.toFixed(1)} × ${d.toFixed(1)} cm · ≈ ${ml} ml · 1 unit = 10 cm`;
}

function syncUI() {
  for (const control of controls) syncControl(control);
  syncReadouts();
  // Keep the catalog entry in step with the edited values so export is exact.
  const position = state.models.findIndex((model) => Number(model.number) === state.selected);
  if (position >= 0) state.models[position] = clone(state.shape);
  stage.apply(state.shape, state.opts);
}

/* ------------------------------------------------------------------ *
 * Freehand rotation — no click actions, no scroll actions.
 * ------------------------------------------------------------------ */

let dragging = false;
let lastX = 0;
let lastY = 0;
canvas.addEventListener('pointerdown', (event) => {
  if (event.button !== 0) return;
  dragging = true;
  lastX = event.clientX;
  lastY = event.clientY;
  canvas.setPointerCapture(event.pointerId);
  canvas.classList.add('dragging');
});
canvas.addEventListener('pointermove', (event) => {
  if (!dragging) return;
  const rotation = stage.rotateBy(event.clientX - lastX, event.clientY - lastY);
  lastX = event.clientX;
  lastY = event.clientY;
  if (rotation) {
    state.opts.rotX = rotation.rotX;
    state.opts.rotY = rotation.rotY;
    state.opts.rotationMode = 'freehand';
    syncUI();
  }
});
const stopDrag = () => {
  dragging = false;
  canvas.classList.remove('dragging');
};
canvas.addEventListener('pointerup', stopDrag);
canvas.addEventListener('pointercancel', stopDrag);
canvas.addEventListener('wheel', (event) => event.preventDefault(), { passive: false });

/* ------------------------------------------------------------------ *
 * Import / export bottle-shapes.js
 * ------------------------------------------------------------------ */

let originalSource = '';
try {
  originalSource = await (await fetch('/src/bottle-shapes.js')).text();
} catch (error) {
  console.warn('Sumber bottle-shapes.js tidak bisa dibaca untuk export.', error);
}

$('#btn-export').addEventListener('click', () => {
  if (!originalSource) {
    alert('Export gagal: source bottle-shapes.js tidak tersedia.');
    return;
  }
  const start = originalSource.indexOf('export const BOTTLE_MODELS = Object.freeze(');
  const marker = '\nexport function normalizeShapeNumber';
  const end = originalSource.indexOf(marker, start);
  if (start < 0 || end < 0) {
    alert('Export gagal: struktur BOTTLE_MODELS tidak dikenali.');
    return;
  }
  const literal = JSON.stringify(state.models, null, 2);
  const block = `export const BOTTLE_MODELS = Object.freeze(\n${literal}\n);\n`;
  const output = originalSource.slice(0, start) + block + originalSource.slice(end);
  const url = URL.createObjectURL(new Blob([output], { type: 'text/javascript' }));
  const link = document.createElement('a');
  link.href = url;
  link.download = 'bottle-shapes.js';
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
  flashStatus('bottle-shapes.js diexport (100 model, edit tersimpan).');
});

$('#file-import').addEventListener('change', async (event) => {
  const file = event.target.files?.[0];
  if (!file) return;
  const text = await file.text();
  const url = URL.createObjectURL(new Blob([text], { type: 'text/javascript' }));
  try {
    const module = await import(/* @vite-ignore */ url);
    const models = Array.from(module.BOTTLE_MODELS ?? []).map((model) => clone(model));
    if (!models.length) throw new Error('BOTTLE_MODELS kosong');
    state.models = models;
    bottleSelect.replaceChildren();
    for (const model of models) {
      const option = element('option', '', `#${model.number} · ${model.name}`);
      option.value = String(model.number);
      bottleSelect.append(option);
    }
    loadShape(models[0].number);
    syncUI();
    flashStatus(`Import OK — ${models.length} model dari ${file.name}.`);
  } catch (error) {
    console.error(error);
    alert(`Import gagal: ${error.message}`);
  } finally {
    URL.revokeObjectURL(url);
    event.target.value = '';
  }
});

$('#btn-reset').addEventListener('click', () => {
  loadShape(state.selected);
  syncUI();
  flashStatus('Bottle dikembalikan ke nilai katalog.');
});

let statusTimer = null;
function flashStatus(message) {
  const node = $('#status-message');
  node.textContent = message;
  clearTimeout(statusTimer);
  statusTimer = setTimeout(() => { node.textContent = ''; }, 5000);
}

loadShape(1);
syncUI();
