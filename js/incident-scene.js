// 交差点の出来事を街の中で動かす：車と歩行者の配置、頭上の印、ハザード、接触の判定、案内と音。
// 抽選・状態の移り変わり・集計の規則は js/incident.js。game.js から必要な道具を受け取って動く。
window.LRT_INCIDENT_SCENE = K => {
  const I = window.LRT_INCIDENT, R = I.RULE, { T, GAME, walking, XC, SUI, AU, CARS, signals, trafficCars, STATIONS, TRAM_HALF, LIMIT_ZONES, sampleRoute, crossPath, onPath, scene, camera } = K;
  const test = /[?&]test_incident=1\b/.test(location.search), ACC = I.accident(), KIND = 'sedan', D = CARS[KIND], smooth = x => { x = Math.min(1, Math.max(0, x)); return x * x * (3 - 2 * x); };
  const PX = 9.4, PL = 12.9; // 横断歩道の中心線（交差点の中心から）と、歩道のへり
  let list = [], cur = null, stats = I.newStats(), victim = null, decel = 6, shake = 0, run = null, clockT = 0, alertT = 0;

  // --- 印と灯り ---
  const mark = draw => { const c = document.createElement('canvas'); c.width = c.height = 128; draw(c.getContext('2d')); const s = new T.Sprite(new T.SpriteMaterial({ map: new T.CanvasTexture(c), transparent: true, depthTest: false, depthWrite: false, fog: false, toneMapped: false })); s.renderOrder = 50; s.visible = false; s.layers.set(1); scene.add(s); return s; };
  const warnMark = mark(x => { x.lineJoin = 'round'; x.beginPath(); x.moveTo(64, 16); x.lineTo(116, 108); x.lineTo(12, 108); x.closePath(); x.lineWidth = 16; x.strokeStyle = '#15171a'; x.stroke(); x.fillStyle = '#ffc400'; x.fill(); x.fillStyle = '#15171a'; x.fillRect(58, 46, 12, 32); x.beginPath(); x.arc(64, 92, 7, 0, 7); x.fill(); });
  const bangMark = mark(x => { const p = () => { x.beginPath(); x.moveTo(48, 12); x.lineTo(80, 12); x.lineTo(73, 78); x.lineTo(55, 78); x.closePath(); x.moveTo(78, 102); x.arc(64, 102, 14, 0, 7); }; x.lineJoin = 'round'; x.lineWidth = 16; x.strokeStyle = '#fff'; p(); x.stroke(); x.fillStyle = '#c80000'; p(); x.fill(); });
  const put = (m, at, h) => { const d = camera.position.distanceTo(at), k = Math.min(5.5, Math.max(1.2, d * 0.055)); m.visible = true; m.scale.set(k, k, 1); m.position.set(at.x, at.y + h + k * 0.5 + Math.abs(Math.sin(clockT * 5)) * 0.25, at.z); };
  const boxes = L => { const P = []; L.forEach(([x, y, z, w, h, d]) => { const g = new T.BoxGeometry(w, h, d).toNonIndexed(), a = g.attributes.position; for (let i = 0; i < a.count; i++) P.push(a.getX(i) + x, a.getY(i) + y, a.getZ(i) + z); }); const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(P, 3)); return g; };
  const amber = new T.MeshBasicMaterial({ toneMapped: false }), red = new T.MeshBasicMaterial({ toneMapped: false }); amber.color.setRGB(2.6, 1.0, 0.05); red.color.setRGB(2.8, 0.1, 0.06);
  const geoMemo = {}, wOf = L => L > 5 ? 1.2 : L > 3 ? 0.95 : 0.86;
  const hazardOf = mesh => mesh.userData.hz, addHazard = (mesh, L, W = wOf(L)) => { const k = L + '|' + W, y = L > 3 ? 0.85 : 0.74; geoMemo[k] = geoMemo[k] || boxes([-1, 1].flatMap(a => [-1, 1].map(b => [a * (L + 0.01), y, b * (W - 0.1), 0.1, 0.16, 0.22]))); const m = new T.Mesh(geoMemo[k], amber); m.visible = false; mesh.add(m); mesh.userData.hz = m; };
  trafficCars.forEach(c => addHazard(c.mesh, c.L)); XC.cars.forEach(c => addHazard(c.mesh, c.L));

  // --- 進入する車と歩行者の姿 ---
  const car = { mesh: K.makeCar(KIND, '#e9ebec'), L: D.L, W: D.W }; car.mesh.visible = false; car.mesh.rotation.order = 'YZX'; addHazard(car.mesh, D.L, D.W);
  const stopLamp = new T.Mesh(boxes([-1, 1].map(b => [-(D.L + 0.02), 0.86, b * (D.W - 0.22), 0.08, 0.17, 0.34]).concat([[-(D.L - 0.55), 1.2, 0, 0.05, 0.05, 0.5]])), red); stopLamp.visible = false; car.mesh.add(stopLamp);
  const man = K.walker(83); man.mesh.visible = false; man.ph = 0; scene.add(man.mesh);

  // --- 位置の計算 ---
  const nose = () => GAME.sHero + GAME.dir * TRAM_HALF, gapTo = s => (s - nose()) * GAME.dir, dummy = { position: new T.Vector3(), rotation: {} };
  const posAt = (q, u) => { onPath(q, u, dummy, -1); return dummy.position; };
  // 経路 q が自分の線路と交わる所：u=道のり, s=線路上の位置
  function conflict(q, c) {
    const k = '_x' + GAME.dir; if (q[k]) return q[k]; const P = []; for (let s = c - 15; s <= c + 15; s += 0.25) { const p = sampleRoute(s, -1.75 * GAME.dir); P.push([s, p.x, p.z]); }
    let m = 1e9, r = null; const o = sampleRoute(c); for (let u = 0; u < q.len; u += 0.25) { const p = posAt(q, u); if (Math.hypot(p.x - o.x, p.z - o.z) > 18) continue; for (const a of P) { const d = (a[1] - p.x) ** 2 + (a[2] - p.z) ** 2; if (d < m) { m = d; r = { u, s: a[0] }; } } } return (q[k] = m < 1 ? r : { u: NaN, s: c });
  }
  // 電車の車体と車の重なり。重なった点の、先頭からの距離[m]を返す（なければ -1）
  function touch(mesh, L, W, m = 0.06) {
    const c = Math.cos(mesh.rotation.y), s = Math.sin(mesh.rotation.y), n = nose(), x0 = mesh.position.x, z0 = mesh.position.z;
    for (let b = 0; b <= TRAM_HALF * 2; b += 0.8) { const p = sampleRoute(n - GAME.dir * b, -1.75 * GAME.dir), dx = p.x - x0, dz = p.z - z0; if (dx * dx + dz * dz > 90) continue; for (const k of [-1.33, 0, 1.33]) { const X = dx + p.nx * k, Z = dz + p.nz * k; if (I.inBox(X * c - Z * s, X * s + Z * c, L, W, m)) return b; } }
    return -1;
  }
  const occupied = s => { const g = gapTo(s); return g < 11 && g > -(TRAM_HALF * 2 + 11); };

  // --- 抽選：見通しがきき、直前に停留場や急カーブのない併用軌道の交差点から選ぶ ---
  function candidates() {
    const d = GAME.dir, end = STATIONS[d > 0 ? GAME.hi : GAME.lo].s, k = d > 0 ? 0 : 1;
    return signals.filter(g => g.cross && !g.side && g.lrt && (g.s - GAME.sHero) * d > 130 && (end - g.s) * d > 0
      && !STATIONS.some(st => (x => x > -12 && x < 100)((g.s - st.sd[k]) * d - TRAM_HALF))
      && !LIMIT_ZONES.some(z => (x => x > 0 && x < 110)((g.s - (d > 0 ? z.s1 : z.s0)) * d))
      && (q => q && conflict(q, g.s).u > q.stop)(crossPath(g.s, d))).sort((a, b) => (a.s - b.s) * d);
  }
  function hide() { car.mesh.visible = man.mesh.visible = warnMark.visible = bangMark.visible = false; car.mesh.userData.hz.visible = stopLamp.visible = false; }
  function giveBack() { if (victim && victim.give) victim.give(); victim = null; }
  function begin() { // 系統を選んだとき・折り返したとき
    giveBack(); hide(); ACC.reset(); cur = null; run = null; shake = 0; SUI.alert(''); const o = STATIONS[GAME.dir > 0 ? GAME.lo : GAME.hi].s;
    stats = I.newStats(Math.abs(GAME.sHero - o) < 30); list = I.draw(candidates(), { test });
  }
  function arm(ev) {
    const c = ev.x.s, d = GAME.dir; XC.c = NaN; cur = Object.assign(ev, { g: ev.x, c }); hide();
    if (ev.type === 'car') { const q = crossPath(c, d), x = conflict(q, c); ev.q = q; ev.s = x.s - d * car.W; ev.m = I.carEvent({ stop: q.stop - car.L, track: x.u, L: car.L, end: Math.min(q.len - 2, x.u + 80) }); onPath(q, ev.m.u, car.mesh, -1); car.mesh.visible = true; }
    else { ev.s = c - d * (PX + 0.4); ev.m = I.pedEvent({ track: PL - 1.75, far: PL * 2 }); man.mesh.visible = true; man.fwd = 0; K.crewStand(man); placeMan(0, 1); }
  }
  const say = (k, a, b, ms = 0) => { SUI.alert(k, a, b); alertT = ms; };

  // --- 接触 ---
  function crash(v) {
    if (!ACC.hit(v.key)) return false; victim = v; stats.hits++; decel = v.ped ? Math.max(6, GAME.speed ** 2 / (2 * Math.max(0.6, v.gap))) : I.crashDecel(GAME.speed); shake = 1; v.n0 = nose(); v.off = [0, 0]; v.yaw = 0;
    Object.assign(GAME, { atsLocked: false, pwr: 0, brk: 5, sigWait: null }); K.updateLeversUI(); AU.crash(); SUI.closeCard(); say('crash', '🚨 接触事故発生！', '緊急停車'); return true;
  }
  function crashCar(mesh, L, W, q, u, key, own) { // 当たっていれば事故処理を始めて、その内容を返す
    const b = ACC.canHit(key) ? touch(mesh, L, W) : -1; if (b < 0) return null; const c = cur && own ? cur.c : run ? run.s : XC.c, x = conflict(q, c), tr = isNaN(x.u) ? u : x.u;
    const m = own || I.carEvent({ stop: Math.max(0, (q.stop || 0) - L), track: tr, L, end: Math.min(q.len - 1, tr + 40) }); m.u = u; m.v = 0; m.state = 'hit'; m.hazard = true;
    return crash({ key, mesh, L, W, q, m, c, front: b < 2.5, own: !!own }) ? victim : null;
  }
  function moveVictim(dt) {
    const V = victim, m = V.m; if (V.ped) return;
    if (ACC.on && ACC.t < R.clearAt && V.front) { const a = sampleRoute(V.n0), b = sampleRoute(nose()), k = Math.hypot(b.x - a.x, b.z - a.z), f = k ? (k + 0.35 * Math.min(1, k)) / k : 0; V.off = [(b.x - a.x) * f, (b.z - a.z) * f]; V.yaw = GAME.dir * Math.min(0.2, k * 0.05); }
    if (m.state !== 'hit' && !V.own) m.step(dt, { gap: 999, v: GAME.speed });
    const far = m.track + I.TRAM_W + 0.35 + V.L, k = 1 - smooth((m.u - far) / 9); onPath(V.q, m.u, V.mesh, -1); V.mesh.position.x += V.off[0] * k; V.mesh.position.z += V.off[1] * k; V.mesh.rotation.y += V.yaw * k;
    if (!V.own && !ACC.on && (m.state === 'clear' ? !m.parked || !occupied(V.c) : m.state === 'flee' && m.u > m.track + 18)) giveBack(); else if (V.own && !ACC.on && m.state === 'clear') victim = null;
  }

  // --- 歩行者の姿勢 ---
  function sit(p, k) { // 尻もち
    if (p.B) { const B = p.B; B.Hips.position.y = p.hy - (p.l1 + p.l2) * 0.84 * k; B.Hips.rotation.set(0, 0, 0.15 * k); for (const s of ['L', 'R']) { B['Thigh' + s].rotation.z = 1.38 * k; B['Shin' + s].rotation.z = -0.42 * k; B['Foot' + s].rotation.z = 0.2 * k; B['UArm' + s].rotation.z = -0.75 * k; B['FArm' + s].rotation.z = 0.2; } B.Chest.rotation.set(0, 0, 0.16 * k); B.Head.rotation.set(0, 0, -0.1 * k); return; }
    for (const s of ['legL', 'legR']) p[s].rotation.z = 1.45 * k; p.armL.rotation.z = p.armR.rotation.z = -0.7 * k; p.kneeL.rotation.z = p.kneeR.rotation.z = -0.25 * k;
  }
  const bow = (p, k) => { K.crewStand(p); if (p.B) { p.B.Chest.rotation.z = -0.75 * k; p.B.Hips.rotation.z = -0.2 * k; p.B.Head.rotation.z = -0.25 * k; } };
  const startle = (p, k) => { K.crewStand(p); if (p.B) { p.B.UArmL.rotation.z = p.B.UArmR.rotation.z = 0.9 * k; p.B.FArmL.rotation.z = p.B.FArmR.rotation.z = 0.22 + 1.3 * k; p.B.Chest.rotation.z = 0.12 * k; } else p.armL.rotation.z = p.armR.rotation.z = 0.9 * k; };
  function placeMan(up, face) { // face：1=渡る向き -1=戻る向き 0=電車の方を見る
    const d = GAME.dir, m = cur.m, la = -d * PL + d * m.x, p = sampleRoute(cur.c - d * (PX - (man.fwd || 0)), la), to = p.heading + (face ? -face * d * Math.PI / 2 : d > 0 ? Math.PI : 0), r = man.mesh.rotation; man.mesh.position.set(p.x, p.y + up + 0.15 * smooth((Math.abs(la) - PL + 0.5) / 0.5), p.z);
    if (man.fresh !== cur) { man.fresh = cur; r.y = to; } r.y += Math.atan2(Math.sin(to - r.y), Math.cos(to - r.y)) * 0.22;
  }
  function moveMan(dt) {
    const m = cur.m, s = m.state; if (victim && victim.ped && ACC.on) { // 飛び退いて尻もち → 立って頭を下げる
      const t = ACC.t, k = smooth(t / 0.45), low = man.B ? 0 : 0.62; m.x = victim.x0 + (victim.x1 - victim.x0) * k; man.fwd = 5 * k; // 斜め前へ飛び退く（運転台からも見える位置）
      if (t < 2.7) { const q = smooth((t - 0.15) / 0.35); sit(man, q); placeMan(Math.sin(Math.min(1, t / 0.5) * Math.PI) * 0.45 - low * q, 0); } else if (t < 3.2) { const q = 1 - smooth((t - 2.7) / 0.5); sit(man, q); placeMan(-low * q, 0); } else if (t < R.clearAt) { bow(man, Math.sin(Math.min(1, (t - 3.2) / 0.8) * Math.PI)); placeMan(0, 0); }
      if (m.state === 'hit') return;
    }
    if (man.fwd) man.fwd = Math.min(man.fwd, Math.min(m.x, m.far - m.x) * 0.5); // 歩道へ着くまでに横断歩道の線へ戻る
    if (s === 'cross' || s === 'back' || s === 'go') { man.ph += 5.2 * m.v / 1.25 * dt; K.walkPose(man, man.ph); placeMan(0, s === 'back' ? -1 : 1); }
    else if (s === 'turn') { const k = Math.min(1, m.t / 0.45); startle(man, 1 - k * 0.5); placeMan(Math.sin(k * Math.PI) * 0.22, 0); }
    else if (s === 'freeze') { startle(man, 0.8); placeMan(0, 0); } else { K.crewStand(man); placeMan(0, 1); }
  }

  // --- 毎フレーム：信号の段階を決めたあと、車を動かす前に呼ぶ ---
  function step(dt, t) {
    clockT = t; warnMark.visible = bangMark.visible = false; const d = GAME.dir, v = GAME.speed;
    if (alertT > 0 && (alertT -= dt) <= 0) SUI.alert('');
    for (const e of ACC.step(dt)) {
      if (e === 'call') say('crash', '🚨 司令所へ連絡・安全確認中…', 'しばらくお待ちください');
      else if (e === 'clear' && victim) { const m = victim.m; if (victim.ped) { m.state = m.home ? 'back' : 'go'; m.t = 0; } else if (!victim.front && m.u < m.track) { m.state = 'back'; m.v = 0; } else m.flee(); }
      else if (e === 'done') { K.penalty(R.hitPts); stats.delay += R.hitDelay; GAME.brk = 2; K.updateLeversUI(); if (victim && victim.ped) victim = null; say('safe', '安全確認完了', `減点 -${R.hitPts}点 / 遅延 +${R.hitDelay}秒　運転を再開できます`, 4); }
    }
    if (run && !ACC.on) { // 信号冒進：青で走ってくる車との接触
      if (gapTo(run.s) < -(TRAM_HALF * 2 + 14) || gapTo(run.s) > 40) run = null;
      else { // o=道のり u を持つもの（交差道路の車は自分、右折車は turn）
        const hit = (x, o, q) => { if (victim || !x.mesh.visible) return; const V = crashCar(x.mesh, x.L, wOf(x.L), q, o.u, x); if (V) { x.inc = true; x.v = 0; V.give = () => { x.inc = false; o.u = V.m.u; }; } };
        if (XC.c === run.s) XC.cars.forEach(x => hit(x, x, crossPath(run.s, x.e))); trafficCars.forEach(x => { if (x.turn && x.turn.u >= 0 && x.turn.c === run.s) hit(x, x.turn, x.turn.q); });
      }
    }
    if (!cur) { const n = list.find(e => !e.m && (g => g < 400 && g > 25)(gapTo(e.x.s))); if (n && !walking() && !victim) arm(n); }
    if (cur) {
      const e = cur, m = e.m, gap = gapTo(e.s), isCar = e.type === 'car', g = e.g;
      // 公共車両優先：出来事のある交差点では、電車が近づいたら進行の現示にして保つ
      if (!e.over && gap < 190 && gap > -2 && !walking()) { if (g.ph !== 'A') g.off += dt * 5; else if (g.rem < 14) g.off -= dt; }
      const trig = isCar ? Math.min(R.carFar, Math.max(e.trig, v * 7.5)) : Math.min(R.pedFar, Math.max(e.trig, v * 5.4));
      if (m.state === 'wait' && gap <= trig && gap > 25 && g.ph === 'A' && v > 0.5 && !ACC.on && !walking()) { m.start(); AU.nudge(); if (isCar) say('warn', '⚠️ 車が線路内に進入！', '警笛（H）で知らせる・ブレーキで停車'); else say('warn', '❗ 歩行者が信号無視！', '早めの警笛（H）・ブレーキ'); }
      if (m.state !== 'hit') { const was = m.state; m.step(dt, { gap, v }); if (was === 'block' && m.state === 'react' && !m.honked || was === 'freeze' && m.state === 'turn' && !m.honked) say('info', isCar ? '車が気づいて退避します' : '歩行者が退避します', '安全を確認して進行', 3); }
      if (isCar) {
        if (!victim || !victim.own) onPath(e.q, m.u, car.mesh, -1);
        if (m.active() && m.state !== 'hit' && !ACC.on) crashCar(car.mesh, car.L, car.W, e.q, m.u, 'car', m);
        stopLamp.visible = m.brake || m.state === 'hit'; if (m.active() && !e.over) put(warnMark, car.mesh.position, 1.9);
      } else {
        const bd = GAME.brk === 5 ? 4.8 : GAME.brk * 0.8, stopIn = bd > 0 ? v * v / (2 * bd) : 1e9;
        if (m.active() && m.state !== 'hit' && m.inside() && v > 0.15 && gap > -3 && gap < 0.3 + v * 0.38 && gap - stopIn < 0.1 && ACC.canHit('ped')) { m.home = m.x <= m.track + 0.2; if (crash({ key: 'ped', ped: true, m, c: e.c, gap, x0: m.x, x1: m.track + (m.home ? -1 : 1) * 2.1 })) m.state = 'hit'; }
        moveMan(dt); if (m.active() && !e.over) put(bangMark, man.mesh.position, 1.85);
      }
      if (!e.over && !ACC.on && gap < -3) { // 通り過ぎた
        e.over = true; const hit = !!e.hit;
        if (m.honked && !hit) { const p = isCar ? R.carPts : R.pedPts; stats.near++; stats.nearPts += p; GAME.score += p; AU.jingle(true); SUI.alert(''); K.showBanner('ヒヤリハット回避', `警笛で接触を防いだ　+${p}点`, '#4ade80', null, 2600); } else if (!hit && m.warned) SUI.alert('');
      }
      if (ACC.on && victim && (victim.own || victim.ped)) e.hit = true;
      if ((e.over && gap < -130 || gap < -400 || gap > 600) && !victim) { hide(); cur = null; }
      else if (isCar && m.state === 'clear' && !m.parked && e.over) car.mesh.visible = false;
    }
    if (victim) moveVictim(dt);
    // ハザード：事故のあいだは周りの車もいっせいに点滅する
    const on = t * 1.5 % 1 < 0.52; car.mesh.userData.hz.visible = on && !!cur && cur.type === 'car' && !!cur.m.hazard;
    const lit = c => { hazardOf(c.mesh).visible = on && (frozen(c.mesh) || !!c.inc); }; trafficCars.forEach(lit); XC.cars.forEach(lit);
  }
  const frozen = mesh => ACC.on && !!victim && (() => { const p = sampleRoute(victim.c); return Math.hypot(mesh.position.x - p.x, mesh.position.z - p.z) < 90; })();
  // 出来事のあいだ、その交差点へほかの車を入れない
  const blocks = s => { if (victim && victim.c === s) return true; if (!cur || cur.c !== s) return false; const m = cur.m, g = gapTo(cur.s); if (m.state === 'wait') return !cur.over && !walking() && g > 0 && g < cur.trig + 40 && GAME.speed > 0.5; return cur.type === 'car' ? m.state !== 'clear' && m.u < m.track + 18 : m.state !== 'clear'; };
  // 対向の電車は、出来事の交差点の手前で待つ
  const holdOpp = s => !walking() && ((!!victim && victim.c === s) || (!!cur && cur.c === s && !cur.over));
  // 交差する車の前にある障害物までの余裕[m]：進入した車のうしろ、交差点をふさいでいる電車
  function room(q, c, e, u, L) {
    let w = 99; if (e !== null && cur && cur.type === 'car' && cur.c === c && e === GAME.dir && car.mesh.visible && cur.m.u > u) w = Math.min(w, cur.m.u - u - car.L - L - 1.8);
    if (!walking() && occupied(c) && !(run && run.s === c && GAME.speed > 0.5)) { /* 赤で飛び込んできた電車はよけられない */ const x = conflict(q, c), g = gapTo(x.s), d = x.u - 1.9 - L - u; if (g < 2 && g > -(TRAM_HALF * 2 + 2) && d > -0.6) w = Math.min(w, d); } return Math.max(0, w);
  }
  return {
    begin, step, blocks, holdOpp, room, frozen, occupied, test,
    horn() { const m = cur && cur.m; if (!m || ACC.on || walking() || !m.active()) return; const ok = m.horn({ gap: gapTo(cur.s), v: GAME.speed }); if (ok) { if (m.late) say('warn', '❗ 歩行者が立ちすくんでいる！', '非常ブレーキ！'); else say('info', cur.type === 'car' ? '車が警笛に気づいて退避中' : '歩行者が歩道へ引き返します', '', 3); } },
    ran(sg) { run = sg; stats.runs++; },
    crossing: () => cur && !cur.over && !walking() && gapTo(cur.s) < 220 ? cur.g : null, // 交差道路の車を出す交差点
    queue: (c, e) => cur && cur.type === 'car' && cur.c === c && e === GAME.dir ? 8 : 0, // 進入する車のうしろに並ばせる
    finish: () => { const first = !stats.closed, p = I.finish(stats); return { bonus: first ? p : 0, stats }; },
    get locked() { return ACC.on; }, get decel() { return decel; }, get stats() { return stats; }, get list() { return list; }, get cur() { return cur; }, get victim() { return victim; }, ACC, car, man,
    shake(dt) { if (shake <= 0) return null; shake = Math.max(0, shake - dt / 0.6); const a = shake * shake * 0.2, o = new T.Vector3(Math.sin(clockT * 71) * a, Math.sin(clockT * 93 + 1) * a, Math.sin(clockT * 83 + 2) * a); camera.position.add(o); camera.updateMatrixWorld(); return o; }
  };
};
