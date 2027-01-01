// 交差点の出来事：軌道内へ進入する車、信号を無視する歩行者、接触したあとの短い事故処理、リザルトの集計。
// ここは位置と時間だけを扱い、描画には触れない（tests/incident.test.js から Node で直接動かせる）。
// 距離の約束：gap = 電車の先頭から、相手が線路をふさぐ場所の手前の縁までの残り[m]。通り過ぎると負。
(root => {
  const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
  const TRAM_W = 1.33;       // 車体の半幅[m]
  const RULE = {
    carPts: 100, pedPts: 50, hitPts: 500, runPts: 300, cleanPts: 500, hitDelay: 30,
    lock: 6, clearAt: 4, callAt: 2.2, cool: 3,        // 事故処理[秒]：操作ロック、退避の開始、司令所への連絡、再接触しない時間
    carNear: 60, carFar: 90, pedNear: 40, pedFar: 60, // 始まる距離[m]
    carAuto: 6, pedAuto: 3, stuckMax: 25              // 停車してから自動で退避するまで、何があっても退避する時間[秒]
  };

  // --- 抽選 ---------------------------------------------------------------------------
  // list = 進行方向に並べた交差点 [{ s, ... }]。1か所に2つの出来事は置かない
  function draw(list, { rand = Math.random, test = false } = {}) {
    const n = list.length, out = []; if (!n) return out;
    const put = (i, type, lo, hi) => out.push({ i, type, x: list[i], trig: test ? (lo + hi) / 2 : lo + rand() * (hi - lo) });
    const car = i => put(i, 'car', RULE.carNear, RULE.carFar), ped = i => put(i, 'ped', RULE.pedNear, RULE.pedFar);
    if (test) { car(0); if (n > 1) ped(1); return out; }
    const dist = (a, b) => Math.abs(list[a].s - list[b].s);
    const pick = ok => { const c = list.map((_, i) => i).filter(i => !out.some(e => e.i === i) && ok(i)); return c.length ? c[Math.min(c.length - 1, Math.floor(rand() * c.length))] : -1; };
    const cars = 1 + (rand() < 0.5 ? 1 : 0), peds = 1 + (rand() < 0.5 ? 1 : 0);
    car(pick(() => true));
    if (cars > 1) { const a = out[0].i, j = pick(i => Math.abs(i - a) > 1 && dist(i, a) >= 600); if (j >= 0) car(j); }
    for (let k = 0; k < peds; k++) { // ほかの出来事と準備の区間が重ならないよう 250m は離す。1人目は必ず置く
      let j = pick(i => out.every(e => dist(i, e.i) >= 250)); if (j < 0 && !k) j = pick(() => true); if (j >= 0) ped(j);
    }
    return out.sort((a, b) => a.i - b.i);
  }

  // --- 軌道内へ進入する車 ----------------------------------------------------------------
  // u = 車の中心の道のり。stop = 停止線で待つ位置、track = 自分の線路の真上、L = 車の半長
  // wait → creep → block →（警笛・時間切れ）react → flee / back → clear
  function carEvent({ stop, track, L, end = track + 30 }) {
    const e = { type: 'car', state: 'wait', u: stop, v: 0, stop, track, L, end, t: 0, still: 0, honked: false, brake: true, hazard: false, warned: false };
    const near = track - TRAM_W - 0.35 - L, far = track + TRAM_W + 0.35 + L; // ここより手前・先なら電車に触れない
    e.inside = () => e.u > near && e.u < far; e.clear = () => !e.inside();
    e.active = () => e.state !== 'wait' && e.state !== 'clear';
    e.start = () => { if (e.state === 'wait') { e.state = 'creep'; e.t = 0; e.warned = true; } };
    const react = () => { e.state = 'react'; e.t = 0; e.hazard = true; e.plan = near - e.u > e.v * e.v / 8 + 0.3 ? 'back' : 'flee'; };
    e.horn = () => { if (e.state === 'creep' || e.state === 'block') { e.honked = true; react(); return true; } return false; };
    e.flee = (v = 0) => { e.state = 'flee'; e.t = 0; e.v = v; e.hazard = true; };
    e.step = (dt, { gap, v }) => {
      e.t += dt; e.brake = false;
      if (e.state === 'wait') { e.brake = true; return e; }
      if (e.state === 'creep') { // 電車が着く2秒ほど前に線路の上で止まる速さで、するすると出る
        const left = track - e.u, eta = gap / Math.max(v, 1) - 2.2, want = Math.min(clamp(left / Math.max(eta, 0.6), 1.7, 4.8), Math.sqrt(2 * 2.2 * Math.max(left, 0)) + 0.15);
        if (e.u < near && gap < 3) { e.v = Math.max(0, e.v - 5 * dt); e.brake = true; if (gap < -32) { e.state = 'clear'; } } // 先に電車が来てしまったら手前で止まる
        else { e.brake = want < e.v; e.v += clamp(want - e.v, -4 * dt, 1.9 * dt); }
        e.u += e.v * dt; if (e.u >= track - 0.05) { e.u = Math.min(e.u, track); e.v = 0; e.state = 'block'; e.t = 0; }
      } else if (e.state === 'block') {
        e.brake = true; e.v = 0; e.still = v < 0.3 && gap < 60 ? e.still + dt : 0;
        if (e.still > RULE.carAuto || e.t > RULE.stuckMax) react();
      } else if (e.state === 'react') {
        e.brake = true; e.v = Math.max(0, e.v - 5 * dt); e.u += e.v * dt; if (e.t > 0.45) { e.state = e.plan; e.t = 0; }
      } else if (e.state === 'flee') {
        e.v = Math.min(8, e.v + 3.6 * dt); e.u += e.v * dt; if (e.u >= end) e.state = 'clear';
      } else if (e.state === 'back') {
        const left = e.u - stop; e.v = Math.min(2.6, e.v + 2.5 * dt, Math.sqrt(2 * 2 * Math.max(left, 0)) + 0.1); e.u = Math.max(stop, e.u - e.v * dt); if (e.u <= stop + 0.02) { e.v = 0; e.state = 'clear'; e.parked = true; }
      }
      if (e.state === 'clear') { e.hazard = false; e.brake = !!e.parked; }
      return e;
    };
    return e;
  }

  // --- 信号を無視する歩行者 ---------------------------------------------------------------
  // x = 渡り始めた歩道からの道のり。track = 自分の線路の中心、far = 反対側の歩道
  // wait → cross →（線路の上で電車に気づく）freeze →（警笛・停車）turn → back / go → clear
  function pedEvent({ track, far }) {
    const e = { type: 'ped', state: 'wait', x: 0, v: 0, track, far, t: 0, still: 0, honked: false, late: false, warned: false };
    const R = TRAM_W + 0.4, edge = track - R;
    e.inside = () => Math.abs(e.x - track) < R; e.clear = () => !e.inside();
    e.active = () => e.state !== 'wait' && e.state !== 'clear';
    e.start = () => { if (e.state === 'wait') { e.state = 'cross'; e.t = 0; e.warned = true; } };
    const turn = () => { e.state = 'turn'; e.t = 0; e.v = 0; e.home = e.x <= track + 0.2; };
    e.horn = ({ gap, v }) => {
      if (e.state !== 'cross' && e.state !== 'freeze') return false; e.honked = true;
      const need = e.inside() ? 0.45 + (e.x - edge) / 3.2 : 0.3; // 線路の外へ戻るまでの秒数
      if (v > 0.5 && e.inside() && gap / v < need + 0.35) { e.late = true; e.state = 'freeze'; e.v = 0; return true; } // 間に合わない：立ちすくむ
      turn(); return true;
    };
    e.step = (dt, { gap, v }) => {
      e.t += dt;
      if (e.state === 'cross') { // 電車とちょうど重なる歩調で渡る
        const left = track - e.x; if (gap < -1 && e.x < edge) { turn(); return e; }
        e.v += (clamp(left / Math.max(gap / Math.max(v, 1) - 0.9, 0.5), 1.3, 2.9) - e.v) * Math.min(1, dt * 5); e.x += e.v * dt;
        if (e.x >= track) { e.x = track; e.v = 0; e.state = 'freeze'; e.t = 0; }
      } else if (e.state === 'freeze') {
        e.still = v < 0.3 && gap < 60 ? e.still + dt : 0; if (e.still > (e.honked ? 0.8 : RULE.pedAuto) || e.t > RULE.stuckMax) turn();
      } else if (e.state === 'turn') { if (e.t > 0.45) { e.state = e.home ? 'back' : 'go'; e.t = 0; } }
      else if (e.state === 'back') { e.v = Math.min(3.2, e.v + 9 * dt); e.x = Math.max(0, e.x - e.v * dt); if (e.x <= 0) { e.v = 0; e.state = 'clear'; } }
      else if (e.state === 'go') { e.v = Math.min(3.2, e.v + 9 * dt); e.x = Math.min(far, e.x + e.v * dt); if (e.x >= far) { e.v = 0; e.state = 'clear'; } }
      return e;
    };
    return e;
  }

  // --- 接触したあとの事故処理（約6秒）-------------------------------------------------------
  function accident() {
    const a = { on: false, t: 0, key: null, coolKey: null, cool: 0 };
    a.canHit = key => !a.on && !(a.cool > 0 && a.coolKey === key);
    a.hit = key => { if (!a.canHit(key)) return false; a.on = true; a.t = 0; a.key = key; return true; };
    // 戻り値は、この1コマで起きたこと：'call'（司令所へ連絡） 'clear'（退避の開始） 'done'（運転再開）
    a.step = dt => {
      if (!a.on) { a.cool = Math.max(0, a.cool - dt); return []; }
      const was = a.t, ev = []; a.t += dt; const at = k => was < k && a.t >= k;
      if (at(RULE.callAt)) ev.push('call'); if (at(RULE.clearAt)) ev.push('clear');
      if (a.t >= RULE.lock) { a.on = false; a.coolKey = a.key; a.key = null; a.cool = RULE.cool; ev.push('done'); } return ev;
    };
    a.reset = () => Object.assign(a, { on: false, t: 0, key: null, coolKey: null, cool: 0 });
    return a;
  }
  // 接触してから止まるまで：5m 以内で止まる強さ（ふつうの非常ブレーキより弱くはしない）
  const crashDecel = v => Math.max(6, v * v / (2 * 4.6));

  // --- 集計 -------------------------------------------------------------------------
  const newStats = (full = false) => ({ full, near: 0, nearPts: 0, hits: 0, runs: 0, delay: 0, closed: false, clean: 0 });
  // 終点に着いたとき。始発から通して運転し、接触が0なら無事故ボーナス
  function finish(st) { if (!st.closed) { st.closed = true; st.clean = st.full && !st.hits ? RULE.cleanPts : 0; } return st.clean; }

  // 車体どうしの重なり：車の座標系で見た点 (x, z) が、車の外形（余白 m）に入るか
  const inBox = (x, z, L, W, m = 0) => Math.abs(x) < L + m && Math.abs(z) < W + m;

  const api = { RULE, TRAM_W, draw, carEvent, pedEvent, accident, crashDecel, newStats, finish, inBox };
  if (typeof module !== 'undefined' && module.exports) module.exports = api; else root.LRT_INCIDENT = api;
})(typeof window !== 'undefined' ? window : globalThis);
