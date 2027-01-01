// 画面での確認：PC に入っている Chrome（なければ Edge）で実際に走らせ、場面ごとに画像を残す。
// 使い方: npm install && npm run test:browser [-- 画像の保存先] （既定は backup/incident_shots。git には入らない）
const http = require('http'), fs = require('fs'), path = require('path'), assert = require('assert/strict'), { chromium } = require('playwright-core');
const root = path.join(__dirname, '..'), out = path.resolve(process.argv[2] || path.join(root, 'backup', 'incident_shots')); fs.mkdirSync(out, { recursive: true });
const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.glb': 'model/gltf-binary', '.mp3': 'audio/mpeg', '.jpg': 'image/jpeg', '.png': 'image/png' };
const server = http.createServer((q, r) => { const f = path.join(root, decodeURIComponent(new URL(q.url, 'http://x').pathname).replace(/\/$/, '/index.html')); if (!f.startsWith(root) || !fs.existsSync(f)) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'Content-Type': MIME[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(r); });
const only = process.env.ONLY; // 例 ONLY=1,2（場面の番号）

(async () => {
  await new Promise(k => server.listen(0, '127.0.0.1', k)); const base = `http://127.0.0.1:${server.address().port}/`;
  let browser; for (const channel of ['chrome', 'msedge']) { try { browser = await chromium.launch({ channel, args: ['--enable-gpu', '--use-angle=d3d11', '--force_high_performance_gpu', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'] }); break; } catch (e) { if (channel === 'msedge') throw e; } }
  const errors = [], results = [];
  async function open(query, size = { width: 1280, height: 720 }) {
    const page = await browser.newPage({ viewport: size }); page.on('pageerror', e => errors.push('例外: ' + e.message)); page.on('console', m => { if (m.type() === 'error') errors.push('console: ' + m.text()); });
    await page.goto(base + '?debug&' + query); await page.waitForFunction(() => { if (/起動できません/.test((document.querySelector('.boot') || {}).innerText || '')) throw new Error('起動に失敗'); return window.__LRT && __LRT.ready; }, null, { timeout: 45000 }); await page.mouse.click(size.width / 2, size.height / 2); return page;
  }
  // 出来事 k（0=車 1=歩行者）の手前 d[m] に電車を置き、速さ v を保って走らせる
  const place = (page, k, d, v, cam = 'chase') => page.evaluate(([k, d, v, cam]) => {
    const { GAME, INC } = __LRT, e = INC.list[k]; if (k) INC.list.splice(0, k); GAME.phase = 'DRIVING'; GAME.brk = 0; GAME.sHero = e.x.s - GAME.dir * (d + 14.75); GAME.speed = v; GAME.sOpp = GAME.sHero + GAME.dir * 600; requestAnimationFrame(() => requestAnimationFrame(() => __LRT.snapCam(cam))); // 追従の基準が移ってから構図を決める
    for (let i = GAME.lo; i <= GAME.hi; i++) if ((__LRT.STATIONS[i].s - GAME.sHero) * GAME.dir > 0) { GAME.targetIdx = i; break; }
    clearInterval(window.__keep); window.__keep = setInterval(() => { if (!INC.locked && GAME.brk === 0 && GAME.speed > 0.1) GAME.speed = v; }, 16);
  }, [k, d, v, cam]);
  const until = (page, f, arg, ms = 40000) => page.waitForFunction(f, arg, { timeout: ms, polling: 30 });
  const shot = (page, n) => page.screenshot({ path: path.join(out, n + '.png') });
  const state = page => page.evaluate(() => { const { GAME, INC } = __LRT; return { score: GAME.score, speed: +GAME.speed.toFixed(2), brk: GAME.brk, ...INC.stats, locked: INC.locked, cur: INC.cur && INC.cur.m.state, alert: document.getElementById('sa').classList.contains('on') ? document.getElementById('sa').textContent : '', frames: __LRT.renderer.info.render.frame }; });
  async function scene(name, f) { if (only && !only.split(',').includes(name[0])) return; const n = errors.length; try { const r = await f(); results.push(`OK  ${name}  ${r || ''}`); } catch (e) { results.push(`NG  ${name}  ${e.message}`); process.exitCode = 1; } if (errors.length > n) { results.push('    JSエラー: ' + errors.slice(n).join(' / ')); process.exitCode = 1; } console.log(results[results.length - 1]); }

  await scene('1 車の進入→警笛で退避', async () => {
    const page = await open('route=east&test_incident=1'); await place(page, 0, 110, 8.3);
    await until(page, () => __LRT.INC.cur && __LRT.INC.cur.m.state === 'creep'); await page.waitForTimeout(2200); await shot(page, '1a_進入');
    await until(page, () => (__LRT.INC.cur.s - __LRT.GAME.sHero) * __LRT.GAME.dir - 14.75 < 34); await shot(page, '1b_警笛の直前'); await page.keyboard.press('h'); await page.waitForTimeout(700); await shot(page, '1c_退避中');
    await until(page, () => __LRT.INC.stats.near === 1 || __LRT.INC.stats.hits); await page.waitForTimeout(300); await shot(page, '1d_回避'); const s = await state(page); assert.equal(s.hits, 0); assert.equal(s.nearPts, 100); await page.close(); return JSON.stringify(s);
  });
  await scene('2 車の進入→警笛なしで接触→約6秒で再開', async () => {
    const page = await open('route=east&test_incident=1'); await place(page, 0, 110, 8.3, 'cab'); await page.evaluate(() => { __LRT.GAME.score = 1000; });
    await until(page, () => __LRT.INC.locked); const t0 = Date.now(); await page.waitForTimeout(900); await shot(page, '2a_接触'); await page.keyboard.press('s'); const a = await state(page); assert.equal(a.brk, 5, '操作ロック'); assert.match(a.alert, /接触事故発生/);
    await page.waitForTimeout(1900); await shot(page, '2b_安全確認中'); const b = await state(page); assert.equal(b.speed, 0); assert.match(b.alert, /司令所/);
    await until(page, () => !__LRT.INC.locked); const sec = (Date.now() - t0) / 1000; await page.waitForTimeout(200); await shot(page, '2c_再開'); const c = await state(page); assert.match(c.alert, /安全確認完了/); assert.equal(c.score, 500); assert.equal(c.delay, 30);
    for (let i = 0; i < 5; i++) await page.keyboard.press('s'); await page.evaluate(() => clearInterval(window.__keep)); const s0 = await page.evaluate(() => __LRT.GAME.sHero); await until(page, s => Math.abs(__LRT.GAME.sHero - s) > 40, s0); const d = await state(page); assert.equal(d.hits, 1, '二重衝突なし'); await shot(page, '2d_走行再開'); await page.close(); return `処理 ${sec.toFixed(1)}秒 ` + JSON.stringify(d);
  });
  await scene('3 車の進入→非常ブレーキで寸前停止→自動で退避', async () => {
    const page = await open('route=east&test_incident=1'); await place(page, 0, 110, 8.3); await until(page, () => (__LRT.INC.cur.s - __LRT.GAME.sHero) * __LRT.GAME.dir - 14.75 < 12); await page.keyboard.press(' ');
    await until(page, () => __LRT.GAME.speed === 0); await page.waitForTimeout(500); await shot(page, '3_寸前停止'); await until(page, () => __LRT.INC.cur.m.state === 'clear' || __LRT.INC.cur.m.u > __LRT.INC.cur.m.track + 5); const s = await state(page); assert.equal(s.hits, 0); await page.close(); return JSON.stringify(s);
  });
  await scene('4 歩行者→警笛で引き返す', async () => {
    const page = await open('route=east&test_incident=1'); await place(page, 1, 110, 8.3); await until(page, () => __LRT.INC.cur && __LRT.INC.cur.m.state === 'cross'); await page.waitForTimeout(1300); await shot(page, '4a_歩行者'); await page.click('#btn-horn'); await page.waitForTimeout(250); await shot(page, '4b_振り返る');
    await until(page, () => __LRT.INC.stats.near === 1 || __LRT.INC.stats.hits); const s = await state(page); assert.equal(s.hits, 0); assert.equal(s.nearPts, 50); await page.close(); return JSON.stringify(s);
  });
  await scene('5 歩行者→警笛なしで接触', async () => {
    const page = await open('route=east&test_incident=1'); await place(page, 1, 110, 8.3, 'cab'); await until(page, () => __LRT.INC.locked); await page.waitForTimeout(250); await shot(page, '5a_飛び退く'); await page.waitForTimeout(1400); await shot(page, '5b_尻もち'); const close = n => page.evaluate(() => { const { INC, controls, camera } = __LRT, p = INC.man.mesh.position; document.querySelector('[data-cam=chase]').click(); controls.target.set(p.x, p.y + 0.7, p.z); camera.position.set(p.x + 3.4, p.y + 1.6, p.z + 2.6); controls.update(); }).then(() => page.waitForTimeout(120)).then(() => shot(page, n));
    await close('5b2_尻もち_近く'); await page.waitForTimeout(1500); await close('5c_頭を下げる_近く');
    await until(page, () => !__LRT.INC.locked); const s = await state(page); assert.equal(s.hits, 1); await page.close(); return JSON.stringify(s);
  });
  await scene('6 電車の信号冒進→青の車と接触', async () => {
    const page = await open('route=east'); await page.evaluate(() => { const { GAME, INC, SIGT } = __LRT; INC.list.length = 0; GAME.phase = 'DRIVING'; GAME.sHero = 1890 - 14.75 - 130; GAME.speed = 0; GAME.score = 2000; GAME.targetIdx = GAME.lo + 4; SIGT.hold = 'D'; });
    await page.waitForTimeout(1500); // 停止線を越えた瞬間に、青で走ってくる車が約0.9秒後に線路へ着く間合いにそろえる
    await page.evaluate(() => { const { GAME, INC, XC, crossPath } = __LRT; GAME.sHero = 1890 - 14.75 - 34; GAME.speed = 11; GAME.brk = 0; requestAnimationFrame(() => requestAnimationFrame(() => __LRT.snapCam('chase'))); const k = setInterval(() => { if (!INC.stats.runs) return; clearInterval(k); const x = XC.cars.find(c => c.e === -GAME.dir), q = crossPath(1890, x.e); XC.cars.forEach(c => { if (c !== x && c.e === x.e) c.u = 0; }); x.u = q.stop + 7; x.v = x.max; }, 4); });
    await until(page, () => __LRT.INC.locked); await page.waitForTimeout(900); const s = await state(page);
    await shot(page, '6_冒進の接触'); assert.equal(s.runs, 1); assert.equal(s.hits, 1); await until(page, () => !__LRT.INC.locked && !__LRT.INC.victim); await page.close(); return JSON.stringify(s);
  });
  await scene('7 終点のリザルト', async () => {
    const page = await open('route=east&test_incident=1'); await page.evaluate(() => { const { GAME, INC, STATIONS } = __LRT; INC.stats.near = 2; INC.stats.nearPts = 150; GAME.targetIdx = GAME.hi; GAME.sHero = STATIONS[GAME.hi].s; GAME.phase = 'DRIVING'; GAME.speed = 0; GAME.brk = 2; });
    await until(page, () => __LRT.GAME.phase === 'STOPPED'); await page.keyboard.press('d'); await until(page, () => !document.getElementById('run-result').hidden); await page.waitForTimeout(400); await shot(page, '7_リザルト'); const txt = await page.innerText('#run-result'); for (const w of ['無事故ボーナス', '+500点', 'ヒヤリハット回避', '2回', '接触事故', '0回']) assert.ok(txt.includes(w), w); await page.close(); return txt.replace(/\s+/g, ' ');
  });
  await scene('8 スマホの縦画面', async () => {
    const page = await open('route=east&test_incident=1', { width: 390, height: 844 }); await place(page, 0, 110, 8.3); await until(page, () => __LRT.INC.cur && __LRT.INC.cur.m.state === 'creep'); await page.waitForTimeout(1500); await shot(page, '8a_縦画面'); await until(page, () => __LRT.INC.locked); await page.waitForTimeout(700); await shot(page, '8b_縦画面の事故処理'); await page.close();
  });
  await scene('9 各系統の抽選', async () => {
    const page = await open('route=east'), r = await page.evaluate(() => { const o = {}; for (const k of ['west', 'all', 'east']) for (const rev of [false, true]) { const c = {}; let bad = 0, t = 0; for (let i = 0; i < 12; i++) { const a = performance.now(); if (i) __LRT.INC.begin(); else __LRT.startRoute(k, rev); t = performance.now() - a; const L = __LRT.INC.list, n = y => L.filter(e => e.type === y).length; if (n('car') < 1 || n('car') > 2 || n('ped') < 1 || n('ped') > 2) bad++; L.forEach(e => { c[Math.round(e.x.s)] = 1; }); } o[k + (rev ? '-rev' : '')] = { bad, places: Object.keys(c).length, ms: Math.round(t) }; } return o; });
    for (const k in r) assert.equal(r[k].bad, 0, k); await page.close(); return JSON.stringify(r);
  });
  await browser.close(); server.close(); console.log(`JSエラー ${errors.length} 件　画像: ${out}`);
})().catch(e => { console.error(e); process.exit(1); });
