import './styles.css';
import { createScene } from './scene.js';
import { createEditor } from './editor.js';

const $ = (id) => document.getElementById(id);

const stage = createScene($('scene-canvas'), {
  onSelect(obj) {
    const type = obj?.name || obj?.userData?.editorType || 'object';
    $('status-selection').textContent = `Selection: ${type}`;
  },
  onTransform(obj) {
    $('status-selection').textContent = `Selection: ${obj.name || 'object'} moved`;
  },
});

const elements = {
  metaProfile: $('meta-profile'),
  metaStatus: $('meta-status'),
  metaRevision: $('meta-revision'),
  metaDirty: $('meta-dirty'),
  statusMessage: $('status-message'),
  statusSelection: $('status-selection'),
  brandProfile: $('brand-profile'),
  channel: $('channel'),
  configId: $('config-id'),
  assetList: $('asset-list'),
  btnAddAsset: $('btn-add-asset'),
  btnUploadAsset: $('btn-upload-asset'),
  bottleSelect: $('bottle-select'),
  bottleName: $('bottle-name'),
  bottleShape: $('bottle-shape'),
  bottleFinish: $('bottle-finish'),
  bottleDye: $('bottle-dye'),
  bottleCapType: $('bottle-cap-type'),
  bottleCapFinish: $('bottle-cap-finish'),
  bottleFill: $('bottle-fill'),
  bottleFillOut: $('bottle-fill-out'),
  bottleW: $('bottle-w'),
  bottleH: $('bottle-h'),
  bottleD: $('bottle-d'),
  bottleRoughness: $('bottle-roughness'),
  bottleMetalness: $('bottle-metalness'),
  bottleTransmission: $('bottle-transmission'),
  sceneName: $('scene-name'),
  bgColor: $('bg-color'),
  glbUrl: $('glb-url'),
  btnLoadGlb: $('btn-load-glb'),
  btnClearGlb: $('btn-clear-glb'),
  transformMode: $('transform-mode'),
  obsMode: $('obs-mode'),
  gridVisible: $('grid-visible'),
  safeFrameVisible: $('safe-frame-visible'),
  btnSave: $('btn-save'),
  btnPublish: $('btn-publish'),
  btnDownload: $('btn-download'),
  fileImport: $('file-import'),
  btnPreviewCmd: $('btn-preview-cmd'),
  bindingList: $('binding-list'),
  bindingKey: $('binding-key'),
  bindingLabel: $('binding-label'),
  bindingProductSearch: $('binding-product-search'),
  bindingSearchStatus: $('binding-search-status'),
  bindingSearchResults: $('binding-search-results'),
  bindingTemplateId: $('binding-template-id'),
  bindingProductId: $('binding-product-id'),
  bindingScene: $('binding-scene'),
  bindingBottle: $('binding-bottle'),
  bindingDefault: $('binding-default'),
  btnBindingAdd: $('btn-binding-add'),
  btnBindingRemove: $('btn-binding-remove'),
  variantDedupKey: $('variant-dedup-key'),
  variantTemplateId: $('variant-template-id'),
  variantComponents: $('variant-components'),
  variantOverrides: $('variant-overrides'),
  variantPresetKey: $('variant-preset-key'),
  btnCreateVariant: $('btn-create-variant'),
  variantResult: $('variant-result'),
};

const editor = createEditor({ stage, elements });
editor.init();

// Debug handle for local testing / host integration checks.
window.scentTheaterEditor = { editor, stage };
