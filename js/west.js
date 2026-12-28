// 西側（JR宇都宮駅をまたぐ高架 → 大通り → 大谷街道 → 大谷資料館）の区画を組み立てる。
// 路線の座標は s=-u（u=宇都宮駅東口から西への距離）。横位置 lat は + が下り（芳賀方面）の右手＝大谷へ向かう電車の左手
window.LRT_WEST = ctx => {
  const { crop, kitTower, T, clamp, WD, WEST, WEND, CH, STATIONS, KIND, MAT, tier, sampleRoute, terrainY, railY, deckY, frame, rng, pick, tree, tuft, person, carStatic, strip, fine, unpack, projS, RO, RM, RA, bigSign, stationSign, wayMat, planeG, crossings, nearCross, isleOff, railK, wAt, YEL, WHITE, CARCOL } = ctx;
  const SP = WD.spot, SCEN = -8450, CONC = '#c9c5bb', CONC2 = '#a9a59b', RY = a => new T.Matrix4().makeRotationY(a), has = k => !!KIND[k];
  const HALL = [-313, -250], isle = s => s < -9640;

  // --- 地面の高さ：線路沿いの標高に、横断方向の起伏（標高データ）を足す ---
  const OFF = WD.off, cross = (i, lat) => { const R = WD.rel[i]; if (!R) return 0; if (lat <= OFF[0]) return R[0] / 10; const n = OFF.length; if (lat >= OFF[n - 1]) return R[n - 1] / 10; let j = 0; while (j < n - 2 && OFF[j + 1] < lat) j++; const v = q => (Math.abs(OFF[q]) <= 13 ? R[q] * 0.0 : R[q]) / 10; return v(j) + (v(j + 1) - v(j)) * (lat - OFF[j]) / (OFF[j + 1] - OFF[j]); };
  function ground(s, lat) { // 道路のある幅は線路と同じ高さにそろえる
    const u = -s, q = (u - WD.rel0) / 10; if (q < -8) return terrainY(s); const i = Math.floor(q), f = q - i, a = i < 0 ? 0 : cross(Math.min(i, WD.rel.length - 1), lat), c = i + 1 < 0 ? 0 : cross(Math.min(i + 1, WD.rel.length - 1), lat);
    let g = terrainY(s) + (a + (c - a) * f) * clamp((Math.abs(lat) - 18) / 14, 0, 1);
    if (s < -8860) for (const p of PADS) if (Math.abs(s - p.s) < 160) { const e = sampleRoute(s, lat), d = Math.max(...p.out(e.x, e.z), 0); if (d < 14) { const t = d / 14; g = p.y + (g - p.y) * t * t * (3 - 2 * t); } } // 名所の広場は平らにならす
    return g;
  }
  // 世界座標で名所の四角の外へどれだけ出ているか [線路方向, 横]
  const rect = ([s, l, w, d]) => { const p = sampleRoute(s, l), c = Math.cos(p.heading), n = Math.sin(p.heading); return { s, l, w, d, y: s < 0 ? terrainY(s) : 0, out: (x, z) => { const X = x - p.x, Z = z - p.z; return [Math.abs(c * X - n * Z) - w, Math.abs(n * X + c * Z) - d]; } }; };
  const PADS = [[-9133, -50, 40, 36], [-9204, -48, 30, 34], [-9694, -46, 52, 34], [-9705, 33, 36, 19], ...(has('OY_Plaza') ? [[-9040, 63, 26, 23]] : [])].map(rect);
  const near = (x, z, s0, m = 260) => { // いちばん近い線路上の点 [s, 距離]
    let b = 1e12, k = s0; for (let s = Math.max(-WEST, Math.round(s0 - m)); s <= s0 + m; s += 3) { const p = RA[s + WEST]; if (!p) continue; const d = (p.x - x) ** 2 + (p.z - z) ** 2; if (d < b) { b = d; k = s; } } return [k, Math.sqrt(b)];
  };
  const latOf = (x, z, s) => { const p = sampleRoute(s); return (x - p.x) * p.nx + (z - p.z) * p.nz; };
  const hAt = (x, z, s0) => { const [s] = near(x, z, s0); return ground(s, latOf(x, z, s)); };
  const lift = ci => { const m = ci * CH + CH / 2; return (x, z) => hAt(x, z, m); };

  // --- 建物 ---
  const world = (a, i = 4) => { const p = sampleRoute(a[0]), c = Math.cos(p.heading), s = Math.sin(p.heading); return unpack(a, i).map(([u, v]) => [p.x + c * u + s * v, p.z - s * u + c * v]); };
  const poly = (P, st = 4) => { const o = []; P.forEach((a, i) => { const q = P[(i + 1) % P.length], n = Math.max(1, Math.ceil(Math.hypot(q[0] - a[0], q[1] - a[1]) / st)); for (let k = 0; k < n; k++) o.push([a[0] + (q[0] - a[0]) * k / n, a[1] + (q[1] - a[1]) * k / n]); }); return o; };
  const EGR = has('EG_Glass') ? [[4.4, 45, -188, -30], [54, 84, -187, -62], [-50, -4.4, -187, -69]] : [], inE = (x, z) => EGR.some(r => x > r[0] && x < r[1] && z > r[2] && z < r[3]); // 東口の再開発の敷地
  const RECT = [[-150, -130, -168, -38], [-142, -60, -322, -80], ...(has('SW_Deck') ? [[-206, -120, -44, 102], [-220, -204, -44, -26], [-197, -138, -200, -40]] : []), ...EGR]; // 西口の駅ビル、在来線の構内
  // 東側の建物データのうち、新しい線路と駅構内に当たるもの
  const hitMemo = new Map();
  function hit(a) {
    if (hitMemo.has(a)) return hitMemo.get(a)[0]; const P = world(a), q = poly(P), h = q.some(([x, z]) => RECT.some(r => x > r[0] && x < r[1] && z > r[2] && z < r[3]) || near(x, z, -420, 420)[1] < (x < -204 && has('SW_Deck') ? 16.2 : 9.5));
    hitMemo.set(a, [h, P]); return h;
  }
  const inBox = (P, x, z, m) => { let x0 = 1e9, x1 = -1e9, z0 = 1e9, z1 = -1e9; P.forEach(p => { x0 = Math.min(x0, p[0]); x1 = Math.max(x1, p[0]); z0 = Math.min(z0, p[1]); z1 = Math.max(z1, p[1]); }); return x > x0 - m && x < x1 + m && z > z0 - m && z < z1 + m; };
  const EB = ctx.PLT ? ctx.PLT.W.filter(a => a[0] < CH) : [];
  // 駅の西側にある元データ（東側の区画に入っていた分）は、西口の区画で描く
  const mine = a => { if (!has('SW_Deck') || hit(a)) return false; const P = hitMemo.get(a)[1]; return P.reduce((t, p) => t + p[0], 0) / P.length < -150; };
  function trim(g) { // まとめて1つの形になっている建物から、線路に当たるものの面だけを抜く
    const L = EB.filter(a => hit(a) || mine(a)).map(a => hitMemo.get(a)[1]); if (!L.length) return g; const p = g.attributes.position, I = g.index, o = [];
    for (let i = 0; i < I.count; i += 3) { const a = I.getX(i), b = I.getX(i + 1), c = I.getX(i + 2), x = (p.getX(a) + p.getX(b) + p.getX(c)) / 3, z = (p.getZ(a) + p.getZ(b) + p.getZ(c)) / 3; if (!L.some(q => inBox(q, x, z, 0.4))) o.push(a, b, c); }
    const h = new T.BufferGeometry(); for (const k in g.attributes) h.setAttribute(k, g.attributes[k]); h.setIndex(o); return h;
  }
  // 名所を置く場所にある元データの建物は作らない [s, lat, 線路方向の半幅, 横の半幅]
  const CLEAR = [[-1645, -88, 40, 76], [-6897, 0, 19, 130], [-6772, -44, 34, 30], [-9133, -52, 42, 46], [-9204, -50, 34, 44], [-9696, -44, 58, 42], [-8921, 44, 22, 18], [-9705, 31, 38, 20], ...(has('OY_Plaza') ? [[-9040, 63, 27, 24], [-8790, -58, 26, 19]] : [])], CB = CLEAR.map(rect);
  const eastBox = EB.map(a => { const P = world(a); return [Math.min(...P.map(p => p[0])), Math.max(...P.map(p => p[0])), Math.min(...P.map(p => p[1])), Math.max(...P.map(p => p[1]))]; }).filter(b => b[1] < -120);
  function gone(a) {
    const L = unpack(a, 4), al = L.map(q => q[1]), m = (Math.min(...al) + Math.max(...al)) / 2, s = a[0] + (Math.min(...L.map(q => q[0])) + Math.max(...L.map(q => q[0]))) / 2;
    const P = world(a), mx = P.reduce((t, p) => t + p[0], 0) / P.length, mz = P.reduce((t, p) => t + p[1], 0) / P.length; if ((EGR.length && a[0] > -420 && P.some(p => inE(...p))) || (has('OY_Minka') && s < SCEN)) return true; // 大谷の建物は oyaTown が石蔵や民家で描く
    if (CB.some(q => Math.abs(s - q.s) < 260 && Math.max(...q.out(mx, mz)) < 2) || (s < SCEN && ROCKS.some(q => Math.hypot(q.x - mx, q.z - mz) < q.rad * q.sc + 3))) return true; if (a[0] > -900 && eastBox.some(b => P.some(p => p[0] > b[0] - 1 && p[0] < b[1] + 1 && p[1] > b[2] - 1 && p[1] < b[3] + 1))) return true;
    return poly(P, 5).some(([x, z]) => near(x, z, a[0], 200)[1] < (a[0] < SCEN ? (latOf(x, z, near(x, z, a[0], 200)[0]) > 0 ? 18.5 : 8.5) : a[0] > -845 ? 9 : 15.7));
  }
  const flat = a => { const P = world(a), y = Math.min(...P.map(p => hAt(p[0], p[1], a[0]))) - 0.05; return () => y; };

  // --- 面を張る道具 ---
  const at = (s, l, y) => { const p = sampleRoute(s); return [p.x + p.nx * l, y, p.z + p.nz * l]; };
  const steps = (A, Z, st) => { const o = []; for (let s = A; s < Z - 0.01; s = Math.min(Z, (Math.floor(s / st + 1e-6) + 1) * st)) o.push(s); o.push(Z); return o; };
  function sheet(b, m, A, Z, l0, l1, f, hex, st = 10, uv = 0.1, skip) { // 上向きの帯。l0,l1,f(s,l) は関数でもよい
    const F = q => typeof q === 'function' ? q : () => q, a = F(l0), c = F(l1), N = steps(A, Z, st);
    for (let i = 0; i < N.length - 1; i++) { const s = N[i], e = N[i + 1], P = [at(s, a(s), f(s, a(s))), at(s, c(s), f(s, c(s))), at(e, c(e), f(e, c(e))), at(e, a(e), f(e, a(e)))]; if (skip && skip(P)) continue; b.quad(m, null, P, hex, P.map(p => [p[0] * uv, p[2] * uv]), true); }
  }
  function wall(b, m, A, Z, l, y0, y1, hex, k, st = 5) { // 立ち上がり。k=+1 で lat の + 側を向く
    const N = steps(A, Z, st); for (let i = 0; i < N.length - 1; i++) { const s = N[i], e = N[i + 1], a0 = y0(s), a1 = y1(s), c0 = y0(e), c1 = y1(e); if (a1 - a0 < 0.01 && c1 - c0 < 0.01) continue; const P = [at(s, l, a0), at(e, l, c0), at(e, l, c1), at(s, l, a1)]; b.quad(m, null, k > 0 ? P : [P[1], P[0], P[3], P[2]], hex, [[0, 0], [1, 0], [1, 1], [0, 1]]); }
  }
  const TT = (x, y, z) => new T.Matrix4().makeTranslation(x, y, z), on = (s, lat, rot = 0, y = 0, sc = 1) => { const p = sampleRoute(s, lat); return RY(p.heading + rot).setPosition(p.x, ground(s, lat) + y, p.z).multiply(new T.Matrix4().makeScale(sc, sc, sc)); };

  // --- 地面：街は舗装、郊外は草地 ---
  function land(b, A, Z) {
    const mid = (A + Z) / 2, rel = -mid > WD.rel0 - 80, town = mid > -5400, inner = s => s < SCEN ? 0 : s > -840 ? 0 : 15.7;
    const stn = A > -801, C = rel ? [15.7, 20, 30, 45, 65, 90, 125, 170, 230, 420] : stn ? [15.7, 40, 70, 110, 160, 220, 300, 420] : [15.7, 420], RX = stn && sampleRoute(-645).x, over = stn ? (A > -640 ? P => P.some(p => p[0] < RX) : null) : null, // 駅前の急カーブで扇形に広がる地面が、低い田川へかぶさらないように切る
      m = town ? 'lot' : 'grass', hex = town ? '#c9c6be' : mid < SCEN ? '#d3e0a4' : '#dfe6b6';
    const y = (s, l) => ground(s, l) - (Math.abs(l) < 16 ? 0.10 : 0.24);
    const cuts = [A, ...[-840, -640, SCEN].filter(c => c > A && c < Z), Z];
    for (let i = 0; i < cuts.length - 1; i++) { const p = cuts[i], q = cuts[i + 1], n = inner((p + q) / 2); for (const k of [-1, 1]) { if (!n) sheet(b, m, p, q, k < 0 ? -15.7 : 0, k < 0 ? 0 : 15.7, (s, l) => terrainY(s) - 0.10, hex); for (let j = 0; j < C.length - 1; j++) sheet(b, m, p, q, k < 0 ? -C[j + 1] : C[j], k < 0 ? -C[j] : C[j + 1], y, hex, 10, 0.1, p >= -640 ? over || (stn ? P => P.some(v => v[0] < RX) : null) : null); } }
  }

  // --- 川：地面より少し上に水面を置き、両岸に石積みの護岸を立てる ---
  function water(b, ci) {
    const mid = ci * CH + CH / 2, W2 = [5.2, 15, 1.6];
    WD.water.forEach(a => {
      const k = a[0], w = W2[k], P = unpack(a, 1).map(([u, l]) => [u * 10, l]).filter(p => p); // unpack は両方を 1/10 にするので u を戻す
      for (let i = 0; i < P.length - 1; i++) {
        let [u0, l0] = P[i], [u1, l1] = P[i + 1]; if (Math.floor(-(u0 + u1) / 2 / CH) !== ci || Math.max(Math.abs(l0), Math.abs(l1)) > 240) continue;
        const fix = (u, l) => u > 8456 && u < 9240 && l > 0 ? Math.max(l, 24.2) : l; l0 = fix(u0, l0); l1 = fix(u1, l1);
        const A = at(-u0, l0, 0), C = at(-u1, l1, 0), L = Math.hypot(C[0] - A[0], C[2] - A[2]); if (L < 0.3 || L > 90) continue; const nx = -(C[2] - A[2]) / L, nz = (C[0] - A[0]) / L, ya = ground(-u0, l0) - 0.16, yc = ground(-u1, l1) - 0.16, ex = (C[0] - A[0]) / L * 0.8, ez = (C[2] - A[2]) / L * 0.8;
        const q = (d0, h0, d1, h1, m, hex) => { const pts = [[A[0] - ex + nx * d0, ya + h0, A[2] - ez + nz * d0], [C[0] + ex + nx * d0, yc + h0, C[2] + ez + nz * d0], [C[0] + ex + nx * d1, yc + h1, C[2] + ez + nz * d1], [A[0] - ex + nx * d1, ya + h1, A[2] - ez + nz * d1]]; const up = (pts[1][2] - pts[0][2]) * (pts[2][0] - pts[0][0]) - (pts[1][0] - pts[0][0]) * (pts[2][2] - pts[0][2]) > 0; const V = up ? pts : pts.reverse(); b.quad(m, null, V, hex, V.map(p => [p[0] * 0.05, p[2] * 0.05]), m === 'water' || h0 === h1); };
        q(-w, 0, w, 0, 'water', '#ffffff'); if (Math.min(Math.abs(l0), Math.abs(l1)) < 19 || l0 * l1 < 0) continue; // 橋の下
        const h = k === 1 ? 1.5 : 0.75; for (const e of [-1, 1]) { q(e * w * 0.94, 0, e * (w + h * 0.5), h, 'plain', '#aaa698'); q(e * (w + h * 0.5), h, e * (w + h * 0.5 + 0.7), h, 'plain', '#c8c4b6'); q(e * (w + h * 0.5 + 0.7), h, e * (w + h * 0.5 + 0.7 + h * 1.4), -0.05, 'grass', '#d3e0a4'); }
      }
    });
  }

  // --- 高架橋（駅の東の上り坂 → 駅の中 → 西口 → 田川 → 宮の橋） ---
  const D2 = s => s < -390 && s > -450 ? 6.5 : 4.25; // 床の半幅。停留場では広い
  function viaduct(b, grp, r, A, Z) {
    A = Math.max(A, -839); Z = Math.min(Z, -14); if (Z <= A) return;
    const parts = []; for (const [p, q] of [[A, Z]]) { const c = [p, ...[HALL[0], HALL[1], -450, -390].filter(x => x > p && x < q).sort((x, y) => x - y), q]; for (let i = 0; i < c.length - 1; i++) parts.push([c[i], c[i + 1]]); }
    for (const [p, q] of parts) {
      const m = (p + q) / 2; if (m > HALL[0] && m < HALL[1]) continue; const w = D2(m), under = s => Math.max(terrainY(s) - 0.1, railY(s) - 1.15);
      for (const k of [-1, 1]) {
        sheet(b, 'plain', p, q, k < 0 ? -w : 3.35, k < 0 ? -3.35 : w, s => railY(s) + 0.01, w > 5 ? '#d8d3c8' : CONC, 5);
        wall(b, 'plain', p, q, k * w, under, s => railY(s) + 0.34, '#d2cfc6', k); wall(b, 'plain', p, q, k * (w - 0.22), s => railY(s), s => railY(s) + 0.34, '#bdb9af', -k); sheet(b, 'plain', p, q, k < 0 ? -w : w - 0.22, k < 0 ? 0.22 - w : w, s => railY(s) + 0.34, '#dedbd2', 5);
        for (let s = Math.ceil(p / 2.5) * 2.5; s < q - 1; s += 2.5) if (!(m < -390 && m > -450 && k > 0 && s > -428 && s < -410)) b.inst(has('EG_Glass') && s > -262 ? (k < 0 && s > -196 && s < -118 ? 'EG_Noise' : 'EG_Glass') : 'Rail', frame(s + 1.25, k * (w - 0.11), 0.34));
        if (has('EG_Rib')) for (let s = Math.ceil(p / 6) * 6; s < q - 1; s += 6) if (s > -262 && s < -20) { const u = under(s), h = railY(s) + 0.10 - u; if (h < 0.5) continue; const c = sampleRoute(s, k * w); b.inst('EG_Rib', RY(c.heading + (k > 0 ? 0 : Math.PI)).setPosition(c.x, u, c.z).multiply(new T.Matrix4().makeScale(1, h, 1))); }
      }
      // 桁の下面
      const N = steps(p, q, 5); for (let i = 0; i < N.length - 1; i++) { const s = N[i], e = N[i + 1]; if (railY(s) - terrainY(s) < 1.4) continue; b.quad('plain', null, [at(s, w, under(s)), at(s, -w, under(s)), at(e, -w, under(e)), at(e, w, under(e))], '#8f8b82'); }
    }
    // 橋脚
    for (let s = Math.ceil(A / 24) * 24; s < Z; s += 24) { if (s > HALL[0] - 4 && s < HALL[1] + 4) continue; const g = terrainY(s), y = railY(s) - 1.15 - g; if (y < 2.6) continue; const wide = D2(s) > 5 ? 1.5 : 1, M = frame(s, 0, 0, true); if (has('JR_Pier')) { b.inst('JR_Pier', M.clone().multiply(new T.Matrix4().makeScale(1, y - 1.2, 1))); b.inst('JR_Cap', M.clone().multiply(TT(0, y, 0)).multiply(new T.Matrix4().makeScale(1, 1, wide))); } }
    // 西口：駅ビルの2階とつながる歩行者デッキ、地上へ下りる階段
    if (-419 >= A && -419 < Z) {
      const M = frame(-419, 0); b.box('plain', M, 0, -0.35, 12.0, 17, 0.7, 11.2, '#d8d3c8', { all: 1 }); b.flat('pave', M, 0, 0.012, 12.0, 17, 11.2, '#efe8dc', 0.3);
      for (const e of [-1, 1]) for (let i = 0; i < 4; i++) b.inst('Rail', M.clone().multiply(TT(e * 8.3, 0.0, 7.9 + i * 2.5)).multiply(RY(Math.PI / 2)));
      for (const x of [-7, 7]) b.cyl('plain', M, x, -4.0, 14, 0.45, 0.45, 6.8, CONC, 12);
      for (let i = 0; i < 12; i++) person(b, M.clone().multiply(TT(-7 + r() * 14, 0.02, 8 + r() * 8)).multiply(RY(r() * 6.3)), 0, 0, r);
      const g = new T.Group(); g.userData.own = grp.userData.own; g.applyMatrix4(M); grp.add(g); bigSign(g, '宇都宮駅西口  JR線・新幹線 →', 9, 0.9, 0, 3.6, 7.4, Math.PI, '#17345c', '#fff'); for (const x of [-4.2, 4.2]) b.cyl('metal', M, x, 1.9, 7.44, 0.07, 0.07, 3.8, '#55595c', 8);
    }
  }

  // --- 07 東武宇都宮駅前の段丘：軌道だけ緩い勾配に保ち、車道との段差を擁壁で受ける ---
  function terrace(b, A, Z) {
    A = Math.max(A, -2330); Z = Math.min(Z, -1860); if (Z <= A) return; const X = 5.96;
    for (const k of [-1, 1]) for (const [p, q, x] of [[A, Math.min(Z, -2126)], [Math.max(A, -2126), Math.min(Z, -2102), 1], [Math.max(A, -2102), Z]]) {
      if (q <= p) continue; const lo = s => Math.min(railY(s), terrainY(s)) - 0.02, hi = s => Math.max(railY(s), terrainY(s)), st = s => railY(s) - terrainY(s);
      for (const e of [k, -k]) wall(b, x ? 'asphalt' : 'plain', p, q, k * X, lo, hi, x ? '#fff' : '#b9b5aa', e); if (x) continue; // 交差点の中は笠石を置かず、すき間だけふさぐ
      const N = steps(p, q, 5); for (let i = 0; i < N.length - 1; i++) { const s = N[i], e = N[i + 1]; if (Math.max(Math.abs(st(s)), Math.abs(st(e))) < 0.12) continue; const c = [at(s, k * (X - 0.14), hi(s) + 0.14), at(s, k * (X + 0.14), hi(s) + 0.14), at(e, k * (X + 0.14), hi(e) + 0.14), at(e, k * (X - 0.14), hi(e) + 0.14)]; b.quad('plain', null, k > 0 ? c : c.reverse(), '#d8d5cb', undefined, true); for (const d of [-0.14, 0.14]) { const f = Math.sign(d), Y = [hi(s) - 0.02, hi(e) - 0.02, hi(e) + 0.14, hi(s) + 0.14], l = k * X + d, V = [at(s, l, Y[0]), at(e, l, Y[1]), at(e, l, Y[2]), at(s, l, Y[3])]; b.quad('plain', null, f > 0 ? V : [V[1], V[0], V[3], V[2]], '#cbc8bd'); } }
      for (let s = Math.ceil(p / 2.5) * 2.5; s < q - 2.5; s += 2.5) if (Math.abs(st(s)) > 0.4 && Math.abs(st(s + 2.5)) > 0.4 && !STATIONS.some(t => t.sd.some((d, i) => (i ? 1 : -1) === k && Math.abs(d - s) < 19))) { const a = at(s, k * X, hi(s) + 0.14), c = at(s + 2.5, k * X, hi(s + 2.5) + 0.14), M = frame(s + 1.25, k * X); M.elements[13] = (a[1] + c[1]) / 2; M.multiply(new T.Matrix4().makeRotationZ(Math.atan((c[1] - a[1]) / 2.5))); b.inst('Rail', M); }
    }
  }

  // --- 大谷の岩山 ---
  const LANE = 86.4; // 姿川の向こうの集落を通る小道
  const ROCKS = (() => { const r = rng(4242), o = []; let put = (k, s, l, rot, sc, rad) => { const p = sampleRoute(s, l), n = near(p.x, p.z, s, 300)[1]; if (n < rad * sc + (l > 0 ? 18 : 6.4)) return; if (CB.slice(3).some(q => Math.max(...q.out(p.x, p.z)) < rad * sc * 0.8)) return; if (o.some(q => Math.hypot(q.x - p.x, q.z - p.z) < (q.rad * q.sc + rad * sc) * 0.62)) return; o.push({ k, s, l, rot, sc, rad, x: p.x, z: p.z }); };
    if (!WD.rel) return o; const put0 = put; put = (k, s, l, ...a) => { if (has('OY_Plaza') && s < SCEN && s > -9330 && l > 0 && Math.abs(l - LANE) < a[2] * a[1] * 0.8 + 4) return; put0(k, s, l, ...a); };
    // 切り通し（大谷橋のすぐ先）
    put('OY_CutA', -8500, -26, 0, 0.62, 8); put('OY_CutB', -8538, -25, 0, 0.7, 8); put('OY_CutB', -8512, 44, Math.PI, 0.72, 8); put('OY_CragC', -8560, 62, 2.6, 0.7, 14);
    // 終点：切り立つ採石場の壁
    put('OY_CutA', -9612, -40, 0.1, 1.05, 10); put('OY_CutB', -9672, 64, Math.PI, 1.25, 10); put('OY_CutA', -9716, 66, Math.PI, 1.2, 10); put('OY_CutB', -9560, -32, 0, 1.0, 9);
    for (let u = 8470; u < 9700; u += 21) { // 進行方向の右手は岩山が迫り、左手は川の向こうに点在する
      const k = pick(r, ['OY_CragA', 'OY_CragB', 'OY_CragC', 'OY_CragA', 'OY_Low']), rad = { OY_CragA: 15, OY_CragB: 11, OY_CragC: 20, OY_Low: 7 }[k], v = u > 9040 ? 1 : 0.72;
      put(k, -u, -(24 + r() * 34 + (u < 9040 ? 26 : 0)), r() * 6.3, v * (0.6 + r() * 0.5), rad); if (r() < 0.62) put(k, -u - 9, (u > 9330 ? 40 : 58) + r() * 60, r() * 6.3, v * (0.5 + r() * 0.5), rad); if (r() < 0.6) put('OY_CragC', -u, -(92 + r() * 50), r() * 6.3, 0.9 + r() * 0.6, 20);
    } return o; })();
  function rocks(b, r, inC) {
    ROCKS.forEach(q => { if (!inC(q.s)) return; const p = sampleRoute(q.s, q.l), y = ground(q.s, q.l), cut = /Cut/.test(q.k), sy = has('OY_Ridge') ? { OY_CragA: 0.86, OY_CragB: 0.66 }[q.k] || 1 : 1; b.inst(q.k, RY(p.heading + q.rot).setPosition(p.x, y - 0.8, p.z).multiply(new T.Matrix4().makeScale(q.sc, q.sc * sy, q.sc))); if (has('OY_Ridge')) foot(b, r, q, p, y); // 細く高い岩は低くする
      const H = { OY_CragA: 26, OY_CragB: 33, OY_CragC: 20, OY_Low: 7, OY_CutA: 27, OY_CutB: 21 }[q.k] * q.sc * sy, W = { OY_CragA: 10, OY_CragB: 6, OY_CragC: 15, OY_Low: 3, OY_CutA: 18, OY_CutB: 15 }[q.k] * q.sc; b.woods = true; for (let i = 0, n = q.k === 'OY_Low' ? 2 : 7; i < n; i++) { const a = r() * 6.3, d = Math.sqrt(r()), M = RY(p.heading + q.rot).setPosition(p.x, y, p.z); tree(b, M, Math.cos(a) * d * W, cut ? -5 * q.sc + Math.sin(a) * d * 3 : Math.sin(a) * d * W * 0.45, 3 + r() * 3.5, r, r() < 0.6 ? 'cherry' : 'broad'); const L = b.I && ['Wood_A', 'Wood_B', 'Wood_C'].map(k => b.I[k]).filter(Boolean); void L; }
      // 岩の上へ載せる（木は足元の高さで作られるので、置いた直後に持ち上げる）
      ['Wood_A', 'Wood_B', 'Wood_C'].forEach(k => { const L = b.I && b.I[k]; if (!L) return; for (const e of L) if (!e.done) { e[0].elements[13] = y + H - 1.6; e.done = 1; } }); b.woods = false; });
  }
  function forest(b, r, A, Z) { // 岩のあいだの林
    b.woods = true; const n = tier() === 'low' ? 30 : 74; for (let i = 0; i < n; i++) { const s = A + r() * (Z - A), k = r() < 0.55 ? -1 : 1, l = k * (k < 0 ? 15 + r() * r() * 150 : 38 + r() * 130); const p = sampleRoute(s, l); if (CB.slice(3).some(q => Math.max(...q.out(p.x, p.z)) < 3)) continue; if (near(p.x, p.z, s, 200)[1] < (k < 0 ? 9 : 21)) continue; if (ROCKS.some(q => Math.hypot(q.x - p.x, q.z - p.z) < q.rad * q.sc)) continue; tree(b, on(s, l), 0, 0, 5 + r() * 6, r, r() < 0.35 ? 'zelkova' : 'broad'); }
    ['Wood_A', 'Wood_B', 'Wood_C'].forEach(k => { const L = b.I && b.I[k]; if (L) L.forEach(e => { e.done = 1; }); }); b.woods = false;
  }

  // --- 大谷の景観区間：線路の左（+）に2車線の道、その先に姿川と公園 ---
  function scenic(b, grp, r, A, Z) {
    const y = s => terrainY(s), k0 = 4.9, off = s => isleOff(s) * 1.0, e0 = s => k0 + off(s) + (s < -9604 ? 0.4 * clamp((-s - 9604) / 30, 0, 1) : 0), e1 = s => e0(s) + 7.0;
    sheet(b, 'asphalt', A, Z, e0, e1, s => y(s) + 0.012, '#e6e6e4', 5, 0.15);
    for (const [f, w] of [[s => e0(s) + 0.25, 0.14], [s => e1(s) - 0.4, 0.14]]) sheet(b, 'paint', A, Z, f, s => f(s) + w, s => y(s) + 0.026, WHITE, 5);
    for (let s = Math.ceil(A / 10) * 10; s < Z - 5; s += 10) sheet(b, 'paint', s, s + 5, q => (e0(q) + e1(q)) / 2 - 0.07, q => (e0(q) + e1(q)) / 2 + 0.07, q => y(q) + 0.026, YEL, 5);
    for (const [f, k] of [[e0, -1], [e1, 1]]) { const a = k < 0 ? s => f(s) - 0.3 : f, c = k < 0 ? f : s => f(s) + 0.3; sheet(b, 'kerb', A, Z, a, c, s => y(s) + 0.10, '#cfcbbd', 5); const N = steps(A, Z, 5); for (let i = 0; i < N.length - 1; i++) { const s = N[i], e = N[i + 1], l = q => f(q), V = [at(s, l(s), y(s)), at(e, l(e), y(e)), at(e, l(e), y(e) + 0.10), at(s, l(s), y(s) + 0.10)]; b.quad('kerb', null, k > 0 ? [V[1], V[0], V[3], V[2]] : V, '#aca898'); } }
    sheet(b, 'pave', A, Z, s => e1(s) + 0.3, s => e1(s) + 2.7, s => y(s) + 0.09, '#d9d6c6', 5, 0.3); // 大谷石を敷いた歩道
    for (let s = Math.ceil(A / 2.5) * 2.5; s < Z - 2.5; s += 2.5) if (s > -9330 && !nearCross(s, 12) && !(has('OY_Plaza') && BRID.some(q => Math.abs(s + 1.25 - q[0]) < q[1] / 2 + 0.9))) b.inst('Rail', on(s + 1.25, e1(s) + 2.85, 0, 0.06)); // 川沿いの柵
    for (let s = Math.ceil(A / 40) * 40; s < Z; s += 40) { const M = on(s, e1(s) + 2.2); b.cyl('metal', M, 0, 2.1, 0, 0.05, 0.07, 4.2, '#3d3a34', 8); b.box('plain', M, 0, 4.25, 0, 0.34, 0.36, 0.34, '#2f2d28'); b.box('lamp', M, 0, 4.22, 0, 0.26, 0.24, 0.36, '#fff', { all: 1 }); b.flat('pool', M, 0, 0.1, -1.5, 12, 11, '#fff', 0, [[0, 0], [1, 0], [1, 1], [0, 1]]); }
    // 右手の石塀・石蔵・店先
    for (let s = Math.ceil(A / 8) * 8; s < Z - 8; s += 8) { const u = -s; if (u > 9080 || CLEAR.slice(3).some(([c, , w]) => Math.abs(s - c) < w - 6)) continue; if ((u / 8 | 0) % 7 < 5 && has('OY_Wall')) b.inst('OY_Wall', on(s + 4, -7.6)); }
    for (let s = Math.ceil(A / 34) * 34; s < Z; s += 34) { const u = -s; if (u < 8580 || u > 9070) continue; if (has('OY_Store')) b.inst('OY_Store', on(s, -13.5 - r() * 2, (r() - 0.5) * 0.12)); if (r() < 0.6 && u < 8880) b.inst('OY_Store', on(s + 12, 48 + r() * 6, Math.PI)); }
    for (let i = 0; i < 40; i++) { const s = A + r() * (Z - A), l = r() < 0.5 ? -(5.0 + r() * 2.0) : e1(s) + 3.4 + r() * 3, w = 0.6 + r() * 0.7; if (s < -9600) continue; tuft(b, on(s, l), 0, 0, w, w * 0.7, pick(r, ['#8f9a4e', '#a9a468', '#7c8a4a', '#bfae7c']), r); }
    for (let s = Math.ceil(A / 14) * 14; s < Z; s += 14) if (s < -9330 && s > -9590) tree(b, on(s, e1(s) + 5 + r() * 4), 0, 0, 4.5 + r() * 2.5, r, 'cherry');
    for (let i = 0; i < 9; i++) { const s = A + r() * (Z - A); person(b, on(s, e1(s) + 1.2 + r(), (r() < 0.5 ? 0 : Math.PI), 0.1), 0, 0, r); }
    // 姿川を渡る小さな橋の高欄
    for (const u of [9270, 9477]) if (-u >= A && -u < Z) for (const l of [-4.6, 4.6]) for (let i = -5; i < 5; i++) b.inst('Rail', on(-u + 1.25 + i * 2.5, l, 0, 0.05));
  }

  // --- 西口の駅前広場：バスの環状路・タクシーの列・歩行者デッキ。x, z は世界座標 ---
  const LP = [[0, 0], [1, 0], [1, 1], [0, 1]], rel = P => P.map(p => [p[0] - RO[0], p[1] - RO[1]]);
  function roads(b, L) { // 交わる所では白線と縁石を切る
    L = L.map(([P, w, y, dash]) => ({ P: fine(rel(P), 1.5), w, y, dash }));
    L.forEach(q => { const { P, w, y, dash } = q, off = d => { const o = []; let c = null; P.forEach((p, i) => { const a = P[Math.max(0, i - 1)], e = P[Math.min(P.length - 1, i + 1)], l = Math.hypot(e[0] - a[0], e[1] - a[1]) || 1, x = p[0] - (e[1] - a[1]) / l * d, z = p[1] + (e[0] - a[0]) / l * d; if (L.some(k => k !== q && k.P.some(v => Math.hypot(v[0] - x, v[1] - z) < k.w / 2 + 0.25))) { c = null; return; } if (!c) o.push(c = []); c.push([x, z]); }); return o.filter(v => v.length > 1); };
      strip(b, 'asphalt', P, 0, w, y, '#e6e6e4'); for (const k of [-1, 1]) { off(k * (w / 2 - 0.35)).forEach(v => strip(b, 'paint', v, 0, 0.13, y + 0.022, WHITE)); off(k * (w / 2 + 0.09)).forEach(v => strip(b, 'kerb', v, 0, 0.2, y + 0.06, '#cfcbbd')); } if (dash) off(0).forEach(v => { for (let i = 0; i + 3 < v.length; i += 6) strip(b, 'paint', v.slice(i, i + 3), 0, 0.13, y + 0.022, WHITE); }); }); }
  const lamp = (b, M) => { b.inst('SW_Light', M); b.flat('pool', M, 0, 0.05, 0, 17, 17, '#fff', 0, LP); };
  function busAt(b, M, hex) { b.inst('Bus', M, hex); for (const x of [3.1, -2.9]) for (const z of [-1, 1]) b.inst('ParkWheel', M.clone().multiply(RY(z > 0 ? 0 : Math.PI).setPosition(x, 0.48, z * 1.07).scale(new T.Vector3(0.48, 0.48, 0.28)))); b.flat('blob', M, 0, 0.02, 0, 11.6, 3.7, '#fff', 0, LP); }
  function plaza(b, grp, r) {
    if (!has('SW_Deck')) return; const I = TT(0, 0, 0), C = [-168, 54]; b.inst('SW_Deck', TT(-176, 0, 24));
    b.flat('pave', I, -169, -0.07, -58, 54, 284, '#e4ddcf', 0.22); b.flat('pave', I, -168, -0.068, 96, 60, 40, '#e4ddcf', 0.22);
    const ring = []; for (let i = 0; i <= 48; i++) ring.push([C[0] + 18 * Math.cos(i * Math.PI / 24), C[1] + 18 * Math.sin(i * Math.PI / 24)]); roads(b, [[ring, 9, -0.04, 1], [[[-168.5, 35], [-169, 24], [-171.5, 14.5], [-180, 9.6], [-196, 8.4], [-218, 7.7]], 6.6, -0.045], [[[-177.4, 36], [-176.8, 24], [-178, 8], [-181.5, -6], [-187, -14.5], [-198, -14], [-208, -10.4], [-218, -8.2]], 6.6, -0.05], [[[-190, -17], [-192, -40], [-188.5, -80], [-182.5, -120], [-177.5, -152], [-171, -184]], 6.8, -0.055, 1]]);
    // 中央の島：植え込み・桜・餃子の石像
    b.cyl('plain', I, C[0], 0.02, C[1], 13.3, 13.4, 0.2, '#cbc6b8', 40); b.cyl('grass', I, C[0], 0.16, C[1], 9.4, 9.6, 0.12, '#cfe0a0', 32); if (has('SW_Gyoza')) b.inst('SW_Gyoza', TT(C[0] - 4, 0.12, C[1] - 10.8).multiply(RY(Math.PI)));
    for (const [x, z, h, k] of [[0, 1, 8.5, 'zelkova'], [-5, 4, 5.4, 'cherry'], [5.4, 3.4, 5.8, 'cherry'], [1, -5.6, 5.2, 'cherry']]) tree(b, TT(C[0] + x, 0.2, C[1] + z), 0, 0, h, r, k);
    // 乗り場と待機中のバス
    [-0.35, 0.35, 1.05, 1.75, 2.45].forEach((a, i) => { const c = Math.cos(a), s = Math.sin(a), M = TT(C[0] + 25.4 * c, 0, C[1] + 25.4 * s).multiply(RY(Math.atan2(-c, -s))); b.inst('SW_Bus', M); for (let j = 0; j < 4; j++) person(b, M.clone().multiply(TT(-4 + r() * 8, 0.16, -0.2 + r() * 0.9)).multiply(RY((r() - 0.5) * 1.4)), 0, 0, r); if (i !== 1) busAt(b, TT(C[0] + 20.6 * c, -0.03, C[1] + 20.6 * s).multiply(RY(-(a + 0.02) - Math.PI / 2)), ['#c23a2c', '#1f7a4a', '#c23a2c', '#e9e4d6', '#1f7a4a'][i]); });
    // 客待ちのタクシー
    for (let i = 0; i < 9; i++) { const t = i / 8, z = -44 - t * 58, x = -191.4 + t * 6.1 + 5.0; carStatic(b, TT(x, -0.04, z).multiply(RY(-Math.PI / 2 - 0.1)), i % 4 === 1 ? '#f3c400' : i % 4 === 3 ? '#e8e6df' : '#15171b', false); }
    for (const [x, z] of [[-196, -30], [-197, -70], [-191, -112], [-186, -146], [-146, 30], [-143, 78], [-160, 84], [-196, 80], [-158, 14], [-190, 28]]) lamp(b, TT(x, -0.05, z).multiply(RY(r() * 3)));
    for (const [x, z] of [[-198, -46], [-199, -58], [-196, -84], [-194, -98], [-190, -126], [-188, -138], [-146, 18], [-144, 90], [-156, 90], [-170, 90], [-184, 88]]) { tree(b, TT(x, -0.05, z), 0, 0, 5.8 + r() * 1.8, r, 'zelkova'); b.box('plain', TT(x, 0, z), 0, 0.10, 0, 1.7, 0.26, 1.7, '#a7a296'); }
    for (let i = 0; i < 46; i++) { const q = i % 3, p = q === 0 ? [-157 + r() * 6, 7.72, -50 + r() * 70] : q === 1 ? [-198 + r() * 40, 7.72, 20.4 + r() * 5] : [-163 + r() * 17, -0.05, -36 + r() * 62]; person(b, TT(...p).multiply(RY(r() * 6.3)), 0, 0, r); }
    // 広場の東を囲む新しい駅ビル
    const P = rel([[-138, -34], [-122, -34], [-122, 80], [-138, 80]]); if (b.hb) { kitTower(b.hb, P, 26.4, 'mall', r, true); b.lb.box('glass', I, -130, 13.2, 23, 16, 26.4, 114, '#fff', { uvs: 1 / 13, top: '#9b9a95' }); } else b.box('glass', I, -130, 13.2, 23, 16, 26.4, 114, '#fff', { uvs: 1 / 13, top: '#9b9a95' });
    bigSign(grp, '宇都宮駅西口', 15, 2.3, -138.45, 20.4, 22, -Math.PI / 2, '#f4f3ee', '#17345c');
  }
  // 高架の下を通る大通り：両側2車線ずつと歩道、田川に架かる宮の橋
  function avenue(b, r, A, Z) {
    A = Math.max(A, -839); Z = Math.min(Z, -556); if (Z <= A || !has('SW_Light')) return; const y = d => s => terrainY(s) + d, X = [-642, -616], cutx = f => { for (const [p, q] of [[A, Math.min(Z, X[0])], [Math.max(A, X[1]), Z]]) if (q > p) f(p, q); };
    for (const k of [-1, 1]) {
      const L = (m, p, q, a, c, d, hex, st = 5, uv = 0.15) => sheet(b, m, p, q, k < 0 ? -c : a, k < 0 ? -a : c, y(d), hex, st, uv);
      L('asphalt', A, Z, 4.5, 11.5, -0.03, '#e6e6e4'); cutx((p, q) => { L('paint', p, q, 4.75, 4.9, -0.012, WHITE); L('paint', p, q, 11.1, 11.25, -0.012, WHITE); L('kerb', p, q, 11.5, 11.7, 0.09, '#cfcbbd'); L('pave', p, q, 11.7, 15.7, 0.08, '#e6dccf', 5, 0.3); wall(b, 'kerb', p, q, k * 11.5, y(-0.03), y(0.09), '#aca898', -k); });
      for (let s = Math.ceil(A / 10) * 10; s < Z - 5; s += 10) if (s < X[0] - 6 || s > X[1]) L('paint', s, s + 5, 7.95, 8.08, -0.012, WHITE);
      for (let s = Math.ceil(A / 14) * 14, i = 0; s < Z; s += 14, i++) { if ((s > -700 && s < -608) || nearCross(s, 10)) continue; const M = frame(s, k * 13.4, 0, true); if (i % 3 === 1) lamp(b, M); else { tree(b, M, 0, 0, 5.6 + r() * 1.4, r, 'zelkova'); b.box('plain', M, 0, 0.11, 0, 1.3, 0.1, 1.3, '#6b6257'); } if (r() < 0.8) person(b, frame(s + 5 + r() * 4, k * (12.6 + r() * 2.4), 0.08, true, r() < 0.5 ? 0 : Math.PI), 0, 0, r); }
      for (let s = A + 6 + r() * 14; s < Z - 6; s += 15 + r() * 26) if (s < X[0] - 6 || s > X[1] + 4) carStatic(b, frame(s, k * (r() < 0.5 ? 6.3 : 9.7), -0.02, true, k < 0 ? 0 : Math.PI), pick(r, CARCOL), false);
      for (let s = Math.max(A, -692); s < Math.min(Z, -646); s += 2.5) { b.inst('Rail', frame(s + 1.25, k * 15.8, 0.08, true)); if (Math.abs(s + 692) < 1.3 || Math.abs(s + 648) < 1.3) b.box('plain', frame(s, k * 15.8, 0, true), 0, 0.75, 0, 0.7, 1.5, 0.7, '#bdb7a8'); }
      if (A <= -646 && Z >= -692) wall(b, 'plain', Math.max(A, -692), Math.min(Z, -646), k * 15.95, y(-1.4), y(0.08), '#b7b2a5', k);
    }
    cutx((p, q) => { p = Math.max(p, -800); if (q <= p) return; sheet(b, 'pave', p, q, -4.5, 4.5, y(0.05), '#cfc8ba', 5, 0.3); for (const k of [-1, 1]) wall(b, 'kerb', p, q, k * 4.5, y(-0.03), y(0.05), '#aca898', k); });
  }

  // --- 名所と、区画ごとの追加 ---
  function sights(b, grp, r, inC) {
    const G = M => { const g = new T.Group(); g.userData.own = grp.userData.own; g.applyMatrix4(M); grp.add(g); return g; };
    if (inC(-280) && has('JR_Hall')) { const M = TT(-97, 0, -199); for (const k of ['JR_Hall', 'JR_Yard', 'JR_West', 'JR_Portal']) if (has(k)) b.inst(k, M);
      for (const e of [-1, 1]) for (let i = 0; i < 20; i++) person(b, M.clone().multiply(TT(-26 + r() * 56, 7.82, e * (7.2 + r() * 5.4))).multiply(RY(r() * 6.3)), 0, 0, r); // コンコースを行き交う人
      for (const e of [-1, 1]) { const g = G(M); for (const x of [-22.5, 1.5]) bigSign(g, x < 0 ? '← 西口   JR線・新幹線   東口 →' : 'JR線・新幹線 のりば', 3.3, 0.5, x, 12.225, e * 7.28, e > 0 ? Math.PI : 0, '#17345c', '#fff'); }
      // 駅前広場：道路をよけて木と客待ちの車を置く
      const RD = []; WD.R.forEach(a => { if (a[1] < 760) for (const p of fine(unpack(a, 2).map(([u, l]) => { const q = sampleRoute(-u * 10, l); return [q.x, q.z]; }), 6)) RD.push([p[0], p[1], a[0] / 20]); });
      const FP = WD.W.filter(a => a[0] > -760).map(a => world(a)); for (const [x0, x1, z0, z1, n] of [[-330, -205, -230, 130, 120], [-62, -22, -250, -70, 20]]) for (let i = 0; i < n; i++) { const x = x0 + r() * (x1 - x0), z = z0 + r() * (z1 - z0); if (FP.some(q => inBox(q, x, z, 4)) || (Math.abs(z) < 19 && x < -205) || near(x, z, -420, 420)[1] < 9 || RD.some(q => Math.hypot(q[0] - x, q[1] - z) < q[2] + 2.4)) continue; const N = TT(x, -0.2, z); if (i % 4) { tree(b, N, 0, 0, 5 + r() * 3, r, 'zelkova'); b.box('plain', N, 0, 0.12, 0, 2.2, 0.24, 2.2, '#b9b4a8'); } else for (let j = 0; j < 3; j++) carStatic(b, N.clone().multiply(RY(i)).multiply(TT(0, 0, j * 2.7)), pick(r, CARCOL), false); } }
    if (inC(-1645) && has('WT_Shrine')) { // 05 馬場町：二荒山神社
      const S = -1645; b.inst('WT_Torii', on(S, -19.6, 0, 0, 1.32)); b.inst('WT_Shrine', on(S, -46)); b.flat('pave', on(S, -31, 0, 0.03), 0, 0, 0, 72, 30, '#e3ddcf', 0.25); b.flat('pave', on(S, -31, 0, 0.045), 0, 0, 0, 9, 30, '#c9c3b4', 0.5); for (const l of [-25, -29.5, -34, -38.5, -43]) for (const e of [-1, 1]) b.inst('WT_Lantern', on(S + e * 6.6, l, 0, 0, 1.1));
      // 石段の途中と上の灯籠、丘をおおう杉と広葉樹（足元は丘の高さに合わせる）
      const SM = on(S, -46), hill = (x, z) => { const a = Math.abs(x), f = a < 7.5 ? 1 : a < 16 ? 1 - 0.14 * (a - 7.5) / 8.5 : a < 24 ? 0.86 - 0.31 * (a - 16) / 8 : Math.max(0, 0.55 - 0.55 * (a - 24) / 10); return z > 0 ? 0 : 13.77 * Math.min(1, -z / 38.55) * f; }, put = (x, z) => SM.clone().multiply(TT(x, hill(x, z), z));
      for (const z of [-11.7, -24.6]) for (const e of [-1, 1]) b.inst('WT_Lantern', put(e * 8.7, z)); for (const z of [-41, -46, -52]) for (const e of [-1, 1]) b.inst('WT_Lantern', SM.clone().multiply(TT(e * (z > -42 ? 9.4 : 14.5), 13.77, z)));
      const hw = b.woods; b.woods = true; for (let i = 0; i < 96; i++) { const e = i % 2 ? 1 : -1, z = -3.5 - r() * 74, x = e * ((z > -39 ? 10.5 : 21.5) + r() * (z > -39 ? 22 : 13)), y = hill(x, z) - 0.3, h = 7 + r() * 5.5 + (z < -44 ? 3 : 0), k = r() < 0.34 ? 'cedar' : 'broad', n0 = {}; tree(b, SM.clone().multiply(TT(x, y, z)), 0, 0, h, r, k, 0); void n0; } b.woods = hw;
      for (const e of [-1, 1]) for (let i = 0; i < 4; i++) { const M = on(S + e * (17 + i * 5.2), -26 - (i % 2) * 11); tree(b, M, 0, 0, 6 + r() * 2, r, 'zelkova'); b.box('plain', M, 0, 0.24, 0, 2.6, 0.44, 2.6, '#a9a497'); } for (let i = 0; i < 26; i++) person(b, on(S + (r() - 0.5) * (i % 2 ? 60 : 12), -18 - r() * 26, r() * 6.3, 0.04), 0, 0, r); for (let i = 0; i < 12; i++) { const q = 1 + (r() * 90 | 0), z = -(q * 0.33 + (q > 64 ? 4.8 : q > 32 ? 2.4 : 0)) + 0.16; person(b, SM.clone().multiply(TT((r() - 0.5) * 12, q * 0.145, z)).multiply(RY(r() < 0.5 ? 0 : Math.PI)), 0, 0, r); }
      if (has('SW_Light')) for (const e of [-1, 1]) for (const l of [-22, -40]) lamp(b, on(S + e * 12.5, l)); { const g = G(on(S, -18.4)); for (const e of [-1, 1]) { bigSign(g, e < 0 ? 'バンバ広場' : '宇都宮二荒山神社', 3.6, 0.7, e * 11.5, 1.5, 0, 0, '#3d342a', '#f3ead2'); b.box('plain', on(S, -18.5), e * 11.5, 0.95, 0, 3.9, 1.9, 0.12, '#3d342a', { all: 1 }); } }
    }
    if (inC(-6897) && has('WT_Expwy')) b.inst('WT_Expwy', on(-6897, 0));
    if (inC(-6772)) { // 15 大谷スマートIC前：パークアンドライド
      const M = on(-6772, -44, 0, 0); b.flat('asphalt', M, 0, -0.1, 0, 62, 46, '#dededc'); for (const z of [-15, -5, 7, 17]) for (let i = -10; i < 11; i++) { b.flat('paint', M, i * 2.7, -0.085, z, 0.11, 4.8, WHITE); if (i < 10 && r() < 0.62) carStatic(b, M.clone().multiply(RY(Math.PI / 2).setPosition(i * 2.7 + 1.35, -0.1, z)), pick(r, CARCOL), Math.abs(z) > 6); } if (has('WT_Arrow')) b.inst('WT_Arrow', on(-6738, -19));
    }
    if (inC(-8921) && has('WT_Terrace')) b.inst('WT_Terrace', on(-8921, 41, Math.PI));
    if (inC(-9133) && has('OY_Kannon')) { b.inst('OY_Kannon', on(-9133, -62)); if (has('OY_Plaza')) { b.inst('OY_Plaza', on(-9133, -62)); wallTop(b, r); } b.flat('pave', on(-9133, -36, 0, has('OY_Plaza') ? -0.03 : 0.06), 0, 0, 0, 46, 52, '#dcd8c8', 0.25); for (let i = 0; i < 12; i++) person(b, on(-9133 + (r() - 0.5) * 34, -16 - r() * 36, r() * 6.3, 0.07), 0, 0, r); const g = G(on(-9112, -9.4, 0, 0)); bigSign(g, '平和観音 →', 3.2, 0.7, 0, 1.9, 0.1, 0, '#4a3a28', '#f3ead2'); b.box('plain', on(-9112, -9.5), 0, 1.15, 0, 3.4, 2.3, 0.14, '#4a3a28', { all: 1 }); }
    if (inC(-9204) && has('OY_Temple')) { b.inst('OY_Temple', on(-9204, -32)); if (has('WT_Lantern')) for (const l of [-9.5, -13, -16.5]) for (const e of [-1, 1]) b.inst('WT_Lantern', on(-9204 + e * 4.6, l, 0, 0.04, 0.8)); if (has('OY_Rubble')) for (const e of [-1, 1]) { b.inst('OY_Rubble', on(-9204 + e * 27, -30, e, 0, 0.8)); for (let i = 0; i < 5; i++) tree(b, on(-9204 + e * (13 + i * 3.2), -23 - r() * 3), 0, 0, 1.1 + r() * 0.7, r, 'shrub'); } b.flat('pave', on(-9204, -20, 0, 0.05), 0, 0, 0, 22, 34, '#d5d0be', 0.25); }
    if (inC(-9700) && has('OY_Museum')) {
      const M = on(-9694, -37); b.inst('OY_Museum', M); b.flat('pave', M, 0, 0.03, 12, 96, 36, '#dbd8c9', 0.22); for (let i = 0; i < 16; i++) person(b, M.clone().multiply(TT((r() - 0.5) * 60, 0.03, 9 + r() * 14)).multiply(RY(r() * 6.3)), 0, 0, r);
      const N = on(-9705, 27); b.flat('asphalt', N, 0, 0.02, 2, 52, 26, '#dededc'); for (let i = -8; i < 9; i++) { b.flat('paint', N, i * 2.8, 0.035, 8, 0.11, 5, WHITE); if (i < 8 && r() < 0.6) carStatic(b, N.clone().multiply(RY(Math.PI / 2).setPosition(i * 2.8 + 1.4, 0.02, 8)), pick(r, CARCOL), false); } const g = G(N); b.cyl('metal', N, 22, 2, -8, 0.07, 0.07, 4, '#8d9294', 8); bigSign(g, 'P', 1.1, 1.1, 22, 3.6, -8.1, Math.PI, '#1c56a8', '#fff');
    }
    for (const [s, t] of [[-1290, '宮島町通り'], [-3560, '栃木県立美術館'], [-5420, '宇都宮環状線'], [-6700, '大谷スマートIC'], [-8340, '大谷橋  姿川'], [-8475, '大谷の切り通し'], [-9345, '大谷景観公園']]) if (inC(s)) { const M = on(s, -14.6); if (s < SCEN) continue; b.cyl('metal', M, 0, 1.5, 0, 0.05, 0.05, 3.0, '#6d6a60', 8); const g = G(M); bigSign(g, t, 2.6, 0.56, 0, 2.8, 0.08, 0, '#5a4630', '#f5efdf'); }
  }

  // --- 大谷：岩の足元、尾根、集落・田畑・林。地面は land() と同じ折れ線の高さに合わせる ---
  const BAND = [15.7, 20, 30, 45, 65, 90, 125, 170, 230, 420], SC = (x, y, z) => new T.Matrix4().makeScale(x, y, z);
  const landY = (s, l) => { const k = l < 0 ? -1 : 1, a = Math.abs(l); let j = 0; while (j < BAND.length - 2 && BAND[j + 1] < a) j++; const g = q => ground(q, k * BAND[j]) + (ground(q, k * BAND[j + 1]) - ground(q, k * BAND[j])) * clamp((a - BAND[j]) / (BAND[j + 1] - BAND[j]), 0, 1), s0 = Math.floor(s / 10) * 10, f = (s - s0) / 10; return g(s0) * (1 - f) + g(s0 + 10) * f - 0.24; };
  const onL = (s, l, rot = 0, y = 0, sc = 1) => { const p = sampleRoute(s, l); return RY(p.heading + rot).setPosition(p.x, landY(s, l) + y, p.z).multiply(SC(sc, sc, sc)); };
  const BRID = [[-9040, 7.2], [-8700, 3.2]]; // 姿川に架かる橋 [s, 幅]
  // 岩の足元：岩屑・下草・低木で、地面からいきなり生えて見えないようにする
  function foot(b, r, q, p, y) {
    const R = q.rad * q.sc, n = q.k === 'OY_Low' ? 3 : 6, h0 = p.heading + q.rot; for (let i = 0; i < n; i++) { const a = (i + r() * 0.6) / n * 6.283, e = R * (0.82 + r() * 0.22), x = p.x + Math.cos(a) * e, z = p.z + Math.sin(a) * e * 0.8, [s, d] = near(x, z, q.s, 120), l = latOf(x, z, s); if (d < (l > 0 ? 38 : 9.5) || CB.slice(3).some(c => Math.max(...c.out(x, z)) < 2)) continue; const g = landY(s, l) + 0.05, M = RY(h0 + a).setPosition(x, g, z); if (i % 2 === 0) { const sc = 0.45 + r() * 0.5; b.inst('OY_Rubble', M.clone().multiply(SC(sc, sc, sc))); } for (let j = 0; j < 3; j++) { const o = [(r() - 0.5) * 6, (r() - 0.5) * 4]; if (j < 1) tree(b, M, o[0], o[1], 1.2 + r() * 1.2, r, 'shrub'); else tuft(b, M, o[0], o[1], 1 + r() * 0.9, 0.7 + r() * 0.5, pick(r, ['#8f9a4e', '#7c8a4a', '#6d8040']), r); } }
  }
  // 隣りあう岩を低い尾根でつなぐ
  const RIDGE = has('OY_Ridge') ? (() => { const o = []; ROCKS.forEach((a, i) => { let n = 0; for (let j = i + 1; j < ROCKS.length && n < 1; j++) { const c = ROCKS[j], dx = c.x - a.x, dz = c.z - a.z, d = Math.hypot(dx, dz); if (Math.sign(a.l) !== Math.sign(c.l) || d < 20 || d > 74) continue; const L = (d + 16) / 62, x = (a.x + c.x) / 2, z = (a.z + c.z) / 2, s = (a.s + c.s) / 2, w = 0.62 + 0.3 * L; let ok = true; for (let t = -0.5; t <= 0.51 && ok; t += 0.125) { const X = x + dx * t * 1.1, Z = z + dz * t * 1.1, e = near(X, Z, s, 200), l = latOf(X, Z, e[0]); if (e[1] < 9 * w + (l > 0 ? 40 : 7) || (l > 0 && e[0] > -9330 && Math.abs(l - LANE) < 9 * w + 4) || CB.slice(3).some(q => Math.max(...q.out(X, Z)) < 7 * w)) ok = false; } if (!ok) continue; n++; o.push({ s, x, z, ry: -Math.atan2(dz, dx), L, w }); } }); return o; })() : [];
  function ridges(b, r, inC) { RIDGE.forEach(q => { if (!inC(q.s)) return; const [s] = near(q.x, q.z, q.s, 120), y = landY(s, latOf(q.x, q.z, s)), h = 0.62 + r() * 0.4, M = RY(q.ry).setPosition(q.x, y - 0.6, q.z); b.inst('OY_Ridge', M.clone().multiply(SC(q.L, h, q.w))); b.woods = true; for (let i = 0; i < 6; i++) tree(b, M, (r() - 0.5) * 44 * q.L, (r() - 0.5) * 3, 3.4 + r() * 3, r, 'broad'); for (let i = 0; i < 6; i++) tree(b, M, (r() - 0.5) * 54 * q.L, (i % 2 ? 1 : -1) * 8.6 * q.w, 3 + r() * 3.5, r, i % 3 ? 'broad' : 'cherry'); b.woods = false; }); }
  // 平和観音の壁の上と両脇の緑
  function wallTop(b, r) {
    const M = on(-9133, -62), top = [[-34, -25, 24, 1.5], [-25, -17, 31, -1.8], [-17, -9.6, 36, -4.4], [-9.6, 9.6, 37.5, -9.5], [9.6, 17, 37, -4], [17, 26, 32, -1.2], [26, 35, 26, 2.2]]; b.woods = true;
    for (const [x0, x1, H, z] of top) for (let i = 0; i < (x1 - x0) / 1.7; i++) tree(b, M.clone().multiply(TT(x0 + r() * (x1 - x0), H - 0.7, z - 1.4 - r() * 9)), 0, 0, 3 + r() * 3.4, r, r() < 0.3 ? 'cherry' : 'broad');
    for (const e of [-1, 1]) for (let i = 0; i < 9; i++) tree(b, M.clone().multiply(TT(e * (36 + r() * 6), 0, -14 + r() * 26)), 0, 0, 5 + r() * 5, r, 'broad');
    // 四角い壁に見えないように、両端と上の角を自然の岩で崩す
    for (const [k, x, y, z, a, sx, sy, sz] of [['OY_CragA', -36, -0.8, -7, 0.3, 0.9, 0.84, 0.85], ['OY_CragA', 37, -0.8, -7, 2.9, 0.9, 0.90, 0.85], ['OY_CragC', -26, 14, -15, 0.1, 0.62, 0.95, 0.5], ['OY_CragC', 27, 14, -15, 3.2, 0.62, 1.0, 0.5], ['OY_Low', -21, 27.5, -9, 0.4, 0.95, 0.9, 1.1], ['OY_Low', 21.5, 28.5, -9, 2.1, 0.95, 0.9, 1.1], ['OY_Low', -13, 33, -12, 1.2, 0.8, 0.9, 1.0], ['OY_Low', 13, 34, -12, 0.2, 0.85, 0.8, 1.0], ['OY_Ridge', 0, 34.5, -16, 0, 0.42, 0.75, 0.5]]) if (has(k)) b.inst(k, M.clone().multiply(TT(x, y, z)).multiply(RY(a)).multiply(SC(sx, sy, sz)));
    for (const [x, y, z] of [[-36, 21, -7], [37, 23, -7], [-26, 32, -14], [27, 33, -14], [0, 40, -16]]) for (let i = 0; i < 5; i++) tree(b, M.clone().multiply(TT(x + (r() - 0.5) * 11, y - 1.5, z + (r() - 0.5) * 4)), 0, 0, 3 + r() * 3, r, 'broad');
    ['Wood_A', 'Wood_B', 'Wood_C'].forEach(k => { const L = b.I && b.I[k]; if (L) L.forEach(e => { e.done = 1; }); }); b.woods = false; // あとの rocks() が岩の上へ動かさないように印を付ける
    for (const e of [-1, 1]) { b.inst('OY_Rubble', M.clone().multiply(TT(e * 31, 0, 4.5))); for (const z of [18, 22, 33.5, 38.5]) tree(b, M, e * 11, z, 1.5 + r() * 0.5, r, 'shrub'); for (const z of [20, 36]) tree(b, M, e * 11, z, 5 + r(), r, 'cherry'); for (let i = 0; i < 7; i++) tuft(b, M, e * (18 + r() * 15), 3.6 + r() * 3, 1.2, 0.8, '#7c8a4a', r); }
  }
  let OYW = null; // 元データの建物の位置に、大きさに合う民家・石蔵・店を割り当てる
  const oyaHouses = () => OYW || (OYW = (() => {
    const o = []; WD.W.forEach(a => { if (a[0] > SCEN + 40) return; const P = world(a), x = P.reduce((t, p) => t + p[0], 0) / P.length, z = P.reduce((t, p) => t + p[1], 0) / P.length, [s, d] = near(x, z, a[0], 260), l = latOf(x, z, s); if (s > SCEN) return; let A = 0, e = [0, 0, 0]; P.forEach((p, i) => { const q = P[(i + 1) % P.length], L = Math.hypot(q[0] - p[0], q[1] - p[1]); A += p[0] * q[1] - q[0] * p[1]; if (L > e[0]) e = [L, q[0] - p[0], q[1] - p[1]]; }); A = Math.abs(A) / 2; if (A < 22) return;
      const h = Math.abs(Math.sin(x * 3.7 + z * 1.3) * 91.7) % 1, k = A > 330 ? 'OY_Factory' : A > 190 ? (h < 0.4 ? 'OY_Cafe' : h < 0.7 ? 'OY_Shop' : 'OY_Minka') : A > 62 ? (h < 0.38 ? 'OY_Minka2' : h < 0.8 ? 'OY_Minka' : 'OY_Store') : 'OY_Store', R = { OY_Factory: 14, OY_Minka: 8.4, OY_Minka2: 7.4, OY_Cafe: 8, OY_Shop: 8, OY_Store: 5.5 }[k];
      if (d < R + (l > 0 ? 36 : 8.5) || (l > 0 && s > -9330 && Math.abs(l - LANE) < R + 3) || CB.slice(3).some(q => Math.max(...q.out(x, z)) < R) || ROCKS.some(q => Math.hypot(q.x - x, q.z - z) < q.rad * q.sc + R * 0.7) || RIDGE.some(q => Math.hypot(q.x - x, q.z - z) < 14 + R) || o.some(q => Math.hypot(q.x - x, q.z - z) < q.R + R + 1)) return;
      const p = sampleRoute(s), f = -Math.atan2(e[2], e[1]), toward = p.heading + (l > 0 ? Math.PI : 0); let ry = f; for (let i = 1; i < 4; i++) if (Math.cos(f + i * Math.PI / 2 - toward) > Math.cos(ry - toward)) ry = f + i * Math.PI / 2; o.push({ x, z, s, l, k, R, ry }); });
    // 小道に沿った集落：元データのすき間を、屋敷ごとに埋める
    for (let s = -8600; s > -9320; s -= 23) for (const e of [-1, 1]) { const h = Math.abs(Math.sin(s * 12.9 + e) * 437.5) % 1; if (h > 0.68) continue; const k = h < 0.2 ? 'OY_Minka' : h < 0.36 ? 'OY_Minka2' : h < 0.52 ? 'OY_Store' : h < 0.60 ? 'OY_Cafe' : 'OY_Shop', R = k === 'OY_Store' ? 5.5 : 8.2, l = LANE + e * (R + 5), p = sampleRoute(s, l), hd = sampleRoute(s).heading, d = near(p.x, p.z, s, 200)[1]; if (d < l - 6 || CB.slice(3).some(q => Math.max(...q.out(p.x, p.z)) < R + 1) || ROCKS.some(q => Math.hypot(q.x - p.x, q.z - p.z) < q.rad * q.sc + R * 0.8) || RIDGE.some(q => Math.hypot(q.x - p.x, q.z - p.z) < 14 + R) || o.some(q => Math.hypot(q.x - p.x, q.z - p.z) < q.R + R + 1)) continue; const w = sampleRoute(s, l + e * 3); o.push({ x: w.x, z: w.z, s, l: l + e * 3, k, R, ry: hd + (e > 0 ? Math.PI : 0) }); }
    return o; })());
  function oyaTown(b, grp, r, A, Z, inC) {
    const low = tier() === 'low', H = oyaHouses(), RD = []; WD.R.forEach(a => { const P = []; for (let i = 2; i < a.length; i += 2) P.push([-a[i], a[i + 1] / 10]); fine(P, 7).forEach(p => { if (p[0] > A - 30 && p[0] < Z + 30) RD.push([p[0], p[1], a[0] / 20]); }); });
    const WT = []; WD.water.forEach(w => { for (let i = 1; i < w.length; i += 2) { const s = -w[i]; if (s > A - 40 && s < Z + 40) WT.push([s, s < -8456 && s > -9240 && w[i + 1] > 0 ? Math.max(24.2, w[i + 1] / 10) : w[i + 1] / 10]); } });
    const free = (s, l, m, own) => { const p = sampleRoute(s, l); if (near(p.x, p.z, s, 220)[1] < Math.abs(l) - 8) return false; return !(l > 0 && s > -9330 && Math.abs(l - LANE) < m + 3) && !RD.some(q => Math.hypot(q[0] - s, q[1] - l) < q[2] + m) && !WT.some(q => Math.hypot(q[0] - s, q[1] - l) < 9 + m) && !CB.slice(3).some(q => Math.max(...q.out(p.x, p.z)) < m) && !ROCKS.some(q => Math.hypot(q.x - p.x, q.z - p.z) < q.rad * q.sc * 0.9 + m) && !RIDGE.some(q => Math.hypot(q.x - p.x, q.z - p.z) < 16 * q.L + m) && !H.some(q => Math.hypot(q.x - p.x, q.z - p.z) < q.R + m) && !(own || []).some(q => s > q[0] - m && s < q[1] + m && l > q[2] - m && l < q[3] + m); };
    // 民家・石蔵・店・加工場と、その前庭
    H.forEach(q => { if (!inC(q.s)) return; const y = landY(q.s, q.l) + 0.16, D = { OY_Factory: 13, OY_Store: 5 }[q.k] || 7.4, M = RY(q.ry).setPosition(q.x, y, q.z).multiply(TT(0, 0, D / 2)), W = q.k === 'OY_Factory' ? 26 : q.k === 'OY_Store' ? 7.6 : 14; b.box('plain', M, 0, -0.62, -D / 2 + 0.5, W, 1.3, D + 3, '#b9b4a2'); b.inst(q.k, M);
      if (q.k === 'OY_Factory') { b.inst('OY_Blocks', M.clone().multiply(TT(-7, 0.02, 7))); b.inst('OY_Blocks', M.clone().multiply(TT(5, 0.02, 8)).multiply(RY(0.3))); return; }
      if (/Minka/.test(q.k)) { for (let i = 0; i < 4; i++) tree(b, M, -7.6 + i * 1.5, 3.4, 1.1 + r() * 0.4, r, 'shrub'); if (r() < 0.6) b.inst('OY_Wall', M.clone().multiply(TT(3, -0.1, 4.6))); if (r() < 0.6) tree(b, M, -7.5, 1.5, 4 + r() * 2, r, 'cherry'); if (r() < 0.5) carStatic(b, M.clone().multiply(TT(5, 0.02, 2.6)), pick(r, CARCOL), true); }
      if (/Cafe|Shop/.test(q.k)) for (let i = 0; i < 3; i++) person(b, M.clone().multiply(TT(-4 + r() * 8, 0.03, 2.4 + r() * 2)).multiply(RY(r() * 6.3)), 0, 0, r); });
    // 集落の小道：側溝・電柱・生垣
    const la = Math.max(A, -9330), lz = Math.min(Z, -8590), yl = d => (s, l) => landY(s, l) + d; if (lz > la) { sheet(b, 'asphalt', la, lz, LANE - 2.1, LANE + 2.1, yl(0.10), '#deded8', 10, 0.15); for (const e of [-1, 1]) { const x = e > 0 ? LANE + 2.1 : LANE - 2.5; sheet(b, 'plain', la, lz, x, x + 0.4, yl(0.115), '#8b887e'); sheet(b, 'plain', la, lz, x + 0.12, x + 0.28, yl(0.125), '#4c4b45'); }
      for (let s = Math.ceil(la / 34) * 34; s < lz; s += 34) { const M = onL(s, LANE + 3.1); b.cyl('plain', M, 0, 4.5, 0, 0.11, 0.17, 9.4, '#9a978d', 8); for (const y of [8.6, 7.7]) b.box('metal', M, 0, y, 0, 0.09, 0.09, 1.8, '#6d6f6d', { all: 1 }); if (s % 68 === 0) b.cyl('metal', M, 0.3, 6.9, 0, 0.22, 0.22, 0.7, '#8f9496', 10); if (s + 34 < lz) { const N = onL(s + 34, LANE + 3.1), v = m => [m.elements[12], m.elements[13], m.elements[14]], p = v(M), n = v(N); for (const o of [-0.8, 0.8]) for (let i = 0; i < 4; i++) { const f = t => { const q = sampleRoute(s); return [p[0] + (n[0] - p[0]) * t + q.nx * o, p[1] + (n[1] - p[1]) * t + 8.66 - 3 * t * (1 - t), p[2] + (n[2] - p[2]) * t + q.nz * o]; }, c = f(i / 4), e = f((i + 1) / 4); b.quad('plain', null, [c, e, [e[0], e[1] + 0.03, e[2]], [c[0], c[1] + 0.03, c[2]]], '#2c2d2e'); b.quad('plain', null, [e, c, [c[0], c[1] + 0.03, c[2]], [e[0], e[1] + 0.03, e[2]]], '#2c2d2e'); } } }
      if (has('Hedge')) for (let s = Math.ceil(la / 6) * 6; s < lz; s += 6) for (const e of [-1, 1]) if (r() < 0.35) b.inst('Hedge', onL(s, LANE + e * 3.6, 0, 0.05)); }
    // 姿川：小さな橋と並木
    BRID.forEach(([s, w]) => { if (!inC(s)) return; const l0 = 14.7, l1 = 40.5, y = terrainY(s) + 0.10, M = on(s, (l0 + l1) / 2, 0, 0); M.elements[13] = y; b.box('plain', M, 0, -0.28, 0, w + 0.5, 0.52, l1 - l0, '#c4bfae', { all: 1 }); b.flat('asphalt', M, 0, 0.0, 0, w - 0.3, l1 - l0, '#e2e2dc'); for (const e of [-1, 1]) { b.box('plain', M, e * (w / 2 + 0.12), 0.42, 0, 0.26, 0.95, l1 - l0 - 4, '#cfc9b6', { all: 1 }); for (const z of [-1, 1]) b.box('plain', M, e * (w / 2 + 0.12), 0.62, z * (l1 - l0 - 4) / 2, 0.44, 1.35, 0.44, '#bdb7a3', { all: 1 }); } if (w < 5) { const c = (s0, l) => landY(s0, l) + 0.12; sheet(b, 'pave', s - 1.6, s + 1.6, 40, 45, c, '#d9d6c6', 5, 0.3); sheet(b, 'pave', s - 1.6, s + 1.6, 45, 65, c, '#d9d6c6', 5, 0.3); sheet(b, 'pave', s - 1.6, s + 1.6, 65, LANE - 2, c, '#d9d6c6', 5, 0.3); } });
    for (let s = Math.ceil(A / 13) * 13; s < Z; s += 13) { const l = 35.5 + r() * 2.5; if (s < -9235 || BRID.some(q => Math.abs(q[0] - s) < 7) || CB.slice(3).some(q => { const p = sampleRoute(s, l); return Math.max(...q.out(p.x, p.z)) < 1; }) || ROCKS.some(q => { const p = sampleRoute(s, l); return Math.hypot(q.x - p.x, q.z - p.z) < q.rad * q.sc; })) continue; tree(b, onL(s, l), 0, 0, 4.6 + r() * 2.4, r, r() < 0.7 ? 'cherry' : 'zelkova'); }
    // 観光駐車場（平和観音の川向かい）
    if (inC(-9040)) { const M = on(-9040, 63, 0, 0.05); b.flat('asphalt', M, 0, 0, 0, 50, 44, '#dcdcda'); for (const e of [-1, 1]) { b.box('kerb', M, e * 25.1, 0.08, 0, 0.25, 0.2, 44, '#cfcbbd'); b.box('kerb', M, e * 14.6, 0.08, -22.1, 21, 0.2, 0.25, '#cfcbbd'); }
      for (let i = -8; i <= 8; i++) for (const z of [-2.5, 17]) { b.flat('paint', M, i * 2.7, 0.02, z, 0.11, 5, WHITE); if (i < 8 && r() < 0.68) carStatic(b, M.clone().multiply(RY(Math.PI / 2).setPosition(i * 2.7 + 1.35, 0.01, z)), pick(r, CARCOL), true); }
      for (let i = 0; i < 6; i++) { b.flat('paint', M, 6 + i * 3.6, 0.02, 8, 0.13, 0.1, WHITE); } for (let i = 0; i < 5; i++) { const x = -21 + i * 4.2; b.flat('paint', M, x, 0.02, -15, 0.13, 11.5, YEL); if (i < 3) busAt(b, M.clone().multiply(RY(Math.PI / 2).setPosition(x + 2.1, 0.01, -15)), ['#e9e4d6', '#1f7a4a', '#c23a2c'][i]); }
      for (const x of [-24, 24]) for (const z of [-18, 0, 18]) tree(b, M, x + Math.sign(x) * 2.2, z, 5 + r() * 1.5, r, 'zelkova'); if (has('SW_Light')) for (const x of [-10, 12]) lamp(b, M.clone().multiply(TT(x, 0, 7.5))); if (has('EG_Bench')) for (const x of [4, 8]) b.inst('EG_Bench', M.clone().multiply(TT(x, 0, -19.5)));
      const g = new T.Group(); g.userData.own = grp.userData.own; g.applyMatrix4(M); grp.add(g); bigSign(g, 'P 大谷観音 観光駐車場', 4.6, 0.8, 8.5, 2.5, -21.6, Math.PI, '#1c56a8', '#fff'); for (const x of [6.6, 10.4]) b.cyl('metal', M, x, 1.45, -21.55, 0.05, 0.05, 2.9, '#6d6f6d', 8); }
    // 石材のヤード
    if (inC(-8790)) { const M = on(-8790, -58, 0, 0.0); b.box('plain', M, 0, -0.42, 0, 50, 1.0, 36, '#b3ada0', { top: '#c3bcab' }); const N = M.clone().multiply(TT(0, 0.09, 0)); b.inst('OY_Factory', N.clone().multiply(TT(-9, 0, -3))); for (const [x, z, a] of [[11, -11, 0], [19, -11, 0.1], [11, -4, 0.05], [19, -3, 1.57], [12, 5, 0], [-18, 9, 0.2], [-8, 11, 0]]) b.inst('OY_Blocks', N.clone().multiply(TT(x, 0, z)).multiply(RY(a))); b.inst('OY_Rubble', N.clone().multiply(TT(21, 0, 8))); sheet(b, 'pave', -8794, -8788, -40, -20, (s, l) => landY(s, l) + 0.10, '#c9c2b2', 5, 0.3); }
    // 田畑：地面の折れ線と同じ帯の中に区画を取り、色・畝・あぜ道を変える
    const F = [], HX = ['#e3dc94', '#b7cf7c', '#8f7a58', '#cfd98e', '#a3bf6a', '#d9c98a', '#9c8762']; for (const k of [-1, 1]) for (const [l0, l1] of [[46, 64], [66, 82], [92, 124], [127, 169], [172, 228], [233, 288], [292, 350]]) for (let s = Math.ceil(A / 40) * 40; s < Z - 38; s += 40) { const c = s + 20, m = k * (l0 + l1) / 2, h = r(); if (h > (Math.abs(m) > 230 ? 0.38 : 0.62)) continue; const e = Math.abs(landY(s, m) - landY(s + 39, m)) + Math.abs(landY(c, k * l0) - landY(c, k * l1)); if (e > 5.5 || ![[c, m], [s + 3, k * l0], [s + 36, k * l0], [s + 3, k * l1], [s + 36, k * l1]].every(q => free(q[0], q[1], 2.5))) continue; const a = k > 0 ? l0 : -l1, d = k > 0 ? l1 : -l0; F.push([s, s + 40, a, d]);
      sheet(b, 'plain', s + 0.3, s + 39.7, a, d, yl(0.05), '#a9a56c'); sheet(b, 'grass', s + 1.5, s + 38.5, a + 1.2, d - 1.2, yl(0.09), HX[(h * 97 | 0) % 7]); const w = d - a - 3, n = Math.min(low ? 5 : 11, w / 1.7 | 0); for (let i = 0; i < n; i++) { const x = a + 1.8 + (i + 0.5) * w / n; sheet(b, 'plain', s + 2.2, s + 37.8, x - 0.28, x + 0.28, yl(0.13), ['#7d8f46', '#5f7f38', '#6e5a40', '#93a552'][(h * 53 | 0) % 4]); }
      if (e < 0.9 && Math.abs(m) < 150) for (const x of [10, 30]) crop(b, onL(s + x, m, 0, 0.12, 0.8), (h * 7.3) % 0.9, true, r); }
    // 外周：杉林と広葉樹林。場所ごとに樹種・高さ・色を変え、谷あいに見せる
    const n = low ? 90 : 270, cx = ['#8fa98c', '#7d9a7c', '#a3b98f', '#6f8d74', '#b0bd8a']; b.woods = true; for (let i = 0; i < n; i++) { const k = r() < 0.5 ? -1 : 1, l = k * (44 + 330 * Math.pow(r(), 0.72)), s = A + r() * (Z - A), a = Math.abs(l), q = Math.abs(Math.sin(Math.floor(s / 62) * 7.1 + Math.floor(a / 48) * 3.3 + k) * 83.1) % 1; if ((a < 110 && r() < 0.25) || !free(s, l, 2.6, F)) continue; if (q < 0.80) { for (let j = 0; j < 3; j++) { const e = j ? s + (r() - 0.5) * 13 : s, f = j ? l + (r() - 0.5) * 13 : l; if (j && !free(e, f, 2.6, F)) continue; const h = 0.75 + q * 0.5 + r() * 0.45, M = onL(e, f, r() * 6.3, -0.1); b.inst(r() < 0.5 ? 'OY_Cedar_A' : 'OY_Cedar_B', M.multiply(SC(h, h * (0.95 + r() * 0.3), h)), cx[(q * 40 + r() * 2 | 0) % 5]); } } else tree(b, onL(s, l), 0, 0, 5 + r() * 6 + a / 90, r, r() < 0.3 ? 'zelkova' : 'broad'); }
    ['Wood_A', 'Wood_B', 'Wood_C'].forEach(k => { const L = b.I && b.I[k]; if (L) L.forEach(e => { e.done = 1; }); }); b.woods = false;
  }

  // --- 宇都宮駅東口：東西連絡スロープの両脇の複合ビル・住宅棟・街路。x, z は世界座標 ---
  function eastGate(b, grp, r) {
    if (!has('EG_Glass')) return; const I = TT(0, 0, 0), Q = Math.PI / 2, F = (m, x0, x1, z0, z1, y, hex, uv = 0.25) => b.flat(m, I, (x0 + x1) / 2, y, (z0 + z1) / 2, x1 - x0, z1 - z0, hex, uv);
    F('pave', -52, 56, -192, -60.2, -0.035, '#ddd8cd'); F('pave', 56, 84, -190, -60.2, -0.04, '#cfd3c4'); F('pave', 14.8, 16.1, -186, -30, -0.012, '#b5674e', 0.3); // 赤茶は自転車レーン
    roads(b, [[[[11.1, -26], [11.1, -186]], 7, 0.0, 1], [[[53, -156], [-50, -156]], 8.4, 0.004, 1], [[[11.1, -26], [48, -25], [84, -20.5]], 6.6, 0.003, 1], [[[11.1, -111], [50, -111]], 6.4, 0.003, 1], [[[-11.2, -156], [-11.2, -79], [-12.6, -75], [-16, -73.5], [-52, -73.5]], 5.6, 0.002, 1], [[[11.1, -186], [21, -190.5]], 6.2, 0.002]]);
    for (const x of [15.4]) for (let z = -178; z < -34; z += 14) b.flat('paint', I, x, 0.0, z, 0.5, 1.7, WHITE); // 自転車レーンの矢羽根
    // 複合ビル [x0, x1, z0, z1, 高さ, 種類, 低層部]
    const tower = ([x0, x1, z0, z1, h, st, pod]) => { const box = (a, c, e, f, H, m) => (b.lb || b).box(m, I, (a + c) / 2, H / 2, (e + f) / 2, c - a, H, f - e, '#fff', { uvs: 1 / 13, top: '#9b9a95' }), kt = (a, c, e, f, H, k, sh) => { if (b.hb) kitTower(b.hb, rel([[a, e], [c, e], [c, f], [a, f]]), H, k, r, sh); }; kt(x0, x1, z0, z1, h, st, false); box(x0, x1, z0, z1, h, st); if (!pod) return; kt(x0 - 1.5, x1 + 1.5, z0 - 1.5, z1 + 1.5, 12, 'glass', false); box(x0 - 1.5, x1 + 1.5, z0 - 1.5, z1 + 1.5, 12, 'glass'); b.box('plain', I, (x0 + x1) / 2, 5.05, (z0 + z1) / 2, x1 - x0 + 5.2, 0.22, z1 - z0 + 5.2, '#ece9e1', { all: 1 }); b.box('plain', I, (x0 + x1) / 2, 12.2, (z0 + z1) / 2, x1 - x0 + 4.2, 0.4, z1 - z0 + 4.2, '#d9d5ca', { all: 1 }); };
    const EB2 = [[21.8, 43, -147, -119, 44.4, 'office', 1], [21.8, 43, -184, -165, 66, 'hotel', 1], [21.8, 42, -103, -80, 37.2, 'glass', 1], [21.8, 42, -76, -53.5, 51.6, 'office', 1], [21.8, 40, -50, -34.5, 30, 'hotel', 1]], WB = [[-46, -19.6, -148, -120, 58.8, 'office', 1], [-46, -19.6, -104, -80, 37.2, 'hotel', 1], [-46, -24, -183, -166, 30, 'glass', 1]], AP = [[59, 73, -183, -167, 73.2, 'apart'], [62, 78, -150, -136, 87.6, 'apart'], [59, 73, -130, -117, 58.8, 'apart'], [64, 79, -106, -92, 69.6, 'apart'], [59, 73, -84, -69, 80.4, 'apart']];
    [...EB2, ...WB, ...AP].forEach(tower);
    // 1階の路面店と袖看板
    const SH = ['EG_Shop_Cafe', 'EG_Shop_Mart', 'EG_Shop_Dining', 'EG_Shop_Bakery']; let n = 0; const front = (x, z0, z1, e) => { const c = Math.floor((z1 - z0 - 1) / 6.3); for (let i = 0; i < c; i++) { const z = (z0 + z1) / 2 + (i - (c - 1) / 2) * 6.3, M = TT(x + e * 0.12, 0, z).multiply(RY(e * Q)); b.inst(SH[n % 4], M); if (i % 2 === 0) b.inst('EG_Blade_' + n % 4, TT(x + e * 0.05, 0.4, z + 3.1).multiply(RY(e * Q))); n++; } };
    for (const [x0, , z0, z1] of EB2) front(x0 - 1.5, z0 - 1.2, z1 + 1.2, -1); for (const [, x1, z0, z1] of WB.slice(0, 2)) front(x1 + 1.5, z0 - 1.2, z1 + 1.2, 1);
    // 2階どうしを結ぶ歩行者デッキ
    for (const [z, k] of [[-156, 15.2 / 18], [-111, 13.2 / 18]]) { const M = TT(26, 6, z).multiply(RY(Q)); b.inst('EG_Bridge', M.clone().multiply(SC(k, 1, 1))); for (let i = 0; i < 4; i++) person(b, M.clone().multiply(TT((r() - 0.5) * 11, 0.02, (r() - 0.5) * 2.4)).multiply(RY(r() < 0.5 ? Q : -Q)), 0, 0, r); }
    // 横断歩道・信号
    const zeb = (x, z, w, along) => { for (let i = 0; i < w / 0.9; i++) { const d = -w / 2 + 0.45 + i * 0.9; if (along) b.flat('paint', I, x + d, 0.03, z, 0.45, 3.2, WHITE); else b.flat('paint', I, x, 0.03, z + d, 3.2, 0.45, WHITE); } }; for (const z of [-149.2, -162.8, -130, -104.8, -33]) zeb(11.1, z, 6.6, true); zeb(17.8, -156, 8, false); zeb(5.9, -156, 8, false); zeb(-6.4, -156, 8, false); zeb(-11.2, -149.2, 5.2, true); zeb(-11.2, -130, 5.2, true); zeb(18, -111, 6, false);
    if (has('SigCross')) for (const [x, z, a, on1] of [[7.1, -164.8, Q, 1], [15.1, -147.4, -Q, 1], [16.6, -161, Math.PI, 0], [5.4, -151, 0, 0], [7.1, -128, Q, 1]]) { const M = TT(x, 0, z).multiply(RY(a)); b.inst('SigCross', M); [2.054, 2.60, 3.146].forEach((q, i) => { const lit = on1 ? i === 0 || i === 2 && false : i === 2; b.cyl('gloss', M, -0.165, 5.30, q, 0.14, 0.14, 0.02, lit ? (on1 ? '#35e0a0' : '#ff3a2a') : '#1d2422', 14, [0, 0, Q]); }); }
    // バスとタクシーの乗降ベイ、道を行く車
    if (has('SW_Bus')) { const M = TT(17.6, 0, -92).multiply(RY(-Q)); b.inst('SW_Bus', M); for (let j = 0; j < 4; j++) person(b, M.clone().multiply(TT(-4 + r() * 8, 0.16, r() * 0.7)), 0, 0, r); busAt(b, TT(13.0, 0.01, -90).multiply(RY(-Q)), '#1f7a4a'); for (const [x, w, d] of [[14.5, 0.12, 15], [11.6, 0.12, 15]]) b.flat('paint', I, x, 0.026, -90, w, d, YEL); }
    for (let i = 0; i < 4; i++) carStatic(b, TT(8.9, 0.01, -58 - i * 6).multiply(RY(Q)), i % 2 ? '#15171b' : '#f3c400', false); for (const [x, z, a] of [[9.2, -120, Q], [9.2, -139, Q], [12.9, -66, -Q], [12.9, -171, -Q], [-9.8, -112, -Q], [-12.6, -92, Q], [30, -154, Math.PI], [-24, -158, 0], [38, -109.4, Math.PI], [40, -26.6, 0]]) carStatic(b, TT(x, 0.012, z).multiply(RY(a)), pick(r, CARCOL), false);
    // 街路樹・街灯・ベンチ
    for (let z = -180, i = 0; z < -34; z += 9.5, i++) { if (Math.abs(z + 156) < 9 || Math.abs(z + 111) < 6 || Math.abs(z + 92) < 6.5) continue; if (i % 3 === 1) lamp(b, TT(16.9, -0.03, z).multiply(RY(-Q))); else { tree(b, TT(17.0, -0.03, z), 0, 0, 5.2 + r() * 1.2, r, 'zelkova'); b.box('plain', TT(17, 0, z), 0, 0.03, 0, 1.2, 0.1, 1.2, '#6b6257'); } if (Math.abs(z + 130) > 4) tree(b, TT(6.2, -0.03, z + 3), 0, 0, 1.2 + r() * 0.3, r, 'shrub'); }
    for (let z = -148, i = 0; z < -80; z += 11, i++) { if (Math.abs(z + 130) < 4) continue; if (i % 2) lamp(b, TT(-15.6, -0.03, z).multiply(RY(Q))); else tree(b, TT(-15.8, -0.03, z), 0, 0, 5 + r(), r, 'zelkova'); }
    for (const [x, z, h] of [[53, -176, 6], [54, -142, 7], [53, -124, 6], [55, -98, 6.4], [54, -78, 7], [82, -160, 6], [82, -112, 6], [81, -76, 6], [-49, -112, 6], [-34, -112, 6], [-24, -112, 5.6]]) tree(b, TT(x, -0.04, z), 0, 0, h, r, 'zelkova'); if (has('Hedge')) for (const [x0, x1, z0, z1] of AP) for (let x = x0 + 2; x < x1; x += 4) for (const z of [z0 - 2.4, z1 + 2.4]) b.inst('Hedge', TT(x, -0.04, z));
    // 高架下の東西連絡と小広場：舗装・ベンチ・駐輪場・足元灯
    F('pave', -4.1, 4.1, -151.6, -122, 0.0, '#e9dcc6', 0.5); F('pave', -17.6, 5, -134, -126, 0.006, '#d9b78e', 0.4); F('pave', -20, 4, -186, -162, 0.0, '#e9dcc6', 0.4);
    for (const z of [-124, -128, -132, -138, -142, -147]) for (const e of [-1, 1]) b.inst('EG_Bollard', TT(e * 3.7, 0, z)); for (const [x, z, a] of [[0, -127, Q], [0, -133, Q], [-2.4, -138, 0], [2.4, -138, 0], [-12, -166, 0], [-8, -166, 0], [-17, -175, Q], [-8, -182, 0]]) b.inst('EG_Bench', TT(x, 0, z).multiply(RY(a)));
    for (const z of [-147.4, -141.4]) b.inst('EG_Rack', TT(-6.7, -0.02, z).multiply(RY(Q))); for (const [x, z] of [[-6.6, -149.2], [-6.6, -147.2], [-6.6, -145], [-6.6, -142.8], [-6.6, -140.4], [19, -118.6], [19, -79]]) b.inst('EG_Bikes', TT(x, 0, z).multiply(RY(Q)));
    for (const [x, z] of [[-18, -166], [-14, -183], [-5, -164]]) { b.cyl('plain', I, x, 0.2, z, 1.5, 1.6, 0.45, '#cbc6b8', 20); tree(b, TT(x, 0.35, z), 0, 0, 4.6 + r(), r, 'cherry'); } for (const z of [-168, -174, -180]) for (const x of [-19.4, -4.4]) b.inst('EG_Bollard', TT(x, 0, z));
    for (let i = 0; i < 44; i++) { const k = i % 4, p = k === 0 ? [18 + r() * 1.6, -182 + r() * 148] : k === 1 ? [-16.6 + r() * 1.6, -148 + r() * 66] : k === 2 ? [(r() - 0.5) * 6, -150 + r() * 27] : [-19 + r() * 13, -184 + r() * 20]; if (Math.abs(p[1] + 156) < 5.5 || (k === 0 && Math.abs(p[1] + 92) < 6)) continue; person(b, TT(p[0], -0.02, p[1]).multiply(RY(r() * 6.3)), 0, 0, r); }
  }

  // --- 18 大谷資料館：1面2線の島式ホームと車止め ---
  function isleStation(b, st, grp, r) {
    const sm = stationSign(st); grp.userData.own.push(sm); const S = st.sd[0], L = 31, w = 5.3, up = 0.17 * railK(S), M = frame(S, 0, up), tw = (s, d) => d * (1.75 + isleOff(s)); // 線路の中心
    b.box('plain', M, 0, 0.16 - up / 2, 0, L, 0.32 + up, w, '#c9c7c0', { all: 1 }); b.flat('pave', M, 0, 0.325, 0, L, w - 0.02, '#ece7da', 0.35);
    for (const k of [-1, 1]) { b.flat('tactdot', M, 0, 0.33, k * (w / 2 - 0.42), L, 0.3, YEL, 1 / 0.3); b.flat('paint', M, 0, 0.33, k * (w / 2 - 0.06), L, 0.09, WHITE); }
    b.quad('pave', M, [[L / 2 + 5, 0.02 - up, 1.4], [L / 2 + 5, 0.02 - up, -1.4], [L / 2, 0.32, -1.4], [L / 2, 0.32, 1.4]], '#e6e1d6', [[0, 0], [0.6, 0], [0.6, 0.8], [0, 0.8]], true);
    b.quad('pave', M, [[-L / 2 - 5, 0.02 - up, -1.4], [-L / 2 - 5, 0.02 - up, 1.4], [-L / 2, 0.32, 1.4], [-L / 2, 0.32, -1.4]], '#e6e1d6', [[0, 0], [0.6, 0], [0.6, 0.8], [0, 0.8]], true);
    const sh = (mat, ww, h, x, y, z, ry) => { const q = new T.Mesh(planeG, mat); q.applyMatrix4(M.clone().multiply(TT(x, y, z)).multiply(RY(ry)).multiply(new T.Matrix4().makeScale(ww, h, 1))); grp.add(q); };
    for (const e of [-1, 1]) { const X = e * 6; if (has('Shelter')) { b.inst('Shelter', M.clone().multiply(TT(X, 0, -0.95))); b.inst('Shelter', M.clone().multiply(TT(X, 0, 0.95)).multiply(RY(Math.PI))); } for (const f of [0, 1]) sh(sm, 2.55, 0.44, X, 2.585, f ? 0.12 : -0.12, f ? 0 : Math.PI); sh(wayMat[2], 1.44, 0.32, X + e * 5.6, 2.6, 0, e * Math.PI / 2); }
    if (has('Kiosk')) b.inst('Kiosk', M.clone().multiply(TT(13.2, 0, 0))); for (let i = 0; i < 7; i++) person(b, M.clone().multiply(TT(-11 + i * 3.6, 0.32, (r() - 0.5) * 2.4)).multiply(RY(r() * 6.3)), 0, 0, r);
    // 広がる線路と車止め、終点の舗装
    const A = WEND, Z = -9592; sheet(b, 'ballast', A, Z, s => -3.35 - isleOff(s), s => 3.35 + isleOff(s), s => railY(s) + 0.05, '#fff', 4, 0.18);
    for (const k of [-1, 1]) for (const g of [-0.5335, 0.5335]) { const x = s => tw(s, k) + g; sheet(b, 'paint', A, Z, s => x(s) - 0.085, s => x(s) + 0.085, s => railY(s) + 0.194, '#34322f', 3); sheet(b, 'rail', A, Z, s => x(s) - 0.036, s => x(s) + 0.036, s => railY(s) + 0.204, '#fff', 3); for (const d of [-0.036, 0.036]) { const N = steps(A, Z, 3); for (let i = 0; i < N.length - 1; i++) { const s = N[i], e = N[i + 1], V = [at(s, x(s) + d, railY(s) + 0.05), at(e, x(e) + d, railY(e) + 0.05), at(e, x(e) + d, railY(e) + 0.204), at(s, x(s) + d, railY(s) + 0.204)]; b.quad('rail', null, d > 0 ? V : [V[1], V[0], V[3], V[2]], '#fff'); } } }
    { // 線路の先：広場の舗装と、行き止まりを囲む採石場の壁
      const E = frame(-WEST, 0, -0.12), up = [[0, 420], [0, -420], [-420, -420], [-420, 420]]; b.quad('grass', E, up.map(([x, z]) => [x + 1, 0, z]), '#d3e0a4', up.map(([x, z]) => [x * 0.1, z * 0.1]), true); b.flat('pave', E, -13, 0.03, 0, 27, 40, '#dbd8c9', 0.22);
      for (const [k, x, z, ry, sc] of [['OY_CutA', -44, -20, 0, 1.15], ['OY_CutB', -48, 20, 0.12, 1.3], ['OY_CragA', -52, 52, 1.1, 1.0], ['OY_CragC', -74, 2, 2.2, 1.3], ['OY_CragB', -36, -62, 0.4, 1.1]]) if (has(k)) b.inst(k, E.clone().multiply(TT(x, -0.8, z)).multiply(RY(Math.PI / 2 + ry)).multiply(new T.Matrix4().makeScale(sc, sc, sc)));
      b.woods = true; for (let i = 0; i < 34; i++) tree(b, E.clone().multiply(TT(-30 - r() * 70, 0, (r() < 0.5 ? -1 : 1) * (24 + r() * 90))), 0, 0, 6 + r() * 5, r, 'broad'); b.woods = false;
    }
    for (const k of [-1, 1]) { const B = frame(WEND + 1, k * 4.2); b.box('plain', B, 0, 0.62, 0, 0.5, 1.1, 2.2, '#c94a2f'); b.box('plain', B, 0.27, 0.82, 0, 0.05, 0.25, 2.2, '#f4f4f4'); for (const s of [-9610, -9640, -9672, -9704]) { const P = frame(s, k * (1.75 + isleOff(s) + 2.0)); b.cyl('metal', P, 0, 3.0, 0, 0.08, 0.11, 6, '#4b4137', 9); b.box('metal', P, 0, 5.35, -k * 1.0, 0.07, 0.07, 2.1, '#4b4137', { all: 1 }); b.cyl('plain', P, 0, 5.18, -k * 2.0, 0.04, 0.04, 0.3, '#d9d3c5', 6); } }
  }

  // --- 交差道路の車が走る経路（地図の道路をたどる） ---
  function side(c, e) {
    const o = [], y = (s, l) => ground(s, l), push = (s, l) => { const p = sampleRoute(s, l); o.push([p.x, y(s, l), p.z]); }; push(c, e * 13);
    let best = null; WD.R.forEach(a => { if (a[1] > -c + 400 || a[0] < 40) return; const P = []; for (let i = 2; i < a.length; i += 2) P.push([-a[i], a[i + 1] / 10]); P.forEach((p, i) => { if (p[1] * e < 9 || p[1] * e > 24 || Math.abs(p[0] - c) > 13) return; for (const d of [-1, 1]) { const q = P[i + d]; if (q && q[1] * e > p[1] * e) { const m = Math.abs(p[0] - c); if (!best || m < best.m) best = { m, P, i, d }; } } }); });
    if (best) { let L = 0, q = best.P[best.i]; if (q[1] * e > 14) push(q[0], q[1]); for (let i = best.i + best.d; best.P[i] && L < 120; i += best.d) { const n = best.P[i]; if (Math.abs(n[1]) < Math.abs(q[1]) - 6) break; L += Math.hypot(n[0] - q[0], n[1] - q[1]); push(n[0], n[1]); q = n; } }
    if (o.length < 4) { o.length = 1; for (const l of [19, 25, 31, 37]) push(c, e * l); } return o;
  }

  // 建物も道路もない空き地に、木立と駐車場を置く（元データにない所が広い更地に見えないように）
  function infill(b, r, A, Z) {
    const BX = [], RD = [], out = (s, l, m) => !BX.some(q => s > q[0] - m && s < q[1] + m && l > q[2] - m && l < q[3] + m) && !RD.some(q => Math.hypot(q[0] - s, q[1] - l) < q[2] + m * 0.6) && !CLEAR.some(q => Math.abs(s - q[0]) < q[2] + 4 && Math.abs(l - q[1]) < q[3] + 4) && !crossings.some(c => Math.abs(c - s) < 9) && !WD.water.some(w => { for (let i = 1; i < w.length; i += 2) if (Math.hypot(-w[i] - s, w[i + 1] / 10 - l) < 19) return true; return false; });
    WD.W.forEach(a => { if (a[0] < A - 90 || a[0] > Z + 90) return; const q = unpack(a, 4), u = q.map(p => p[0]), v = q.map(p => p[1]); BX.push([a[0] + Math.min(...u), a[0] + Math.max(...u), Math.min(...v), Math.max(...v)]); });
    WD.R.forEach(a => { const P = []; for (let i = 2; i < a.length; i += 2) P.push([-a[i], a[i + 1] / 10]); fine(P, 7).forEach(p => { if (p[0] > A - 20 && p[0] < Z + 20) RD.push([p[0], p[1], a[0] / 20]); }); });
    b.woods = true; const n = tier() === 'low' ? 26 : 64;
    for (let i = 0; i < n; i++) {
      const s = A + r() * (Z - A), l = (r() < 0.5 ? -1 : 1) * (19 + r() * 100), k = r();
      if (k < 0.16 && s > -5400) { if (!out(s, l, 9)) continue; const M = on(s, l, Math.round(r() * 2) * Math.PI / 2, -0.18), c = 2 + (r() * 3 | 0); b.flat('asphalt', M, 0, 0, 0, 7, c * 2.7 + 1, '#dadad8'); for (let j = 0; j < c; j++) if (r() < 0.75) carStatic(b, M.clone().multiply(TT(0, 0.01, (j - (c - 1) / 2) * 2.7)), pick(r, CARCOL), Math.abs(l) > 45); BX.push([s - 6, s + 6, l - 6, l + 6]); } else if (out(s, l, 3.4)) for (let j = 0; j < 3; j++) { const e = s + (r() - 0.5) * 7, f = l + (r() - 0.5) * 7; if (j && !out(e, f, 3)) continue; tree(b, on(e, f, 0, -0.2), 0, 0, 5.5 + r() * 5, r, r() < 0.4 ? 'zelkova' : 'broad'); }
    } b.woods = false;
  }
  // 名所の敷地の中へ入りこむ道路は、手前で切る
  const cutE = ([a, i]) => { const o = []; let c = null; for (const p of fine(unpack(a, 2), 4)) { if (inE(p[0], p[1])) { c = null; continue; } if (!c) o.push(c = [a[0], a[1]]); c.push(p[0] * 10, p[1] * 10); } return EGR.length ? o.filter(q => q.length > 5).map(q => [q, i]) : [[a, i]]; };
  const cut = ([a, i]) => { const P = fine(unpack(a, 2), 6), o = []; let c = null; for (const p of P) { if (inE(p[0] + RO[0], p[1] + RO[1]) || CB.slice(3).some(q => Math.max(...q.out(p[0] + RO[0], p[1] + RO[1])) < 1)) { c = null; continue; } if (!c) o.push(c = [a[0], a[1]]); c.push(p[0] * 10, p[1] * 10); } return o.filter(q => q.length > 5).map(q => [q, i]); };
  // 2階コンコースの中は、天井の電球色の照り返しで明るく見せる
  if (has('JR_Hall')) KIND.JR_Hall = KIND.JR_Hall.map(p => { const o = p.m; if (!o.isMeshStandardMaterial || o.transparent || !o.vertexColors) return p; const m = o.clone(), f = o.onBeforeCompile; m.onBeforeCompile = (sh, g) => { f.call(o, sh, g); sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vHL;').replace(/\}\s*$/, 'vHL = position; }'); sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vHL;').replace('#include <lights_physical_fragment>', '#include <lights_physical_fragment>\n{ float hi = smoothstep(15.0, 13.0, abs(vHL.z)) * smoothstep(7.0, 7.9, vHL.y) * smoothstep(14.6, 13.9, vHL.y) * smoothstep(-28.5, -22.0, vHL.x) * smoothstep(33.0, 26.0, vHL.x); totalEmissiveRadiance += diffuseColor.rgb * vec3(0.62, 0.50, 0.36) * hi; }'); }; m.customProgramCacheKey = () => 'jrhall' + (o.uuid || ''); return { ...p, m }; });

  return {
    cut, cutE, lift, flat, gone, hit, trim, mine, near, extra: () => EB.filter(mine), side, isle: isleStation, ground,
    // 道路の上を走らない区間：高架と景観区間
    open(b, grp, r, A, Z) { if (Z > -840) viaduct(b, grp, r, A, Z); else if (A < SCEN) scenic(b, grp, r, A, Math.min(Z, SCEN)); },
    chunk(b, grp, r0, ci, A, Z) {
      const r = rng(ci * -31 + 77), inC = s => s >= A && s < Z; land(b, A, Math.min(Z, -330)); avenue(b, r, A, Z); if (inC(-450)) plaza(b, grp, r); water(b, ci); terrace(b, A, Z); sights(b, grp, r, inC);
      // 交差する道：車が走る経路に合わせて路面を敷く
      crossings.forEach(c => { if (c < 0 && inC(c)) for (const e of [-1, 1]) { const P = fine(side(c, e).map(p => [p[0] - RO[0], p[2] - RO[1]]), 6), y = p => hAt(p[0] + RO[0], p[1] + RO[1], c); strip(b, 'asphalt', P, 0, 6.6, p => y(p) - 0.035, '#e8e8e6'); for (const k of [-1, 1]) strip(b, 'paint', P, k * 3.0, 0.12, p => y(p) - 0.015, WHITE); } });
      if (Z <= -600 && A > -8380) infill(b, r, A, Z);
      if (Z < -8380) { rocks(b, r, inC); forest(b, r, A, Z); if (has('OY_Minka') && A < SCEN) { ridges(b, r, inC); oyaTown(b, grp, r, A, Math.min(Z, SCEN), inC); } }
      if (ci === -1) eastGate(b, grp, r);
    }
  };
};
