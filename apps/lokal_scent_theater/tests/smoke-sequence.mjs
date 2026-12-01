import { existsSync } from 'node:fs';
import { spawn } from 'node:child_process';
import puppeteer from 'puppeteer-core';
import { setTimeout as delay } from 'node:timers/promises';

const port = 4176;
const base = `http://127.0.0.1:${port}`;
const candidates = [
  process.env.CHROME_PATH,
  'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
  'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',
].filter(Boolean);
const executablePath = candidates.find((p) => existsSync(p));
if (!executablePath) { console.error('No chrome/edge'); process.exit(1); }

const server = spawn('cmd', ['/c', 'npx vite preview --host 127.0.0.1 --port ' + port + ' --strictPort'], {
  cwd: 'C:\\Users\\semua\\Desktop\\Nuamlah\\apps\\lokal_scent_theater',
  stdio: ['ignore','pipe','pipe'],
});
server.stdout.on('data', d => process.stdout.write('[srv] ' + d));
server.stderr.on('data', d => process.stderr.write('[srv-err] ' + d));

async function waitForServer(url, ms=30000) {
  const start = Date.now();
  while (Date.now()-start < ms) {
    try { const r = await fetch(url); if (r.ok) return; } catch {}
    await delay(500);
  }
  throw new Error('server not ready');
}

let browser;
const results = [];
function ok(name, cond, extra='') { results.push({name, ok:!!cond, extra}); console.log((cond?'PASS':'FAIL')+': '+name+(extra?' '+extra:'')); }
try {
  await waitForServer(base + '/');
  browser = await puppeteer.launch({
    executablePath, headless: true,
    args: ['--no-sandbox','--disable-dev-shm-usage','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader'],
  });
  const page = await browser.newPage();
  page.setDefaultTimeout(20000);
  page.on('pageerror', e => console.log('[pageerror]', String(e)));
  page.on('console', m => { if (m.type()==='error') console.log('[console.error]', m.text()); });
  page.on('requestfailed', r => console.log('[reqfail]', r.url(), r.failure()?.errorText));
  page.on('response', r => { if (r.status()>=400) console.log('[http]', r.status(), r.url()); });
  await page.goto(base + '/?quality=low', { waitUntil: 'domcontentloaded', timeout: 20000 });
  await page.waitForFunction(() => !!document.querySelector('[data-status]'), { timeout: 15000 });
  await delay(2500);
  const initStatus = await page.$eval('[data-status]', el=>el.textContent.trim()).catch(()=>'(none)');
  console.log('INIT_STATUS='+initStatus);
  const hasWorld = await page.evaluate(() => typeof window.__THEATER__ !== 'undefined').catch(()=>false);
  console.log('HAS_THEATER='+hasWorld);

  // 1) setBottleAsset with sample GLB
  const assetRes = await page.evaluate(async () => {
    window.postMessage({ type: 'scent-command', command: 'setBottleAsset', payload: { url: '/assets/3d/sample-bottle.glb' } }, '*');
    await new Promise(r=>setTimeout(r, 1500));
    return { status: document.querySelector('[data-status]')?.textContent?.trim() };
  });
  ok('setBottleAsset status', /bottle-asset/.test(assetRes.status||''), assetRes.status);

  // 2) listClips
  await page.evaluate(() => window.postMessage({ type:'scent-command', command:'listClips', payload:{} }, '*'));
  await delay(500);
  const clipsStatus = await page.$eval('[data-status]', el => el.textContent.trim());
  ok('listClips status', /clips/.test(clipsStatus), clipsStatus);

  // 3) playClip (no clips in sample GLB - should be graceful)
  await page.evaluate(() => window.postMessage({ type:'scent-command', command:'playClip', payload:{ name:'*' } }, '*'));
  await delay(500);
  const clipPlayStatus = await page.$eval('[data-status]', el => el.textContent.trim());
  ok('playClip graceful', /clip/.test(clipPlayStatus), clipPlayStatus);

  // 4) playSequence with sample GLB
  await page.evaluate(() => {
    window.postMessage({ type:'scent-command', command:'playSequence', payload: {
      assetUrl: '/assets/3d/sample-bottle.glb',
      bottle: { number: 1 },
      mix: { ingredients: [{color:'#c8a96a', ml:20},{color:'#7fb3d5', ml:10}], resultColor:'#9fb39a' },
      sticker: { text:'NAMLHA TEST', scale:1 },
      pickMs: 400, openMs: 300, pourMs: 500, mixMs: 500, closeMs: 300
    }}, '*');
  });
  // wait for sequence-done
  let seqStatus = '';
  for (let i=0;i<30;i++) {
    await delay(300);
    seqStatus = await page.$eval('[data-status]', el => el.textContent.trim());
    if (/sequence-done|sequence-error/.test(seqStatus)) break;
  }
  ok('playSequence completes', /sequence-done/.test(seqStatus), seqStatus);

  // 5) verify status after sequence (sticker/scene should have moved)
  const finalStatus = await page.$eval('[data-status]', el => el.textContent.trim());
  ok('final status set', !!finalStatus, finalStatus);

  // 6) data-URL GLB asset (sample file as base64)
  const glbDataUrl = await page.evaluate(async () => {
    const r = await fetch('/assets/3d/sample-bottle.glb');
    const b = await r.arrayBuffer();
    const bytes = new Uint8Array(b);
    let bin = ''; for (let i=0;i<bytes.length;i++) bin += String.fromCharCode(bytes[i]);
    return 'data:model/gltf-binary;base64,' + btoa(bin);
  });
  await page.evaluate((url) => window.postMessage({ type:'scent-command', command:'setBottleAsset', payload:{ url } }, '*'), glbDataUrl);
  await delay(1500);
  const dataGlbStatus = await page.$eval('[data-status]', el => el.textContent.trim());
  ok('setBottleAsset data:glb', /bottle-asset/.test(dataGlbStatus), dataGlbStatus);

  // 7) blocked scheme
  await page.evaluate(() => window.postMessage({ type:'scent-command', command:'setBottleAsset', payload:{ url:'javascript:alert(1)' } }, '*'));
  await delay(800);
  const blockedStatus = await page.$eval('[data-status]', el => el.textContent.trim());
  ok('blocked javascript: url', /bottle-asset-error/.test(blockedStatus), blockedStatus);

  // 8) data:image background/banner/sticker via commands
  const px = 'data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///ywAAAAAAQABAAACAUwAOw==';
  await page.evaluate((img) => window.postMessage({ type:'scent-command', command:'setBackground', payload:{ imageUrl: img, color:'#112233' } }, '*'), px);
  await delay(500);
  await page.evaluate((img) => window.postMessage({ type:'scent-command', command:'setSceneProp', payload:{ id:'banner', imageUrl: img, visible:true } }, '*'), px);
  await delay(500);
  await page.evaluate((img) => window.postMessage({ type:'scent-command', command:'applySticker', payload:{ text:'DATAURL', assetUrl: img } }, '*'), px);
  await delay(500);
  const dataImgStatus = await page.$eval('[data-status]', el => el.textContent.trim());
  ok('data:image commands accepted', !!dataImgStatus && dataImgStatus !== '-', dataImgStatus);

  // 9) setMaterial
  await page.evaluate(() => window.postMessage({ type:'scent-command', command:'setMaterial', payload:{ target:'bottle', color:'#ff8844', metalness:0.3, roughness:0.4, opacity:0.9, uvOffset:[0.1,0.2], uvScale:[1.5,1.5], uvRotation:0.2 } }, '*'));
  await delay(500);
  const matStatus = await page.$eval('[data-status]', el => el.textContent.trim());
  ok('setMaterial status', /material-set/.test(matStatus), matStatus);

} catch(e) {
  console.error('SMOKE ERROR', e);
  results.push({name:'smoke', ok:false, extra:String(e)});
} finally {
  try { await browser?.close(); } catch {}
  try { server.kill('SIGTERM'); } catch {}
  try { spawn('taskkill', ['/pid', String(server.pid), '/T', '/F']); } catch {}
}
const failed = results.filter(r=>!r.ok);
console.log(`\nRESULT: ${results.length-failed.length}/${results.length} passed`);
if (failed.length) { failed.forEach(f=>console.error('FAIL',f.name,f.extra)); process.exit(1); }
