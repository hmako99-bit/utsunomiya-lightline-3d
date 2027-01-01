// 交差点の出来事の規則を、電車の動きを1次元でまねて確かめる
const test = require('node:test'), assert = require('node:assert/strict');
const I = require('../js/incident.js'), R = I.RULE, DT = 1 / 60;
const rng = seed => () => { seed = (seed + 0x6D2B79F5) | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
const LIST = [430, 830, 1890, 2130, 2490, 2772, 3130, 10657, 11174, 11692, 12051, 12400, 13737].map(s => ({ s }));

// 車：停止線は線路の 16m 手前、半長 2.3m
function runCar({ gap = 75, v = 9, horn = null, brake = null, honkStopped = null, max = 60 }) {
  const e = I.carEvent({ stop: 0, track: 16, L: 2.3 }), log = { hit: false, minGap: gap, stopped: false }; e.start(); let still = 0, off = false;
  for (let t = 0; t < max && gap > -35; t += DT) {
    if (horn !== null && gap <= horn && !e.honked) e.horn();
    if (brake !== null && gap <= brake) off = true;
    if (off && v > 0 && !log.stopped) { v = Math.max(0, v - 4.8 * DT); if (!v) log.stopped = true; }
    if (log.stopped) { still += DT; if (honkStopped !== null && still > honkStopped) e.horn(); if (e.clear() && e.u > 16) v = Math.min(9, v + 1 * DT); }
    gap -= v * DT; e.step(DT, { gap, v }); log.minGap = Math.min(log.minGap, gap);
    if (gap < 0 && gap > -29.5 && e.inside()) { log.hit = true; log.hitV = v; break; }
  }
  return { ...log, e, gap, still };
}
function runPed({ gap = 50, v = 9, horn = null, brake = null, max = 60 }) {
  const e = I.pedEvent({ track: 11.15, far: 25.8 }), log = { hit: false, stopped: false }; e.start(); let off = false;
  for (let t = 0; t < max && gap > -35; t += DT) {
    if (horn !== null && gap <= horn && !e.honked) e.horn({ gap, v });
    if (brake !== null && gap <= brake) off = true;
    if (off && !log.stopped) { v = Math.max(0, v - 4.8 * DT); if (!v) log.stopped = true; }
    if (log.stopped && e.clear() && e.state !== 'cross') v = Math.min(9, v + DT);
    gap -= v * DT; e.step(DT, { gap, v }); if (gap < 0.3 && gap > -3 && v > 0.15 && e.inside()) { log.hit = true; break; }
  }
  return { ...log, e, gap };
}

test('抽選：車は1〜2台、歩行者は1〜2人で、同じ交差点に重ならない', () => {
  const cars = new Set(), peds = new Set(), used = new Set();
  for (let k = 0; k < 3000; k++) {
    const o = I.draw(LIST, { rand: rng(k) }), c = o.filter(e => e.type === 'car'), p = o.filter(e => e.type === 'ped');
    cars.add(c.length); peds.add(p.length); o.forEach(e => used.add(e.i)); assert.equal(new Set(o.map(e => e.i)).size, o.length);
    if (c.length === 2) { assert.ok(Math.abs(c[0].i - c[1].i) > 1); assert.ok(Math.abs(c[0].x.s - c[1].x.s) >= 600); }
    for (const e of o) { const [a, b] = e.type === 'car' ? [60, 90] : [40, 60]; assert.ok(e.trig >= a && e.trig <= b); }
    for (let i = 1; i < o.length; i++) assert.ok(o[i].x.s - o[i - 1].x.s >= 250);
  }
  assert.deepEqual([...cars].sort(), [1, 2]); assert.deepEqual([...peds].sort(), [1, 2]); assert.equal(used.size, LIST.length);
});
test('抽選：?test_incident=1 は最初が車、次が歩行者。候補が少なくても落ちない', () => {
  assert.deepEqual(I.draw(LIST, { test: true }).map(e => [e.i, e.type]), [[0, 'car'], [1, 'ped']]);
  assert.deepEqual(I.draw([], {}), []); assert.equal(I.draw(LIST.slice(0, 1), {}).length, 1);
});
test('車：電車が着く前に線路をふさいで止まる', () => {
  for (const v of [5, 8.3, 11.1]) { const gap = Math.min(90, Math.max(60, v * 7.5)), e = I.carEvent({ stop: 0, track: 16, L: 2.3 }); e.start(); let g = gap, top = 0; while (e.state === 'creep' && g > 0) { g -= v * DT; e.step(DT, { gap: g, v }); top = Math.max(top, e.v); } assert.equal(e.state, 'block', `v=${v}`); assert.ok(g > 3, `v=${v} gap=${g}`); assert.ok(top < 5, 'するすると進む速さ'); assert.ok(e.inside() && e.brake); }
});
test('車：警笛で退避し、接触せずに通過できる（早ければ後退、線路の上なら前進）', () => {
  const early = runCar({ horn: 72 }); assert.equal(early.hit, false); assert.equal(early.e.plan, 'back'); assert.ok(early.e.honked);
  const mid = runCar({ horn: 30 }); assert.equal(mid.hit, false); assert.equal(mid.e.plan, 'flee');
});
test('車：警笛なし、または遅い警笛では接触する', () => { assert.equal(runCar({}).hit, true); assert.equal(runCar({ horn: 8 }).hit, true); });
test('車：非常ブレーキで寸前停止でき、停車後の警笛で退避する', () => {
  const r = runCar({ brake: 14, honkStopped: 1 }); assert.equal(r.hit, false); assert.ok(r.stopped && r.minGap < 0 && r.e.honked); assert.ok(r.still < 30);
});
test('車：警笛を鳴らさなくても、停車から一定時間で自動で退避する', () => { const r = runCar({ brake: 14 }); assert.equal(r.hit, false); assert.ok(r.stopped && !r.e.honked && r.gap < -30); });
test('歩行者：余裕のある警笛で歩道へ引き返す', () => { const r = runPed({ horn: 40 }); assert.equal(r.hit, false); assert.equal(r.e.state, 'clear'); assert.equal(r.e.x, 0); assert.equal(r.e.late, false); });
test('歩行者：遅い警笛では立ちすくみ、非常ブレーキなら助かり、そのままなら接触する', () => {
  const a = runPed({ horn: 9 }); assert.equal(a.hit, true); assert.equal(a.e.late, true); const b = runPed({ horn: 10, brake: 10 }); assert.equal(b.hit, false); assert.ok(b.stopped); assert.equal(runPed({}).hit, true);
});
test('歩行者：停車すれば警笛がなくても退避する', () => { const r = runPed({ brake: 12 }); assert.equal(r.hit, false); assert.ok(r.gap < -30); });
test('事故処理：接触から約6秒で操作できるようになり、途中の段階が1回ずつ順に来る', () => {
  const a = I.accident(), ev = []; assert.ok(a.hit('car')); let t = 0; while (a.on) { t += DT; for (const e of a.step(DT)) ev.push([e, t]); assert.ok(t < 10); }
  assert.deepEqual(ev.map(e => e[0]), ['call', 'clear', 'done']); assert.ok(Math.abs(t - 6) < 0.05); assert.ok(Math.abs(ev[1][1] - 4) < 0.05);
});
test('事故処理：処理中と再開後3秒は、同じ相手と二重に接触しない', () => {
  const a = I.accident(); a.hit('car'); assert.equal(a.hit('car'), false); assert.equal(a.hit('other'), false); while (a.on) a.step(DT);
  assert.equal(a.canHit('car'), false); assert.equal(a.canHit('other'), true); for (let t = 0; t < 2.9; t += DT) a.step(DT); assert.equal(a.hit('car'), false); for (let t = 0; t < 0.2; t += DT) a.step(DT); assert.equal(a.canHit('car'), true);
});
test('事故処理：退避は運転再開までに線路の外へ終わる', () => { const e = I.carEvent({ stop: 0, track: 16, L: 2.3 }); e.u = 16; e.flee(); for (let t = 0; t < R.lock - R.clearAt; t += DT) e.step(DT, { gap: 1, v: 0 }); assert.ok(e.clear()); });
test('事故処理：70km/h まで、5m 以内で止まる強さになる', () => { for (const v of [1, 5, 11.1, 19.4]) { const a = I.crashDecel(v); assert.ok(a >= 6 && v * v / (2 * a) <= 5); } });
test('リザルト：無事故ボーナスは始発から通して接触0のときだけ、1回だけ', () => {
  const ok = I.newStats(true); assert.equal(I.finish(ok), R.cleanPts); ok.hits = 1; assert.equal(I.finish(ok), R.cleanPts); // 締めたあとは変わらない
  const hit = I.newStats(true); hit.hits = 1; assert.equal(I.finish(hit), 0); assert.equal(I.finish(I.newStats(false)), 0);
});
