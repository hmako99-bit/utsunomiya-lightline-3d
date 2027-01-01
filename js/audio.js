// 音：Tone.js 15.1.22（assets/vendor）で、走行音・警笛・ドア・きしみ・雨上がりの環境音を鳴らす。
// 車内放送・メロディー・ドアチャイムは実際に録音した音（sound-data.js）を同じ出口から流す。
// 西側の駅名放送とドアの開閉音は assets/audio/west_voice.mp3（頭出しは voice-data.js、scripts/build_voice.py で作る）。
// ブラウザの自動再生の決まりに合わせ、利用者が最初に触れるまで AudioContext は作らない。
(() => {
  const clamp = (v, a, b) => Math.min(b, Math.max(a, v)), lerp = (a, b, t) => a + (b - a) * t, ss = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
  const DATA = window.LRT_SOUND, REC = window.LRT_VOICE, A = window.LRT_AUDIO = { ready: false, on: true, buf: null, rec: null, busy: 0, played: [], dbg: {} };
  let T, N, loading = false, voice = [], at = 0, dist = null, fail = false;
  window.TONE_SILENCE_LOGGING = true;

  // --- VVVF と歯車の音の高さ -------------------------------------------------------------
  // 録音した加速・減速の音を周波数分析して合わせた値（v は m/s）
  //   キャリア：起動時 354Hz から速度に比例して上がり、約 17km/h で 2kHz に達して一定になる
  //   側帯波：キャリアとの差が 2×電動機周波数（約 27.7Hz × v）
  //   歯車・トルク脈動：約 83Hz × v。70km/h で約 1.6kHz
  const pitch = v => { const f1 = 13.85 * v, fc = 2000 - Math.log(1 + Math.exp((1646 - 350 * v) / 60)) * 60; return { f1, fc, gear: 6 * f1 }; };
  A.pitch = pitch;

  const to = (p, v, tc = 0.06) => { if (Math.abs((p._w ?? NaN) - v) <= Math.abs(v) * 0.002 + 1e-6) return; p._w = v; p.setTargetAtTime(v, T.immediate(), tc); };
  const gain = (v, out) => new T.Gain(v).connect(out);
  const osc = (type, f, g, out) => { const q = { g: gain(g, out), o: new T.Oscillator({ type, frequency: f }) }; q.o.connect(q.g); q.o.start(); return q; };

  function build() {
    const n = N = {};
    n.limit = new T.Limiter(-2).toDestination(); n.comp = new T.Compressor({ threshold: -16, ratio: 3.5, attack: 0.01, release: 0.2 }).connect(n.limit); n.master = gain(1, n.comp);
    n.ride = gain(0, n.master); // 車内で聞こえる音（散策中は消す）
    n.clips = gain(1.5, n.master);
    // モーター：床下から聞こえるので高い成分をまるめる
    n.body = new T.Filter({ type: 'lowpass', frequency: 3400, rolloff: -12 }).connect(n.ride); n.peak = new T.Filter({ type: 'peaking', frequency: 1250, Q: 0.7, gain: 4 }).connect(n.body); n.motor = gain(0, n.peak);
    n.c0 = osc('triangle', 400, 0.42, n.motor); n.c1 = osc('triangle', 420, 0.34, n.motor); n.c2 = osc('sine', 380, 0.20, n.motor); n.c3 = osc('sine', 800, 0.10, n.motor); // キャリアと側帯波、2倍の成分
    n.gearG = gain(0, n.peak); n.g0 = osc('triangle', 80, 0.55, n.gearG); n.g1 = osc('sine', 160, 0.16, n.gearG); n.hum = osc('sine', 60, 0, n.body); // 歯車、床下機器のうなり
    // 転がり音・風
    const noise = (type, f, out, o = {}) => { const s = new T.Noise(type), l = new T.Filter({ type: 'lowpass', frequency: f, rolloff: -12, ...o }), g = gain(0, out); s.connect(l); l.connect(g); s.start(); return { s, l, g }; };
    n.roll = noise('brown', 220, n.ride); n.wind = noise('pink', 700, n.ride, { type: 'bandpass', Q: 0.5 }); n.brake = noise('white', 3200, n.ride, { type: 'bandpass', Q: 0.8 });
    // 急曲線のきしみ：狭い帯域の雑音と、ゆれる純音
    n.sq = gain(0, n.ride); for (const [f, q, g] of [[2350, 38, 2.2], [3120, 50, 1.6]]) { const s = new T.Noise('white'), l = new T.Filter({ type: 'bandpass', frequency: f, Q: q }), k = gain(g, n.sq); s.connect(l); l.connect(k); s.start(); }
    n.sqo = osc('sine', 2360, 0.05, n.sq); n.sql = new T.LFO({ frequency: 5.3, min: -14, max: 16 }).connect(n.sqo.o.detune); n.sql.start();
    // レールの継ぎ目
    n.jointG = gain(0.9, n.ride); n.jl = new T.Filter({ type: 'lowpass', frequency: 1500 }).connect(n.jointG); n.joint = [0, 1].map(() => new T.NoiseSynth({ noise: { type: 'brown' }, envelope: { attack: 0.001, decay: 0.045, sustain: 0 }, volume: -7 }).connect(n.jl)); n.thump = new T.MembraneSynth({ pitchDecay: 0.012, octaves: 2.2, envelope: { attack: 0.001, decay: 0.09, sustain: 0, release: 0.02 }, volume: -15 }).connect(n.jointG);
    // ドア（プラグドア）
    n.doorF = new T.Filter({ type: 'bandpass', frequency: 1400, Q: 1.1 }).connect(n.ride); n.slide = new T.NoiseSynth({ noise: { type: 'pink' }, envelope: { attack: 0.12, decay: 0.2, sustain: 0.55, release: 0.25 }, volume: -17 }).connect(n.doorF); n.doorM = osc('triangle', 210, 0, n.ride); n.latch = new T.MembraneSynth({ pitchDecay: 0.02, octaves: 1.6, envelope: { attack: 0.001, decay: 0.12, sustain: 0, release: 0.03 }, volume: -11 }).connect(n.ride);
    n.bell = new T.PolySynth(T.FMSynth, { harmonicity: 3.01, modulationIndex: 2.2, envelope: { attack: 0.002, decay: 0.7, sustain: 0, release: 0.3 }, modulationEnvelope: { attack: 0.002, decay: 0.3, sustain: 0, release: 0.2 }, volume: -15 }).connect(n.master);
    // 警笛：2つの音を重ねた電気笛
    n.hornF = new T.Filter({ type: 'lowpass', frequency: 1900, rolloff: -12 }).connect(n.master); n.horn = new T.PolySynth(T.Synth, { oscillator: { type: 'fatsawtooth', count: 2, spread: 9 }, envelope: { attack: 0.035, decay: 0.1, sustain: 0.85, release: 0.22 }, volume: -15 }).connect(n.hornF);
    n.jingle = new T.PolySynth(T.Synth, { oscillator: { type: 'triangle' }, envelope: { attack: 0.01, decay: 0.25, sustain: 0, release: 0.1 }, volume: -14 }).connect(n.master);
    // 雨上がり：ぬれた街のざわめき、水を踏む音、しずく
    n.wet = noise('pink', 2600, n.master, { type: 'highpass' }); n.wetRail = noise('white', 4200, n.ride, { type: 'bandpass', Q: 0.6 }); n.drop = new T.PolySynth(T.Synth, { oscillator: { type: 'sine' }, envelope: { attack: 0.001, decay: 0.07, sustain: 0, release: 0.03 }, volume: -27 }).connect(new T.Panner(0.2).connect(n.master));
  }

  // 最初の操作のときに呼ぶ。ここで初めて Tone.js を読み込み、AudioContext が動き出してから部品を組む
  let script = null, waking = false;
  A.unlock = () => {
    if (!A.on || fail) return; T = window.Tone;
    if (!T) { if (!script) { script = document.createElement('script'); script.src = 'assets/vendor/Tone-15.1.22.js'; script.onload = () => A.unlock(); script.onerror = () => { script.remove(); script = null; }; document.head.appendChild(script); } return; }
    if (N) { const c = T.getContext(); if (c.state !== 'running') Promise.resolve(c.resume()).catch(() => {}); return; }
    if (waking) return; waking = true;
    if (!A.ctx) { A.ctx = new T.Context({ latencyHint: 'interactive', lookAhead: 0.02 }); T.setContext(A.ctx, true); }
    const free = setTimeout(() => { waking = false; }, 1500); // 許可が下りなければ、次の操作でやり直す
    Promise.resolve(A.ctx.resume()).then(() => { clearTimeout(free); waking = false; if (N || A.ctx.state !== 'running') return; build(); A.ready = true; load(); }).catch(e => { fail = true; console.warn('音を準備できませんでした', e); });
  };
  function loadRec(left) {
    if (!REC || A.rec || location.protocol === 'file:') return;
    fetch(REC.src).then(r => { if (!r.ok) throw new Error(r.status); return r.arrayBuffer(); }).then(b => T.getContext().decodeAudioData(b)).then(b => { A.rec = new T.ToneAudioBuffer(b); }).catch(e => left ? setTimeout(loadRec, 1500, left - 1) : console.warn('西側の放送を読み込めませんでした', e)); // チャイムだけで続ける
  }
  function load() {
    loadRec(2);
    if (!DATA || loading) return; loading = true; const s = atob(DATA.b64), a = new Uint8Array(s.length); for (let i = 0; i < s.length; i++) a[i] = s.charCodeAt(i);
    T.getContext().decodeAudioData(a.buffer).then(b => {
      A.buf = new T.ToneAudioBuffer(b);
      for (const k of ['idle', 'roll']) { const [p, l] = DATA.pos[k], g = gain(0, N.ride), q = new T.ToneBufferSource({ url: A.buf, loop: true, loopStart: p + 0.1, loopEnd: p + l - 0.3 }).connect(g); q.start(T.now(), p + 0.1); N['r_' + k] = { q, g }; }
    }).catch(e => console.warn('録音した音を読み込めませんでした', e)); // 合成音だけで続ける
  }
  A.now = () => T ? T.immediate() : 0; A.nodes = () => N;
  A.mute = m => { A.on = !m; if (N) { N.master.gain.cancelScheduledValues(T.immediate()); to(N.master.gain, m ? 0 : 1, 0.03); if (m) A.hush(); } };

  // --- 録音した音 ---
  A.clip = (k, after = 0, g = 1, isVoice = false) => {
    const own = REC && REC.pos[k], src = own ? A.rec : A.buf; if (!src || !A.on) return 0;
    const [p, l] = own || DATA.pos[k], t = T.immediate() + after, h = gain(g, N.clips), q = new T.ToneBufferSource({ url: src, fadeOut: 0.02, onended: () => setTimeout(() => { voice = voice.filter(x => x !== q); q.dispose(); h.dispose(); }, 60) }).connect(h); q.start(t, p, l + 0.05);
    if (isVoice) { voice.push(q); A.busy = Math.max(A.busy, t + l); } A.played.push(k); if (A.played.length > 40) A.played.shift(); return l;
  };
  A.hush = () => { voice.forEach(q => { try { q.stop(T.immediate()); } catch { /* もう止まっている */ } }); voice = []; A.busy = 0; };
  A.speaking = () => voice.length > 0;

  // --- 合成した音 ---
  const play = f => (...a) => { if (!A.on) return; A.unlock(); if (!A.ready) return; try { f(T.now(), ...a); } catch (e) { console.warn('音', e); } };
  A.horn = play(t => { A.played.push('horn'); N.horn.triggerAttackRelease([370, 466.2], 0.55, t); });
  // 接触音：鈍い衝撃と、車体のきしむ短い金属音（はでにしない）
  A.crash = play(t => { A.played.push('crash'); N.thump.triggerAttackRelease(44, 0.16, t, 1); N.latch.triggerAttackRelease(58, 0.2, t + 0.02, 1); N.slide.triggerAttackRelease(0.22, t + 0.03, 1); N.bell.triggerAttackRelease([233, 311], 0.12, t + 0.01, 0.5); });
  A.bell = play((t, open) => (open ? [1318.5, 1046.5] : [1046.5, 1318.5, 1046.5, 1318.5]).forEach((f, i) => N.bell.triggerAttackRelease(f, 0.3, t + i * (open ? 0.32 : 0.24), 0.8)));
  A.jingle = play((t, good) => { N.jingle.set({ oscillator: { type: good ? 'triangle' : 'sawtooth' } }); (good ? [523, 659, 784, 1046] : [210, 185]).forEach((f, i) => N.jingle.triggerAttackRelease(f, 0.2, t + i * 0.1, good ? 0.8 : 0.5)); });
  // 停車OK：澄んだ2音。得点カード：評価ごとの短い旋律（PERFECT は高く駆け上がり、OVER は静かに下がる）
  A.stopOk = play((t, gold) => { A.played.push('stopOk'); (gold ? [1568, 2093, 2637] : [1318.5, 1760]).forEach((f, i) => N.bell.triggerAttackRelease(f, 0.4, t + i * 0.11, 0.95)); });
  A.nudge = play(t => { A.played.push('nudge'); [587.3, 587.3].forEach((f, i) => N.jingle.triggerAttackRelease(f, 0.09, t + i * 0.16, 0.55)); });
  const TUNE = { PERFECT: [[523.3, 0], [659.3, 0.09], [784, 0.18], [1046.5, 0.27], [1318.5, 0.40], [1568, 0.40], [2093, 0.56]], GREAT: [[523.3, 0], [659.3, 0.1], [784, 0.2], [1046.5, 0.32], [1318.5, 0.32]], GOOD: [[523.3, 0], [659.3, 0.12], [784, 0.24]], OVER: [[440, 0], [349.2, 0.17], [293.7, 0.34]] };
  A.rank = play((t, k) => { A.played.push('rank-' + k); N.jingle.set({ oscillator: { type: 'triangle' } }); TUNE[k].forEach(([f, d]) => N.jingle.triggerAttackRelease(f, 0.3, t + d, k === 'OVER' ? 0.55 : 0.85)); if (k === 'PERFECT') [2093, 2637, 3136].forEach((f, i) => N.bell.triggerAttackRelease(f, 0.5, t + 0.62 + i * 0.07, 0.5)); });
  // プラグドア：外へ押し出す音 → すべる音 → 止まる音（閉じるときは逆順で、最後にはまり込む）
  // ドアの実録音。開け閉めを続けて押したら、鳴っている方を短く絞って止めてから新しい方を鳴らす
  let doorQ = null;
  A.doorRec = (open, after) => {
    if (!A.on || !A.ready || !A.rec) return false; const [p, l] = REC.pos[open ? 'dopen' : 'dclose'], h = gain(0.72, N.clips), t = T.immediate() + after;
    if (doorQ) try { doorQ.stop(T.immediate()); } catch { /* もう止まっている */ }
    const q = doorQ = new T.ToneBufferSource({ url: A.rec, fadeOut: 0.03, onended: () => { if (doorQ === q) doorQ = null; setTimeout(() => { q.dispose(); h.dispose(); }, 50); } }).connect(h); q.start(t, p, l); A.played.push(open ? 'dopen' : 'dclose'); A.dbg.door = t; return true;
  };
  let doorEnd = 0; // 続けて開け閉めしても、前の音が鳴り終わってから次を鳴らす
  A.door = play((t, open, g = 1, after = 0) => {
    t = Math.max(t + after, doorEnd); doorEnd = t + 1.75; const F = N.doorF.frequency, m = N.doorM, d = 1.45; A.played.push(open ? 'door+' : 'door-'); if (open) N.latch.triggerAttackRelease(92, 0.06, t, 0.5 * g); N.slide.triggerAttackRelease(d, t + 0.10, 0.8 * g);
    F.cancelScheduledValues(t); F.setValueAtTime(open ? 900 : 1700, t); F.linearRampToValueAtTime(open ? 1900 : 800, t + d); m.o.frequency.cancelScheduledValues(t); m.o.frequency.setValueAtTime(open ? 170 : 260, t); m.o.frequency.linearRampToValueAtTime(open ? 265 : 160, t + d);
    m.g.gain.cancelScheduledValues(t); m.g.gain.setValueAtTime(0, t); m.g.gain.linearRampToValueAtTime(0.022 * g, t + 0.2); m.g.gain.setValueAtTime(0.022 * g, t + d - 0.15); m.g.gain.linearRampToValueAtTime(0, t + d + 0.05); N.latch.triggerAttackRelease(open ? 70 : 58, 0.09, t + d + 0.12, (open ? 0.5 : 0.95) * g);
  });

  const AXLES = [10.9, 9.1, 0.9, -0.9, -9.1, -10.9], JOINT = 25; // 3台車×2軸。編成の中心からの位置と、継ぎ目の間隔[m]
  // 毎フレーム呼ぶ。s = { v 速度m/s, s 位置m, pwr 0-4, brk 0-5, over, doors, walk, curve 1/m, wet, hollow 高架や橋 }
  A.step = s => {
    if (!A.ready || !A.on) return; const now = performance.now(), n = N, v = s.v;
    if (!s.walk && v > 0.3 && dist !== null && Math.abs(s.s - dist) < 3) AXLES.forEach((a, i) => { if (Math.floor((s.s + a) / JOINT) !== Math.floor((dist + a) / JOINT)) joint(i, v, s.hollow); }); dist = s.s;
    if (now - at < 45) return; at = now;
    const P = pitch(v), acc = s.pwr > 0 && !s.over && !s.doors ? 0.35 + 0.65 * s.pwr / 4 : 0, reg = (s.brk > 0 || s.over) && v > 0.4 ? (0.5 + 0.5 * Math.min(s.brk || 3, 4) / 4) * ss(0.7, 1.9, v) : 0, load = Math.max(acc, reg); // 回生ブレーキは約 3km/h 以下で切れ、摩擦ブレーキだけになる
    to(n.ride.gain, s.walk ? 0 : T.immediate() < A.busy ? 0.6 : 1, 0.25);
    // 電力を流していないとき（惰行・停車）はインバータの音が消え、歯車と転がりだけが残る
    to(n.motor.gain, load * lerp(0.115, 0.034, ss(4.2, 9.5, v)), 0.05);
    for (const [q, f] of [[n.c0, P.fc], [n.c1, P.fc + 2 * P.f1], [n.c2, Math.max(60, P.fc - 2 * P.f1)], [n.c3, Math.min(4200, 2 * P.fc + P.f1)]]) to(q.o.frequency, f, 0.03);
    to(n.g0.o.frequency, Math.max(30, P.gear), 0.03); to(n.g1.o.frequency, Math.max(60, P.gear * 2), 0.03); to(n.gearG.gain, ss(2.5, 9, v) * (0.020 + 0.050 * load) * (1 - 0.35 * ss(13, 19.5, v)), 0.08);
    to(n.hum.o.frequency, 58 + v * 3.2, 0.1); to(n.hum.g.gain, 0.012 + 0.010 * ss(0, 6, v), 0.2);
    to(n.roll.l.frequency, 150 + v * 38 + (s.hollow ? -60 : 0), 0.12); to(n.roll.g.gain, Math.pow(clamp(v / 19.5, 0, 1), 1.2) * (s.hollow ? 0.62 : 0.42), 0.12); to(n.wind.l.frequency, 380 + v * 32, 0.2); to(n.wind.g.gain, 0.085 * ss(9, 19.5, v), 0.2);
    to(n.brake.g.gain, s.brk > 0 || s.over ? 0.020 * ss(3.2, 1.2, v) * ss(0, 0.5, v) + (s.brk === 5 ? 0.02 * ss(0.3, 4, v) : 0) : 0, 0.08);
    const sq = s.curve > 1 / 100 && v > 0.8 ? clamp((s.curve - 0.008) * 28, 0.15, 1) * Math.min(1, 0.25 + v * 0.13) * (s.wet ? 0.45 : 1) : 0; to(n.sq.gain, sq * 0.075, 0.18); to(n.sqo.o.frequency, 2280 + v * 24, 0.2);
    to(n.wet.g.gain, s.wet ? (s.walk ? 0.020 : 0.011) : 0, 0.8); to(n.wetRail.g.gain, s.wet ? 0.020 * ss(0.5, 12, v) : 0, 0.15); if (s.wet && Math.random() < (s.walk ? 0.16 : 0.06)) n.drop.triggerAttackRelease(1100 + Math.random() * 1700, 0.05, T.now() + Math.random() * 0.04, 0.2 + Math.random() * 0.6);
    if (n.r_idle) { const r = clamp(v / 11.1, 0, 1), hi = clamp((v - 11.1) / 8.4, 0, 1); to(n.r_idle.g.gain, (0.9 - 0.3 * r) * 1.35, 0.12); to(n.r_roll.g.gain, (0.8 * Math.pow(r, 1.35) + 0.22 * hi) * 1.15, 0.12); to(n.r_roll.q.playbackRate, 0.72 + 0.28 * r + 0.24 * hi, 0.15); }
    A.dbg = { load, reg, fc: P.fc, gear: P.gear, sq, motor: n.motor.gain.value, state: T.getContext().state };
  };
  let jn = 0, jt = 0;
  function joint(i, v, hollow) { const t = Math.max(T.now(), jt + 0.012), k = clamp(0.25 + v / 19.5 * 0.75, 0, 1) * (i % 2 ? 0.8 : 1); jt = t; A.joints = (A.joints || 0) + 1; N.joint[jn ^= 1].triggerAttackRelease(0.03, t, k); if (!(i % 2)) N.thump.triggerAttackRelease(hollow ? 52 : 64, 0.04, t, k); }
})();
