// 起動まわり：ロード画面の進み具合と、Draco 圧縮 GLB の読み込み。
// 読み込めなかったモデルは null のまま渡し、ゲーム側が従来の手続きモデルへ切り替える。
(() => {
  const T = window.THREE, $ = id => document.getElementById(id);
  const CDN = 'https://cdn.jsdelivr.net/npm/three@0.128.0/examples/js/libs/draco/gltf/';
  // 値は進み具合の計算に使うおおよそのバイト数
  const FILES = { west_center: 150696, jr_portal: 685556, bridge_parts: 10212, car_end: 1239944, car_mid: 486072, bellows: 18316, station_shelter: 101952, catenary_pole: 41264, signals: 105180, street_tree: 203584, traffic_cars: 196684, passenger: 660920, streetscape: 316548, buildings_hero: 112972, landmarks: 893620, plateau: 337524, yoto: 553592, jr_station_crossing: 769036, oya_scenery: 1516808, east_gate: 175600, west_town: 166080 };
  const TIMEOUT = 30000, LOAD_SHARE = 0.45;
  const B = window.LRT_BOOT = { done: false, missing: [], shown: 0 };

  const paint = (p, label) => {
    B.shown = Math.max(B.shown, Math.min(1, p));
    const bar = $('boot-bar'), pct = $('boot-pct'), tram = $('boot-tram'), box = $('boot-track');
    if (bar) bar.style.transform = `scaleX(${B.shown})`;
    if (tram) tram.style.left = B.shown * 100 + '%';
    if (pct) pct.textContent = Math.round(B.shown * 100) + '%';
    if (box) box.setAttribute('aria-valuenow', Math.round(B.shown * 100));
    if (label && $('boot-label')) $('boot-label').textContent = label;
  };
  // 重い処理の合間に呼ぶ。描画の機会を1回ゆずる（裏のタブでも止まらないよう時間切れを付ける）
  B.step = (p, label) => {
    paint(p, label);
    return new Promise(done => { let go = () => { go = () => {}; done(); }; requestAnimationFrame(() => setTimeout(() => go(), 0)); setTimeout(() => go(), 120); });
  };
  B.finish = () => {
    if (B.done) return; B.done = true; paint(1, '出発進行！');
    const el = $('boot'); if (el) { el.classList.add('out'); setTimeout(() => el.remove(), 900); }
  };
  B.fail = err => {
    console.error(err); const el = $('boot'); if (!el) return;
    el.classList.add('err'); $('boot-label').textContent = '起動できませんでした。WebGL が使えるブラウザで開き直してください。';
  };
  // 起動が終わるまでキー操作を受け付けない
  window.addEventListener('keydown', e => { if (!B.done) e.stopImmediatePropagation(); }, true);

  // 頂点カラーは量子化されて届くので 0..1 の3成分へ、UV はキャンバス画像に合わせて上下を戻す
  function clean(src, keepV) {
    const g = new T.BufferGeometry(), A = src.attributes, n = A.position.count;
    const full = { Uint8Array: 255, Uint16Array: 65535, Int8Array: 127, Int16Array: 32767 };
    const pull = (a, k) => { const s = a.normalized || k === 3 && a !== A.position && a !== A.normal ? 1 / (full[a.array.constructor.name] || 1) : 1, o = new Float32Array(n * k); for (let i = 0; i < n; i++) for (let j = 0; j < k; j++) o[i * k + j] = a.array[i * a.itemSize + j] * s; return o; };
    g.setAttribute('position', new T.BufferAttribute(pull(A.position, 3), 3));
    g.setAttribute('normal', new T.BufferAttribute(pull(A.normal, 3), 3));
    if (A.color) g.setAttribute('color', new T.BufferAttribute(pull(A.color, 3), 3));
    const uv = A.uv ? pull(A.uv, 2) : new Float32Array(n * 2); if (A.uv && !keepV) for (let i = 1; i < uv.length; i += 2) uv[i] = 1 - uv[i];
    g.setAttribute('uv', new T.BufferAttribute(uv, 2));
    if (A.skinIndex) { g.setAttribute('skinIndex', A.skinIndex); g.setAttribute('skinWeight', A.skinWeight); }
    g.setIndex(src.index); g.computeBoundingSphere(); g.computeBoundingBox(); return g;
  }
  // { 部品名: { pos, prims: [{ m: 素材名, g: 形状 }] } } に整える。画像つきの素材は src に、骨組みは rig（骨の名前と位置）に残す
  function tidy(gltf, file) {
    const skin = n => /^car_/.test(file) && /^LRT_(Paint|Gloss)$/.test(n); // 車体の塗装は GLB に焼いた展開図のまま使う（車端の画像を中間車も使う）
    const out = {};
    gltf.scene.children.forEach(node => { const prims = []; node.traverse(o => { if (o.isMesh) { const n = o.material.name.replace(/[._]\d+$/, ''), q = { m: n, g: clean(o.geometry, !!o.material.map || skin(n)) }; if (o.material.map) q.src = o.material; if (o.isSkinnedMesh) q.rig = o.skeleton.bones.map((b, i) => ({ name: b.name.replace(/[._]\d+$/, ''), pos: new T.Vector3().setFromMatrixPosition(o.skeleton.boneInverses[i].clone().invert()) })); prims.push(q); } }); out[node.name.replace(/^Rig_/, '')] = { pos: node.position.toArray(), prims }; });
    return out;
  }
  function loadAll() {
    const names = Object.keys(FILES), got = {}, total = names.reduce((t, k) => t + FILES[k], 0), out = {};
    if (!T || !T.GLTFLoader || !T.DRACOLoader || location.protocol === 'file:' || /[?&]noglb\b/.test(location.search)) { B.missing = names; return Promise.resolve(out); }
    const draco = new T.DRACOLoader(); draco.setDecoderPath(CDN); draco.setWorkerLimit(Math.min(4, Math.max(1, (navigator.hardwareConcurrency || 4) >> 1))); draco.preload();
    const loader = new T.GLTFLoader(); loader.setDRACOLoader(draco);
    const show = () => paint(0.02 + (LOAD_SHARE - 0.02) * names.reduce((t, k) => t + Math.min(1, got[k] || 0) * FILES[k], 0) / total, '車両と沿線の3Dモデルを読み込み中');
    return Promise.all(names.map(k => new Promise(done => {
      const end = v => { clearTimeout(timer); got[k] = 1; if (v) out[k] = v; else B.missing.push(k); show(); done(); };
      const timer = setTimeout(() => end(null), TIMEOUT);
      const go = left => loader.load(`assets/models/${k}.glb`, g => { try { end(tidy(g, k)); } catch (e) { console.warn('GLB', k, e); end(null); } }, e => { got[k] = Math.min(0.9, e.loaded / FILES[k]); show(); }, () => left ? setTimeout(go, 600, left - 1) : end(null)); // 通信の瞬断は2回まで取り直す
      go(2);
    }))).then(() => { draco.dispose(); if (B.missing.length) console.warn('GLB を読み込めなかったため従来モデルで表示します: ' + B.missing.join(', ')); return out; });
  }
  B.models = loadAll();
})();
