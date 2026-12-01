import { BOTTLE_MODELS, CAP_FINISHES, CAP_TYPES, DYE_PRESETS, BOTTLE_FINISHES, REAL_BOTTLE_BASES } from './bottle-shapes.js';

const SCHEMA = 'namlah.scent.scene-config';

const HOST_ORIGIN = (() => {
  try {
    const param = new URLSearchParams(window.location.search).get('hostOrigin');
    if (param) return new URL(param, window.location.href).origin;
  } catch {}
  try {
    if (document.referrer) return new URL(document.referrer).origin;
  } catch {}
  return window.location.origin;
})();

function uid(prefix = 'id') {
  return `${prefix}-${Math.random().toString(36).slice(2, 10)}${Date.now().toString(36).slice(-4)}`;
}

function clone(v) { return JSON.parse(JSON.stringify(v)); }

export function createDefaultConfig() {
  const base = BOTTLE_MODELS[0];
  return {
    schema: SCHEMA,
    version: 1,
    configId: uid('cfg'),
    brandProfile: 'scent',
    channel: 'live',
    status: 'draft',
    revision: 1,
    publishedAt: null,
    publishedBy: null,
    assets: [],
    bottles: [{
      id: 'bottle-default',
      name: base?.name || 'Scent Default Bottle',
      baseModelAssetId: null,
      shapeBase: base?.silhouette || 'diamond',
      finish: base?.finish || 'clear',
      dye: base?.dye || 'amber',
      liquidFill: 0.78,
      cap: { type: base?.capType || 'screw', finish: base?.capFinish || 'black', assetId: null },
      label: { assetId: null, z: 0.1 },
      dimensions: { width: base?.width || 0.48, height: base?.height || 0.8, depth: base?.depth || 0.3 },
      material: { roughness: 0.08, metalness: 0.02, transmission: 0.85 },
      odoo: { productTemplateId: null, productId: null, componentType: 'bottle' },
    }],
    layout: {
      scene: 'boot',
      cameraPresets: [{ id: 'wide', position: [0, 1.6, 4], target: [0, 1, 0], fov: 35 }],
      lights: [],
      props: [],
      background: { assetId: null, color: '#060c10' },
      safeFrame: { mode: 'obs-16:9', margin: 0.05 },
    },
    bindings: { productPresets: [], commandPresets: [] },
    meta: { createdAt: new Date().toISOString(), updatedAt: new Date().toISOString(), notes: '' },
  };
}

export function normalizeConfig(input) {
  const cfg = { ...createDefaultConfig(), ...(input || {}) };
  cfg.schema = SCHEMA;
  cfg.version = 1;
  cfg.status = ['draft', 'published', 'archived'].includes(cfg.status) ? cfg.status : 'draft';
  cfg.brandProfile = String(cfg.brandProfile || 'scent');
  cfg.channel = String(cfg.channel || 'live');
  cfg.assets = Array.isArray(cfg.assets) ? cfg.assets : [];
  cfg.bottles = Array.isArray(cfg.bottles) && cfg.bottles.length ? cfg.bottles : createDefaultConfig().bottles;
  cfg.layout = { ...createDefaultConfig().layout, ...(cfg.layout || {}) };
  cfg.layout.background = { ...createDefaultConfig().layout.background, ...(cfg.layout.background || {}) };
  cfg.layout.safeFrame = { ...createDefaultConfig().layout.safeFrame, ...(cfg.layout.safeFrame || {}) };
  cfg.bindings = { ...createDefaultConfig().bindings, ...(cfg.bindings || {}) };
  cfg.meta = { ...createDefaultConfig().meta, ...(cfg.meta || {}), updatedAt: new Date().toISOString() };
  return cfg;
}

export function validateConfig(cfg) {
  const errors = [];
  if (cfg.schema !== SCHEMA) errors.push('schema must be namlah.scent.scene-config');
  if (cfg.version !== 1) errors.push('version must be 1');
  if (!cfg.brandProfile) errors.push('brandProfile required');
  if (!['draft', 'published', 'archived'].includes(cfg.status)) errors.push('status invalid');
  for (const [i, a] of (cfg.assets || []).entries()) {
    if (!a.attachmentId && !a.url) errors.push(`assets[${i}] requires attachmentId or url`);
  }
  for (const [i, b] of (cfg.bindings?.productPresets || []).entries()) {
    if (b.productTemplateId == null) errors.push(`bindings.productPresets[${i}] requires productTemplateId`);
  }
  return { ok: errors.length === 0, errors };
}

export function createEditor({ stage, elements }) {
  let config = createDefaultConfig();
  let selectedBottleIndex = 0;
  let selectedBindingIndex = -1;
  let dirty = false;
  let hostUser = null;
  let permissions = { canSave: true, canPublish: false };
  let productSearchTimer = null;
  let productSearchSeq = 0;
  let activeProductSearchRequestId = '';
  let productSearchItems = [];

  function emit(type, payload, requestId) {
    const msg = { type, version: 1, payload: payload ?? {} };
    if (requestId) msg.requestId = requestId;
    try { window.parent?.postMessage(msg, HOST_ORIGIN || window.location.origin); } catch {}
    window.dispatchEvent(new CustomEvent('scentmod-editor-message', { detail: msg }));
  }

  function setStatus(text) { elements.statusMessage.textContent = text; }

  function markDirty(reason = 'edit') {
    dirty = true;
    elements.metaDirty.hidden = false;
    config.meta.updatedAt = new Date().toISOString();
    emit('scentmod.editor.draftChanged', { draftId: config.configId, dirty: true, reason, summary: summarize() });
    syncMeta();
  }

  function clearDirty() {
    dirty = false;
    elements.metaDirty.hidden = true;
    syncMeta();
  }

  function summarize() {
    const b = config.bottles[selectedBottleIndex];
    return {
      brandProfile: config.brandProfile,
      channel: config.channel,
      scene: config.layout?.scene,
      bottle: b ? { id: b.id, shapeBase: b.shapeBase, finish: b.finish, dye: b.dye } : null,
      assets: config.assets.length,
    };
  }

  function syncMeta() {
    elements.metaProfile.textContent = config.brandProfile;
    elements.metaStatus.textContent = config.status;
    elements.metaRevision.textContent = String(config.revision ?? 1);
    elements.configId.value = config.configId;
    elements.brandProfile.value = config.brandProfile;
    elements.channel.value = config.channel;
    elements.sceneName.value = config.layout?.scene || 'boot';
    elements.bgColor.value = config.layout?.background?.color || '#060c10';
    elements.obsMode.checked = config.layout?.safeFrame?.mode === 'obs-16:9';
  }

  function syncAssetList() {
    elements.assetList.replaceChildren();
    if (!config.assets.length) {
      const li = document.createElement('li');
      li.className = 'muted';
      li.textContent = 'No assets yet.';
      elements.assetList.append(li);
      return;
    }
    config.assets.forEach((asset, i) => {
      const li = document.createElement('li');
      li.className = 'asset-item';
      li.innerHTML = `<span>${asset.name || asset.id}</span><small>${asset.type || 'asset'}</small>`;
      li.title = asset.url || asset.attachmentId ? String(asset.url || asset.attachmentId) : 'placeholder';
      li.addEventListener('click', () => {
        setStatus(`Asset: ${asset.name || asset.id} (${asset.url || 'no url'})`);
      });
      elements.assetList.append(li);
    });
  }

  function getBindings() {
    config.bindings = config.bindings || { productPresets: [], commandPresets: [] };
    if (!Array.isArray(config.bindings.productPresets)) config.bindings.productPresets = [];
    return config.bindings.productPresets;
  }

  function fillBindingBottleSelect() {
    if (!elements.bindingBottle) return;
    elements.bindingBottle.replaceChildren();
    const empty = document.createElement('option');
    empty.value = '';
    empty.textContent = '(none)';
    elements.bindingBottle.append(empty);
    config.bottles.forEach((b, i) => {
      const opt = document.createElement('option');
      opt.value = b.id || String(i);
      opt.textContent = b.name || b.id || `Bottle ${i + 1}`;
      elements.bindingBottle.append(opt);
    });
  }

  function syncBindingList() {
    if (!elements.bindingList) return;
    const list = getBindings();
    elements.bindingList.replaceChildren();
    if (!list.length) {
      const li = document.createElement('li');
      li.className = 'muted';
      li.textContent = 'No product bindings yet.';
      elements.bindingList.append(li);
      return;
    }
    list.forEach((p, i) => {
      const li = document.createElement('li');
      li.className = 'asset-item';
      const label = p.label || p.key || p.name || `Preset ${i + 1}`;
      const pid = p.productTemplateId ?? p.productId ?? '-';
      li.innerHTML = `<span>${label}</span><small>${p.key || 'no-key'} / tpl:${pid}</small>`;
      li.title = JSON.stringify(p);
      li.addEventListener('click', () => { selectedBindingIndex = i; syncBindingForm(); });
      elements.bindingList.append(li);
    });
  }

  function syncBindingForm() {
    if (!elements.bindingKey) return;
    const list = getBindings();
    const p = list[selectedBindingIndex];
    if (!p) {
      elements.bindingKey.value = '';
      if (elements.bindingLabel) elements.bindingLabel.value = '';
      if (elements.bindingTemplateId) elements.bindingTemplateId.value = '';
      if (elements.bindingProductId) elements.bindingProductId.value = '';
      if (elements.bindingScene) elements.bindingScene.value = '';
      if (elements.bindingBottle) elements.bindingBottle.value = '';
      if (elements.bindingDefault) elements.bindingDefault.checked = false;
      return;
    }
    elements.bindingKey.value = p.key || '';
    if (elements.bindingLabel) elements.bindingLabel.value = p.label || p.name || '';
    if (elements.bindingTemplateId) elements.bindingTemplateId.value = p.productTemplateId ?? '';
    if (elements.bindingProductId) elements.bindingProductId.value = p.productId ?? '';
    if (elements.bindingScene) elements.bindingScene.value = p.scene || '';
    if (elements.bindingBottle) elements.bindingBottle.value = p.bottleId || '';
    if (elements.bindingDefault) elements.bindingDefault.checked = !!p.default;
  }

  function addOrUpdateBinding() {
    if (!elements.bindingKey) return;
    const key = elements.bindingKey.value.trim();
    if (!key) { setStatus('Binding key required.'); return; }
    const list = getBindings();
    const preset = {
      key,
      label: elements.bindingLabel?.value.trim() || key,
      productTemplateId: elements.bindingTemplateId?.value ? Number(elements.bindingTemplateId.value) : null,
      productId: elements.bindingProductId?.value ? Number(elements.bindingProductId.value) : null,
      bottleId: elements.bindingBottle?.value || null,
      scene: elements.bindingScene?.value.trim() || null,
      default: !!elements.bindingDefault?.checked,
    };
    const idx = list.findIndex((p) => String(p.key || '') === key);
    if (idx >= 0) { list[idx] = { ...list[idx], ...preset }; selectedBindingIndex = idx; }
    else { list.push(preset); selectedBindingIndex = list.length - 1; }
    if (preset.default) list.forEach((p, i) => { if (i !== selectedBindingIndex) p.default = false; });
    syncBindingList();
    syncBindingForm();
    markDirty('binding');
    setStatus(`Binding saved: ${key}`);
  }

  function removeBinding() {
    const list = getBindings();
    if (selectedBindingIndex < 0 || !list[selectedBindingIndex]) {
      const key = elements.bindingKey?.value.trim();
      const idx = key ? list.findIndex((p) => String(p.key || '') === key) : -1;
      if (idx < 0) { setStatus('No binding selected.'); return; }
      selectedBindingIndex = idx;
    }
    const [removed] = list.splice(selectedBindingIndex, 1);
    selectedBindingIndex = -1;
    syncBindingList();
    syncBindingForm();
    markDirty('binding-remove');
    setStatus(`Binding removed: ${removed?.key || removed?.label || 'preset'}`);
  }

  function setBindingSearchStatus(text, isError = false) {
    if (!elements.bindingSearchStatus) return;
    elements.bindingSearchStatus.textContent = text;
    elements.bindingSearchStatus.style.color = isError ? '#ff9b9b' : '';
  }

  function renderProductSearchResults(items = []) {
    if (!elements.bindingSearchResults) return;
    elements.bindingSearchResults.replaceChildren();
    if (!items.length) {
      const li = document.createElement('li');
      li.className = 'search-empty';
      li.textContent = 'Tidak ada hasil. Coba nama produk atau SKU lain, atau isi ID manual.';
      elements.bindingSearchResults.append(li);
      return;
    }
    items.forEach((item) => {
      const li = document.createElement('li');
      li.className = 'asset-item';
      const tpl = item?.productTemplateId ?? '-';
      const pid = item?.productId ?? '-';
      const name = String(item?.name || 'Produk tanpa nama');
      const code = String(item?.defaultCode || '').trim();
      const cat = String(item?.categoryName || '').trim();
      const price = item?.listPrice;
      const priceText = typeof price === 'number' ? ` · ${price}` : '';
      const title = document.createElement('span');
      title.className = 'search-title';
      title.textContent = name;
      const meta = document.createElement('small');
      meta.className = 'search-meta';
      meta.textContent = `tpl:${tpl} pid:${pid}${code ? ` · ${code}` : ''}${cat ? ` · ${cat}` : ''}${priceText}`;
      li.append(title, meta);
      li.title = `Pilih ${name}`;
      li.addEventListener('click', () => selectProductSearchItem(item));
      elements.bindingSearchResults.append(li);
    });
  }

  function requestProductSearch(queryRaw) {
    const query = String(queryRaw || '').trim();
    if (productSearchTimer) { clearTimeout(productSearchTimer); productSearchTimer = null; }
    if (query.length < 2) {
      activeProductSearchRequestId = '';
      productSearchItems = [];
      if (elements.bindingSearchResults) elements.bindingSearchResults.replaceChildren();
      setBindingSearchStatus(query ? 'Ketik minimal 2 karakter untuk mencari produk.' : 'Ketik untuk mencari produk (Flutter host / search_read).');
      return;
    }
    setBindingSearchStatus(`Mencari "${query}"...`);
    productSearchTimer = setTimeout(() => {
      productSearchSeq += 1;
      const requestId = `product-search-${Date.now()}-${productSearchSeq}`;
      activeProductSearchRequestId = requestId;
      emit('scentmod.editor.requestProductSearch', {
        query,
        brandProfile: config.brandProfile || elements.brandProfile?.value || 'scent',
        limit: 20,
        offset: 0,
        purpose: 'binding',
        includeVariants: false,
      }, requestId);
    }, 300);
  }

  function applyProductSearchResults(payload, requestId) {
    if (requestId && activeProductSearchRequestId && requestId !== activeProductSearchRequestId) return;
    const ok = payload?.ok !== false;
    const query = String(payload?.query || elements.bindingProductSearch?.value || '').trim();
    const items = Array.isArray(payload?.items) ? payload.items : [];
    if (!ok) {
      productSearchItems = [];
      renderProductSearchResults([]);
      setBindingSearchStatus(`Gagal mencari produk: ${payload?.error || 'unknown'}`, true);
      return;
    }
    productSearchItems = items;
    renderProductSearchResults(items);
    setBindingSearchStatus(items.length ? `Ditemukan ${items.length} produk untuk "${query}". Klik untuk mengisi binding.` : `Tidak ada produk untuk "${query}".`);
  }

  function selectProductSearchItem(item) {
    const templateId = item?.productTemplateId;
    const productId = item?.productId;
    const name = String(item?.name || '').trim();
    const code = String(item?.defaultCode || '').trim();
    if (elements.bindingTemplateId) elements.bindingTemplateId.value = templateId == null ? '' : String(templateId);
    if (elements.bindingProductId) elements.bindingProductId.value = productId == null ? '' : String(productId);
    if (elements.bindingLabel && !elements.bindingLabel.value.trim()) elements.bindingLabel.value = name || elements.bindingLabel.value;
    if (elements.bindingKey && !elements.bindingKey.value.trim()) {
      const slugBase = (code || name || `tpl-${templateId ?? 'x'}`).toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '').slice(0, 40);
      elements.bindingKey.value = `preset-${slugBase || templateId || 'product'}`;
    }
    setStatus(`Produk dipilih: ${name || templateId || 'product'} (template ${templateId ?? '-'})`);
    setBindingSearchStatus(`Dipilih: ${name || 'produk'} (Template ID ${templateId ?? '-'})`);
  }

  function fillBottleSelect() {
    elements.bottleSelect.replaceChildren();
    config.bottles.forEach((b, i) => {
      const opt = document.createElement('option');
      opt.value = String(i);
      opt.textContent = b.name || b.id || `Bottle ${i + 1}`;
      elements.bottleSelect.append(opt);
    });
    elements.bottleSelect.value = String(selectedBottleIndex);
    fillBindingBottleSelect();
  }

  function syncBottleForm() {
    const b = config.bottles[selectedBottleIndex];
    if (!b) return;
    elements.bottleName.value = b.name || '';
    elements.bottleShape.value = b.shapeBase || 'diamond';
    elements.bottleFinish.value = b.finish || 'clear';
    elements.bottleDye.value = b.dye || 'amber';
    elements.bottleCapType.value = b.cap?.type || 'screw';
    elements.bottleCapFinish.value = b.cap?.finish || 'black';
    elements.bottleFill.value = String(b.liquidFill ?? 0.78);
    elements.bottleFillOut.textContent = Number(b.liquidFill ?? 0.78).toFixed(2);
    elements.bottleW.value = String(b.dimensions?.width ?? 0.48);
    elements.bottleH.value = String(b.dimensions?.height ?? 0.8);
    elements.bottleD.value = String(b.dimensions?.depth ?? 0.3);
    elements.bottleRoughness.value = String(b.material?.roughness ?? 0.08);
    elements.bottleMetalness.value = String(b.material?.metalness ?? 0.02);
    elements.bottleTransmission.value = String(b.material?.transmission ?? 0.85);
  }

  function bottleToShape(b) {
    const dye = DYE_PRESETS.find((d) => d.id === b.dye) || DYE_PRESETS[1];
    return {
      ...b,
      silhouette: b.shapeBase,
      width: b.dimensions?.width ?? 0.48,
      height: b.dimensions?.height ?? 0.8,
      depth: b.dimensions?.depth ?? 0.3,
      neck: 0.12, shoulder: 0.72, waist: 0.82,
      color: dye.hex,
      liquid: dye.hex,
      liquidFill: b.liquidFill ?? 0.78,
      cap: b.cap || { type: 'screw', finish: 'black' },
      material: b.material || { roughness: 0.08, metalness: 0.02, transmission: 0.85 },
    };
  }

  function renderPreview() {
    const b = config.bottles[selectedBottleIndex];
    if (b) stage.buildBottle(bottleToShape(b));
    stage.setBackground(config.layout?.background?.color || '#060c10');
    stage.setGridVisible(elements.gridVisible.checked);
    stage.setSafeFrameVisible(elements.safeFrameVisible.checked);
  }

  function applyConfig(next, { source = 'host', requestId } = {}) {
    config = normalizeConfig(next);
    selectedBottleIndex = Math.min(selectedBottleIndex, Math.max(0, config.bottles.length - 1));
    syncMeta();
    syncAssetList();
    fillBottleSelect();
    fillBindingBottleSelect();
    syncBindingList();
    syncBindingForm();
    syncBottleForm();
    renderPreview();
    clearDirty();
    setStatus(`Config loaded (${source}).`);
    if (requestId) emit('scentmod.editor.loadAck', { ok: true, configId: config.configId }, requestId);
  }

  function updateBottle(mutator) {
    const b = config.bottles[selectedBottleIndex];
    if (!b) return;
    mutator(b);
    b.dimensions = b.dimensions || { width: 0.48, height: 0.8, depth: 0.3 };
    b.material = b.material || { roughness: 0.08, metalness: 0.02, transmission: 0.85 };
    b.cap = b.cap || { type: 'screw', finish: 'black', assetId: null };
    markDirty('bottle');
    syncBottleForm();
    renderPreview();
  }

  function bindUI() {
    elements.brandProfile.addEventListener('change', () => { config.brandProfile = elements.brandProfile.value; markDirty('context'); });
    elements.channel.addEventListener('change', () => { config.channel = elements.channel.value; markDirty('context'); });
    elements.sceneName.addEventListener('change', () => { config.layout.scene = elements.sceneName.value; markDirty('layout'); });
    elements.bgColor.addEventListener('input', () => { config.layout.background.color = elements.bgColor.value; markDirty('layout'); renderPreview(); });
    elements.obsMode.addEventListener('change', () => {
      document.body.classList.toggle('obs-mode', elements.obsMode.checked);
      config.layout.safeFrame.mode = elements.obsMode.checked ? 'obs-16:9' : 'off';
      markDirty('layout');
    });
    elements.gridVisible.addEventListener('change', () => stage.setGridVisible(elements.gridVisible.checked));
    elements.safeFrameVisible.addEventListener('change', () => stage.setSafeFrameVisible(elements.safeFrameVisible.checked));
    elements.transformMode.addEventListener('change', () => stage.setTransformMode(elements.transformMode.value));

    elements.bottleSelect.addEventListener('change', () => { selectedBottleIndex = Number(elements.bottleSelect.value) || 0; syncBottleForm(); renderPreview(); });
    elements.bottleName.addEventListener('input', () => updateBottle((b) => { b.name = elements.bottleName.value; }));
    elements.bottleShape.addEventListener('change', () => updateBottle((b) => { b.shapeBase = elements.bottleShape.value; }));
    elements.bottleFinish.addEventListener('change', () => updateBottle((b) => { b.finish = elements.bottleFinish.value; }));
    elements.bottleDye.addEventListener('change', () => updateBottle((b) => { b.dye = elements.bottleDye.value; }));
    elements.bottleCapType.addEventListener('change', () => updateBottle((b) => { b.cap.type = elements.bottleCapType.value; }));
    elements.bottleCapFinish.addEventListener('change', () => updateBottle((b) => { b.cap.finish = elements.bottleCapFinish.value; }));
    elements.bottleFill.addEventListener('input', () => updateBottle((b) => { b.liquidFill = Number(elements.bottleFill.value); }));
    elements.bottleW.addEventListener('input', () => updateBottle((b) => { b.dimensions.width = Number(elements.bottleW.value); }));
    elements.bottleH.addEventListener('input', () => updateBottle((b) => { b.dimensions.height = Number(elements.bottleH.value); }));
    elements.bottleD.addEventListener('input', () => updateBottle((b) => { b.dimensions.depth = Number(elements.bottleD.value); }));
    elements.bottleRoughness.addEventListener('input', () => updateBottle((b) => { b.material.roughness = Number(elements.bottleRoughness.value); }));
    elements.bottleMetalness.addEventListener('input', () => updateBottle((b) => { b.material.metalness = Number(elements.bottleMetalness.value); }));
    elements.bottleTransmission.addEventListener('input', () => updateBottle((b) => { b.material.transmission = Number(elements.bottleTransmission.value); }));

    elements.btnSave.addEventListener('click', () => saveDraft());
    elements.btnPublish.addEventListener('click', () => publish());
    elements.btnDownload.addEventListener('click', () => downloadJson());
    elements.fileImport.addEventListener('change', (e) => importJsonFile(e.target.files?.[0]));
    elements.btnAddAsset.addEventListener('click', () => addAssetPlaceholder());
    elements.btnUploadAsset.addEventListener('click', () => requestAssetUpload());
    elements.btnPreviewCmd.addEventListener('click', () => sendPreviewCommand());
    elements.btnLoadGlb.addEventListener('click', () => loadGlbFromInput());
    elements.btnClearGlb.addEventListener('click', () => { stage.clearGlb(); setStatus('GLB cleared.'); });
    elements.btnBindingAdd?.addEventListener('click', () => addOrUpdateBinding());
    elements.btnBindingRemove?.addEventListener('click', () => removeBinding());
    elements.bindingProductSearch?.addEventListener('input', (e) => requestProductSearch(e.target?.value || ''));
    elements.btnCreateVariant?.addEventListener('click', () => requestCreateCustomVariant());
  }

  function addAssetPlaceholder() {
    const asset = { id: uid('asset'), type: 'glb', name: `Asset ${config.assets.length + 1}`, attachmentId: null, url: '', mimeType: 'model/gltf-binary', sizeBytes: 0, active: true, meta: {} };
    config.assets.push(asset);
    syncAssetList();
    markDirty('asset');
    setStatus('Asset placeholder added.');
  }

  async function requestAssetUpload() {
    const input = document.createElement('input');
    input.type = 'file';
    input.accept = '.glb,.gltf,.png,.jpg,.jpeg,.webp';
    input.onchange = async () => {
      const file = input.files && input.files[0];
      if (!file) return;
      setStatus('Reading ' + file.name + '...');
      const base64 = await new Promise((resolve, reject) => {
        const reader = new FileReader();
        reader.onload = () => resolve(String(reader.result || ''));
        reader.onerror = () => reject(reader.error || new Error('read failed'));
        reader.readAsDataURL(file);
      });
      emit('scentmod.editor.requestAssetUpload', {
        fileMeta: { name: file.name, type: file.type, size: file.size, purpose: 'scene-asset' },
        filename: file.name,
        mimetype: file.type,
        data: base64,
        brandProfile: elements.brandProfile?.value || 'scent',
      });
      setStatus('Asset upload requested: ' + file.name);
    };
    input.click();
  }

  function saveDraft() {
    const validation = validateConfig(config);
    if (!validation.ok) { setStatus(`Save blocked: ${validation.errors[0]}`); emit('scentmod.editor.error', { code: 'INVALID_CONFIG', message: validation.errors[0], details: validation.errors }); return; }
    config.status = 'draft';
    config.meta.updatedAt = new Date().toISOString();
    emit('scentmod.editor.saveDraft', { draftId: config.configId, config: clone(config) });
    clearDirty();
    setStatus('Draft save emitted to host. (Local draft remains in memory.)');
  }

  function publish() {
    if (permissions.canPublish === false) {
      setStatus('Publish blocked: host permissions do not allow publish.');
    }
    const validation = validateConfig(config);
    if (!validation.ok) { setStatus(`Publish blocked: ${validation.errors[0]}`); emit('scentmod.editor.error', { code: 'INVALID_CONFIG', message: validation.errors[0], details: validation.errors }); return; }
    emit('scentmod.editor.publish', { draftId: config.configId, config: clone(config) });
    setStatus('Publish request emitted to host. Host must enforce admin ACL.');
  }

  function downloadJson() {
    const blob = new Blob([JSON.stringify(config, null, 2)], { type: 'application/json' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = `sceneconfig-${config.brandProfile}-${config.configId}.json`;
    a.click();
    URL.revokeObjectURL(a.href);
    setStatus('Config downloaded as JSON.');
  }

  async function importJsonFile(file) {
    if (!file) return;
    try {
      const text = await file.text();
      const parsed = JSON.parse(text);
      applyConfig(parsed, { source: 'import' });
      markDirty('import');
      setStatus(`Imported ${file.name}.`);
    } catch (err) {
      setStatus(`Import failed: ${err.message}`);
    } finally {
      elements.fileImport.value = '';
    }
  }

  function requestCreateCustomVariant() {
    const dedupKey = elements.variantDedupKey?.value.trim() || '';
    const presetKey = elements.variantPresetKey?.value.trim() || dedupKey || '';
    const templateIdRaw = elements.variantTemplateId?.value?.trim();
    const templateId = templateIdRaw ? Number(templateIdRaw) : null;
    let components = {};
    let overrides = {};
    try {
      const c = elements.variantComponents?.value?.trim();
      components = c ? JSON.parse(c) : {};
      if (!components || typeof components !== 'object' || Array.isArray(components)) throw new Error('components must be JSON object');
    } catch (err) {
      setStatus(`Invalid components JSON: ${err.message}`);
      return;
    }
    try {
      const o = elements.variantOverrides?.value?.trim();
      overrides = o ? JSON.parse(o) : {};
      if (!overrides || typeof overrides !== 'object' || Array.isArray(overrides)) throw new Error('overrides must be JSON object');
    } catch (err) {
      setStatus(`Invalid overrides JSON: ${err.message}`);
      return;
    }
    if (elements.variantResult) elements.variantResult.textContent = 'Requesting custom variant...';
    emit('scentmod.editor.requestCreateCustomVariant', {
      brandProfile: config.brandProfile,
      dedupKey: dedupKey || undefined,
      templateId: templateId ?? undefined,
      components,
      overrides,
      presetKey: presetKey || undefined,
    });
    setStatus('Custom variant request emitted to host.');
  }

  function sendPreviewCommand() {
    const b = config.bottles[selectedBottleIndex];
    emit('scentmod.editor.previewCommand', {
      command: 'loadSceneConfig',
      payload: { config: clone(config), source: 'draft', brandProfile: config.brandProfile, bottleId: b?.id },
    });
    setStatus('Preview command emitted.');
  }

  async function loadGlbFromInput() {
    const url = elements.glbUrl.value.trim();
    if (!url) { setStatus('Enter a GLB URL first.'); return; }
    setStatus('Loading GLB...');
    try {
      await stage.loadGlb(url);
      setStatus('GLB loaded.');
    } catch (err) {
      setStatus(`GLB load failed: ${err.message}`);
      emit('scentmod.editor.error', { code: 'GLB_LOAD_FAILED', message: err.message, details: { url } });
    }
  }

  function normalizeUploadedAsset(raw, fallback = {}) {
    const a = raw && typeof raw === 'object' ? raw : {};
    const fileMeta = fallback.fileMeta && typeof fallback.fileMeta === 'object' ? fallback.fileMeta : {};
    const name = a.name || fileMeta.name || fallback.name || 'Asset';
    const url = a.url || a.downloadUrl || '';
    const attachmentId = a.attachmentId ?? a.attachment_id ?? a.id ?? null;
    const mimeType = a.mimeType || a.mimetype || fileMeta.type || '';
    const inferredType = a.assetType || a.type || (String(mimeType).startsWith('image/') ? 'image' : (String(name).toLowerCase().endsWith('.glb') || String(name).toLowerCase().endsWith('.gltf') ? 'glb' : 'other'));
    return {
      id: String(a.assetId || a.asset_id || a.clientAssetId || (a.id != null ? `asset-${a.id}` : uid('asset'))),
      type: inferredType,
      name,
      attachmentId,
      url,
      mimeType,
      sizeBytes: Number(a.sizeBytes ?? a.size_bytes ?? fileMeta.size ?? 0) || 0,
      active: a.active !== false,
      meta: { ...(a.meta && typeof a.meta === 'object' ? a.meta : {}), ...(a.id != null ? { scentmodAssetId: a.id } : {}) },
    };
  }

  function applyUploadedAsset(payload, requestId) {
    if (payload?.ok === false) {
      setStatus(`Asset upload failed: ${payload?.error || 'unknown'}`);
      return;
    }
    const asset = normalizeUploadedAsset(payload?.asset, payload || {});
    const existingIdx = config.assets.findIndex((a) => String(a.attachmentId ?? '') === String(asset.attachmentId ?? '') && asset.attachmentId != null);
    if (existingIdx >= 0) config.assets[existingIdx] = { ...config.assets[existingIdx], ...asset };
    else config.assets.push(asset);
    syncAssetList();
    markDirty('asset-upload');
    setStatus(`Asset uploaded: ${asset.name}${asset.url ? ` (${asset.url})` : ''}`);
    if (requestId) emit('scentmod.editor.assetUploadedAck', { ok: true, assetId: asset.id, attachmentId: asset.attachmentId }, requestId);
  }

  function applyCustomVariantResult(payload) {
    if (payload?.ok === false) {
      setStatus(`Custom variant failed: ${payload?.error || 'unknown'}`);
      if (elements.variantResult) elements.variantResult.textContent = `Failed: ${payload?.error || 'unknown'}`;
      return;
    }
    const product = payload?.product && typeof payload.product === 'object' ? payload.product : {};
    const presetKey = String(payload?.presetKey || product.defaultCode || product.id || uid('preset'));
    const preset = {
      key: presetKey,
      label: String(product.name || presetKey),
      productTemplateId: product.templateId ?? product.productTemplateId ?? null,
      productId: product.id ?? null,
      defaultCode: product.defaultCode ?? null,
      components: payload?.components && typeof payload.components === 'object' ? payload.components : undefined,
    };
    config.bindings = config.bindings || { productPresets: [], commandPresets: [] };
    config.bindings.productPresets = Array.isArray(config.bindings.productPresets) ? config.bindings.productPresets : [];
    const idx = config.bindings.productPresets.findIndex((p) => String(p.key || '') === presetKey);
    if (idx >= 0) config.bindings.productPresets[idx] = { ...config.bindings.productPresets[idx], ...preset };
    else config.bindings.productPresets.push(preset);
    syncBindingList();
    markDirty('custom-variant');
    setStatus(`Custom variant ready: ${preset.label} (${preset.productId ?? 'no id'})`);
    if (elements.variantResult) elements.variantResult.textContent = `Created: ${preset.label} (product ${preset.productId ?? '?'}, template ${preset.productTemplateId ?? '?'})`;
  }

  function onHostMessage(event) {
    const origin = event?.origin || '';
    const trusted = HOST_ORIGIN || window.location.origin;
    if (origin && origin !== trusted && origin !== window.location.origin) return;
    const msg = event.data;
    if (!msg || typeof msg !== 'object' || typeof msg.type !== 'string') return;
    if (!msg.type.startsWith('scentmod.editor.')) return;
    const { type, payload, requestId } = msg;
    switch (type) {
      case 'scentmod.editor.init':
        hostUser = payload?.user ?? null;
        permissions = { ...permissions, ...(payload?.permissions || {}) };
        if (payload?.brandProfile) config.brandProfile = payload.brandProfile;
        if (payload?.channel) config.channel = payload.channel;
        if (payload?.draftId) config.configId = payload.draftId;
        syncMeta();
        setStatus(`Initialized by host${hostUser?.name ? ` for ${hostUser.name}` : ''}.`);
        emit('scentmod.editor.ready', { capabilities: capabilities() }, requestId);
        break;
      case 'scentmod.editor.loadConfig':
        applyConfig(payload?.config || payload, { source: 'host-load', requestId });
        break;
      case 'scentmod.editor.saveAck':
        if (payload?.ok) { if (payload.revision) config.revision = payload.revision; clearDirty(); setStatus(`Draft saved (rev ${config.revision}).`); }
        else setStatus(`Save failed: ${payload?.error || 'unknown'}`);
        syncMeta();
        break;
      case 'scentmod.editor.publishAck':
        if (payload?.ok) { config.status = 'published'; config.revision = payload.revision ?? config.revision; config.publishedAt = new Date().toISOString(); setStatus(`Published (rev ${config.revision}).`); }
        else setStatus(`Publish failed: ${payload?.error || 'unknown'}`);
        syncMeta();
        break;
      case 'scentmod.editor.assetUploaded':
      case 'scentmod.host.assetUploaded':
        applyUploadedAsset(payload, requestId);
        break;
      case 'scentmod.editor.customVariantCreated':
        applyCustomVariantResult(payload);
        break;
      case 'scentmod.editor.productSearchResults':
        applyProductSearchResults(payload, requestId);
        break;
      case 'scentmod.editor.error':
        setStatus(`Host error: ${payload?.message || payload?.code || 'unknown'}`);
        break;
      default:
        break;
    }
  }

  function capabilities() {
    return {
      schema: SCHEMA,
      version: 1,
      canSaveDraft: true,
      canPublish: permissions.canPublish !== false,
      canUploadAssets: true,
      canPreview: true,
      hasTransformControls: true,
      hasObsPreview: true,
      glb: true,
    };
  }

  function initOptions() {
    // Bottle shape options from real bases + common silhouettes
    const shapes = [...new Set([...REAL_BOTTLE_BASES.map((b) => b.silhouette), 'diamond','cylinder','squircle','bevelRect','capsule','sphere','tapered','oval'])];
    for (const s of shapes) elements.bottleShape.append(new Option(s, s));
    for (const f of BOTTLE_FINISHES) elements.bottleFinish.append(new Option(f.label, f.id));
    for (const d of DYE_PRESETS) elements.bottleDye.append(new Option(`${d.id} · ${d.label}`, d.id));
    for (const [k, v] of Object.entries(CAP_TYPES)) elements.bottleCapType.append(new Option(`${k} · ${v.label}`, k));
    for (const c of CAP_FINISHES) elements.bottleCapFinish.append(new Option(c.label, c.id));
  }

  function init() {
    initOptions();
    bindUI();
    window.addEventListener('message', onHostMessage);
    applyConfig(config, { source: 'default' });
    emit('scentmod.editor.ready', { capabilities: capabilities() });
    setStatus('Ready. Emitted scentmod.editor.ready.');
  }

  return {
    init, applyConfig, getConfig: () => clone(config), emit,
    setStatus,
  };
}
