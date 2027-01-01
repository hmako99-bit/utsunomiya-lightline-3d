(async () => {
  const T = THREE, BOOT = window.LRT_BOOT || { step: async () => {}, models: {}, finish() {} };
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));

  const REAL = window.LRT_ROUTE;
  // 国土交通省 Project PLATEAU（宇都宮市 2023年度）の実測の建物。scripts/import_plateau.py が作る。?noplateau で以前の街並み
  const PLT = /[?&]noplateau\b/.test(location.search) ? null : window.LRT_PLATEAU || null;
  if (PLT) { REAL.B.forEach((a, i) => { a.H = PLT.hB[i] / 10; }); REAL.E.B.forEach((a, i) => { a.H = PLT.hE[i] / 10; }); }
  // =========================================================================
  // 1. 路線データ：直線＋円弧で組んだ線形（1 unit = 1 m、東=+X、南=+Z）
  //    宇都宮駅東口は南向きに発車 → 半径25mで左へ90度 → 鬼怒通りを東へ
  // =========================================================================
  const WAYPOINTS = [ // [x, z, その角の曲線半径 m]
    [0, 0], [0, 103, 25], [1150, 103, 900], [2830, 240, 260], [3560, 600, 320], [4450, 720, 700],
    [6050, 1130, 500], [7100, 1290, 400], [7760, 1290, 60], [7600, 90, 300], [7640, -640, 70],
    [9300, -900, 700], [10020, -1010, 70], [9860, -2500, 260], [10040, -3700]
  ];
  const TARGET_LEN = REAL.S0 + (REAL.H.length - 1) * 10; // 終点の先の道まで含む長さ
  const TRACK_END = 14526; // 線路はここまで。その先は道路だけが続く
  const RP = []; // 1mごとの {x, z, h(連続方位)}
  {
    const push = (x, z) => RP.push({ x, z, h: 0 });
    let carry = 0, cx = WAYPOINTS[0][0], cz = WAYPOINTS[0][1];
    push(cx, cz);
    const walkLine = (x1, z1) => {
      const L = Math.hypot(x1 - cx, z1 - cz), dx = (x1 - cx) / L, dz = (z1 - cz) / L;
      let d = 1 - carry;
      for (; d <= L; d += 1) push(cx + dx * d, cz + dz * d);
      carry = L - (d - 1); cx = x1; cz = z1;
    };
    for (let i = 1; i < WAYPOINTS.length; i++) {
      const [px, pz, R] = WAYPOINTS[i];
      if (!R) { walkLine(px, pz); break; }
      const [ax, az] = WAYPOINTS[i - 1], [bx, bz] = WAYPOINTS[i + 1];
      const l1 = Math.hypot(px - ax, pz - az), l2 = Math.hypot(bx - px, bz - pz);
      const u1 = [(px - ax) / l1, (pz - az) / l1], u2 = [(bx - px) / l2, (bz - pz) / l2];
      const cr = u1[0] * u2[1] - u1[1] * u2[0], ang = Math.atan2(cr, u1[0] * u2[0] + u1[1] * u2[1]);
      const tl = R * Math.tan(Math.abs(ang) / 2), sg = Math.sign(ang);
      walkLine(px - u1[0] * tl, pz - u1[1] * tl);
      const ox = cx - u1[1] * R * sg, oz = cz + u1[0] * R * sg;
      const a0 = Math.atan2(cz - oz, cx - ox), arcL = R * Math.abs(ang);
      let d = 1 - carry;
      for (; d <= arcL; d += 1) push(ox + Math.cos(a0 + sg * d / R) * R, oz + Math.sin(a0 + sg * d / R) * R);
      carry = arcL - (d - 1);
      cx = ox + Math.cos(a0 + ang) * R; cz = oz + Math.sin(a0 + ang) * R;
    }
    // 終端は直線のまま公式営業キロ（14.5km）に合わせる
    const n = RP.length, ex = RP[n - 1].x - RP[n - 2].x, ez = RP[n - 1].z - RP[n - 2].z;
    while (RP.length < TARGET_LEN + 1) { const l = RP[RP.length - 1]; push(l.x + ex, l.z + ez); }
    RP.length = TARGET_LEN + 1;
    let prev = null;
    for (let i = 0; i < RP.length; i++) {
      const a = RP[Math.max(0, i - 1)], b = RP[Math.min(RP.length - 1, i + 1)];
      let h = Math.atan2(-(b.z - a.z), b.x - a.x);
      if (prev !== null) { while (h - prev > Math.PI) h -= 2 * Math.PI; while (h - prev < -Math.PI) h += 2 * Math.PI; }
      RP[i].h = prev = h;
    }
  }
  const ROUTE_LEN = TARGET_LEN;
  { // 陽東キャンパス〜鬼怒川の先は実際の線形（10mごとの方位）に置き換える
    const a = REAL.S0, z = a + (REAL.H.length - 1) * 10, sm = x => x * x * (3 - 2 * x), at = i => { const q = clamp((i - a) / 10, 0, REAL.H.length - 1.001), k = Math.floor(q); return REAL.H[k] + (REAL.H[k + 1] - REAL.H[k]) * (q - k); };
    const h0 = RP.map(p => p.h), w = i => sm(clamp((i - a + 50) / 50, 0, 1));
    for (let i = a - 50; i <= z; i++) RP[i].h = h0[i] + (at(i) - h0[i]) * w(i);
    for (let i = a - 50; i < RP.length - 1; i++) { const h = (RP[i].h + RP[i + 1].h) / 2; RP[i + 1].x = RP[i].x + Math.cos(h); RP[i + 1].z = RP[i].z - Math.sin(h); }
  }

  // 西側（宇都宮駅東口 → 大谷資料館）：s が負の側。west-data.js の u は東口から西への距離で、s = -u
  const WD = /[?&]nowest\b/.test(location.search) ? null : window.LRT_WESTDATA || null, WEST = WD ? WD.len - 1 : 0, WEND = WD ? -9714 : 0; // WEND=西の線路の終わり
  const wAt = (A, u) => { const q = clamp(u / 5, 0, A.length - 1.001), k = Math.floor(q); return A[k] + (A[k + 1] - A[k]) * (q - k); };
  const RA = WD ? (() => { const o = [], hd = u => wAt(WD.H, u) / 1e4; let x = 0, z = 0; for (let u = 1; u <= WEST; u++) { const a = (hd(u - 1) + hd(u)) / 2; x -= Math.cos(a); z += Math.sin(a); o.push({ x, z, h: hd(u) }); } return o.reverse().concat(RP); })() : RP;
  const SMIN = WD ? WEND + 16 : 16; // 編成の中心が動ける範囲の西の端

  const REAL_STATIONS = [
    ['01', '宇都宮駅東口', 0.0], ['02', '東宿郷', 0.4], ['03', '駅東公園前', 0.8], ['04', '峰', 1.5],
    ['05', '陽東3丁目', 2.1], ['06', '宇都宮大学陽東キャンパス', 2.8], ['07', '平石', 3.7], ['08', '平石中央小学校前', 4.2],
    ['09', '飛山城跡', 6.1], ['10', '清陵高校前', 7.4], ['11', '清原地区市民センター前', 8.2], ['12', 'グリーンスタジアム前', 9.0],
    ['13', 'ゆいの杜西', 10.7], ['14', 'ゆいの杜中央', 11.2], ['15', 'ゆいの杜東', 11.7], ['16', '芳賀台', 12.4],
    ['17', '芳賀町工業団地管理センター前', 12.9], ['18', 'かしの森公園前', 13.8], ['19', '芳賀・高根沢工業団地', 14.5]
  ];
  // 停留場の位置[下り, 上り]。02〜06は千鳥配置：営業キロの位置（06は陽東さくら通り）の交差点をはさみ、どちら向きも交差点を渡ってすぐ自分のホームに着く
  // 09以降は地図データの停止位置（ゆいの杜の3つと芳賀台も同じ千鳥配置）
  const XSTOP = { '02': 430, '03': 830, '04': 1530, '05': 2130, '06': 2772 }, FAR = 36; // FAR=交差点の中心からホーム中央まで
  const STOP_AT = { '09': [6087, 6087], 10: [7364, 7364], 11: [8176, 8176], 12: [8898, 9154], 13: [10702, 10604], 14: [11216, 11130], 15: [11736, 11646], 16: [12452, 12348], 17: [12846, 12846], 18: [13794, 13794], 19: [14506, 14506] };
  const RUN = { dir: 1 };
  const EAST_ST = REAL_STATIONS.map(([code, name, km]) => ({ code, name, km, sd: XSTOP[code] ? [XSTOP[code] + FAR, XSTOP[code] - FAR] : STOP_AT[code] || [30 + km * 1000, 30 + km * 1000], get s() { return this.sd[RUN.dir > 0 ? 0 : 1]; } }));
  // 西側の停留場。03〜14 は交差点を渡ってすぐ自分のホームに着く千鳥配置
  const WEST_ST = [['18', '大谷資料館', 'Oya History Museum'], ['17', '大谷観音', 'Oya Kannon'], ['16', '城山・大谷橋', 'Shiroyama / Oya Bridge'], ['15', '大谷スマートIC前', 'Oya Smart IC'], ['14', '駒生・環状線', 'Komanyu / Ring Road'], ['13', '教育会館前', 'Kyoiku Kaikan'], ['12', '護国神社前', 'Gokoku Shrine'], ['11', '美術館前', 'Museum of Fine Arts'], ['10', '桜通り十文字', 'Sakura-dori Jumonji'], ['09', '新川', 'Shinkawa'], ['08', '裁判所前', 'Courthouse'], ['07', '東武宇都宮駅前', 'Tobu Utsunomiya Station'], ['06', '県庁前', 'Prefectural Office'], ['05', '馬場町', 'Bamba-cho'], ['04', '宮島町十文字', 'Miyajima-cho Jumonji'], ['03', '上河原', 'Kamigawara'], ['02', 'JR宇都宮駅西口', 'JR Utsunomiya Station West']]
    .filter(() => WD).map(([code, name, en]) => { const x = WD.x[code], u = x ?? WD.st[code]; return { code, name, en, west: true, km: Math.round((u + 30) / 10) / 100, sd: x ? [FAR - x, -x - FAR] : [-u, -u], get s() { return this.sd[RUN.dir > 0 ? 0 : 1]; } }; });
  const STATIONS = [...WEST_ST, ...EAST_ST], E0 = WEST_ST.length; // E0=宇都宮駅東口の番号
  const isIsle = s => s < -9640; // 終点の大谷資料館だけは、2本の線路にはさまれた島式ホーム
  const isleOff = s => { const q = clamp((-s - 9604) / 40, 0, 1); return WD ? 2.45 * q * q * (3 - 2 * q) : 0; }; // そこへ向けて線路の間隔が広がる

  // 高さ：峰立体(国道4号)、平出高架橋、鬼怒川橋梁、国道408号の高架、野高谷の高架、芳賀の坂
  const smooth = x => x * x * (3 - 2 * x);
  const grade = x => { const m = 1 / 0.85; return x < 0.15 ? m * x * x / 0.3 : x > 0.85 ? 1 - m * (1 - x) * (1 - x) / 0.3 : m * (x - 0.075); }; // 一定勾配＋縦曲線
  const hump = (s, a, b, c, d, h, lin) => { const f = lin ? grade : smooth; return s <= a || s >= d ? 0 : s < b ? h * f((s - a) / (b - a)) : s > c ? h * f((d - s) / (d - c)) : h; };
  const VIADUCTS = [
    [930, 1120, 1240, 1430, 6.5], [3150, 3338, 3424, 3602, 6.4, 1], [4540, 4850, 5560, 5920, 11, 1],
    [6430, 6605, 6790, 6970, 6.8, 1], [9870, 10060, 10440, 10578, 6.2, 1]
  ];
  // 峰立体：LRTと片側1車線の車道だけが陸橋を渡り、側道と歩道は地上のまま
  const OVER = { a: 930, b: 1430, c: 1180 };
  const inOver = s => s > OVER.a && s < OVER.b;
  const DECK_W = 7.45;
  const HILL = [13185, 13400, 13470, 13690, -10, 1], DALE = [6120, 6190, 6290, 6350, -6]; // 芳賀の谷（標高データより）と飛山の小さな谷
  const terrainY = s => s < 0 ? wAt(WD.G, -s) / 1000 * clamp((-s - 640) / 40, 0, 1) : hump(s, ...HILL) + hump(s, ...DALE);
  const deckY = s => s < 0 ? wAt(WD.Y, -s) / 1000 - terrainY(s) : VIADUCTS.reduce((m, v) => Math.max(m, hump(s, ...v)), 0) - hump(s, ...DALE);
  const railY = s => terrainY(s) + deckY(s);
  const VIA = [-839, -14]; // 駅をまたぐ高架
  const surfY = (s, lat) => s < 0 ? (Math.abs(lat) < (s > VIA[0] ? 7 : 5.96) ? railY(s) : terrainY(s)) : Math.abs(lat) > DECK_W && inOver(s) ? terrainY(s) : railY(s);

  function sampleRoute(sRaw, lat = 0) {
    const s = clamp(sRaw, -WEST, ROUTE_LEN), i = Math.min(ROUTE_LEN - 1, Math.floor(s)), f = s - i;
    const a = RA[i + WEST], b = RA[i + WEST + 1], heading = a.h + (b.h - a.h) * f;
    const nx = Math.sin(heading), nz = Math.cos(heading); // 進行方向の右側
    const ov = sRaw - s; // 終端より先は直線で延長
    return {
      x: a.x + (b.x - a.x) * f + nx * lat + Math.cos(heading) * ov,
      z: a.z + (b.z - a.z) * f + nz * lat - Math.sin(heading) * ov,
      y: surfY(s, lat), heading, nx, nz
    };
  }

  // 日本は左側通行：下り(芳賀方面)が左の線路
  const LANE_LRT_MAIN = -1.75, LANE_LRT_OPP = 1.75;
  const LANES = [7.2, 10.3], SIDEWALK = 14.3;
  const TRAM_HALF = 14.75;

  // 区間の性格
  const isStreet = s => (s >= 119 && s < 3150) || s >= 10585 || (s < -840 && s >= -8450);
  // レール頭面の高さ（railY からの差）。併用軌道は路面とほぼ同じ、砂利の軌道では枕木の分だけ高い。境目は12mですり付ける。
  // レールの描画・車両・ホーム・乗り降りする人の高さは、すべて railY＋railUp で決める
  const gravel = s => s < 0 ? s < -8450 : s >= 119 && !isStreet(s);
  const railK = (() => { const n = WEST + ROUTE_LEN + 1, D = new Float32Array(n).fill(99); for (let i = 0; i < n; i++) if (!gravel(i - WEST)) D[i] = 0; for (let i = 1; i < n; i++) D[i] = Math.min(D[i], D[i - 1] + 1); for (let i = n - 2; i >= 0; i--) D[i] = Math.min(D[i], D[i + 1] + 1); return s => { const q = clamp(s + WEST, 0, n - 1.001), i = Math.floor(q); return Math.min(1, (D[i] + (D[i + 1] - D[i]) * (q - i)) / 12); }; })();
  const railUp = s => 0.034 + 0.17 * railK(s), bedUp = s => 0.015 + 0.045 * railK(s);
  const oneLane = s => s < -840 && s > -2560; // 上河原〜裁判所前は片側1車線
  const flushAt = s => s < 3150 && s > -5500; // 線路と車道の間に柵や植え込みを置かない、平らな併用軌道
  const isSide = s => s >= 7240 && s < 9890; // 清原：道路のわきを走る
  const zoneOf = s => s < 0 ? (s > -3300 ? 'downtown' : s > -5400 ? 'city' : 'suburb') : s < 119 ? 'terminus' : s < 900 ? 'downtown' : s < 3150 ? 'city' : s < 7180 ? 'rural' : s < 10585 ? 'industry' : s < 12050 ? 'suburb' : 'industry';
  const roadName = s => s < -14 ? (s > -235 ? 'JR宇都宮駅へ上る高架橋' : s > -325 ? 'JR宇都宮駅 2階コンコース' : s > -600 ? 'JR宇都宮駅西口 高架' : s > -760 ? '田川を渡る高架橋' : s > -1450 ? '大通り' : s > -1760 ? '馬場通り' : s > -2560 ? '大通り（国道119号）' : s > -5400 ? '大谷街道' : s > -6860 ? '大谷街道 70km/h区間' : s > -6940 ? '東北自動車道の下' : s > -8330 ? '大谷街道 70km/h区間' : s > -8450 ? '大谷橋（姿川）' : s > -9100 ? '大谷観音線（姿川沿い）' : s > -9330 ? '大谷観音・平和観音' : '大谷景観公園通り') : s < 119 ? '宇都宮駅東口' : inOver(s) ? '峰立体（国道4号の陸橋）' : s < 3150 ? '鬼怒通り' : s < 3602 ? '平出高架橋（鬼怒通りを越える）' : s > 3862 && s < 3930 ? '新4号国道の下' : s < 4540 ? '平石 専用軌道' : s < 5820 ? '鬼怒川橋梁' : s < 7240 ? (s > 6430 && s < 6970 ? '飛山城通りの上' : '飛山 専用軌道') : s < 9890 ? '清原工業団地' : s < 10585 ? '野高谷 高架橋' : s < 12050 ? 'ゆいの杜' : s < 13185 ? '芳賀・高根沢工業団地' : s < 13690 ? '芳賀の谷越えの坂' : s < TRACK_END ? '芳賀・高根沢工業団地' : '終点の先の道';

  // 曲線の速度制限。駅東口のR25=15km/hは宇都宮市の公表資料の値、ほかはゲーム上の設定値
  const LIMIT_ZONES = [];
  {
    let i = -WEST; const hh = i => RA[i + WEST].h;
    while (i < ROUTE_LEN - 1) {
      const k = Math.abs(hh(i + 1) - hh(i));
      if (k > 1 / 82) {
        let j = i; while (j < ROUTE_LEN - 1 && Math.abs(hh(j + 1) - hh(j)) > 1 / 95) j++;
        const R = (j - i) / Math.abs(hh(j) - hh(i)), left = hh(j) > hh(i);
        if (i >= 0) LIMIT_ZONES.push({ s0: i, s1: j, kmh: R < 30 ? 15 : R < 45 ? 20 : 25, R: Math.round(R / 5) * 5, left, hit: false });
        else if (R < 65) LIMIT_ZONES.push({ s0: i, s1: j, kmh: R < 45 ? 20 : 30, R: Math.round(R / 5) * 5, left, hit: false });
        i = j;
      }
      i++;
    }
  }

  // 区間の最高速度：鬼怒通りの併用軌道は40km/h、峰立体の陸橋・平出高架橋から先の専用軌道・鬼怒川橋梁・郊外は70km/h
  const TOP_KMH = 70, LINE_ZONES = [...WD ? [[-1e9, -8380, 40], [-8380, -5500, TOP_KMH], [-5500, 0, 40]] : [], [0, 930, 40], [930, 1430, TOP_KMH], [1430, 3150, 40], [3150, 1e9, TOP_KMH]];
  const lineAt = s => LINE_ZONES.find(z => s < z[1])[2];
  // 編成の先頭から最後部までのうち、いちばん低い区間の値
  const lineCap = s => Math.min(lineAt(s - TRAM_HALF), lineAt(s + TRAM_HALF));

  // =========================================================================
  // 2. 音（Tone.js）。中身は audio.js。ここは入口だけ
  // =========================================================================
  const AU = window.LRT_AUDIO; let soundEnabled = true;
  const ensureAudio = () => { if (soundEnabled) AU.unlock(); }, playFanfare = good => AU.jingle(good);

  // =========================================================================
  // 3. THREE.JS RENDERER, SCENE, CAMERA & SMOOTH ORBIT CONTROLS
  // =========================================================================
  await BOOT.step(0.02, '線路データを準備中');
  const viewport = document.getElementById('viewport');
  const renderer = new T.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = T.PCFSoftShadowMap;
  renderer.toneMapping = T.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.18;
  renderer.outputEncoding = T.sRGBEncoding;
  renderer.physicallyCorrectLights = true;
  viewport.appendChild(renderer.domElement);

  const scene = new T.Scene();
  const camera = new T.PerspectiveCamera(42, 1, 0.4, 1700); camera.layers.enable(1);

  class SmoothOrbitControls {
    constructor(cam, dom) {
      this.camera = cam; this.target = new T.Vector3();
      this._sph = new T.Spherical(); this._d = new T.Spherical();
      this._scale = 1; this._off = new T.Vector3();
      this._ptrs = new Map(); this._prev = 0; this._drag = false;
      this._lx = 0; this._ly = 0;
      dom.addEventListener('pointerdown', e => {
        ensureAudio(); dom.setPointerCapture(e.pointerId);
        this._ptrs.set(e.pointerId, { x: e.clientX, y: e.clientY });
        if (this._ptrs.size === 1) { this._drag = true; this._lx = e.clientX; this._ly = e.clientY; }
        else if (this._ptrs.size === 2) {
          this._drag = false; const p = [...this._ptrs.values()];
          this._prev = Math.hypot(p[0].x - p[1].x, p[0].y - p[1].y);
        }
      });
      dom.addEventListener('pointermove', e => {
        if (!this._ptrs.has(e.pointerId)) return;
        this._ptrs.set(e.pointerId, { x: e.clientX, y: e.clientY });
        if (this._ptrs.size === 1 && this._drag) {
          const dx = e.clientX - this._lx, dy = e.clientY - this._ly;
          this._lx = e.clientX; this._ly = e.clientY;
          const h = dom.clientHeight || window.innerHeight;
          this._d.theta -= (2 * Math.PI * dx) / h * 0.85;
          this._d.phi   -= (2 * Math.PI * dy) / h * 0.85;
        } else if (this._ptrs.size === 2) {
          const p = [...this._ptrs.values()];
          const dist = Math.hypot(p[0].x - p[1].x, p[0].y - p[1].y);
          if (this._prev > 0 && dist > 0) this._scale *= this._prev / dist;
          this._prev = dist;
        }
      });
      const end = e => {
        this._ptrs.delete(e.pointerId);
        if (this._ptrs.size < 2) this._prev = 0;
        if (this._ptrs.size === 1) {
          const p = [...this._ptrs.values()][0]; this._drag = true; this._lx = p.x; this._ly = p.y;
        } else this._drag = false;
      };
      dom.addEventListener('pointerup', end); dom.addEventListener('pointercancel', end);
      dom.addEventListener('wheel', e => {
        e.preventDefault();
        const f = Math.pow(0.95, Math.min(4, Math.abs(e.deltaY) / 40));
        this._scale *= e.deltaY > 0 ? 1 / f : f;
      }, { passive: false });
    }
    update() {
      this._off.copy(this.camera.position).sub(this.target);
      this._sph.setFromVector3(this._off);
      this._sph.theta += this._d.theta * 0.09; this._sph.phi += this._d.phi * 0.09;
      this._d.theta *= 0.91; this._d.phi *= 0.91;
      this._sph.phi = clamp(this._sph.phi, 0.08, Math.PI * 0.488);
      this._sph.radius = clamp(this._sph.radius * this._scale, 0.8, 110);
      this._scale = 1;
      this._off.setFromSpherical(this._sph);
      this.camera.position.copy(this.target).add(this._off);
      this.camera.lookAt(this.target);
    }
  }
  const controls = new SmoothOrbitControls(camera, renderer.domElement);

  // =========================================================================
  // =========================================================================
  // 4. 素材・テクスチャ・ジオメトリ結合
  // =========================================================================
  const col = hex => new T.Color(hex).convertSRGBToLinear();
  const std = (hex, metalness, roughness, extra = {}) =>
    new T.MeshStandardMaterial(Object.assign({ color: col(hex), metalness, roughness }, extra));
  function makeCanvas(w, h) { const c = document.createElement('canvas'); c.width = w; c.height = h; return [c, c.getContext('2d')]; }
  const maxAniso = Math.min(8, renderer.capabilities.getMaxAnisotropy());
  function toTex(c, repeat = true) {
    const t = new T.CanvasTexture(c); t.encoding = T.sRGBEncoding; t.anisotropy = maxAniso;
    if (repeat) t.wrapS = t.wrapT = T.RepeatWrapping;
    return t;
  }
  function rng(seed) { let a = (seed * 2654435761) >>> 0; return () => { a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
  const JP = '"Hiragino Sans","Hiragino Kaku Gothic ProN","Yu Gothic UI","Noto Sans JP","Noto Sans CJK JP","IPAGothic",sans-serif';

  // 色むら＋粒のある路面テクスチャ
  function grain(base, amp, n, size, extra) {
    const [c, x] = makeCanvas(256, 256), r = rng(n + size * 7);
    x.fillStyle = base; x.fillRect(0, 0, 256, 256);
    for (let i = 0; i < 26; i++) { // 継ぎ目が出ないよう端で折り返す
      const px = r() * 256, py = r() * 256, q = 24 + r() * 50, a = amp * 0.16;
      for (const ox of [-256, 0, 256]) for (const oy of [-256, 0, 256]) {
        const g = x.createRadialGradient(px + ox, py + oy, 0, px + ox, py + oy, q);
        const w = i % 2 ? '255,255,255' : '0,0,0';
        g.addColorStop(0, `rgba(${w},${a})`); g.addColorStop(1, `rgba(${w},0)`);
        x.fillStyle = g; x.fillRect(px + ox - q, py + oy - q, q * 2, q * 2);
      }
    }
    for (let i = 0; i < n; i++) {
      x.fillStyle = r() < 0.5 ? `rgba(255,255,255,${r() * amp})` : `rgba(0,0,0,${r() * amp})`;
      x.fillRect(r() * 256, r() * 256, size * (0.5 + r()), size * (0.5 + r()));
    }
    if (extra) extra(x, r);
    return toTex(c);
  }
  const texAsphalt = grain('#5b5d60', 0.16, 5200, 1.6);
  const texBed = grain('#9a978f', 0.10, 2600, 2, x => { // 樹脂固定軌道のコンクリート
    x.fillStyle = 'rgba(0,0,0,.22)'; x.fillRect(0, 0, 256, 2); x.fillRect(0, 128, 256, 1.5);
  });
  // 砕石：小石を1つずつ影つきで敷きつめる。w=地色, n=数
  const stones = (N, base, n, q0, q1, hue, extra) => {
    const [c, x] = makeCanvas(N, N), r = rng(n); x.fillStyle = base; x.fillRect(0, 0, N, N);
    for (let i = 0; i < n; i++) {
      const px = r() * N, py = r() * N, q = q0 + r() * r() * (q1 - q0), l = 34 + r() * 34, a = r() * 3.14, e = 0.6 + r() * 0.35;
      for (const ox of px < q1 ? [0, N] : px > N - q1 ? [0, -N] : [0]) for (const oy of py < q1 ? [0, N] : py > N - q1 ? [0, -N] : [0]) {
        x.fillStyle = 'rgba(20,18,15,.42)'; x.beginPath(); x.ellipse(px + ox + q * 0.22, py + oy + q * 0.30, q, q * e, a, 0, 7); x.fill();
        x.fillStyle = `hsl(${hue + r() * 14},${5 + r() * 9}%,${l}%)`; x.beginPath(); x.ellipse(px + ox, py + oy, q, q * e, a, 0, 7); x.fill();
      }
    }
    if (extra) extra(x, r, N); return toTex(c);
  };
  const texBallast = stones(1024, '#5b554c', 15000, 4.5, 10, 28, (x, r, N) => {
    for (let y = 0; y < 8; y++) for (const px of [66, 576]) { // 上下線のコンクリート枕木（両端は砕石に埋まる）
      const Y = y * 128 + 36; x.fillStyle = 'rgba(15,12,10,.45)'; x.fillRect(px - 2, Y + 4, 386, 54); const g = x.createLinearGradient(0, Y, 0, Y + 48); g.addColorStop(0, '#a5a199'); g.addColorStop(0.5, '#b4b0a7'); g.addColorStop(1, '#8b877e'); x.fillStyle = g; x.fillRect(px, Y, 382, 48);
      for (const q of [0.29, 0.71]) { x.fillStyle = '#5a4b3e'; x.fillRect(px + 382 * q - 22, Y + 6, 44, 36); }
      for (let i = 0; i < 40; i++) { const e = i % 2 ? px - 6 + r() * 22 : px + 366 + r() * 22, q = 5 + r() * 6; x.fillStyle = `hsl(${28 + r() * 12},8%,${36 + r() * 28}%)`; x.beginPath(); x.ellipse(e, Y - 4 + r() * 56, q, q * 0.75, r() * 3, 0, 7); x.fill(); }
      for (let i = 0; i < 26; i++) { const q = 4 + r() * 5; x.fillStyle = `hsl(${28 + r() * 12},8%,${36 + r() * 28}%)`; x.beginPath(); x.ellipse(px + r() * 382, Y + (r() < 0.5 ? 0 : 48), q, q * 0.7, r() * 3, 0, 7); x.fill(); }
    }
  });
  const texGravel = stones(512, '#a9a498', 5200, 2.2, 9, 36);
  const texPave = grain('#b3aba0', 0.07, 1500, 3, (x, r) => {
    for (let y = 0; y < 8; y++) for (let i = 0; i < 4; i++) {
      x.fillStyle = `rgba(${r() < 0.5 ? '255,240,220' : '60,45,35'},${r() * 0.12})`;
      x.fillRect(i * 64 + (y % 2) * 32, y * 32, 64, 32);
    }
    x.fillStyle = 'rgba(50,42,36,.34)';
    for (let y = 0; y < 8; y++) { x.fillRect(0, y * 32, 256, 1.6); for (let i = 0; i < 4; i++) x.fillRect((i * 64 + (y % 2) * 32), y * 32, 1.6, 32); }
  });
  const texGrass = grain('#6e7353', 0.20, 9000, 2.4);
  const texSoil = grain('#c4c3bd', 0.10, 3000, 2);
  const texField = grain('#ffffff', 0.16, 1800, 2.5, x => { x.fillStyle = 'rgba(40,50,10,.30)'; for (let i = 0; i < 256; i += 16) x.fillRect(i, 0, 6, 256); });
  const texWater = grain('#41626c', 0.10, 0, 2, (x, r) => { for (let i = 0; i < 700; i++) { x.fillStyle = `rgba(${r() < 0.5 ? '255,255,255' : '10,40,50'},${r() * 0.10})`; x.fillRect(r() * 256, r() * 256, 10 + r() * 30, 1 + r()); } });

  // 建物の外壁：色テクスチャ＋夜の窓明かり。1枚 = 4スパン×4階（約13m角）
  function facade(draw) {
    const S = draw.S || 512, SH = draw.H || S, [c, x] = makeCanvas(S, SH), [e, g] = makeCanvas(draw.H ? 4 : S, draw.H ? 4 : S), r = rng(draw.length * 31 + facade.n++), [hc, hx] = makeCanvas(S, SH); // hc: R=凹凸 G=粗さ
    hx.fillStyle = 'rgb(255,215,0)'; hx.fillRect(0, 0, S, S);
    g.fillStyle = '#000'; g.fillRect(0, 0, S, S);
    const win = (px, py, w, h, o = {}) => {
      const gr = x.createLinearGradient(0, py, 0, py + h);
      gr.addColorStop(0, o.a || '#8fb0c4'); gr.addColorStop(0.45, o.b || '#4a6272'); gr.addColorStop(1, o.c || '#2c3a45');
      x.fillStyle = gr; x.fillRect(px, py, w, h);
      if (r() < 0.55) { x.fillStyle = `rgba(238,232,218,${0.25 + r() * 0.4})`; const cw = w * (0.2 + r() * 0.35); x.fillRect(px, py, cw, h); }
      x.fillStyle = 'rgba(255,255,255,.18)'; x.beginPath(); x.moveTo(px + w * 0.5, py); x.lineTo(px + w * 0.8, py); x.lineTo(px + w * 0.45, py + h); x.lineTo(px + w * 0.15, py + h); x.fill();
      x.strokeStyle = o.f || '#c9ced2'; x.lineWidth = 3; x.strokeRect(px, py, w, h);
      if (o.m !== 0) { x.fillStyle = o.f || '#c9ced2'; x.fillRect(px + w / 2 - 1.5, py, 3, h); }
      hx.fillStyle = 'rgb(190,200,0)'; hx.fillRect(px - 2, py - 2, w + 4, h + 4); hx.fillStyle = 'rgb(20,20,0)'; hx.fillRect(px + 3, py + 3, w - 6, h - 6); if (o.m !== 0) { hx.fillStyle = 'rgb(170,170,0)'; hx.fillRect(px + w / 2 - 2, py, 4, h); }
      if (r() < (o.lit ?? 0.5)) { g.fillStyle = ['#ffd99a', '#ffe9c4', '#fff4dd', '#f7c777'][r() * 4 | 0]; g.globalAlpha = 0.5 + r() * 0.5; g.fillRect(px + 2, py + 2, w - 4, h - 4); g.globalAlpha = 1; }
    };
    draw(x, win, r, S, g, hx);
    const map = toTex(c), em = toTex(e), rg = toTex(hc); rg.encoding = T.LinearEncoding;
    if (!draw.H) { // 凹凸の絵から法線を作り、窓枠・目地の角をはっきり出す
      const a = hx.getImageData(0, 0, S, S).data, [nc, nx] = makeCanvas(S, S), im = nx.createImageData(S, S), o = im.data, H = (i, j) => a[(((j + S) % S) * S + (i + S) % S) * 4];
      for (let j = 0; j < S; j++) for (let i = 0; i < S; i++) { const dx = (H(i + 1, j) - H(i - 1, j)) / 255 * 1.5, dy = (H(i, j + 1) - H(i, j - 1)) / 255 * 1.5, l = 1 / Math.hypot(dx, dy, 1), k = (j * S + i) * 4; o[k] = (0.5 - dx * l * 0.5) * 255; o[k + 1] = (0.5 + dy * l * 0.5) * 255; o[k + 2] = (0.5 + l * 0.5) * 255; o[k + 3] = 255; }
      nx.putImageData(im, 0, 0); const nt = toTex(nc); nt.encoding = T.LinearEncoding;
      return new T.MeshStandardMaterial({ map, emissiveMap: em, emissive: 0xffffff, emissiveIntensity: 0, vertexColors: true, roughness: 1, metalness: 0.02, roughnessMap: rg, normalMap: nt });
    }
    return new T.MeshStandardMaterial({ map, emissiveMap: em, emissive: 0xffffff, emissiveIntensity: 0, vertexColors: true, roughness: 1, metalness: 0.02, roughnessMap: rg, bumpMap: rg, bumpScale: 0.09 });
  }
  facade.n = 1;
  const wall = (x, S, a) => { x.fillStyle = '#f4f1ea'; x.fillRect(0, 0, S, S); for (let i = 0; i < 24; i++) { x.fillStyle = `rgba(90,80,70,${a * (i % 5) / 5})`; x.fillRect((i * 83) % S, 0, 5, S); } };
  const FAC = {
    // マンション：手すり壁とベランダの奥の掃き出し窓
    apart: facade((x, win, r, S) => {
      wall(x, S, 0.03);
      for (let f = 0; f < 4; f++) for (let b = 0; b < 4; b++) {
        const X = b * 128, Y = f * 128;
        x.fillStyle = '#7e7a74'; x.fillRect(X + 6, Y + 14, 116, 74);
        win(X + 14, Y + 20, 46, 68, { lit: 0.5 }); win(X + 68, Y + 20, 46, 68, { lit: 0.45 });
        x.fillStyle = 'rgba(0,0,0,.34)'; x.fillRect(X + 6, Y + 14, 116, 14);
        x.fillStyle = '#ece8df'; x.fillRect(X, Y + 84, 128, 38);
        x.fillStyle = 'rgba(0,0,0,.18)'; x.fillRect(X, Y + 119, 128, 5);
        x.fillStyle = '#d5cfc3'; x.fillRect(X, Y, 6, 128);
        if (r() < 0.3) { x.fillStyle = ['#dfe7ee', '#e9c9b8', '#b8cbd9'][r() * 3 | 0]; x.fillRect(X + 24 + r() * 40, Y + 56, 30, 30); }
      }
    }),
    // ビジネスホテル：縦長の小窓
    hotel: facade((x, win, r, S) => {
      wall(x, S, 0.05);
      for (let f = 0; f < 4; f++) { for (let b = 0; b < 6; b++) win(b * 85.33 + 22, f * 128 + 30, 42, 66, { m: 0, lit: 0.6, f: '#77797c' }); x.fillStyle = 'rgba(0,0,0,.14)'; x.fillRect(0, f * 128, S, 3); }
      for (let b = 0; b < 6; b++) { x.fillStyle = 'rgba(70,58,48,.20)'; x.fillRect(b * 85.33 - 5, 0, 12, S); }
    }),
    // オフィス：横連窓
    office: facade((x, win, r, S) => {
      wall(x, S, 0.04);
      for (let f = 0; f < 4; f++) { for (let b = 0; b < 8; b++) win(b * 64 + 1, f * 128 + 36, 62, 60, { m: 0, lit: 0.42, f: '#8a9197' }); x.fillStyle = 'rgba(0,0,0,.20)'; x.fillRect(0, f * 128 + 98, S, 4); }
    }),
    // ガラスカーテンウォール
    glass: facade((x, win, r, S) => {
      x.fillStyle = '#5b6a72'; x.fillRect(0, 0, S, S);
      for (let f = 0; f < 4; f++) for (let b = 0; b < 8; b++) {
        const q = r(); win(b * 64, f * 128 + 24, 64, 104, { m: 0, lit: 0.5, a: q < 0.5 ? '#b4c6cd' : '#9fb4bd', b: '#75898f', c: '#4c5d63', f: '#dbe3e7' });
        x.fillStyle = '#66757a'; x.fillRect(b * 64, f * 128, 64, 24);
      }
      x.fillStyle = '#dbe3e7'; for (let f = 0; f < 4; f++) x.fillRect(0, f * 128 + 22, S, 4);
    }),
    // 住宅・小規模店舗
    house: facade((x, win, r, S) => {
      x.fillStyle = '#f2ede2'; x.fillRect(0, 0, S, S);
      x.fillStyle = 'rgba(80,66,50,.13)'; for (let y = 0; y < S; y += 16) x.fillRect(0, y, S, 2);
      for (let f = 0; f < 4; f++) for (let b = 0; b < 3; b++) { const w = b % 2 ? 52 : 80; win(b * 170 + 46, f * 128 + 34, w, 56, { lit: 0.5, f: '#6b6157' }); }
    }),
    // 工場：波板と高窓
    factory: facade((x, win, r, S) => {
      x.fillStyle = '#e8eaea'; x.fillRect(0, 0, S, S);
      for (let i = 0; i < S; i += 16) { x.fillStyle = 'rgba(0,0,0,.10)'; x.fillRect(i, 0, 4, S); x.fillStyle = 'rgba(255,255,255,.5)'; x.fillRect(i + 8, 0, 3, S); }
      for (let b = 0; b < 4; b++) win(b * 128 + 14, 70, 100, 42, { lit: 0.6, f: '#8b9195' });
      x.fillStyle = 'rgba(0,0,0,.16)'; x.fillRect(0, 254, S, 4);
    }),
    // ライトキューブ／駅前の木質ルーバー
    louver: facade((x, win, r, S) => {
      x.fillStyle = '#3d3a37'; x.fillRect(0, 0, S, S);
      for (let f = 0; f < 4; f++) win(0, f * 128 + 26, S, 92, { m: 0, lit: 0.95, a: '#93b2c1', b: '#5e7d8d', c: '#41545f', f: '#565b5e' });
      for (let i = 0; i < 32; i++) { x.fillStyle = ['#b98a5a', '#a97a4c', '#c79a69', '#9d7148'][r() * 4 | 0]; if (i % 4 !== 3) x.fillRect(i * 16, 0, 8, S); }
      g4(x, S);
    })
  };
  // タイル張りのマンション：柱型と縦の窓列、小さなバルコニー
  FAC.brick = facade((x, win, r, S) => {
    x.fillStyle = '#d8c4ae'; x.fillRect(0, 0, S, S); for (let y = 0; y < S; y += 8) for (let q = 0; q < S; q += 24) { x.fillStyle = `rgba(${r() < 0.5 ? '96,62,44' : '255,244,226'},${r() * 0.16})`; x.fillRect(q + (y % 16 ? 12 : 0), y, 23, 7); }
    for (let f = 0; f < 4; f++) for (let b = 0; b < 4; b++) { const X = b * 128, Y = f * 128; if (b % 2) { win(X + 22, Y + 30, 84, 58, { lit: 0.5, f: '#4a4642' }); x.fillStyle = '#4c4a48'; x.fillRect(X + 16, Y + 88, 96, 5); for (let i = 0; i < 12; i++) x.fillRect(X + 18 + i * 8, Y + 66, 2, 24); } else win(X + 38, Y + 26, 52, 74, { m: 0, lit: 0.5, f: '#4a4642' }); }
    x.fillStyle = 'rgba(70,46,34,.30)'; for (let b = 0; b < 4; b++) x.fillRect(b * 128 - 4, 0, 9, S);
  });
  // 横長の連続窓と白い帯
  FAC.ribbon = facade((x, win, r, S) => {
    x.fillStyle = '#f3f3f0'; x.fillRect(0, 0, S, S); for (let f = 0; f < 4; f++) { for (let b = 0; b < 4; b++) win(b * 128, f * 128 + 42, 128, 54, { lit: 0.45, a: '#86a7b8', b: '#3f5663', c: '#26343e', f: '#5a6268' }); x.fillStyle = '#d2d5d4'; x.fillRect(0, f * 128 + 96, S, 6); x.fillStyle = 'rgba(0,0,0,.2)'; x.fillRect(0, f * 128 + 38, S, 4); }
  });
  // 大判パネルの外壁：目地と控えめな窓
  FAC.panel = facade((x, win, r, S) => {
    x.fillStyle = '#eceeed'; x.fillRect(0, 0, S, S); for (let f = 0; f < 4; f++) for (let b = 0; b < 4; b++) { x.fillStyle = `rgba(60,72,80,${r() * 0.07})`; x.fillRect(b * 128, f * 128, 128, 128); if ((b + f * 3) % 4 === 1) win(b * 128 + 20, f * 128 + 40, 88, 44, { lit: 0.5, f: '#7d868b' }); }
    x.fillStyle = 'rgba(40,48,54,.34)'; for (let i = 0; i < 4; i++) { x.fillRect(i * 128, 0, 3, S); x.fillRect(0, i * 128, S, 3); }
  });
  // 波板
  const corrDraw = (x, win, r, S) => { x.fillStyle = '#eef0f0'; x.fillRect(0, 0, S, S); for (let i = 0; i < S; i += 16) { x.fillStyle = 'rgba(0,0,0,.17)'; x.fillRect(i, 0, 5, S); x.fillStyle = 'rgba(255,255,255,.6)'; x.fillRect(i + 8, 0, 3, S); } };
  FAC.corr = facade((x, win, r, S) => { corrDraw(x, win, r, S); for (let b = 0; b < 4; b++) win(b * 128 + 30, 60, 68, 30, { lit: 0.4, f: '#8b9195' }); x.fillStyle = 'rgba(0,0,0,.2)'; x.fillRect(0, 380, S, 5); });
  FAC.corrBox = facade(corrDraw);
  // 1階の店先。ガラス面（枠・扉・のれん・貼り紙）と、奥の壁・手前の家具を別の絵にして、見る角度でずらし奥行きを出す
  // 段：0飲食 1喫茶 2医院 3事務所・塾 4薬局・物販 5美容室 6ホテル 7シャッター
  const SIGNCAT = [0, 0, 0, 1, 2, 3, 4, 3, 0, 7, 5, 0, 6, 2, 0, 0], storeInt = (() => {
    const S = 2048, B = 256, [c, x] = makeCanvas(S, S), r = rng(77);
    const WALLC = [['#8a6644', '#6b4c31'], ['#9a7f63', '#7a5f46'], ['#eef0ec', '#d5dad6'], ['#e6e3da', '#cbc7bc'], ['#eef1f2', '#d3d8da'], ['#e9e2da', '#cfc4b8'], ['#b59d7e', '#8d755a'], ['#777', '#555']];
    for (let v = 0; v < 8; v++) for (let b = 0; b < 4; b++) {
      const X = b * B, Y = v * B, P = (px, py, w, h, k) => { x.fillStyle = k; x.fillRect(X + px * B, Y + py * B, w * B, h * B); }, F = (px, py, w, h, k) => { x.fillStyle = k; x.fillRect(1024 + X + px * B, Y + py * B, w * B, h * B); };
      const g = x.createLinearGradient(0, Y, 0, Y + B); g.addColorStop(0, WALLC[v][0]); g.addColorStop(1, WALLC[v][1]); x.fillStyle = g; x.fillRect(X, Y, B, B);
      const man = (q, y0, h, k, front) => { const D = front ? F : P; D(q - 0.05, y0, 0.10, h * 0.55, k); D(q - 0.045, y0 + h * 0.5, 0.09, h * 0.5, '#23262b'); x.fillStyle = '#cfa07c'; x.beginPath(); x.arc((front ? 1024 : 0) + X + q * B, Y + (y0 - 0.038) * B, 0.030 * B, 0, 7); x.fill(); x.fillStyle = '#221c18'; x.beginPath(); x.arc((front ? 1024 : 0) + X + q * B, Y + (y0 - 0.047) * B, 0.032 * B, 3.0, 6.4); x.fill(); };
      if (v === 0) { P(0, 0.30, 1, 0.012, '#4a3322'); for (let i = 0; i < 9; i++) P(0.03 + i * 0.108, 0.33 + r() * 0.02, 0.05, 0.17, ['#f3ead2', '#efe2bd', '#f7f0de'][i % 3]); for (let i = 0; i < 9; i++) for (let q = 0; q < 4; q++) P(0.046 + i * 0.108, 0.35 + q * 0.032, 0.018, 0.02, '#6b2a20'); P(0, 0.60, 1, 0.04, '#c99c67'); P(0, 0.64, 1, 0.36, '#5b3f29'); man(0.3 + r() * 0.4, 0.42, 0.2, '#f1efe9'); for (let i = 0; i < 4; i++) { F(0.06 + i * 0.25, 0.70, 0.13, 0.025, '#7a2f22'); F(0.115 + i * 0.25, 0.725, 0.018, 0.25, '#2a211b'); } if (b % 2) man(0.37, 0.50, 0.42, '#3f5270', 1); if (b > 1) man(0.62, 0.52, 0.40, '#8a857a', 1); F(0.80, 0.14, 0.10, 0.13, '#d2402c'); F(0.80, 0.135, 0.10, 0.012, '#231a16'); F(0.80, 0.265, 0.10, 0.012, '#231a16'); }
      if (v === 1) { P(0.08, 0.24, 0.5, 0.22, '#26302b'); for (let q = 0; q < 5; q++) P(0.12, 0.28 + q * 0.034, 0.20 + r() * 0.2, 0.010, '#d8dccf'); P(0.64, 0.30, 0.32, 0.012, '#553c28'); P(0.64, 0.42, 0.32, 0.012, '#553c28'); for (let i = 0; i < 6; i++) { P(0.65 + i * 0.05, 0.265, 0.034, 0.035, ['#eee7da', '#b4603c', '#7d8f7c'][i % 3]); P(0.65 + i * 0.05, 0.375, 0.030, 0.045, ['#c9a877', '#eee7da', '#5c4030'][i % 3]); } P(0, 0.58, 1, 0.42, '#5d4330'); P(0, 0.565, 1, 0.022, '#d9c7a6'); P(0.1, 0.62, 0.55, 0.2, '#f6e8c6'); for (let i = 0; i < 9; i++) P(0.12 + i * 0.058, 0.70, 0.04, 0.03, ['#c98a4b', '#e6c48b', '#8b4f2c'][i % 3]); man(0.78, 0.40, 0.2, '#3a4a3f'); F(0.10, 0.66, 0.24, 0.022, '#c7a273'); F(0.21, 0.68, 0.02, 0.28, '#2b2622'); F(0.02, 0.62, 0.07, 0.34, '#3d2f25'); F(0.38, 0.62, 0.07, 0.34, '#3d2f25'); if (b % 2) man(0.42, 0.52, 0.36, '#a9583f', 1); F(0.72, 0.0, 0.006, 0.17, '#222'); F(0.69, 0.17, 0.066, 0.05, '#ffe9b8'); }
      if (v === 2) { P(0.0, 0.58, 0.7, 0.42, '#c8ab84'); P(0, 0.565, 0.7, 0.02, '#f3f3ef'); P(0.12, 0.26, 0.36, 0.13, '#5fa6a8'); P(0.15, 0.30, 0.22, 0.018, '#fff'); P(0.15, 0.335, 0.28, 0.012, '#e3f0f0'); man(0.30, 0.42, 0.2, '#e8eef2'); P(0.78, 0.30, 0.16, 0.62, '#b5bfc0'); for (let i = 0; i < 4; i++) { F(0.06 + i * 0.2, 0.72, 0.16, 0.05, '#4f8f93'); F(0.06 + i * 0.2, 0.60, 0.16, 0.11, '#5fa6a8'); F(0.075 + i * 0.2, 0.77, 0.012, 0.18, '#999'); F(0.195 + i * 0.2, 0.77, 0.012, 0.18, '#999'); } F(0.90, 0.80, 0.07, 0.15, '#e9e4da'); for (let i = 0; i < 12; i++) F(0.87 + r() * 0.1, 0.56 + r() * 0.2, 0.03, 0.05, '#4d7a45'); if (b % 2) man(0.34, 0.54, 0.3, '#8c6f86', 1); }
      if (v === 3) { for (let i = 0; i < 5; i++) for (let q = 0; q < 2; q++) { P(0.04 + i * 0.19, 0.22 + q * 0.17, 0.16, 0.14, '#fbfbf7'); P(0.05 + i * 0.19, 0.23 + q * 0.17, 0.14, 0.03, ['#2f5f9e', '#c8562f', '#3d8a5a'][(i + q) % 3]); for (let m = 0; m < 3; m++) P(0.055 + i * 0.19, 0.275 + q * 0.17 + m * 0.022, 0.08 + r() * 0.05, 0.007, '#8b8f94'); } P(0, 0.60, 1, 0.40, '#a9a59b'); P(0.05, 0.56, 0.9, 0.30, '#d8d2c4'); man(0.55, 0.44, 0.2, '#2c3a52'); for (let i = 0; i < 3; i++) { F(0.05 + i * 0.32, 0.66, 0.26, 0.022, '#e3ded2'); F(0.07 + i * 0.32, 0.68, 0.012, 0.27, '#8d9094'); F(0.28 + i * 0.32, 0.68, 0.012, 0.27, '#8d9094'); F(0.12 + i * 0.32, 0.55, 0.12, 0.09, '#1f2327'); F(0.13 + i * 0.32, 0.56, 0.10, 0.07, '#7fb0cf'); } }
      if (v === 4) { for (let k = 0; k < 5; k++) { P(0, 0.27 + k * 0.145, 1, 0.012, '#c4c8ca'); let q = 0.01; while (q < 0.96) { const w = 0.022 + r() * 0.034, n = 1 + (r() * 4 | 0), h = 0.05 + r() * 0.055, k0 = ['#f4f4f0', '#dfe6ea', '#c8574a', '#4e86b4', '#e2c15a', '#6da37e', '#b98fa8', '#efe7d6'][r() * 8 | 0]; for (let m = 0; m < n && q < 0.96; m++) { P(q, 0.27 + k * 0.145 - h, w * 0.9, h, k0); P(q + w * 0.15, 0.27 + k * 0.145 - h * 0.65, w * 0.6, h * 0.22, '#ffffffaa'); q += w; } q += 0.006; } } P(0, 0.13, 1, 0.05, '#3f9a63'); for (let i = 0; i < 2; i++) { const q = 0.06 + i * 0.5; F(q, 0.62, 0.36, 0.34, '#d9dcdd'); for (let k = 0; k < 2; k++) for (let m = 0; m < 6; m++) F(q + 0.012 + m * 0.058, 0.55 + k * 0.17, 0.045, 0.09, ['#e2c15a', '#f4f4f0', '#c8574a', '#79a9c9'][(m + i + k) % 4]); F(q + 0.05, 0.42, 0.24, 0.10, ['#f7d633', '#fff'][i]); F(q + 0.07, 0.45, 0.2, 0.03, '#c5261b'); } }
      if (v === 5) { for (let i = 0; i < 3; i++) { P(0.05 + i * 0.32, 0.24, 0.22, 0.38, '#8a7a68'); P(0.062 + i * 0.32, 0.252, 0.196, 0.356, '#b9c8cd'); P(0.05 + i * 0.32, 0.64, 0.22, 0.025, '#6b5a49'); F(0.09 + i * 0.32, 0.58, 0.14, 0.16, '#2c2a2b'); F(0.08 + i * 0.32, 0.74, 0.17, 0.05, '#3a3738'); F(0.15 + i * 0.32, 0.79, 0.025, 0.14, '#aeb2b4'); F(0.11 + i * 0.32, 0.92, 0.11, 0.02, '#aeb2b4'); } man(0.40, 0.42, 0.40, '#1f2023', 1); if (b % 2) man(0.78, 0.44, 0.40, '#d7d1c7', 1); }
      if (v === 6) { for (let i = 0; i < 9; i++) P(i * 0.115, 0.1, 0.055, 0.8, i % 2 ? '#a68c6c' : '#c2a986'); P(0.1, 0.58, 0.8, 0.34, '#3b3029'); P(0.08, 0.56, 0.84, 0.025, '#e9e1d2'); for (const q of [0.2, 0.8]) { P(q - 0.03, 0.43, 0.06, 0.07, '#ffe7b4'); P(q - 0.006, 0.50, 0.012, 0.06, '#8d7443'); } man(0.5, 0.42, 0.2, '#22252d'); F(0.04, 0.68, 0.34, 0.12, '#6f7f86'); F(0.04, 0.80, 0.34, 0.09, '#5b6a70'); F(0.62, 0.74, 0.22, 0.02, '#3a2c20'); F(0.72, 0.76, 0.02, 0.17, '#3a2c20'); F(0.90, 0.80, 0.08, 0.15, '#e9e4da'); for (let i = 0; i < 16; i++) F(0.87 + r() * 0.12, 0.42 + r() * 0.36, 0.025, 0.06, '#4b7440'); }
    }
    return toTex(c, false);
  })();
  const storeDraw = (x, win, r, S, g, hx) => { // ガラス面：hx の青=1 が不透明な部分、0 がガラス
    const B = 256; x.fillStyle = '#2b2d2f'; x.fillRect(0, 0, S, 2048); hx.fillStyle = 'rgb(20,18,0)'; hx.fillRect(0, 0, S, 2048);
    for (let v = 0; v < 8; v++) for (let b = 0; b < 4; b++) {
      const X = b * B, Y = v * B, P = (px, py, w, h, k, ro = 150, a = 255) => { x.fillStyle = k; x.fillRect(X + px * B, Y + py * B, w * B, h * B); hx.fillStyle = `rgb(200,${ro},${a})`; hx.fillRect(X + px * B, Y + py * B, w * B, h * B); };
      const fr = ['#3a2a1f', '#2e3a33', '#d9dcdc', '#5b6064', '#cfd3d4', '#1f2022', '#6a563c', '#8d9294'][v], door = b % 2 === 1;
      if (v === 7) { for (let i = 0; i < 32; i++) { P(0, i / 32, 1, 1 / 32, i % 2 ? '#a3a8a9' : '#b7bcbc', 130); P(0, i / 32, 1, 0.006, '#73787a', 160); } P(0, 0, 0.03, 1, '#6d7274'); P(0.97, 0, 0.03, 1, '#6d7274'); P(0.44, 0.93, 0.12, 0.022, '#4d5254'); if (b === 2) { P(0.3, 0.34, 0.3, 0.18, '#f4f3ec'); P(0.34, 0.39, 0.22, 0.02, '#444'); P(0.34, 0.44, 0.16, 0.015, '#888'); } continue; }
      P(0, 0, 0.018, 1, fr); P(0.982, 0, 0.018, 1, fr); P(0, 0, 1, 0.045, fr); P(0, 0.965, 1, 0.035, '#77736b', 200);
      if (door) { P(0.488, 0.16, 0.024, 0.81, fr); P(0, 0.16, 1, 0.018, fr); P(0.445, 0.50, 0.010, 0.17, '#c9ccce', 60); P(0.545, 0.50, 0.010, 0.17, '#c9ccce', 60); } else P(0, 0.80, 1, 0.012, fr);
      if (v === 0) { if (door) for (let i = 0; i < 5; i++) P(0.03 + i * 0.19, 0.18, 0.183, 0.19, ['#223a5e', '#8d1f1a'][b >> 1], 230); else { P(0, 0.80, 1, 0.165, '#5a4130', 200); P(0.62, 0.42, 0.24, 0.30, '#f7f1df', 170); P(0.64, 0.44, 0.20, 0.14, '#b5693a', 170); for (let i = 0; i < 4; i++) P(0.64, 0.605 + i * 0.026, 0.12 + r() * 0.07, 0.010, '#6a5140', 170); } }
      if (v === 1 && !door) { P(0.1, 0.60, 0.5, 0.012, '#f0eadc', 180); P(0.1, 0.635, 0.32, 0.008, '#f0eadc', 180); }
      if (v === 2) { P(0, 0.46, 1, 0.20, '#e4ecec', 210, 150); if (!door) P(0.1, 0.51, 0.34, 0.07, '#4b9094', 180); }
      if (v === 3 && !door) for (let i = 0; i < 4; i++) for (let q = 0; q < 3; q++) if (r() < 0.85) { P(0.06 + i * 0.225, 0.24 + q * 0.18, 0.19, 0.15, '#f8f7f1', 180); P(0.07 + i * 0.225, 0.25 + q * 0.18, 0.09, 0.07, ['#a9bccb', '#c9b797', '#b7c4a4'][(i + q) % 3], 180); P(0.17 + i * 0.225, 0.255 + q * 0.18, 0.06, 0.02, '#c4392b', 180); P(0.07 + i * 0.225, 0.34 + q * 0.18, 0.15, 0.008, '#777', 180); }
      if (v === 4) { if (!door) { P(0, 0.05, 1, 0.10, '#f6d52e', 170); P(0.08, 0.075, 0.5, 0.045, '#c5261b', 170); P(0.70, 0.55, 0.22, 0.24, '#fff', 170); P(0.72, 0.57, 0.18, 0.08, '#d23f2f', 170); } }
      if (v === 5 && !door) { P(0.90, 0.30, 0.05, 0.36, '#f4f4f2', 90); for (let i = 0; i < 6; i++) P(0.90, 0.31 + i * 0.058, 0.05, 0.022, i % 2 ? '#c5312c' : '#2a55a0', 90); }
    }
  }; storeDraw.S = 1024; storeDraw.H = 2048;
  FAC.store = facade(storeDraw); FAC.store.bumpScale = 0.02;
  const storeShader = sh => {
    sh.uniforms.tInt = { value: storeInt };
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vWP, vWN;').replace('#include <project_vertex>', '#include <project_vertex>\nvWP = (modelMatrix * vec4(transformed, 1.0)).xyz; vWN = normalize(mat3(modelMatrix) * normal);');
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>
varying vec3 vWP, vWN; uniform sampler2D tInt; vec3 roomC; float fMask;
vec3 roomAt(vec2 uv){ vec3 V = cameraPosition - vWP, N = normalize(vWN), Tn = normalize(cross(vec3(0.0, 1.0, 0.0), N)); float vn = max(dot(V, N), 0.12 * length(V)); vec2 k = -vec2(dot(V, Tn), V.y) / vn; float row = floor(uv.y * 8.0), y = fract(uv.y * 8.0);
  vec2 dx = dFdx(uv), dy = dFdy(uv); float yb = y + k.y * 2.4 / 2.87, ub = uv.x + k.x * 2.4 / 12.4; vec3 c;
  if (yb < 0.03) { float t = y / max(-k.y, 1e-3) * 2.87; c = vec3(0.20, 0.17, 0.14) * (0.55 + 0.45 * smoothstep(2.4, 0.0, t)); }
  else if (yb > 0.985) { float t = (1.0 - y) / max(k.y, 1e-3) * 2.87, w = fract((uv.x + k.x * t / 12.4) * 12.0); c = vec3(0.42, 0.40, 0.36) + 2.2 * smoothstep(0.13, 0.09, abs(w - 0.5)) * smoothstep(0.10, 0.05, abs(fract(t * 0.8) - 0.5)); }
  else c = textureGrad(tInt, vec2(fract(ub) * 0.5, (row + yb) / 8.0), dx * vec2(0.5, 1.0), dy * vec2(0.5, 1.0)).rgb;
  float ym = y + k.y * 1.05 / 2.87; if (ym > 0.02 && ym < 0.98) { vec4 m = textureGrad(tInt, vec2(0.5 + fract(uv.x + k.x * 1.05 / 12.4) * 0.5, (row + ym) / 8.0), dx * vec2(0.5, 1.0), dy * vec2(0.5, 1.0)); c = mix(c * (1.0 - 0.25 * m.a), m.rgb * 0.85, smoothstep(0.3, 0.7, m.a)); }
  return c; }`)
      .replace('#include <color_fragment>', '#include <color_fragment>\nfMask = texture2D(roughnessMap, vUv).b; roomC = roomAt(vUv); diffuseColor.rgb *= fMask;')
      .replace('#include <emissivemap_fragment>', 'totalEmissiveRadiance = roomC * (1.0 - fMask) * (0.34 + emissive.r * 1.05) + diffuseColor.rgb * emissive.r * 0.18;')
      .replace('#include <lights_fragment_maps>', '#include <lights_fragment_maps>\n#if defined( USE_ENVMAP ) && defined( RE_IndirectSpecular )\n radiance *= 1.0 + 2.4 * (1.0 - fMask);\n#endif');
  };
  // 店先のガラス面を1枚貼る。W=幅, y0..y1=高さ, z=面の位置, cat=業種の段, X=中心
  const storefront = (b, M, W, y0, y1, z, side, r, cat, X) => { const a = W / 2 * side, n = Math.max(1, Math.round(W / 3.1)) / 4, u = (r() * 4 | 0) / 4, v = 1 - (cat + 1) / 8; b.quad('store', M, [[X - a, y0, z], [X + a, y0, z], [X + a, y1, z], [X - a, y1, z]], '#ffffff', [[u, v], [u + n, v], [u + n, v + 0.125], [u, v + 0.125]]); };
  function g4(x, S) { x.fillStyle = '#e9e4da'; for (let f = 0; f < 4; f++) x.fillRect(0, f * 128, S, 14); }

  await BOOT.step(0.48, '素材を準備中');
  // 看板アトラス（街なかの架空店舗。餃子の街なので餃子屋は多め）
  const SIGNS = [['餃子', '#c4161c', '#fff'], ['ぎょうざ', '#f6c700', '#8d0f12'], ['居酒屋', '#3a2016', '#ffd98a'], ['珈琲', '#4a2f20', '#f3e4cc'],
    ['歯科医院', '#ffffff', '#0a7f8c'], ['学習塾', '#0c4da2', '#fff'], ['薬局', '#0b9150', '#fff'], ['不動産', '#ff7a00', '#fff'],
    ['ラーメン', '#111111', '#ffcf2b'], ['駐車場 P', '#0a5bc4', '#fff'], ['美容室', '#f3eef0', '#4b3a44'], ['焼肉', '#6b0f10', '#ffe7c2'],
    ['ホテル', '#1b2a44', '#e8d9b0'], ['整骨院', '#eaf6e8', '#1f7a35'], ['カレー', '#e9b200', '#4b2100'], ['宇都宮餃子', '#ffffff', '#c4161c']];
  const signMat = (() => {
    const [c, x] = makeCanvas(1024, 512);
    SIGNS.forEach(([t, bg, fg], i) => {
      const X = (i % 4) * 256, Y = (i >> 2) * 128;
      x.fillStyle = bg; x.fillRect(X, Y, 256, 128); x.strokeStyle = 'rgba(0,0,0,.25)'; x.lineWidth = 6; x.strokeRect(X + 3, Y + 3, 250, 122);
      x.fillStyle = fg; x.textAlign = 'center'; x.textBaseline = 'middle'; x.font = `800 ${Math.min(84, 226 / t.length)}px ${JP}`; x.fillText(t, X + 128, Y + 68);
    });
    const m = toTex(c, false);
    return new T.MeshStandardMaterial({ map: m, emissiveMap: m, emissive: 0xffffff, emissiveIntensity: 0.1, roughness: 0.5 });
  })();
  // 縦看板用：アトラスのセルを1文字ずつ縦に並べる
  const vSignMat = (() => {
    const [c, x] = makeCanvas(1024, 512);
    SIGNS.forEach(([t, bg, fg], i) => {
      const X = i * 64, ch = [...t.replace(' ', '')], h = Math.min(92, 480 / ch.length);
      x.fillStyle = bg; x.fillRect(X, 0, 64, 512); x.fillStyle = fg; x.textAlign = 'center'; x.textBaseline = 'middle'; x.font = `800 48px ${JP}`;
      ch.forEach((k, j) => x.fillText(k === 'ー' ? '｜' : k, X + 32, 256 + (j - (ch.length - 1) / 2) * h));
    });
    const m = toTex(c, false);
    return new T.MeshStandardMaterial({ map: m, emissiveMap: m, emissive: 0xffffff, emissiveIntensity: 0.1, roughness: 0.5 });
  })();

  // 葉むら：小枝ごとに葉を放射状に付けた板。1枚ずつ葉脈と明暗を描く
  const leafTex = (() => {
    const N = 512, [c, x] = makeCanvas(N, N), r = rng(77), L = [];
    for (let t = 0; t < 12; t++) {
      const a = t * 2.399 + r() * 0.5, d = 0.14 + 0.50 * Math.sqrt((t + 0.5) / 12), cx = Math.cos(a) * d, cy = Math.sin(a) * d, n = 9 + (r() * 5 | 0);
      x.strokeStyle = '#5d5236'; x.lineWidth = 3; x.beginPath(); x.moveTo(N / 2 + cx * 60, N / 2 + cy * 60); x.lineTo(N / 2 + cx * N / 2, N / 2 + cy * N / 2); x.stroke();
      for (let i = 0; i < n; i++) L.push([cx, cy, a + (i - n / 2) * 0.62 + r() * 0.5, 0.16 + r() * 0.13, r()]);
    }
    L.sort((a, b) => a[4] - b[4]);
    for (const [cx, cy, q, l, k] of L) {
      const w = l * N / 2, h = 76 + r() * 24, s = 19 + r() * 13, v = 26 + k * 25; x.save(); x.translate(N / 2 + cx * N / 2, N / 2 + cy * N / 2); x.rotate(q);
      const half = (e, dv) => { x.fillStyle = `hsl(${h},${s}%,${v + dv}%)`; x.beginPath(); x.moveTo(0, 0); x.bezierCurveTo(w * 0.22, e * w * 0.34, w * 0.62, e * w * 0.30, w, 0); x.closePath(); x.fill(); }; half(1, -3); half(-1, 4);
      x.strokeStyle = `hsla(${h - 8},${s}%,${v + 16}%,.7)`; x.lineWidth = 1.2; x.beginPath(); x.moveTo(0, 0); x.lineTo(w * 0.9, 0); x.stroke(); x.restore();
    }
    return toTex(c, false);
  })();
  const leafMat = new T.MeshStandardMaterial({ map: leafTex, alphaTest: 0.45, vertexColors: true, side: T.DoubleSide, roughness: 0.76 });
  const tuftTex = (() => {
    const N = 256, [c, x] = makeCanvas(N, N), r = rng(31);
    for (let i = 0; i < 95; i++) { const u = r(), b = N * (0.30 + 0.40 * r()), h = N * (0.45 + 0.52 * r()) * (1 - 0.45 * Math.abs(u - 0.5)), e = b + (u - 0.5) * N * 0.95, w = 2.2 + r() * 3.4, l = 34 + r() * 34; x.fillStyle = `hsl(${62 + r() * 24},${18 + r() * 18}%,${l}%)`; x.beginPath(); x.moveTo(b - w, N); x.quadraticCurveTo(b + (e - b) * 0.25 - w, N - h * 0.6, e, N - h); x.quadraticCurveTo(b + (e - b) * 0.25 + w, N - h * 0.6, b + w, N); x.fill(); if (r() < 0.22) { x.fillStyle = `hsl(42,26%,${60 + r() * 14}%)`; x.beginPath(); x.ellipse(e, N - h + 9, 3.6, 13, (e - b) / N * 1.2, 0, 7); x.fill(); } }
    return toTex(c, false);
  })();
  const leafDepth = new T.MeshDepthMaterial({ depthPacking: T.RGBADepthPacking, map: leafTex, alphaTest: 0.45, side: T.DoubleSide });

  const radialTex = (inner, outer) => { const [c, x] = makeCanvas(128, 128); const g = x.createRadialGradient(64, 64, 4, 64, 64, 63); g.addColorStop(0, inner); g.addColorStop(1, outer); x.fillStyle = g; x.fillRect(0, 0, 128, 128); return toTex(c, false); };
  const V = { vertexColors: true };
  // 縁石：60cmごとの目地と1本ずつの色むら（1枚=2.4m）／点字ブロック：30cm角に4本の線
  const texKerb = (() => { const [c, x] = makeCanvas(64, 512), r = rng(31); for (let i = 0; i < 4; i++) { const v = 214 + r() * 34 | 0; x.fillStyle = `rgb(${v},${v},${v - 5})`; x.fillRect(0, i * 128, 64, 128); x.fillStyle = 'rgba(20,18,15,.72)'; x.fillRect(0, i * 128, 64, 2.5); x.fillStyle = 'rgba(40,36,30,.20)'; x.fillRect(0, i * 128 + 2, 64, 7); } for (let i = 0; i < 900; i++) { x.fillStyle = `rgba(${r() < 0.5 ? '30,28,24' : '255,255,250'},${r() * 0.13})`; x.fillRect(r() * 64, r() * 512, 1 + r() * 3, 1 + r() * 5); } return toTex(c); })();
  const texTact = (() => { const [c, x] = makeCanvas(128, 128); x.fillStyle = '#c9c9c9'; x.fillRect(0, 0, 128, 128); for (let i = 0; i < 4; i++) { x.fillStyle = 'rgba(0,0,0,.30)'; x.fillRect(9 + i * 31, 7, 17, 116); x.fillStyle = '#fff'; x.fillRect(11 + i * 31, 9, 12, 111); } x.fillStyle = 'rgba(0,0,0,.55)'; x.fillRect(0, 0, 128, 3); x.fillRect(0, 0, 2, 128); return toTex(c); })();
  const texDot = (() => { const [c, x] = makeCanvas(128, 128); x.fillStyle = '#c6c6c6'; x.fillRect(0, 0, 128, 128); for (let i = 0; i < 5; i++) for (let j = 0; j < 5; j++) { const u = 14.5 + i * 25, v = 14.5 + j * 25; x.fillStyle = 'rgba(0,0,0,.32)'; x.beginPath(); x.arc(u + 1.6, v + 2, 8.6, 0, 7); x.fill(); x.fillStyle = '#fff'; x.beginPath(); x.arc(u, v, 7.4, 0, 7); x.fill(); } x.fillStyle = 'rgba(0,0,0,.5)'; x.fillRect(0, 0, 128, 3); x.fillRect(0, 0, 3, 128); return toTex(c); })();
  // 打ち放しコンクリート（5m×2.5m）：型枠の継ぎ目、セパレーターの穴、雨だれ
  const texRc = (() => { const [c, x] = makeCanvas(1024, 512), r = rng(611); x.fillStyle = '#cbc8be'; x.fillRect(0, 0, 1024, 512); for (let i = 0; i < 260; i++) { const u = r() * 1024, v = r() * 512, q = 20 + r() * 90, g = x.createRadialGradient(u, v, 0, u, v, q), k = r() < 0.5 ? '255,253,244' : '96,92,82'; g.addColorStop(0, `rgba(${k},.075)`); g.addColorStop(1, `rgba(${k},0)`); for (const d of [-1024, 0, 1024]) { x.save(); x.translate(d, 0); x.fillStyle = g; x.fillRect(u - q, v - q, q * 2, q * 2); x.restore(); } }
    for (let i = 0; i < 70; i++) { const u = r() * 1024, v = r() * 300, h = 40 + r() * 190, g = x.createLinearGradient(0, v, 0, v + h); g.addColorStop(0, 'rgba(70,66,58,.20)'); g.addColorStop(1, 'rgba(70,66,58,0)'); x.fillStyle = g; x.fillRect(u, v, 1.5 + r() * 7, h); }
    x.fillStyle = 'rgba(60,57,50,.42)'; for (const u of [0, 341, 682]) x.fillRect(u, 0, 2, 512); x.fillRect(0, 0, 1024, 2); x.fillRect(0, 256, 1024, 1.5); for (let i = 0; i < 6; i++) for (let j = 0; j < 4; j++) { const u = 85 + i * 170.6, v = 64 + j * 128; x.fillStyle = 'rgba(52,49,43,.62)'; x.beginPath(); x.arc(u, v, 4.6, 0, 7); x.fill(); x.fillStyle = 'rgba(70,66,58,.16)'; x.fillRect(u - 2, v, 4, 46); } return toTex(c); })();
  const MAT = Object.assign({
    rc: new T.MeshStandardMaterial({ ...V, map: texRc, roughness: 0.9, metalness: 0 }),
    plain: new T.MeshStandardMaterial({ ...V, roughness: 0.82, metalness: 0.02 }),
    metal: new T.MeshStandardMaterial({ ...V, roughness: 0.42, metalness: 0.55 }),
    glassPane: new T.MeshStandardMaterial({ color: col('#bcd6e0'), transparent: true, opacity: 0.17, roughness: 0.06, metalness: 0.1, depthWrite: false, side: T.DoubleSide }),
    lamp: new T.MeshStandardMaterial({ color: 0xffffff, emissive: 0xffe2ae, emissiveIntensity: 0.1 }),
    asphalt: new T.MeshStandardMaterial({ ...V, map: texAsphalt, roughness: 0.91, metalness: 0 }),
    bed: new T.MeshStandardMaterial({ map: texBed, roughness: 0.9 }),
    ballast: new T.MeshStandardMaterial({ map: texBallast, roughness: 1 }),
    pave: new T.MeshStandardMaterial({ ...V, map: texPave, roughness: 0.90 }),
    lot: new T.MeshStandardMaterial({ ...V, map: texSoil, roughness: 0.95 }),
    grass: new T.MeshStandardMaterial({ ...V, map: texGrass, roughness: 1 }),
    field: new T.MeshStandardMaterial({ ...V, map: texField, roughness: 1 }),
    water: new T.MeshStandardMaterial({ map: texWater, roughness: 0.12, metalness: 0.35, envMapIntensity: 1.6 }),
    kerb: new T.MeshStandardMaterial({ ...V, map: texKerb, roughness: 0.88 }),
    tactile: new T.MeshStandardMaterial({ ...V, map: texTact, bumpMap: texTact, bumpScale: 0.012, roughness: 0.72, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 }),
    tactdot: new T.MeshStandardMaterial({ ...V, map: texDot, bumpMap: texDot, bumpScale: 0.012, roughness: 0.78, polygonOffset: true, polygonOffsetFactor: -3, polygonOffsetUnits: -3 }),
    paint: new T.MeshStandardMaterial({ ...V, roughness: 0.75, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 }),
    rail: new T.MeshStandardMaterial({ color: col('#c3c2bf'), roughness: 0.24, metalness: 1, envMapIntensity: 1.15, polygonOffset: true, polygonOffsetFactor: -3, polygonOffsetUnits: -3 }),
    sign: signMat, vsign: vSignMat, leaf: leafMat, tuft: new T.MeshStandardMaterial({ map: tuftTex, alphaTest: 0.45, vertexColors: true, side: T.DoubleSide, roughness: 0.84 }),
    pool: new T.MeshBasicMaterial({ map: radialTex('rgba(255,236,206,.42)', 'rgba(255,226,190,0)'), transparent: true, opacity: 0, depthWrite: false, blending: T.AdditiveBlending, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -4 }),
    blob: new T.MeshBasicMaterial({ map: radialTex('rgba(0,0,0,.6)', 'rgba(0,0,0,0)'), transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -4 }),
    under: new T.MeshBasicMaterial({ map: (() => { const [c, x] = makeCanvas(256, 64), im = x.createImageData(256, 64); for (let j = 0; j < 64; j++) for (let i = 0; i < 256; i++) { const u = Math.min(i, 255 - i) / 20, v = Math.min(j, 63 - j) / 15; im.data[(j * 256 + i) * 4 + 3] = 225 * smooth(Math.min(1, u)) * smooth(Math.min(1, v)); } x.putImageData(im, 0, 0); return toTex(c, false); })(), transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -4 })
  }, FAC);
  const NO_CAST = new Set(['asphalt', 'bed', 'ballast', 'pave', 'lot', 'grass', 'field', 'water', 'paint', 'tactile', 'tactdot', 'rail', 'pool', 'blob', 'under', 'glassPane', 'lamp', 'tuft']);

  // 同じ素材の部品を1メッシュへまとめる（区画ごとの描画回数を十数回に抑える）
  const _c = {}, C = hex => _c[hex] || (_c[hex] = col(hex));
  const _v = new T.Vector3(), _n = new T.Vector3(), _m3 = new T.Matrix3();
  const BOX_F = [[[1, 0, 0], [0, 0, -1]], [[-1, 0, 0], [0, 0, 1]], [[0, 0, 1], [1, 0, 0]], [[0, 0, -1], [-1, 0, 0]], [[0, 1, 0], [1, 0, 0]], [[0, -1, 0], [1, 0, 0]]];
  class Batch {
    constructor() { this.g = {}; }
    buf(m) { return this.g[m] || (this.g[m] = { p: [], n: [], u: [], c: [], i: [], k: 0 }); }
    vert(b, M, x, y, z, u, v, c) { _v.set(x, y, z); if (M) _v.applyMatrix4(M); if (this.lift) _v.y += this.lift(_v.x, _v.z); b.p.push(_v.x, _v.y, _v.z); b.u.push(u, v); b.c.push(c.r, c.g, c.b); return b.k++; }
    // 4頂点は表から見て反時計回り
    quad(m, M, pts, hex = '#ffffff', uv = [[0, 0], [1, 0], [1, 1], [0, 1]], up) {
      const b = this.buf(m), c = C(hex), k = b.k;
      pts.forEach((p, i) => this.vert(b, M, p[0], p[1], p[2], uv[i][0], uv[i][1], c));
      if (up) _n.set(0, 1, 0);
      else { const a = pts[0], q = pts[1], r = pts[2]; _n.set(q[0] - a[0], q[1] - a[1], q[2] - a[2]).cross(new T.Vector3(r[0] - a[0], r[1] - a[1], r[2] - a[2])).normalize(); if (M) _n.applyMatrix3(_m3.setFromMatrix4(M)).normalize(); }
      for (let i = 0; i < 4; i++) b.n.push(_n.x, _n.y, _n.z);
      b.i.push(k, k + 1, k + 2, k, k + 2, k + 3);
    }
    // 水平面：中心(x,z) 幅w(x方向)×奥行d(z方向)
    flat(m, M, x, y, z, w, d, hex, uvs = 0.12, uv) {
      const a = w / 2, e = d / 2;
      this.quad(m, M, [[x - a, y, z + e], [x + a, y, z + e], [x + a, y, z - e], [x - a, y, z - e]], hex,
        uv || [[(x - a) * uvs, (z + e) * uvs], [(x + a) * uvs, (z + e) * uvs], [(x + a) * uvs, (z - e) * uvs], [(x - a) * uvs, (z - e) * uvs]], true);
    }
    // 直方体。uvs>0なら側面UVをメートル基準に、topで屋上素材を変更
    box(m, M, x, y, z, w, h, d, hex = '#ffffff', o = {}) {
      const s = o.uvs || 0, H = [w / 2, h / 2, d / 2], P = [x, y, z];
      BOX_F.forEach(([n, u], f) => {
        if (f === 5 && y - h / 2 < 0.35 && !o.all) return;
        const v = [n[1] * u[2] - n[2] * u[1], n[2] * u[0] - n[0] * u[2], n[0] * u[1] - n[1] * u[0]];
        const L = a => Math.abs(a[0]) * H[0] + Math.abs(a[1]) * H[1] + Math.abs(a[2]) * H[2];
        const lu = L(u), lv = L(v), ln = L(n);
        const pt = (a, b) => [0, 1, 2].map(i => P[i] + n[i] * ln + u[i] * lu * a + v[i] * lv * b);
        const top = f > 3, mat = top && s ? 'plain' : m;
        // 側面は窓が切れないようスパン数を整数に丸める
        const ru = s ? Math.max(0.25, Math.round(lu * 2 * s * 4) / 4) : 1, rv = o.floors ? Math.max(1, Math.round(h / 2.9)) / 4 : s ? h * s : 1;
        const edge = m === 'vsign' && Math.min(lu, lv) < 0.2 && [o.cell[0][0] + 0.004, 0.012]; // 薄い側面には文字を貼らず地の色だけにする
        const uv = edge ? [edge, edge, edge, edge] : o.cell ? o.cell : s && !top ? [[0, 0], [ru, 0], [ru, rv], [0, rv]] : [[0, 0], [1, 0], [1, 1], [0, 1]];
        this.quad(mat, M, [pt(-1, -1), pt(1, -1), pt(1, 1), pt(-1, 1)], top && s ? (o.top || '#a5a49f') : hex, uv);
      });
    }
    mesh(m, g) {
      const b = this.buf(m), k = b.k, A = g.attributes, put = (o, a) => { for (let i = 0; i < a.length; i++) o.push(a[i]); }; put(b.p, A.position.array); put(b.n, A.normal.array); put(b.u, A.uv.array);
      if (A.color) put(b.c, A.color.array); else for (let i = 0; i < A.position.count * 3; i++) b.c.push(1);
      b.k += A.position.count; for (let i = 0; i < g.index.count; i++) b.i.push(k + g.index.getX(i));
    }
    geo(m, M, geometry, hex = '#ffffff') {
      const b = this.buf(m), c = C(hex), k = b.k, P = geometry.attributes.position, N = geometry.attributes.normal, U = geometry.attributes.uv;
      for (let i = 0; i < P.count; i++) {
        this.vert(b, M, P.getX(i), P.getY(i), P.getZ(i), U ? U.getX(i) : 0, U ? U.getY(i) : 0, c);
        _n.set(N.getX(i), N.getY(i), N.getZ(i)).applyMatrix3(_m3.setFromMatrix4(M)).normalize(); b.n.push(_n.x, _n.y, _n.z);
      }
      if (geometry.index) for (let i = 0; i < geometry.index.count; i++) b.i.push(k + geometry.index.getX(i)); else for (let i = 0; i < P.count; i++) b.i.push(k + i);
    }
    cyl(m, M, x, y, z, r0, r1, h, hex, seg = 7, rot) {
      const L = new T.Matrix4().makeTranslation(x, y, z); if (rot) L.multiply(new T.Matrix4().makeRotationFromEuler(new T.Euler(...rot)));
      if (M) L.premultiply(M);
      const key = [r0, r1, h, seg].join(); this.geo(m, L, Batch.cy[key] || (Batch.cy[key] = new T.CylinderGeometry(r0, r1, h, seg)), hex);
    }
    // 線路に沿う帯
    ribbon(m, s0, s1, l0, l1, y, hex = '#ffffff', o = {}) {
      const b = this.buf(m), c = C(hex); let s = s0, prev = -1; const y1 = o.y1 ?? y, sc = o.v || 0.12;
      for (;;) {
        const p = sampleRoute(s), up = o.dy ? o.dy(s) : 0, base = l => (o.ground ? terrainY(s) : o.rail ? railY(s) : surfY(s, l)) + up;
        const e = [[l0, y], [l1, y1]].map(([l, yy], i) => this.vert(b, null, p.x + p.nx * l, base(l) + yy, p.z + p.nz * l, o.world ? (p.x + p.nx * l) * sc : o.u ? o.u[i] : l * sc, o.world ? (p.z + p.nz * l) * sc : s * sc, c));
        if (y1 !== y && Math.abs(l1 - l0) < 0.3) { const q = (y1 > y ? -1 : 1); _n.set(p.nx * q, o.bev ? 1 : 0, p.nz * q); if (o.bev) _n.normalize(); if (o.flip) _n.negate(); } else _n.set(0, o.under ? -1 : 1, 0);
        b.n.push(_n.x, _n.y, _n.z, _n.x, _n.y, _n.z);
        if (prev >= 0) { const [a, d] = [prev, e[0]]; if (o.flip) b.i.push(a, d + 1, a + 1, a, d, d + 1); else b.i.push(a, a + 1, d + 1, a, d + 1, d); }
        prev = e[0];
        if (s >= s1) break;
        const cur = Math.abs(sampleRoute(s + 3).heading - sampleRoute(s).heading) / 3, sl = Math.abs(railY(s + 5) - railY(s)) > 0.004 || Math.abs(railY(s + 12.5) - railY(s)) > 0.01 || (o.dy && (railK(s) % 1 || railK(s + 12.5) !== railK(s)));
        const st = cur > 0.01 ? 1 : cur > 0.0008 || sl ? 5 : 12.5; s = Math.min(s1, (Math.floor(s / st + 1e-6) + 1) * st); // 分割位置を全部の帯でそろえ、坂や曲線で重なる面が食い違わないようにする
      }
    }
    // GLB の部品を置く。同じ形はまとめて1回で描く
    inst(kind, M, hex) { const L = this.I || (this.I = {}), m = M.clone(), e = m.elements; if (this.lift) e[13] += this.lift(e[12], e[14]); (L[kind] || (L[kind] = [])).push([m, hex]); }
    build(parent, shadow = true) {
      for (const k in this.I) buildInst(parent, k, this.I[k]);
      for (const k in this.g) {
        const b = this.g[k], g = new T.BufferGeometry();
        g.setAttribute('position', new T.Float32BufferAttribute(b.p, 3)); g.setAttribute('normal', new T.Float32BufferAttribute(b.n, 3));
        g.setAttribute('uv', new T.Float32BufferAttribute(b.u, 2));
        if (MAT[k].vertexColors) g.setAttribute('color', new T.Float32BufferAttribute(b.c, 3));
        g.setIndex(b.i);
        const m = new T.Mesh(g, MAT[k]); m.castShadow = shadow && !NO_CAST.has(k); m.receiveShadow = k !== 'pool' && k !== 'blob' && k !== 'under' && k !== 'glassPane';
        if (k === 'leaf') m.customDepthMaterial = leafDepth;
        if (k === 'pool' || k === 'blob' || k === 'under') m.renderOrder = 2;
        m.matrixAutoUpdate = false; parent.add(m);
      }
    }
  }
  Batch.cy = {};
  const sphereG = new T.SphereGeometry(1, 9, 7);
  function addMesh(geo, mat, x = 0, y = 0, z = 0, parent = scene, shadow = true) {
    const m = new T.Mesh(geo, mat); m.position.set(x, y, z); m.castShadow = shadow; m.receiveShadow = shadow; parent.add(m); return m;
  }

  // =========================================================================
  // 5. HU300形をモチーフにした3車体連接車（全長29.5m・幅2.65m の実寸）
  // =========================================================================
  const W = 2.65, HW = W / 2;
  const glassMat = new T.MeshStandardMaterial({ color: col('#1a262e'), metalness: 0.3, roughness: 0.05, transparent: true, opacity: 0.36, envMapIntensity: 2.2, depthWrite: false });
  glassMat.onBeforeCompile = sh => { sh.fragmentShader = sh.fragmentShader.replace('gl_FragColor = vec4( outgoingLight, diffuseColor.a );', 'float gc = 1.0 - clamp(abs(dot(normalize(vViewPosition), normalize(vNormal))), 0.0, 1.0), gf = clamp(0.35 * pow(gc, 2.0) + 0.65 * pow(gc, 5.0), 0.0, 1.0); gl_FragColor = vec4( outgoingLight * (1.0 + 0.7 * gf), mix(diffuseColor.a, 0.96, gf) );'); }; glassMat.customProgramCacheKey = () => 'tglass3';
  const headLedMat = new T.MeshStandardMaterial({ color: 0xffffff, emissive: 0xfff5e0, emissiveIntensity: 4.5 });
  const tailLedMat = new T.MeshStandardMaterial({ color: col('#aa0606'), emissive: 0xff0c06, emissiveIntensity: 4.6 });
  const cabinLightMat = new T.MeshStandardMaterial({ color: 0xffffff, emissive: 0xfff0d4, emissiveIntensity: 1.3 });
  // 塗装：下地にごく細かい粒（近くでだけ見える）、その上に平らで硬い透明層
  const flake = (m, k, key) => { m.onBeforeCompile = sh => { sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vFl;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvFl = position;'); sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vFl; vec3 flH(vec3 p){ p = fract(p * vec3(0.1031, 0.1130, 0.0973)); p += dot(p, p.yxz + 33.33); return fract((p.xxy + p.yzz) * p.zyx); }').replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>\n{ float fw = max(length(dFdx(vFl)), length(dFdy(vFl))); normal = normalize(normal + (flH(floor(vFl * 520.0) + 50.0) - 0.5) * ${k} * (1.0 - smoothstep(0.0007, 0.0030, fw))); normal = normalize(normal + (sin(vFl.yxz * vec3(2.1, 1.3, 1.7) + vFl.x * 1.1)) * 0.0035); }`); }; m.customProgramCacheKey = () => key; return m; };
  const mkPaint = hex => flake(new T.MeshPhysicalMaterial({ color: col(hex), vertexColors: true, metalness: 0, roughness: 0.40, clearcoat: 1, clearcoatRoughness: 0.045, envMapIntensity: 0.4 }), '0.16', 'flakeP');
  const germanPaintMat = mkPaint('#f8b800'), oppPaintMat = mkPaint('#f8b800');
  MAT.paintHero = germanPaintMat; MAT.paintOpp = oppPaintMat;
  MAT.gloss = new T.MeshPhysicalMaterial({ ...V, metalness: 0, roughness: 0.3, clearcoat: 1, clearcoatRoughness: 0.04, envMapIntensity: 0.5 });
  MAT.tglass = glassMat; MAT.clight = cabinLightMat; MAT.head = headLedMat; MAT.tail = tailLedMat; NO_CAST.add('tglass').add('clight').add('head').add('tail');
  const allSpots = [], allCones = [];

  // 行先表示：フルカラーLED。左に種別、右に日本語と英字。最後に格子の溝を重ねて粒に見せる
  function ledTex(ja, en) {
    const W = 256, H = 62, D = 8, [lo, x] = makeCanvas(W, H), [c, y] = makeCanvas(W * D, H * D); x.fillStyle = '#000'; x.fillRect(0, 0, W, H); x.textAlign = 'center'; x.textBaseline = 'middle';
    x.fillStyle = '#ff5a1c'; x.fillRect(3, 5, 50, 52); x.fillStyle = '#fff'; x.font = `800 22px ${JP}`; x.fillText('各停', 28, 23); x.font = '700 15px Arial,sans-serif'; x.fillText('Local', 28, 46);
    const f = (t, w, z, py, F, hex) => { x.fillStyle = hex; x.font = `${w} ${z}px ${F}`; const k = Math.min(1, 196 / x.measureText(t).width); x.save(); x.translate(156, py); x.scale(k, 1); x.fillText(t, 0, 0); x.restore(); }; f(ja, 800, 32, 22, JP, '#fff'); f(en, 700, 17, 49, 'Arial,sans-serif', '#ffd9a0');
    const q = x.getImageData(0, 0, W, H).data; y.fillStyle = '#050607'; y.fillRect(0, 0, W * D, H * D);
    for (let j = 0; j < H; j++) for (let i = 0; i < W; i++) { const o = (j * W + i) * 4, m = Math.max(q[o], q[o + 1], q[o + 2]); y.fillStyle = m > 70 ? `rgb(${q[o]},${q[o + 1]},${q[o + 2]})` : '#121416'; y.beginPath(); y.arc((i + 0.5) * D, (j + 0.5) * D, m > 70 ? 3.5 : 2.2, 0, 7); y.fill(); }
    return new T.MeshBasicMaterial({ map: toTex(c, false) });
  }
  const destMats = { 1: ledTex('芳賀・高根沢工業団地', 'Haga-Takanezawa Ind. Park'), '-1': ledTex('宇都宮駅東口', 'Utsunomiya Station East') }, destOya = ledTex('大谷資料館', 'Oya History Museum');
  const destEnd = { e: destMats[1], c: destMats[-1], o: destOya }; let destSet = { 1: destEnd.e, '-1': destEnd.c };
  // 車体の標記：上段=ロゴ、下段左=車番、下段右=号車と優先設備の絵
  const decalMat = (() => {
    const [c, x] = makeCanvas(1024, 512); x.clearRect(0, 0, 1024, 512); x.textBaseline = 'middle'; x.textAlign = 'left';
    x.fillStyle = '#f8b800'; x.beginPath(); x.moveTo(176, 26); x.bezierCurveTo(96, 40, 34, 92, 14, 150); x.bezierCurveTo(60, 176, 118, 190, 178, 196); x.bezierCurveTo(130, 168, 100, 152, 92, 138); x.bezierCurveTo(100, 96, 136, 52, 176, 26); x.fill();
    x.fillStyle = '#f4f6f7'; x.font = '800 116px "Segoe UI",Arial,sans-serif'; x.fillText('LIGHTLINE', 200, 92, 556); x.font = '600 58px "Segoe UI",Arial,sans-serif'; x.fillText('Haga Utsunomiya LRT', 204, 190, 540);
    x.font = '700 112px "Segoe UI",Arial,sans-serif'; x.textAlign = 'center'; x.fillText('HU301-A', 256, 384, 480);
    x.font = '700 150px "Segoe UI",Arial,sans-serif'; x.fillText('1', 580, 390); for (const X of [670, 840]) { x.fillStyle = '#2a63d6'; x.fillRect(X, 312, 150, 150); x.fillStyle = '#fff'; x.beginPath(); x.arc(X + 66, 342, 14, 0, 7); x.fill(); x.lineWidth = 13; x.strokeStyle = '#fff'; x.beginPath(); x.moveTo(X + 66, 360); x.lineTo(X + 66, 404); x.lineTo(X + 104, 404); x.lineTo(X + 116, 438); x.stroke(); x.beginPath(); x.arc(X + 64, 412, 30, 0.9, 4.2); x.stroke(); }
    const tx = toTex(c, false); return new T.MeshStandardMaterial({ map: tx, transparent: true, depthWrite: false, roughness: 0.4, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2, emissiveMap: tx, emissive: 0xffffff, emissiveIntensity: 0.06 });
  })();
  const mirrorMat = new T.MeshStandardMaterial({ color: 0xffffff, metalness: 1, roughness: 0.03, envMapIntensity: 1.2 });
  const camRT = new T.WebGLRenderTarget(512, 512, { encoding: T.sRGBEncoding }), camMat = new T.MeshBasicMaterial({ map: camRT.texture });

  // ---- GLB モデルの受け取りと、同じ形をまとめて描く仕組み --------------------------
  const GLB = await BOOT.models;
  await BOOT.step(0.46, 'モデルを配置中');
  const TRAIN3 = !!(GLB.car_end && GLB.car_mid && GLB.bellows), SHELTER3 = !!GLB.station_shelter, STREET3 = !!GLB.streetscape, POLE3 = !!GLB.catenary_pole, SIGNAL3 = !!GLB.signals, TREE3 = !!GLB.street_tree, CAR3 = !!GLB.traffic_cars, FOLK3 = !!GLB.passenger, BRIDGE3 = !!GLB.bridge_parts;
  // 葉：裏面でも法線を返さない（樹冠の球から写した法線をそのまま使い、裏の板が黒くならないようにする）
  // 遠くで葉が痩せて消えないよう縮小段に応じてアルファを持ち上げ、逆光では葉が透ける
  const softLeaf = m => { m.onBeforeCompile = sh => { sh.fragmentShader = sh.fragmentShader.replace('#include <normal_fragment_begin>', T.ShaderChunk.normal_fragment_begin.replace('normal = normal * faceDirection;', ''))
    .replace('#include <map_fragment>', '#include <map_fragment>\n diffuseColor.rgb /= max(diffuseColor.a, 0.25);')
    .replace('#include <alphatest_fragment>', 'vec2 lt = vUv * 512.0, ldx = dFdx(lt), ldy = dFdy(lt); float lod = max(0.0, 0.5 * log2(max(dot(ldx, ldx), dot(ldy, ldy))));\n diffuseColor.a *= 1.0 + lod * 0.30; if (diffuseColor.a < 0.45) discard;')
    .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n#if NUM_DIR_LIGHTS > 0\n float thru = max(dot(-normalize(vViewPosition), directionalLights[0].direction), 0.0); totalEmissiveRadiance += diffuseColor.rgb * vec3(1.0, 1.02, 0.55) * directionalLights[0].color * (0.020 + 0.085 * thru * thru * thru);\n#endif'); }; m.customProgramCacheKey = () => 'leaf2'; return m; };
  softLeaf(leafMat); softLeaf(MAT.tuft);
  MAT.carpaint = new T.MeshPhysicalMaterial({ ...V, metalness: 0.08, roughness: 0.34, clearcoat: 1, clearcoatRoughness: 0.05, envMapIntensity: 0.6 });
  // インスタンス描画用の素材。明るさなどは setEnv のあと syncInst で元の素材から写す
  // 人物：色と法線は Blender で焼いた画像。法線画像の青は「上着」の範囲で、そこだけ1人ずつ色を替える
  const FOLKG = GLB.passenger && GLB.passenger.Walk_A ? GLB.passenger : null;
  const folkShader = (m, cabin) => { m.onBeforeCompile = sh => { if (cabin) { sh.uniforms.uCabin = cabin; sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nuniform float uCabin;').replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\ntotalEmissiveRadiance += (diffuseColor.rgb * min(1.0, 0.24 / max(max(diffuseColor.r, max(diffuseColor.g, diffuseColor.b)), 0.001)) + 0.006) * vec3(1.0, 0.95, 0.88) * uCabin;'); } sh.fragmentShader = sh.fragmentShader.replace('#include <normal_fragment_maps>', T.ShaderChunk.normal_fragment_maps.replace('vec3 mapN = texture2D( normalMap, vUv ).xyz * 2.0 - 1.0;', 'vec3 mapN = vec3(texture2D( normalMap, vUv ).xy * 2.0 - 1.0, 1.0); mapN.z = sqrt(max(0.04, 1.0 - dot(mapN.xy, mapN.xy)));'))
    .replace('#include <color_fragment>', '').replace('#include <map_fragment>', `vec4 ftx = mapTexelToLinear(texture2D(map, vUv)); vec3 ftn = diffuse;
#ifdef USE_COLOR
 ftn *= vColor;
#endif
 diffuseColor = vec4(ftx.rgb * mix(vec3(1.0), ftn, texture2D(normalMap, vUv).b), 1.0);`); }; m.customProgramCacheKey = () => cabin ? 'folkC' : 'folk'; return m; };
  MAT.folk = FOLKG ? (() => { const s = FOLKG.Person_0.prims[0].src, m = new T.MeshStandardMaterial({ map: s.map, normalMap: s.normalMap, roughness: 0.86, metalness: 0, envMapIntensity: 0.65 }); m.normalScale.copy(s.normalScale); s.map.anisotropy = s.normalMap.anisotropy = 4; return folkShader(m); })() : MAT.plain;
  const COATS = [['#56648a', '#6d6e74', '#9a7d5a', '#4c505a', '#83868d'], ['#6f7b56', '#56648a', '#565a63', '#7c4038', '#8d8a80'], ['#c9ab80', '#a99a80', '#5b6a8c', '#8b8f95', '#5d6450'], ['#efe6d4', '#b8a993', '#8f949c', '#7d8ea3', '#a5796a']];
  const IM = {}; for (const k of ['plain', 'metal', 'gloss', 'lamp', 'glassPane', 'leaf', 'head', 'tail', 'blob']) IM[k] = MAT[k].clone(); IM.folk = folkShader(MAT.folk.clone());
  softLeaf(IM.leaf); IM.wood = softLeaf(MAT.leaf.clone()); IM.carpaint = MAT.carpaint; const iLeafDepth = leafDepth.clone();
  // 追従・斜め視点で、目の前をふさぐ柱・信号・枝だけを網点状に消す
  // 背の低い植栽や縁石は視界を遮らないので、近づいても透かさない
  IM.low = MAT.plain.clone(); IM.lowMetal = MAT.metal.clone(); IM.lowLeaf = softLeaf(MAT.leaf.clone());
  const nearU = { value: 0 };
  for (const k of ['plain', 'metal', 'gloss', 'lamp', 'leaf', 'folk']) { const m = IM[k], f = m.onBeforeCompile, key = k === 'leaf' ? 'leafN' : k === 'folk' ? 'folkN' : 'nearN'; m.onBeforeCompile = (sh, rr) => { f.call(m, sh, rr); if (k === 'folk') { sh.uniforms.uNear = nearU; sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nuniform float uNear;').replace('#include <project_vertex>', '#include <project_vertex>\n#ifdef USE_INSTANCING\nif (uNear > 0.5 && length((modelViewMatrix * instanceMatrix[3]).xyz) < 14.2) gl_Position = vec4(2.0, 2.0, 2.0, 1.0);\n#endif'); return; } sh.uniforms.uNear = nearU; sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nuniform float uNear;').replace('#include <clipping_planes_fragment>', '#include <clipping_planes_fragment>\nif (uNear > 0.5) { float nd = smoothstep(13.4, 13.9, length(vViewPosition)); if (fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715)))) >= nd) discard; }'); }; m.customProgramCacheKey = () => key; }
  IM.off = new T.MeshStandardMaterial({ color: col('#d9dee2'), roughness: 0.15, metalness: 0.1 }); IM.offRed = new T.MeshStandardMaterial({ color: col('#8d1414'), roughness: 0.25 });
  // 使い込まれた小物：色を少し褪せさせ、面ごとに汚れと粗さのむらを付ける。金属は塗装の柱と、めっき・ステンレスの地肌を分ける
  const chain = (m, fn, key) => { const f = m.onBeforeCompile, k = m.customProgramCacheKey(); m.onBeforeCompile = (sh, rr) => { f.call(m, sh, rr); fn(sh); }; m.customProgramCacheKey = () => k + key; };
  const aged = (m, metal, local) => chain(m, sh => {
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vAP; varying float vAU;').replace('#include <project_vertex>', `#include <project_vertex>
{ vec4 ap = vec4(${local ? 'position' : 'transformed'}, 1.0); vec3 an = normal;
#ifdef USE_INSTANCING
 ap = instanceMatrix * ap; an = mat3(instanceMatrix) * an;
#endif
 ${local ? '' : 'ap = modelMatrix * ap; an = mat3(modelMatrix) * an;'} vAP = ap.xyz; vAU = normalize(an).y; }`);
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>
varying vec3 vAP; varying float vAU; float aH(vec3 p){ p = fract(p * vec3(0.1031, 0.1130, 0.0973)); p += dot(p, p.yzx + 33.33); return fract((p.x + p.y) * p.z); }
float aN(vec3 p){ vec3 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(mix(aH(i), aH(i + vec3(1,0,0)), f.x), mix(aH(i + vec3(0,1,0)), aH(i + vec3(1,1,0)), f.x), f.y), mix(mix(aH(i + vec3(0,0,1)), aH(i + vec3(1,0,1)), f.x), mix(aH(i + vec3(0,1,1)), aH(i + vec3(1,1,1)), f.x), f.y), f.z); }`)
      .replace('#include <metalnessmap_fragment>', `#include <metalnessmap_fragment>
{ float n1 = aN(vAP * vec3(1.9, 0.9, 1.9)) - 0.5, n2 = aN(vAP * vec3(7.0, 0.8, 7.0) + 9.0) - 0.5, L = dot(diffuseColor.rgb, vec3(0.3, 0.59, 0.11)), up = smoothstep(0.55, 0.95, vAU);
${metal ? `  float sat = max(diffuseColor.r, max(diffuseColor.g, diffuseColor.b)) - min(diffuseColor.r, min(diffuseColor.g, diffuseColor.b)), bare = smoothstep(0.085, 0.20, L) * (1.0 - smoothstep(0.08, 0.22, sat)); metalnessFactor = mix(0.12, 0.94, bare);
  roughnessFactor = clamp(roughnessFactor + mix(0.16, -0.04, bare) + 0.26 * n1 + 0.20 * n2, 0.14, 0.88); diffuseColor.rgb *= 1.0 + 0.16 * n1 + 0.10 * n2;` : `  diffuseColor.rgb = mix(vec3(L), diffuseColor.rgb, 0.84) * (0.96 + 0.20 * n1 + 0.16 * n2 * (1.0 - up)); roughnessFactor = clamp(roughnessFactor + 0.12 * n1 + 0.08 * n2, 0.30, 0.96);`}
  diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.165, 0.146, 0.118), up * ${local ? '0.0' : '0.10'} * (1.0 + n1)); }`);
    if (metal) sh.fragmentShader = sh.fragmentShader.replace('#include <lights_fragment_maps>', '#include <lights_fragment_maps>\n#if defined( USE_ENVMAP ) && defined( RE_IndirectSpecular )\n radiance *= 1.0 + 3.0 * metalnessFactor;\n#endif');
  }, (metal ? 'agM' : 'agP') + (local ? 'l' : ''));
  aged(MAT.plain); aged(IM.plain); aged(IM.low); aged(MAT.metal, 1); aged(IM.metal, 1); aged(IM.lowMetal, 1);
  for (const m of [signMat, vSignMat]) chain(m, sh => { sh.fragmentShader = sh.fragmentShader.replace('#include <map_fragment>', '#include <map_fragment>\n{ float L = dot(diffuseColor.rgb, vec3(0.3, 0.59, 0.11)); diffuseColor.rgb = mix(vec3(L), diffuseColor.rgb, 0.80) * 0.86 + 0.012; }'); }, 'fade');
  // 建物・施設（buildings_hero / landmarks）：1つの素材で全部の仕上げを描き、部品1つを1回の描画にまとめる
  // uv.x×8 = 0タイル 1塗り壁 2無着色 3金属 4濃色タイル 5瓦 6ガラス 7照明 8看板の文字
  const BLD = { uWin: { value: 0 }, uLmp: { value: 1 }, uSgn: { value: 0.1 } };
  // gr = 汚れと色あせの強さ。沿道の新しめの建物（bldgN）は控えめにする
  const bldgMat = (gr, env) => { const mt = new T.MeshStandardMaterial({ vertexColors: true, roughness: 0.86, metalness: 0, envMapIntensity: env });
  mt.onBeforeCompile = sh => {
    Object.assign(sh.uniforms, BLD, { uGr: { value: gr }, uPlane: WET.uPlane, uAmb: AMB });
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vBP, vBN, vBL; varying float vBT;')
      .replace('#include <color_vertex>', `vColor = color; vBT = uv.x * 8.0;
#ifdef USE_INSTANCING_COLOR
 if (vBT < 1.5) vColor *= instanceColor; else if (vBT > 3.5 && vBT < 4.5) vColor *= instanceColor * 0.62;
#endif`)
      .replace('#include <project_vertex>', `#include <project_vertex>
 { vec4 bw = vec4(transformed, 1.0); vec3 bn = normal; float sc = 1.0, sd = 0.0;
#ifdef USE_INSTANCING
 bw = instanceMatrix * bw; bn = mat3(instanceMatrix) * normal; sc = abs(normal.z) * length(instanceMatrix[0].xyz) + abs(normal.x) * length(instanceMatrix[2].xyz); sd = mod(floor(instanceMatrix[3].x * 1.3 + instanceMatrix[3].z * 0.7 + instanceMatrix[3].y * 5.1), 61.0);
#endif
 vBP = (modelMatrix * bw).xyz; vBN = mat3(modelMatrix) * bn; vBL = vec3((position.x * normal.z - position.z * normal.x) * sc, position.y, sd); }`);
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>
varying vec3 vBP, vBN, vBL; varying float vBT; uniform float uGr, uWin, uLmp, uSgn, uPlane, uAmb; float bT, bG, bD, bHx; vec2 bK;${ROOM}
float bN(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(rH(i), rH(i + vec2(1., 0.)), f.x), mix(rH(i + vec2(0., 1.)), rH(i + vec2(1., 1.)), f.x), f.y); }`)
      .replace('#include <roughnessmap_fragment>', `float roughnessFactor = roughness; bT = floor(vBT + 0.5); bG = bT == 6.0 ? 1.0 : 0.0; bHx = 0.5;
 { vec3 Vw = cameraPosition - vBP, Nw = normalize(vBN); bD = length(Vw); vec3 Tw = normalize(cross(vec3(0.0, 1.0, 0.0), Nw) + vec3(1e-5, 0.0, 0.0)); float vn = max(dot(Vw, Nw), 0.12 * bD); bK = clamp(-vec2(dot(Vw, Tw), Vw.y) / vn, -6.0, 6.0);
   vec2 fp = vec2(vBL.x + vBL.z * 3.0, vBP.y); float fd = 1.0 - smoothstep(50.0, 190.0, bD), blot = bN(fp * 0.33) * 0.6 + bN(fp * 1.27) * 0.4, run = bN(vec2(fp.x * 3.1, fp.y * 0.16)) * 0.6 + bN(vec2(fp.x * 8.3, fp.y * 0.42)) * 0.4, wal = (1.0 - bG) * step(bT, 5.5) * step(abs(normalize(vBN).y), 0.7);
   if (bT == 0.0 || bT == 4.0) { // 二丁掛タイルの馬踏み目地。離れると平均の色へ
     vec2 tc = fp / vec2(0.227, 0.066); vec2 fw = fwidth(tc); float k = 1.0 - smoothstep(0.22, 0.65, max(fw.x, fw.y)); float rw = floor(tc.y); tc.x += 0.5 * mod(rw, 2.0); vec2 id = floor(tc), f = abs(fract(tc) - 0.5); bHx = mix(0.5, rH(id), k);
     float j = max(smoothstep(0.455, 0.485, f.x), smoothstep(0.40, 0.46, f.y)) * k; diffuseColor.rgb *= mix(0.945, (1.0 + (bHx - 0.5) * 0.20) * (1.0 - 0.26 * j), k); roughnessFactor = 0.82 + 0.10 * j; }
   else if (bT == 1.0) { diffuseColor.rgb *= 0.95 + 0.10 * bN(fp * 9.0) * fd; roughnessFactor = 0.92; }
   else if (bT == 3.0) roughnessFactor = 0.44;
   else if (bT == 5.0) { vec2 tc = vec2(vBP.x + vBP.z, vBP.y * 2.1) / vec2(0.30, 0.27); vec2 fw = fwidth(tc); float k = 1.0 - smoothstep(0.22, 0.6, max(fw.x, fw.y)); vec2 f = fract(tc); diffuseColor.rgb *= mix(0.84, (0.70 + 0.34 * smoothstep(0.0, 0.35, f.y)) * (0.86 + 0.20 * sin(f.x * 6.283)) * (0.9 + 0.2 * rH(floor(tc))), k); roughnessFactor = 0.80; }
   if (uGr < 0.9 && bT < 5.5) diffuseColor.rgb = pow(diffuseColor.rgb, vec3(0.74));
   if (bG > 0.5) { diffuseColor.rgb = vec3(0.012, 0.016, 0.018); roughnessFactor = 0.07 + 0.09 * smoothstep(0.45, 0.85, blot) * fd; }
   if (bT < 6.5) { float nb = bN(vBP.xz * 0.027 + 5.0) - 0.5, nb2 = bN(vBP.zx * 0.046 + 40.0) - 0.5; vec3 dl = vec3(dot(diffuseColor.rgb, vec3(0.3, 0.59, 0.11))); diffuseColor.rgb = mix(dl, diffuseColor.rgb, 1.0 - uGr * (0.32 - 0.28 * nb2)) * (0.96 + 0.30 * nb * (1.0 - bG)); roughnessFactor += 0.16 * nb2 * (1.0 - bG); }
   float up = max(vBP.y - uPlane, 0.0), foot = 1.0 - smoothstep(0.0, 1.2, up);
   diffuseColor.rgb *= 1.0 - uGr * wal * (fd * (0.24 * smoothstep(0.48, 0.82, run) + 0.15 * (blot - 0.35) + 0.30 * foot * (0.6 + 0.6 * blot)) + 0.28 * exp(-up * 1.7)); roughnessFactor = clamp(roughnessFactor + wal * fd * (blot - 0.5) * 0.12, 0.05, 0.95); }`)
      .replace('#include <metalnessmap_fragment>', 'float metalnessFactor = bT == 3.0 ? 0.25 : 0.0;')
      .replace('#include <normal_fragment_maps>', `if (bG > 0.5) { vec2 fp = vec2(vBL.x + vBL.z * 3.0, vBP.y), pn = floor(fp / vec2(1.2, 1.5)); normal = normalize(normal + (vec3(rH(pn), rH(pn + 9.0), rH(pn + 23.0)) - 0.5) * 0.035 + (vec3(bN(fp * 0.9), bN(fp * 0.9 + 7.0), bN(fp * 0.9 + 19.0)) - 0.5) * 0.030); } else if (bT == 0.0 || bT == 4.0) normal = normalize(normal + (vec3(bHx, fract(bHx * 7.3), fract(bHx * 13.7)) - 0.5) * 0.05);`)
      .replace('#include <emissivemap_fragment>', `if (bG > 0.5) { vec2 p = vec2(vBL.x, vBL.y) + vec2(vBL.z * 3.2, 0.0); vec2 ri = floor(p / vec2(3.2, 3.25)) + vec2(0.0, floor(vBP.y / 3.25)); float hh = rH(ri + 5.3), on = step(rH(ri + 51.0), vBP.y - uPlane < 4.4 ? 0.92 : 0.62); vec3 lc = mix(vec3(1.0, 0.70, 0.40), mix(vec3(1.0, 0.93, 0.82), vec3(0.80, 0.93, 1.10), step(0.70, hh)), step(0.42, hh)) * (0.65 + 0.7 * rH(ri + 13.0));
   totalEmissiveRadiance = roomIn(p + vec2(0.0, floor(vBP.y / 3.25) * 3.25 * 0.0), vec2(3.2, 3.25), bK, lc * on * uWin * 2.1, uAmb, smoothstep(110.0, 260.0, bD)); }
 else if (bT == 7.0) totalEmissiveRadiance = vColor * uLmp; else if (bT == 8.0) totalEmissiveRadiance = vColor * uSgn;`)
      .replace('#include <lights_fragment_maps>', '#include <lights_fragment_maps>\n#if defined( USE_ENVMAP ) && defined( RE_IndirectSpecular )\n radiance *= 1.0 + 5.0 * bG;\n#endif');
  }; mt.customProgramCacheKey = () => 'bldg4'; return mt; };
  IM.bldg = bldgMat(1, 0.32); IM.bldgN = bldgMat(0.3, 0.55);
  function syncInst() { for (const k of ['plain', 'metal', 'gloss', 'lamp', 'glassPane', 'leaf', 'head', 'tail']) { const a = MAT[k], b = IM[k]; b.roughness = a.roughness; b.envMapIntensity = a.envMapIntensity; b.emissiveIntensity = a.emissiveIntensity; } for (const [k, m] of [['plain', IM.low], ['metal', IM.lowMetal], ['leaf', IM.lowLeaf]]) { m.roughness = k === 'plain' ? Math.max(0.66, MAT[k].roughness) : MAT[k].roughness; m.envMapIntensity = MAT[k].envMapIntensity; } IM.wood.envMapIntensity = MAT.leaf.envMapIntensity; IM.head.emissiveIntensity = Math.min(3.2, MAT.head.emissiveIntensity); }
  // 停留場の路線図と券売機の画面
  const infoMat = (() => {
    const [c, x] = makeCanvas(1024, 584); x.fillStyle = '#f7f7f3'; x.fillRect(0, 0, 1024, 584); x.fillStyle = '#17181b'; x.fillRect(0, 0, 1024, 84); x.fillStyle = '#f7c600'; x.fillRect(0, 84, 1024, 8);
    x.fillStyle = '#fff'; x.textBaseline = 'middle'; x.font = `800 40px ${JP}`; x.fillText('宇都宮芳賀ライトレール線 路線図', 34, 44); x.strokeStyle = '#f2b900'; x.lineWidth = 14; x.beginPath(); x.moveTo(50, 190); x.lineTo(974, 190); x.stroke();
    EAST_ST.forEach((s, i) => { const X = 50 + i * 924 / 18; x.fillStyle = '#17181b'; x.beginPath(); x.arc(X, 190, 13, 0, 7); x.fill(); x.fillStyle = '#fff'; x.beginPath(); x.arc(X, 190, 7, 0, 7); x.fill(); x.fillStyle = '#17181b'; x.textAlign = 'center'; x.font = `800 19px ${JP}`; x.fillText(s.code, X, 156); x.font = `600 ${Math.min(21, 230 / s.name.length)}px ${JP}`; [...s.name].forEach((k, j) => x.fillText(k === 'ー' ? '｜' : k, X, 226 + j * Math.min(22, 236 / s.name.length))); });
    x.textAlign = 'left'; x.font = `600 22px ${JP}`; x.fillStyle = '#3a4048'; x.fillText('全線 14.6km　19停留場　所要 約44分', 34, 548);
    const t = toTex(c, false); return new T.MeshStandardMaterial({ map: t, emissiveMap: t, emissive: 0xffffff, emissiveIntensity: 0.25, roughness: 0.3 });
  })();
  const kioskMat = (() => { const [c, x] = makeCanvas(256, 180), g = x.createLinearGradient(0, 0, 0, 180); g.addColorStop(0, '#0f5aa0'); g.addColorStop(1, '#083a6c'); x.fillStyle = g; x.fillRect(0, 0, 256, 180); x.fillStyle = '#fff'; x.font = `800 22px ${JP}`; x.fillText('きっぷ・チャージ', 16, 32); ['150円', '200円', '250円', '300円', '350円', '400円'].forEach((v, i) => { x.fillStyle = '#eaf2f8'; x.fillRect(16 + (i % 3) * 77, 52 + (i / 3 | 0) * 60, 70, 50); x.fillStyle = '#0b3c6e'; x.font = `800 21px ${JP}`; x.fillText(v, 22 + (i % 3) * 77, 84 + (i / 3 | 0) * 60); }); return new T.MeshBasicMaterial({ map: toTex(c, false) }); })();
  // 金網と縦桟は、細い線を画像で抜いた1枚の面で描く（遠くでは薄い面に見え、ちらつかない）
  const lineTex = (w, h, f) => { const [c, x] = makeCanvas(w, h); x.fillStyle = '#000'; x.fillRect(0, 0, w, h); x.fillStyle = '#fff'; f(x); const t = toTex(c); t.anisotropy = 8; return t; }, netMat = t => new T.MeshStandardMaterial({ vertexColors: true, alphaMap: t, transparent: true, depthWrite: false, side: T.DoubleSide, roughness: 0.5, metalness: 0.15 });
  IM.net = netMat(lineTex(512, 512, x => { for (let i = 0; i < 16; i++) x.fillRect(i * 32 + 13, 0, 5, 512); for (let i = 0; i < 6; i++) x.fillRect(0, i * 85.33 + 40, 512, 6); }));
  IM.bars = netMat(lineTex(256, 32, x => { for (let i = 0; i < 8; i++) x.fillRect(i * 32 + 11, 0, 9, 32); }));
  IM.glow = new T.MeshBasicMaterial({ vertexColors: true, color: new T.Color(1.35, 1.3, 1.2) });
  // 大谷石：淡い緑がかった灰白色に、こげ茶のミソ、雨だれ。uv.x>0.9 の切り出した面には機械の削り跡と 2.4m ごとの段
  IM.rock = new T.MeshStandardMaterial({ vertexColors: true, roughness: 0.93, metalness: 0, side: T.DoubleSide });
  IM.rock.onBeforeCompile = sh => {
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vRW, vRN; varying float vCut;').replace('#include <project_vertex>', `#include <project_vertex>
vec4 rw = vec4(transformed, 1.0); vec3 rn = normal;
#ifdef USE_INSTANCING
rw = instanceMatrix * rw; rn = mat3(instanceMatrix) * rn;
#endif
vRW = (modelMatrix * rw).xyz; vRN = normalize(rn); vCut = uv.x;`);
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>
varying vec3 vRW, vRN; varying float vCut;
float kH(vec2 p){ p = fract(p * vec2(0.1031, 0.1130)); p += dot(p, p.yx + 33.33); return fract((p.x + p.y) * p.x); }
float kN(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(kH(i), kH(i + vec2(1., 0.)), f.x), mix(kH(i + vec2(0., 1.)), kH(i + vec2(1., 1.)), f.x), f.y); }
float kF(vec2 p){ return kN(p) * 0.55 + kN(p * 2.1 + 7.0) * 0.28 + kN(p * 4.3 + 3.0) * 0.17; }
float rkBump = 0.0;`).replace('#include <map_fragment>', `
{ vec3 an = abs(vRN); vec2 q = an.y > 0.75 ? vRW.xz : an.x > an.z ? vRW.zy : vRW.xy; float d = length(cameraPosition - vRW), nr = 1.0 - smoothstep(14.0, 70.0, d), md = 1.0 - smoothstep(60.0, 260.0, d);
  float big = kF(q * 0.16), fn = kF(q * 1.7), cut = step(0.9, vCut);
  diffuseColor.rgb *= 0.80 + 0.26 * big + 0.22 * fn * md; diffuseColor.rgb *= vec3(0.985, 1.012, 0.955);
  float st = kF(vec2(q.x * 0.9, q.y * 0.07)); diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.20, 0.20, 0.155), (0.10 + 0.22 * smoothstep(0.5, 0.75, st)) * (1.0 - an.y) * (1.0 - 0.45 * cut));
  vec2 g = floor(q * 5.0), f = fract(q * 5.0) - 0.25 - 0.5 * vec2(kH(g + 3.0), kH(g + 8.0)); float ms = step(0.80, kH(g)) * smoothstep(0.23, 0.12, length(f * vec2(0.8, 1.5))); diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.115, 0.072, 0.040), ms * 0.78 * nr);
  float ln = sin((q.y + 0.10 * q.x) * 24.0 + 1.2 * kN(q * 0.7)), sm = abs(fract(q.y / 2.4 + 0.5) - 0.5) * 2.4, vs = abs(fract(q.x / 5.4 + 0.37 * floor(q.y / 2.4)) - 0.5) * 5.4;
  diffuseColor.rgb *= 1.0 + cut * (0.075 * ln * nr - 0.42 * md * smoothstep(0.075, 0.02, sm) - 0.22 * md * smoothstep(0.06, 0.015, vs)); rkBump = fn * 0.10 + (kF(q * 0.55) * 0.55 - ms * 0.05) * (1.0 - 0.75 * cut) + cut * ln * 0.012 * nr; }`)
      .replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\n{ vec3 dx = dFdx(vViewPosition), dy = dFdy(vViewPosition); vec3 rA = cross(dy, normal), rB = cross(normal, dx); float dt = dot(dx, rA); vec3 gr = sign(dt) * (dFdx(rkBump) * rA + dFdy(rkBump) * rB); normal = normalize(abs(dt) * normal + gr * 0.9 * (1.0 - smoothstep(40.0, 140.0, length(vViewPosition)))); }');
  };
  // 岩肌の画像（色／法線＋青に粗さ、3.2m 角で継ぎ目なし）があれば、面の向きで切り替えずに三方向から混ぜて貼る
  const ROCK3 = (() => { for (const k in GLB.oya_scenery || {}) for (const p of GLB.oya_scenery[k].prims) if (p.m === 'LRT_Rock' && p.src && p.src.map && p.src.normalMap) return p.src; return null; })();
  if (ROCK3) { for (const t of [ROCK3.map, ROCK3.normalMap]) { t.wrapS = t.wrapT = T.RepeatWrapping; t.anisotropy = 4; t.needsUpdate = true; } IM.rock.roughness = 1; IM.rock.envMapIntensity = 0.95;
    const base = IM.rock.onBeforeCompile; IM.rock.onBeforeCompile = sh => { const f0 = sh.fragmentShader; base(sh); sh.uniforms.rkC = { value: ROCK3.map }; sh.uniforms.rkN = { value: ROCK3.normalMap }; const lin = ROCK3.map.encoding === T.sRGBEncoding ? 'sRGBToLinear' : '';
      sh.fragmentShader = f0.replace('#include <common>', `#include <common>
varying vec3 vRW, vRN; varying float vCut; uniform sampler2D rkC, rkN; vec3 rkD; float rkR;
float kH(vec2 p){ p = fract(p * vec2(0.1031, 0.1130)); p += dot(p, p.yx + 33.33); return fract((p.x + p.y) * p.x); }
float kN(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(kH(i), kH(i + vec2(1., 0.)), f.x), mix(kH(i + vec2(0., 1.)), kH(i + vec2(1., 1.)), f.x), f.y); }
float kF(vec2 p){ return kN(p) * 0.6 + kN(p * 2.3 + 7.0) * 0.4; }
vec3 rkT(vec3 p, vec3 w){ return (texture2D(rkC, p.zy) * w.x + texture2D(rkC, p.xz) * w.y + texture2D(rkC, p.xy) * w.z).rgb; }`).replace('#include <map_fragment>', `
{ vec3 N0 = normalize(vRN), w = pow(abs(N0), vec3(5.0)); w /= w.x + w.y + w.z; vec3 p = vRW / 3.2; float cut = step(0.9, vCut), side = 1.0 - w.y, d = length(cameraPosition - vRW), md = 1.0 - smoothstep(90.0, 320.0, d), hz = w.z / max(w.x + w.z, 0.001);
  vec3 c1 = 2.0 * ${lin}(vec4(rkT(p, w), 1.0)).rgb, c2 = 2.0 * ${lin}(vec4(rkT(p.yzx * 0.23 + 0.37, w.yzx), 1.0)).rgb; diffuseColor.rgb *= mix(vec3(1.0), c1, 0.45 + 0.55 * md) * (0.35 + 0.65 * c2);
  float big = kF(vRW.xz * 0.05 + vRW.y * 0.07); diffuseColor.rgb *= mix(vec3(1.06, 1.02, 0.92), vec3(1.30, 1.25, 1.12), big);
  float st = mix(kF(vec2(vRW.z * 0.8, vRW.y * 0.05)), kF(vec2(vRW.x * 0.8, vRW.y * 0.05)), hz); diffuseColor.rgb = mix(diffuseColor.rgb, diffuseColor.rgb * vec3(0.46, 0.45, 0.37), 0.42 * smoothstep(0.52, 0.80, st) * side);
  float cx = mix(vRW.z, vRW.x, hz), cv = kN(vec2(cx * 1.1, vRW.y * 0.35)), ln = sin(cx * 17.0 + 3.0 * cv + vRW.y * 0.6), nr = 1.0 - smoothstep(18.0, 75.0, d), sm = abs(fract(vRW.y / 2.4 + 0.5) - 0.5) * 2.4;
  diffuseColor.rgb *= 1.0 + cut * side * (0.05 * ln * nr - 0.17 * md * smoothstep(0.09, 0.02, sm) * smoothstep(0.25, 0.6, cv));
  vec3 a = texture2D(rkN, p.zy).xyz, b = texture2D(rkN, p.xz).xyz, c = texture2D(rkN, p.xy).xyz; rkR = a.z * w.x + b.z * w.y + c.z * w.z; a.xy = (a.xy * 2.0 - 1.0) * vec2(1.0, -1.0); b.xy = (b.xy * 2.0 - 1.0) * vec2(1.0, -1.0); c.xy = (c.xy * 2.0 - 1.0) * vec2(1.0, -1.0);
  rkD = vec3(0.0, a.y, a.x) * w.x + vec3(b.x, 0.0, b.y) * w.y + vec3(c.x, c.y, 0.0) * w.z; rkD += cut * side * nr * 0.16 * cos(cx * 17.0 + 3.0 * cv + vRW.y * 0.6) * vec3(1.0 - hz, 0.0, hz).zyx; rkD *= 1.25 * (1.0 - 0.7 * smoothstep(30.0, 160.0, d)); }`)
        .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = roughness * clamp(rkR, 0.55, 1.0);')
        .replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\nnormal = normalize(normal + mat3(viewMatrix) * rkD);'); }; IM.rock.customProgramCacheKey = () => 'rock3'; }
  const GNAME = { LRT_Net: 'net', LRT_Bars: 'bars', LRT_Plain: 'plain', LRT_Metal: 'metal', LRT_Gloss: 'gloss', LRT_Lamp: 'lamp', LRT_Pane: 'glassPane', LRT_Leaf: 'leaf', LRT_Head: 'head', LRT_Tail: 'tail', LRT_CarPaint: 'carpaint', LRT_Folk: 'folk' };
  const NOCAST3 = new Set(['LRT_Net', 'LRT_Bars', 'LRT_Decal', 'LRT_Cam', 'LRT_Pane', 'LRT_Glass', 'LRT_Lamp', 'LRT_Light', 'LRT_Head', 'LRT_Tail', 'LRT_Info', 'LRT_Meter', 'LRT_Dest']);
  const KIND = {}; // 部品名 → [{形状, 素材, 色を個別に付けるか}]
  const regKind = (name, node, over = {}) => { if (node) KIND[name] = node.prims.map(p => ({ g: p.g, m: over[p.m] || IM[GNAME[p.m]] || IM.plain, cast: !NOCAST3.has(p.m), tint: p.m === 'LRT_CarPaint' || p.m === 'LRT_Leaf' || p.m === 'LRT_Folk', leaf: p.m === 'LRT_Leaf' })); };
  for (const f of ['catenary_pole', 'signals', 'passenger', 'bridge_parts', 'streetscape']) for (const k in GLB[f]) if (!/^(Walk|Sit|Strap)_/.test(k)) regKind(k, GLB[f][k], f === 'streetscape' ? { LRT_Plain: IM.low, LRT_Metal: IM.lowMetal, LRT_Leaf: IM.lowLeaf } : {});
  const HERO3 = !!GLB.buildings_hero, LM3 = !!GLB.landmarks;
  if (GLB.yoto) for (const k in GLB.yoto) if (!GLB.yoto[k].prims.some(p => p.m === 'LRT_HWall')) regKind(k, GLB.yoto[k]);
  if (GLB.oya_scenery) for (const k of ['OY_Cedar_A', 'OY_Cedar_B']) if (GLB.oya_scenery[k]) regKind(k, GLB.oya_scenery[k], { LRT_Leaf: IM.wood }); // 杉は木と同じ葉の素材で描く
  const SOLO = { LRT_Net: 'net', LRT_Rock: 'rock', LRT_Light: 'glow', LRT_Pane: 'glassPane', LRT_Conc: 'conc' };
  // 打ち放しコンクリート：動画版の素材を 3.6m 角に焼いた画像（色・法線・粗さ）を、面の向きに合わせて貼る
  IM.conc = IM.plain; const CONC3 = GLB.jr_portal && GLB.jr_portal.JR_Portal && (GLB.jr_portal.JR_Portal.prims.find(p => p.m === 'LRT_Conc' && p.src) || {}).src;
  if (CONC3) { const m = IM.conc = new T.MeshStandardMaterial({ vertexColors: true, roughness: 1, metalness: 0, envMapIntensity: 0.55 }), X = [CONC3.map, CONC3.normalMap, CONC3.roughnessMap]; for (const t of X) { t.wrapS = t.wrapT = T.MirroredRepeatWrapping; t.anisotropy = 4; t.needsUpdate = true; }
    m.onBeforeCompile = sh => { ['cqC', 'cqN', 'cqR'].forEach((k, i) => { sh.uniforms[k] = { value: X[i] }; });
      sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vCP, vCN;').replace('#include <project_vertex>', `#include <project_vertex>
{ vCP = position; vCN = normal;
#ifdef USE_INSTANCING
 vCP *= vec3(length(instanceMatrix[0].xyz), length(instanceMatrix[1].xyz), length(instanceMatrix[2].xyz)); vCP += floor(fract(instanceMatrix[3].xyz * 0.37) * 4.0) * 1.8 * step(0.0, -position.y * position.y + 4.0);
#endif
}`);
      sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vCP, vCN; uniform sampler2D cqC, cqN, cqR; vec2 cqU, cqX, cqY;')
        .replace('#include <color_fragment>', `#include <color_fragment>
{ vec3 a = abs(vCN), dx = dFdx(vCP) / 3.6, dy = dFdy(vCP) / 3.6, p = vCP / 3.6; if (a.y > 0.7) { cqU = p.xz; cqX = dx.xz; cqY = dy.xz; } else if (a.x > a.z) { cqU = p.zy; cqX = dx.zy; cqY = dy.zy; } else { cqU = p.xy; cqX = dx.xy; cqY = dy.xy; }
  diffuseColor.rgb *= 2.0 * ${CONC3.map.encoding === T.sRGBEncoding ? 'sRGBToLinear(textureGrad(cqC, cqU, cqX, cqY)).rgb' : 'textureGrad(cqC, cqU, cqX, cqY).rgb'}; }`)
        .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = textureGrad(cqR, cqU, cqX, cqY).g;')
        .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
{ vec3 n = textureGrad(cqN, cqU, cqX, cqY).xyz * 2.0 - 1.0, q0 = dFdx(-vViewPosition), q1 = dFdy(-vViewPosition); vec2 fl = 1.0 - 2.0 * mod(floor(cqU), 2.0); n.xy *= 1.3 * fl; float d = cqX.x * cqY.y - cqX.y * cqY.x; vec3 S = (q0 * cqY.y - q1 * cqX.y) * sign(d), U = (q1 * cqX.x - q0 * cqY.x) * sign(d); float l = max(dot(S, S), dot(U, U)); if (l > 0.0) normal = normalize((S * n.x + U * n.y) / sqrt(l) + normal * n.z); }`); }; m.customProgramCacheKey = () => 'conc'; }
  if (GLB.jr_portal) for (const k in GLB.jr_portal) regKind(k, GLB.jr_portal[k], { LRT_Conc: IM.conc, LRT_Lamp: IM.glow });
  for (const f of ['buildings_hero', 'landmarks', 'yoto', 'jr_station_crossing', 'oya_scenery', 'west_town', 'west_center', 'east_gate']) for (const k in GLB[f]) if (!KIND[k]) { // 素材ごとの形を1つにつなぎ、種類は uv.x に書く
    const X = GLB[f][k].prims.filter(p => SOLO[p.m]), P = GLB[f][k].prims.filter(p => !SOLO[p.m]), XK = X.map(p => ({ g: p.g, m: IM[SOLO[p.m]], cast: p.m === 'LRT_Rock', tint: false, leaf: false })); if (!P.length) { KIND[k] = XK; continue; } const T1 = { LRT_HGlass: 6, LRT_Lamp: 7, LRT_Letter: 8 }, nv = P.reduce((t, p) => t + p.g.attributes.position.count, 0), ni = P.reduce((t, p) => t + p.g.index.count, 0), o = { position: new Float32Array(nv * 3), normal: new Float32Array(nv * 3), color: new Float32Array(nv * 3), uv: new Float32Array(nv * 2) }, ix = new Uint32Array(ni), g = new T.BufferGeometry(); let v = 0, i = 0;
    for (const p of P) { const a = p.g.attributes, n = a.position.count; for (const q of ['position', 'normal', 'color', 'uv']) o[q].set(a[q].array, v * a[q].itemSize); if (p.m !== 'LRT_HWall') for (let j = 0; j < n; j++) o.uv[(v + j) * 2] = (T1[p.m] ?? 2) / 8; for (let j = 0; j < p.g.index.count; j++) ix[i + j] = p.g.index.array[j] + v; v += n; i += p.g.index.count; p.g.dispose(); }
    for (const q in o) g.setAttribute(q, new T.BufferAttribute(o[q], q === 'uv' ? 2 : 3)); g.setIndex(new T.BufferAttribute(ix, 1)); g.computeBoundingSphere(); g.computeBoundingBox(); KIND[k] = [{ g, m: f === 'yoto' || /^LM_Kinder/.test(k) ? IM.bldgN : IM.bldg, cast: true, tint: true, leaf: false }, ...XK];
  }
  if (SHELTER3) {
    for (const p of GLB.station_shelter.Kiosk.prims) if (p.m === 'LRT_Meter') { const u = p.g.attributes.uv; for (let i = 0; i < u.count; i++) u.setXY(i, (u.getX(i) - 0.36) / 0.28, (u.getY(i) - 0.1) / 0.8); }
    for (const k of ['Shelter', 'ShelterE', 'Kiosk', 'Pylon', 'Fence']) regKind(k, GLB.station_shelter[k], { LRT_Info: infoMat, LRT_Meter: kioskMat });
  }
  if (TREE3) regKind('Hedge', GLB.street_tree.Hedge); if (TREE3) for (const k of ['A', 'B', 'C']) { regKind('Tree_' + k, GLB.street_tree['Tree_' + k]); regKind('TreeLow_' + k, GLB.street_tree['TreeLow_' + k]); regKind('Wood_' + k, GLB.street_tree['TreeLow_' + k], { LRT_Leaf: IM.wood }); }
  if (CAR3) for (const k in GLB.traffic_cars) { const o = { LRT_Head: IM.off, LRT_Tail: IM.offRed }; regKind(k, GLB.traffic_cars[k]); regKind(k === 'Wheel' ? 'ParkWheel' : k.replace('Car_', 'Park_'), GLB.traffic_cars[k], o); }
  // r128 の視錐台判定は元の形状の球しか見ないので、並べた全体を包む球 wSphere を優先させる
  { const f = T.Frustum.prototype.intersectsObject; T.Frustum.prototype.intersectsObject = function (o) { return o.wSphere ? this.intersectsSphere(o.wSphere) : f.call(this, o); }; }
  const FINE = /^(YT_(Net|Cone|Chev|Pipe|VRail|Tyres|BackPanel|Sign|BlueGate)|LM_Bench|Person_|ParkWheel|Kiosk|Fence|Hedge|Rail|TreePit|PoleBase)/; // 遠くでは見えない小物
  const NOREFL = /^(Park|YT_(?!Pole|VPole|VPier))/; // 路面の映り込みには描かないもの（車道から離れた駐車車両や沿道の建物）
  function instMesh(p, n) { const q = new T.InstancedMesh(p.g, p.m, n); q.castShadow = p.cast; q.receiveShadow = p.m !== IM.glassPane; q.matrixAutoUpdate = false; if (p.leaf) q.customDepthMaterial = iLeafDepth; return q; }
  function buildInst(parent, kind, L) {
    const P = KIND[kind], box = new T.Box3(), v = new T.Vector3(); let R = 0;
    P.forEach(p => { R = Math.max(R, p.g.boundingSphere.center.length() + p.g.boundingSphere.radius); }); L.forEach(([m]) => { box.expandByPoint(v.setFromMatrixPosition(m)); }); R *= Math.max(...L.map(([m]) => m.getMaxScaleOnAxis()));
    const S = box.getBoundingSphere(new T.Sphere()); S.radius += R;
    for (const p of P) { const q = instMesh(p, L.length); L.forEach(([m, c], i) => { q.setMatrixAt(i, m); if (p.tint) q.setColorAt(i, C(c || '#ffffff')); }); q.wSphere = S; q.name = kind; if (NOREFL.test(kind)) { q.layers.set(1); if (kind === 'ParkWheel') q.castShadow = false; } parent.add(q); const D = parent.userData.lod; if (D) { if (/^(Tree|Planter)_/.test(kind)) { D.hi.push(q); q.visible = false; } else if (/^(Tree|Planter)Low_/.test(kind)) D.lo.push(q); else if (FINE.test(kind)) D.fine.push(q); } }
  }
  // 走る車：位置だけを持つ Object3D を各所の交通処理に渡し、毎フレームまとめて描く
  const BUSD = { ax: [3.1, -2.9], r: 0.48, z: 1.07, w: 0.28, bl: 11.6, bw: 3.7 }, TRUCKD = { ax: [2.16, -1.55], r: 0.37, z: 0.82, w: 0.22, bl: 7.4, bw: 3.1 };
  const FLEET = CAR3 ? (() => {
    const H = [], sets = {}, W = new T.Matrix4(), X = new T.Matrix4(), Y = new T.Matrix4(), sc = new T.Vector3(); let wheels, blobs;
    const vis = o => { for (; o; o = o.parent) if (!o.visible) return false; return true; };
    return {
      add(kind, hex, parent) { const o = new T.Object3D(); parent.add(o); const D = CARS[kind.slice(4)]; H.push({ o, kind, c: C(hex), D: D ? { ax: [D.wb, -D.wb], r: D.r, z: D.W - 0.1, w: 0.2, bl: D.L * 2.35, bw: D.W * 2.9 } : kind === 'Truck' ? TRUCKD : BUSD, a: 0, x: 0, z: 0 }); return o; },
      seal() {
        const mk = (k, n) => KIND[k].map(p => { const q = instMesh(p, n); q.frustumCulled = false; if (p.tint) q.setColorAt(0, C('#ffffff')); q.instanceMatrix.setUsage(T.DynamicDrawUsage); scene.add(q); return q; });
        const n = {}; H.forEach(h => { n[h.kind] = (n[h.kind] || 0) + 1; }); for (const k in n) sets[k] = { M: mk(k, n[k]), n: 0 };
        wheels = mk('Wheel', H.length * 4); blobs = new T.InstancedMesh(new T.PlaneGeometry(1, 1).rotateX(-Math.PI / 2), IM.blob, H.length); blobs.frustumCulled = false; blobs.renderOrder = 2; scene.add(blobs);
      },
      sync() {
        let nw = 0, nb = 0; for (const k in sets) sets[k].n = 0;
        H.forEach(h => {
          const o = h.o; if (!vis(o)) return; o.updateWorldMatrix(true, false); const m = o.matrixWorld, e = m.elements, D = h.D;
          const far2 = (e[12] - camera.position.x) ** 2 + (e[14] - camera.position.z) ** 2; if (far2 > 520 * 520) return;
          const d = Math.hypot(e[12] - h.x, e[14] - h.z); if (d < 4) h.a -= d / D.r; h.x = e[12]; h.z = e[14];
          const S = sets[h.kind], i = S.n++; S.M.forEach(q => { q.setMatrixAt(i, m); if (q.instanceColor) q.setColorAt(i, h.c); });
          if (far2 < 170 * 170) for (const x of D.ax) for (const s of [1, -1]) { X.makeRotationZ(h.a).setPosition(x, D.r, s * D.z); if (s < 0) X.multiply(Y.makeRotationY(Math.PI)); X.scale(sc.set(D.r, D.r, D.w)); W.multiplyMatrices(m, X); wheels.forEach(q => q.setMatrixAt(nw, W)); nw++; }
          X.makeTranslation(0, 0.02, 0).scale(sc.set(D.bl, 1, D.bw)); blobs.setMatrixAt(nb++, W.multiplyMatrices(m, X));
        });
        const put = (q, n) => { q.count = n; q.visible = n > 0; if (n) { q.instanceMatrix.needsUpdate = true; if (q.instanceColor) q.instanceColor.needsUpdate = true; } };
        for (const k in sets) sets[k].M.forEach(q => put(q, sets[k].n)); wheels.forEach(q => put(q, nw)); put(blobs, nb);
      }
    };
  })() : null;

  // 運転台の計器：3画面を1枚の横長キャンバスに描く（左=車両状態 中=速度 右=信号・次駅）
  const meterCv = makeCanvas(2048, 512), meterMat = new T.MeshBasicMaterial({ map: toTex(meterCv[0], false) });
  const headOff = std('#dfe4e8', 0.1, 0.12), tailOff = std('#7d1010', 0.1, 0.2); let mascon = null;
  // 電車だけの素材：黒いガラス帯は両面、車内は天井灯で明るむ
  const cabinU = { value: 0.3 }, inside = m => { m.onBeforeCompile = sh => {
    sh.uniforms.uCabin = cabinU; sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vIn;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvIn = position;');
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vIn; uniform float uCabin;').replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\ntotalEmissiveRadiance += (min(diffuseColor.rgb, vec3(0.30)) + 0.012) * vec3(1.0, 0.96, 0.9) * uCabin * step(abs(vIn.z), 1.245) * step(0.40, vIn.y) * step(vIn.y, 3.3) * step(vIn.x, 4.12);');
  }; m.customProgramCacheKey = () => 'cabin'; return m; };
  const TM = { plain: inside(MAT.plain.clone()), metal: inside(MAT.metal.clone()), gloss: MAT.gloss.clone() }; TM.gloss.side = T.DoubleSide; flake(TM.gloss, '0.10', 'flakeG'); aged(TM.metal, 1, 1);
  // 車体の塗装：動画版の素材を焼いた画像（色のむら・継ぎ目／遮蔽・透明層の粗さ・汚れ／法線）を、黄色と黒の両方に重ねる
  const SKIN = TRAIN3 && (() => { for (const k in GLB.car_end) for (const p of GLB.car_end[k].prims) if (p.src && p.src.map && p.src.roughnessMap && p.src.normalMap) return p.src; return null; })();
  if (SKIN) { for (const t of [SKIN.map, SKIN.roughnessMap, SKIN.normalMap]) t.anisotropy = 4;
    for (const [m, dirt] of [[germanPaintMat, '0.42'], [oppPaintMat, '0.42'], [TM.gloss, '0.40']]) { m.map = SKIN.map; m.roughnessMap = SKIN.roughnessMap; m.normalMap = SKIN.normalMap; m.normalScale.copy(SKIN.normalScale); m.clearcoatRoughness = 0.35;
      chain(m, sh => { sh.fragmentShader = sh.fragmentShader.replace('#include <map_fragment>', '#include <map_fragment>\nvec3 skO = texture2D(roughnessMap, vUv).rgb;')
        .replace('#include <color_fragment>', `#include <color_fragment>\ndiffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.060, 0.051, 0.042), skO.b * ${dirt});`)
        .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = roughness + 0.25 * skO.b;')
        .replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\nvec3 skN = normal;')
        .replace('#include <clearcoat_normal_fragment_begin>', 'vec3 clearcoatNormal = skN;')
        .replace('#include <lights_physical_fragment>', T.ShaderChunk.lights_physical_fragment.replace('material.clearcoatRoughness = clearcoatRoughness;', 'material.clearcoatRoughness = clearcoatRoughness * skO.g; material.clearcoat *= 1.0 - 0.5 * skO.b;'))
        .replace('#include <aomap_fragment>', '#include <aomap_fragment>\nreflectedLight.indirectDiffuse *= skO.r; reflectedLight.indirectSpecular *= mix(1.0, skO.r, 0.65);'); }, 'skin' + dirt); } }
  const lensMat = new T.MeshStandardMaterial({ color: col('#dfe8ec'), metalness: 0, roughness: 0.04, transparent: true, opacity: 0.10, envMapIntensity: 2.0, depthWrite: false }); lensMat.onBeforeCompile = glassMat.onBeforeCompile; lensMat.customProgramCacheKey = () => 'tglass3';
  function syncTrain(mode) { for (const k in TM) { TM[k].roughness = MAT[k].roughness; TM[k].envMapIntensity = MAT[k].envMapIntensity; } cabinU.value = { day: 0.38, rain: 0.95, sunset: 0.75, night: 0.95 }[mode]; }
  // 乗客 [x, z, 立つか, 向き]。座席・つり革の位置は build_train.py の客室に合わせてある
  const RIDERS = { end: [[-0.55, 0.98, 0, -1], [-1.75, -0.98, 0, 1], [-3.0, -0.98, 0, 1], [-0.55, -0.53, 0, -1], [-3.6, 0.35, 1, 1], [0.45, 0.25, 1, -1], [-3.85, -0.53, 0, 1]], mid: [[-0.55, 0.98, 0, 1], [0.55, -0.98, 0, -1], [1.55, 0.98, 0, 1], [-1.55, -0.53, 0, -1], [2.45, 0.53, 0, 1], [3.4, -0.2, 1, 1], [-2.45, -0.98, 0, -1], [-3.3, 0.3, 1, -1], [0.55, 0.53, 0, -1]] };
  const folkIn = FOLKG && FOLKG.Sit_0 ? folkShader(MAT.folk.clone(), cabinU) : null; let rideN = 0;
  function seatFolk(par, L) {
    if (!folkIn) return; const S = {}; L.forEach(([x, z, up, d], i) => { const n = rideN + i, k = up ? 'Strap_' + (n % 2) : 'Sit_' + (n * 3 + (n >> 2)) % 4, a = up ? 0 : 1; (S[k] || (S[k] = [])).push([new T.Matrix4().makeRotationY((d < 0 ? Math.PI : 0) + (up ? 0.25 * d : 0)).setPosition(x, 0.375, z), COATS[{ Sit_0: 0, Sit_1: 2, Sit_2: 3, Sit_3: 0, Strap_0: 0, Strap_1: 2 }[k]][(n * 2 + a) % 5]]); }); rideN += 3;
    for (const k in S) { const q = new T.InstancedMesh(FOLKG[k].prims[0].g, folkIn, S[k].length); S[k].forEach(([m, c], i) => { q.setMatrixAt(i, m); q.setColorAt(i, C(c)); }); q.frustumCulled = false; q.receiveShadow = true; par.add(q); }
  }
  function fillTram(G, paintKey, isHero) {
    const dest = destMats[1].clone(), base = { LRT_Paint: MAT[paintKey], LRT_Gloss: TM.gloss, LRT_Plain: TM.plain, LRT_Metal: TM.metal, LRT_Glass: glassMat, LRT_Pane: lensMat, LRT_Light: cabinLightMat, LRT_Lamp: MAT.lamp, LRT_Dest: dest, LRT_Meter: meterMat, LRT_Decal: decalMat, LRT_Mirror: mirrorMat, LRT_Cam: camMat };
    const add = (node, par, mats) => { const g = new T.Group(); g.position.fromArray(node.pos); node.prims.forEach(p => { const m = new T.Mesh(p.g, mats[p.m] || MAT.plain); m.castShadow = !NOCAST3.has(p.m); m.receiveShadow = p.m !== 'LRT_Glass' && p.m !== 'LRT_Pane'; if (p.m === 'LRT_Pane') { m.castShadow = false; m.renderOrder = 3; } g.add(m); }); par.add(g); return g; };
    const fill = (nodes, par, mats, flip) => { for (const k in nodes) {
      if (k === 'Cab' ? !isHero || flip : k === 'CabLow' ? isHero && !flip : k === 'Pantograph' && flip) continue;
      if (k === 'MasconLever') { const l = add(nodes[k], par, mats); if (isHero && !flip) mascon = l; continue; }
      if (k.startsWith('Axle')) { let p = par; if (flip) { p = new T.Group(); p.rotation.y = Math.PI; par.add(p); } const w = add(nodes[k], p, mats); if (flip) w.position.x *= -1; G.wheels.push(w); continue; }
      const m = add(nodes[k], par, mats); if (k === 'HeadLamps' && !flip && isHero) G.carA.userData.lamps = m; const q = /^Door_([LR])\d_([AB])$/.exec(k); if (!q) continue;
      const side = q[1] === 'R' ? 1 : -1, h = q[2] === 'B' ? 1 : -1, [x, , z] = nodes[k].pos; G.doors.push({ mesh: m, cx: x, ox: x + h * 0.62, cz: z, oz: z + side * 0.09, k: side });
    } };
    const shade = (par, L) => { const b = new Batch(); b.flat('blob', null, 0, 0.05, 0, L, 4.4, '#fff', 0, [[0, 0], [1, 0], [1, 1], [0, 1]]); b.flat('under', null, 0, 0.055, 0, L - 1.0, 3.0, '#fff', 0, [[0, 0], [1, 0], [1, 1], [0, 1]]); b.build(par); };
    for (const [grp, dir] of [[G.carA, 1], [G.carB, -1]]) {
      const inn = new T.Group(); if (dir < 0) inn.rotation.y = Math.PI; grp.add(inn);
      fill(GLB.car_end, inn, Object.assign({}, base, dir > 0 ? { LRT_Head: headLedMat, LRT_Tail: tailOff } : { LRT_Head: headOff, LRT_Tail: tailLedMat }), dir < 0); seatFolk(inn, RIDERS.end); shade(inn, 11.5); if (isHero && dir > 0) headBeams(inn);
    }
    fill(GLB.car_mid, G.carC, base, false); seatFolk(G.carC, RIDERS.mid); shade(G.carC, 11);
    // 幌：両側の車体の端面に合わせて頂点を混ぜ、急カーブでも隙間を作らない
    const src = GLB.bellows.Bellows.prims[0].g, P0 = src.attributes.position.array, N0 = src.attributes.normal.array, n = P0.length / 3;
    const bl = G.bels.map(g => { const h = src.clone(), m = new T.Mesh(h, MAT.plain); h.attributes.position.setUsage(T.DynamicDrawUsage); h.attributes.normal.setUsage(T.DynamicDrawUsage); m.castShadow = m.receiveShadow = true; m.frustumCulled = false; g.add(m); return h; });
    const key = [0, 0, 0];
    const bend = () => {
      const { carA, carB, carC } = G, c = carC.position; if (!carC.visible) return; if (key[0] === c.x && key[1] === c.z && key[2] === carC.rotation.y) return; key[0] = c.x; key[1] = c.z; key[2] = carC.rotation.y;
      [carA, carB, carC].forEach(g => g.updateMatrix());
      [[carA, carC], [carC, carB]].forEach(([f, r], i) => {
        G.bels[i].position.copy(c); const F = f.matrix.elements, Q = r.matrix.elements, p = bl[i].attributes.position, q = bl[i].attributes.normal, A = p.array, B = q.array;
        for (let j = 0; j < n * 3; j += 3) { const x = P0[j], y = P0[j + 1], z = P0[j + 2], w = clamp(x / 0.54 + 0.5, 0, 1), v = 1 - w, xf = x - 4.8, xr = x + 4.8, a = N0[j], b = N0[j + 1], d = N0[j + 2];
          for (let k = 0; k < 3; k++) { A[j + k] = w * (F[k] * xf + F[4 + k] * y + F[8 + k] * z + F[12 + k]) + v * (Q[k] * xr + Q[4 + k] * y + Q[8 + k] * z + Q[12 + k]) - (k === 0 ? c.x : k === 1 ? c.y : c.z); B[j + k] = w * (F[k] * a + F[4 + k] * b + F[8 + k] * d) + v * (Q[k] * a + Q[4 + k] * b + Q[8 + k] * d); } }
        p.needsUpdate = q.needsUpdate = true;
      });
    };
    let shown = 0; return { bend, setDest: d => { const k = destSet[d]; if (k !== shown) { shown = k; dest.map = k.map; } } };
  }
  // 先頭形状：水平断面（平面形）を高さ方向に積む。塗り分けの境目は段を二重にしてくっきり出す
  function buildNose(x0, x1) {
    const Y = [], P = [], K = [], I = [], U = [], NA = 72, black = [0.010, 0.011, 0.013], yellow = [1, 1, 1], grey = [0.03, 0.03, 0.034];
    const band = (y0, y1, n, c) => { for (let i = 0; i <= n; i++) Y.push([y0 + (y1 - y0) * i / n, c, i === n]); };
    band(0.22, 0.5, 3, grey); band(0.5, 1.28, 8, yellow); band(1.28, 3.18, 16, black); band(3.18, 3.47, 6, yellow);
    Y.forEach(([y, c]) => {
      const up = clamp((y - 1.0) / 2.2, 0, 1), cap = clamp((y - 3.18) / 0.29, 0, 1), chin = clamp((0.62 - y) / 0.4, 0, 1);
      const inset = 0.42 * (1 - Math.sqrt(1 - cap * cap * 0.98)), D = (x1 - x0) - 1.12 * Math.pow(up, 1.45) - 0.16 * chin * chin - inset * 1.6, H = HW - inset;
      for (let j = 0; j <= NA; j++) {
        const q = j / NA * Math.PI, cs = Math.cos(q), sn = Math.sin(q);
        const u = Math.pow(sn, 0.66), z = Math.sign(cs) * Math.pow(Math.abs(cs), 0.62) * H * (1 - 0.10 * u * u);
        P.push(x0 + D * u, y, z); K.push(...c); U.push(0, 0);
      }
    });
    const M1 = NA + 1;
    for (let i = 0; i < Y.length - 1; i++) { if (Y[i][2]) continue; for (let j = 0; j < NA; j++) { const a = i * M1 + j, b = a + M1; I.push(a, a + 1, b + 1, a, b + 1, b); } }
    // 屋根のふた
    const top = (Y.length - 1) * M1, cen = P.length / 3; P.push(x0, 3.47, 0); K.push(...yellow); U.push(0, 0); for (let j = 0; j < NA; j++) I.push(cen, top + j, top + j + 1);
    const g = new T.BufferGeometry();
    g.setAttribute('position', new T.Float32BufferAttribute(P, 3)); g.setAttribute('color', new T.Float32BufferAttribute(K, 3)); g.setAttribute('uv', new T.Float32BufferAttribute(U, 2));
    g.setIndex(I); g.computeVertexNormals();
    // 二重にした段の法線をそろえ、面のつながりを滑らかにする
    const n = g.attributes.normal; for (let i = 0; i < Y.length - 1; i++) if (Y[i][2]) for (let j = 0; j <= NA; j++) { const a = i * M1 + j, b = a + M1, v = new T.Vector3(n.getX(a) + n.getX(b), n.getY(a) + n.getY(b), n.getZ(a) + n.getZ(b)).normalize(); n.setXYZ(a, v.x, v.y, v.z); n.setXYZ(b, v.x, v.y, v.z); }
    return g;
  }
  const noseGeo = buildNose(2.0, 5.15); // A車中心からの相対

  const CARX = 9.6;
  function headBeams(inn) {
    for (const k of [-1, 1]) {
      const cg = new T.ConeGeometry(1.6, 13, 24, 6, true); cg.translate(0, -6.5, 0); cg.rotateZ(Math.PI / 2);
      { const q = cg.attributes.position, c = new Float32Array(q.count * 3); for (let i = 0; i < q.count; i++) c.fill(Math.pow(1 - clamp(Math.abs(q.getX(i)) / 13, 0, 1), 1.5), i * 3, i * 3 + 3); cg.setAttribute('color', new T.BufferAttribute(c, 3)); }
      const cn = addMesh(cg, new T.MeshBasicMaterial({ color: 0xfff0d0, vertexColors: true, transparent: true, opacity: 0.05, blending: T.AdditiveBlending, depthWrite: false, side: T.DoubleSide }), TRAIN3 ? 4.72 : 5.0, TRAIN3 ? 1.55 : 1.0, k * (TRAIN3 ? 0.66 : 0.85), inn, false);
      cn.material.onBeforeCompile = sh => { sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying float vEdge;').replace('#include <project_vertex>', '#include <project_vertex>\nvEdge = pow(abs(dot(normalize(normalMatrix * normal), normalize(-mvPosition.xyz))), 2.6);'); sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vEdge;').replace('#include <alphatest_fragment>', 'diffuseColor.a *= vEdge;'); };
      cn.rotation.z = -0.05; allCones.push(cn);
    }
    const sp = new T.SpotLight(0xfff0d4, 0, 70, Math.PI / 4.2, 1, 1.15); sp.position.set(5.2, 1.4, 0);
    const tg = new T.Object3D(); tg.position.set(24, 0.6, 0); inn.add(tg); sp.target = tg; inn.add(sp); allSpots.push(sp);
  }
  function buildTram(paintKey, isHero) {
    const carA = new T.Group(), carC = new T.Group(), carB = new T.Group(), bels = [new T.Group(), new T.Group()];
    [carA, carC, carB, ...bels].forEach(g => { g.rotation.order = 'YZX'; scene.add(g); });
    const wheels = [], doors = [];
    let bend = null, setDest = () => {};
    if (TRAIN3) ({ bend, setDest } = fillTram({ carA, carC, carB, bels, wheels, doors }, paintKey, isHero)); else {
    const wheelG = new T.CylinderGeometry(0.3, 0.3, 0.1, 18).rotateX(Math.PI / 2), hubG = new T.CylinderGeometry(0.12, 0.12, 0.13, 6).rotateX(Math.PI / 2);
    const wm = std('#9aa0a6', 0.85, 0.35), hm = std('#333', 0.5, 0.5);

    // 側面＋床＋屋根。doorX: 両開きドア中心, 窓はその間を埋める
    function body(grp, x0, x1, doorX) {
      const b = new Batch(), L = x1 - x0, m = (x0 + x1) / 2;
      b.box('plain', null, m, 0.33, 0, L, 0.08, W - 0.12, '#55585c', { all: 1 });
      b.box('plain', null, m, 0.2, 0, L, 0.2, W - 0.5, '#1d1f22', { all: 1 });
      b.box('plain', null, m, 3.2, 0, L, 0.05, W - 0.16, '#f2f2ee', { all: 1 });
      b.box('clight', null, m, 3.16, 0.55, L - 0.4, 0.03, 0.16, '#fff', { all: 1 }); b.box('clight', null, m, 3.16, -0.55, L - 0.4, 0.03, 0.16, '#fff', { all: 1 });
      // 屋根：緩い蒲鉾＋肩
      const roof = [[HW - 0.02, 3.18], [HW - 0.06, 3.3], [HW - 0.2, 3.4], [0.6, 3.46], [-0.6, 3.46], [-HW + 0.2, 3.4], [-HW + 0.06, 3.3], [-HW + 0.02, 3.18]];
      for (let i = 0; i < roof.length - 1; i++) { const [z0, y0] = roof[i], [z1, y1] = roof[i + 1]; b.quad(i === 0 || i === roof.length - 2 ? paintKey : 'plain', null, [[x0, y0, z0], [x1, y0, z0], [x1, y1, z1], [x0, y1, z1]], i === 0 || i === roof.length - 2 ? '#ffffff' : '#6d7175'); }
      for (const k of [-1, 1]) {
        const zf = k * (HW - 0.03), cuts = doorX.map(d => [d - 0.68, d + 0.68]).sort((a, c) => a[0] - c[0]);
        let x = x0; const segs = [];
        for (const [a, c] of cuts) { if (a > x) segs.push([x, a]); x = c; } if (x1 > x) segs.push([x, x1]);
        b.box('gloss', null, m, 3.05, zf, L, 0.3, 0.06, '#0d0e11', { all: 1 });
        for (const [a, c] of segs) {
          const w = c - a, q = (a + c) / 2;
          b.box(paintKey, null, q, 0.88, zf, w, 0.8, 0.06, '#ffffff', { all: 1 });
          b.box('plain', null, q, 0.36, zf - k * 0.02, w, 0.26, 0.05, '#24262a', { all: 1 });
          b.box('gloss', null, q, 1.33, zf, w, 0.1, 0.06, '#0d0e11', { all: 1 });
          const n = Math.max(1, Math.round(w / 1.55));
          for (let i = 0; i <= n; i++) b.box('gloss', null, clamp(a + w * i / n, a + 0.05, c - 0.05), 2.14, zf, 0.1, 1.54, 0.055, '#0d0e11', { all: 1 });
          b.box('tglass', null, q, 2.14, zf, w - 0.05, 1.54, 0.02, '#fff', { all: 1 });
          // ロングシート気味の座席と窓越しの乗客
          if (w > 1.3) {
            b.box('plain', null, q, 0.62, k * 0.92, w - 0.3, 0.46, 0.5, '#2b4a63'); b.box('plain', null, q, 1.05, k * 1.13, w - 0.3, 0.5, 0.08, '#2b4a63');
            for (let i = 0; i < w - 0.8; i += 0.75) if ((i * 7 + q * 3 + k) % 2 > 0.6) { const c1 = ['#34495e', '#7a3b3b', '#d8d2c4', '#3e5b45', '#222831'][Math.abs((i * 13 + q * 5) | 0) % 5]; b.box('plain', null, a + 0.55 + i, 1.12, k * 0.86, 0.38, 0.56, 0.26, c1); b.geo('plain', new T.Matrix4().makeTranslation(a + 0.55 + i, 1.55, k * 0.86).scale(new T.Vector3(0.11, 0.14, 0.12)), sphereG, i % 2 ? '#241d1a' : '#c99b7a'); }
          }
        }
        for (const d of doorX) {
          b.cyl('metal', null, d - 0.75, 1.75, k * 0.7, 0.018, 0.018, 2.8, '#f2c230', 6); b.cyl('metal', null, d + 0.75, 1.75, k * 0.7, 0.018, 0.018, 2.8, '#f2c230', 6);
          for (const h of [-1, 1]) {
            const g = new T.Group(), db = new Batch(), cx = d + h * 0.335;
            db.box(paintKey, null, 0, -0.77, 0, 0.65, 1.1, 0.04, '#ffffff', { all: 1 });
            db.box('gloss', null, 0, 1.14, 0, 0.65, 0.14, 0.04, '#0d0e11', { all: 1 }); db.box('gloss', null, 0, -0.2, 0, 0.65, 0.08, 0.04, '#0d0e11', { all: 1 });
            for (const e of [-0.3, 0.3]) db.box('gloss', null, e, 0.47, 0, 0.06, 1.3, 0.04, '#0d0e11', { all: 1 });
            db.box('tglass', null, 0, 0.47, 0, 0.54, 1.28, 0.012, '#fff', { all: 1 });
            db.build(g); g.position.set(cx, 1.7, zf); grp.add(g);
            doors.push({ mesh: g, cx, ox: cx + h * 0.62, cz: zf, oz: zf + k * 0.09, k });
          }
        }
      }
      return b;
    }
    function bogie(grp, x) {
      for (const wx of [-0.9, 0.9]) for (const wz of [-0.55, 0.55]) { const g = new T.Group(); g.position.set(x + wx, 0.3, wz); addMesh(wheelG, wm, 0, 0, 0, g, false); addMesh(hubG, hm, 0, 0, 0, g, false); grp.add(g); wheels.push(g); }
    }
    for (const [grp, dir] of [[carA, 1], [carB, -1]]) {
      const inn = new T.Group(); if (dir < 0) inn.rotation.y = Math.PI; grp.add(inn);
      const b = body(inn, -4.55, 2.02, [-1.2]);
      b.geo(paintKey, new T.Matrix4(), noseGeo);
      // geo()は単色なので塗り分けを頂点色へ戻す
      { const q = b.g[paintKey], src = noseGeo.attributes.color; q.c.splice(q.c.length - src.count * 3, src.count * 3, ...src.array); }
      b.flat('blob', null, 0.2, 0.05, 0, 11.5, 4.2, '#fff', 0, [[0, 0], [1, 0], [1, 1], [0, 1]]);
      // 屋上機器
      b.box('plain', null, -1.6, 3.6, 0, 3.4, 0.3, 1.7, '#caced1', { all: 1 }); b.box('plain', null, -1.6, 3.77, 0, 1.2, 0.05, 1.2, '#4b4f53', { all: 1 });
      for (const k of [-1, 1]) { b.box(paintKey, null, -1.3, 3.5, k * 1.12, 6.4, 0.28, 0.05, '#ffffff', { all: 1 }); }
      // ヘッドライト（細長いLED）と下部スカート
      const L = dir > 0 ? 'head' : 'tail';
      for (const k of [-1, 1]) {
        b.box('gloss', new T.Matrix4().makeRotationY(-k * 0.5).setPosition(4.72, 0.98, k * 0.86), 0, 0, 0, 0.1, 0.24, 0.42, '#0d0e11', { all: 1 });
        b.box(L, new T.Matrix4().makeRotationY(-k * 0.5).setPosition(4.77, 0.98, k * 0.87), 0, 0.03, 0, 0.06, 0.08, 0.34, '#fff', { all: 1 });
        b.box('gloss', null, 3.0, 2.25, k * 1.46, 0.12, 0.3, 0.18, '#0d0e11', { all: 1 }); // 後方確認カメラ
      }
      // 運転室：デスク・計器・ワイパー
      b.box('plain', null, 3.5, 1.1, 0, 0.9, 0.62, 2.3, '#24272b', { all: 1 });
      for (const k of [-1, 1]) b.box('plain', new T.Matrix4().makeRotationZ(0.42).setPosition(3.45, 2.3, k * 1.13), 0, 0, 0, 0.12, 2.1, 0.12, '#17191c', { all: 1 });
      b.box('plain', null, 3.1, 3.12, 0, 0.5, 0.12, 2.4, '#17191c', { all: 1 });
      b.box('plain', new T.Matrix4().makeRotationZ(0.5).setPosition(3.12, 1.5, 0), 0, 0, 0, 0.42, 0.06, 1.7, '#33373c', { all: 1 });
      b.box('lamp', new T.Matrix4().makeRotationZ(0.5).setPosition(3.10, 1.55, 0.25), 0, 0, 0, 0.2, 0.02, 0.36, '#fff', { all: 1 });
      b.box('metal', null, 2.98, 1.6, -0.5, 0.06, 0.26, 0.06, '#c5c8cb', { all: 1 }); b.box('plain', null, 2.98, 1.74, -0.5, 0.09, 0.07, 0.2, '#0b0b0b', { all: 1 });
      b.build(inn);
      // 前面窓を縁取る内側ピラー（運転台視点でも見える）
      const dest = new T.Mesh(new T.PlaneGeometry(1.5, 0.23), destMats[dir]); dest.position.set(4.2, 2.98, 0); dest.rotation.set(0, Math.PI / 2, 0); dest.rotation.order = 'YXZ'; dest.rotation.x = -0.42; inn.add(dest);
      bogie(inn, -0.2);
      if (isHero && dir > 0) {
        headBeams(inn);
      }
    }
    { // C車
      const b = body(carC, -4.55, 4.55, [-2.4, 2.4]);
      b.flat('blob', null, 0, 0.05, 0, 11, 4.2, '#fff', 0, [[0, 0], [1, 0], [1, 1], [0, 1]]);
      for (const x of [-3, 3]) b.box('plain', null, x, 3.6, 0, 2.2, 0.3, 1.7, '#caced1', { all: 1 });
      for (const k of [-1, 1]) b.box(paintKey, null, 0, 3.5, k * 1.12, 9.0, 0.28, 0.05, '#ffffff', { all: 1 });
      // シングルアームパンタグラフ（架線高5.0m）
      b.box('metal', null, 0, 3.62, 0, 1.3, 0.08, 1.1, '#33373b', { all: 1 });
      b.cyl('metal', null, 0.05, 4.05, 0, 0.035, 0.035, 1.25, '#5a5f64', 6, [0, 0, 0.98]); b.cyl('metal', null, 0.05, 4.68, 0, 0.025, 0.025, 1.22, '#5a5f64', 6, [0, 0, -1.02]);
      b.box('metal', null, 0.58, 4.98, 0, 0.26, 0.05, 1.5, '#2c2f33', { all: 1 });
      b.build(carC); bogie(carC, 0);
    }
    bels.forEach(g => { const b = new Batch(); for (let i = -2; i <= 2; i++) b.box('plain', null, i * 0.13, 1.8, 0, 0.09, 3.0, W - 0.16 - (i & 1) * 0.1, i & 1 ? '#17181a' : '#232528', { all: 1 }); b.build(g); });

    }

    const jnt = new T.Vector3(), BOGIE_X = -1.25; // 端の車の台車位置（車体中心から）
    // 前後2点の弦で車体の向きを決める（急カーブで車体が折れて見える）
    const LT = (s, lat) => lat + Math.sign(lat) * isleOff(s); // 島式ホームの手前で線路どうしが離れる
    function put(g, s, half, lat, dir) {
      const a = sampleRoute(s - half, LT(s - half, lat)), c = sampleRoute(s + half, LT(s + half, lat));
      a.y += railUp(s - half); c.y += railUp(s + half); // 車輪はレールの頭面に乗る
      const dx = c.x - a.x, dy = c.y - a.y, dz = c.z - a.z;
      g.position.set((a.x + c.x) / 2, (a.y + c.y) / 2, (a.z + c.z) / 2);
      g.rotation.y = Math.atan2(-dz, dx) + (dir > 0 ? 0 : Math.PI); g.rotation.z = Math.atan2(dy, Math.hypot(dx, dz)) * dir;
    }
    function placeAt(s, dir = 1) {
      const lat = dir > 0 ? LANE_LRT_MAIN : LANE_LRT_OPP;
      if (!TRAIN3) { put(carC, s, 4, lat, dir); put(carA, s + dir * CARX, 4, lat, dir); put(carB, s - dir * CARX, 4, lat, dir); }
      else { // 各車1台車。中間車は台車の接線、両端の車は「中間車の端の関節」と「自分の台車」を結ぶ線に乗る
        put(carC, s, 1.6, lat, dir); carC.updateMatrix();
        for (const [g, q] of [[carA, 1], [carB, -1]]) {
          const J = jnt.set(q * CARX / 2, 0, 0).applyMatrix4(carC.matrix), sb = s + dir * q * (CARX + BOGIE_X), b = sampleRoute(sb, LT(sb, lat)), dx = b.x - J.x, dy = b.y + railUp(sb) - J.y, dz = b.z - J.z, L = Math.hypot(dx, dy, dz) || 1, h = CARX / 2;
          g.position.set(J.x + dx / L * h, J.y + dy / L * h, J.z + dz / L * h);
          g.rotation.y = Math.atan2(-dz * q, dx * q); g.rotation.z = Math.asin(clamp(dy * q / L, -1, 1));
        }
      }
      if (bend) bend(); else { put(bels[0], s + dir * 4.8, 0.8, lat, dir); put(bels[1], s - dir * 4.8, 0.8, lat, dir); }
      setDest(dir);
      return sampleRoute(s, LT(s, lat));
    }
    const all = [carA, carC, carB, ...bels];
    return { carA, carC, carB, wheels, doors, placeAt, show: v => all.forEach(g => { g.visible = v; }) };
  }
  await BOOT.step(0.52, '電車を組み立て中');
  const heroTrain = buildTram('paintHero', true);
  const oppTrain = buildTram('paintOpp', false);

  // =========================================================================
  // 5b. 車・人・木・家・畑などの部品（曲面で作り、離れたものは軽い形に替える）
  // =========================================================================
  // 格子状の点から、つながった曲面を作る。cls(i,j) が返す名前ごとに分けて返す（法線は全体で計算）
  function surf(P, cls, wrap) {
    const n = P.length, m = P[0].length, pos = [], idx = {}, all = [], id = (i, j) => i * m + (wrap ? j % m : j);
    P.forEach(row => row.forEach(p => pos.push(...p)));
    for (let i = 0; i < n - 1; i++) for (let j = 0; j < (wrap ? m : m - 1); j++) { const k = cls(i, j), q = [id(i, j), id(i, j + 1), id(i + 1, j + 1), id(i, j), id(i + 1, j + 1), id(i + 1, j)]; all.push(...q); if (k) (idx[k] = idx[k] || []).push(...q); }
    // 外向きかどうかを体積の符号で確かめる
    let v = 0; for (let t = 0; t < all.length; t += 3) { const [a, b, c] = [all[t] * 3, all[t + 1] * 3, all[t + 2] * 3]; v += pos[a] * (pos[b + 1] * pos[c + 2] - pos[b + 2] * pos[c + 1]) - pos[a + 1] * (pos[b] * pos[c + 2] - pos[b + 2] * pos[c]) + pos[a + 2] * (pos[b] * pos[c + 1] - pos[b + 1] * pos[c]); }
    if (v < 0) for (const L of [all, ...Object.values(idx)]) for (let t = 0; t < L.length; t += 3) [L[t + 1], L[t + 2]] = [L[t + 2], L[t + 1]];
    const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(pos, 3)); g.setIndex(all); g.computeVertexNormals();
    const N = g.attributes.normal.array, out = {};
    for (const k in idx) { const map = new Map(), pp = [], nn = [], ii = idx[k].map(a => { if (!map.has(a)) { map.set(a, pp.length / 3); pp.push(pos[a * 3], pos[a * 3 + 1], pos[a * 3 + 2]); nn.push(N[a * 3], N[a * 3 + 1], N[a * 3 + 2]); } return map.get(a); }); const h = new T.BufferGeometry(); h.setAttribute('position', new T.Float32BufferAttribute(pp, 3)); h.setAttribute('normal', new T.Float32BufferAttribute(nn, 3)); h.setIndex(ii); out[k] = h; }
    return out;
  }
  // 角の丸い輪を高さ方向に積む。L=[y, 後端x, 前端x, 半幅, 名前]
  function rings(L, M, ex, name) {
    const row = ([y, a, b, w]) => Array.from({ length: M }, (_, j) => { const t = (j + 0.5) / M * Math.PI * 2, c = Math.cos(t), s = Math.sin(t), f = Math.pow(Math.pow(Math.abs(c), ex) + Math.pow(Math.abs(s), ex), -1 / ex); return [(a + b) / 2 + c * f * (b - a) / 2, y, s * f * w]; });
    const P = L.map(row), f = L[0], e = L[L.length - 1], c = q => Array.from({ length: M }, () => [(q[1] + q[2]) / 2, q[0], 0]);
    return surf([c(f), ...P, c(e)], (i, j) => i === 0 ? L[0][4] : i === L.length ? e[4] : name ? name(L[i - 1][4], (j + 1) / M) : L[i - 1][4], true);
  }
  const lerpKeys = (K, x) => { let i = 0; while (i < K.length - 2 && K[i + 1][0] < x) i++; const t = clamp((x - K[i][0]) / (K[i + 1][0] - K[i][0]), 0, 1), q = t * t * (3 - 2 * t); return K[i][1] + (K[i + 1][1] - K[i][1]) * q; };
  // 車種：L=半長 W=半幅 T=ボンネット〜トランクの高さ C=キャビン[y,後,前,半幅]
  const CARS = {
    sedan: { L: 2.28, W: 0.88, wb: 1.36, r: 0.33, T: [[-2.28, 0.78], [-2.0, 0.98], [-1.2, 1.0], [1.0, 0.96], [1.9, 0.82], [2.28, 0.62]], C: [[0.93, -1.72, 1.12, 0.80], [1.0, -1.62, 0.98, 0.79], [1.33, -0.98, 0.32, 0.66], [1.40, -0.82, 0.12, 0.60], [1.44, -0.62, -0.1, 0.46]] },
    hatch: { L: 2.02, W: 0.85, wb: 1.26, r: 0.32, T: [[-2.02, 0.86], [-1.8, 1.02], [0.85, 0.98], [1.6, 0.86], [2.02, 0.62]], C: [[0.95, -1.88, 1.12, 0.78], [1.03, -1.86, 0.98, 0.77], [1.40, -1.62, 0.36, 0.66], [1.48, -1.5, 0.16, 0.60], [1.52, -1.25, -0.1, 0.46]] },
    suv: { L: 2.25, W: 0.92, wb: 1.36, r: 0.37, T: [[-2.25, 0.95], [-2.0, 1.12], [0.9, 1.1], [1.85, 1.0], [2.25, 0.72]], C: [[1.06, -2.1, 1.12, 0.85], [1.14, -2.06, 1.0, 0.84], [1.54, -1.8, 0.4, 0.73], [1.62, -1.65, 0.2, 0.67], [1.67, -1.4, -0.1, 0.5]] },
    van: { L: 2.35, W: 0.87, wb: 1.42, r: 0.33, T: [[-2.35, 0.98], [-2.15, 1.06], [1.45, 1.05], [2.05, 0.92], [2.35, 0.64]], C: [[1.0, -2.28, 1.72, 0.83], [1.08, -2.27, 1.6, 0.825], [1.66, -2.12, 0.92, 0.75], [1.76, -2.0, 0.72, 0.70], [1.81, -1.75, 0.4, 0.54]] },
    kei: { L: 1.70, W: 0.74, wb: 1.18, r: 0.29, T: [[-1.70, 0.92], [-1.6, 1.0], [0.95, 0.99], [1.45, 0.88], [1.70, 0.6]], C: [[0.95, -1.66, 1.2, 0.70], [1.03, -1.65, 1.1, 0.695], [1.60, -1.54, 0.7, 0.64], [1.70, -1.44, 0.54, 0.59], [1.75, -1.2, 0.26, 0.46]] }
  };
  function carGeo(kind, lod) {
    const D = CARS[kind], n = [26, 13, 7][lod], sec = lod === 2 ? [[0.94, 0], [1, 0.45], [0.9, 1], [0, 1.02]] : lod ? [[0.88, 0], [0.98, 0.14], [1, 0.5], [0.96, 0.86], [0.84, 1], [0, 1.03]] : [[0.86, 0], [0.95, 0.06], [0.985, 0.2], [1, 0.42], [1.0, 0.62], [0.985, 0.8], [0.95, 0.92], [0.88, 0.985], [0.7, 1.01], [0.36, 1.03], [0, 1.035]], P = [];
    for (let i = 0; i <= n; i++) {
      const t = -Math.cos(i / n * Math.PI), x = D.L * Math.sign(t) * Math.pow(Math.abs(t), 0.8), e = Math.abs(x) / D.L, yt = lerpKeys(D.T, x), yb = 0.24 + 0.14 * Math.pow(e, 10), w = D.W * (1 - 0.06 * e * e - 0.17 * Math.pow(e, 12)), h = yt - yb;
      const R = sec.map(([z, y]) => [x - Math.sign(x) * 0.10 * Math.pow(e, 14) * Math.abs(y - 0.45) * 2, yb + h * y * (1 - 0.05 * Math.pow(e, 10)), z * w]);
      P.push([...R, ...R.slice(0, -1).reverse().map(([a, b, c]) => [a, b, -c])]);
    }
    const cx = r => r.map(p => [p[0], 0.5, 0]), body = surf([cx(P[0]), ...P, cx(P[n])], () => 'body').body, M = [44, 24, 12][lod];
    const C = D.C.map((c, i) => [...c, i > 0 && i < 2 ? 'glass' : 'paint']);
    // 窓の柱は車体色で残す
    const cab = rings(C, M, 4.2, (k, t) => { if (k !== 'glass' || lod === 2) return k; const a = Math.abs(t - 0.5) * 2, q = 1 - a; return [0.125, 0.86, 0.44].some(v => Math.abs(q - v) < (lod ? 0.045 : 0.026)) ? 'paint' : 'glass'; });
    return { body, glass: cab.glass, paint: cab.paint, D };
  }
  const carCache = {}, carOf = (k, l) => carCache[k + l] || (carCache[k + l] = carGeo(k, l));
  const tireG = (() => { const p = [[0.6, -0.5], [0.94, -0.5], [1, -0.3], [1, 0.3], [0.94, 0.5], [0.6, 0.5]].map(([x, y]) => new T.Vector2(x, y)); return new T.LatheGeometry(p, 28).rotateX(Math.PI / 2); })();
  const CARK = ['sedan', 'van', 'kei', 'suv', 'hatch', 'kei', 'van'], ID4 = new T.Matrix4();
  const scaleM = (x, y, z, a, b, c) => new T.Matrix4().makeTranslation(x, y, z).scale(new T.Vector3(a, b, c));
  function wheelInto(b, M, x, z, r, lod) {
    const Q = m => M.clone().multiply(m);
    if (lod) { b.cyl('plain', M, x, r, z, r, r, 0.2, '#131416', lod === 2 ? 7 : 12, [Math.PI / 2, 0, 0]); if (lod < 2) b.cyl('metal', M, x, r, z, r * 0.62, r * 0.62, 0.215, '#aeb3b8', 10, [Math.PI / 2, 0, 0]); return; }
    b.geo('plain', Q(scaleM(x, r, z, r, r, 0.2)), tireG, '#141517'); b.cyl('metal', M, x, r, z, r * 0.66, r * 0.66, 0.15, '#5a5e63', 20, [Math.PI / 2, 0, 0]);
    for (let i = 0; i < 5; i++) b.box('metal', M.clone().multiply(new T.Matrix4().makeRotationZ(i * Math.PI * 0.4).setPosition(x, r, z)), r * 0.33, 0, 0, r * 0.62, r * 0.17, 0.185, '#c9cdd1', { all: 1 }); b.cyl('metal', M, x, r, z, r * 0.15, r * 0.15, 0.2, '#d9dcdf', 10, [Math.PI / 2, 0, 0]);
  }
  // 車1台。wheels=false のときは車輪を付けない（走る車は別に回す）
  function carInto(b, M, hex, kind = 'sedan', lod = 1, wheels = true, lamps = true) {
    M = M || ID4;
    if (CAR3 && lod < 2) { // GLB：車体＋車輪4つ
      const D = CARS[kind]; b.inst('Park_' + kind, M, hex); for (const x of [D.wb, -D.wb]) for (const z of [-1, 1]) b.inst('ParkWheel', M.clone().multiply(new T.Matrix4().makeRotationY(z > 0 ? 0 : Math.PI).setPosition(x, D.r, z * (D.W - 0.1)).scale(new T.Vector3(D.r, D.r, 0.2))));
      b.flat('blob', M, 0, 0.02, 0, D.L * 2.35, D.W * 2.9, '#fff', 0, [[0, 0], [1, 0], [1, 1], [0, 1]]); return;
    }
    const G = carOf(kind, lod), D = G.D, { L, W } = D;
    b.geo('gloss', M, G.body, hex); b.geo('gloss', M, G.paint, hex); if (G.glass) b.geo('gloss', M, G.glass, '#0f1418');
    if (wheels) for (const x of [D.wb, -D.wb]) for (const z of [-1, 1]) wheelInto(b, M, x, z * (W - 0.1), D.r, lod);
    b.flat('blob', M, 0, 0.02, 0, L * 2.35, W * 2.9, '#fff', 0, [[0, 0], [1, 0], [1, 1], [0, 1]]);
    if (lod === 2) return;
    for (const x of [D.wb, -D.wb]) for (const z of [-1, 1]) b.cyl('plain', M, x, D.r + 0.02, z * (W - 0.012), D.r + 0.055, D.r + 0.055, 0.03, '#0b0c0e', lod ? 12 : 26, [Math.PI / 2, 0, 0]);
    const yf = lerpKeys(D.T, L * 0.96), yr = lerpKeys(D.T, -L * 0.96);
    if (lamps) for (const z of [-1, 1]) {
      b.box('head', new T.Matrix4().makeRotationY(-z * 0.42).setPosition(L * 0.955, yf - 0.06, z * W * 0.7).premultiply(M), 0, 0, 0, 0.1, 0.1, 0.34, '#fff', { all: 1 });
      b.box('tail', new T.Matrix4().makeRotationY(z * 0.36).setPosition(-L * 0.965, yr - 0.1, z * W * 0.74).premultiply(M), 0, 0, 0, 0.09, 0.16, 0.26, '#fff', { all: 1 });
    }
    b.box('plain', M, L * 0.985, 0.46, 0, 0.06, 0.14, W * 1.05, '#14161a', { all: 1 }); b.box('plain', M, L * 0.996, 0.47, 0, 0.05, 0.11, 0.33, '#eef0ee', { all: 1 }); b.box('plain', M, -L * 0.996, 0.62, 0, 0.05, 0.13, 0.33, kind === 'kei' ? '#f0cf2e' : '#eef0ee', { all: 1 });
    if (lod) return;
    const yw = D.C[0][0];
    for (const z of [-1, 1]) { // ドアミラー、取っ手、ドアの筋、サイドモール
      b.geo('gloss', M.clone().multiply(scaleM(D.C[0][2] - 0.36, yw + 0.1, z * (W + 0.07), 0.09, 0.08, 0.12)), sphereG, hex);
      for (const x of [-0.72, 0.28]) { b.box('metal', M, x, yw - 0.1, z * (W + 0.004), 0.17, 0.03, 0.03, '#b9bdc1', { all: 1 }); b.box('plain', M, x + 0.62, yw - 0.32, z * (W - 0.003), 0.012, 0.5, 0.02, '#15171a', { all: 1 }); }
      b.box('plain', M, 0, 0.3, z * (W * 0.965), D.wb * 2 - 0.86, 0.09, 0.05, '#17191c', { all: 1 });
    }
    b.box('plain', new T.Matrix4().makeRotationZ(0.5).setPosition(D.C[0][2] - 0.12, yw + 0.07, 0.2).premultiply(M), 0, 0, 0, 0.02, 0.02, 0.6, '#0a0b0c', { all: 1 });
  }
  const busG = [0, 1].map(l => rings([[0.32, -5.2, 5.2, 1.2, 'dark'], [0.42, -5.24, 5.26, 1.23, 'low'], [1.42, -5.25, 5.28, 1.24, 'glass'], [2.62, -5.22, 5.18, 1.22, 'top'], [2.92, -5.18, 5.1, 1.19, 'top'], [3.04, -5.05, 4.95, 1.08, 'top'], [3.08, -4.8, 4.7, 0.9, 'top']], l ? 24 : 56, 14, (k, t) => k !== 'glass' ? k : (t * (l ? 12 : 28)) % (l ? 3 : 4) < 0.5 && Math.abs(Math.abs(t - 0.5) - 0.25) < 0.21 ? 'dark' : 'glass'));
  function busInto(b, M, lod = 0, c = ['#f4f2ec', '#1f7a4a']) {
    M = M || ID4; const G = busG[lod ? 1 : 0]; b.geo('gloss', M, G.low, c[0]); b.geo('gloss', M, G.top, c[0]); b.geo('gloss', M, G.glass, '#0f1418'); b.geo('plain', M, G.dark, '#15181b');
    for (const z of [-1, 1]) { b.box('gloss', M, 0, 0.95, z * 1.235, 9.6, 0.26, 0.03, c[1], { all: 1 }); b.box('head', M, 5.24, 0.78, z * 0.86, 0.08, 0.16, 0.34, '#fff', { all: 1 }); b.box('tail', M, -5.24, 0.95, z * 0.96, 0.06, 0.3, 0.2, '#fff', { all: 1 }); b.box('gloss', M, 5.42, 2.25, z * 1.32, 0.12, 0.42, 0.2, '#111', { all: 1 }); for (const x of [3.1, -2.9]) b.cyl('plain', M, x, 0.5, z * 1.23, 0.57, 0.57, 0.04, '#0b0c0e', 20, [Math.PI / 2, 0, 0]); }
    b.box('lamp', M, 5.2, 2.78, 0, 0.1, 0.24, 1.5, '#fff', { all: 1 }); b.box('plain', M, -0.6, 3.2, 0, 2.6, 0.24, 1.6, '#d9dbd9', { all: 1 });
    b.flat('blob', M, 0, 0.02, 0, 11.6, 3.7, '#fff', 0, [[0, 0], [1, 0], [1, 1], [0, 1]]);
  }
  const cabG = rings([[0.5, 0, 1.75, 0.98, 'low'], [1.35, 0, 1.78, 1.0, 'glass'], [2.0, 0, 1.52, 0.95, 'low'], [2.18, 0.05, 1.36, 0.88, 'low']], 28, 9), boxG = rings([[0, -0.5, 0.5, 0.5, 'a'], [0.02, -0.505, 0.505, 0.505, 'a'], [0.98, -0.505, 0.505, 0.505, 'a'], [1, -0.5, 0.5, 0.5, 'a']], 28, 24).a;
  // 小型トラック・大型トラック（len=荷台の長さ）
  function truckInto(b, M, hex, len = 3.6, wheels = true) {
    const k = len > 5 ? 1.22 : 1, S = M.clone().scale(new T.Vector3(k, k, k)), X = len / k / 2;
    const C = S.clone().multiply(new T.Matrix4().makeTranslation(X - 0.75, 0, 0)); b.geo('gloss', C, cabG.low, hex); b.geo('gloss', C, cabG.glass, '#0f1418');
    b.geo('gloss', S.clone().multiply(scaleM(-0.9, 0.85, 0, X * 2 + 0.1, 1.95, 2.06)), boxG, '#eceeee'); b.box('plain', S, -0.2, 0.68, 0, X * 2 + 1.4, 0.24, 0.9, '#1c1e21', { all: 1 });
    for (const z of [-1, 1]) { b.box('head', S, X + 1.02, 0.78, z * 0.74, 0.06, 0.16, 0.3, '#fff', { all: 1 }); b.box('tail', S, -X - 0.98, 0.78, z * 0.8, 0.05, 0.14, 0.3, '#fff', { all: 1 }); }
    if (wheels) for (const x of len > 5 ? [X + 0.3, -X + 0.5, -X - 0.3] : [X + 0.25, -X + 0.1]) for (const z of [-1, 1]) wheelInto(b, S, x, z * 0.84, 0.4, 1);
    b.flat('blob', S, 0, 0.02, 0, len / k + 3.6, 3, '#fff', 0, [[0, 0], [1, 0], [1, 1], [0, 1]]);
  }

  // --- 人：丸みのある胴・手足・頭と髪 ---
  const lathe = (P, n = 12) => new T.LatheGeometry(P.map(([r, y]) => new T.Vector2(Math.max(0.0001, r), y)), n);
  const BODY = [16, 8].map(n => ({
    torso: lathe([[0, -0.02], [0.8, 0], [0.98, 0.06], [0.94, 0.25], [0.88, 0.42], [0.97, 0.62], [1, 0.74], [0.95, 0.83], [0.80, 0.905], [0.55, 0.965], [0.33, 1.005], [0.25, 1.05], [0.24, 1.13], [0, 1.14]], n),
    skirt: lathe([[0, 0], [1.3, 0], [1.25, 0.06], [0.9, 0.7], [0.72, 1], [0, 1.02]], n),
    limb: lathe([[0, 0.03], [0.7, 0.02], [1, -0.05], [0.98, -0.3], [0.84, -0.52], [0.86, -0.6], [0.72, -0.92], [0.6, -1], [0, -1.01]], Math.max(6, n - 6)),
    ball: new T.SphereGeometry(1, n, Math.max(6, n - 4)), hair: new T.SphereGeometry(1, n, 9, 0, 6.2832, 0, 1.95)
  }));
  const LOOK = { top: ['#2f4358', '#a33b32', '#e9e5da', '#3f5f4b', '#c89b3c', '#23262c', '#7f8fa6', '#7b5a86', '#d98f6c', '#5b7f95', '#c9ced3', '#6b4a3a'], low: ['#23272f', '#39465a', '#5b5348', '#8a8172', '#1b1c20', '#4d5a48'], hair: ['#17130f', '#1f1814', '#2a1f18', '#4a3222', '#8d8a86'], skin: ['#e0b495', '#d3a585', '#c99772'] };
  const pick = (r, a) => a[r() * a.length | 0];
  function look(r) { const child = r() < 0.13; return { h: child ? 0.68 + r() * 0.12 : 0.93 + r() * 0.13, f: r() < 0.5, skirt: r() < 0.28, top: pick(r, LOOK.top), low: pick(r, LOOK.low), hair: pick(r, LOOK.hair), skin: pick(r, LOOK.skin), bag: r(), hat: r() < 0.12, long: r() < 0.5 }; }
  function trunk(b, M, o, lod) { // 胴と頭（腰より上）
    const G = BODY[lod], Q = m => M.clone().multiply(m), g = (k, geo, c) => b.geo(k, Q(geo[1]), geo[0], c), h = o.h, sk = o.f && o.skirt;
    g('plain', [G.torso, scaleM(0, 0.86 * h, 0, 0.125, 0.56 * h, o.f ? 0.172 : 0.2)], o.top);
    if (sk) g('plain', [G.skirt, scaleM(0, 0.48 * h, 0, 0.17, 0.44 * h, 0.2)], o.low); else g('plain', [G.ball, scaleM(0, 0.86 * h, 0, 0.115, 0.1, 0.165)], o.low);
    g('plain', [G.ball, scaleM(0.01, 1.565 * h, 0, 0.098, 0.128, 0.088)], o.skin); g('plain', [G.hair, new T.Matrix4().makeRotationZ(0.6).setPosition(-0.002, 1.582 * h, 0).multiply(scaleM(0, 0, 0, 0.115, 0.124, 0.103))], o.hair);
    if (o.f && o.long) g('plain', [G.ball, scaleM(-0.075, 1.47 * h, 0, 0.05, 0.16, 0.085)], o.hair);
    if (lod) return;
    g('plain', [G.ball, scaleM(0.105, 1.555 * h, 0, 0.018, 0.02, 0.014)], o.skin); for (const z of [-1, 1]) { g('plain', [G.ball, scaleM(0.096, 1.585 * h, z * 0.034, 0.008, 0.01, 0.012)], '#1b1512'); g('plain', [G.ball, scaleM(0, 1.56 * h, z * 0.09, 0.02, 0.03, 0.012)], o.skin); }
    if (o.hat) { b.cyl('plain', M, 0, 1.66 * h, 0, 0.09, 0.115, 0.1, o.low, 16); b.cyl('plain', M, 0.04, 1.62 * h, 0, 0.17, 0.17, 0.015, o.low, 16); }
    if (o.bag < 0.3) { const P = G.torso; b.geo('plain', Q(scaleM(-0.17, 0.95 * h, 0, 0.09, 0.42 * h, 0.15)), P, o.h < 0.85 ? '#a3242b' : '#26282e'); } else if (o.bag < 0.5) { b.box('plain', M, 0.02, 0.72 * h, 0.29, 0.26, 0.22, 0.09, '#6b4a30', { all: 1 }); }
  }
  function limbInto(b, M, x, y, z, r, len, tilt, hex, lod, spread = 0) { b.geo('plain', new T.Matrix4().makeRotationFromEuler(new T.Euler(spread, 0, tilt)).setPosition(x, y, z).multiply(scaleM(0, 0, 0, r, len, r)).premultiply(M), BODY[lod].limb, hex); }
  // 立っている人（区画にまとめて描く）
  function person(b, M, x, z, r, lod = 1) {
    const o = look(r), Q = M.clone().multiply(new T.Matrix4().makeTranslation(x, 0, z)), h = o.h, st = (r() - 0.5) * 0.16, bare = o.f && o.skirt;
    if (FOLKG) { // GLB の8人から選び、上着の色を替える
      const k = h < 0.85 ? 7 : Math.min(7, r() * 8 | 0), q = 0.955 + r() * 0.085, C4 = COATS[k >> 1], e = Q.elements; b.inst('Person_' + k, Q.clone().scale(new T.Vector3(q, q, q)), C4[Math.abs(Math.sin(e[12] * 7.1 + e[14] * 3.7) * 997 | 0) % C4.length]);
      for (const w of [1.15, 0.62]) b.flat('blob', Q, 0, 0.015, 0, w, w, '#fff', 0, [[0, 0], [1, 0], [1, 1], [0, 1]]); return;
    }
    trunk(b, Q, o, lod); for (const k of [-1, 1]) { limbInto(b, Q, 0, 0.86 * h, k * 0.085, bare ? 0.058 : 0.078, 0.82 * h, k * st, bare ? o.skin : o.low, lod); b.geo('plain', Q.clone().multiply(scaleM(0.045 + Math.sin(k * st) * 0.8 * h, 0.045, k * 0.085, 0.13, 0.05, 0.05)), BODY[lod].ball, '#191a1d'); limbInto(b, Q, 0, 1.36 * h, k * (o.f ? 0.165 : 0.192), 0.052, 0.6 * h, r() < 0.2 ? 0.9 : -k * st * 0.8, o.top, lod, -k * 0.08); }
    b.flat('blob', Q, 0, 0.015, 0, 0.95, 0.95, '#fff', 0, [[0, 0], [1, 0], [1, 1], [0, 1]]);
  }
  // 歩く人：股・膝・肩・肘が曲がる
  function walker(i) {
    if (FOLKG) { // GLB の骨入りモデル。骨は回転なしの姿勢で並ぶので、位置だけから組み直す
      const k = i % 4, P = FOLKG['Walk_' + 'ABCD'[k]].prims[0], g = new T.Group(), sh = new Batch(), B = {}, m = folkShader(MAT.folk.clone()), C4 = COATS[k]; for (const w of [1.15, 0.62]) sh.flat('blob', null, 0, 0.02, 0, w, w, '#fff', 0, [[0, 0], [1, 0], [1, 1], [0, 1]]); sh.build(g);
      m.skinning = true; m.color.copy(col(C4[(i >> 2) % C4.length])); const PARENT = { Chest: 'Hips', Head: 'Chest', UArmR: 'Chest', FArmR: 'UArmR', UArmL: 'Chest', FArmL: 'UArmL', ThighR: 'Hips', ShinR: 'ThighR', FootR: 'ShinR', ThighL: 'Hips', ShinL: 'ThighL', FootL: 'ShinL' };
      const bones = P.rig.map(q => { const b = B[q.name] = new T.Bone(); b.name = q.name; b.userData.p = q.pos; b.rotation.order = 'ZXY'; return b; }), mesh = new T.SkinnedMesh(P.g, m);
      bones.forEach(b => { const u = B[PARENT[b.name]]; b.position.copy(b.userData.p); if (u) { b.position.sub(u.userData.p); u.add(b); } else mesh.add(b); });
      const w = B.Hips.userData.p, d = (a, b) => a.userData.p.distanceTo(b.userData.p); mesh.updateMatrixWorld(true); mesh.bind(new T.Skeleton(bones)); mesh.castShadow = mesh.receiveShadow = true; mesh.frustumCulled = false; g.add(mesh);
      B.UArmR.rotation.x = 0.27; B.UArmL.rotation.x = -0.27; B.FArmR.rotation.x = -0.09; B.FArmL.rotation.x = 0.09;
      return { mesh: g, B, hy: w.y, l1: d(B.ThighR, B.ShinR), l2: d(B.ShinR, B.FootR), sw: [[0.45, 1], [1, 1], [0.35, 0.45], [0.9, 0.9]][k], legL: B.ThighL, legR: B.ThighR, kneeL: B.ShinL, kneeR: B.ShinR, armL: B.UArmL, armR: B.UArmR, elL: B.FArmL, elR: B.FArmR, h: [1, 1.005, 0.945, 0.93][k] };
    }
    const r = rng(i + 500), o = look(r), g = new T.Group(), b = new Batch(), h = o.h, bare = o.f && o.skirt; trunk(b, ID4, o, 0); b.flat('blob', null, 0, 0.02, 0, 1, 1, '#fff', 0, [[0, 0], [1, 0], [1, 1], [0, 1]]); b.build(g);
    const seg = (par, y, z, f) => { const q = new T.Group(), lb = new Batch(); q.position.set(0, y, z); f(lb); lb.build(q); par.add(q); return q; }, leg = z => { const a = seg(g, 0.86 * h, z, l => limbInto(l, ID4, 0, 0, 0, bare ? 0.06 : 0.082, 0.44 * h, 0, bare ? o.skin : o.low, 0)); const k = seg(a, -0.42 * h, 0, l => { limbInto(l, ID4, 0, 0.02, 0, bare ? 0.05 : 0.066, 0.42 * h, 0, bare ? o.skin : o.low, 0); l.geo('plain', scaleM(0.05, -0.4 * h, 0, 0.14, 0.048, 0.052), BODY[0].ball, '#1c1d21'); }); return [a, k]; };
    const arm = z => { const a = seg(g, 1.335 * h, z, l => limbInto(l, ID4, 0, 0, 0, 0.054, 0.3 * h, 0, o.top, 0)); const k = seg(a, -0.28 * h, 0, l => { limbInto(l, ID4, 0, 0.01, 0, 0.044, 0.27 * h, 0, o.top, 0); l.geo('plain', scaleM(0.005, -0.3 * h, 0, 0.034, 0.055, 0.026), BODY[0].ball, o.skin); }); return [a, k]; };
    const [legL, kneeL] = leg(-0.085), [legR, kneeR] = leg(0.085), w = o.f ? 0.168 : 0.197, [armL, elL] = arm(-w), [armR, elR] = arm(w); return { mesh: g, legL, legR, kneeL, kneeR, armL, armR, elL, elR, h };
  }
  function walkPose(p, a) { // a=歩調の位相
    const s = Math.sin(a), c = Math.cos(a);
    if (p.B) { // 腰のひねりと上下動を足し、支えている足の裏が必ず地面に付くよう高さを決める
      const B = p.B, A = 0.40, drop = [], fold = [-Math.max(0, c) * 0.80 - 0.09, -Math.max(0, -c) * 0.80 - 0.09], th = [s * A + 0.05, -s * A + 0.05];
      [['ThighL', 'ShinL'], ['ThighR', 'ShinR']].forEach(([u, v], i) => { B[u].rotation.z = th[i]; B[v].rotation.z = fold[i]; drop[i] = p.l1 * Math.cos(th[i]) + p.l2 * Math.cos(th[i] + fold[i]); });
      const wL = Math.max(0, Math.min(1, 0.5 + (drop[0] - drop[1]) * 14)); B.FootL.rotation.z = -(th[0] + fold[0]) * (0.35 + 0.62 * wL); B.FootR.rotation.z = -(th[1] + fold[1]) * (0.97 - 0.62 * wL);
      B.Hips.position.y = p.hy + Math.max(drop[0], drop[1]) - p.l1 - p.l2 + 0.006; B.Hips.rotation.y = -s * 0.09; B.Hips.rotation.x = c * 0.022; B.Chest.rotation.y = s * 0.17; B.Chest.rotation.x = -c * 0.026; B.Chest.rotation.z = -0.035; B.Head.rotation.y = -s * 0.07; B.Head.rotation.z = 0.02;
      B.UArmL.rotation.z = -s * 0.40 * p.sw[1] - 0.04; B.UArmR.rotation.z = s * 0.40 * p.sw[0] - 0.04; B.FArmL.rotation.z = (0.20 + Math.max(0, -s) * 0.34) * p.sw[1]; B.FArmR.rotation.z = (0.20 + Math.max(0, s) * 0.34) * p.sw[0]; return;
    } p.legL.rotation.z = s * 0.46; p.legR.rotation.z = -s * 0.46; p.kneeL.rotation.z = -Math.max(0, c) * 0.85 - 0.06; p.kneeR.rotation.z = -Math.max(0, -c) * 0.85 - 0.06;
    p.armL.rotation.z = -s * 0.42; p.armR.rotation.z = s * 0.42; p.elL.rotation.z = 0.28 + Math.max(0, -s) * 0.4; p.elR.rotation.z = 0.28 + Math.max(0, s) * 0.4;
  }

  // --- 木：樹種を増やし、遠い木は葉のかたまりを減らす ---
  function tree(b, M, x, z, h, r, kind, lod = 0, street = 0) {
    let burn = 124; if (!kind) { const q = r(); kind = q < 0.62 ? 'broad' : q < 0.76 ? 'zelkova' : q < 0.86 ? 'ginkgo' : q < 0.93 ? 'conifer' : 'cherry'; if (street && TREE3 && (kind === 'ginkgo' || kind === 'conifer')) { kind = 'zelkova'; burn = 96; } }
    const con = kind === 'conifer', cedar = kind === 'cedar', cone = con || cedar || kind === 'ginkgo', tone = pick(r, { broad: ['#ffffff', '#e6f0d8', '#cfdfbe', '#f4f2cf'], zelkova: ['#f0f4d0', '#dfe9b4', '#ffe9b8'], ginkgo: ['#fff3a8', '#f6f2b0', '#e9f0b0'], conifer: ['#a9c3a4', '#9ab79c', '#b9cfae'], cedar: ['#8fa98c', '#84a084', '#9fb497'], cherry: ['#e6f2c4', '#dbeab4', '#f0efc0'], shrub: ['#d9e8c4', '#c3d8ac', '#f0f0c8'] }[kind]);
    if (TREE3 && !lod && (kind === 'broad' || kind === 'zelkova' || kind === 'cherry')) { // GLB：近くは葉の多い形、遠くと林は軽い形
      for (let i = 0; i < burn; i++) r();
      const v = Math.abs(Math.sin(x * 12.9 + z * 7.3 + h * 3.1) * 977) % 1, q = h / 7, wd = kind === 'zelkova' ? 1.16 : kind === 'cherry' ? 1.1 : 1, ab = kind === 'cherry' ? 'C' : kind === 'zelkova' ? 'A' : v < 0.62 ? 'B' : 'A';
      const Q = M.clone().multiply(new T.Matrix4().makeRotationY(v * 6.283).setPosition(x, 0, z).scale(new T.Vector3(q * wd, q, q * wd)));
      if (b.woods) b.inst('Wood_' + ab, Q, tone); else { b.inst('Tree_' + ab, Q, tone); b.inst('TreeLow_' + ab, Q, tone); }
      b.flat('blob', M, x, 0.03, z, h * 0.7, h * 0.7, '#fff', 0, [[0, 0], [1, 0], [1, 1], [0, 1]]); return;
    }
    const shrub = kind === 'shrub', zel = kind === 'zelkova', y0 = shrub ? 0 : h * (cedar ? 0.26 : con ? 0.12 : 0.34), R = h * (shrub ? 0.6 : cedar ? 0.15 : con ? 0.24 : cone ? 0.22 : zel ? 0.4 : 0.30), n = shrub ? 7 : lod ? 7 : Q.tier === 'low' ? 13 : 24;
    if (!shrub) { b.cyl('plain', M, x, h * (cone ? 0.42 : 0.27), z, h * (cone ? 0.006 : 0.014), h * 0.024, h * (cone ? 0.84 : 0.54), cedar || con ? '#5d4030' : '#5a4a3b', lod ? 4 : 8); if (!lod && !cone) for (let i = 0; i < 4; i++) { const a = i * 1.6 + r(), t = 0.62; b.cyl('plain', M, x + Math.cos(a) * h * 0.075, h * 0.5, z + Math.sin(a) * h * 0.075, h * 0.005, h * 0.010, h * 0.24, '#5a4a3b', 5, [Math.sin(a) * t, 0, -Math.cos(a) * t]); } }
    const lb = b.buf('leaf'), c0 = C(tone); _m3.setFromMatrix4(M); const e = new T.Euler(), q = new T.Vector3();
    for (let i = 0; i < n; i++) {
      const u = n > 1 ? i / (n - 1) : 0, a = i * 2.4 + r(), rad = cone && !shrub ? R * (1.12 - u) : R * (0.25 + 0.75 * Math.sin(Math.PI * Math.min(1, u * 0.86 + 0.12))), cy = shrub ? h * (0.3 + 0.35 * u) : y0 + (h - y0 - R * 0.5) * u + R * 0.2;
      const cx = x + Math.cos(a) * rad * 0.62, cz = z + Math.sin(a) * rad * 0.62, sz = (cone && !shrub ? R * (0.72 - 0.36 * u) + h * 0.03 : shrub ? h * 0.5 : h * (0.17 + r() * 0.06)) * (lod ? 1.5 : 1), k = lb.k, sh = 0.5 + 0.5 * u;
      e.set(r() * 1.2 - 0.6, a + r(), r() * 6.28);
      for (const [p, w] of LEAFQ) {
        q.set(p * sz, w * sz, 0).applyEuler(e); b.vert(lb, M, cx + q.x, cy + q.y, cz + q.z, (p + 1) / 2, (w + 1) / 2, { r: c0.r * sh, g: c0.g * sh, b: c0.b * sh });
        _n.set(cx + q.x - x, (cy + q.y - h * 0.6) * 0.9 + h * 0.12, cz + q.z - z).applyMatrix3(_m3).normalize(); lb.n.push(_n.x, _n.y, _n.z);
      }
      lb.i.push(k, k + 1, k + 2, k, k + 2, k + 3);
    }
    if (!shrub) b.flat('blob', M, x, 0.03, z, h * 0.7, h * 0.7, '#fff', 0, [[0, 0], [1, 0], [1, 1], [0, 1]]);
  }
  const LEAFQ = [[-1, -1], [1, -1], [1, 1], [-1, 1]];
  // 草むら・花：葉の板を低く並べる
  function tuft(b, M, x, z, w, h, tone, r) {
    const lb = b.buf('tuft'), c = C(tone); w *= 1.25; for (const a of [r() * 3, r() * 3 + 1.5]) { const k = lb.k, dx = Math.cos(a) * w / 2, dz = Math.sin(a) * w / 2; for (const [p, q] of LEAFQ) { const s = q > 0 ? 1.22 : 0.58; b.vert(lb, M, x + dx * p, q > 0 ? h : -0.08, z + dz * p, (p + 1) / 2, q > 0 ? 1 : 0.02, { r: c.r * s, g: c.g * s, b: c.b * s }); lb.n.push(0, 1, 0); } lb.i.push(k, k + 1, k + 2, k, k + 2, k + 3); }
  }

  // --- 住宅：屋根の形・外壁・外構の組み合わせで変化をつける ---
  const ROOFC = ['#5b5f66', '#6d5146', '#474b52', '#7c6a58', '#3b4148', '#8a4f3c', '#4d5f5c'];
  function solar(b, M, x, y, z, w, d, tilt, k = 1) { const Q = new T.Matrix4().makeRotationX(k * tilt).setPosition(x, y, z).premultiply(M); b.box('gloss', Q, 0, 0.08, 0, w, 0.06, d, '#16233d', { all: 1 }); for (let i = 1; i < Math.round(w / 1.1); i++) b.box('metal', Q, -w / 2 + i * w / Math.round(w / 1.1), 0.115, 0, 0.03, 0.012, d, '#8d98a8', { all: 1 }); }
  let yard = 9; // 家の正面から歩道までの奥行き[m]。狭ければ玄関ひさしを縮め、塀・植木・車を歩道へ出さない
  function house(b, M, w, h, d, r, side, far) {
    const pg = clamp(yard / 1.6, 0.3, 1), open = yard > 3;
    far = far || (Q.tier === 'low' && r() < 0.6);
    const S = side, zf = S * d / 2, st = r(), rc = pick(r, ROOFC), wc = pick(r, ['#ffffff', '#efe2c8', '#dcd3c4', '#c7d2d3', '#e4cdb8', '#f7f3ea', '#cfc3b2', '#b9c0c0']), W = (k, x, y, z, a, c, e, hex, o) => b.box(k, M, x, y, z, a, c, e, hex, o);
    const gable = (cx, cz, a, c, y, t, hex, e = 0.55) => { const X = a / 2 + e, Z = c / 2 + e, dy = t * e / (c / 2), P = [[-X, y - dy, Z], [X, y - dy, Z], [X, y + t, 0], [-X, y + t, 0]], sh = p => p.map(([u, v, q]) => [cx + u, v, cz + q]); b.quad('plain', M, sh(P), hex); b.quad('plain', M, sh([[X, y - dy, -Z], [-X, y - dy, -Z], [-X, y + t, 0], [X, y + t, 0]]), hex); for (const s of [-1, 1]) { const g = [[s * a / 2, y - 0.02, s * c / 2], [s * a / 2, y - 0.02, -s * c / 2], [s * a / 2, y + t, 0], [s * a / 2, y + t, 0]]; b.quad('plain', M, sh(g), wc); b.box('plain', M, cx + s * X, y + t / 2 - dy / 2 - 0.02, cz, 0.05, 0.1, 0.1, hex, { all: 1 }); } b.quad('plain', M, sh([[-X, y - dy - 0.1, -Z], [X, y - dy - 0.1, -Z], [X, y - dy - 0.1, Z], [-X, y - dy - 0.1, Z]]), '#d8d3c8'); };
    const hip = (cx, cz, a, c, y, t, hex, e = 0.6) => { const X = a / 2 + e, Z = c / 2 + e, R = Math.max(0.2, X - Z), q = p => p.map(([u, v, o]) => [cx + u, v, cz + o]); b.quad('plain', M, q([[-X, y, Z], [X, y, Z], [R, y + t, 0], [-R, y + t, 0]]), hex); b.quad('plain', M, q([[X, y, -Z], [-X, y, -Z], [-R, y + t, 0], [R, y + t, 0]]), hex); b.quad('plain', M, q([[X, y, Z], [X, y, -Z], [R, y + t, 0], [R, y + t, 0]]), hex); b.quad('plain', M, q([[-X, y, -Z], [-X, y, Z], [-R, y + t, 0], [-R, y + t, 0]]), hex); b.quad('plain', M, q([[-X, y - 0.06, -Z], [X, y - 0.06, -Z], [X, y - 0.06, Z], [-X, y - 0.06, Z]]), '#d8d3c8'); };
    const U = { uvs: 1 / 13, top: '#9b9a95', floors: 1 };
    if (st < 0.30) { W('house', 0, h / 2, 0, w, h, d, wc, U); gable(0, 0, w, d, h, d * 0.26, rc); if (r() < 0.4) solar(b, M, 0, h + d * 0.13 + 0.03, S * d * 0.25, w * 0.72, d * 0.42, Math.atan(0.52), S); }
    else if (st < 0.52) { W('house', 0, h / 2, 0, w, h, d, wc, U); hip(0, 0, w, d, h, d * 0.28, rc); }
    else if (st < 0.70) { // 箱型のモダン住宅
      const c2 = pick(r, ['#3f444a', '#8b6a4c', '#e9e6de', '#5c6b70']), u = r() < 0.5 ? -1 : 1, H = h + 0.7; W('house', -u * w * 0.14, H / 2, 0, w * 0.72, H, d, wc, U); W('house', u * w * 0.3, h * 0.42, S * d * 0.06, w * 0.42, h * 0.84, d * 0.92, c2, U); W('plain', -u * w * 0.14, H + 0.05, 0, w * 0.74, 0.12, d + 0.12, '#dedfdc', { all: 1 }); W('plain', u * w * 0.3, h * 0.84 + 0.05, S * d * 0.06, w * 0.44, 0.12, d * 0.94, '#d2d3d0', { all: 1 }); if (r() < 0.35) solar(b, M, -u * w * 0.14, H + 0.3, 0, w * 0.6, d * 0.6, 0.17, S);
    } else if (st < 0.84) { // 片流れ屋根
      const t = d * 0.22; W('house', 0, h / 2, 0, w, h, d, wc, U); const X = w / 2 + 0.4, Z = d / 2 + 0.45, A = h, B = h + t; b.quad('plain', M, S > 0 ? [[-X, A, Z], [X, A, Z], [X, B, -Z], [-X, B, -Z]] : [[X, A, -Z], [-X, A, -Z], [-X, B, Z], [X, B, Z]], rc); for (const s of [-1, 1]) b.quad('plain', M, (s * S > 0 ? v => v : v => v.reverse())([[s * w / 2, A - 0.05, S * d / 2], [s * w / 2, A - 0.05, -S * d / 2], [s * w / 2, B - 0.1, -S * d / 2], [s * w / 2, A - 0.05, S * d / 2]]), wc); W('plain', 0, h + t / 2, -S * d / 2, w, t, 0.12, wc, { all: 1 }); if (r() < 0.6) solar(b, M, 0, h + t / 2 + 0.06, 0, w * 0.82, d * 0.8, Math.atan(t / d), S);
    } else { // 瓦屋根の和風住宅（平屋に小さな二階）
      const a = Math.min(3.2, h), k = '#3d4247'; W('house', 0, a / 2, 0, w, a, d, '#efe6d3', U); hip(0, 0, w, d, a, 1.5, k, 0.95); W('house', -w * 0.12, a + 1.6, 0, w * 0.5, 2.6, d * 0.6, '#efe6d3', U); gable(-w * 0.12, 0, w * 0.5, d * 0.6, a + 2.9, 1.2, k, 0.7); W('plain', 0, a * 0.42, zf + S * 0.02, w * 0.6, 1.8, 0.08, '#6f5238', { all: 1 }); W('glassPane', 0, a * 0.42, zf + S * 0.08, w * 0.56, 1.6, 0.03, '#fff', { all: 1 });
    }
    if (far) return;
    // 玄関・バルコニー・外構
    const ex = (r() < 0.5 ? -1 : 1) * w * 0.28; W('plain', ex, 1.05, zf + S * 0.05, 0.95, 2.1, 0.08, pick(r, ['#5b3a26', '#33383e', '#7a5a3a', '#8a2f2a']), { all: 1 }); W('plain', ex, 2.5, zf + S * 0.6 * pg, 2.1, 0.14, 1.3 * pg, '#d9d6cd', { all: 1 }); if (pg === 1) for (const k of [-0.9, 0.9]) W('plain', ex + k, 1.2, zf + S * 1.1, 0.11, 2.4, 0.11, '#d9d6cd', { all: 1 }); W('lamp', ex + 0.7, 2.0, zf + S * 0.08, 0.12, 0.2, 0.1, '#fff', { all: 1 }); W('plain', ex, 0.1, zf + S * 0.8 * pg, 1.7, 0.2, 1.2 * pg, '#b7b2a7');
    if (st < 0.7 && r() < 0.6) { W('plain', -ex * 0.7, 3.25, zf + S * 0.6, w * 0.42, 0.95, 1.1, pick(r, ['#ece9e1', '#6b5442', '#c9cdce']), { all: 1 }); }
    W('metal', w / 2 + 0.25, 0.4, -zf * 0.4, 0.32, 0.62, 0.8, '#dfe1e0', { all: 1 });
    const q = r(), f = zf + S * 2.6, W1 = open ? W : () => {}; if (q < 0.3) W1('plain', -ex * 0.5, 0.55, f, w * 0.62, 1.1, 0.14, pick(r, ['#c5c0b5', '#a9a49a', '#d9cdb8']), { all: 1 }); else if (q < 0.62) W1('plain', -ex * 0.5, 0.5, f, w * 0.62, 1.0, 0.55, pick(r, ['#4d6b35', '#456233', '#5d7a42'])); else if (q < 0.74) for (let i = 0; i < 6; i++) W1('metal', -w / 2 + i * w / 6, 0.5, f, 0.05, 1, 0.05, '#e8e8e4', { all: 1 }); W1('metal', ex + 1.1, 0.75, f, 0.22, 0.9, 0.16, '#8a3b30', { all: 1 });
    if (r() < 0.34) { const cx = ex > 0 ? -w * 0.3 : w * 0.3; const cc = [pick(r, CARCOL), pick(r, CARK)]; if (open) carInto(b, M.clone().multiply(new T.Matrix4().makeRotationY(Math.PI / 2 * -S).setPosition(cx, 0.01, zf + S * 2.9)), cc[0], cc[1], 2); if (r() < 0.4) { W1('metal', cx, 2.35, zf + S * 2.7, 2.7, 0.07, 4.6, '#9aa7ad', { all: 1 }); for (const k of [-1.2, 1.2]) W1('metal', cx + k, 1.17, zf + S * 4.6, 0.08, 2.34, 0.08, '#7f868a', { all: 1 }); } }
    else if (r() < 0.6) tree(open ? b : new Batch(), M, -ex, zf + S * 1.7, 1 + r() * 0.7, r, 'shrub');
  }
  const CARCOL = ['#eceeee', '#1b1f25', '#a8adb1', '#8d2320', '#23456f', '#e8e3d3', '#4d5b52', '#f3f3f1', '#5d6167', '#c7b79a', '#2e5f8a', '#7a1f2c'];

  // --- 畑・温室・農機など（20m角を1区画として置く） ---
  const tunnelG = (() => { const P = [], N = 9; for (const x of [-0.5, 0.5]) P.push(Array.from({ length: N }, (_, j) => { const t = j / (N - 1) * Math.PI; return [x, Math.sin(t), Math.cos(t)]; })); return surf(P, () => 'a').a; })();
  function greenhouse(b, M, x, z, L, w, h) { b.geo('glassPane', M.clone().multiply(scaleM(x, 0.05, z, L, h, w / 2)), tunnelG); for (const e of [-1, 0, 1]) { const Q = M.clone().multiply(new T.Matrix4().makeTranslation(x + e * L * 0.495, 0, z)); for (let j = 0; j < 8; j++) { const a = j / 8 * Math.PI, c = (j + 1) / 8 * Math.PI, p = [Math.cos(a) * w / 2, Math.sin(a) * h], q = [Math.cos(c) * w / 2, Math.sin(c) * h], l = Math.hypot(p[0] - q[0], p[1] - q[1]); b.box('metal', new T.Matrix4().makeRotationX(-Math.atan2(q[1] - p[1], q[0] - p[0])).setPosition(0, (p[1] + q[1]) / 2 + 0.05, (p[0] + q[0]) / 2).premultiply(Q), 0, 0, 0, 0.06, 0.05, l, '#dfe5e6', { all: 1 }); } } for (let i = -1; i < 2; i++) b.box('plain', M, x, 0.22, z + i * w * 0.27, L * 0.96, 0.4, w * 0.16, '#4f7d36'); }
  function crop(b, M, h, near, r) { // h=作物の種類(0..1) Mの原点=区画の中心、x方向がうね
    const row = (n, w, y, c, m = 'plain') => { for (let i = 0; i < n; i++) b.box(m, M, 0, y / 2 - 0.05, -10 + (i + 0.5) * 20 / n, 19.4, y, w, c); };
    if (!near) { if (h > 0.90) greenhouse(b, M, 0, 0, 18.5, 6, 2.7); return; }
    if (h < 0.20) for (let i = 0; i < 26; i++) tuft(b, M, -9.4 + (i % 13) * 1.55, i < 13 ? -4.5 : 4.5, 2.2, 0.75, i % 2 ? '#f3e58e' : '#e4db7c', r); // 稲
    else if (h < 0.36) { row(8, 0.85, 0.26, '#7d674c'); for (let i = 0; i < 36; i++) b.geo('plain', M.clone().multiply(scaleM(-9 + (i % 9) * 2.2, 0.32, -6.2 + (i / 9 | 0) * 5, 0.34, 0.22, 0.34)), sphereG, i % 3 ? '#86a75c' : '#9dbb6e'); } // キャベツ
    else if (h < 0.50) row(9, 0.75, 0.62, '#5f8a3c'); // 大豆
    else if (h < 0.60) { row(7, 1.0, 0.2, '#2a2b2c', 'gloss'); for (let i = 0; i < 28; i++) tuft(b, M, -9 + (i % 7) * 3, -8.4 + (i / 7 | 0) * 5.7, 0.7, 0.45, '#cfe59b', r); } // 黒マルチ
    else if (h < 0.68) for (const x of [-6, 0, 6]) for (const z of [-6, 0, 6]) { tree(b, M, x, z, 2.7, r, 'cherry', 1); } // 梨園
    else if (h < 0.76) for (let i = 0; i < 30; i++) tuft(b, M, -9 + (i % 10) * 2, -7 + (i / 10 | 0) * 7, 1.5, 1.9, i % 2 ? '#c3dd84' : '#a9c96c', r); // とうもろこし
    else if (h < 0.83) for (let i = 0; i < 5; i++) b.cyl('plain', M, -7 + i * 3.4, 0.55, ((i * 7) % 5) * 3 - 6, 0.6, 0.6, 1.2, '#d8c47c', 14, [Math.PI / 2, 0, i]); // わらロール
    else if (h > 0.90) for (const z of [-6.6, 0, 6.6]) greenhouse(b, M, 0, z, 18.5, 5.4, 2.6); // いちごの温室
    if (h > 0.2 && h < 0.24) { b.box('plain', M, 6, 0.9, 3, 0.07, 1.9, 0.07, '#7a5a3a', { all: 1 }); b.box('plain', M, 6, 1.3, 3, 0.07, 0.07, 1.5, '#7a5a3a', { all: 1 }); b.geo('plain', M.clone().multiply(scaleM(6, 1.25, 3, 0.16, 0.4, 0.3)), sphereG, '#b8443a'); b.geo('plain', M.clone().multiply(scaleM(6, 1.85, 3, 0.16, 0.18, 0.16)), sphereG, '#efe2c2'); b.cyl('plain', M, 6, 2.05, 3, 0.02, 0.36, 0.22, '#c9a55a', 14); } // かかし
    if (h > 0.485 && h < 0.5) tractor(b, M, 4, 0);
  }
  function tractor(b, M, x, z) { const Q = M.clone().multiply(new T.Matrix4().makeTranslation(x, 0, z)); b.geo('gloss', Q.clone().multiply(scaleM(0.75, 0.62, 0, 1.6, 0.72, 0.72)), boxG, '#c8322b'); b.box('gloss', Q, -0.6, 0.95, 0, 1.2, 0.5, 1.2, '#c8322b', { all: 1 }); for (const e of [-0.5, 0.5]) for (const k of [-1.1, 0]) b.box('metal', Q, k, 1.75, e, 0.06, 1.3, 0.06, '#222', { all: 1 }); b.box('gloss', Q, -0.55, 2.4, 0, 1.5, 0.08, 1.3, '#e8e6de', { all: 1 }); for (const e of [-1, 1]) { wheelInto(b, Q, -0.7, e * 0.75, 0.68, 1); wheelInto(b, Q, 1.2, e * 0.55, 0.4, 1); } }
  function vending(b, M, x, z, rot, r) { const Q = M.clone().multiply(new T.Matrix4().makeRotationY(rot).setPosition(x, 0, z)); b.box('gloss', Q, 0, 0.92, 0, 1.05, 1.84, 0.74, pick(r, ['#c8232b', '#f2f3f3', '#1d5fae']), { all: 1 }); b.box('lamp', Q, -0.08, 1.3, 0.375, 0.8, 0.78, 0.02, '#fff', { all: 1 }); for (let i = 0; i < 10; i++) b.box('gloss', Q, -0.4 + (i % 5) * 0.16, 1.15 + (i / 5 | 0) * 0.34, 0.395, 0.09, 0.2, 0.03, LOOK.top[i], { all: 1 }); b.box('plain', Q, 0, 0.35, 0.375, 0.7, 0.22, 0.03, '#17191c', { all: 1 }); }
  // 沿道の小物：ベンチ、花壇、バス停、ポスト、消火栓標識
  function streetItem(b, M, r) {
    const q = r();
    if (q < 0.24) { b.box('plain', M, 0, 0.45, 0, 1.7, 0.07, 0.45, '#9b7148', { all: 1 }); for (const x of [-0.7, 0.7]) b.box('metal', M, x, 0.22, 0, 0.07, 0.44, 0.4, '#33363a', { all: 1 }); }
    else if (q < 0.55) { b.box('plain', M, 0, 0.22, 0, 1.9, 0.44, 0.6, '#b9a48b', { all: 1 }); for (let i = 0; i < 6; i++) b.geo('plain', M.clone().multiply(scaleM(-0.75 + i * 0.3, 0.52, (i % 2) * 0.2 - 0.1, 0.17, 0.15, 0.17)), sphereG, ['#d8455a', '#f2c23a', '#6d9a48', '#f0f0ea', '#8a62b0', '#6d9a48'][i]); }
    else if (q < 0.7) vending(b, M, 0, 0, 0, r);
    else if (q < 0.8) { b.cyl('gloss', M, 0, 0.55, 0, 0.07, 0.09, 1.1, '#c8232b', 10); b.geo('gloss', M.clone().multiply(scaleM(0, 1.0, 0, 0.5, 0.6, 0.42)), boxG, '#c8232b'); }
    else if (q < 0.9) { b.cyl('metal', M, 0, 1.2, 0, 0.035, 0.035, 2.4, '#c5c9cc', 8); b.cyl('gloss', M, 0, 2.3, 0, 0.3, 0.3, 0.04, '#f2f3f3', 20, [Math.PI / 2, 0, 0]); b.box('gloss', M, 0, 1.5, 0, 0.42, 0.7, 0.05, '#e9ebeb', { all: 1 }); }
    else if (KIND.EG_Bikes) b.inst('EG_Bikes', M);
    else for (let i = 0; i < 3; i++) { const Q = M.clone().multiply(new T.Matrix4().makeRotationY(1.35).setPosition(i * 0.6 - 0.6, 0, 0)); for (const x of [-0.52, 0.52]) b.cyl('plain', Q, x, 0.33, 0, 0.33, 0.33, 0.035, '#1a1b1d', 14, [Math.PI / 2, 0, 0]); b.box('metal', Q, 0, 0.62, 0, 0.8, 0.04, 0.04, ['#2f5f9a', '#b8bcc0', '#a33b32'][i], { all: 1 }); b.box('metal', Q, 0.45, 0.95, 0, 0.05, 0.05, 0.5, '#c5c9cc', { all: 1 }); b.box('plain', Q, -0.3, 0.88, 0, 0.24, 0.06, 0.14, '#1a1b1d', { all: 1 }); }
  }

  // =========================================================================
  // 6. 宇都宮の街：200mごとの区画を近づいたら生成し、離れたら破棄する
  // =========================================================================
  await BOOT.step(0.60, '沿線の部品を並べています');
  const worldGroup = new T.Group(); scene.add(worldGroup);
  const frame = (s, lat = 0, y = 0, ground = false, rot = 0) => {
    const p = sampleRoute(s, lat);
    return new T.Matrix4().makeRotationY(p.heading + rot).setPosition(p.x, (ground ? terrainY(clamp(s, -WEST, ROUTE_LEN)) : p.y) + y, p.z);
  };
  // 坂に沿って傾けた frame。路面の標示やホームなど、長さのあるものに使う
  const slopeF = (s, lat = 0, y = 0, h = 2.5) => { const M = frame(s, lat, y), g = (surfY(s + h, lat) - surfY(s - h, lat)) / (2 * h); if (Math.abs(g) > 1e-4) { M.elements[13] += (surfY(s + h, lat) + surfY(s - h, lat)) / 2 - surfY(s, lat); M.multiply(new T.Matrix4().makeRotationZ(Math.atan(g))); } return M; };
  const ID = new T.Matrix4();
  const WHITE = '#e9e9e4', YEL = '#e3b51c', CURB = '#bdbcb6', POLE = '#4b4137';

  // 信号のある交差点（出発直後のカーブ手前にも1基）
  const signals = [];
  signals.push({ s: 77, half: 10, only: 1, cross: false }); // 駅東口の急カーブの手前（専用軌道）
  for (const s of [168, 430, 830, 1530, 1890, 2130, 2490, 2772, 3130]) signals.push({ s, half: 12, cross: true });
  // 清原から先は実際の信号交差点。side=道路のわきを走る区間（車用信号の柱の横位置を前後それぞれ持つ）
  for (const s of [7324, 7938]) signals.push({ s, half: s > 7900 ? 13 : 9, cross: true, side: { 1: 4.9, '-1': -15.8 } });
  for (const s of [8228, 9005]) signals.push({ s, half: 13, cross: true, side: { 1: s > 8300 ? -33.5 : 4.9, '-1': 7.3 } });
  for (const s of [10657, 11174, 11692, 12051, 12400]) signals.push({ s, half: 12, cross: true });
  signals.push({ s: 12890, half: 18, cross: false }); signals.push({ s: 13737, half: 12, cross: true });
  // 西側：停留場の交差点と、その間の信号交差点
  if (WD) { const X = Object.values(WD.x); for (const u of [...X, 1171, 2370, 2631, 3030, 3569, 4079, 4509, 5081, 6105, 6426, 7234, 7677, 7945, 8326]) signals.push({ s: -u, half: 12, cross: true }); }
  // lrt=併用軌道の軌道用灯器（黄矢印で進行）。それ以外は専用軌道の鉄道信号（青・黄・赤）
  signals.forEach((g, i) => Object.assign(g, { off: i === 0 ? 0 : i * 9.7, lrt: isStreet(g.s), isRed: false, isYellow: false, carGo: true, ph: 'A', warned: false, speedWarned: false }));
  // 右折分離の周期（秒）。A 直進・左折＋電車  B 黄（電車の矢印は消灯）  C 右折矢印  X 右折の黄  D 交差道路  E 交差道路の黄と全赤
  const PHASE = [['A', 26], ['B', 5], ['C', 8], ['X', 2], ['D', 10], ['E', 3]], CYCLE = PHASE.reduce((t, p) => t + p[1], 0), SIGT = { hold: null };
  function phaseAt(g, t) { let q = SIGT.hold ? PHASE.slice(0, PHASE.findIndex(p => p[0] === SIGT.hold)).reduce((a, p) => a + p[1], 0) + 1.5 : (t + g.off) % CYCLE; const lt = q; for (const [k, d] of PHASE) { if (q < d) return [k, d - q, k < 'C' ? d - q : CYCLE - lt]; q -= d; } return ['E', 0, 0]; }
  const crossings = signals.filter(g => g.cross && !g.side).map(g => g.s);
  const nearCross = (s, m = 11) => crossings.some(c => Math.abs(c - s) < m);
  const nearStation = (s, m) => STATIONS.some(t => t.sd.some(q => Math.abs(q - s) < m));
  // 線路と車道の間（中央寄り 3.5〜5.6m）の使い道：ホーム＋スロープ、または手前側の右折車線
  const PLAT = { '-1': [], 1: [] }, BAY = [];
  STATIONS.forEach(st => {
    const [d, u] = st.sd, c = d - u > 60 && d - u < 140 ? crossings.find(q => q > u && q < d) : 0; if (c) st.x = c; // x=はさんでいる交差点
    const L = st.code === '01' ? 18 : 15.5; PLAT[-1].push(c ? [c + 11.2, d + L + 0.6] : [d - L - 3.4, d + L + 3.4]); PLAT[1].push(c ? [u - L - 0.6, c - 11.2] : [u - L - 3.4, u + L + 3.4]);
  });
  for (const c of crossings) for (const k of [-1, 1]) { const a = k < 0 ? c - 46 : c + 12.6, z = k < 0 ? c - 12.6 : c + 46; if ((a > 124 || z < -860) && isStreet(a) && isStreet(z) && !inOver(a) && !inOver(z) && z < TRACK_END && ![0, 0.25, 0.5, 0.75, 1].some(f => { const q = a - 20 + (z - a + 40) * f; return q < 0 && Math.abs(deckY(q)) > 0.25; }) && !PLAT[k].some(([p, q]) => p < z && q > a)) BAY.push({ c, k, a, z }); }
  const midUse = (s, k, m) => PLAT[k].some(([p, q]) => s > p - m && s < q + m) || BAY.some(b => b.k === k && s > b.a - m && s < b.z + m);
  // 範囲[a,b]から交差点を抜いた区間
  const cutRange = (a, b, half) => { let out = [[a, b]]; crossings.forEach(c => { out = out.flatMap(([p, q]) => c + half <= p || c - half >= q ? [[p, q]] : [[p, c - half], [c + half, q]].filter(r => r[1] - r[0] > 0.4)); }); return out; };

  // --- 小物 ---
  const cellH = i => { const X = (i % 4) / 4, Y = 1 - ((i >> 2) + 1) / 4; return [[X, Y], [X + 0.25, Y], [X + 0.25, Y + 0.25], [X, Y + 0.25]]; };
  const cellV = i => [[i / 16, 0], [(i + 1) / 16, 0], [(i + 1) / 16, 1], [i / 16, 1]];

  // --- 建物。M の原点=敷地中央, side=道路の向き(+1ならz+側が道路) ---
  function building(b, M, w, h, d, kind, r, side, shop) {
    b.flat('under', M, 0, 0.03, 0, w + 2.4, d + 2.4, '#fff', 0, [[0, 0], [1, 0], [1, 1], [0, 1]]); // 壁ぎわの接地影
    if (kind === 'house') { if (!shop) return house(b, M, w, h, d, r, side, false); kind = 'plain'; h = 7.4; }
    if (kind === 'apart' && r() < 0.38) kind = 'brick'; else if (kind === 'office' && r() < 0.5) kind = r() < 0.55 ? 'ribbon' : 'panel';
    const tint = { apart: ['#ffffff', '#efe3d2', '#d9c4ac', '#e3e6e8', '#c9a58a'], hotel: ['#f4ead8', '#d8d4cc', '#b98f72', '#ffffff'], office: ['#ffffff', '#dfe3e4', '#cdbfae', '#b7a18c'], glass: ['#ffffff', '#e4f1f6'], house: ['#ffffff', '#efe2c8', '#dcd3c4', '#c7d2d3', '#e4cdb8'], factory: ['#ffffff', '#dfe8ec', '#ece6d4'], brick: ['#ffffff', '#e8cdb6', '#cdb2a0', '#d9d9d4', '#b98f72'], ribbon: ['#ffffff', '#e4ddd0', '#c9d3d8'], panel: ['#ffffff', '#e2e6e6', '#d6cfc2', '#8f979c'], plain: ['#efe9dc', '#d9d3c7', '#c7d2d3', '#e4cdb8'], louver: ['#ffffff'] }[kind];
    const c = tint[r() * tint.length | 0], z1 = side * d / 2, base = shop ? 3.8 : 0;
    b.box(kind, M, 0, base + (h - base) / 2, 0, w, h - base, d, c, { uvs: 1 / 13, top: '#9b9a95' });
    if (shop) { // 1階店舗：ガラス、庇、看板
      b.box('plain', M, 0, base / 2, 0, w - 0.3, base, d - 0.5, '#8d867c');
      for (const e of [-1, 1]) b.box('plain', M, e * (w / 2 - 0.25), 1.6, z1 - side * 0.12, 0.5, 3.2, 0.3, '#b9b2a6', { all: 1 }); b.box('plain', M, 0, 3.3, z1 - side * 0.10, w, 0.75, 0.3, pick(r, ['#4b4640', '#d9d3c6', '#2f3a45', '#7b2f27', '#38543f']), { all: 1 });
      b.box('plain', M, 0, base - 0.05, z1 + side * 0.35, w, 0.22, 1.1, '#d9d6cd', { all: 1 });
      const n = Math.max(1, Math.floor(w / 6.5));
      for (let i = 0; i < n; i++) { const k = r() * 16 | 0, X = (i - (n - 1) / 2) * (w / n); b.box('sign', M, X, base - 0.65, z1 + side * 0.16, Math.min(2.7, w / n - 1), 1.15, 0.12, '#fff', { cell: cellH(k), all: 1 }); storefront(b, M, w / n - (n > 1 ? 0.3 : 1.0), 0.08, 2.95, z1 - side * 0.10, side, r, SIGNCAT[k], X); if (i) b.box('plain', M, X - w / n / 2, 1.6, z1 - side * 0.12, 0.36, 3.2, 0.3, '#b9b2a6', { all: 1 }); }
      if (r() < 0.6 && h > 12) b.box('vsign', M, (r() < 0.5 ? -1 : 1) * (w / 2 - 0.5), 9.2, z1 + side * 0.7, 0.28, 6.4, 1.0, '#fff', { cell: cellV(r() * 16 | 0), all: 1 });
    }
    if (kind === 'house') { // 寄棟風の屋根
      const rc = ['#5b5f66', '#6d5146', '#474b52', '#7c6a58'][r() * 4 | 0], e = 0.6, hw = w / 2 + e, hd = d / 2 + e, y = h, t = h + d * 0.28, rx = Math.max(0.2, hw - hd);
      b.quad('plain', M, [[-hw, y, hd], [hw, y, hd], [rx, t, 0], [-rx, t, 0]], rc); b.quad('plain', M, [[hw, y, -hd], [-hw, y, -hd], [-rx, t, 0], [rx, t, 0]], rc);
      b.quad('plain', M, [[hw, y, hd], [hw, y, -hd], [rx, t, 0], [rx, t, 0]], rc); b.quad('plain', M, [[-hw, y, -hd], [-hw, y, hd], [-rx, t, 0], [-rx, t, 0]], rc);
      return;
    }
    if (kind === 'plain') for (const x of [-0.3, 0, 0.3]) { b.box('gloss', M, x * w, 5.6, z1 + side * 0.02, w * 0.2, 1.3, 0.1, '#33424d', { all: 1 }); b.box('plain', M, x * w, 4.86, z1 + side * 0.08, w * 0.22, 0.12, 0.18, '#f0eee8', { all: 1 }); }
    if (h > 26 && w > 13 && r() < 0.35 && !PLT) { b.box(kind, M, -w * 0.08, h + 3.3, -side * d * 0.1, w * 0.7, 6.5, d * 0.66, c, { uvs: 1 / 13, top: '#9b9a95' }); for (let i = 0; i < 4; i++) b.box('plain', M, -w / 2 + 1.4 + i * w * 0.24, h + 0.85, z1 - side * 1.1, w * 0.15, 0.7, 0.8, '#4d6b35', { all: 1 }); }
    if (h > 11 && h < 34 && r() < 0.3) { const e = w / 2 + 0.9; for (let f = 0; f < Math.floor((h - 1) / 3.25); f++) { b.box('metal', M, e, f * 3.25 + 3.25, 0, 1.7, 0.14, 4.6, '#a9aeb1', { all: 1 }); b.box('metal', new T.Matrix4().makeRotationX(f % 2 ? 0.66 : -0.66).setPosition(e, f * 3.25 + 1.65, 0).premultiply(M), 0, 0, 0, 1.2, 0.12, 4.9, '#8c9296', { all: 1 }); b.box('metal', M, e + 0.82, f * 3.25 + 3.8, 0, 0.05, 1.1, 4.6, '#c3c8ca', { all: 1 }); } } // 外階段
    if (h > 18 && r() < 0.4) { b.cyl('metal', M, w * 0.3, h + 4.5, 0, 0.05, 0.08, 7, '#c9cccd', 6); for (const y of [5, 6, 7]) b.box('metal', M, w * 0.3, h + y, 0, 1.6 - (y - 5) * 0.4, 0.05, 0.05, '#c9cccd', { all: 1 }); }
    if (kind === 'apart') for (let f = 1; f * 3.25 + base < h - 1; f++) b.box('plain', M, 0, base + f * 3.25 + 0.4, z1 + side * 0.55, w - 0.3, 0.95, 1.1, c, { all: 1 });
    if (shop && h > 9) { // 通りに面した壁の凹凸：柱型・階の見切り・雨どい・室外機
      const nf = Math.min(16, Math.floor((h - base) / 3.25)), dk = '#' + col(c).multiplyScalar(0.80).getHexString();
      if (kind === 'office' || kind === 'ribbon' || kind === 'panel' || kind === 'hotel') for (let f = 0; f <= nf; f++) b.box('plain', M, 0, base + f * 3.25 + 0.05, z1 + side * 0.07, w + 0.1, 0.16, 0.20, c, { all: 1 });
      if (kind === 'hotel' || kind === 'brick' || kind === 'office') { const m = Math.max(2, Math.round(w / 6.5)); for (let i = 0; i <= m; i++) b.box('plain', M, -w / 2 + 0.2 + i * (w - 0.4) / m, base + (h - base) / 2, z1 + side * 0.10, 0.42, h - base, 0.28, kind === 'brick' ? dk : c); }
      const px = (r() < 0.5 ? -1 : 1) * (w / 2 - 0.62); b.cyl('metal', M, px, (h + base) / 2, z1 + side * 0.20, 0.055, 0.055, h - base, '#8f9294', 6);
      if (kind === 'brick' || kind === 'plain' || kind === 'panel') for (let f = 1; f < nf; f++) for (const e of [-1, 1]) if (r() < 0.42) { const X = e * w * (0.18 + r() * 0.16), Y = base + f * 3.25 + 0.62; b.box('plain', M, X, Y, z1 + side * 0.24, 0.82, 0.58, 0.34, '#dcdcd6', { all: 1 }); b.box('gloss', M, X - 0.1, Y, z1 + side * 0.415, 0.46, 0.44, 0.02, '#4a4e50', { all: 1 }); b.box('metal', M, X, Y - 0.33, z1 + side * 0.24, 0.9, 0.05, 0.40, '#77797a', { all: 1 }); }
    }
    // パラペット・塔屋・室外機・受水槽
    b.box('plain', M, 0, h + 0.35, z1 - side * 0.15, w, 0.7, 0.3, c); b.box('plain', M, 0, h + 0.35, -z1 + side * 0.15, w, 0.7, 0.3, c);
    for (const k of [-1, 1]) b.box('plain', M, k * (w / 2 - 0.15), h + 0.35, 0, 0.3, 0.7, d - 0.6, c);
    if (w > 9 && kind !== 'factory') {
      b.box('plain', M, w * 0.22, h + 1.5, -side * d * 0.12, 4.2, 3, 4, '#cfccc4');
      if (r() < 0.6) b.cyl('plain', M, -w * 0.24, h + 1.5, 0, 1.1, 1.1, 2, '#dfe3e4', 10);
      for (let i = 0; i < 3; i++) b.box('metal', M, -w * 0.1 + i * 1.6, h + 0.55, side * d * 0.2, 1.1, 1.1, 0.9, '#b7babb');
      if (h > 22 && r() < 0.4) b.box('sign', M, 0, h + 2.4, z1 - side * 0.6, Math.min(w * 0.6, 6.8), 3.4, 0.4, '#fff', { cell: cellH(r() * 16 | 0), all: 1 });
    }
    return { kind, c };
  }
  // 沿道の1列目：近くでは Blender の建物キット（1階・基準階×n・屋上）、遠くでは上の軽い箱。高さと色はそろえる
  // bays は build_buildings.py の BAYS と同じ（店先の開口。奥のガラスはゲーム側の店内の絵を張る）
  const HERO = { A: { w: 15, d: 13, bays: [[-7.1, -0.7], [2.95, 7.1]] }, B: { w: 18, d: 15, bays: [[-8.5, -2.2], [2.2, 8.5]] }, C: { w: 16, d: 14, bays: [[-7.5, 1.9]] }, D: { w: 12, d: 13, bays: [[-5.5, 2.3]] } };
  const HTINT = { A: ['#ffffff', '#efd9bd', '#d9b594', '#c99a78', '#d8dadb', '#e9e3d3'], B: ['#ffffff', '#e9e6de', '#d5d9da', '#cdbfa9', '#b9a48c'], C: ['#d2a688', '#b98f72', '#efe2cf', '#9c7a66', '#dcd8d0'], D: ['#ffffff', '#dfe4e6', '#cfd4d3', '#e6dccb', '#8f979c'] };
  function hero(b, M, w, h, d, kind, side, shop) {
    const e = M.elements, r = rng(Math.abs(Math.round(e[12] * 7.3 + e[14] * 13.1)) + 17); let k = { apart: 'A', brick: 'A', hotel: 'C', glass: 'D', panel: 'D', plain: 'D' }[kind] || 'B';
    if (w > 19.5) k = k === 'C' ? 'C' : 'B'; else if (w < 11.5) k = 'D'; else if (k === 'B' && w < 14) k = 'D'; else if (k === 'D' && w > 15.5) k = 'B';
    const H = HERO[k], n = Math.max(1, Math.round((h - 4) / 3.25)), c = pick(r, HTINT[k]), Q = M.clone().multiply(new T.Matrix4().makeRotationY(side > 0 ? 0 : Math.PI)).multiply(new T.Matrix4().makeTranslation(0, 0, d / 2)).multiply(new T.Matrix4().makeScale(w / H.w, 1, d / H.d)), at = y => Q.clone().multiply(new T.Matrix4().makeTranslation(0, y, 0));
    b.flat('under', M, 0, 0.03, 0, w + 2.4, d + 2.4, '#fff', 0, [[0, 0], [1, 0], [1, 1], [0, 1]]); b.inst(k + '_Base', Q, c); for (let f = 0; f < n; f++) b.inst(k + '_Floor', at(4 + f * 3.25), c); b.inst(k + '_Roof', at(4 + n * 3.25), c);
    H.bays.forEach(([p, q], i) => { const s = k === 'C' ? 12 : r() * 16 | 0, X = (p + q) / 2, W = q - p; storefront(b, Q, W, 0.12, 2.98, -0.55, 1, r, shop ? SIGNCAT[s] : 7, X); if (shop) b.box('sign', Q, i ? X + W * 0.1 : X - W * 0.12, 3.47, 0.15, Math.min(2.4, W * 0.5), 0.74, 0.1, '#fff', { cell: cellH(s), all: 1 }); });
    if (shop && n > 2 && r() < 0.55) { const X = (r() < 0.5 ? -1 : 1) * (H.w / 2 - 0.35); b.box('vsign', Q, X, 8.4, 0.72, 0.26, 5.6, 0.92, '#fff', { cell: cellV(r() * 16 | 0), all: 1 }); for (const y of [6.2, 10.6]) b.box('metal', Q, X, y, 0.13, 0.08, 0.08, 0.3, '#55585a', { all: 1 }); }
  }
  function front(b, M, w, h, d, kind, r, side, shop) {
    if (!HERO3 || !b.hb || kind === 'factory' || (kind === 'house' && !shop)) return building(b, M, w, h, d, kind, r, side, shop);
    const R = building(b.lb, M, w, h, d, kind, r, side, shop); hero(b.hb, M, w, kind === 'house' ? 7.25 : h, d, R.kind, side, shop);
  }

  // --- 停留場（対向式ホーム、黒い上屋、黄色いサイン） ---
  const ROMAJI = { '01': 'Utsunomiya Station East', '02': 'Higashi-Shukugo', '03': 'Ekihigashi Park', '04': 'Mine', '05': 'Yoto 3-chome', '06': 'Utsunomiya Univ. Yoto Campus', '07': 'Hiraishi', '08': 'Hiraishi Chuo Elementary School', '09': 'Tobiyama Castle Ruins', 10: 'Seiryo High School', 11: 'Kiyohara Civic Center', 12: 'Green Stadium', 13: 'Yuinomori West', 14: 'Yuinomori Central', 15: 'Yuinomori East', 16: 'Hagadai', 17: 'Haga Industrial Park Mgmt. Center', 18: 'Kashinomori Park', 19: 'Haga-Takanezawa Industrial Park' };
  const litSign = (c, e = 0.35) => { const t = toTex(c, false); return new T.MeshStandardMaterial({ map: t, emissiveMap: t, emissive: 0xffffff, emissiveIntensity: e, roughness: 0.4 }); };
  // 駅名帯：黒地に白の駅名、下の黄色い帯に英字
  function stationSign(st) {
    const [c, x] = makeCanvas(1024, 176);
    x.fillStyle = '#17181b'; x.fillRect(0, 0, 1024, 176); x.fillStyle = '#f2ab00'; x.fillRect(0, 126, 1024, 50); x.textBaseline = 'middle'; x.textAlign = 'center';
    x.fillStyle = '#f2ab00'; x.beginPath(); x.arc(76, 64, 46, 0, 7); x.fill(); x.fillStyle = '#17181b'; x.font = '800 58px "Segoe UI",Arial,sans-serif'; x.fillText(st.code, 76, 67);
    x.fillStyle = '#fff'; x.font = `700 ${Math.min(82, 850 / st.name.length)}px ${JP}`; x.fillText(st.name, 570, 65);
    x.fillStyle = '#17181b'; x.font = '700 34px "Segoe UI",Arial,sans-serif'; x.fillText(st.en || ROMAJI[st.code] || '', 512, 152, 960);
    return litSign(c);
  }
  const wayMat = [['1', '芳賀・高根沢工業団地方面', 'for Haga-Takanezawa Ind. Park'], ['2', '宇都宮駅東口方面', 'for Utsunomiya Station East'], ['1', '宇都宮駅東口・芳賀方面', 'for Utsunomiya Sta. East / Haga'], ['2', '大谷資料館方面', 'for Oya History Museum']].map(([n, a, e]) => { const [c, x] = makeCanvas(900, 200); x.fillStyle = '#101113'; x.fillRect(0, 0, 900, 200); x.fillStyle = '#f2ab00'; x.fillRect(20, 30, 130, 140); x.textBaseline = 'middle'; x.textAlign = 'center'; x.fillStyle = '#101113'; x.font = '800 116px Arial,sans-serif'; x.fillText(n, 85, 104); x.textAlign = 'left'; x.fillStyle = '#fff'; x.font = `700 66px ${JP}`; x.fillText(a, 176, 78, 700); x.font = '600 38px "Segoe UI",Arial,sans-serif'; x.fillText(e, 178, 150, 690); return litSign(c, 0.5); });
  const pylonMat = (() => { const [c, x] = makeCanvas(350, 500); x.fillStyle = '#1a1b1d'; x.fillRect(0, 0, 350, 500); x.fillStyle = '#f2ab00'; x.beginPath(); x.moveTo(232, 40); x.bezierCurveTo(140, 62, 78, 140, 62, 216); x.bezierCurveTo(130, 262, 210, 278, 296, 286); x.bezierCurveTo(220, 246, 170, 226, 158, 206); x.bezierCurveTo(166, 140, 196, 84, 232, 40); x.fill(); x.fillStyle = '#fff'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.font = '800 58px "Segoe UI",Arial,sans-serif'; x.fillText('LIGHTLINE', 175, 372, 306); x.font = `700 32px ${JP}`; x.fillText('宇都宮芳賀ライトレール線', 175, 440, 306); return litSign(c, 0.55); })();
  const planeG = new T.PlaneGeometry(1, 1);
  // 千鳥配置のホームの出入口：横断歩道 → スロープ → ホームと同じ高さの通路 → ホーム。反対の端は柵で閉じる
  const outQuad = (b, m, pts, o, hex) => { const [a, q, r] = pts, nx = (q[1] - a[1]) * (r[2] - a[2]) - (q[2] - a[2]) * (r[1] - a[1]), ny = (q[2] - a[2]) * (r[0] - a[0]) - (q[0] - a[0]) * (r[2] - a[2]), nz = (q[0] - a[0]) * (r[1] - a[1]) - (q[1] - a[1]) * (r[0] - a[0]); b.quad(m, null, nx * o[0] + ny * o[1] + nz * o[2] > 0 ? pts : pts.slice().reverse(), hex); };
  const frostMat = new T.MeshStandardMaterial({ color: col('#d5ebe4'), roughness: 0.55, transparent: true, opacity: 0.9 });
  function entryRamp(b, st, k, L) {
    const e = k, foot = st.x - e * 11.35, end = st.sd[k < 0 ? 0 : 1] + e * L / 2, d = Math.sign(end - foot), D = Math.abs(end - foot), RL = Math.min(4.8, D), H = 0.32; // d=横断歩道からホームへ向かう向き
    const y = u => 0.035 + (H - 0.035) * Math.min(1, u / RL), at = (u, l, h) => { const p = sampleRoute(foot + d * u, k * l); return [p.x, p.y + h, p.z]; }, N = [0]; for (let u = RL; u < D - 0.01; u += Math.min(2.5, D - u)) N.push(u); N.push(D);
    for (let i = 0; i < N.length - 1; i++) {
      const u = N[i], v = N[i + 1], a = y(u), c = y(v), p = sampleRoute(foot + d * (u + v) / 2), side = [p.nx * k, 0, p.nz * k];
      const top = (m, l0, l1, up, hex, sc) => { let Q = [at(u, l0, a + up), at(v, l0, c + up), at(v, l1, c + up), at(u, l1, a + up)], U = [[l0 * sc, u * sc], [l0 * sc, v * sc], [l1 * sc, v * sc], [l1 * sc, u * sc]]; const cr = (Q[1][2] - Q[0][2]) * (Q[2][0] - Q[0][0]) - (Q[1][0] - Q[0][0]) * (Q[2][2] - Q[0][2]); if (cr < 0) { Q = Q.reverse(); U = U.reverse(); } b.quad(m, null, Q, hex, U, true); };
      top('pave', 3.15, 5.45, 0.004, i ? '#ece7dd' : '#d9d3c8', 0.35); top('tactile', 4.22, 4.52, 0.012, YEL, 1 / 0.3); top('plain', 5.45, 5.68, 0, '#b9b6ad', 0.3);
      outQuad(b, 'plain', [at(u, 5.68, 0), at(v, 5.68, 0), at(v, 5.68, c), at(u, 5.68, a)], side, '#aeaba2'); outQuad(b, 'plain', [at(u, 3.15, 0), at(v, 3.15, 0), at(v, 3.15, c + 0.004), at(u, 3.15, a + 0.004)], side.map(q => -q), '#aeaba2');
      // 防護柵：車道側と線路側
      if (SHELTER3) for (const l of [5.43, 3.32]) { const n = Math.max(1, Math.round((v - u) / 2.5)); for (let j = 0; j < n; j++) { const w = (v - u) / n, m = u + w * (j + 0.5), g = Math.atan((c - a) / (v - u)) * d; if (l < 4 && m > D - 1.2) continue; const F = frame(foot + d * m, k * l, y(m) - 0.12 + (l < 4 ? 0.02 : 0)); F.multiply(new T.Matrix4().makeRotationZ(g)).multiply(new T.Matrix4().makeScale(w / 2.5 * 1.002, 1, l < 4 ? 0.6 : 1)); b.inst('Fence', F); } }
    }
    if (YOTO && st.x === 2772) for (let u = 1.6; u < D - 0.4; u += 2.5) b.inst('YT_Chev', frame(foot + d * u, k * 5.72, Math.max(0.42, y(u) + 0.2), false, k > 0 ? 0 : Math.PI));
    // スロープの上下の警告ブロックと、横断歩道とのすり付け
    for (const [u, w] of [[0.32, 0.6], [RL + 0.35, 0.6]]) { const F = frame(foot + d * u, k * 4.3, y(u) + 0.019).multiply(new T.Matrix4().makeRotationZ(u < 1 ? Math.atan((H - 0.035) / RL) * d : 0)); b.flat('tactdot', F, 0, 0, 0, w, 1.8, YEL, 1 / 0.3); }
    outQuad(b, 'plain', [at(0, 3.15, 0), at(0, 5.68, 0), at(0, 5.68, 0.036), at(0, 3.15, 0.036)], [-Math.cos(sampleRoute(foot).heading) * d, 0, Math.sin(sampleRoute(foot).heading) * d], '#aeaba2');
    if (SHELTER3) { const F = frame(end + d * (L - 0.04), k * 4.32, 0.20).multiply(new T.Matrix4().makeRotationY(Math.PI / 2)).multiply(new T.Matrix4().makeScale(0.86, 1, 1)); b.inst('Fence', F); }
  }
  // 曲線にかかるホームは、まっすぐな床の縁が車体に当たらない分だけ外へずらす
  const edgeOut = (S, k, h) => { const q = sampleRoute(S); let g = 9; for (let d = -h; d <= h; d += 0.5) { const p = sampleRoute(S + d, k * 1.75); g = Math.min(g, 3.15 - 1.325 - k * ((p.x - q.x) * q.nx + (p.z - q.z) * q.nz)); } return Math.max(0, 0.05 - g); };
  function station(b, st, grp, r) {
    const sm = stationSign(st); grp.userData.own.push(sm);
    const L = st.code === '01' ? 36 : 31;
    for (const k of [-1, 1]) {
      const S = st.sd[k < 0 ? 0 : 1], up = 0.17 * railK(S), M = slopeF(S, k * (4.3 + edgeOut(S, k, L / 2)), up, L / 2); if (st.x) entryRamp(b, st, k, L); // ホームは線路の勾配に合わせ、床の高さをレール頭面からそろえる
      b.box('plain', M, 0, 0.16 - up / 2, 0, L, 0.32 + up, 2.3, '#c9c7c0', { all: 1 }); b.flat('pave', M, 0, 0.325, 0, L, 2.28, '#f0ece4', 0.35);
      b.flat('tactdot', M, 0, 0.33, -k * 0.74, L, 0.3, YEL, 1 / 0.3); b.flat('paint', M, 0, 0.33, -k * 1.1, L, 0.09, WHITE);
      if (!st.x) for (const e of [-1, 1]) b.quad('pave', M, e > 0 ? [[L / 2 + 3, 0.02 - up, 1.1], [L / 2 + 3, 0.02 - up, -1.1], [L / 2, 0.32, -1.1], [L / 2, 0.32, 1.1]] : [[-L / 2 - 3, 0.02 - up, -1.1], [-L / 2 - 3, 0.02 - up, 1.1], [-L / 2, 0.32, 1.1], [-L / 2, 0.32, -1.1]], '#e6e1d6', [[0, 0], [0.6, 0], [0.6, 0.8], [0, 0.8]], true);
      // 待つ人はおおむね線路のほうを向く
      const np = () => { const n = st.code === '01' ? 13 : 3 + (r() * 5 | 0); for (let i = 0; i < n; i++) person(b, M.clone().multiply(new T.Matrix4().makeTranslation(-9 + (i + r() * 0.8) * 18 / n, 0.32, k * (r() * 0.42 - 0.12)).multiply(new T.Matrix4().makeRotationY(k * Math.PI / 2 + (r() - 0.5) * (r() < 0.25 ? 4.5 : 1.3)))), 0, 0, r); };
      if (SHELTER3) { // GLB の上屋を並べる（モジュールは +z が車道側）
        const E = st.code === '01', m = E ? 3 : 2, W = E ? 12 : 11, X = k > 0 ? 1 : -1, R = k > 0 ? M : M.clone().multiply(new T.Matrix4().makeRotationY(Math.PI)), at = (x, y = 0, z = 0) => R.clone().multiply(new T.Matrix4().makeTranslation(x, y, z));
        const sheet = (mat, w, h, x, y, z, ry) => { const q = new T.Mesh(planeG, mat); q.applyMatrix4(at(x, y, z).multiply(new T.Matrix4().makeRotationY(ry)).multiply(new T.Matrix4().makeScale(w, h, 1))); grp.add(q); }, way = wayMat[(k < 0 ? 0 : 1) + (st.west ? 2 : 0)];
        for (let i = 0; i < m; i++) {
          const x = (i - (m - 1) / 2) * W; b.inst(E ? 'ShelterE' : 'Shelter', at(x));
          if (E) sheet(sm, 3.2, 0.36, x - 0.05, 2.62, 0.966, Math.PI); else for (const e of [0, 1]) sheet(sm, 2.55, 0.44, x + (e ? 0 : i ? 2.75 : -2.75), 2.585, e ? 0.990 : 1.026, e ? Math.PI : 0);
          for (const e of [-1, 1]) sheet(way, 1.44, 0.32, x + e * 0.073, E ? 2.72 : 2.60, E ? -0.55 : -0.30, e * Math.PI / 2);
        }
        if (YOTO && st.x === 2772) for (let i = 0; i < m; i++) for (let j = 0; j < 4; j++) { const x = (i - (m - 1) / 2) * W + (j - 1.5) * 2.7; if (Math.abs(x) < 1) continue; for (const ry of [0, Math.PI]) sheet(frostMat, 2.2, 1.02, x, 1.72, ry ? 0.985 : 1.035, ry); }
        b.inst('Kiosk', at(E ? 4.45 : m * W / 2 + 2.3));
        for (const e of [-1, 1]) if (!E) { const Q = at(e * m * W / 2); if (e < 0) Q.multiply(new T.Matrix4().makeScale(-1, 1, 1)); const o = e * (m * W / 2 + 0.10); b.box('metal', at(o), 0, 1.77, 0.98, 0.12, 2.9, 0.22, '#26272a'); b.box('gloss', at(o), 0, 3.62, 0.72, 0.14, 1.0, 0.70, '#1a1b1d', { all: 1 }); b.box('gloss', at(o), 0, 2.80, -0.05, 0.12, 0.37, 2.1, '#17181a', { all: 1 }); for (const f of [-1, 1]) { sheet(pylonMat, 0.68, 0.97, o + f * 0.073, 3.62, 0.72, f * Math.PI / 2); sheet(sm, 2.06, 0.35, o + f * 0.063, 2.80, -0.05, f * Math.PI / 2); } }
        // 車道側の黒い柵と白い縁石
        for (let i = 0; i < L / 2.5 - 0.5; i++) { const x = -L / 2 + 1.25 + i * 2.5 + (L % 2.5) / 2; b.inst('Fence', at(x, 0.20, 1.13)); if (!E) b.box('plain', at(x), 0, 0.13, 1.52, 2.5, 0.24, 0.22, '#cfcec7'); }
        np(); continue;
      }
      const n = L > 32 ? 8 : 6, CL = L > 32 ? 32 : 22;
      for (let i = 0; i < n; i++) b.box('metal', M, -CL / 2 + 1 + i * (CL - 2) / (n - 1), 1.65, k * 0.9, 0.13, 2.7, 0.13, '#2a2b2e');
      b.box('metal', M, 0, 3.07, k * 0.1, CL, 0.14, 2.2, '#2f3134', { all: 1 }); b.box('lamp', M, 0, 2.98, k * 0.1, CL - 1, 0.04, 0.12, '#fff', { all: 1 });
      b.box('glassPane', M, 0, 1.5, k * 1.0, CL - 2, 1.7, 0.04, '#fff', { all: 1 });
      b.box('metal', M, 0, 0.95, k * 1.08, L, 0.06, 0.06, '#8c9094', { all: 1 });
      for (let i = 0; i <= L / 2; i++) b.box('metal', M, -L / 2 + i * 2, 0.65, k * 1.08, 0.05, 0.66, 0.05, '#8c9094');
      for (const x of [-5, 5]) { b.box('plain', M, x, 0.72, k * 0.6, 3.2, 0.08, 0.44, '#a77a4c', { all: 1 }); b.box('metal', M, x, 0.5, k * 0.6, 2.6, 0.36, 0.1, '#2a2b2e'); }
      const f = -k; // 線路側に向けて駅名標
      const q = new T.Mesh(new T.BoxGeometry(4.4, 0.92, 0.08), sm); q.applyMatrix4(new T.Matrix4().makeTranslation(0, 2.35, k * 0.92).premultiply(M)); if (f < 0) q.rotateY(0); grp.add(q);
      for (const e of [-1, 1]) { const t = new T.Mesh(new T.BoxGeometry(0.1, 0.5, 2.0), sm); t.applyMatrix4(new T.Matrix4().makeTranslation(e * (CL / 2 + 0.05), 2.72, k * 0.05).premultiply(M)); grp.add(t); }
      np();
    }
  }

  // --- 架線柱：線路間のセンターポール、照明つき ---
  // 曲線では車体の端と中央が大きく振れるので、中央ポールをやめて両外側に建てる
  const poleLat = s => { let k = 0; for (const d of [-16, -8, 0, 8, 16]) { const h = sampleRoute(s + d + 6).heading - sampleRoute(s + d - 6).heading; k = Math.max(k, Math.abs(Math.atan2(Math.sin(h), Math.cos(h))) / 12); } return k > 1 / 420 ? (deckY(s) > 0.25 ? 3.95 : 5.0) : 0; };
  function catenary(b, s, lamp) {
    if (onYV(s) && deckY(s) > 0.25) { b.inst('YT_VPole', frame(s, -4.15, 0.34)); return; }
    const M = frame(s), lat = POLE3 && KIND.PoleSide ? poleLat(s) : 0;
    if (lat) { for (const k of [-1, 1]) { const Q = frame(s, k * lat); if (k < 0) Q.multiply(new T.Matrix4().makeRotationY(Math.PI)); Q.multiply(new T.Matrix4().makeScale(1, 1, (lat - 1.75) / 3.25)); b.inst(lamp ? 'PoleSide' : 'PoleSideS', Q); } return; }
    if (POLE3) { b.inst(lamp || !KIND.PoleS ? 'Pole' : 'PoleS', M); b.flat('blob', M, 0, 0.05, 0, 1.7, 1.7, '#fff', 0, [[0, 0], [1, 0], [1, 1], [0, 1]]); if (lamp) { b.inst('PoleLamp', M); b.flat('pool', M, 0, 0.06, 0, 19, 13, '#fff', 0, [[0, 0], [1, 0], [1, 1], [0, 1]]); } return; }
    b.cyl('metal', M, 0, 3.4, 0, 0.09, 0.13, 6.8, POLE, 9); b.box('metal', M, 0, 5.75, 0, 0.09, 0.09, 5.2, POLE, { all: 1 });
    for (const k of [-1, 1]) { b.cyl('metal', M, 0, 6.15, k * 0.95, 0.025, 0.025, 2.05, POLE, 5, [k * 1.95, 0, 0]); b.cyl('plain', M, 0, 5.35, k * 1.75, 0.04, 0.04, 0.6, '#d9d3c5', 6); }
    if (lamp) b.flat('pool', M, 0, 0.06, 0, 19, 13, '#fff', 0, [[0, 0], [1, 0], [1, 1], [0, 1]]);
    if (lamp) for (const k of [-1, 1]) { b.box('metal', M, 0, 6.85, k * 0.75, 0.16, 0.08, 1.5, POLE, { all: 1 }); b.box('lamp', M, 0, 6.79, k * 1.1, 0.13, 0.04, 0.7, '#fff', { all: 1 }); }
  }
  function streetLamp(b, s, k, hex = POLE) {
    const M = frame(s, k * 12.9);
    b.cyl('metal', M, 0, 4.4, 0, 0.07, 0.11, 8.8, hex, 8); b.box('metal', M, 0, 8.75, -k * 1.2, 0.1, 0.09, 2.5, hex, { all: 1 }); b.box('lamp', M, 0, 8.68, -k * 2.1, 0.24, 0.06, 0.8, '#fff', { all: 1 });
    if (STREET3) { b.inst('PoleBase', frame(s, k * 12.9, 0.15).scale(new T.Vector3(0.78, 0.9, 0.78))); b.flat('blob', M, 0, 0.17, 0, 1.5, 1.5, '#fff', 0, [[0, 0], [1, 0], [1, 1], [0, 1]]); }
    b.flat('pool', M, 0, 0.05, -k * 2.6, 18, 13, '#fff', 0, [[0, 0], [1, 0], [1, 1], [0, 1]]);
  }

  // --- 交差点 ---
  function crossing(b, s, r) {
    const M = frame(s, 0, 0, true), tk = '#efefec', P0 = sampleRoute(s), keep = b.lift;
    if (Math.abs(railY(s + 30) - railY(s - 30)) > 0.02) b.lift = (x, z) => { const X = x - P0.x, Z = z - P0.z; return surfY(s + X * P0.nz - Z * P0.nx, X * P0.nx + Z * P0.nz) - terrainY(s); }; // 坂の途中では、標示を路面の傾きに沿わせる
    for (const k of [-1, 1]) {
      if (s > 5000 || s < 0) b.flat('asphalt', M, 0, -0.012, k * 18.5, 15, 13, '#e6e6e4'); else { b.flat('asphalt', M, 0, -0.012, k * 82, 15, 140, '#e6e6e4'); b.flat('paint', M, 0, 0.02, k * 90, 0.15, 118, YEL); }
      if (s < 5000 && s > 0) for (const e of [-1, 1]) { b.flat('paint', M, e * 6.2, 0.02, k * 88, 0.15, 124, tk); b.flat('pave', M, e * 8.9, 0.08, k * 86, 2.8, 140, '#ddd8cf'); }
      for (let i = 0; i < 9; i++) b.flat('paint', M, -6 + i * 1.5, 0.02, k * 15.2, 0.75, 3.4, tk);          // 脇道の横断歩道
      b.flat('paint', M, k * 3.1, 0.02, k * 19.4, 5.8, 0.42, tk);
      for (let z = 4.4; z < 12.0; z += 1.1) for (const e of [-1, 1]) b.flat('paint', M, k * 9.4, 0.03, e * z, 3.2, 0.55, tk); // 本線の横断歩道
      if (s < TRACK_END) for (const z of [0, 0.62, 1.75, 2.80, 3.62]) for (const e of z ? [-1, 1] : [1]) b.flat('paint', M, k * 9.4, 0.024, e * z, 3.2, z === 0.62 ? 0.40 : 0.50, tk); // 線路の上（レールをよける）
      const W1 = oneLane(s); b.flat('paint', M, -k * 12.6, 0.03, -k * (W1 ? 6.4 : 7.72), 0.45, W1 ? 5.1 : 7.76, tk);                                     // 停止線
      b.flat('paint', M, -k * 12.3, 0.029, -k * 1.75, 0.4, 2.6, tk);
      for (const e of [-1, 1]) b.flat('tactdot', frame(s, 0, 0.158), k * 9.4, 0, e * 12.78, 3.0, 0.6, YEL, 1 / 0.3); // 歩道のへりの警告ブロック
      if (BAY.some(q => q.c === s && q.k === -k)) for (const u of [19, 33]) { // 右折車線の矢印（k=1 は下り車線の手前）
        const X = -k * u, z = -k * 4.62; b.flat('paint', M, X - k * 0.7, 0.03, z, 2.0, 0.15, tk); b.flat('paint', M, X + k * 0.32, 0.03, z + k * 0.26, 0.15, 0.62, tk);
        b.quad('paint', M, [[X + k * 0.62, 0.031, z + k * 0.52], [X + k * 0.02, 0.031, z + k * 0.52], [X + k * 0.32, 0.031, z + k * 0.98], [X + k * 0.32, 0.031, z + k * 0.98]], tk, undefined, true); b.quad('paint', M, [[X + k * 0.02, 0.031, z + k * 0.52], [X + k * 0.62, 0.031, z + k * 0.52], [X + k * 0.32, 0.031, z + k * 0.98], [X + k * 0.32, 0.031, z + k * 0.98]], tk, undefined, true);
      }
      // 車線の矢印
      for (const z of W1 ? [7.2] : LANES) { const x = -k * 22, zz = -k * z; b.flat('paint', M, x, 0.03, zz, 3.4, 0.16, tk); const t = k * 1; b.quad('paint', M, [[x + t * 1.7, 0.03, zz + t * 0.42], [x + t * 3.1, 0.03, zz], [x + t * 3.1, 0.03, zz], [x + t * 1.7, 0.03, zz - t * 0.42]], tk, undefined, true); }
    }
    b.lift = keep;
  }
  // 灯器は色が変わるので区画と別に持つ
  const lampOff = { g: new T.Color(0x04261c), y: new T.Color(0x2a1f02), r: new T.Color(0x2c0505) }, lampOn = { g: new T.Color(0x18ffb0), y: new T.Color(0xffc21a), r: new T.Color(0xff2418) };
  const lensG = new T.CircleGeometry(0.17, 18).rotateY(-Math.PI / 2);
  // LED の粒が並んだレンズ。色は素材側で変える
  const ledDots = (() => { const [c, x] = makeCanvas(128, 128); x.fillStyle = '#3a3a3a'; x.fillRect(0, 0, 128, 128); for (let i = 0; i < 11; i++) for (let j = 0; j < 11; j++) { const u = (i + 0.5 + (j % 2) * 0.5) * 11.6, v = (j + 0.5) * 11.6, g = x.createRadialGradient(u, v, 0, u, v, 6.4); g.addColorStop(0, '#fff'); g.addColorStop(0.55, '#e4e4e4'); g.addColorStop(1, 'rgba(120,120,120,0)'); x.fillStyle = g; x.fillRect(u - 7, v - 7, 14, 14); } return toTex(c, false); })();
  const lampMat = () => { const m = new T.MeshBasicMaterial({ map: ledDots }); m.onBeforeCompile = sh => { sh.uniforms.uNear = nearU; sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nuniform float uNear;').replace('#include <clipping_planes_fragment>', '#include <clipping_planes_fragment>\nif (uNear > 0.5) { float nd = smoothstep(13.4, 13.9, 1.0 / gl_FragCoord.w); if (fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715)))) >= nd) discard; }'); }; m.customProgramCacheKey = () => 'lampN'; return m; };
  const arrowG = (() => { const S = new T.Shape(); [[-0.045, -0.13], [0.045, -0.13], [0.045, 0.02], [0.12, 0.02], [0, 0.15], [-0.12, 0.02], [-0.045, 0.02]].forEach(([u, v], i) => i ? S.lineTo(u, v) : S.moveTo(u, v)); const g = new T.ShapeGeometry(S), u = g.attributes.uv; for (let i = 0; i < u.count; i++) u.setXY(i, u.getX(i) * 2.4 + 0.5, u.getY(i) * 2.4 + 0.5); return g.rotateY(-Math.PI / 2); })();
  // 1つの交差点の灯器をまとめて1回で描く。灯ごとの番号 slot で色を引き、消えている灯は描かない
  // 0-2 車 青黄赤 / 3-5 車の青矢印 ←↑→ / 6-8 電車 赤・黄・黄矢印（専用軌道は 8 が青） / 9-11 交差道路 青黄赤
  const sigMat = () => { const uL = { value: Array.from({ length: 12 }, () => new T.Vector3(-1, 0, 0)) }, m = new T.MeshBasicMaterial({ map: ledDots }); m.uL = uL; m.onBeforeCompile = sh => { sh.uniforms.uNear = nearU; sh.uniforms.uL = uL; sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nattribute float slot; uniform vec3 uL[12]; varying vec3 vL;').replace('#include <project_vertex>', '#include <project_vertex>\nvL = uL[int(slot + 0.5)]; if (vL.x < 0.0) gl_Position = vec4(0.0, 0.0, 2.0, 1.0);'); sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nuniform float uNear; varying vec3 vL;').replace('#include <map_fragment>', '#include <map_fragment>\ndiffuseColor.rgb *= vL;').replace('#include <clipping_planes_fragment>', '#include <clipping_planes_fragment>\nif (uNear > 0.5) { float nd = smoothstep(13.4, 13.9, 1.0 / gl_FragCoord.w); if (fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715)))) >= nd) discard; }'); }; m.customProgramCacheKey = () => 'sigL'; return m; };
  const LAMPC = { g: [0.14, 2.2, 1.42], y: [2.7, 1.5, 0.14], r: [2.8, 0.22, 0.12] }, SLOTC = 'gyrgggryygyr';
  const nearFade = m => chain(m, sh => { sh.uniforms.uNear = nearU; sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nuniform float uNear;').replace('#include <clipping_planes_fragment>', '#include <clipping_planes_fragment>\nif (uNear > 0.5) { float nd = smoothstep(13.4, 13.9, length(vViewPosition)); if (fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715)))) >= nd) discard; }'); }, 'nf') || m;
  const plateTex = (() => { const [c, x] = makeCanvas(256, 96); x.fillStyle = '#1c3f86'; x.fillRect(0, 0, 256, 96); x.strokeStyle = '#e4e6e2'; x.lineWidth = 6; x.strokeRect(4, 4, 248, 88); x.fillStyle = '#eceee9'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.font = `800 62px ${JP}`; x.fillText('電車用', 128, 51); return nearFade(new T.MeshStandardMaterial({ map: toTex(c, false), roughness: 0.55 })); })();
  const nameTex = {}, nameMat = t => nameTex[t] || (nameTex[t] = (() => { const [c, x] = makeCanvas(512, 112); x.fillStyle = '#e7e9e6'; x.fillRect(0, 0, 512, 112); x.strokeStyle = '#23407e'; x.lineWidth = 6; x.strokeRect(5, 5, 502, 102); x.fillStyle = '#23407e'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.font = `800 72px ${JP}`; x.fillText(t, 256, 59, 480); return nearFade(new T.MeshStandardMaterial({ map: toTex(c, false), roughness: 0.5 })); })());
  function sigHeads(g, G, b) {
    const q = { p: [], u: [], s: [], i: [] }, v = new T.Vector3(), plate = (M, x, y, z, w, h, m) => { const o = new T.Mesh(new T.PlaneGeometry(w, h).rotateY(-Math.PI / 2), m); o.applyMatrix4(M.clone().multiply(new T.Matrix4().makeTranslation(x, y, z))); G.add(o); };
    const lamp = (M, x, y, z, slot, k, a) => { const geo = a === undefined ? lensG : arrowG, P = geo.attributes.position, U = geo.attributes.uv, n = q.s.length, L = M.clone().multiply(new T.Matrix4().makeTranslation(x, y, z)); if (a) L.multiply(new T.Matrix4().makeRotationX(a)); L.multiply(new T.Matrix4().makeScale(k, k, k)); for (let i = 0; i < P.count; i++) { v.fromBufferAttribute(P, i).applyMatrix4(L); q.p.push(v.x, v.y, v.z); q.u.push(U.getX(i), U.getY(i)); q.s.push(slot); } for (let i = 0; i < geo.index.count; i++) q.i.push(n + geo.index.getX(i)); };
    const at = (s, l) => frame(s, l), name = (STATIONS.find(t => t.x === g.s) || { name: g.s < 0 ? roadName(g.s).split(/[ （]/)[0] : g.s < 3150 ? '鬼怒通り' : '' }).name;
    for (const k of g.only ? [1] : [1, -1]) {
      const Rk = new T.Matrix4().makeRotationY(k > 0 ? 0 : Math.PI);
      if (g.cross) { // 交差点の向こう側の歩道から腕を伸ばす
        const M = frame(g.s).multiply(Rk).multiply(new T.Matrix4().makeTranslation(13, 0, g.side ? g.side[k] : -13.1)); b.inst('SigMast', M); if (name) plate(M, -0.026, 5.72, 3.05, 1.84, 0.37, nameMat(name.length > 8 ? '陽東キャンパス' : name));
        [4.354, 4.90, 5.446].forEach((z, i) => { lamp(M, -0.162, 5.72, z, i, 1.09); lamp(M, -0.162, 5.20, z, 3 + i, 1.2, [-Math.PI / 2, 0, Math.PI / 2][i]); });
        if (g.lrt) { b.inst('SigArmLRT', M); [6.066, 5.52].forEach((y, i) => lamp(M, -0.162, y, 9.35, 6 + i, 1.09)); lamp(M, -0.162, 4.974, 9.35, 8, 1.235, 0); plate(M, -0.112, 4.594, 9.35, 0.57, 0.14, plateTex); }
        if (!g.side) { const X = frame(g.s).multiply(Rk).multiply(new T.Matrix4().makeRotationY(-Math.PI / 2)).multiply(new T.Matrix4().makeTranslation(13.3, 0, -8.9)); b.inst('SigCross', X); [2.054, 2.60, 3.146].forEach((z, i) => lamp(X, -0.162, 5.30, z, 9 + i, 1.09)); }
      }
      if (g.lrt) { // 停止線のわき、上下線の間に立つ軌道用灯器
        const M = frame(g.s - k * (g.half + 0.55)).multiply(Rk); b.inst('SigLRT', M); [3.674, 3.18].forEach((y, i) => lamp(M, -0.192, y, 0, 6 + i, 0.99)); lamp(M, -0.192, 2.686, 0, 8, 1.12, 0); plate(M, -0.142, 2.325, 0, 0.53, 0.13, plateTex);
      } else { const M = frame(g.s - k * (g.half - 1), 0).multiply(Rk).multiply(new T.Matrix4().makeTranslation(0, 0, -3.75)); b.inst('SigRail', M); [4.432, 3.86, 3.288].forEach((y, i) => lamp(M, -0.192, y, 0, 6 + i, 0.99)); }
    }
    const h = new T.BufferGeometry(); h.setAttribute('position', new T.Float32BufferAttribute(q.p, 3)); h.setAttribute('uv', new T.Float32BufferAttribute(q.u, 2)); h.setAttribute('slot', new T.Float32BufferAttribute(q.s, 1)); h.setIndex(q.i);
    g.mat = sigMat(); const o = new T.Mesh(h, g.mat); o.matrixAutoUpdate = false; G.add(o);
  }
  const ON = { A: '234', B: '1', C: '25', X: '1', D: '2', E: '2' }; // 段階ごとに点く車用の灯
  function paintSignal(g, t) {
    if (!g.mat) { for (const [m, c, on] of [[g.gM, 'g', g.ph === 'A'], [g.yM, 'y', g.isYellow], [g.rM, 'r', g.isRed], [g.aM, 'y', g.ph === 'A']]) m.color.copy((on ? lampOn : lampOff)[c]); return; }
    const L = g.mat.uL.value, on = i => i < 6 ? ON[g.ph].includes(i) : i < 9 ? i === (g.ph === 'A' ? 8 : g.isYellow ? 7 : 6) : i === (g.ph === 'D' ? 9 : g.ph === 'E' && g.rem > 1 ? 10 : 11);
    for (let i = 0; i < 12; i++) { const c = LAMPC[i === 8 && !g.lrt ? 'g' : SLOTC[i]]; if (on(i)) L[i].set(c[0], c[1], c[2]); else L[i].x = -1; }
  }
  signals.forEach(g => {
    const G = new T.Group(), b = new Batch(), lb = new Batch(); g.group = G;
    if (SIGNAL3) { sigHeads(g, G, b); b.build(G); worldGroup.add(G); return; }
    g.gM = lampMat(); g.yM = lampMat(); g.rM = lampMat(); g.aM = lampMat(); // aM=電車用の黄色い矢印（進行できるとき点灯）
    const lens = (M, x, y, z, m, sc = 1, geo = lensG) => lb.geo(m, M.clone().multiply(scaleM(x, y, z, sc, sc, sc)), geo);
    for (const k of g.only ? [1] : [1, -1]) {
      const R = new T.Matrix4().makeRotationY(k > 0 ? 0 : Math.PI);
      if (g.cross) { // 日本式の横型三灯（左から青・黄・赤）
        const M = frame(g.s).multiply(R).multiply(new T.Matrix4().makeTranslation(13, 0, g.side ? g.side[k] : -13.1));
        {
        b.cyl('metal', M, 0, 3.4, 0, 0.09, 0.13, 6.8, POLE, 9); b.box('metal', M, 0, 6.3, 2.7, 0.1, 0.1, 5.4, POLE, { all: 1 });
        b.box('metal', M, -0.05, 5.95, 4.7, 0.24, 0.48, 1.5, '#d8dadb', { all: 1 }); }
        lens(M, -0.18, 5.95, 4.23, 'gM'); lens(M, -0.18, 5.95, 4.7, 'yM'); lens(M, -0.18, 5.95, 5.17, 'rM');
      }
      // 電車用信号：線路左の柱に縦型で大きめ
      const M = frame(g.s - k * (g.half - 1), 0).multiply(R).multiply(new T.Matrix4().makeTranslation(0, 0, -3.75));
      {
      b.cyl('metal', M, 0, 2.2, 0, 0.07, 0.09, 4.4, POLE, 8); b.box('plain', M, 0, 3.8, 0, 0.26, 1.75, 0.62, '#101215', { all: 1 }); b.box('sign', M, 0, 2.6, 0, 0.05, 0.01, 0.01); }
      lens(M, -0.15, 4.35, 0, 'rM', 1.3); lens(M, -0.15, 3.8, 0, 'yM', 1.3); lens(M, -0.15, 3.25, 0, 'gM', 1.3);
    }
    b.build(G); worldGroup.add(G);
    for (const m in lb.g) { const q = lb.g[m], h = new T.BufferGeometry(); h.setAttribute('position', new T.Float32BufferAttribute(q.p, 3)); h.setAttribute('uv', new T.Float32BufferAttribute(q.u, 2)); h.setIndex(q.i); const o = new T.Mesh(h, g[m]); o.matrixAutoUpdate = false; G.add(o); }
  });

  // 速度制限標識（曲線の手前＝予告、入口＝本標）
  function limitSignTex(txt, sub, pre) {
    const [c, x] = makeCanvas(256, 320);
    x.fillStyle = pre ? '#f7c600' : '#ffffff'; x.fillRect(0, 0, 256, 320); x.strokeStyle = '#15171a'; x.lineWidth = 12; x.strokeRect(6, 6, 244, 308);
    x.fillStyle = '#15171a'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.font = '900 168px "Helvetica Neue",Arial,sans-serif'; x.fillText(txt, 128, 128);
    x.fillRect(0, 226, 256, 94); x.fillStyle = '#fff'; x.font = `800 ${sub.length > 4 ? 42 : 54}px ${JP}`; x.fillText(sub, 128, 274);
    return new T.MeshStandardMaterial({ map: toTex(c, false), roughness: 0.4, emissive: 0xffffff, emissiveMap: toTex(c, false), emissiveIntensity: 0.25 });
  }
  LIMIT_ZONES.forEach(z => {
    for (const d of [1, -1]) {
      const at = d > 0 ? z.s0 : z.s1, lat = -d * 3.75;
      const put = (s, m, w) => {
        const M = frame(s, 0).multiply(new T.Matrix4().makeRotationY(d > 0 ? 0 : Math.PI)).multiply(new T.Matrix4().makeTranslation(0, 0, -3.75));
        const g = new T.Group(); g.applyMatrix4(M); worldGroup.add(g);
        addMesh(new T.CylinderGeometry(0.045, 0.045, 3.3, 8), std('#c5c8ca', 0.6, 0.4), 0, 1.65, 0, g);
        const p = addMesh(new T.PlaneGeometry(w, w * 1.25), m, -0.06, 2.85, 0, g, false); p.rotation.y = -Math.PI / 2;
        const bk = addMesh(new T.PlaneGeometry(w, w * 1.25), std('#777', 0.5, 0.5), -0.04, 2.85, 0, g, false); bk.rotation.y = Math.PI / 2;
      };
      put(at - d * 2, limitSignTex(String(z.kmh), 'km/h', false), 0.95);
      const pre = at - d * (z.R < 30 ? 24 : lineAt(at - d * 200) > 40 ? 230 : 110); if (pre > 2 || pre < -4) put(pre, limitSignTex(String(z.kmh), '曲線予告', true), 0.8);
    }
  });

  // --- 宇都宮駅東口：JR駅舎・新幹線高架・宮みらいライトヒル・ライトキューブ・ウツノミヤテラス ---
  function bigSign(grp, text, w, h, x, y, z, ry, bg = '#ffffff', fg = '#1c1f23') {
    const [c, q] = makeCanvas(1024, Math.round(1024 * h / w)); q.fillStyle = bg; q.fillRect(0, 0, 1024, c.height); q.fillStyle = fg; q.textAlign = 'center'; q.textBaseline = 'middle';
    q.font = `800 ${Math.min(c.height * 0.72, 960 / text.length)}px ${JP}`; q.fillText(text, 512, c.height / 2);
    const t = toTex(c, false), m = new T.MeshStandardMaterial({ map: t, emissiveMap: t, emissive: 0xffffff, emissiveIntensity: 0.22, roughness: 0.5 }); grp.userData.own.push(m);
    const p = new T.Mesh(new T.PlaneGeometry(w, h), m); p.position.set(x, y, z); p.rotation.y = ry; grp.add(p);
  }
  function terminus(b, grp, r) {
    const M = ID;
    stationQuarter(b, r);
    // 広場の舗装と鬼怒通りの駅前端
    b.flat('pave', M, 4, -0.03, 45, 160, 210, '#f0e8dc', 0.22); b.flat('asphalt', M, -22, 0.0, 103, 96, 24.4, '#fff');
    b.flat('pave', M, -10, 0.12, 117.2, 120, 4, '#e2dcd2', 0.22); b.flat('asphalt', M, -52, 0.01, 78, 34, 40, '#fff');
    for (const z of [-1, 1]) { for (let x = -60; x < 20; x += 10) b.flat('paint', M, x, 0.03, 103 + z * 8.8, 5, 0.15, WHITE); b.flat('paint', M, -20, 0.03, 103 + z * 11.9, 80, 0.15, WHITE); }
    // 分岐器（シーサスクロッシング）
    for (const e of [-1, 1]) for (const g of [-0.53, 0.53]) { const a = [-1.75 * e + g, 50], c = [1.75 * e + g, 70], w = 0.05; b.quad('rail', M, [[a[0] - w, 0.04, a[1]], [c[0] - w, 0.04, c[1]], [c[0] + w, 0.04, c[1]], [a[0] + w, 0.04, a[1]]], '#fff', undefined, true); }
    // 車止め
    if (!WD) for (const x of [-1.75, 1.75]) { b.box('plain', M, x, 0.55, -1.5, 2.2, 1.1, 0.5, '#c94a2f'); b.box('plain', M, x, 0.75, -1.22, 2.2, 0.25, 0.05, '#f4f4f4'); }
    const EG = WD && KIND.EG_Glass; // 東西連絡スロープの両脇は js/west.js の eastGate が整える
    // ウツノミヤテラス：低層商業＋ホテル棟（14階）
    b.box('glass', M, 34, 9, 24, 44, 18, 78, '#ffffff', { uvs: 1 / 13 }); b.box('plain', M, 34, 4.7, 24, 47, 0.7, 81, '#f2f0ea'); b.box('plain', M, 34, 18.3, 24, 46, 0.8, 80, '#f2f0ea'); b.box('plain', M, 34, 9.4, 24, 45, 0.5, 79, '#e3dfd5');
    b.box('hotel', M, 38, 35, 20, 24, 34, 60, '#f1e7d6', { uvs: 1 / 13 }); b.box('plain', M, 38, 52.6, 20, 25, 1.2, 61, '#d9d2c4'); b.box('plain', M, 38, 54.6, 14, 14, 3.6, 24, '#cbc7be');
    for (let z = -12; z <= 60; z += 9) b.cyl('plain', M, 11.2, 2.2, z, 0.28, 0.28, 4.4, '#e8e4da', 10);
    bigSign(grp, 'ウツノミヤテラス', 17, 2.0, 11.7, 12.4, 26, -Math.PI / 2, '#33291f', '#fff'); bigSign(grp, 'UTSUNOMIYA TERRACE', 18, 1.8, 34, 12.6, 63.2, 0, '#33291f', '#fff'); bigSign(grp, 'HOTEL', 9, 2.4, 25.9, 48, 36, -Math.PI / 2, '#f1e7d6', '#5a3b20');
    // ライトキューブ宇都宮：木質ルーバー＋白い大屋根
    b.box('louver', M, -40, 12, -36, 48, 24, 62, '#ffffff', { uvs: 1 / 13, top: '#e6e3db' }); b.box('plain', M, -39, 24.8, -35, 53, 1.6, 67, '#f6f4ee', { all: 1 }); b.box('glass', M, -39, 3, -35, 50, 6, 64.4, '#fff', { uvs: 1 / 13 }); b.box('plain', M, -39, 6.4, -35, 52, 0.6, 66, '#f6f4ee', { all: 1 });
    bigSign(grp, 'ライトキューブ宇都宮', 22, 2.2, -13.8, 9.2, -30, Math.PI / 2, '#f6f4ee', '#3a2b1d'); bigSign(grp, 'LIGHT CUBE UTSUNOMIYA', 24, 2.0, -40, 9.2, -3.4, 0, '#f6f4ee', '#3a2b1d');
    // 宮みらいライトヒル：芝の段々テラスと大階段
    for (let i = 0; i < 5; i++) { const x = -20 - i * 7; b.box('plain', M, x - 14 + i * 3.5, 0.6 + i * 1.2, 24, 42 - i * 7, 1.2, 42 - i * 2, '#d8d1c3'); b.flat('grass', M, x + 5.2 - 0, 1.23 + i * 1.2, 24, 3.4, 40 - i * 2, '#eaffc4', 0.15); }
    for (let i = 0; i < 5; i++) for (let j = 0; j < 3; j++) tree(b, new T.Matrix4().makeTranslation(-15.5 - i * 7, 1.2 + i * 1.2, 0), 0, 10 + j * 13 + (i % 2) * 4, 5 + r() * 2, r);
    for (const [x, z] of [[-9, 2], [-9, 20], [-9, 38], [-9, 56], ...(EG ? [] : [[9, -20], [9, -32]]), [-12, 72], [-26, 74], [12, 74]]) tree(b, M, x, z, 5.4 + r() * 1.6, r, 'cherry');
    for (let i = 0; i < 26; i++) person(b, new T.Matrix4().makeRotationY(r() * 6).setPosition(-9.5 - r() * 3 + (i % 5 === 0 ? 17.5 : 0), 0, -14 + r() * 84), 0, 0, r);
    // JR宇都宮駅と東北新幹線の高架
    b.box('office', M, -92, 11, 22, 26, 22, 120, '#f0e9dc', { uvs: 1 / 13 }); b.box('glass', M, -78.6, 10, 30, 2, 15, 60, '#fff', { uvs: 1 / 13 }); b.box('plain', M, -90, 22.6, 22, 32, 1.2, 124, '#8f9599');
    bigSign(grp, '宇都宮駅', 20, 4.4, -77.4, 15.0, 30, Math.PI / 2, '#ffffff', '#0a7a3c'); bigSign(grp, 'Utsunomiya Station', 20, 1.7, -77.4, 11.6, 30, Math.PI / 2, '#ffffff', '#333');
    b.box('plain', M, -64, 6.6, 26, 28, 0.8, 9, '#e6e1d6', { all: 1 }); for (const x of [-74, -64, -54]) b.cyl('plain', M, x, 3.1, 26, 0.4, 0.4, 6.4, '#cfcac0', 10); b.box('glassPane', M, -64, 7.6, 30.4, 28, 1.2, 0.06, '#fff', { all: 1 });
    const SH = WD ? 2.4 : 0; // 2階を電車が抜けるので、3階の新幹線をその上へ
    const PORT = WD && KIND.JR_Portal, HW3 = z => PORT && z > -294 && z < -104; // 東西連絡の真上は jr_portal.glb の箱桁に替わる
    for (const [z0, z1] of PORT ? [[-450, -294], [-104, 450]] : [[-450, 450]]) { b.box('plain', M, -120, 13 + SH, (z0 + z1) / 2, 13, 1.8, z1 - z0, '#c3c1bb', { all: 1 }); b.box('plain', M, -126.4, 14.8 + SH, (z0 + z1) / 2, 0.3, 2.2, z1 - z0, '#d6d4ce', { all: 1 }); }
    b.box('plain', M, -113.6, 14.8 + SH + (PORT ? 0.4 : 0), 0, 0.3, 2.2, 900, '#d6d4ce', { all: 1 });
    for (let z = -430; z <= 440; z += 22) if (!HW3(z)) b.box('plain', M, -120, 6 + SH / 2, z, 9, 12.4 + SH, 2.4, '#b6b4ae');
    for (let i = 0; i < 6; i++) { const z = -70 + i * 25.4; b.box('gloss', M, -118, 15.9 + SH, z, 3.3, 3.2, 25, i ? '#f3f5f6' : '#127a55', { all: 1 }); b.box('gloss', M, -116.32, 15.0 + SH, z, 0.04, 0.4, 25, '#e0607e', { all: 1 }); b.box('gloss', M, -116.31, 16.4 + SH, z, 0.04, 0.6, 22, '#1d2a33', { all: 1 }); }
    // 通りの南側と背景
    const row = [['hotel', 40, 24], ['office', 32, 20], ['apart', 44, 24], ['hotel', 37, 20], ['glass', 28, 26]]; let x = -52;
    for (const [k, h, w] of row) { building(b, new T.Matrix4().makeTranslation(x + w / 2, 0, 130), w - 1.5, h, 20, k, r, -1, true); x += w; }
    for (const [k, h, X, Z, w] of [['apart', 46, 88, 20, 30], ['hotel', 38, 86, -46, 26], ...(EG ? [] : [['office', 30, 34, -62, 34]]), ...PLT ? [] : [['apart', 42, -6, -120, 40], ['hotel', 34, 60, -120, 30], ['office', 26, -50, -122, 34], ['apart', 38, -20, 176, 36], ['office', 28, 30, 180, 30]]]) building(b, new T.Matrix4().makeTranslation(X, 0, Z), w, h, 24, k, r, 1, false);
    for (let i = 0; i < 4; i++) carStatic(b, new T.Matrix4().makeRotationY(Math.PI / 2).setPosition(-60 + i * 5.4, 0.01, 74), ['#16181c', '#e8e6df', '#f3c400', '#24364f'][i]);
  }
  let carNo = 0;
  const carStatic = (b, M, hex, far = false) => carInto(b, M, hex, CARK[carNo++ % 7], far ? 2 : 1); // 線路から離れた駐車車両は軽い形にする

  // --- 大通りの裏に広がる住宅街：碁盤目の生活道路と家並み ---
  const KEEP = [{ k: -1, a: 940, b: 1080, l0: 112, l1: 228 }, { k: 1, a: 2745, b: 2800, l0: 60, l1: 330 }]; // 駅東公園・ベルモール
  function homes(b, M, r, far) {
    const q = r();
    if (q < 0.06) { b.flat('asphalt', M, 0, -0.02, 0, 15, 12, '#dcdcda'); for (let i = -1; i < 2; i++) if (r() < 0.7) carStatic(b, M.clone().multiply(new T.Matrix4().makeRotationY(Math.PI / 2).setPosition(i * 4, 0, 0)), CARC[r() * 7 | 0]); }
    else if (q < 0.13) building(b, M, 15, 9.75 + (r() * 3 | 0) * 3.25, 11, 'apart', r, r() < 0.5 ? 1 : -1, false);
    else if (q < 0.93) { house(b, M, 9 + r() * 4, 5.4 + r() * 0.8, 7.5 + r() * 2, r, 1, far); if (r() < 0.22) tree(b, M, 7.5, 5, 3.5 + r() * 2.5, r, null, 1); }
    else for (let i = 0; i < 3; i++) tree(b, M, -5 + i * 5, r() * 6 - 3, 4 + r() * 4, r, null, 1);
  }
  // ベルモールの敷地（s, 横位置）。ここに当たる家並みは乱数だけ消費して描かず、ほかの街並みを変えない
  const mallAt = (s, l) => LM3 && s > 2562 && s < 2748 && l > 0 && l < 400;
  function backstreets(b, A, Z, r, hide) {
    for (const k of [-1, 1]) {
      const from = k < 0 ? 210 : 175, a = Math.max(A, from); if (a >= Z) continue;
      const busy = (s, l) => crossings.some(c => Math.abs(c - s) < 19 && l < 162) || Math.abs(s - OVER.c) < 46 || KEEP.some(q => q.k === k && s > q.a - 6 && s < q.b + 6 && l > q.l0 - 8 && l < q.l1 + 8), gone = (s, l) => mallAt(s, k * l);
      for (const l of [81, 165, 237, 309]) for (let s = a; s < Z; s += 10) if (!busy(s + 5, l) && !gone(s + 5, l)) b.ribbon('asphalt', s, Math.min(Z, s + 10), k * l - 2.6, k * l + 2.6, -0.03, '#e4e4e2');
      for (let s = Math.ceil(a / 40) * 40; s < Z; s += 40) {
        for (let l = 81; l < 320; l += 24) if (!busy(s, l + 12) && !gone(s, l + 12)) b.flat('asphalt', frame(s, k * (l + 12)), 0, -0.025, 0, 5, 24, '#e4e4e2');
        for (const d of [11.5, 28.5]) for (const base of [93, 165, 237]) for (let j = 0; j < 4; j++) { const l = base + (base === 93 ? 1 + j * 16.5 : 11 + j * 16.5), S = s + d; if (S < Z && !busy(S, l)) homes(gone(S, l) ? hide : b, frame(S, k * l), r, l > 135); }
      }
    }
  }
  function stationQuarter(b, r) { // 駅の西側と南北
    b.flat('lot', ID, -110, -0.07, 0, 380, 900, '#c9c6be');
    if (PLT) return;
    for (let z = -400; z <= 400; z += 40) b.flat('asphalt', ID, -205, -0.03, z, 150, 5, '#e4e4e2'); for (const x of [-140, -210, -280]) b.flat('asphalt', ID, x, -0.035, 0, 5, 860, '#e4e4e2');
    for (let z = -388; z < 390; z += 40) for (const d of [0, 17]) for (const x of [-153, -170, -190, -223, -240, -260]) if (Math.abs(z + d) < 130 && r() < 0.6) building(b, new T.Matrix4().makeTranslation(x, 0, z + d), 14, 12 + r() * 26, 12, ['office', 'hotel', 'apart'][r() * 3 | 0], r, 1, false); else homes(b, new T.Matrix4().makeTranslation(x, 0, z + d), r, true);
    for (const [z0, z1] of [[-390, -150], [215, 400]]) for (let z = z0; z < z1; z += 18) for (let x = -95; x < 74; x += 17) if (r() < 0.9) homes(b, new T.Matrix4().makeTranslation(x, 0, z), r, Math.abs(z) > 280);
  }
  // --- 陽東〜平出の沿道（yoto.glb）：現地で見た姿に合わせる区間 ---
  // 下り列車から見て右（南）が k=+1。建物は [部品, s, 正面の横位置, 間口, 奥行]
  const YOTO = !!GLB.yoto, YS = [2400, 3150], YV = [3150, 3602], yoto = ci => YOTO && ci >= 12 && ci <= 15, onYV = s => YOTO && s >= YV[0] && s < YV[1];
  const YB = [
    ['Dealer', 2575, -19, 48, 22], ['WhiteTower', 2651, -24, 16, 28, 5.2], ['Apart5', 2703.5, -27, 20, 14], ['Siding', 2724, -18.5, 10, 11], ['Hotel', 2752, -62, 11, 20], ['OldShop', 2794, -19.5, 18, 9], ['OrangeShop', 2946, -18, 18, 15], ['Garage', 3020, -18.5, 20, 18],
    ['Showroom', 2582, 22, 26, 12], ['Cube', 2602.5, 20.5, 9, 9], ['Cube', 2613.5, 22.5, 9, 9], ['Siding', 2752, 25, 10, 11], ['Cafe', 2845, 19, 14, 11], ['Corner', 2939, 16.25, 18, 10], ['GreyBox', 3318, 18, 30, 17]
  ];
  // 写真に合わせて建て直した建物と重なる、元データの建物は作らない。q=[s,lat] の列
  const yotoHit = q => { if (!YOTO) return false; const S = q.map(p => p[0]), L = q.map(p => p[1]), a = Math.min(...S), c = Math.max(...S), e = Math.min(...L), f = Math.max(...L); if (a > 3252 && c < 3312 && e > 8 && e < 46) return true; return YB.some(([, s, l, w, d, fw = 0]) => { const k = Math.sign(l), l0 = Math.min(l - k * fw, l + k * d), l1 = Math.max(l - k * fw, l + k * d), o = Math.max(0, Math.min(c, s + w / 2) - Math.max(a, s - w / 2)) * Math.max(0, Math.min(f, l1) - Math.max(e, l0)); return o > 0.12 * Math.min((c - a) * (f - e), w * (l1 - l0)); }); };
  // 歩道にはみ出す誤差は、道から離れる向きへ平行移動して直す
  const yotoShift = a => { const P = unpack(a, 2), q = P.map(p => projS(p[0], p[1], a[0])), k = Math.sign(q.reduce((t, p) => t + p[1], 0)), m = Math.min(...q.map(p => p[1] * k)); if (m > 16.3 || m < 5) return a; const p = sampleRoute(a[0]), d = (16.5 - m) * k, o = a.slice(0, 2); P.forEach(v => o.push((v[0] + p.nx * d) * 10, (v[1] + p.nz * d) * 10)); o.H = a.H; return o; };
  const YPOLE = [[], []]; // 電柱の位置 [s, 横]
  if (YOTO) { for (let s = 2414; s < 3262; s += 30) { let q = s; if (nearCross(q, 13)) q += nearCross(q + 8, 13) ? -14 : 8; if (Math.abs(q - 2939) < 11) q = 2951; YPOLE[0].push([q, 15.62]); } for (let s = 2408; s < 3150; s += 41) { let q = s; if (nearCross(q, 13)) q += nearCross(q + 10, 13) ? -15 : 10; YPOLE[1].push([q, -16.05]); } }
  const elecMat = new T.LineBasicMaterial({ color: 0x15171a, transparent: true, opacity: 0.6, depthWrite: false });
  const roadText = (() => { let m; return () => m || (m = (() => { const [c, x] = makeCanvas(128, 1024); x.fillStyle = '#fff'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.font = `800 118px ${JP}`; [...'バス専用'].forEach((t, i) => { x.save(); x.translate(64, 130 + i * 255); x.scale(1, 2.0); x.fillText(t, 0, 0); x.restore(); }); const t = toTex(c, false); return new T.MeshStandardMaterial({ color: col('#d58a2a'), alphaMap: t, transparent: true, opacity: 0.92, depthWrite: false, roughness: 0.8, polygonOffset: true, polygonOffsetFactor: -3, polygonOffsetUnits: -3 }); })()); })();
  function yotoSide(b, grp, ci) {
    if (!YOTO || ci < 12 || ci > 17) return;
    const r = rng(ci + 9107), A = ci * CH, Z = A + CH, inC = s => s >= A && s < Z, fr = (s, l, y = 0, rot = 0) => frame(s, l, y, true, rot), W = -Math.PI / 2, GR = '#dcdcda';
    YB.forEach(([k, s, l, w]) => { if (!inC(s)) return; const M = fr(s, l, 0, l > 0 ? Math.PI : 0); b.inst('YT_' + k, M); });
    // 電柱と、柱から柱へたるむ電線
    const L = [], wire = (P, Q, z, y, sag) => { const n = 6; let o = null; for (let i = 0; i <= n; i++) { const t = i / n, s = P[0] + (Q[0] - P[0]) * t, p = sampleRoute(s, P[1] + (Q[1] - P[1]) * t + z), v = [p.x, y - sag * 4 * t * (1 - t), p.z]; if (o) L.push(...o, ...v); o = v; } };
    YPOLE.forEach((T0, side) => T0.forEach(([s, l], i) => { if (!inC(s)) return; b.inst(i % 3 === 1 ? 'YT_PoleT' : 'YT_Pole', fr(s, l)); const N = T0[i + 1]; if (!N) return; const g = (N[0] - s) / 30; for (const z of [-0.87, 0.26, 0.87]) { wire([s, l], N, z, 11.6, 0.5 * g); wire([s, l], N, z, 10.7, 0.55 * g); } wire([s, l], N, 0.26, 9.2, 0.6 * g); if (!side) { wire([s, l], N, 0.3, 6.4, 0.45 * g); wire([s, l], N, 0.34, 6.3, 0.62 * g); } }));
    // 送電線の鉄塔
    if (inC(2528)) b.inst('YT_Pylon', fr(2528, -36));
    if (L.length) { const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(L, 3)); const q = new T.LineSegments(g, elecMat); grp.add(q); grp.userData.lod.fine.push(q); }
    // 高架橋に沿う車道の南側：歩道と、その外の砂利と枯れ草
    { const a = Math.max(A, 3150), z = Math.min(Z, 3296), q = { ground: 1, world: 1 }; if (z > a) { b.ribbon('asphalt', a, z, 12.45, 15.45, 0.13, '#d6d6d6', { ground: 1, v: 0.3 }); for (const [l, w] of [[12.25, 0.2], [15.45, 0.18]]) b.ribbon('kerb', a, z, l, l + w, 0.145, '#c9c6bc', { ground: 1, v: 1 / 2.4 }); b.ribbon('kerb', a, z, 12.24, 12.25, 0, '#a9a69d', { ground: 1, y1: 0.145, v: 1 / 2.4 }); b.ribbon('lot', a, z, 15.63, 22, 0.02, '#a3a099', { ...q, v: 0.22 }); for (let s = a; s < z; s += 1.1) { const w = 0.6 + r() * 0.7; tuft(b, fr(s, 16.3 + r() * 6.5, 0.02), 0, 0, w, w * 0.6, pick(r, ['#c9b076', '#bfae7c', '#a9a468', '#8f9a4e']), r); } } }
    if (ci > 15) return;
    const clip = (a, z, f) => { a = Math.max(a, A); z = Math.min(z, Z); if (z > a) f(a, z); };
    const lot = (m, a, z, l0, l1, y, hex) => clip(a, z, (p, q) => b.ribbon(m, p, q, Math.min(l0, l1), Math.max(l0, l1), y, hex, { world: 1, v: m === 'lot' ? 0.22 : 0.12 }));
    const fence = (k, a, z, l, y = 0) => { for (let s = a + 1; s < z; s += 2) if (inC(s)) b.inst(k, fr(s, l, y)); };
    const bays = (a, z, l, d, p) => { for (let s = a; s <= z; s += 2.6) if (inC(s)) { b.flat('paint', fr(s, l), 0, 0.052, 0, 0.12, 4.9, WHITE); if (s + 2.6 <= z && r() < p) carStatic(b, fr(s + 1.3, l, 0.05, d * Math.PI / 2 + (r() - 0.5) * 0.04), pick(r, CARCOL), Math.abs(l) > 34); } };
    const cars = (a, z, l, d, p) => { for (let s = a; s <= z; s += 2.9) if (inC(s) && r() < p) carStatic(b, fr(s, l + (r() - 0.5) * 0.7, 0.05, d * Math.PI / 2 + (r() - 0.5) * 0.1), pick(r, CARCOL), Math.abs(l) > 34); };
    const dry = (a, z, l0, l1, n) => { for (let s = a; s < z; s += 1 / n) if (inC(s)) { const w = 0.5 + r() * 0.6; tuft(b, fr(s + r() * 0.8, l0 + r() * (l1 - l0)), 0, 0, w, w * 0.8, pick(r, ['#d9c48c', '#c9b076', '#bfae7c', '#a9a468']), r); } };
    // 南（右手）：タイヤ店 → 砂利の駐車場 → 展示場 → 中古車置き場 → 枯れ草の空き地 → コインパーキング
    lot('asphalt', 2501, 2523, 15.8, 35, 0.04, GR);
    if (inC(2508)) { b.inst('YT_BlueGate', fr(2504.6, 18.0, 0.04, Math.atan2(-0.9, -0.45))); b.inst('YT_Canopy', fr(2511, 25.5, 0.04, Math.PI)); b.inst('YT_Tyres', fr(2518.6, 18.4, 0.04, 0.05)); b.inst('YT_Tyres', fr(2520, 22.4, 0.04, 1.6)); for (const s of [2513.5, 2516.4]) { const M = fr(s, 16.25, 0.04); b.cyl('metal', M, 0, 1.2, 0, 0.014, 0.014, 2.4, '#d9dcdc', 5); b.box('plain', M, 0.27, 1.5, 0, 0.5, 1.6, 0.012, '#c5272d', { all: 1 }); } }
    lot('lot', 2523, 2557, 15.8, 35, 0.035, '#8e8c87'); for (let s = 2524; s < 2556; s += 4) if (inC(s)) b.box('plain', fr(s + 2, 16.0), 0, 0.35, 0, 4, 1.0, 0.2, '#b4b0a6'); fence('YT_NetW', 2524, 2556, 16.0, 0.84); cars(2526, 2546, 20.5, 1, 0.75); cars(2526, 2552, 29, -1, 0.7); dry(2524, 2556, 16.4, 17.4, 1.1); if (inC(2551)) b.inst('YT_AdBoard', fr(2551, 21.5, 0, W - 0.25));
    lot('asphalt', 2557, 2618, 15.8, 38, 0.04, GR); fence('YT_NetB', 2566, 2598, 15.98); bays(2568, 2596, 18.7, 1, 0.3); fence('YT_NetB', 2606, 2618, 15.98); if (inC(2562)) for (const l of [20, 21.5]) for (let i = 0; i < 4; i++) b.flat('paint', fr(2560 + i * 1.6, l), 0, 0.052, 0, 1.0, 0.14, WHITE);
    lot('lot', 2618, 2700, 15.8, 19.2, 0.035, '#8d897f'); dry(2619, 2699, 16.1, 18.9, 1.5); lot('asphalt', 2618, 2700, 19.2, 36, 0.04, GR); fence('YT_NetB', 2618, 2686, 19.2); cars(2621, 2684, 22.4, 1, 0.88); cars(2621, 2684, 29.5, -1, 0.85);
    lot('asphalt', 2700, 2759, 15.8, 38, 0.04, GR); if (inC(2702)) b.inst('YT_PSign', fr(2702, 16.9, 0.04, W)); fence('YT_NetB', 2706, 2744, 15.98); bays(2708, 2742, 18.9, 1, 0.6); bays(2708, 2742, 28.6, -1, 0.6);
    // 交差点の先：低木を植えた砂利の植え込みと、奥の広い駐車場
    lot('lot', 2787, 2836, 15.8, 19.6, 0.06, '#8b867d'); fence('YT_NetW', 2789, 2835, 19.6); lot('asphalt', 2786, 2872, 19.6, 95, 0.03, GR); bays(2790, 2832, 22.4, 1, 0.75); for (const [l, d] of [[38, -1], [43.2, 1], [58, -1], [63.2, 1], [78, -1]]) bays(2790, 2868, l, d, 0.6);
    for (let i = 0; i < 26; i++) { const s = 2789 + r() * 46, l = 16.5 + r() * 2.4, k = r(); if (!inC(s)) continue; if (k < 0.55) { if (KIND.Hedge) tuft(b, fr(s, l, 0.05), 0, 0, 0.9 + r() * 0.6, 0.8 + r() * 0.5, pick(r, ['#8f9a4e', '#a8824c', '#7c8a4a', '#9c5a44']), r); } else if (k < 0.62) tree(b, fr(s, l, 0.05), 0, 0, 2.6 + r() * 0.8, r, 'cherry', 0, 1); else b.geo('plain', fr(s, l).multiply(new T.Matrix4().makeScale(0.2 + r() * 0.16, 0.14, 0.2)), sphereG, pick(r, ['#8f8a80', '#a39c90', '#77736b'])); }
    if (inC(2816)) for (const s of [2816, 2820.5]) b.inst('YT_BackPanel', fr(s, 18.0, 0.05, Math.PI / 2 - 0.12));
    // 標識・ポストコーン・路面の文字
    for (const s of [2562, 2985]) if (inC(s)) b.inst('YT_Sign', fr(s, 12.85, 0.15, W)); if (inC(2742)) b.inst('YT_Sign', fr(2742, 12.85, 0.15, W));
    for (const [s, l] of [[2786.5, 4.0], [2790, 4.0], [2793.5, 4.0], [2509, -4.0], [2512.5, -4.0], [2752, -4.0], [2755, -4.0], [2758, -4.0]]) if (inC(s)) b.inst('YT_Cone', fr(s, l));
    for (const s of [2546, 2690, 2900]) if (inC(s)) { const q = new T.Mesh(new T.PlaneGeometry(1.7, 13.6), roadText()); q.applyMatrix4(fr(s, 10.4, 0.024).multiply(new T.Matrix4().makeRotationY(-Math.PI / 2)).multiply(new T.Matrix4().makeRotationX(-Math.PI / 2))); q.receiveShadow = true; grp.add(q); grp.userData.lod.fine.push(q); }
    // 北（左手）：販売店などの前庭
    for (const [a, z, l] of [[2549, 2601, 19], [2641, 2661, 18.8], [2692, 2715, 27], [2718, 2730, 18.5], [2784, 2804, 19.5], [2936, 2956, 18], [3009, 3034, 18.5]]) lot('asphalt', a, z, -l, -15.8, 0.04, GR);
    cars(2694, 2712, -21.5, -1, 0.7); if (inC(2560)) for (const s of [2556, 2562]) carStatic(b, fr(s, -17.4, 0.04), pick(r, CARCOL)); cars(3013, 3022, -21, -1, 0.7);
  }

  // --- 区画の生成 ---
  const CH = 200, chunks = new Map();
  const wireMat = new T.LineBasicMaterial({ color: 0x0a0a0b, transparent: true, opacity: 0.75, depthWrite: false });
  // 路面の「軌道敷内通行禁止」
  const noEntryG = new T.PlaneGeometry(1.25, 12.5).rotateX(-Math.PI / 2);
  const noEntryMat = (() => { let m; return () => m || (m = (() => { const [c, x] = makeCanvas(128, 1280); x.fillStyle = '#fff'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.font = `800 104px ${JP}`; [...'軌道敷内通行禁止'].forEach((q, i) => { x.save(); x.translate(64, 80 + i * 160); x.scale(1, 1.38); x.fillText(q, 0, 0); x.restore(); }); const k = toTex(c, false); return new T.MeshStandardMaterial({ color: col('#f1efe6'), alphaMap: k, transparent: true, opacity: 0.9, depthWrite: false, roughness: 0.8, polygonOffset: true, polygonOffsetFactor: -3, polygonOffsetUnits: -3 }); })()); })();
  const westSkip = s => (s > -330 && s < -232) || (s > -6920 && s < -6880) || s < -9596 || s > -20; // 架線柱を立てない所（駅の中・高速道路の下・終点）
  let WESTG = null; // west.js（関数がそろったあとで作る）
  function makeChunk(ci) {
    const grp = new T.Group(); grp.userData.own = []; grp.userData.lod = { hi: [], lo: [], fine: [], hHi: [], hLo: [] }; const b = new Batch(), hide = new Batch(), r = rng(ci + 11), s0 = Math.max(-WEST, ci * CH), s1 = Math.min(ROUTE_LEN, (ci + 1) * CH), W0 = Math.max(s0, WEND), wst = ci < 0;
    if (HERO3 && Q.tier !== 'low') { b.hb = new Batch(); b.lb = new Batch(); }
    const inC = s => s >= s0 && s < s1, sT = Math.min(s1, TRACK_END), zn = ci === 0 ? 'downtown' : zoneOf(s0 + 100);
    // 軌道（全区間）
    const beds = [];
    if (wst) { for (let p = W0; p < sT;) { const g = q => isIsle(q - 46) ? 2 : q < -8450 ? 1 : 0, k = g(p); let q = p; while (q < sT && g(q) === k) q = Math.min(sT, q + 2); if (k < 2) beds.push([k ? 'ballast' : 'bed', p, q]); p = q; } }
    else if (s0 < 119) beds.push(['bed', s0, Math.min(s1, 119)]);
    if (!wst) { let p = Math.max(s0, 119); while (p < sT) { const st = isStreet(p); let q = p; while (q < sT && isStreet(q) === st) q = Math.min(sT, q + 10); beds.push([st ? 'bed' : 'ballast', p, q]); p = q; } }
    for (const [m, a, c] of beds) {
      b.ribbon(m, a, c, -3.35, 3.35, 0, '#fff', { u: [0, 1], v: m === 'bed' ? 0.16 : 0.18, dy: bedUp });
      const top = { dy: railUp };
      for (const l of [LANE_LRT_MAIN, LANE_LRT_OPP]) for (const g of [-0.5335, 0.5335]) {
        const x = l + g; b.ribbon('paint', a, c, x - 0.085, x + 0.085, -0.010, '#34322f', top); b.ribbon('rail', a, c, x - 0.036, x + 0.036, 0, '#fff', top);
        if (m !== 'bed') { b.ribbon('rail', a, c, x - 0.036, x - 0.0361, -0.154, '#fff', { y1: -0.004, dy: railUp }); b.ribbon('rail', a, c, x + 0.036, x + 0.0361, -0.004, '#fff', { y1: -0.154, dy: railUp }); }
      }
    }
    // 架線は線で描き、遠くでも途切れないようにする
    if (s0 < sT) for (const l of [LANE_LRT_MAIN, LANE_LRT_OPP]) { const q = []; for (let s = W0; ; s = Math.min(sT, s + 4)) { const p = sampleRoute(s, l + Math.sign(l) * isleOff(s)); q.push(new T.Vector3(p.x, p.y + 5.03, p.z)); if (s >= sT) break; } const g = new T.BufferGeometry().setFromPoints(q); grp.add(new T.Line(g, wireMat)); }
    for (let s = wst ? Math.ceil(W0 / 36) * 36 : Math.max(12, Math.ceil(s0 / 36) * 36); s < sT; s += 36) if (!(wst && westSkip(s)) && !nearCross(s, 13) && !nearX(s, 1.5) && !(s > 3864 && s < 3924) && !(s > 48 && s < 72)) catenary(b, s, isStreet(s) || s < 119);
    if (ci === 0) for (const s of [90]) catenary(b, s, true);
    STATIONS.forEach(st => { if (inC(st.sd[0])) { if (isIsle(st.sd[0])) WESTG.isle(b, st, grp, r); else station(b, st, grp, r); } });
    if (ci === 0) terminus(b, grp, r);

    // 区画を「道路」「陸橋」「専用軌道・高架」に分けて作る
    const typ = s => inOver(s + 5) ? 2 : isStreet(s) ? 1 : 0, segs = [];
    for (let p = wst ? s0 : Math.max(s0, 119); p < s1;) { const k = typ(p); let q = p; while (q < s1 && typ(q) === k) q = Math.min(s1, (Math.floor(q / 10) + 1) * 10); segs.push([p, q, k]); p = q; }
    for (const [A, Z, k] of segs) if (k) street(A, Z, k === 2); else if (wst) WESTG.open(b, grp, r, A, Z); else rural(b, grp, r, A, Z);
    if (wst) WESTG.chunk(b, grp, r, ci, s0, s1);
    if (PLT && !isReal(ci)) plateauTown(b, grp, ci); if (isReal(ci) && ci < 25) realTown(b, grp, r, ci); if (ci >= 23) town(b, grp, r, ci);
    landmarks(b, grp, r, inC); if (LM3) sites(b, grp, ci); yotoSide(b, grp, ci);
    b.lift = null; b.build(grp); if (b.hb) for (const [q, L] of [[b.hb, 'hHi'], [b.lb, 'hLo']]) { const n = grp.children.length; q.build(grp); grp.userData.lod[L] = grp.children.slice(n); }
    grp.userData.lod.hHi.forEach(m => { m.visible = false; }); worldGroup.add(grp); return grp;

    function street(A, Z, ov) {
      const inS = s => s >= A && s < Z, yo = yoto(ci) && !ov;
      const W1 = oneLane((A + Z) / 2), KX = W1 ? 9.05 : 12.25, FL = flushAt(A), EX = wst ? 6.0 : 5.5;
      const pavedW = isReal(ci) || wst ? 0 : zn === 'downtown' || zn === 'city' ? 330 : 0;
      if (ov) overpass(b, grp, r, A, Z); else if (wst) { // 軌道と車道で高さが違う所（東武宇都宮駅前の段丘）があるので、軌道敷と両側の車道を別の面にする
        b.ribbon('asphalt', A, Z, -5.96, 5.96, 0, '#fff', { v: 0.15, rail: 1 }); for (const k of [-1, 1]) b.ribbon('asphalt', A, Z, k < 0 ? -12.25 : 5.96, k < 0 ? -5.96 : 12.25, 0, '#fff', { v: 0.15, ground: 1 });
      } else b.ribbon('asphalt', A, Z, -12.25, 12.25, 0, '#fff', { v: 0.15 });
      if (pavedW) for (const k of [-1, 1]) b.ribbon('lot', A, Z, k < 0 ? -pavedW : 15.6, k < 0 ? -15.6 : pavedW, -0.05, '#c9c6be', { world: 1 });
      const gaps = ov ? [[A, Math.min(Z, OVER.c - 14)], [Math.max(A, OVER.c + 14), Z]].filter(g => g[1] > g[0]) : cutRange(A, Z, 8.2);
      for (const [p, q] of gaps) for (const k of [-1, 1]) {
        const L = (x, y) => k < 0 ? [-y, -x] : [x, y];
        for (const [p1, q1] of sideGaps(p, q, k)) {
        if (yo) { b.ribbon('asphalt', p1, q1, ...L(12.45, 15.62), 0.15, '#d6d6d6', { v: 0.3 }); b.ribbon('kerb', p1, q1, ...L(15.62, 15.8), 0.165, '#c9c6bc', { v: 1 / 2.4 }); } // アスファルトの歩道と、敷地側のコンクリートの縁
        else b.ribbon('pave', p1, q1, ...L(KX + 0.2, 15.8), 0.15, zn === 'industry' ? '#cfcac0' : '#efe4d6', { v: 0.3 });
        // 縁石：上面・面取り・立ち上がりと、車道側の街渠（がいきょ）
        b.ribbon('kerb', p1, q1, ...L(KX, KX + 0.2), 0.16, '#c3c1b9', { v: 1 / 2.4 }); if (k > 0) b.ribbon('kerb', p1, q1, KX - 0.03, KX, 0.13, '#d2d0c8', { y1: 0.16, v: 1 / 2.4, bev: 1 }); else b.ribbon('kerb', p1, q1, -KX, 0.03 - KX, 0.16, '#d2d0c8', { y1: 0.13, v: 1 / 2.4, bev: 1 });
        b.ribbon('paint', p1, q1, ...L(KX - 0.23, KX - 0.10), 0.012, '#6f6d68'); b.ribbon('paint', p1, q1, ...L(KX - 0.10, KX - 0.035), 0.014, '#33322f');
        if (k > 0) b.ribbon('kerb', p1, q1, KX - 0.04, KX - 0.03, 0, '#8f8d87', { y1: 0.13, v: 1 / 2.4 }); else b.ribbon('kerb', p1, q1, 0.03 - KX, 0.04 - KX, 0.13, '#8f8d87', { y1: 0, v: 1 / 2.4 });
        if (!yo) b.ribbon('tactile', p1, q1, ...L(14.0, 14.3), 0.156, YEL, { u: [0, 1], v: 1 / 0.3 }); }
        b.ribbon('paint', p, q, ...L(KX - 0.40, KX - 0.25), 0.02, WHITE); b.ribbon('paint', p, q, ...(ov ? L(8.15, 8.3) : L(EX, EX + 0.15)), 0.02, WHITE);
        if (k > 0 && q > TRACK_END) { const m = Math.max(p, TRACK_END + 1); b.ribbon('grass', m, q, -3.35, 3.35, 0.09, '#d6f7a4', { world: 1 }); for (let s = Math.ceil(m / 12) * 12 + 6; s < q; s += 12) tree(b, frame(s, 0, 0.1), 0, 0, 5 + r() * 2.5, r, 'zelkova'); }
      }
      // 併用軌道の境目：段差のない黄色い線と反射びょう。柵・植え込み・縁石は置かない
      if (FL && !ov) for (const [p, q] of cutRange(A, Z, 12.4)) for (const k of [-1, 1]) { b.ribbon('paint', p, q, ...(k < 0 ? [-3.66, -3.50] : [3.50, 3.66]), 0.02, YEL); for (let s = Math.ceil(p / 10) * 10; s < q; s += 10) if (!midUse(s, k, 1)) { const M = frame(s + 5, k * 3.86); b.box('plain', M, 0, 0.022, 0, 0.16, 0.044, 0.11, '#d8d8d0', { all: 1 }); for (const e of [-1, 1]) b.quad('lamp', M, e > 0 ? [[0.082, 0.008, 0.045], [0.082, 0.008, -0.045], [0.082, 0.038, -0.045], [0.082, 0.038, 0.045]] : [[-0.082, 0.008, -0.045], [-0.082, 0.008, 0.045], [-0.082, 0.038, 0.045], [-0.082, 0.038, -0.045]], '#ffcf3a'); } }
      if (FL && !ov) for (let s = Math.ceil((A - 40) / 100) * 100 + 40; s < Z - 6; s += 100) for (const k of [-1, 1]) if (s > A + 6 && !midUse(s, k, 7) && !nearCross(s, 21) && Math.abs(deckY(s)) < 0.02) { const q = new T.Mesh(noEntryG, noEntryMat()); q.applyMatrix4(slopeF(s, k * 4.72, 0.024).multiply(new T.Matrix4().makeRotationY(k < 0 ? -Math.PI / 2 : Math.PI / 2))); q.receiveShadow = true; grp.add(q); grp.userData.lod.fine.push(q); }
      if (!FL || ov) for (const [p, q] of ov ? gaps : cutRange(A, Z, 12.4)) for (const k of [-1, 1]) b.ribbon('plain', p, q, ...(k < 0 ? [-3.5, -3.35] : [3.35, 3.5]), 0.10, CURB);
      for (let s = Math.ceil(A / 10) * 10; s < Z && !ov; s += 10) if (!nearCross(s, 13)) for (const k of [-1, 1]) {
        const M = slopeF(s, k * 8.75); if (!W1) b.flat('paint', M, 0, 0.02, 0, 5, 0.14, WHITE);
        if (FL) { if (!midUse(s, k, 5.4) && midUse(s, k, 9) && Math.abs(deckY(s)) < 0.02) { const Q = slopeF(s, k * 4.6); for (let i = -2; i < 3; i++) b.quad('paint', Q, [[i * 2 - 0.6, 0.02, 0.7], [i * 2 - 0.25, 0.02, 0.7], [i * 2 + 0.6, 0.02, -0.7], [i * 2 + 0.25, 0.02, -0.7]], WHITE, undefined, true); } continue; }
        // 陽東〜平出：北側は車道との間に柵、南側は白い斜線
        if (yo) { if (k < 0) { for (const e of [-2.5, 2.5]) if (!midUse(s + e, k, 3) && !nearCross(s + e, 14.5)) b.inst('YT_Pipe', frame(s + e, -3.78)); } else if (!midUse(s, k, 5.4)) { const Q = frame(s, 4.55); for (let i = -1; i < 2; i++) b.quad('paint', Q, [[i * 3.33 - 1.25, 0.02, 0.92], [i * 3.33 - 0.25, 0.02, 0.92], [i * 3.33 + 1.25, 0.02, -0.92], [i * 3.33 + 0.25, 0.02, -0.92]], WHITE, undefined, true); } continue; }
        // 線路と車道の間：植栽帯（ホームと右折車線の前後以外）
        if (!midUse(s, k, 5.4) && !midUse(s, k, 12) && s % 30 !== 0) { const Q = frame(s, k * 4.5), hc = ['#ffffff', '#f2fbdc', '#fffbe0'][r() * 3 | 0], turn = r() < 0.5 ? Math.PI : 0; r(); r();
          if (STREET3) { const v = 'ABC'[Math.abs(s / 10 + (k > 0 ? 1 : 0)) % 3 | 0], P = frame(s, k * 4.5, 0, false, turn); b.inst('Planter_' + v, P, hc); b.inst('PlanterLow_' + v, P, hc); b.flat('under', Q, 0, 0.022, 0, 9.0, 2.5, '#fff', 0, [[0, 0], [1, 0], [1, 1], [0, 1]]); }
          else { b.box('plain', Q, 0, 0.1, 0, 8, 0.2, 1.5, CURB); b.box('plain', Q, 0, 0.42, 0, 7.6, 0.5, 1.1, '#4d6b35'); } }
        else if (!midUse(s, k, 5.4)) { const Q = frame(s, k * 4.5); for (let i = -2; i < 3; i++) b.quad('paint', Q, [[i * 2 - 0.7, 0.02, 0.8], [i * 2 - 0.2, 0.02, 0.8], [i * 2 + 0.7, 0.02, -0.8], [i * 2 + 0.2, 0.02, -0.8]], WHITE, undefined, true); }
      }
      crossings.forEach(c => { if (inS(c)) crossing(b, c, r); });
      if (pavedW && !PLT) backstreets(b, A, Z, r, hide);
      for (let s = Math.ceil(A / 28) * 28; s < Z; s += 28) for (const k of [-1, 1]) if (!nearCross(s, 12) && !(wst && s > -6922 && s < -6878) && !atJn(s, k, 2.5) && !(ov && Math.abs(s - OVER.c) < 17)) {
        if (yo) { if ((s / 28) % 2 === 0) streetLamp(b, s, k, '#a9afb2'); continue; }
        if ((s / 28) % 2 === 0) streetLamp(b, s, k); else if (STREET3) b.inst('TreePit', frame(s, k * 13.2, 0.15)); if ((s / 28) % 2 !== 0) tree(b, frame(s, k * 13.2, 0.15), 0, 0, (zn === 'downtown' ? 7.5 : 6.5) + r() * 2, r, 0, 0, 1);
        if (!ov && r() < (zn === 'downtown' ? 0.8 : zn === 'city' ? 0.55 : 0.3) && s + 14 < Z && !nearCross(s + 9, 15) && !atJn(s + 9, k, 4)) streetItem(b, frame(s + 9, k * 15.25, 0.16, false, k > 0 ? Math.PI : 0), r);
      }
      // 青い案内標識
      crossings.forEach((c, i) => { const s = c - 48; if (inS(s) && !ov && i % 2 === 0) {
        const M = frame(s, -12.9); b.cyl('metal', M, 0, 3.4, 0, 0.12, 0.15, 6.8, '#c9cccd', 9); b.box('metal', M, 0.1, 6.0, 3, 0.12, 0.12, 6, '#c9cccd', { all: 1 });
        const p = sampleRoute(s, -9.0), h = new T.Object3D(); h.position.set(p.x, p.y + 5.7, p.z); h.rotation.y = p.heading - Math.PI / 2; grp.add(h);
        const own = grp.userData.own.length, sub = new T.Group(); sub.userData.own = grp.userData.own; bigSign(sub, s < 0 ? (s > -5400 ? '国道119号  ↑大谷・日光' : '大谷街道  ↑大谷') : s < OVER.c ? '鬼怒通り  ↑国道4号' : s < 3150 ? '鬼怒通り  ↑平出・芳賀' : s < 12030 ? 'ゆいの杜  ↑芳賀' : '芳賀工業団地  ↑高根沢', 5.4, 1.9, 0, 0, 0, 0, '#0a3f9c', '#fff'); h.add(sub);
      } });
      // 沿道の建物（実データの区間は realTown で作る）
      if (!isReal(ci) && !PLT) for (const k of [-1, 1]) {
        let s = Math.max(A, A < 200 ? (k < 0 ? 176 : 150) : A) + r() * 2;
        while (s < Z - 6) {
          const kinds = zn === 'city' && k > 0 && s > 1950 && s < 2650 ? ['house', 'house', 'apart', 'house'] : { downtown: ['hotel', 'office', 'apart', 'glass', 'apart', 'hotel'], city: ['apart', 'house', 'office', 'apart', 'house', 'office'], industry: ['factory', 'factory', 'office'], suburb: ['house', 'house', 'office', 'house'] }[zn] || ['house'];
          const kind = kinds[r() * kinds.length | 0];
          let w = kind === 'factory' ? 42 + r() * 40 : kind === 'house' ? 9 + r() * 5 : 13 + r() * 12;
          w = Math.min(w, Z - s - 1); if (w < 7) break;
          const mid = s + w / 2;
          const cx = crossings.find(c => mid + w / 2 > c - 13 && mid - w / 2 < c + 13);
          if (cx) { s = cx + 13.2; continue; }
          const curv = LIMIT_ZONES.some(q => mid > q.s0 - 20 && mid < q.s1 + 20);
          if (ov && Math.abs(mid - OVER.c) < 17 + w / 2) { s = OVER.c + 17.5; if (s < A) s = A; if (mid > OVER.c) s = mid + 4; continue; }
          if (reserved(mid, k, w) || curv) { s += 8; continue; }
          const set = zn === 'industry' ? 34 : zn === 'suburb' ? 11 : 0, d = kind === 'factory' ? 34 : kind === 'house' ? 9 : 14 + r() * 5;
          const h = kind === 'factory' ? 9 + r() * 6 : kind === 'house' ? 6 : zn === 'downtown' ? 19 + r() * 27 : 11 + r() * 20 * (zn === 'city' ? 1 : 0.3);
          const hh = kind === 'house' ? h : Math.round(h / 3.25) * 3.25 + 0.6;
          const b0 = mallAt(mid, k * 30) ? hide : b; yard = 0.6 + set; front(b0, frame(mid, k * (16.4 + set + d / 2)), w - (zn === 'downtown' ? 0.8 : 2.4), hh, d, kind, r, -k, kind !== 'factory' && r() < (zn === 'downtown' ? 0.9 : 0.6)); yard = 9;
          if (zn === 'downtown' || zn === 'city') { // 裏の列
            const h2 = 7 + r() * (zn === 'downtown' ? 34 : 18) + (zn === 'downtown' ? 8 : 0); building(b0, frame(mid, k * (48 + r() * 8)), Math.max(8, w - 3), h2, 13, h2 > 14 ? 'apart' : 'house', r, -k, false);
            if (r() < 0.4) tree(b0, frame(mid, k * (37 + r() * 3)), 0, 0, 5 + r() * 3, r);
          } else if (zn === 'suburb') {
            for (let q = 0; q < 7; q++) if (q < 2 || r() < 0.85) building(b, frame(mid, k * (44 + q * 17)), 10, 5.8, 8.5, 'house', r, -k, false);
            if (r() < 0.6) carStatic(b, frame(mid, k * 20, 0, false, Math.PI / 2), ['#d9dcdf', '#22262c', '#9c2a24', '#35506e'][r() * 4 | 0]);
          } else { // 工業団地：生垣と緑地
            for (let q = -w / 2; q < w / 2; q += 9) { tree(b, frame(mid + q, k * (22 + r() * 8)), 0, 0, 6 + r() * 4, r); }
            b.box('plain', frame(mid, k * 17.6), 0, 0.5, 0, w - 1, 1.0, 1.1, '#4a6834');
          }
          s += w + (zn === 'downtown' ? 0.6 : zn === 'suburb' ? 7 : 3);
        }
      }
      if (!isReal(ci) && (zn === 'suburb' || zn === 'industry')) { // 電柱と電線
        for (let s = Math.ceil(A / 40) * 40; s < Z; s += 40) { const M = frame(s, 15.4); b.cyl('plain', M, 0, 5, 0, 0.13, 0.19, 10, '#a09c94', 8); b.box('metal', M, 0, 9.3, 0, 0.1, 0.1, 1.8, '#6d6f71', { all: 1 }); b.cyl('metal', M, 0.35, 7.6, 0, 0.26, 0.26, 0.8, '#a9adb0', 9); }
        for (const l of [14.6, 15.4, 16.2]) { b.ribbon('metal', A, Z, l - 0.015, l + 0.015, 9.4, '#1c1c1c', { v: 1 }); b.ribbon('metal', A, Z, l - 0.015, l + 0.015, 9.39, '#1c1c1c', { flip: 1 }); }
      }
      if (isReal(ci) || (zn !== 'downtown' && zn !== 'city')) b.ribbon('grass', A, Z, ci > 24 ? -620 : -170, ci > 24 ? 620 : 170, ci > 24 ? -0.13 : -0.09, '#fff', { world: 1, v: 0.1, ground: 1 });
    }
  }

  // 峰立体：擁壁つきの取付部と、国道4号をまたぐ桁
  const OPEN = [OVER.c - 28, OVER.c + 28];
  function overpass(b, grp, r, A, Z) {
    b.ribbon('asphalt', A, Z, -7.42, 7.42, 0, '#fff', { v: 0.15 });
    for (const k of [-1, 1]) {
      const L = (x, y) => k < 0 ? [-y, -x] : [x, y];
      b.ribbon('asphalt', A, Z, ...L(7.7, 12.25), 0, '#fff', { v: 0.15 });
      b.ribbon('paint', A, Z, ...L(3.72, 3.87), 0.02, WHITE); b.ribbon('paint', A, Z, ...L(6.95, 7.1), 0.02, WHITE);
      for (let s = A; s < Z; s += 5) { // 高欄と側壁
        const e = s + 5, p = sampleRoute(s), q = sampleRoute(e), at = (P, l, y) => [P.x + P.nx * l * k, y, P.z + P.nz * l * k];
        const y0 = railY(s), y1 = railY(e), open = s >= OPEN[0] - 1 && s < OPEN[1] - 1, h = 0.95, f = (...v) => k > 0 ? v : v.reverse();
        const lo = open ? [y0 - 1.5, y1 - 1.5] : [-0.1, -0.1];
        b.quad('plain', null, f(at(p, 7.68, lo[0]), at(q, 7.68, lo[1]), at(q, 7.68, y1 + h), at(p, 7.68, y0 + h)), s % 10 ? '#c6c2b8' : '#beb9ae');
        b.quad('plain', null, f(at(q, 7.4, y1 - 0.1), at(p, 7.4, y0 - 0.1), at(p, 7.4, y0 + h), at(q, 7.4, y1 + h)), '#d5d2c9');
        b.quad('plain', null, f(at(p, 7.68, y0 + h), at(q, 7.68, y1 + h), at(q, 7.4, y1 + h), at(p, 7.4, y0 + h)), '#dedbd3');
        const M = frame(s + 2.5, k * 7.44); b.box('metal', M, 0, 1.35, 0, 5.02, 0.07, 0.07, '#8d9598', { all: 1 }); b.box('metal', M, 0, 1.12, 0, 0.07, 0.4, 0.07, '#8d9598');
      }
    }
    if (OVER.c >= A && OVER.c < Z) {
      const M = frame(OVER.c, 0, 0, true), H = railY(OVER.c);
      for (const z of [-5.6, -2, 2, 5.6]) b.box('metal', M, 0, H - 0.95, z, 56, 1.3, 0.5, '#6f8f86', { all: 1 }); // 鋼桁
      b.box('plain', M, 0, H - 0.22, 0, 56.4, 0.24, 14.7, '#b9b5ab', { all: 1 });
      for (const x of [-28, 28]) b.box('plain', M, x + Math.sign(x) * 0.6, H / 2 - 0.9, 0, 1.2, H - 1.6, 15.2, '#bfbbb0');
      for (const x of [-15, 15]) { b.box('plain', M, x, H - 2.1, 0, 1.3, 0.9, 13, '#c2beb4', { all: 1 }); for (const z of [-4.4, 4.4]) b.cyl('plain', M, x, (H - 2.4) / 2, z, 0.6, 0.6, H - 2.4, '#b8b4a9', 12); }
      // 国道4号（片側2車線＋中央分離帯）と峰町交差点
      b.flat('asphalt', M, 0, 0.012, 0, 23.6, 560, '#f0f0ee'); b.flat('lot', M, 0, -0.06, 0, 190, 560, '#c9c6be');
      for (const k of [-1, 1]) {
        b.box('plain', M, 0, 0.12, k * 150, 1.6, 0.26, 256, CURB); b.box('plain', M, 0, 0.4, k * 150, 1.0, 0.5, 254, '#4d6b35');
        for (const e of [-1, 1]) { b.flat('paint', M, e * 11.2, 0.03, k * 150, 0.15, 262, WHITE); b.flat('pave', M, e * 13.6, 0.1, k * 148, 3.4, 262, '#e6dccf'); }
        for (let z = 22; z < 276; z += 10) for (const e of [-1, 1]) b.flat('paint', M, e * 5.9, 0.03, k * z, 0.15, 5, WHITE);
        b.flat('paint', M, k * 5.9, 0.035, -k * 18.4, 10.4, 0.45, WHITE);
        for (let x = -10.8; x <= 10.8; x += 1.2) b.flat('paint', M, x, 0.035, k * 14.6, 0.6, 3.2, WHITE);
        for (let z = 8.2; z < 12; z += 1.1) for (const e of [-1, 1]) b.flat('paint', M, e * 13.4, 0.035, k * z, 2.8, 0.55, WHITE);
        for (let i = 0; i < 8; i++) for (const e of [-1, 1]) if (i > 1 && !PLT) { // 国道沿いの店舗・ビル
          const kind = ['office', 'house', 'apart', 'office', 'house'][r() * 5 | 0], h = kind === 'house' ? 6 : 10 + (r() * 5 | 0) * 3.25;
          building(b, M.clone().multiply(new T.Matrix4().makeRotationY(Math.PI / 2).setPosition(e * 26, 0, k * (28 + i * 27))), 18 + r() * 5, h, 14, kind, r, e < 0 ? 1 : -1, r() < 0.7);
        }
        for (let z = 40; z < 270; z += 32) for (const e of [-1, 1]) tree(b, M, e * 13.6, k * z, 5 + r() * 2, r);
      }
      const g = new T.Group(); g.userData.own = grp.userData.own; g.applyMatrix4(M); grp.add(g);
      // 桁の側面の道路名、国道の案内標識
      bigSign(g, '峰立体  国道4号', 9, 0.8, 0, H - 0.55, 7.9, 0, '#0a3f9c', '#fff'); bigSign(g, '峰立体  国道4号', 9, 0.8, 0, H - 0.55, -7.9, Math.PI, '#0a3f9c', '#fff');
    }
    for (const [s, k] of [[1085, -1], [1275, 1]]) if (s >= A && s < Z) { // 橋上の案内
      const g = new T.Group(); g.userData.own = grp.userData.own; g.applyMatrix4(frame(s, k * 7.9)); grp.add(g);
      const gb = new Batch(), y = railY(s); gb.cyl('metal', null, 0, (y + 4.6) / 2, 0, 0.09, 0.12, y + 4.6, '#c9cccd', 8); gb.build(g);
      bigSign(g, k < 0 ? '下 国道4号  日光・小山' : '下 国道4号  日光・小山', 4.4, 1.2, 0, y + 4.0, k * 0.9, -k * -Math.PI / 2 * 1, '#0a3f9c', '#fff');
    }
  }
  // 高架の下をくぐる一般道
  const FUMI = REAL.X.map(x => x[0]).filter((s, i, a) => s > 3950 && s < 4540 && a.indexOf(s) === i); // 平石の道路との平面交差

  const DEPOT = [3500, 3900], BRIDGE = [4800, 5620], RIVER = [4960, 5460], riverY = terrainY((RIVER[0] + RIVER[1]) / 2) - 0.06;
  function reserved(s, k, w = 0) { const h = w / 2; return LAND.some(l => l.k === k && s + h > l.a && s - h < l.b); }
  const LAND = [{ k: -1, a: 9040, b: 9190 }, { k: 1, a: 13760, b: 13960 }, { k: -1, a: 13800, b: 13960 }, { k: 1, a: 14420, b: 14560 }];

  // --- 鬼怒川：蛇行する二筋の流れと砂利の中州。起伏のある河原を水面が切ることで、岸の形が自然に決まる ---
  const rvN = (x, z) => { const i = Math.floor(x), j = Math.floor(z), f = x - i, g = z - j, h = (a, b) => { const v = Math.sin(a * 127.1 + b * 311.7) * 43758.5453; return v - Math.floor(v); }, u = f * f * (3 - 2 * f), w = g * g * (3 - 2 * g); return (h(i, j) * (1 - u) + h(i + 1, j) * u) * (1 - w) + (h(i, j + 1) * (1 - u) + h(i + 1, j + 1) * u) * w; };
  function riverH(x, z) { // 水面を0とした地面の高さ
    const a = Math.abs(x - (-64 + 26 * Math.sin(z * 0.0062 + 0.6) + 12 * Math.sin(z * 0.017 + 2))) - (50 + 12 * Math.sin(z * 0.011 + 1) + 7 * Math.sin(z * 0.031)), c = Math.abs(x - (106 + 32 * Math.sin(z * 0.0071 + 2.4))) - (20 + 7 * Math.sin(z * 0.02 + 1)), e = Math.abs(x - (30 + 60 * Math.sin(z * 0.0115))) - 5.5;
    const n = rvN(x * 0.045, z * 0.03) - 0.5, m = rvN(x * 0.16 + 7, z * 0.12) - 0.5, d = Math.min(a, c, e + 3) + n * 26 + m * 7, k = Math.abs(x);
    let h = d < 0 ? Math.max(-1.6, d * 0.055) : 0.62 * (1 - Math.exp(-d / 16)) + 0.35 * clamp(d / 60, 0, 1) + n * 0.30 + m * 0.18 * clamp(d / 8, 0, 1);
    if (k > 150) { const q = clamp((k - 150) / 42, 0, 1); h += q * q * 0.55; } if (k > 235) h *= clamp((264 - k) / 29, 0, 1); return h;
  }
  const bankMat = new T.MeshStandardMaterial({ vertexColors: true, map: texGravel, roughness: 1 });
  bankMat.onBeforeCompile = sh => { // 頂点の草の割合で、砂利と草の模様を切り替える
    sh.uniforms.tG = { value: texGrass }; sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nattribute float aG; varying float vG;').replace('#include <project_vertex>', '#include <project_vertex>\nvG = aG;');
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vG; uniform sampler2D tG;').replace('#include <map_fragment>', 'vec3 g0 = mapTexelToLinear(texture2D(map, vUv)).rgb, g2 = mapTexelToLinear(texture2D(map, vUv * 0.23)).rgb, g1 = mapTexelToLinear(texture2D(tG, vUv * 0.6)).rgb; float gk = clamp((vG - 0.5) * 2.6 + 0.5 + (g0.r - 0.35) * 0.9, 0.0, 1.0); diffuseColor.rgb *= mix(g0 * (0.55 + g2.r * 1.1) * 1.55, g1 * 2.0, gk);');
  };
  function river(b, grp, M, r) {
    const lo = Q.tier === 'low', nx = lo ? 66 : 132, nz = lo ? 90 : 190, P = [], N = [], K = [], U = [], G = [], I = [], v = new T.Vector3(), c = new T.Color(), H = (x, z) => riverH(x, z);
    const zs = j => { const q = j / nz * 2 - 1; return Math.sign(q) * Math.pow(Math.abs(q), 1.45) * 750; }, _a = C('#8d8672'), _w = C('#5f5a4c'), _d = C('#c9b98a'), _g = C('#98a272');
    for (let j = 0; j <= nz; j++) for (let i = 0; i <= nx; i++) {
      const x = (i / nx - 0.5) * 528, z = zs(j), h = H(x, z), e = 1.5, n = rvN(x * 0.07 + 3, z * 0.06), n2 = rvN(x * 0.3, z * 0.25 + 5);
      v.set(x, h - 0.06, z).applyMatrix4(M); P.push(v.x, v.y, v.z); v.set(H(x - e, z) - H(x + e, z), 2 * e, H(x, z - e) - H(x, z + e)).normalize().transformDirection(M); N.push(v.x, v.y, v.z);
      const g = clamp((h - 0.50) * 2.2 + (n - 0.5) * 1.9 + (Math.abs(x) - 150) / 120 + (n2 - 0.5) * 0.8, 0, 1), wet = clamp((h - 0.02) / 0.16, 0, 1);
      c.set('#ffffff').lerp(_d, 0.10 + n2 * 0.25).multiplyScalar(0.62 + 0.38 * n).lerp(_w, (1 - wet) * 0.85); const gr = _d.clone().lerp(_g, clamp(n * 1.5 - 0.15 + (Math.abs(x) - 190) / 160, 0, 1)); c.lerp(gr, g); K.push(c.r, c.g, c.b); G.push(g); U.push(x * 0.22, z * 0.22);
      if (i < nx && j < nz) { const k = j * (nx + 1) + i; I.push(k, k + nx + 1, k + 1, k + 1, k + nx + 1, k + nx + 2); }
    }
    const mk = (mat, p, extra) => { const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(p, 3)); for (const k in extra) if (k !== 'I') g.setAttribute(k, new T.Float32BufferAttribute(extra[k][0], extra[k][1])); g.setIndex(extra.I); const m = new T.Mesh(g, mat); m.receiveShadow = true; grp.add(m); return m; };
    mk(bankMat, P, { normal: [N, 3], color: [K, 3], uv: [U, 2], aG: [G, 1], I });
    const wp = [], wn = [], wu = [], ws = [], wi = [], mx = 120, mz = 170; for (let j = 0; j <= mz; j++) for (let i = 0; i <= mx; i++) { const q = j / mz * 2 - 1, x = (i / mx - 0.5) * 420, z = Math.sign(q) * Math.pow(Math.abs(q), 1.4) * 750; v.set(x, -0.06, z).applyMatrix4(M); wp.push(v.x, v.y, v.z); wn.push(0, 1, 0); wu.push(0, 0); ws.push(clamp(1 + H(x, z) / 0.75, 0, 1)); if (i < mx && j < mz) { const k = j * (mx + 1) + i; wi.push(k, k + mx + 1, k + 1, k + 1, k + mx + 1, k + mx + 2); } }
    mk(MAT.water, wp, { normal: [wn, 3], uv: [wu, 2], aShal: [ws, 1], I: wi });
    // 水際のヨシと枯れ草
    for (let i = 0, k = 0; i < 4000 && k < (lo ? 34 : 120); i++) { // 株はまとまって生える
      const X = (r() - 0.5) * 470, Z = Math.sign(r() - 0.5) * Math.pow(r(), 1.5) * 330, h0 = H(X, Z); if (h0 < 0.12 || rvN(X * 0.05, Z * 0.05) < 0.48) continue; k++;
      const reed = h0 < 0.75 && r() < 0.6, R1 = 2 + r() * 5, tall = 0.7 + r() * 0.7, dry = ['#b9ad80', '#a89f74', '#97a066', '#8a9560'];
      for (let m = 0, M2 = 6 + r() * 16; m < M2; m++) { const a = r() * 6.28, d = Math.sqrt(r()) * R1, x = X + Math.cos(a) * d * 1.5, z = Z + Math.sin(a) * d, h = H(x, z); if (h < 0.05) continue; const q = (1 - 0.5 * d / R1) * tall; tuft(b, M.clone().multiply(new T.Matrix4().makeTranslation(0, h - 0.10, 0)), x, z, (reed ? 1.3 : 1.0) * (0.7 + r() * 0.7), (reed ? 1.9 : 0.75) * q * (0.75 + r() * 0.5), dry[reed ? r() * 2 | 0 : 1 + (r() * 3 | 0)], r); }
    }
  }
  // 桁：橋脚の上で厚く、支間の中央で薄くなる箱桁。高さは「支間の中の位置」から決める
  const SPAN = 70, PIER0 = (RIVER[0] + RIVER[1]) / 2 + 26, girder = s => { const t = Math.abs(((s - PIER0) / SPAN % 1 + 1) % 1 - 0.5) * 2; return 1.75 + 2.35 * Math.pow(t, 2.1); }, onBr = s => s >= 4850 && s < 5560;
  function haunch(b, A, Z) {
    const sec = d => [[4.36, 0.32], [4.36, -0.30], [2.95, -0.62], [2.45, -d], [-2.45, -d], [-2.95, -0.62], [-4.36, -0.30], [-4.36, 0.32]], colr = ['#d6d4cc', '#b3b0a7', '#cbc8bf', '#9d9a91', '#cbc8bf', '#b3b0a7', '#d6d4cc'];
    const row = s => { const p = sampleRoute(s); return sec(girder(s)).map(([l, y]) => [p.x + p.nx * l, p.y + y, p.z + p.nz * l]); };
    for (let s = A; s < Z; s += 2.5) { const a = row(s), c = row(Math.min(Z, s + 2.5)); for (let i = 0; i < 7; i++) b.quad('plain', null, [a[i], a[i + 1], c[i + 1], c[i]], colr[i]); }
    for (const k of [-1, 1]) { b.ribbon('plain', A, Z, k * 4.21 - 0.15, k * 4.21 + 0.15, 0.32, '#d8d6cf'); b.ribbon('plain', A, Z, ...(k > 0 ? [4.05, 4.06] : [-4.06, -4.05]), k > 0 ? -0.05 : 0.32, '#c9c7c0', { y1: k > 0 ? 0.32 : -0.05 }); for (let s = Math.ceil(A / 2.5) * 2.5; s < Z; s += 2.5) b.inst('Rail', frame(s + 1.25, k * 4.21, 0.32)); }
    for (let i = Math.ceil((A - PIER0) / SPAN); PIER0 + i * SPAN < Z; i++) { const s = PIER0 + i * SPAN, M = frame(s, 0, 0, true); M.multiply(new T.Matrix4().makeScale(1, (deckY(s) - 4.12) / 6.92, 1)); b.inst('Pier', M); }
  }
  // 平出高架橋：取付部は型枠の跡が残るコンクリート擁壁、中央は橋脚へ向けて深くなる明るい灰色の鋼桁
  const ydep = s => { const t = Math.abs(((s / 28) % 1) - 0.5) * 2; return 1.2 + 0.75 * t * t * t; };
  function hiraide(b, A, Z) {
    b.ribbon('lot', A, Z, -4.05, 4.05, -0.02, '#cfccc4');
    const P = (s, l, y) => { const p = sampleRoute(s); return [p.x + p.nx * l, y, p.z + p.nz * l]; }, wall = deckY((A + Z) / 2) < 3.7;
    for (let s = A; s < Z - 0.01; s += 2.5) {
      const e = Math.min(Z, s + 2.5), a = deckY(s), c = deckY(e), lo = wall ? null : [a - ydep(s), c - ydep(e)];
      for (const k of [-1, 1]) {
        const face = (m, l0, l1, y0, y1, hex) => { const f = k > 0 ? [s, e] : [e, s], g = k > 0 ? 0 : 1; b.quad(m, null, [P(f[0], k * l0, y0[g]), P(f[1], k * l0, y0[1 - g]), P(f[1], k * l1, y1[1 - g]), P(f[0], k * l1, y1[g])], hex, [[f[0] / 5, y0[g] / 2.5], [f[1] / 5, y0[1 - g] / 2.5], [f[1] / 5, y1[1 - g] / 2.5], [f[0] / 5, y1[g] / 2.5]]); };
        if (wall) face('rc', 4.36, 4.36, [-0.3, -0.3], [a + 0.34, c + 0.34], '#ffffff');
        else { face('rc', 4.36, 4.36, [a - 0.42, c - 0.42], [a + 0.34, c + 0.34], '#ffffff'); face('plain', 2.75, 2.75, lo, [a - 0.3, c - 0.3], '#a7acad'); }
        b.quad('plain', null, k > 0 ? [P(s, 4.36, a + 0.34), P(e, 4.36, c + 0.34), P(e, 4.02, c + 0.34), P(s, 4.02, a + 0.34)] : [P(s, -4.02, a + 0.34), P(e, -4.02, c + 0.34), P(e, -4.36, c + 0.34), P(s, -4.36, a + 0.34)], '#cdcac1', undefined, true);
        b.quad('plain', null, k > 0 ? [P(e, 4.02, c - 0.1), P(s, 4.02, a - 0.1), P(s, 4.02, a + 0.34), P(e, 4.02, c + 0.34)] : [P(s, -4.02, a - 0.1), P(e, -4.02, c - 0.1), P(e, -4.02, c + 0.34), P(s, -4.02, a + 0.34)], '#c4c1b8');
      }
      if (!wall) { b.quad('plain', null, [P(s, -4.36, a - 0.42), P(e, -4.36, c - 0.42), P(e, 4.36, c - 0.42), P(s, 4.36, a - 0.42)], '#a9a69d'); b.quad('plain', null, [P(s, -2.75, lo[0]), P(e, -2.75, lo[1]), P(e, 2.75, lo[1]), P(s, 2.75, lo[0])], '#8f9495'); }
    }
    const M = (A + Z) / 2, g = Math.atan((deckY(Z) - deckY(A)) / (Z - A)); for (const k of [-1, 1]) for (let s = Math.ceil(A / 5) * 5; s < Z; s += 5) b.inst('YT_VRail', frame(s + 2.5, k * 4.2, 0.34).multiply(new T.Matrix4().makeRotationZ(g)));
  }
  function rural(b, grp, r, A, Z) {
    // 路盤・高架の桁と橋脚
    for (let s = A; s < Z; s += 10) {
      const e = Math.min(Z, s + 10), y = deckY((s + e) / 2);
      if (onYV(s) && y > 0.25) hiraide(b, s, e); else if (BRIDGE3 && onBr(s)) { haunch(b, s, e); b.ribbon('lot', s, e, -4.1, 4.1, -0.02, '#cfccc4'); } else if (y > 0.25) {
        for (const k of [-1, 1]) { b.ribbon('plain', s, e, k * 4.15 - 0.12, k * 4.15 + 0.12, 1.0, '#d8d6cf'); if (k > 0) { b.ribbon('plain', s, e, 4.03, 4.04, -0.1, '#d3d1ca', { y1: 1.0 }); b.ribbon('plain', s, e, 4.27, 4.28, 1.0, '#c9c7c0', { y1: -1.3 }); } else { b.ribbon('plain', s, e, -4.04, -4.03, 1.0, '#d3d1ca', { y1: -0.1 }); b.ribbon('plain', s, e, -4.28, -4.27, -1.3, '#c9c7c0', { y1: 1.0 }); } }
        b.ribbon('lot', s, e, -4.2, 4.2, -0.02, '#cfccc4'); if (y > 3.2) b.ribbon('plain', s, e, 4.28, -4.28, -1.28, '#aeaca5', { under: 1 });
        if (y < 3.2) for (const k of [-1, 1]) { const M = frame((s + e) / 2, k * 4.2, 0, true); b.box('plain', M, 0, y / 2 - 0.4, 0, e - s + 0.1, y, 0.3, '#bdbab2'); }
      } else b.ribbon('lot', s, e, -5.5, 5.5, 0.0, '#b9b2a2', { v: 0.2 });
    }
    for (let s = Math.ceil(A / 28) * 28; s < Z; s += 28) { const y = deckY(s); if (y >= 3.2 && !(BRIDGE3 && onBr(s)) && !(onYV(s) && y < 3.7) && Math.abs(s - 3337) > 17 && Math.abs(s - 3441) > 5 && !nearX(s, 3)) { const M = frame(s, 0, 0, true); if (onYV(s)) { b.inst('YT_VPier', M.multiply(new T.Matrix4().makeScale(1, y - ydep(s) - 0.12, 1))); continue; } b.box('plain', M, 0, y - 1.7, 0, 2.2, 1.0, 7.4, '#c4c1b9', { all: 1 }); b.box('plain', M, 0, (y - 2) / 2, 0, 1.8, y - 2, 3.4, '#bab7af'); } }
    // 鬼怒川：広い河原と二筋の流れ、堤防
    const mid = (RIVER[0] + RIVER[1]) / 2;
    if (mid >= A && mid < Z) {
      const M = frame(mid, 0, 0, true);
      river(b, grp, M, r);
      for (const e of [-1, 1]) for (const z of [-1, 1]) { const x = e * 285, zz = z * 390; b.quad('grass', M, [[x - 20, 0, zz + 380], [x - 5, 5, zz + 380], [x - 5, 5, zz - 380], [x - 20, 0, zz - 380]], '#e8f2c0', [[0, 0], [2, 0], [2, 80], [0, 80]]); b.flat('lot', M, x, 5, zz, 10, 760, '#cbc5b6'); b.quad('grass', M, [[x + 5, 5, zz + 380], [x + 20, 0, zz + 380], [x + 20, 0, zz - 380], [x + 5, 5, zz - 380]], '#e8f2c0', [[0, 0], [2, 0], [2, 80], [0, 80]]); }
{ b.woods = true; let k = 0; for (let i = 0; i < 900 && k < 130; i++) { const x = (r() < 0.5 ? -1 : 1) * (150 + r() * 112), z = (r() < 0.5 ? -1 : 1) * (14 + Math.pow(r(), 1.4) * 560), g = riverH(x, z); if (g < 0.55 || Math.sin(z * 0.03 + x * 0.02) + r() < 0.55) continue; tree(b, M.clone().multiply(new T.Matrix4().makeTranslation(0, g - 0.15, 0)), x, z, 2.4 + r() * 5.5, r, r() < 0.6 ? 'broad' : 'cherry'); k++; } b.woods = false; }
    }
    { const g = A >= 5800 ? 620 : 330; b.ribbon('grass', A, Z, -g, g, -0.16, '#fff', { world: 1, v: 0.1, ground: 1 }); }
    for (const [p, q] of [[A, Z]]) for (const k of [-1, 1]) for (let s = p; s < q; s += 4) if (deckY(s) < 0.2 && !nearStation(s, 22) && !nearX(s + 2, 4) && !FUMI.some(u => Math.abs(u - s - 2) < 7)) { const M = frame(s, k * 5.6); b.box('metal', M, 0, 0.6, 0, 0.06, 1.2, 0.06, '#9ea2a4'); b.box('metal', M, 2, 1.15, 0, 4, 0.04, 0.04, '#9ea2a4', { all: 1 }); b.box('metal', M, 2, 0.6, 0, 4, 0.04, 0.04, '#9ea2a4', { all: 1 }); }
  }

  // --- 沿線のランドマーク ---
  function landmarks(b, grp, r, inC) {
    const at = (s, lat, f) => { if (inC(s)) { const M = frame(s, lat), g = new T.Group(); g.userData.own = grp.userData.own; g.applyMatrix4(M); grp.add(g); f(M, g); } };
    // 駅東公園：停留場の北200m。EF57形電気機関車の静態保存
    at(1010, -170, (M, g) => {
      b.flat('grass', M, 0, 0.0, 0, 130, 100, '#d6f7a4', 0.1); b.flat('pave', M, 0, 0.02, 0, 122, 4, '#f0e8dc', 0.25); b.flat('pave', M, 0, 0.025, 0, 26, 26, '#f0e8dc', 0.25); b.flat('water', M, 34, 0.03, 24, 26, 16, '#fff', 0.05);
      for (let i = 0; i < 34; i++) { const x = -60 + r() * 120, z = -46 + r() * 92; if (Math.abs(z) > 5 && Math.hypot(x, z) > 16 && !(x > 18 && x < 50 && z > 13)) tree(b, M, x, z, 7 + r() * 5, r); }
      b.box('plain', M, 0, 1.0, 7, 19, 0.7, 2.6, '#1c1b1a', { all: 1 }); b.box('gloss', M, 0, 2.6, 7, 15, 2.5, 2.8, '#5b2c1c', { all: 1 }); b.box('plain', M, 0, 4.0, 7, 15.4, 0.35, 2.5, '#3a3735', { all: 1 }); for (let i = 0; i < 7; i++) for (const k of [-1, 1]) { b.box('plain', M, -6 + i * 2, 3.1, 7 + k * 1.41, 1.0, 0.7, 0.03, '#20272c', { all: 1 }); b.cyl('metal', M, -7.5 + i * 2.5, 0.65, 7 + k * 0.6, 0.62, 0.62, 0.16, '#2a2a2a', 14, [Math.PI / 2, 0, 0]); }
    });
  }

  // 終点の先は草地で受ける地面。列車に追従し、模様は世界座標に固定
  const groundTex = texGrass.clone(); groundTex.needsUpdate = true; groundTex.repeat.set(300, 300);
  const ground = addMesh(new T.PlaneGeometry(3000, 3000), new T.MeshStandardMaterial({ map: groundTex, color: col('#eef2df'), roughness: 1 }), 0, -0.34, 0, worldGroup, false);
  ground.rotation.x = -Math.PI / 2; ground.receiveShadow = false;

  let VIEW = 900; // 軽い画質では遠くの区画を作らない
  function updateChunks(s, budget) {
    const a = Math.max(Math.floor(-WEST / CH), Math.floor((s - VIEW) / CH)), z = Math.min(Math.floor((ROUTE_LEN - 1) / CH), Math.floor((s + VIEW) / CH));
    for (const [i, g] of chunks) if (i < a - 1 || i > z + 1) { g.traverse(o => { if (o.isInstancedMesh) o.dispose(); else if (o.geometry) o.geometry.dispose(); }); g.userData.own.forEach(m => { if (m.map) m.map.dispose(); m.dispose(); }); worldGroup.remove(g); chunks.delete(i); }
    const c = Math.floor(s / CH);
    for (let d = 0; d <= z - a + 1 && budget > 0; d++) for (const i of d ? [c + d, c - d] : [c]) if (i >= a && i <= z && !chunks.has(i) && budget > 0) { chunks.set(i, makeChunk(i)); budget--; }
    signals.forEach(g => { g.group.visible = Math.abs(g.s - s) < VIEW; });
    // 街路樹：近くの区画だけ葉の多い形で描く
    const near = { high: 130, mid: 40, low: -1 }[Q.tier], fine = { high: 330, mid: 210, low: 130 }[Q.tier], hn = { high: 230, mid: 120, low: -1 }[Q.tier];
    for (const [i, g] of chunks) {
      const L = g.userData.lod, d = Math.max(0, i * CH - s, s - (i + 1) * CH), hi = d < near, f = d < fine;
      if (L.on !== hi) { L.on = hi; L.hi.forEach(m => { m.visible = hi; }); L.lo.forEach(m => { m.visible = !hi; }); }
      if (L.f !== f) { L.f = f; L.fine.forEach(m => { m.visible = f; }); }
      const h = L.hHi.length > 0 && d < hn; if (L.h !== h) { L.h = h; L.hHi.forEach(m => { m.visible = h; }); L.hLo.forEach(m => { m.visible = !h; }); }
    }
  }

  // --- 走行する車と歩行者 ---
  const trafficCars = [], peds = [];
  const CARC = ['#eceeee', '#1b1f25', '#a8adb1', '#8d2320', '#23456f', '#e8e3d3', '#4d5b52'];
  for (let i = 0; i < 44; i++) {
    let g = new T.Group(); const b = new Batch(), bus = i % 14 === 5, truck = i % 15 === 8, kind = CARK[i % 7], wheels = [], D = CARS[kind], L = bus ? 5.3 : truck ? 3.4 : D.L;
    const fl = !!FLEET; if (fl) g = FLEET.add(bus ? 'Bus' : truck ? 'Truck' : 'Car_' + kind, bus ? (i % 28 === 5 ? '#1f7a4a' : '#c23a2c') : truck ? '#e4e7e8' : CARCOL[(i * 5) % 12], scene); else if (bus) busInto(b, ID, 0, i === 5 ? ['#f4f2ec', '#1f7a4a'] : ['#f6f3e6', '#c23a2c']); else if (truck) truckInto(b, ID, '#e9ebeb', 3.6); else carInto(b, ID, CARCOL[(i * 5) % 12], kind, 0, false);
    if (!truck && !fl) for (const x of bus ? [3.1, -2.9] : [D.wb, -D.wb]) for (const z of [-1, 1]) { const w = new T.Group(), wb = new Batch(), q = bus ? 0.48 : D.r; wheelInto(wb, ID, 0, 0, q, bus ? 1 : 0); wb.g.plain && 0; wb.build(w); w.position.set(x, q, z * (bus ? 1.14 : D.W - 0.1)); w.children.forEach(m => m.geometry.translate(0, -q, 0)); g.add(w); wheels.push(w); }
    if (!fl) { b.build(g); scene.add(g); }
    g.rotation.order = 'YZX';
    const dir = i % 2 ? 1 : -1; trafficCars.push({ mesh: g, wheels, dir, lat: -dir * LANES[(i >> 1) % 2], s: 130 + i * 19, max: 10.5 + (i % 4) * 1.1, v: 9, L });
  }
  // 右折車と交差道路の車の経路（世界座標の折れ線）。向きは進行方向、左側通行
  const lanePath = pts => { const L = [0]; for (let i = 1; i < pts.length; i++) L.push(L[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][2] - pts[i - 1][2])); return { pts, L, len: L[L.length - 1] }; };
  const sideLine = (c, e) => { if (c < 0) return WESTG ? WESTG.side(c, e) : []; if (c > 5000) return (XROAD[c + '|' + e] || []).map(p => [p[0], 0, p[1]]); const o = []; for (let z = 13; z <= 112; z += 9) { const p = sampleRoute(c, e * z); o.push([p.x, p.y, p.z]); } return o; };
  const shiftLeft = (P, w) => P.map((p, i) => { const a = P[Math.max(0, i - 1)], q = P[Math.min(P.length - 1, i + 1)], h = Math.hypot(q[0] - a[0], q[2] - a[2]) || 1; return [p[0] + (q[2] - a[2]) / h * w, p[1], p[2] - (q[0] - a[0]) / h * w]; });
  const pathMemo = {};
  function turnPath(c, dir) { // 右折：右折車線の停止線から弧を描いて対向車線と線路を渡り、右の脇道へ
    const k = 't' + c + dir; if (k in pathMemo) return pathMemo[k]; const side = sideLine(c, dir); if (side.length < 4) return (pathMemo[k] = null);
    const B = [[-12, -4.62], [-7, -4.5], [1.6, 2.6], [3.1, 11.5]], P = []; for (let i = 0; i <= 16; i++) { const t = i / 16, u = 1 - t, f = j => u * u * u * B[0][j] + 3 * u * u * t * B[1][j] + 3 * u * t * t * B[2][j] + t * t * t * B[3][j], p = sampleRoute(c + dir * f(0), dir * f(1)); P.push([p.x, p.y, p.z]); }
    return (pathMemo[k] = lanePath([...P, ...shiftLeft(side, 3.1).slice(1)]));
  }
  function crossPath(c, e) { // 交差道路：-e 側の脇道から来て e 側へ抜ける
    const k = 'x' + c + e; if (k in pathMemo) return pathMemo[k]; const a = sideLine(c, -e), z = sideLine(c, e); if (a.length < 4 || z.length < 4) return (pathMemo[k] = null);
    const In = shiftLeft(a.slice().reverse(), 3.1), Out = shiftLeft(z, 3.1), q = lanePath([...In, ...Out]); q.stop = lanePath(In).len - (c > 5000 ? 8.5 : 6.8); return (pathMemo[k] = q);
  }
  function onPath(q, u, mesh, dt) { let i = 1; while (i < q.L.length - 1 && q.L[i] < u) i++; const a = q.pts[i - 1], b = q.pts[i], f = (u - q.L[i - 1]) / Math.max(0.01, q.L[i] - q.L[i - 1]); mesh.position.set(a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f, a[2] + (b[2] - a[2]) * f); const h = Math.atan2(-(b[2] - a[2]), b[0] - a[0]); mesh.rotation.y = dt < 0 ? h : mesh.rotation.y + Math.atan2(Math.sin(h - mesh.rotation.y), Math.cos(h - mesh.rotation.y)) * Math.min(1, dt * 7); mesh.rotation.z = 0; }
  const XC = { c: 0, cars: [] };
  if (FLEET) for (let i = 0; i < 8; i++) { const kind = CARK[(i * 3 + 1) % 7]; XC.cars.push({ mesh: FLEET.add(i === 5 ? 'Truck' : 'Car_' + kind, i === 5 ? '#d5d8d8' : CARCOL[(i * 7 + 2) % 12], scene), e: i % 2 ? 1 : -1, u: 0, v: 7, L: i === 5 ? 3.4 : CARS[kind].L, max: 8.5 + (i % 3) }); }
  function updateCross(dt, FS) { // 交差道路の車：いちばん近い信号交差点で、交差側が青（D）のときだけ渡る
    let g = null, m = 1e9; signals.forEach(q => { if (q.cross && !q.side && isStreet(q.s)) { const d = Math.abs(q.s - FS) - (q.s === XC.c ? 30 : 0); if (d < m) { m = d; g = q; } } }); const own = INC.crossing(); if (own) { g = own; m = 0; }
    const fresh = g && g.s !== XC.c; if (g) XC.c = g.s;
    XC.cars.forEach((x, i) => {
      if (x.inc) return; if (INC.frozen(x.mesh)) { x.v = 0; return; }
      const q = g && m < 420 && crossPath(g.s, x.e); if (!q) { x.mesh.visible = false; return; }
      if (fresh || x.u > q.len) { const last = XC.cars.reduce((t, o) => o !== x && o.e === x.e ? Math.min(t, fresh && o.i0 !== g.s ? 1e9 : o.u) : t, 1e9); x.u = fresh ? Math.max(0, q.stop - 4 - (i >> 1) * 13 - INC.queue(g.s, x.e)) : Math.min(0, last - 12 - Math.random() * 16); x.i0 = g.s; x.new = true; }
      let lim = 99; const d = q.stop - x.u - x.L; if ((!(g.ph === 'D' && g.rem > 3.6) || INC.blocks(g.s)) && d > -1 && d < 40) lim = Math.max(0, d); lim = Math.min(lim, INC.room(q, g.s, x.e, x.u, x.L));
      XC.cars.forEach(o => { if (o === x || o.e !== x.e) return; const w = o.u - x.u - o.L - x.L - 1.8; if (o.u > x.u && w < 40) lim = Math.min(lim, Math.max(0, w)); });
      const want = lim < 40 ? Math.min(x.max, Math.sqrt(lim * 4)) : x.max; x.v += clamp(want - x.v, -5 * dt, 1.7 * dt); if (lim <= 0.2) x.v = 0; x.u += x.v * dt;
      x.mesh.visible = x.u > 0 && x.u < q.len; if (x.mesh.visible) { onPath(q, x.u, x.mesh, x.new ? -1 : dt); x.new = false; }
    });
  }
  const laneOf = tc => tc.turn && (tc.turn.c - tc.s) * tc.dir < 52 ? -tc.dir * 4.62 : tc.lat;
  function turning(tc, dt, FS) { // 右折する車。true を返したら、この車の移動はここで済んでいる
    const T0 = tc.turn;
    if (!T0) { // 内側の車線の乗用車の一部が右折車線へ入る
      if (Math.abs(tc.lat) > 8 || tc.L > 3 || !isStreet(tc.s)) return false;
      const b = BAY.find(q => q.k === -tc.dir && (q.c - tc.s) * tc.dir > 62 && (q.c - tc.s) * tc.dir < 74); if (!b || tc.seen === b.c) return false;
      tc.seen = b.c; if (Math.random() < 0.55 && turnPath(b.c, tc.dir) && trafficCars.filter(o => o.turn && o.turn.c === b.c && o.dir === tc.dir && o.turn.u < 0).length < 4) tc.turn = { c: b.c, u: -1, q: turnPath(b.c, tc.dir) };
      return false;
    }
    if (T0.u < 0) { if ((T0.c - tc.s) * tc.dir > 12) return false; T0.u = Math.max(0, 12 - (T0.c - tc.s) * tc.dir); }
    let lim = 99; trafficCars.forEach(o => { if (o !== tc && o.turn && o.turn.q === T0.q && o.turn.u > T0.u) lim = Math.min(lim, Math.max(0, o.turn.u - T0.u - o.L - tc.L - 1.8)); }); lim = Math.min(lim, INC.room(T0.q, T0.c, null, T0.u, tc.L));
    const want = Math.min(T0.u < 24 ? 6.2 : 9.5, Math.sqrt(lim * 4)); tc.v += clamp(want - tc.v, -5 * dt, 2.2 * dt); T0.u += tc.v * dt;
    if (T0.u < T0.q.len && Math.abs(T0.c - FS) < 330) { tc.mesh.visible = true; onPath(T0.q, T0.u, tc.mesh, dt); return true; }
    T0.u = T0.q.len + 1; tc.mesh.visible = false; const ns = FS - tc.dir * (250 + Math.random() * 70); if (!trafficCars.some(o => o !== tc && o.lat === tc.lat && Math.abs(o.s - ns) < 14)) { tc.s = ns; tc.turn = null; tc.seen = 0; }
    return true;
  }
  for (let i = 0; i < 26; i++) { const w = walker(i), r = rng(i + 900); scene.add(w.mesh); peds.push(Object.assign(w, { k: i % 2 ? 1 : -1, off: r() * 1.2 - 0.7, s: 140 + i * 15, dir: r() < 0.5 ? 1 : -1, speed: (1.05 + r() * 0.5) * (0.75 + 0.25 * w.h), ph: i * 2.1, go: 1 })); peds[i].lat = peds[i].off; }


  // =========================================================================
  // 6b. 陽東キャンパス〜平石中央小学校〜鬼怒川手前：実際の線形・道路・建物の形
  //     地図データ © OpenStreetMap contributors / Overture Maps Foundation (ODbL)
  // =========================================================================
  await BOOT.step(0.64, '地図データを読み解いています');
  const RO = (() => { const p = sampleRoute(4230); return [p.x - REAL.at[0], p.z - REAL.at[1]]; })();
  const RM = new T.Matrix4().makeTranslation(RO[0], 0, RO[1]); // 実測座標(東=+x 南=+z, m)→世界座標
  const isReal = ci => ci >= 14;
  const unpack = (a, i = 0) => { const o = []; for (; i < a.length; i += 2) o.push([a[i] / 10, a[i + 1] / 10]); return o; };
  const areaOf = P => P.reduce((t, a, i) => { const q = P[(i + 1) % P.length]; return t + a[0] * q[1] - q[0] * a[1]; }, 0) / 2;
  const orient = P => areaOf(P) > 0 ? P.slice().reverse() : P;
  const inPoly = (P, x, y) => { let r = false; for (let i = 0, j = P.length - 1; i < P.length; j = i++) if ((P[i][1] > y) !== (P[j][1] > y) && x < (P[j][0] - P[i][0]) * (y - P[i][1]) / (P[j][1] - P[i][1]) + P[i][0]) r = !r; return r; };
  function cap(b, m, P, y, hex, uv = 0) {
    P = orient(P); const V = P.map(p => new T.Vector2(p[0], p[1]));
    T.ShapeUtils.triangulateShape(V, []).forEach(t => { let q = t.map(i => P[i]); if (areaOf(q) > 0) q = [q[0], q[2], q[1]]; const pts = [q[0], q[1], q[2], q[2]]; b.quad(m, RM, pts.map(p => [p[0], y, p[1]]), hex, pts.map(p => [p[0] * uv, p[1] * uv]), true); });
  }
  const outer = (P, f) => { P = orient(P); P.forEach((a, i) => { const q = P[(i + 1) % P.length], L = Math.hypot(q[0] - a[0], q[1] - a[1]); if (L > 0.05) f(a, q, L, [(q[0] - a[0]) / L, (q[1] - a[1]) / L]); }); };
  function extrude(b, m, P, y0, h, hex, top = '#a5a49f', uv = 1 / 13) {
    outer(P, (a, q, L) => { const u = Math.max(0.25, Math.round(L * uv * 4) / 4), v = (h - y0) * uv; b.quad(m, RM, [[a[0], y0, a[1]], [q[0], y0, q[1]], [q[0], h, q[1]], [a[0], h, a[1]]], hex, [[0, 0], [u, 0], [u, v], [0, v]]); });
    if (top) cap(b, 'plain', P, h, top);
  }
  // 壁面に沿って部材を並べる：aからqへ距離d、外へo
  const onWall = (a, u, d, o, y) => [a[0] + u[0] * d - u[1] * o, y, a[1] + u[1] * d + u[0] * o];
  function panel(b, m, a, u, d, w, y, h, o, hex) { b.quad(m, RM, [onWall(a, u, d - w / 2, o, y), onWall(a, u, d + w / 2, o, y), onWall(a, u, d + w / 2, o, y + h), onWall(a, u, d - w / 2, o, y + h)], hex); }
  const wallSign = (grp, text, w, h, a, u, d, y, bg, fg) => { const g = new T.Group(), p = onWall(a, u, d, 0.12, y); g.userData.own = grp.userData.own; g.applyMatrix4(RM); grp.add(g); bigSign(g, text, w, h, p[0], y, p[2], -Math.atan2(u[1], u[0]), bg, fg); };
  // 折れ線の帯（道路・側溝・レール）
  function strip(b, m, P, off, w, y, hex, uv = 0.15) {
    const n = P.length, N = P.map((p, i) => { const a = P[Math.max(0, i - 1)], q = P[Math.min(n - 1, i + 1)], L = Math.hypot(q[0] - a[0], q[1] - a[1]) || 1; return [-(q[1] - a[1]) / L, (q[0] - a[0]) / L]; }), Y = typeof y === 'function' ? y : () => y;
    for (let i = 0; i < n - 1; i++) {
      const p = P[i], q = P[i + 1], e = (r, k, s) => [r[0] + N[k][0] * (off + s * w / 2), Y(r), r[1] + N[k][1] * (off + s * w / 2)];
      const v = [e(p, i, 1), e(q, i + 1, 1), e(q, i + 1, -1), e(p, i, -1)]; b.quad(m, RM, v, hex, v.map(c => [c[0] * uv, c[2] * uv]), true);
    }
  }
  const fine = (P, st) => { const o = [P[0]]; for (let i = 0; i < P.length - 1; i++) { const n = Math.max(1, Math.ceil(Math.hypot(P[i + 1][0] - P[i][0], P[i + 1][1] - P[i][1]) / st)); for (let k = 1; k <= n; k++) o.push([P[i][0] + (P[i + 1][0] - P[i][0]) * k / n, P[i][1] + (P[i + 1][1] - P[i][1]) * k / n]); } return o; };

  // 新4号国道：線路と鬼怒通りの上を越える盛土と橋
  const BPH = 6.9, hwY = (z, link) => z > 40 ? BPH * (1 - smooth(clamp((z - 40) / 180, 0, 1))) : link ? BPH * (1 - smooth(clamp((-z - 30) / 110, 0, 1))) : BPH;
  const bypass = { s: 3896, z: 5 };
  function route4bypass(b, grp) {
    REAL.T.forEach(a => {
      const link = a[0], W = link ? 5.5 : 8.8, P = fine(unpack(a, 1), 5).filter(p => Math.abs(p[1]) < 420); if (P.length < 2) return;
      const Y = p => hwY(p[1], link) + (link ? 0.0 : 0.012);
      strip(b, 'asphalt', P, 0, W, Y, '#f0f0ee'); for (const k of [-1, 1]) strip(b, 'paint', P, k * (W / 2 - 0.6), 0.15, p => Y(p) + 0.02, WHITE);
      if (!link) for (let i = 0; i + 1 < P.length; i += 2) strip(b, 'paint', [P[i], P[i + 1]], 0, 0.15, p => Y(p) + 0.02, WHITE);
      for (let i = 0; i < P.length - 1; i++) {
        const p = P[i], q = P[i + 1], mz = (p[1] + q[1]) / 2, y0 = Y(p), y1 = Y(q); if (y0 < 0.15 && y1 < 0.15) continue;
        const open = Math.abs(mz - bypass.z) < 10 || (!link && mz > -238 && mz < -196), L = Math.hypot(q[0] - p[0], q[1] - p[1]), u = [(q[0] - p[0]) / L, (q[1] - p[1]) / L];
        for (const k of [-1, 1]) {
          const at = (r, o, y) => [r[0] - u[1] * k * o, y, r[1] + u[0] * k * o], f = v => k > 0 ? v : v.reverse(), w = W / 2;
          if (open) b.quad('plain', RM, f([at(q, w, y1 - 1.3), at(p, w, y0 - 1.3), at(p, w, y0), at(q, w, y1)].reverse()), '#c4c1b8');
          else b.quad('grass', RM, f([at(p, w + y0 * 0.6, -0.1), at(q, w + y1 * 0.6, -0.1), at(q, w, y1), at(p, w, y0)]), '#e8f2c0', [[0, 0], [1, 0], [1, 1], [0, 1]], true);
          if (y0 > 1) { b.quad('plain', RM, [at(p, w, y0), at(q, w, y1), at(q, w, y1 + 0.95), at(p, w, y0 + 0.95)], '#dcdad3'); b.quad('plain', RM, [at(q, w - 0.02, y1), at(p, w - 0.02, y0), at(p, w - 0.02, y0 + 0.95), at(q, w - 0.02, y1 + 0.95)], '#cfccc4'); }
        }
        if (open) { const v = [[1, p, y0], [-1, p, y0], [-1, q, y1], [1, q, y1]].map(([s, r, y]) => [r[0] - u[1] * s * W / 2, y - 1.3, r[1] + u[0] * s * W / 2]); b.quad('plain', RM, v, '#9f9c94'); b.quad('plain', RM, v.slice().reverse(), '#9f9c94'); }
      }
    });
    // 橋台：線路側（幅20m）と鬼怒通り側
    for (const k of [-1, 1]) b.box('plain', RM, 92, BPH / 2 - 0.75, bypass.z + k * 10.2, 54, BPH - 1.4, 0.9, '#c7c4bb');
    for (const z of [-196, -238]) b.box('plain', RM, 119, BPH / 2 - 0.75, z, 34, BPH - 1.4, 0.9, '#c7c4bb');
    for (const x of [107, 113, 119, 125, 131]) b.cyl('plain', RM, x - (x - 119) * 0.1, (BPH - 1.3) / 2, -217, 0.55, 0.55, BPH - 1.3, '#bcb9b0', 12);
    const g = new T.Group(); g.userData.own = grp.userData.own; g.applyMatrix4(RM); grp.add(g);
    bigSign(g, '新4号国道', 5, 0.85, 72.3, BPH - 0.62, bypass.z, -Math.PI / 2, '#0a3f9c', '#fff'); bigSign(g, '新4号国道', 5, 0.85, 112.6, BPH - 0.62, bypass.z, Math.PI / 2, '#0a3f9c', '#fff');
  }

  // 平石中央小学校：校舎・体育館・敷地の形と位置は地図データどおり
  const SCHOOL = unpack(REAL.SCH), SCH_MAIN = [], SCH_GYM = [];
  REAL.B = REAL.B.filter(a => { const P = unpack(a, 2), n = P.length, x = P.reduce((t, p) => t + p[0], 0) / n, z = P.reduce((t, p) => t + p[1], 0) / n, A = Math.abs(areaOf(P)); if (x > 455 && x < 575 && z > 38 && z < 100 && A > 400) { (n > 6 ? SCH_MAIN : SCH_GYM).push(...P); return false; } return !(inPoly(SCHOOL, x, z) && A < 20); });
  function school(b, grp, r) {
    const F = 3.65, H = F * 3 + 0.5, wall = '#f1e9d8', band = '#c98f62', glass = '#31434f';
    cap(b, 'lot', SCHOOL, -0.01, '#e6cfa2', 0.12);
    // 校舎 3階建て
    extrude(b, 'plain', SCH_MAIN, 0, H, wall, '#a9a69d');
    outer(SCH_MAIN, (a, q, L, u) => {
      panel(b, 'plain', a, u, L / 2, L + 0.1, H - 0.05, 0.95, 0.06, wall); b.quad('plain', RM, [onWall(a, u, L, -0.2, H), onWall(a, u, 0, -0.2, H), onWall(a, u, 0, -0.2, H + 0.9), onWall(a, u, L, -0.2, H + 0.9)], '#dcd4c3');
      b.quad('plain', RM, [onWall(a, u, 0, 0.08, H + 0.9), onWall(a, u, L, 0.08, H + 0.9), onWall(a, u, L, -0.2, H + 0.9), onWall(a, u, 0, -0.2, H + 0.9)], '#e8e2d5', undefined, true);
      for (let f = 0; f < 3; f++) {
        panel(b, 'plain', a, u, L / 2, L + 0.06, f * F + 0.25, 0.55, 0.05, f ? band : '#b9b2a4');
        if (L < 2.4) { panel(b, 'gloss', a, u, L / 2, L * 0.86, f * F + 1.15, 1.95, 0.05, glass); continue; }
        const n = Math.max(1, Math.round(L / 3.9)), w = L / n;
        for (let i = 0; i < n; i++) { const d = (i + 0.5) * w, W = w - 0.9; panel(b, 'plain', a, u, d, W + 0.2, f * F + 1.05, 2.15, 0.05, '#fbfaf5'); for (let j = 0; j < 4; j++) panel(b, 'gloss', a, u, d + (j - 1.5) * W / 4, W / 4 - 0.07, f * F + 1.15, 1.95, 0.07, r() < 0.2 ? '#cfd6d2' : glass); }
      }
    });
    // 南東の円筒部と屋上
    b.cyl('plain', RM, 527, (H + 2.4) / 2, 68.4, 5.75, 5.75, H + 2.4, wall, 28); b.cyl('plain', RM, 527, H + 2.5, 68.4, 6.05, 6.05, 0.35, band, 28);
    for (let i = 0; i < 12; i++) { const t = -0.35 + i * 0.35, Q = new T.Matrix4().makeRotationY(-t).setPosition(527 + Math.cos(t) * 5.78, 0, 68.4 + Math.sin(t) * 5.78).premultiply(RM); for (let f = 0; f < 3; f++) b.box('gloss', Q, 0, f * F + 2.1, 0, 0.06, 1.95, 1.5, glass); }
    b.box('plain', RM, 490, H + 1.4, 60, 6, 2.8, 5, '#e7dfce'); b.cyl('plain', RM, 510, H + 1.1, 59, 1.2, 1.2, 2, '#dfe3e4', 14);
    // 正面(北)の校名、校庭側(南)の時計
    { const a = [517.9, 52.6], u = [-0.99, -0.143]; wallSign(grp, '平石中央小学校', 11, 1.5, a, u, 8.7, H - 0.55, '#f1e9d8', '#2b2a27'); }
    { const a = [481.4, 63.2], u = [0.99, 0.141], g = new T.Group(); void g; const S = [-u[0], -u[1]], p = onWall([521.5, 68.9], S, 20, 0, 0), sgn = -1; const c = [p[0] - sgn * 0 , p[2]]; const Q = new T.Matrix4().makeRotationY(-Math.atan2(u[1], u[0])).setPosition(c[0] - u[1] * 0.18, H + 0.1, c[1] + u[0] * 0.18).premultiply(RM);
      b.cyl('plain', Q, 0, 0, 0, 1.15, 1.15, 0.16, '#3a3d40', 26, [Math.PI / 2, 0, 0]); b.cyl('plain', Q, 0, 0, 0.05, 1.02, 1.02, 0.16, '#ffffff', 26, [Math.PI / 2, 0, 0]); for (let i = 0; i < 12; i++) b.box('plain', Q, Math.sin(i * Math.PI / 6) * 0.86, Math.cos(i * Math.PI / 6) * 0.86, 0.14, 0.07, 0.07, 0.02, '#222', { all: 1 }); b.box('plain', Q, 0, 0.32, 0.15, 0.07, 0.72, 0.02, '#111', { all: 1 }); b.box('plain', Q, -0.2, 0.1, 0.15, 0.5, 0.09, 0.02, '#111', { all: 1 }); void a; }
    // 昇降口
    { const Q = new T.Matrix4().makeRotationY(-0.141).setPosition(500, 0, 67.6).premultiply(RM); b.box('plain', Q, 0, 3.2, 1.3, 9, 0.25, 3.4, '#e0d8c6', { all: 1 }); for (const x of [-4.2, 4.2]) b.box('plain', Q, x, 1.6, 2.7, 0.3, 3.2, 0.3, '#e0d8c6'); b.box('glass', Q, 0, 1.4, -0.45, 7.6, 2.7, 0.3, '#fff', { uvs: 1 / 13 }); b.box('metal', Q, 0, 0.45, 11, 2.4, 0.9, 1.5, '#a8adb0'); }
    // 体育館：かまぼこ屋根
    extrude(b, 'plain', SCH_GYM, 0, 7.4, '#efe7d6', null); outer(SCH_GYM, (a, q, L, u) => { panel(b, 'plain', a, u, L / 2, L, 0.1, 1.1, 0.05, '#b9b2a4'); const n = Math.round(L / 3.6); for (let i = 0; i < n; i++) panel(b, 'gloss', a, u, (i + 0.5) * L / n, L / n - 1, 4.4, 1.6, 0.06, glass); });
    { const P = orient(SCH_GYM), E = P.map((p, i) => [Math.hypot(p[0] - P[(i + 1) % 4][0], p[1] - P[(i + 1) % 4][1]), i]).sort((x, y) => y[0] - x[0])[0][1], A = P[E], B = P[(E + 1) % 4], C = P[(E + 2) % 4], D = P[(E + 3) % 4], n = 12;
      const g = (t, X, Y) => [X[0] + (Y[0] - X[0]) * t, 7.4 + Math.sin(Math.PI * t) * 3.4, X[1] + (Y[1] - X[1]) * t];
      for (let i = 0; i < n; i++) { const p = g(i / n, A, D), q = g(i / n, B, C), s = g((i + 1) / n, B, C), t = g((i + 1) / n, A, D); b.quad('metal', RM, [p, q, s, t], i % 2 ? '#7f9aa6' : '#86a1ac'); b.quad('plain', RM, [q, [q[0], 7.4, q[2]], [s[0], 7.4, s[2]], s], '#efe7d6'); b.quad('plain', RM, [t, [t[0], 7.4, t[2]], [p[0], 7.4, p[2]], p], '#efe7d6'); } }
    // 校庭：トラック、ゴール、遊具、プール
    for (const [rx, rz] of [[17, 25], [20.5, 28.5]]) for (let i = 0; i < 56; i++) { const f = t => [506 + Math.cos(t) * rx * 1.0 + Math.sin(t) * 3, 103 + Math.sin(t) * rz]; strip(b, 'paint', [f(i * Math.PI / 28), f((i + 1) * Math.PI / 28)], 0, 0.1, 0.02, WHITE); }
    for (const [x, z, k] of [[508, 80, 1], [503, 126, -1]]) { for (const e of [-1.5, 1.5]) b.box('metal', RM, x + e, 1, z, 0.08, 2, 0.08, '#fff', { all: 1 }); b.box('metal', RM, x, 2, z, 3.08, 0.08, 0.08, '#fff', { all: 1 }); b.box('metal', RM, x, 0.05, z - k, 3, 0.05, 0.05, '#fff', { all: 1 }); }
    for (let i = 0; i < 6; i++) { b.box('metal', RM, 478 + i * 1.8, 0.6 + (i >> 1) * 0.15, 140, 0.07, 1.2 + (i >> 1) * 0.3, 0.07, '#5a7fb0', { all: 1 }); if (i < 5) b.box('metal', RM, 478.9 + i * 1.8, 1.15 + (i >> 1) * 0.3, 140, 1.8, 0.05, 0.05, '#c6cbd0', { all: 1 }); } // 鉄棒
    for (let x = 0; x < 5; x++) for (let z = 0; z < 5; z++) { b.box('metal', RM, 479 + x * 0.75, 1.1, 128 + z * 0.75, 0.05, 2.2, 0.05, ['#d9483b', '#e8b22b', '#3b78c2'][(x + z) % 3], { all: 1 }); if (x < 3) b.box('metal', RM, 480.5, 0.55 + x * 0.75, 128 + z * 0.75, 3, 0.05, 0.05, '#e8b22b', { all: 1 }); if (z < 3) b.box('metal', RM, 479 + x * 0.75, 0.55 + z * 0.75, 129.5, 0.05, 0.05, 3, '#3b78c2', { all: 1 }); } // ジャングルジム
    { b.box('metal', RM, 480, 2.3, 116, 0.09, 0.09, 6.4, '#3b78c2', { all: 1 }); for (const z of [112.9, 119.1]) for (const e of [-0.9, 0.9]) b.cyl('metal', RM, 480 + e / 2, 1.15, z, 0.045, 0.045, 2.45, '#3b78c2', 6, [0, 0, e * 0.4]); for (const z of [114, 115.4, 116.8, 118.2]) { for (const e of [-0.22, 0.22]) b.box('metal', RM, 480, 1.4, z + e, 0.02, 1.8, 0.02, '#888', { all: 1 }); b.box('plain', RM, 480, 0.48, z, 0.2, 0.05, 0.5, '#c23b30', { all: 1 }); } } // ブランコ
    { const Q = new T.Matrix4().makeRotationY(-0.14).setPosition(526, 0, 152).premultiply(RM); b.flat('pave', Q, 0, 0.12, 0, 31, 15, '#d5e2e6', 0.3); b.box('plain', Q, 0, 0.35, 0, 26.4, 0.7, 11.4, '#dfe6e8'); b.flat('paint', Q, 0, 0.72, 0, 25, 10, '#58b7d6'); for (let i = 1; i < 5; i++) b.flat('paint', Q, 0, 0.73, -5 + i * 2, 25, 0.12, '#f4f7f7'); for (let i = 0; i < 5; i++) b.box('plain', Q, 13, 0.95, -4 + i * 2, 0.6, 0.5, 0.6, '#eef1f1', { all: 1 }); for (const k of [-1, 1]) { b.box('glassPane', Q, 0, 1.0, k * 7.4, 31, 1.9, 0.04, '#fff', { all: 1 }); b.box('glassPane', Q, k * 15.4, 1.0, 0, 0.04, 1.9, 15, '#fff', { all: 1 }); } }
    for (const x of [494, 496.5, 499]) { b.cyl('metal', RM, x, 4.5, 74, 0.05, 0.07, 9, '#e2e5e7', 8); }
    b.box('plain', RM, 496.5, 7.9, 74.8, 0.03, 1, 1.5, '#ffffff', { all: 1 }); b.cyl('plain', RM, 496.5, 7.9, 74.8, 0.3, 0.3, 0.05, '#c8102e', 16, [0, 0, Math.PI / 2]);
    // 緑のフェンスと植木、北側の校門
    const gate = p => Math.abs(p[0] - 511) < 5 && p[1] < 50, G = '#4f7f5c';
    outer(SCHOOL, (a, q, L, u) => { for (let d = 0; d < L; d += 2) { const e = Math.min(L, d + 2), m = onWall(a, u, (d + e) / 2, -0.3, 0); if (gate([m[0], m[2]])) continue; b.box('metal', RM, ...onWall(a, u, d, -0.3, 0.9), 0.06, 1.8, 0.06, G); for (const y of [0.3, 0.75, 1.2, 1.7]) panel(b, 'metal', a, u, (d + e) / 2, e - d, y, 0.05, -0.3, G), b.quad('metal', RM, [onWall(a, u, e, -0.31, y), onWall(a, u, d, -0.31, y), onWall(a, u, d, -0.31, y + 0.05), onWall(a, u, e, -0.31, y + 0.05)], G);
      if (d % 8 < 2 && r() < 0.8) { const t = onWall(a, u, d, -3.2, 0); if (!gate([t[0], t[2]]) && !inPoly(SCH_MAIN, t[0], t[2]) && !inPoly(SCH_MAIN, t[0], t[2] + 3) && !inPoly(SCH_MAIN, t[0] + 3, t[2])) tree(b, RM, t[0], t[2], 5 + r() * 4, r); } } });
    for (const x of [505.6, 516.4]) b.box('plain', RM, x, 0.95, 39.2, 0.9, 1.9, 0.9, '#a5694c'); b.box('metal', RM, 513.8, 0.7, 39.4, 4.4, 1.2, 0.08, '#c9cdd0', { all: 1 });
    { const g = new T.Group(); g.userData.own = grp.userData.own; g.applyMatrix4(RM); grp.add(g); bigSign(g, '平石中央小学校', 0.85, 0.42, 505.6, 1.35, 38.7, Math.PI, '#2a2a2a', '#fff'); }
    cap(b, 'asphalt', [[498, 39.5], [522, 39.5], [522, 49], [498, 47]], 0.012, '#f0f0ee', 0.15);
  }

  // 平石車両基地：線路の南側
  function depot(b, grp) {
    cap(b, 'lot', [[-85, 120], [-20, 100], [42, 85], [10, 345], [-38, 545], [-110, 530]], -0.02, '#c4beb2', 0.12);
    REAL.DEP.forEach((a, i) => { const P = unpack(a); strip(b, 'lot', P, 0, 3, 0.0, '#a59c8c', 0.2); for (const k of [-0.5335, 0.5335]) strip(b, 'rail', P, k, 0.08, 0.06); });
    // 留置中の電車
    REAL.DEP.map(a => unpack(a)).filter(P => { const L = Math.hypot(P[0][0] - P[P.length - 1][0], P[0][1] - P[P.length - 1][1]); return L > 85 && P.every(p => p[1] > 95); }).slice(0, 5).forEach(P => {
      const Q = fine(P, 1), c = Q.map(p => p[1] > 225 && p[1] < 330 ? 1 : 0).indexOf(1); if (c < 0 || c + 32 >= Q.length) return;
      for (let j = 0; j < 3; j++) { const p = Q[c + j * 10], q = Q[Math.min(Q.length - 1, c + j * 10 + 9)], M = new T.Matrix4().makeRotationY(-Math.atan2(q[1] - p[1], q[0] - p[0])).setPosition((p[0] + q[0]) / 2, 0, (p[1] + q[1]) / 2).premultiply(RM); b.box('gloss', M, 0, 1.1, 0, 9.4, 1.3, 2.6, '#f7c600', { all: 1 }); b.box('gloss', M, 0, 2.4, 0, 9.4, 1.4, 2.56, '#111418', { all: 1 }); b.box('gloss', M, 0, 3.3, 0, 9.4, 0.4, 2.5, '#d9dbdc', { all: 1 }); }
    });
  }

  // 測量の高さは屋根をならした値なので、軒までの高さへ直す
  const wallH = (H, d) => H ? clamp(H * 0.8, 2.8, 8) : d;
  // 四角く描いた屋根が線路に張り出す建物は置かない
  const overTrack = (s, u, x0, x1, z0, z1) => { for (let j = 0; j <= 16; j++) for (const [x, z] of [[x0 + (x1 - x0) * j / 16, z0], [x0 + (x1 - x0) * j / 16, z1], [x0, z0 + (z1 - z0) * j / 16], [x1, z0 + (z1 - z0) * j / 16]]) if (Math.abs(projS(x * u[0] - z * u[1], x * u[1] + z * u[0], s)[1]) < 4.4) { (overTrack.hits = overTrack.hits || new Set()).add(s); return true; } return false; };
  function realBuilding(b, grp, a, r) {
    const s = a[0], fl = a[1], P = orient(unpack(a, 2)), A = -areaOf(P); let bi = 0, bl = 0;
    outer(P, (p, q, L, u) => { if (L > bl) { bl = L; bi = u; } });
    const u = bi, pj = P.map(p => [p[0] * u[0] + p[1] * u[1], -p[0] * u[1] + p[1] * u[0]]), x0 = Math.min(...pj.map(p => p[0])), x1 = Math.max(...pj.map(p => p[0])), z0 = Math.min(...pj.map(p => p[1])), z1 = Math.max(...pj.map(p => p[1])), w = x1 - x0, d = z1 - z0, cx = (x0 + x1) / 2, cz = (z0 + z1) / 2, X = cx * u[0] - cz * u[1], Z = cx * u[1] + cz * u[0], full = A / (w * d) > 0.86;
    if (s > 3160 && overTrack(s, u, x0, x1, z0, z1)) return;
    const M = new T.Matrix4().makeRotationY(-Math.atan2(u[1], u[0])).setPosition(X, 0, Z).premultiply(RM), depotB = X > -60 && X < 12 && Z > 60;
    const q = sampleRoute(clamp(s, 0, ROUTE_LEN)), tx = q.x - RO[0] - X, tz = q.z - RO[1] - Z, side = -tx * u[1] + tz * u[0] > 0 ? 1 : -1, near = Math.hypot(tx, tz) < 52 && s < 3160;
    if (A < 45) { extrude(b, 'plain', P, 0, clamp(2.7 + r() * 0.5, a.H ? Math.min(a.H, 9) : 0, a.H || 9), ['#d9d6cd', '#b9b0a0', '#a9b3b6'][r() * 3 | 0], '#7f7d78'); return; }
    const mH = a.H || 0;
    if (A < 260 && mH < 10.5) {
      if (near && r() < 0.65) { const q = 6.9 + (r() * 2 | 0) * 3.25; front(b, M, w, mH ? Math.max(4.5, mH) : q, d, 'office', r, side, true); }
      else if (full) building(b, w >= d ? M : M.clone().multiply(new T.Matrix4().makeRotationY(Math.PI / 2)), Math.max(w, d) - 0.6, wallH(mH, 5.5 + r() * 0.5), Math.min(w, d) - 0.6, 'house', r, 1, false);
      else { const rc = ['#5b5f66', '#6d5146', '#474b52', '#7c6a58'][r() * 4 | 0], hh = wallH(mH, 5.5); extrude(b, 'house', P, 0, hh, ['#ffffff', '#efe2c8', '#dcd3c4', '#e4cdb8'][r() * 4 | 0], null); outer(P, (p, e, L, v) => { b.quad('plain', RM, [onWall(p, v, -0.5, 0.5, hh - 0.1), onWall(p, v, L + 0.5, 0.5, hh - 0.1), onWall(p, v, L, -1.6, hh + 1.1), onWall(p, v, 0, -1.6, hh + 1.1)], rc); }); cap(b, 'plain', P, hh + 0.75, rc); }
      return;
    }
    const mall = s > 2800 && s < 2860 && A > 6000, ks = s > 2940 && s < 3010 && A > 7000, h0 = fl ? fl * 3.4 : mall ? 17 : A > 900 ? 8 + r() * 2 : near ? 7 : 6.5 + (r() * 3 | 0) * 3.25, h = mH ? Math.max(3, mH) : h0;
    const kind = depotB ? (A > 1500 ? 'factory' : 'office') : A > 700 ? 'factory' : r() < 0.5 ? 'office' : 'apart', c = mall ? '#f0dcc0' : ks ? '#f4f2ea' : ['#ffffff', '#dfe8ec', '#ece6d4', '#e6dccb'][r() * 4 | 0];
    extrude(b, kind, P, 0, h, c, '#a19f98', kind === 'factory' ? 1 / 16 : 1 / 13);
    const bandC = depotB ? '#f2bf00' : mall ? '#b0533a' : ks ? '#d8232a' : ['#5b7484', '#8a5a48', '#4f6a58', '#77736a'][r() * 4 | 0];
    outer(P, (p, e, L, v) => { panel(b, 'plain', p, v, L / 2, L + 0.1, h - 1.1, 1.6, 0.08, bandC); });
    if (A > 400) for (let i = 0; i < 3; i++) if (inPoly(P, X + (i - 1) * 6, Z)) b.box('metal', RM, X + (i - 1) * 6, h + 0.8, Z, 2.2, 1.6, 1.8, '#b7babb');
    const name = mall && !YOTO ? 'TOHOシネマズ 宇都宮' : ks ? 'ケーズデンキ' : depotB && A > 1500 ? '宇都宮ライトレール 車両基地' : null;
    if (name) { let best = null; outer(P, (p, e, L, v) => { const k = L * Math.max(0, v[1] * 0 + -v[0]); if (!best || k > best.k) best = { k, p, v, L }; }); const W = Math.min(best.L * 0.6, 26); wallSign(grp, name, W, W / 8.5, best.p, best.v, best.L / 2, h - 3.4 + (mall ? -1 : 0), mall ? '#f7f2e6' : ks ? '#ffffff' : '#17181b', mall ? '#a8321f' : ks ? '#d8232a' : '#f7c600'); }
  }

  const projLat = (x, z, ci) => { let m = 1e9; for (let s = ci * CH - 60; s < ci * CH + 260; s += 6) { const p = sampleRoute(s); m = Math.min(m, Math.hypot(x + RO[0] - p.x, z + RO[1] - p.z)); } return m; };
  // 地図データに無く PLATEAU にだけある建物
  const PX = {}; if (PLT) PLT.X.forEach(x => { const a = [x[0], 0, ...x.slice(3)]; a.H = x[1] / 10; (PX[x[0] / CH | 0] || (PX[x[0] / CH | 0] = [])).push(a); });
  // 刈り取り後の田：切り株の列、枯れ草、浅い水たまり
  function stubble(b, X, Z, h, r) {
    const M = new T.Matrix4().makeTranslation(X, 0, Z).premultiply(RM), q = sampleRoute(3300), d = Math.hypot(X + RO[0] - q.x, Z + RO[1] - q.z);
    b.flat('field', M, 0, -0.07, 0, 20, 20, ['#b8a273', '#a99667', '#c0ab7c', '#a39a68'][h * 4 | 0], 0, [[0, 2], [2, 2], [2, 0], [0, 0]]); if (d > 330) return;
    for (let i = 0; i < 5; i++) if (r() < 0.5) b.flat('water', M, (r() - 0.5) * 14, -0.055, (r() - 0.5) * 18, 2 + r() * 7, 0.25 + r() * 0.6, '#fff', 0.1);
    if (d < 260) for (let i = 0; i < 14; i++) { const w = 1.2 + r() * 1.2; tuft(b, M, -9 + r() * 18, -9.2 + i * 1.4, w, 0.2 + r() * 0.16, pick(r, ['#cdb98a', '#bfa873', '#d7c799', '#9aa05e']), r); }
  }
  function realTown(b, grp, r, ci) {
    REAL.B.forEach(a => { if (Math.floor(a[0] / CH) === ci && a[0] < EREAL0) { if (YOTO && a[2] === -8977 && a[3] === -1282) { b.inst('YT_Cinema', new T.Matrix4().makeTranslation(-854, 0, -86).premultiply(RM)); return; } if (YOTO && a[0] > 2780 && a[0] < 3360) { if (yotoHit(unpack(a, 2).map(p => projS(p[0], p[1], a[0])))) return; if (a[0] < 3150) a = yotoShift(a); } const h = siteOf(a, 2); realBuilding(h ? VOID : b, h ? VOIDG : grp, a, r); } });
    { const q = rng(ci + 7401); (PX[ci] || []).forEach(a => { if (a[0] < EREAL0 && !siteOf(a, 2) && !(a[0] > 2780 && a[0] < 3360 && yotoHit(unpack(a, 2).map(p => projS(p[0], p[1], a[0]))))) realBuilding(b, grp, a, q); }); }
    REAL.R.forEach((a, i) => { if (Math.floor(REAL.RS[i] / CH) !== ci) return; const w = a[0], P = unpack(a, 1), y = -0.03 + w * 0.003 + (i % 5) * 0.002; strip(b, 'asphalt', P, 0, w, y, w < 4 ? '#e9dfc8' : '#f0f0ee');
      if (w > 7) { const F = fine(P, 5); for (const k of [-1, 1]) strip(b, 'paint', F, k * (w / 2 - 0.35), 0.13, y + 0.02, WHITE); if (w === 7.6) { for (let j = 0; j + 1 < F.length; j += 2) strip(b, 'paint', [F[j], F[j + 1]], 0, 0.13, y + 0.02, WHITE); for (const k of [-1, 1]) strip(b, 'pave', F, k * (w / 2 + 0.25), 0.4, y + 0.06, CURB); } else strip(b, 'paint', F, 0, 0.14, y + 0.02, w === 8 ? YEL : WHITE); } });
    REAL.L.forEach(([x, z, c]) => { if (c === ci && ci < 24) b.quad(ci < 17 ? 'lot' : 'grass', RM, [[x * 20, -0.1, z * 20 + 20], [x * 20 + 20, -0.1, z * 20 + 20], [x * 20 + 20, -0.1, z * 20], [x * 20, -0.1, z * 20]], ci < 17 ? '#c9c6be' : '#f2ecc6', [[x * 2, z * 2 + 2], [x * 2 + 2, z * 2 + 2], [x * 2 + 2, z * 2], [x * 2, z * 2]], true); });
    REAL.F.forEach(([x, z, c]) => { if (c !== ci || ci > 23 || (LM3 && (inPoly(ARC, x * 20 + 10, z * 20 + 10) || (x > -15 && x < -10 && z > -10 && z < -5))) || (x > -3 && x < 4 && z >= 0 && z < 4)) return; const h = Math.abs(Math.sin((Math.floor(x / 3) * 12.98 + Math.floor(z / 2) * 78.2) * 3.1) * 43758) % 1; if (YOTO && ci >= 15 && ci <= 17) { stubble(b, x * 20 + 10, z * 20 + 10, h, r); return; } b.quad('field', RM, [[x * 20, -0.07, z * 20 + 20], [x * 20 + 20, -0.07, z * 20 + 20], [x * 20 + 20, -0.07, z * 20], [x * 20, -0.07, z * 20]], ['#a9b85a', '#c2b562', '#8fa550', '#b8a468', '#9bb457', '#a58f63'][h * 6 | 0], [[x * 2, z * 2 + 2], [x * 2 + 2, z * 2 + 2], [x * 2 + 2, z * 2], [x * 2, z * 2]], true); { const X = x * 20 + 10, Z = z * 20 + 10, q = sampleRoute(ci * CH + 100), dd = Math.hypot(X + RO[0] - q.x, Z + RO[1] - q.z); if (dd < 210 && !REAL.R.some((R, i) => Math.abs(REAL.RS[i] - ci * CH) < 420 && unpack(R, 1).some((p, j, A) => { const e = A[Math.min(A.length - 1, j + 1)], L2 = (e[0] - p[0]) ** 2 + (e[1] - p[1]) ** 2 || 1, t = clamp(((X - p[0]) * (e[0] - p[0]) + (Z - p[1]) * (e[1] - p[1])) / L2, 0, 1); return Math.hypot(p[0] + (e[0] - p[0]) * t - X, p[1] + (e[1] - p[1]) * t - Z) < 14; })) && Math.abs(projLat(X, Z, ci)) > 19) crop(b, new T.Matrix4().makeTranslation(X, 0, Z).premultiply(RM), h, dd < 130, r); }
      if (h > 0.93 && r() < 0.12) tree(b, RM, x * 20 + 10, z * 20 + 10, 6 + r() * 4, r); });
    // 踏切のように道路と平面で交わる場所
    REAL.X.forEach(([s, w, sh]) => { if (Math.floor(s / CH) !== ci || !FUMI.includes(s)) return; const M = frame(s, 0, 0, true), W = w / 2 + (w === 8 ? 2.2 : 0.4), Q = (z0, z1, y0, y1) => b.quad('asphalt', M, [[-W + sh * z1, y1, z1], [W + sh * z1, y1, z1], [W + sh * z0, y0, z0], [-W + sh * z0, y0, z0]], '#fff', undefined, true); Q(-5, 5, 0.19, 0.19); Q(5, 9, 0.19, 0.0); Q(-9, -5, 0.0, 0.19);
      for (const k of [-1, 1]) { b.flat('paint', M, -k * W / 2 + sh * k * 6.6, 0.16, k * 6.6, W - 0.6, 0.4, WHITE); if (w < 8) { b.cyl('metal', M, k * (W + 0.8), 1.5, k * 5.8, 0.05, 0.05, 3, '#c9cccd', 6); b.box('plain', M, k * (W + 0.8), 2.7, k * 5.8, 0.75, 0.75, 0.05, '#f2c21a', { all: 1 }); } } });
    if (ci === 19) route4bypass(b, grp); if (ci === 18) depot(b, grp); if (ci === 21) school(b, grp, r);
  }

  // --- 沿線の施設（landmarks.glb）：ベルモール・平出むつみ幼稚園・アークタウン・清原中央公園・かしの森公園 ---
  // 座標は実測（東=+x, 南=+z）。LMO は build_landmarks.py の ORIGIN と同じ値
  const LMO = { LM_BellMall: [-1050, 0], LM_BellDeck: [-1142, -98], LM_Kinder: [-236, -163.5], LM_KinderYard: [-236, -132], LM_ArcHall: [-108.9, -63.3], LM_ArcSkate: [37.3, -53.1], LM_ArcShops: [-58.3, -130.5], LM_ArcOffice: [36, -160.6], LM_ArcFront: [-40, -95], LM_Kiyohara: [3856, 1060], LM_KiyoTennis: [3835, 922] };
  const ARC = [[-159, -8], [-143, -113], [-140, -141], [-140, -186], [-47.5, -188], [16, -190], [75, -194], [65, -116], [57.5, -38], [55, -8]], KIDS = [[-264, -181], [-209, -181], [-209, -111], [-264, -111]];
  const KASHI = [[6517, -2359], [6513, -2310], [6495, -2248], [6468, -2194], [6466, -2149], [6464, -2082], [6469, -2043], [6483, -2000], [6484, -1962], [6487, -1926], [6515, -1930], [6530, -1841], [6508, -1805], [6569, -1735], [6624, -1723], [6642, -1785], [6651, -1815], [6655, -1843], [6657, -1866], [6658, -1893], [6655, -1931], [6648, -1970], [6643, -1992], [6618, -2065], [6598, -2126], [6522, -2357]];
  const VOID = new Batch(), VOIDG = new T.Group(); VOIDG.userData.own = []; // 施設と重なる元の建物は、乱数だけ消費してここへ捨てる
  const inOval = (x, z, m = 0) => ((x - 3854) / (33 + m)) ** 2 + ((z - 1026) / (44 + m)) ** 2 < 1, KIYO = [[3806, 866], [3914, 866], [3914, 985], [3806, 985]], KIYO2 = [[3812, 1118], [3890, 1096], [3906, 1118], [3828, 1142]];
  const siteCell = (x, z) => x > 6000 ? inPoly(KASHI, x, z) : x > 3700 && x < 4000 && (inOval(x, z, 9) || inPoly(KIYO, x, z) || inPoly(KIYO2, x, z));
  const siteOf = (a, i) => { if (!LM3) return false; const P = unpack(a, i), n = P.length, x = P.reduce((t, p) => t + p[0], 0) / n, z = P.reduce((t, p) => t + p[1], 0) / n; return x > 6000 ? inPoly(KASHI, x, z) : x > 3700 ? x < 4000 && (inOval(x, z) || inPoly(KIYO2, x, z) || Math.hypot(x - 3812, z - 1090) < 8) : inPoly(ARC, x, z) || inPoly(KIDS, x, z); };
  const segD = (P, x, z) => { let m = 1e9; for (let i = 0; i < P.length - 1; i++) { const [ax, az] = P[i], dx = P[i + 1][0] - ax, dz = P[i + 1][1] - az, t = clamp(((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz), 0, 1); m = Math.min(m, Math.hypot(ax + dx * t - x, az + dz * t - z)); } return m; };
  const ring = (x, z, a, c = a, n = 28) => Array.from({ length: n }, (_, i) => [x + Math.cos(i / n * 6.2832) * a, z + Math.sin(i / n * 6.2832) * c]);
  // かしの森公園：園路・広場・木立の配置を1度だけ決め、区画ごとに分けて置く
  const KW = { loop: [[6655, -1938], [6625, -1944], [6595, -1945], [6552, -1975], [6512, -2030], [6500, -2095], [6532, -2140], [6575, -2118], [6606, -2050], [6628, -1990], [6625, -1944]], south: [[6595, -1945], [6603, -1905], [6618, -1862], [6612, -1812], [6636, -1790]], north: [[6532, -2140], [6512, -2200], [6524, -2280]] };
  let KT = null; const kashiTrees = () => KT || (KT = (() => { const r = rng(4181), o = []; for (let i = 0; i < 9000 && o.length < 470; i++) { const x = 6462 + r() * 200, z = -2358 + r() * 640; if (!inPoly(KASHI, x, z) || !inPoly(KASHI, x + 4, z) || !inPoly(KASHI, x - 4, z)) continue;
    if (Object.values(KW).some(P => segD(P, x, z) < 4.2) || Math.hypot(x - 6595, z + 1945) < 25 || Math.hypot(x - 6566, z + 1905) < 21 || Math.hypot(x - 6594, z + 1876) < 9 || Math.hypot(x - 6540, z + 1962) < 8 || Math.hypot((x - 6572) / 1.0, (z + 2045) / 1.45) < 36) continue;
    if (Math.hypot(x - 6650, z + 1925) < 13 || o.some(t => Math.hypot(t[0] - x, t[1] - z) < (z < -2130 || z > -1880 ? 4.4 : 5.4))) continue; const [s, l] = projS(x, z, clamp(13860 - (z + 1993) * 1.05, 13400, 14480)); if (Math.abs(l) < 20) continue; o.push([x, z, s, Math.abs(l), r()]); } return o; })());
  function sites(b, grp, ci) {
    const r = rng(ci + 7001), P0 = (x, z, a = 0, y = 0) => new T.Matrix4().makeRotationY(a).setPosition(x, y, z).premultiply(RM), lm = (k, ...e) => b.inst(k, e.length ? P0(...e) : P0(LMO[k][0], LMO[k][1]));
    const stall = (x0, x1, z, dir, p = 0.55) => { for (let x = x0; x <= x1; x += 2.6) { b.flat('paint', RM, x, 0.035, z, 0.12, 4.9, WHITE); if (x + 2.6 <= x1 && r() < p) { const M = P0(x + 1.3, z, dir * Math.PI / 2, 0.02), e = M.elements; carStatic(b, M, pick(r, CARCOL), Math.abs(projS(e[12], e[14], 2790)[1]) > 40); } } };
    const crowd = (n, x0, x1, z0, z1) => { for (let i = 0; i < n; i++) { const x = x0 + r() * (x1 - x0), z = z0 + r() * (z1 - z0); person(b, P0(x, z, r() * 6.28), 0, 0, r); } };
    if (ci === 13) { // ベルモール：北側の駐車場と正面玄関前の広場
      lm('LM_BellMall'); lm('LM_BellDeck'); lm('LM_Pylon', -957, -206, Math.PI / 2);
      cap(b, 'asphalt', [[-1163, -211], [-960, -211], [-957, -132], [-969, -129], [-1055, -139], [-1053, -155], [-1108, -161], [-1112, -129], [-1107, -104], [-1113, -48], [-1163, -48]], 0.015, '#e2e2e0', 0.15);
      cap(b, 'pave', [[-1050, -160], [-962, -160], [-962, -130], [-1050, -139.6]], 0.05, '#ecdcc6', 0.25); strip(b, 'pave', [[-1003, YOTO ? -186 : -211], [-1003, -160]], 0, 5, 0.05, '#ecdcc6', 0.25);
      for (const [z, d] of [...(YOTO ? [] : [[-203, 1]]), [-190, -1], [-184.5, 1], [-171, -1]]) { stall(-1104, -1060, z, d); stall(-1052, -1010, z, d); stall(-996, -967, z, d); }
      for (const x of [-1160.5]) for (let z = -200; z < -140; z += 2.6) if (r() < 0.5) carStatic(b, P0(x + 1, z, 0, 0.02), pick(r, CARCOL));
      for (let i = 0; i < 26; i++) carStatic(b, P0(-1159 + (i % 9) * 4.3, [-122, -98, -75][i / 9 | 0], Math.PI / 2, 13.22), pick(r, CARCOL));
      for (let x = -1100; x < -966 && !YOTO; x += 13) if (Math.abs(x + 1003) > 5) tree(b, RM, x, -208.8, 5 + r() * 1.5, r, pick(r, ['zelkova', 'cherry'])); for (const x of [-1044, -1034, -975, -966]) tree(b, RM, x, -153, 5.5 + r(), r, 'zelkova');
      for (const x of [-1022, -1016, -990, -984]) lm('LM_Bench', x, -150, Math.PI); crowd(16, -1025, -980, -158, -147);
      for (const x of [-1056, -1006, -964]) for (const z of [-197, -178]) { const M = P0(x, z); b.cyl('metal', M, 0, 3.6, 0, 0.06, 0.09, 7.2, '#8a8f92', 7); b.box('metal', M, 0, 7.2, 0, 1.6, 0.1, 0.3, '#6d7275', { all: 1 }); b.box('lamp', M, 0, 7.13, 0, 1.4, 0.04, 0.22, '#fff', { all: 1 }); }
    }
    if (ci === 17) { // 平出むつみ幼稚園：園庭と遊具
      lm('LM_Kinder'); lm('LM_KinderYard'); cap(b, 'lot', [[-262.4, -155.2], [-211.6, -155.2], [-211.6, -112.1], [-262.4, -112.1]], 0.012, '#e4cba0', 0.12); cap(b, 'pave', [[-262, -145], [-254, -147], [-229, -151.5], [-229, -148.5], [-254, -141.5], [-262, -139]], 0.045, '#eccfae', 0.25);
      lm('LM_Slide', -240, -133); lm('LM_Swing', -234, -118); lm('LM_Jungle', -251, -122); cap(b, 'asphalt', [[-280, -184], [-264, -185], [-264, -127], [-281, -129]], 0.0, '#e2e2e0', 0.15); for (let z = -180; z < -150; z += 2.7) { b.flat('paint', RM, -276.6, 0.03, z, 5, 0.12, WHITE); if (r() < 0.6) carStatic(b, P0(-276.6, z + 1.35, 0, 0.01), pick(r, CARCOL)); }
      for (const [x, z] of [[-258, -115], [-246, -113.8], [-222, -114], [-214, -118], [-213.5, -127], [-258, -130]]) tree(b, RM, x, z, 4.4 + r() * 1.8, r, pick(r, ['cherry', 'broad'])); crowd(9, -256, -228, -146, -124); lm('LM_Bench', -228.5, -134, -Math.PI / 2); lm('LM_Bench', -228.5, -138, -Math.PI / 2);
    }
    if (ci === 18) { // アークタウン宇都宮：芝生広場を囲む大屋根広場・店舗・スケートパーク
      for (const k of ['LM_ArcHall', 'LM_ArcSkate', 'LM_ArcShops', 'LM_ArcOffice', 'LM_ArcFront']) lm(k); lm('LM_ArcSign', -22, -12.6);
      cap(b, 'grass', ARC, -0.03, '#c0dc98', 0.1); cap(b, 'pave', [[-93, -22], [-8, -22], [-8, -9.5], [-93, -9.5]], 0.02, '#e9dfd0', 0.25);
      const W = [[[-86, -20], [-82, -60], [-82, -113], [-60, -117]], [[-12, -20], [-4, -50], [-16, -88], [-40, -112], [-60, -117]], [[-82, -60], [-50, -42], [-14, -34]], [[-4, -50], [12, -44]], [[-16, -88], [14, -118], [26, -138]]]; W.forEach((q, i) => strip(b, 'pave', fine(q, 4), 0, i > 1 ? 2.6 : 4, 0.012 + i * 0.004, '#e9dfd0', 0.25));
      cap(b, 'pave', [[-84, -121], [-32, -121], [-32, -113], [-84, -113]], 0.035, '#e2cfb4', 0.25); cap(b, 'asphalt', [[-137, -183], [-88, -184], [-88, -145], [-137, -144]], 0.01, '#e2e2e0', 0.15); for (const [z, d] of [[-179, 1], [-166, -1], [-160.5, 1], [-148, -1]]) stall(-134, -92, z, d, 0.45);
      cap(b, 'lot', ring(-57, -70, 11, 9), 0.02, '#e8cf9c', 0.12); lm('LM_Slide', -57, -72); lm('LM_Jungle', -51, -64); lm('LM_Swing', -65, -65, 0.5); lm('LM_Pavilion', -27, -62); lm('LM_Toilet', -112, -124, 0.0);
      for (const [x, z, a] of [[-46, -46, 0.5], [-34, -41, 0.5], [-9, -62, -1.3], [-12, -74, -1.3], [-79, -80, 1.57], [-79, -92, 1.57]]) lm('LM_Bench', x, z, a);
      for (let i = 0, n = 0; i < 700 && n < 58; i++) { const x = -155 + r() * 225, z = -188 + r() * 172; if (!inPoly(ARC, x, z) || W.some(q => segD(q, x, z) < 3.6) || (x > -137 && x < -82 && z > -100 && z < -26) || (x > -140 && x < -86 && z < -142) || (x > 6 && z > -106) || (x > 8 && z < -134) || (x > -88 && x < -30 && z < -110 && z > -143) || (x > -95 && x < -6 && z > -24) || Math.hypot(x + 57, z + 70) < 15 || Math.hypot((x + 38) / 1.5, z + 78) < 17 || Math.hypot(x + 112, z + 124) < 8) continue; n++; tree(b, RM, x, z, 3.8 + r() * 2.6, r, pick(r, ['cherry', 'zelkova', 'broad'])); }
      crowd(8, -100, -70, -56, -44); crowd(10, -70, -20, -118, -114); crowd(8, -60, -20, -56, -48); crowd(9, 24, 44, -40, -16); crowd(6, -80, -14, -19, -16);
    }
    if (ci === 40) { // 清原中央公園：体育館・テニスコート・園路と木立
      lm('LM_Kiyohara'); lm('LM_KiyoTennis'); lm('LM_KiyoSign', 3846, 872.5, Math.PI); cap(b, 'grass', [[3806, 868], [3912, 868], [3912, 985], [3806, 985]], -0.05, '#c2e096', 0.1); cap(b, 'pave', ring(3854, 1026, 40, 51, 40), -0.03, '#e6ddcf', 0.22); cap(b, 'pave', [[3806, 1118], [3890, 1092], [3909, 1118], [3828, 1146]], -0.02, '#e6ddcf', 0.22);
      strip(b, 'pave', fine([[3864, 870], [3864, 925], [3862, 975]], 5), 0, 4.5, -0.012, '#e6ddcf', 0.25); cap(b, 'pave', [[3838, 868], [3870, 868], [3870, 877], [3838, 877]], -0.004, '#e6ddcf', 0.25);
      for (const [x, z] of [[3812, 884], [3822, 889], [3831, 884], [3868.5, 886], [3859.5, 893], [3868.5, 902], [3869, 918], [3868.5, 934], [3859.6, 906], [3869, 950], [3881, 888], [3893, 892], [3904, 887], [3884, 906], [3899, 912], [3888, 928], [3905, 934], [3880, 946], [3896, 950], [3814, 936], [3822, 942], [3813, 950], [3824, 954], [3897, 985], [3903, 1000], [3899, 1016], [3906, 1032], [3901, 1050], [3906, 1068]]) if (!nearRoad(x, z, 1.4)) tree(b, RM, x, z, 5.5 + r() * 3, r, pick(r, ['zelkova', 'cherry', 'broad']));
      lm('LM_Pavilion', 3815.5, 962, 0); for (const z of [890, 912, 940]) lm('LM_Bench', 3860.6, z, Math.PI / 2); crowd(8, 3861, 3867, 880, 965); crowd(4, 3840, 3853, 925, 948);
    }
    if (ci >= 67 && ci <= 72) { // かしの森公園：木立・芝生広場・園路
      if (ci === 69) {
        cap(b, 'grass', KASHI, -0.05, '#bcd894', 0.1); let i = 0; for (const k in KW) strip(b, 'pave', fine(KW[k], 4), 0, 3.2, -0.012 + 0.006 * i++, '#e6dac6', 0.25); cap(b, 'pave', ring(6595, -1945, 15), 0.012, '#eadfce', 0.25); cap(b, 'lot', ring(6566, -1905, 17, 14), 0.0, '#e4cc9a', 0.12); cap(b, 'pave', [[6640, -1945], [6657.5, -1945], [6658.5, -1905], [6646, -1905]], 0.006, '#eadfce', 0.25);
        lm('LM_KashiSign', 6652.5, -1918, Math.PI / 2 + 0.05); lm('LM_Slide', 6566, -1908, 0.9); lm('LM_Swing', 6558, -1897, 0.4); lm('LM_Jungle', 6575, -1897); lm('LM_Toilet', 6594, -1876, Math.PI / 2); lm('LM_Pavilion', 6540, -1962, 0.5);
        for (let j = 0; j < 8; j++) { const a = j * 0.785 + 0.39; lm('LM_Bench', 6595 + Math.cos(a) * 13, -1945 + Math.sin(a) * 13, Math.atan2(-Math.cos(a), -Math.sin(a))); } for (const [x, z, a] of [[6618, -2006, -1.2], [6601, -2047, -1.2], [6522, -2010, 1.9], [6640, -1941, Math.PI]]) lm('LM_Bench', x, z, a); crowd(14, 6585, 6650, -1955, -1935); crowd(8, 6555, 6590, -2060, -2020); crowd(6, 6556, 6578, -1914, -1896);
      }
      kashiTrees().forEach(([x, z, s, l, q]) => { if (Math.floor(s / CH) !== ci) return; b.woods = l > 62; tree(b, RM, x, z, l > 62 ? 8 + q * 5 : 6 + q * 3.5, r, q < 0.36 ? 'broad' : q < 0.7 ? 'cherry' : 'zelkova'); b.woods = false; });
    }
  }

  // --- 鬼怒通り・新4号国道・辰街道を流れる車 ---
  const flow = { group: new T.Group(), cars: [], tg: {} };
  {
    worldGroup.add(flow.group); for (const c of 'gyr') flow.tg[c] = lampMat();
    const lanes = []; REAL.FL.forEach(a => { const P = fine(unpack(a, 1), 6), k = a[0], q = sampleRoute(4261), zx = [q.x - RO[0], q.z - RO[1]]; const mk = (Q, off) => { let d = 0; const D = Q.map((p, i) => i ? d += Math.hypot(p[0] - Q[i - 1][0], p[1] - Q[i - 1][1]) : 0); let cr = null; if (k === 2) { let m = 9e9; Q.forEach((p, i) => { const e = Math.hypot(p[0] - zx[0], p[1] - zx[1]); if (e < m) { m = e; cr = D[i]; } }); } lanes.push({ k, P: Q, D, L: d, off, cr }); }; if (k === 2) { mk(P, -2.1); mk(P.slice().reverse(), -2.1); } else { mk(P, k ? -2 : -1.9); mk(P, k ? 2 : 1.9); } });
    lanes.forEach((l, li) => { const n = l.k === 2 ? 4 : l.k === 1 ? 6 : 4; for (let i = 0; i < n; i++) {
      let g; if (FLEET) g = FLEET.add('Car_' + CARK[carNo++ % 7], CARCOL[(i * 5 + li) % 12], flow.group); else { g = new T.Group(); const b = new Batch(); carStatic(b, ID, CARCOL[(i * 5 + li) % 12]); b.build(g, false); flow.group.add(g); }
      g.rotation.order = 'YZX'; flow.cars.push({ g, l, d: (i + 0.4 * (li % 3)) * l.L / n, v: 12, max: l.k === 1 ? 19 : 12.5 }); } });
    // 辰街道の信号：電車が近づくと赤
    const sb = new Batch(), F0 = frame(4261, 0, 0, true);
    for (const k of [-1, 1]) { const M = F0.clone().multiply(new T.Matrix4().makeRotationY(k > 0 ? -Math.PI / 2 : Math.PI / 2)).multiply(new T.Matrix4().makeTranslation(8.5, 0, -7)); sb.cyl('metal', M, 0, 3, 0, 0.09, 0.13, 6, POLE, 9); sb.box('metal', M, 0, 5.7, 1.8, 0.1, 0.1, 3.6, POLE, { all: 1 }); sb.box('metal', M, 0, 5.3, 3.2, 0.24, 0.48, 1.5, '#d8dadb', { all: 1 }); [...'gyr'].forEach((c, j) => { const q = new T.Mesh(lensG, flow.tg[c]); q.position.set(-0.14, 5.3, 2.73 + j * 0.47); q.applyMatrix4(M); flow.group.add(q); }); }
    sb.build(flow.group);
  }
  const flowAt = (l, d) => { d = clamp(d, 0, l.L - 0.01); let i = Math.min(l.P.length - 2, Math.floor(d / l.L * (l.P.length - 1))); while (i > 0 && l.D[i] > d) i--; while (i < l.P.length - 2 && l.D[i + 1] < d) i++; const p = l.P[i], q = l.P[i + 1], t = (d - l.D[i]) / (l.D[i + 1] - l.D[i]); return [p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, (q[0] - p[0]) / (l.D[i + 1] - l.D[i]), (q[1] - p[1]) / (l.D[i + 1] - l.D[i])]; };
  function updateFlow(dt, s) {
    flow.group.visible = s > 2500 && s < 5000; if (!flow.group.visible) return;
    const e = (GAME.sHero - 4261) * GAME.dir, f = (4261 - GAME.sOpp) * GAME.dir, stop = (e > -150 && e < 34) || (f > -150 && f < 34);
    for (const c of 'gyr') flow.tg[c].color.copy((stop ? 'r' : 'g') === c ? lampOn[c] : lampOff[c]);
    flow.cars.forEach(c => {
      let lim = 99; const l = c.l; if (l.cr !== null && stop) { const d = l.cr - 11 - c.d; if (d > -2 && d < 60) lim = d; }
      flow.cars.forEach(o => { if (o === c || o.l !== l) return; const d = o.d - c.d - 6.6; if (d > -6 && d < 45) lim = Math.min(lim, d); });
      const want = lim < 60 ? Math.min(c.max, Math.sqrt(Math.max(0, lim) * 5)) : c.max; c.v += clamp(want - c.v, -7 * dt, 2 * dt); if (lim <= 0.2) c.v = 0;
      c.d += c.v * dt; if (c.d > l.L && !flow.cars.some(o => o !== c && o.l === l && o.d < 9)) c.d = 0;
      const [x, z, ux, uz] = flowAt(l, c.d), y = l.k === 1 ? hwY(z, 0) + 0.03 : 0.01, y2 = l.k === 1 ? hwY(z + uz * 2, 0) + 0.03 : 0.01, up = l.cr !== null ? 0.19 * clamp((9.5 - Math.abs(c.d - l.cr)) / 4, 0, 1) : 0;
      c.g.position.set(RO[0] + x - uz * l.off, y + up, RO[1] + z + ux * l.off); c.g.rotation.y = -Math.atan2(uz, ux); c.g.rotation.z = Math.atan((y2 - y) / 2);
    });
  }

  // =========================================================================
  // 6c. 鬼怒川〜飛山〜清原工業団地〜ゆいの杜〜芳賀・高根沢工業団地〜終点の先
  //     建物の形・道路・土地の使われ方は地図データ、谷の高さは標高データによる
  // =========================================================================
  const E = REAL.E, EREAL0 = 4790;
  // 位置(実測座標)→ [路線上の距離s, 横位置lat]
  const projS = (x, z, s) => { let l = 0; for (let i = 0; i < 4; i++) { const p = sampleRoute(s), dx = x + RO[0] - p.x, dz = z + RO[1] - p.z; s = clamp(s + dx * Math.cos(p.heading) - dz * Math.sin(p.heading), 0, ROUTE_LEN); l = dx * p.nx + dz * p.nz; } return [s, l]; };
  const byChunk = new Map(), put = (s, k, v) => { const c = Math.floor(clamp(s, 0, ROUTE_LEN - 1) / CH); if (!byChunk.has(c)) byChunk.set(c, { cells: [], roads: [], b: [] }); byChunk.get(c)[k].push(v); };
  const inFlood = s => s > 4872 && s < 5560;
  const ARENA0 = [[4135, -214, 88], [3930, 1252, 84]];
  const CELLS = new Map(), cellAt = (i, j) => CELLS.get(i * 1000 + j);
  { // 土地区画（20m角）
    const pts = []; for (let s = EREAL0; s <= ROUTE_LEN; s += 20) { const p = sampleRoute(s); pts.push([s, p.x - RO[0], p.z - RO[1]]); }
    let last = 0;
    E.G.forEach((row, j) => { let i = 0; for (const [, ch, n] of row.matchAll(/([^\d])(\d*)/g)) for (let q = 0; q < (+n || 1); q++, i++) { if (ch === ' ') continue; const x = E.GO[0] + i * 20, z = E.GO[1] + j * 20; let m = 1e12; for (let k = 0; k < pts.length; k++) { const d = (pts[k][1] - x - 10) ** 2 + (pts[k][2] - z - 10) ** 2; if (d < m) { m = d; last = k; } } const c = { ch, x, z, i, j, s: pts[last][0], al: Math.sqrt(m) }; CELLS.set(i * 1000 + j, c); if (!inFlood(c.s) && !ARENA0.some(a => Math.hypot(a[0] - x - 10, a[1] - z - 10) < a[2])) put(c.s, 'cells', c); } });
  }
  // 競技場：地図の中心位置と大きさに合わせる [x, z, 半径, 種類]
  const ARENA = [[4135, -214, 100, 'foot'], [3930, 1252, 92, 'base']].map(a => { let m = 1e9, at = 0; for (let s = 7000; s < 9800; s += 10) { const p = sampleRoute(s), d = Math.hypot(p.x - RO[0] - a[0], p.z - RO[1] - a[1]); if (d < m) { m = d; at = s; } } return [...a, at, m]; });
  const inArena = (x, z, m = 0) => ARENA.some(a => Math.hypot(a[0] - x, a[1] - z) < a[2] + m);
  function arena(b, grp, [X, Z, R, kind]) {
    const M = new T.Matrix4().makeTranslation(X, 0, Z).premultiply(RM), g = new T.Group(); g.userData.own = grp.userData.own; g.applyMatrix4(M); grp.add(g); b.flat('pave', M, 0, -0.04, 0, R * 1.9, R * 1.9, '#e6dfd2', 0.2);
    const N = 48, P = [], f = kind === 'foot'; // 客席の断面を一周させる
    for (let i = 0; i < N; i++) { const a = i / N * Math.PI * 2, c = Math.cos(a), q = Math.sin(a), e = f ? 0.34 : 0.8, rx = f ? 44 : 60, rz = f ? 63 : 60, u = Math.sign(c) * Math.pow(Math.abs(c), e), v = Math.sign(q) * Math.pow(Math.abs(q), e), H = f ? (c < -0.6 ? 11 : c > 0.6 ? 9 : 6.5) : (c * 0.7 - q * 0.7 < -0.35 ? 11 : 4.5), D = H * 1.9; P.push([[u * rx, 1.2, v * rz], [u * (rx + D), H, v * (rz + D)], [u * (rx + D + 0.6), H, v * (rz + D + 0.6)], [u * (rx + D + 1.5), 0, v * (rz + D + 1.5)], H]); }
    for (let i = 0; i < N; i++) { const p = P[i], q = P[(i + 1) % N], n = Math.max(3, Math.round(p[4] / 1.1)), mix = (a, c, t) => a.map((v, j) => v + (c[j] - v) * t); for (let k = 0; k < n; k++) b.quad('plain', M, [mix(p[0], p[1], k / n), mix(p[0], p[1], (k + 1) / n), mix(q[0], q[1], (k + 1) / n), mix(q[0], q[1], k / n)], (i % 6 === 0) ? '#d9d7d0' : f ? (k % 2 ? '#2f8d52' : '#e7e9e4') : (k % 2 ? '#2d6fae' : '#dfe4e8')); b.quad('plain', M, [p[1], p[2], q[2], q[1]], '#cfcdc6'); b.quad('panel', M, [p[2], p[3], q[3], q[2]], '#ece9e1', [[0, 1], [0, 0], [1, 0], [1, 1]]); b.quad('plain', M, [[p[0][0], 0, p[0][2]], p[0], q[0], [q[0][0], 0, q[0][2]]], '#b9bcb6'); }
    if (f) { b.flat('grass', M, 0, 0.0, 0, 88, 126, '#c8ff9a', 0.1); for (const x of [-34, 34]) b.flat('paint', M, x, 0.03, 0, 0.14, 105, WHITE); for (const z of [-52.5, 0, 52.5]) b.flat('paint', M, 0, 0.03, z, 68, 0.14, WHITE); for (const k of [-1, 1]) { b.flat('paint', M, 0, 0.03, k * 36, 40.3, 0.14, WHITE); for (const x of [-20.15, 20.15]) b.flat('paint', M, x, 0.03, k * 44.2, 0.14, 16.5, WHITE); b.box('metal', M, 0, 2.44, k * 52.5, 7.4, 0.12, 0.12, '#fff', { all: 1 }); for (const x of [-3.7, 3.7]) b.box('metal', M, x, 1.22, k * 52.5, 0.12, 2.44, 0.12, '#fff', { all: 1 }); } for (let i = 0; i < 36; i++) { const a = i / 18 * Math.PI, c = (i + 1) / 18 * Math.PI, w = 9.15, v = 9.05; b.quad('paint', M, [[Math.cos(a) * v, 0.03, Math.sin(a) * v], [Math.cos(c) * v, 0.03, Math.sin(c) * v], [Math.cos(c) * w, 0.03, Math.sin(c) * w], [Math.cos(a) * w, 0.03, Math.sin(a) * w]].reverse(), WHITE, undefined, true); if (i > 16) break; }
      b.box('plain', M, -58, 16, 0, 20, 0.5, 96, '#f2f3f1', { all: 1 }); for (let z = -45; z <= 45; z += 15) b.box('metal', M, -65, 13, z, 0.4, 6, 0.4, '#d5d8d9', { all: 1 }); bigSign(g, 'グリーンスタジアム', 34, 3.2, -68.6, 8, 0, -Math.PI / 2, '#1f7a45', '#fff'); }
    else { b.flat('grass', M, 0, 0.0, 0, 118, 118, '#c8ff9a', 0.1); const Q = M.clone().multiply(new T.Matrix4().makeRotationY(Math.PI / 4).setPosition(-26, 0, 26)); b.flat('lot', Q, 14, 0.02, 0, 42, 42, '#c79a6a', 0.12); b.flat('grass', Q, 14, 0.03, 0, 24, 24, '#c8ff9a', 0.1); bigSign(g, '清原球場', 18, 3, -R * 0.86, 7, 0, -Math.PI / 2, '#1d4f8a', '#fff'); }
    for (const [x, z] of [[-74, -74], [74, -74], [-74, 74], [74, 74]]) { b.cyl('metal', M, x, 17, z, 0.45, 0.9, 34, '#c9cdd0', 10); b.box('metal', M, x, 34, z, 9, 5, 0.6, '#9ea4a8', { all: 1 }); const L = M.clone().multiply(new T.Matrix4().makeRotationY(Math.atan2(-x, -z)).setPosition(x, 34, z)); for (let i = 0; i < 12; i++) b.box('lamp', L, (i % 4) * 2 - 3, (i / 4 | 0) * 1.4 - 1.4, 0.6, 1.3, 1, 0.3, '#fff', { all: 1 }); }
  }
  const roadHash = new Map(), rk = (x, z) => Math.floor(x / 10) * 10007 + Math.floor(z / 10);
  const nearRoad = (x, z, m, but = -1) => { for (let a = -1; a < 2; a++) for (let c = -1; c < 2; c++) for (const q of roadHash.get(rk(x + a * 10, z + c * 10)) || []) if (q[3] !== but && Math.hypot(q[0] - x, q[1] - z) < q[2] + m) return true; return false; };
  const crossRoad = (x, z, m, an) => { for (let a = -1; a < 2; a++) for (let c = -1; c < 2; c++) for (const q of roadHash.get(rk(x + a * 10, z + c * 10)) || []) if (Math.abs(Math.sin(q[4] - an)) > 0.45 && Math.hypot(q[0] - x, q[1] - z) < q[2] + m) return true; return false; };
  const JN = []; // 大通りの歩道が切れる所（脇道の出入口）
  const XROAD = {}; // 実測区間の交差点：脇道の中心線（世界座標） 'c|向き' → 中央から外へ
  E.R.forEach((a, i) => {
    const s0 = E.RS[i]; if (inFlood(s0)) return; const w = a[0], cls = E.RC[i], F = fine(unpack(a, 1), 5); let run = [], pl = null, S = s0;
    const flush = () => { if (run.length > 1) put(s0, 'roads', { w, cls, P: run, i, s: s0 }); run = []; };
    F.forEach((p, n) => {
      const k = rk(p[0], p[1]); if (!roadHash.has(k)) roadHash.set(k, []); roadHash.get(k).push([p[0], p[1], w / 2, i, Math.atan2(F[Math.min(F.length - 1, n + 1)][1] - F[Math.max(0, n - 1)][1], F[Math.min(F.length - 1, n + 1)][0] - F[Math.max(0, n - 1)][0])]);
      const [s, l] = projS(p[0], p[1], S); S = s; const st = s > 10590 && s < ROUTE_LEN - 2;
      if (st && pl !== null && Math.abs(l) < 40 && Math.sign(l) === Math.sign(pl) && (Math.abs(l) - 14) * (Math.abs(pl) - 14) < 0) JN.push({ s, k: Math.sign(l), w });
      if (st && pl !== null && Math.sign(l) !== Math.sign(pl) && Math.abs(l) < 14 !== Math.abs(pl) < 14) JN.push({ s, k: Math.sign(Math.abs(l) > 14 ? l : pl), w });
      if (st && Math.abs(l) < 12.2) flush(); else run.push(p); pl = l;
    }); flush();
    for (const c of crossings) if (c > 5000 && Math.abs(c - s0) < 260) for (const e of [-1, 1]) { // 交差点から外へ延びる区間を取り出す
      const q = F.map(p => [...projS(p[0], p[1], c), p[0] + RO[0], p[1] + RO[1]]), ok = p => Math.abs(p[0] - c) < 15 && p[1] * e > 9 && p[1] * e < 21, n = q.reduce((t, p, j) => ok(p) && (t < 0 || p[1] * e < q[t][1] * e) ? j : t, -1); if (n < 0 || w < 5) continue;
      const up = n + 1 < q.length && q[n + 1][1] * e > q[n][1] * e, L = (up ? q.slice(n) : q.slice(0, n + 1).reverse()).filter(p => p[1] * e > 9).map(p => [p[2], p[3]]), o = XROAD[c + '|' + e]; const off = Math.abs(q[n][0] - c); if (L.length > 4 && (!o || o.off > off)) { XROAD[c + '|' + e] = L.slice(0, 26); XROAD[c + '|' + e].off = off; }
    }
  });
  E.B.forEach((a, i) => { if (!inFlood(a[0]) && !inArena(a[2] / 10, a[3] / 10)) put(a[0], 'b', [a, i]); });
  const XE = E.X.filter(x => x[0] > 5560), nearX = (s, m) => XE.some(x => Math.abs(x[0] - s) < x[1] / 2 + m);
  const atJn = (s, k, m) => JN.some(j => j.k === k && Math.abs(j.s - s) < j.w / 2 + m);
  const sideGaps = (a, b, k) => { let o = [[a, b]]; JN.forEach(j => { if (j.k !== k || j.s < a - 9 || j.s > b + 9) return; const h = j.w / 2 + 0.6; o = o.flatMap(([p, q]) => j.s + h <= p || j.s - h >= q ? [[p, q]] : [[p, j.s - h], [j.s + h, q]].filter(r => r[1] - r[0] > 0.3)); }); return o; };

  const SKIPN = /院|整体|DELIGHT|ブルーマン|居酒屋|Dance|公民館|通信隊|変電所|保安/;
  const isPlant = s => (s > 7150 && s < 10350) || s > 12040;
  function gableRoof(b, M, w, d, y, t, hex, wallC, m = 'metal') { // 切妻の折板屋根（棟はx方向）
    const X = w / 2 + 0.4, Z = d / 2 + 0.4; b.quad(m, M, [[-X, y, Z], [X, y, Z], [X, y + t, 0], [-X, y + t, 0]], hex); b.quad(m, M, [[X, y, -Z], [-X, y, -Z], [-X, y + t, 0], [X, y + t, 0]], hex);
    for (const s of [-1, 1]) b.quad('plain', M, s > 0 ? [[X - 0.4, y, d / 2], [X - 0.4, y, -d / 2], [X - 0.4, y + t, 0], [X - 0.4, y + t, 0]] : [[-X + 0.4, y, -d / 2], [-X + 0.4, y, d / 2], [-X + 0.4, y + t, 0], [-X + 0.4, y + t, 0]], wallC);
  }
  // 工場・倉庫：屋根と外壁の組み合わせ、搬入口、屋上の換気設備、タンク、煙突
  function plant(b, grp, P, M, w, d, A, h, r, side, y0, al) {
    const v = r(), full = A / (w * d) > 0.88, c = pick(r, ['#ffffff', '#e6edf0', '#efe9da', '#dfe6dc', '#d8dfe6']), bc = pick(r, ['#2f6ea3', '#3c7f62', '#8a5a48', '#c0392b', '#54616b', '#2b8f9b']);
    if (full && v < 0.34) { extrude(b, 'corr', P, y0, h, c, null, 1 / 13); const t = Math.min(5, Math.min(w, d) * 0.1); const Q = w >= d ? M : M.clone().multiply(new T.Matrix4().makeRotationY(Math.PI / 2)), W = Math.max(w, d), D = Math.min(w, d); gableRoof(b, Q, W, D, h, t, pick(r, ['#8fa3ad', '#7f8f86', '#9b8f86', '#6f8597']), '#dfe4e5'); for (let i = 0; i < Math.min(9, W / 9 | 0); i++) { const x = -W / 2 + (i + 0.5) * 9; if (Math.abs(x) < W / 2 - 3) { b.cyl('metal', Q, x, h + t + 0.5, 0, 0.55, 0.55, 1.1, '#d5dadc', 12); b.geo('metal', Q.clone().multiply(scaleM(x, h + t + 1.1, 0, 0.72, 0.42, 0.72)), sphereG, '#c2c9cc'); } } }
    else if (full && v < 0.55 && w > 26) { extrude(b, 'corr', P, y0, h, c, '#8d979c', 1 / 13); const n = Math.min(12, Math.max(3, Math.round(w / 9))), q = w / n; for (let i = 0; i < n; i++) { const x = -w / 2 + i * q, e = d / 2 - 0.2, t = 3; b.quad('metal', M, [[x, h, e], [x + q, h + t, e], [x + q, h + t, -e], [x, h, -e]], '#93a4ab'); b.quad('gloss', M, [[x + q, h, e], [x + q, h, -e], [x + q, h + t, -e], [x + q, h + t, e]], '#8fb3c2'); b.quad('plain', M, [[x, h, e], [x + q, h, e], [x + q, h + t, e], [x, h, e]], '#d5dadb'); b.quad('plain', M, [[x + q, h, -e], [x, h, -e], [x + q, h + t, -e], [x + q, h + t, -e]], '#d5dadb'); } }
    else { extrude(b, v < 0.8 ? 'panel' : 'factory', P, y0, h, c, '#a7aaa6', v < 0.8 ? 1 / 13 : 1 / 16); outer(P, (p, e, L, u) => panel(b, 'plain', p, u, L / 2, L + 0.1, h - 1.0, 1.0, 0.07, bc)); outer(P, (p, e, L, u) => b.quad('plain', RM, [onWall(p, u, L, -0.05, h), onWall(p, u, 0, -0.05, h), onWall(p, u, 0, -0.05, h + 0.6), onWall(p, u, L, -0.05, h + 0.6)], '#cfd3d1')); if (full && A > 2600) { const w2 = w * 0.34, x = (r() - 0.5) * w * 0.4; b.box('ribbon', M, x, h + 2, 0, w2, 4, d * 0.46, '#ffffff', { uvs: 1 / 13, top: '#a7aaa6' }); } }
    if (!full) return;
    const zf = side * d / 2; // 道路側の搬入口・人の出入口・屋上の機器
    const n = Math.min(7, w / 9 | 0); for (let i = 0; i < n; i++) { const x = (i - (n - 1) / 2) * 7.4; b.box('metal', M, x, 2, zf + side * 0.04, 4.2, 4, 0.1, i % 3 === 1 ? '#6f7b82' : '#b9c1c5', { all: 1 }); for (let q = 1; q < 6; q++) b.box('metal', M, x, q * 0.66, zf + side * 0.1, 4.2, 0.04, 0.03, '#7d868b', { all: 1 }); if (r() < 0.25 && al - Math.hypot(w, d) / 2 > 26) truckInto(b, M.clone().multiply(new T.Matrix4().makeRotationY(-side * Math.PI / 2).setPosition(x, 0, zf + side * 4.8)), pick(r, ['#e9ebeb', '#2f6ea3', '#3c7f62']), r() < 0.4 ? 6 : 3.6); }
    if (n > 1) b.box('plain', M, 0, 4.5, zf + side * 1.2, n * 7.4, 0.22, 2.5, '#d6dadb', { all: 1 });
    if (v >= 0.55) for (let i = 0; i < Math.min(8, A / 500 | 0); i++) { const x = (r() - 0.5) * w * 0.8, z = (r() - 0.5) * d * 0.75; b.box('metal', M, x, h + 0.8, z, 1.8 + r() * 2.4, 1.6, 1.8, '#b7babb', { all: 1 }); if (i % 3 === 0) b.box('metal', M, x + 2.6, h + 0.9, z, 3.4, 0.6, 0.6, '#c9ced0', { all: 1 }); }
    if (A > 1800 && r() < 0.4) { const x = -w / 2 + 3, k = 2 + (r() * 3 | 0); for (let i = 0; i < k; i++) { b.cyl('gloss', M, x + i * 4, 3.4, -zf - side * 3, 1.5, 1.5, 6.8, '#e6eaeb', 18); b.geo('gloss', M.clone().multiply(scaleM(x + i * 4, 6.8, -zf - side * 3, 1.5, 0.5, 1.5)), sphereG, '#dfe4e5'); } b.box('metal', M, x + k * 2, 5.4, -zf - side * 1.2, k * 4, 0.24, 0.24, '#9aa4a8', { all: 1 }); }
    if (A > 5000 && r() < 0.35) { const x = w * 0.36, H = h + 13; b.cyl('plain', M, x, H / 2, -zf * 0.6, 0.55, 0.9, H, '#dcdedd', 14); for (const y of [H - 1.5, H - 5]) b.cyl('plain', M, x, y, -zf * 0.6, 0.66, 0.7, 1.4, '#c8372d', 14); }
  }
  // ロードサイドの店：ガラスの正面、色帯、看板塔
  function shop(b, grp, P, M, w, d, A, h, r, side, name, y0, lift) {
    const c = pick(r, ['#c8372d', '#1f6fb2', '#2b8f55', '#e0902a', '#4a3a30', '#17337a']), zf = side * d / 2, H = Math.max(4.6, h);
    extrude(b, r() < 0.5 ? 'panel' : 'plain', P, y0, H, pick(r, ['#f6f4ee', '#e9e2d3', '#d9d3c7', '#c9b49a']), '#9b9a95'); outer(P, (p, e, L, u) => { panel(b, 'plain', p, u, L / 2, L + 0.16, H - 1.25, 1.35, 0.1, c); });
    if (A / (w * d) > 0.8) { const W = w * 0.72; storefront(b, M, W, 0.1, 2.95, zf + side * 0.11, side, r, pick(r, [4, 4, 1, 3]), 0); b.box('plain', M, 0, 1.55, zf, W + 0.3, 3.0, 0.2, '#6b6860', { all: 1 }); b.box('plain', M, 0, 3.15, zf + side * 0.8, W + 1.5, 0.2, 1.8, '#e3e3de', { all: 1 }); for (let i = 0; i < 3; i++) b.box('metal', M, (i - 1) * w * 0.22, H + 0.6, -zf * 0.3, 1.7, 1.2, 1.2, '#b7babb', { all: 1 }); }
    if (name) { const g = new T.Group(); g.userData.own = grp.userData.own; g.applyMatrix4(M); g.position.y += lift; grp.add(g); const W = Math.min(w * 0.7, 2 + name.length * 1.15); bigSign(g, name, W, Math.min(1.5, W / name.length * 1.35), 0, H - 0.55, zf + side * 0.2, side > 0 ? 0 : Math.PI, c, '#fff');
      if (r() < 0.7) { const x = w / 2 + 3, z = zf + side * 6; b.cyl('metal', M, x, 4, z, 0.16, 0.2, 8, '#d5d8da', 10); for (const e of [-1, 1]) bigSign(g, name, 4.2, 1.8, x, 7.4, z + e * 0.16, e > 0 ? 0 : Math.PI, c, '#fff'); b.box('metal', M, x, 7.4, z, 4.3, 1.9, 0.26, '#e6e8e8', { all: 1 }); } }
  }
  function townBuilding(b, grp, a, i, r, sl) {
    const s = a[0], fl = a[1], P = orient(unpack(a, 2)), A = -areaOf(P); if (P.length < 3 || A < 6) return; let u = null, bl = 0; outer(P, (p, q, L, v) => { if (L > bl) { bl = L; u = v; } });
    const V = P.map(p => projS(p[0], p[1], s)); if (V.some(([q, l]) => Math.abs(l) < (q > 10585 ? 16.2 : 6.2))) return; // 線路・大通りにかかる誤差は省く
    const pj = P.map(p => [p[0] * u[0] + p[1] * u[1], -p[0] * u[1] + p[1] * u[0]]), X0 = Math.min(...pj.map(p => p[0])), X1 = Math.max(...pj.map(p => p[0])), Z0 = Math.min(...pj.map(p => p[1])), Z1 = Math.max(...pj.map(p => p[1])), w = X1 - X0, d = Z1 - Z0, cx = (X0 + X1) / 2, cz = (Z0 + Z1) / 2, X = cx * u[0] - cz * u[1], Z = cx * u[1] + cz * u[0], fill = A / (w * d);
    const M = new T.Matrix4().makeRotationY(-Math.atan2(u[1], u[0])).setPosition(X, 0, Z).premultiply(RM), [ps, lat] = projS(X, Z, s), al = Math.abs(lat), lift = sl ? Math.max(...V.map(v => terrainY(v[0]))) : 0, y0 = sl ? -2.5 : 0;
    if (s < 10585 && overTrack(s, u, X0, X1, Z0, Z1)) return;
    if (sl) b.lift = () => lift;
    const q = sampleRoute(ps), tx = q.x - RO[0] - X, tz = q.z - RO[1] - Z, side = -tx * u[1] + tz * u[0] > 0 ? 1 : -1, mH = a.H || 0, ind = isPlant(s), name = E.N[i] && !SKIPN.test(E.N[i]) ? E.N[i] : null, far = al > 170;
    if (A < 45) extrude(b, 'corr', P, y0, clamp(2.6 + r() * 0.8, mH ? Math.min(mH, 9) : 0, mH || 9), pick(r, ['#d9d6cd', '#b9b0a0', '#a9b3b6', '#c7cfc9']), '#7f7d78');
    else if (!ind && !name && A < 260 && mH < 10.5) {
      if (fill > 0.84) { yard = Math.min(9, Math.min(...V.map(v => Math.abs(v[1]))) - 15.8); house(b, w >= d ? M : M.clone().multiply(new T.Matrix4().makeRotationY(Math.PI / 2)), Math.max(w, d) - 0.6, wallH(mH, 5.4 + r() * 0.5), Math.min(w, d) - 0.6, r, w >= d ? side : 1, far); yard = 9; }
      else { const rc = pick(r, ROOFC), hh = wallH(mH, 5.5); extrude(b, 'house', P, 0, hh, pick(r, ['#ffffff', '#efe2c8', '#dcd3c4', '#e4cdb8', '#c7d2d3']), null, 1 / 11); outer(P, (p, e, L, v) => b.quad('plain', RM, [onWall(p, v, -0.5, 0.5, hh - 0.1), onWall(p, v, L + 0.5, 0.5, hh - 0.1), onWall(p, v, L, -1.6, hh + 1.1), onWall(p, v, 0, -1.6, hh + 1.1)], rc)); cap(b, 'plain', P, hh + 0.75, rc); }
    } else if (!ind && (name || (s > 10585 && A > 260 && A < 7000 && al < 190 && r() < 0.6)) && !(fl > 3) && mH < 13) shop(b, grp, P, M, w, d, A, mH || (fl > 1 ? fl * 3.6 : 5 + Math.min(4, A / 900)), r, side, name, y0, lift);
    else {
      const big = ind && A > 520, h0 = fl ? fl * 3.7 : big ? 7 + r() * 5 + Math.min(4, A / 5000) : ind ? 4 + (r() * 3 | 0) * 3.25 : 6.5 + (r() * 3 | 0) * 3.25, h = mH ? Math.max(3, mH) : h0;
      if (big && !(fl > 3)) plant(b, grp, P, M, w, d, A, h, r, side, y0, al);
      else { const k = pick(r, ind ? ['office', 'ribbon', 'panel'] : ['apart', 'brick', 'office', 'ribbon', 'apart']); extrude(b, k, P, y0, h, pick(r, ['#ffffff', '#efe6d6', '#e3e6e8', '#d9c4ac']), '#a19f98'); outer(P, (p, e, L, v) => { panel(b, 'plain', p, v, L / 2, L + 0.1, h - 0.4, 0.95, 0.08, '#d5d3cb'); }); if (inPoly(P, X, Z)) { b.box('plain', M, 0, h + 1.2, 0, 3.6, 2.4, 3, '#cfccc4'); if (A > 200) b.cyl('plain', M, 3.4, h + 0.9, 0, 0.9, 0.9, 1.8, '#dfe3e4', 12); } }
      if (name) { let best = null; outer(P, (p, e, L, v) => { const n = [-v[1], v[0]], k = L * Math.max(0.02, (n[0] * tx + n[1] * tz) / (Math.hypot(tx, tz) || 1)); if (!best || k > best.k) best = { k, p, v, L }; }); const W = Math.min(best.L * 0.6, 2 + name.length * 1.7), hh = Math.min(2.4, W / name.length * 1.3), g = new T.Group(); g.userData.own = grp.userData.own; g.position.y = lift; grp.add(g); wallSign(g, name, W, hh, best.p, best.v, best.L / 2, h - hh * 0.5 - 1.2, '#f4f5f4', '#1d3c6e'); }
    }
    b.lift = null;
  }

  // 20m角の土地：林・公園・畑・果樹・工場敷地・駐車場・運動場・池
  function landCell(b, c, r, lf) {
    const { ch, x, z, s, al } = c, near = al < 105, X = x + 10, Z = z + 10, h = Math.abs(Math.sin((Math.floor(c.i / 3) * 12.98 + Math.floor(c.j / 2) * 78.2) * 3.1) * 43758) % 1, h2 = Math.abs(Math.sin(c.i * 91.7 + c.j * 37.3) * 9871) % 1, clear = s > 10585 ? 19 : 9;
    const Q = (m, y, hex, uv = 0.1) => { if (lf) { b.lift = lf; for (const p of [0, 10]) for (const q of [0, 10]) b.flat(m, RM, x + 5 + p, y, z + 5 + q, 10, 10, hex, uv); } else b.flat(m, RM, X, y, Z, 20, 20, hex, uv); };
    const M = new T.Matrix4().makeTranslation(X, 0, Z).premultiply(RM), up = () => { if (lf) { const v = lf(X + RO[0], Z + RO[1]); b.lift = () => v; } };
    const ok = (px, pz, m) => { if (al < clear + 16) { const q = projS(px, pz, s); if (Math.abs(q[1]) < clear) return false; } return !nearRoad(px, pz, m); };
    const T1 = (n, H0, H1, kinds) => { up(); for (let i = 0; i < n; i++) { const px = x + 1.5 + r() * 17, pz = z + 1.5 + r() * 17; if (ok(px, pz, 1.6)) tree(b, RM, px, pz, H0 + r() * H1, r, pick(r, kinds), al < 60 ? 0 : 1); } };
    if (ch === 'W') { Q('grass', -0.06, '#b9c490'); T1(near ? 7 : al < 220 ? 5 : 3, 9, 7, h < 0.35 ? ['cedar', 'cedar', 'broad'] : ['broad', 'broad', 'zelkova', 'conifer']); if (near) for (let i = 0; i < 6; i++) { const px = x + r() * 20, pz = z + r() * 20; if (ok(px, pz, 0.6)) tuft(b, RM, px, pz, 1.8, 0.8, '#a9bf83', r); } }
    else if (ch === 'G') { Q('grass', -0.06, '#d6f7a4'); if (h2 < 0.7) T1(near ? 3 : 2, 5, 6, ['broad', 'zelkova', 'cherry', 'ginkgo']); if (near && h2 < 0.35) { const px = x + 4 + h2 * 20, pz = z + 6; if (ok(px, pz, 2)) streetItem(b, M.clone().multiply(new T.Matrix4().makeTranslation(px - X, 0, pz - Z)), () => h2 / 0.7); } }
    else if (ch === 'F') { Q('field', -0.055, ['#a9b85a', '#c2b562', '#8fa550', '#b8a468', '#9bb457', '#a58f63'][h * 6 | 0]); up(); if (al > 17 && !nearRoad(X, Z, 9)) crop(b, M, h, al < 90, r); }
    else if (ch === 'O') { Q('grass', -0.06, '#e4ecae'); up(); if (al > 17) crop(b, M, 0.62, true, r); }
    else if (ch === 'U') { Q('water', -0.05, '#fff', 0.05); if (near) for (let i = 0; i < 4; i++) tuft(b, RM, x + r() * 20, z + (r() < 0.5 ? 0.5 : 19.5), 1.4, 1.1, '#c7cf8d', r); }
    else if (ch === 'P') Q(h2 < 2 && s > 8700 && s < 9400 ? 'grass' : 'lot', -0.055, s > 8700 && s < 9400 ? '#bff08e' : '#e2caa0', 0.1);
    else if (ch === 'K') {
      Q('asphalt', -0.052, '#dcdcda', 0.15); up(); if (al > clear + 14 && !nearRoad(X, Z, 8)) for (const k of [-1, 1]) for (let i = 0; i < 7; i++) { b.flat('paint', RM, x + 1 + i * 3, -0.02, Z + k * 5.5, 0.12, 4.8, WHITE); if (i < 6 && al < 260 && r() < 0.42) carInto(b, M.clone().multiply(new T.Matrix4().makeRotationY(r() < 0.8 ? Math.PI / 2 : -Math.PI / 2).setPosition(i * 3 - 7.5, -0.02, k * 5.5)), pick(r, CARCOL), pick(r, CARK), al < 45 ? 1 : 2); }
    } else if (ch === 'I' || ch === 'i') {
      Q('lot', -0.06, h < 0.5 ? '#cfccc4' : '#c4c3bd', 0.12); if (ch === 'i') return;
      const edge = [[1, 0], [-1, 0], [0, 1], [0, -1]].map(([p, q]) => cellAt(c.i + p, c.j + q)).some(o => !o || o.ch === 'r' || o.ch === 'g' || o.ch === 'F' || o.ch === '.');
      const belt = s > 12040 && al < 36 && h2 < 0.88; // 大通りに面した緑地帯
      if (belt || (edge && h2 < 0.75)) { Q('grass', -0.05, '#f1f8dc'); T1(belt ? 4 : al < 60 ? 3 : 2, 6, 6, ['broad', 'zelkova', 'conifer', 'ginkgo', 'broad']); if (belt) { up(); for (let i = 0; i < 7; i++) { const px = x + r() * 20, pz = z + r() * 20; if (ok(px, pz, 1)) tree(b, RM, px, pz, 1.1 + r() * 0.8, r, 'shrub'); } } }
      else if (al > clear + 16 && al < 230 && !nearRoad(X, Z, 8)) { up(); if (h2 < 0.10) for (let i = 0; i < 3; i++) for (let j = 0; j < (i % 2) + 1; j++) b.box('corrBox', M, -4, 1.3 + j * 2.6, i * 3.2 - 4, 6.06, 2.59, 2.44, ['#a3432f', '#2f6ea3', '#3f7a5a'][(i + j) % 3], { all: 1 }); else if (h2 < 0.17) truckInto(b, M, pick(r, ['#e9ebeb', '#2f6ea3', '#c0392b']), 6); else if (h2 < 0.22) for (let i = 0; i < 6; i++) b.box('plain', M, (i % 3) * 1.6 - 2, 0.5 + (i / 3 | 0) * 0.9, 0, 1.2, 0.85, 1.1, '#a98458', { all: 1 }); else if (h2 < 0.26) for (let i = 0; i < 3; i++) for (let j = 0; j < 2; j++) { const S = new T.Matrix4().makeRotationX(0.35).setPosition(j * 8 - 4, 1.3, i * 6 - 6).premultiply(M); b.box('gloss', S, 0, 0, 0, 7.4, 0.08, 3.6, '#16233d', { all: 1 }); for (let q = -3; q < 4; q++) b.box('metal', S, q * 1.05, 0.05, 0, 0.04, 0.02, 3.6, '#93a0b0', { all: 1 }); b.box('metal', M, j * 8 - 4, 0.6, i * 6 - 6, 7, 1.2, 0.1, '#9aa1a5', { all: 1 }); } }
    } else if (ch === 'H' || ch === 'h') { Q('lot', -0.06, '#d3cbb9', 0.12); if (ch === 'H' && h2 < 0.4) T1(1, 3, 3, ['cherry', 'broad', 'shrub']); }
    else if (ch === '.') { if (al < 60 && h2 < 0.55) { up(); for (let i = 0; i < 5; i++) { const px = x + r() * 20, pz = z + r() * 20; if (ok(px, pz, 0.6)) tuft(b, RM, px, pz, 1.3, 0.5 + r() * 0.5, i % 2 ? '#dfe09a' : '#c3d68e', r); } } if (h2 > 0.93 && al < 220) T1(2, 4, 5, ['broad', 'cherry', 'shrub']); }
    b.lift = null;
  }

  function townRoad(b, R, r, lf) {
    const { w, cls, P, i } = R, y = -0.03 + w * 0.003 + (i % 5) * 0.002, main = w > 7; b.lift = lf;
    strip(b, 'asphalt', P, 0, w, y, cls === 'k' ? '#d9c7a4' : w < 4 ? '#e2e0da' : '#f0f0ee');
    if (main) {
      const X = P.map((p, j) => { const A = P[Math.max(0, j - 1)], B = P[Math.min(P.length - 1, j + 1)], an = Math.atan2(B[1] - A[1], B[0] - A[0]), n = [-Math.sin(an), Math.cos(an)]; return [-1, 0, 1].map(k => crossRoad(p[0] + n[0] * k * w / 2, p[1] + n[1] * k * w / 2, 0.8, an)); });
      const runs = (k, f) => { let q = []; P.forEach((p, j) => { if (X[j][k + 1] || (k && X[j][1])) { if (q.length > 1) f(q); q = []; } else q.push(p); }); if (q.length > 1) f(q); };
      for (const k of [-1, 1]) runs(k, q => { strip(b, 'pave', q, k * (w / 2 + 1.35), 2.3, -0.038, '#e6dccf'); strip(b, 'paint', q, k * (w / 2 - 0.35), 0.13, y + 0.02, WHITE); });
      runs(0, q => { for (let j = 0; j + 1 < q.length; j += 2) strip(b, 'paint', [q[j], q[j + 1]], 0, 0.14, y + 0.02, WHITE); });
    }
    // 街路樹・街灯・電柱
    const step = main ? 5 : 8; for (let j = 3; j < P.length - 2; j += step) {
      const p = P[j], q = P[j + 1], L = Math.hypot(q[0] - p[0], q[1] - p[1]) || 1, u = [(q[0] - p[0]) / L, (q[1] - p[1]) / L], [s, l] = projS(p[0], p[1], R.s), al = Math.abs(l); if (al > 200) continue;
      for (const k of main ? [-1, 1] : cls === 'k' || cls === 'v' ? [] : [i % 2 ? 1 : -1]) {
        const o = w / 2 + (main ? 1.5 : 0.7), x = p[0] - u[1] * k * o, z = p[1] + u[0] * k * o, t = projS(x, z, s); if (Math.abs(t[1]) < (s > 10585 ? 17.5 : 8) || nearRoad(x, z, 1.2, i)) continue;
        if (lf) { const v = lf(x + RO[0], z + RO[1]); b.lift = () => v; }
        if (main && (j / step | 0) % 2 === 0) tree(b, RM, x, z, 6.5 + r() * 3, r, s < 10300 ? 'zelkova' : null, al < 60 ? 0 : 1);
        else if (main) { const M = new T.Matrix4().makeRotationY(-Math.atan2(u[1], u[0])).setPosition(x, 0, z).premultiply(RM); b.cyl('metal', M, 0, 4.4, 0, 0.07, 0.11, 8.8, '#a9afb3', 8); b.box('metal', M, 0, 8.75, -k * 1.2, 0.1, 0.09, 2.5, '#a9afb3', { all: 1 }); b.box('lamp', M, 0, 8.68, -k * 2.1, 0.24, 0.06, 0.8, '#fff', { all: 1 }); b.flat('pool', M, 0, 0.06, -k * 2.6, 18, 13, '#fff', 0, [[0, 0], [1, 0], [1, 1], [0, 1]]); }
        else { const M = new T.Matrix4().makeRotationY(-Math.atan2(u[1], u[0])).setPosition(x, 0, z).premultiply(RM); b.cyl('plain', M, 0, 5, 0, 0.13, 0.19, 10, '#a09c94', 8); b.box('metal', M, 0, 9.3, 0, 0.1, 0.1, 1.8, '#6d6f71', { all: 1 }); if (r() < 0.4) b.cyl('metal', M, 0.35, 7.6, 0, 0.26, 0.26, 0.8, '#a9adb0', 9); const n = Math.min(P.length - 1, j + step); if (n < P.length - 2) for (const f of [-0.7, 0, 0.7]) { const e = P[n], ex = e[0] - u[1] * k * o, ez = e[1] + u[0] * k * o, A = [x - u[1] * f, z + u[0] * f], B = [ex - u[1] * f, ez + u[0] * f]; for (const y of [0, 0.03]) b.quad('metal', RM, y ? [[A[0], 9.4, A[1]], [B[0], 9.4, B[1]], [B[0], 9.43, B[1]], [A[0], 9.43, A[1]]] : [[B[0], 9.4, B[1]], [A[0], 9.4, A[1]], [A[0], 9.43, A[1]], [B[0], 9.43, B[1]]], '#1c1c1c'); } }
        b.lift = lf;
      }
    }
    b.lift = null;
  }
  // 駅東口〜陽東：PLATEAU の建物を線路からの距離・向き・高さどおりに置く。
  // 通りに面した四角いビルは Blender の建物キットを実寸に合わせ、段のある建物は plateau.glb の形、残りは外形＋高さで立てる
  const PW = [], PR = [], PS = []; if (PLT) { const put = (A, i, v) => { (A[i] || (A[i] = [])).push(v); }; PLT.W.forEach(a => put(PW, a[0] / CH | 0, a)); PLT.R.forEach((a, i) => put(PR, a[1] / CH | 0, [a, i])); PLT.P.forEach(a => put(PS, a[0] / CH | 0, a));
    if (WD) { WD.W.forEach(a => put(PW, Math.floor(a[0] / CH), a)); WD.R.forEach((a, i) => { const o = [a[0], -a[1]]; for (let j = 2; j < a.length; j += 2) { const p = sampleRoute(-a[j], a[j + 1] / 10); o.push((p.x - RO[0]) * 10, (p.z - RO[1]) * 10); } put(PR, Math.floor(-a[1] / CH), [o, i]); }); } }
  const PKIND = { house: 'house', apart: 'apart', office: 'office', store: 'panel', hotel: 'hotel', factory: 'factory', public: 'ribbon', shed: 'plain', mixed: 'brick' };
  // 街なかの大きな建物：外形のとおりに、窓に奥行きのある外壁の部品（west_center.glb）を1スパン・1階ずつ並べる
  const KIT = !!(GLB.west_center && KIND.TK_Glass), KTINT = { glass: ['#ffffff', '#e8ecec'], office: ['#ffffff', '#ece6da', '#d7dbdb', '#cdbfa9'], hotel: ['#f1e7d6', '#ffffff', '#c9a88c', '#d8d4cc'], apart: ['#ffffff', '#ead9c2', '#c7a78c', '#dfe2e2'], mall: ['#ffffff'] };
  function kitTower(b, P, h, st, r, shopf) {
    P = orient(P); const hex = pick(r, KTINT[st]), nf = Math.max(1, Math.round((h - 4.8) / 3.6)), fh = (h - 4.8) / nf, mat = (x, y, z) => new T.Matrix4().makeTranslation(x, y, z), scl = (x, y, z) => new T.Matrix4().makeScale(x, y, z); let mx = 0; outer(P, (a, q, L) => { mx = Math.max(mx, L); });
    outer(P, (a, q, L, u) => {
      const n = Math.max(1, Math.round(L / 6)), w = L / n, ry = -Math.atan2(u[1], u[0]), main = L > mx * 0.6; b.inst('TK_Pier', RM.clone().multiply(mat(a[0], 0, a[1])).multiply(new T.Matrix4().makeRotationY(ry)).multiply(scl(0.62, h, 0.62)), hex);
      if (L < 2.4) { b.quad('plain', RM, [[a[0], 0, a[1]], [q[0], 0, q[1]], [q[0], h, q[1]], [a[0], h, a[1]]], hex); return; }
      for (let i = 0; i < n; i++) {
        const c = onWall(a, u, (i + 0.5) * w, 0, 0), M = RM.clone().multiply(mat(c[0], 0, c[2])).multiply(new T.Matrix4().makeRotationY(ry)).multiply(scl(w / 6, 1, 1)), shop = shopf && r() < (main ? 0.78 : 0.4);
        b.inst(shop ? 'TB_Shop' : 'TB_Lobby', M, hex); if (shop && r() < 0.5) b.box('sign', M, 0, 4.12, 0.19, 2.7, 0.8, 0.1, '#fff', { cell: cellH(r() * 16 | 0), all: 1 });
        for (let f = 0; f < nf; f++) { const k = st === 'glass' ? 'TK_Glass' : st === 'mall' ? (f < 6 ? ((i >> 1) % 3 === 1 ? 'TK_Glass' : 'TK_Office') : f % 3 ? 'TK_Glass' : 'TK_Office') : st === 'office' ? 'TK_Office' : st === 'hotel' ? 'TK_Hotel' : main ? 'TK_Flat' : 'TK_Hotel'; b.inst(k, M.clone().multiply(mat(0, 4.8 + f * fh, 0)).multiply(scl(1, fh / 3.6, 1)), hex); }
        b.inst('TK_Cap', M.clone().multiply(mat(0, h, 0)), hex);
      }
      if (shopf && main && h > 12) { const c = onWall(a, u, 0.8, 0.85, 8.8); b.box('vsign', RM.clone().multiply(mat(c[0], 0, c[2])).multiply(new T.Matrix4().makeRotationY(ry)), 0, 8.8, 0, 0.28, 6.4, 1.0, '#fff', { cell: cellV(r() * 16 | 0), all: 1 }); }
    });
    cap(b, 'plain', P, h + 0.02, '#8d8e89'); { const X = P.map(p => p[0]), Z = P.map(p => p[1]), x0 = Math.min(...X), x1 = Math.max(...X), z0 = Math.min(...Z), z1 = Math.max(...Z), cx = (x0 + x1) / 2, cz = (z0 + z1) / 2, A = Math.abs(areaOf(P)), D = P.map((p, i) => { const q = P[(i + 1) % P.length]; return [q[0] - p[0], q[1] - p[1]]; }).sort((p, q) => Math.hypot(...q) - Math.hypot(...p))[0], ry = -Math.atan2(D[1], D[0]), dl = Math.hypot(...D); if (A > 150 && inPoly(P, cx, cz)) { const s = clamp(Math.min(Math.sqrt(A) / 17, A / dl / 9), 0.55, 1.25), M = RM.clone().multiply(mat(cx, h, cz)).multiply(new T.Matrix4().makeRotationY(ry)); b.inst('TK_Roof', M.clone().multiply(scl(s, 1, s)), hex); if (A > 1500) for (const e of [-22, 22]) if (inPoly(P, cx + D[0] / dl * e, cz + D[1] / dl * e)) b.inst('TK_Roof', M.clone().multiply(mat(e, 0, 0)).multiply(scl(s, 1, s)), hex); } }
  }
  function plateauTown(b, grp, ci) {
    const r = rng(ci + 5201), wst = ci < 0, Lb = [b, b.hb, b.lb].filter(Boolean), lift = f => Lb.forEach(q => { q.lift = f; }); if (wst) lift(WESTG.lift(ci));
    (wst ? (PR[ci] || []).flatMap(WESTG.cut) : ci === 0 && WD ? (PR[0] || []).flatMap(WESTG.cutE) : PR[ci] || []).forEach(([a, i]) => { const w = a[0] / 10, P = wst ? fine(unpack(a, 2), 9) : unpack(a, 2).map(p => [p[0] - RO[0], p[1] - RO[1]]), y = -0.03 + w * 0.001 + (i % 5) * 0.002; strip(b, 'asphalt', P, 0, w, y, w < 4 ? '#e9e4d8' : '#e8e8e6'); if (w > 5) { const Q = fine(P, 6); for (const k of [-1, 1]) strip(b, 'paint', Q, k * (w / 2 - 0.35), 0.12, y + 0.018, WHITE); if (w >= 8) for (let j = 0; j + 1 < Q.length; j += 2) strip(b, 'paint', [Q[j], Q[j + 1]], 0, 0.13, y + 0.018, WHITE); } });
    for (const n in GLB.plateau) if (n.startsWith('C' + ci + '_')) GLB.plateau[n].prims.forEach(p => b.mesh(p.m.slice(4), ci === 0 && WD ? WESTG.trim(p.g) : p.g));
    const EXT = ci === -3 ? new Set(WESTG.extra()) : null; [...PW[ci] || [], ...EXT || []].forEach(a => {
      const ext = EXT && EXT.has(a); if (ci === 0 && WD && (WESTG.hit(a) || WESTG.mine(a))) return; if (ext) lift(null); else if (wst) { if (WESTG.gone(a)) return; lift(WESTG.flat(a)); }
      if (yoto(ci) && yotoHit(unpack(a, 4).map(q => [a[0] + q[0], q[1]]))) return;
      const p = sampleRoute(a[0]), c = Math.cos(p.heading), s = Math.sin(p.heading), L = unpack(a, 4), use = PLT.K[a[2]], h = a[1] / 10, solid = a[3] && GLB.plateau && !ext;
      const P = orient(L.map(([u, v]) => [p.x + c * u + s * v - RO[0], p.z - s * u + c * v - RO[1]])), A = -areaOf(P); if (P.length < 3) return;
      // 通りに向いた辺を正面にする。駅西側など線路から離れた建物はいちばん長い辺
      const al = L.map(q => Math.abs(q[1])), edge = Math.min(...al), near = edge < 24 && (a[0] > 110 || a[0] < -845); let u = null, best = 0; outer(P, (q, e, l, v) => { const f = near ? Math.abs(v[0] * c - v[1] * s) : 1, k = l * f * f; if (k > best) { best = k; u = v; } }); if (!u) return;
      const J = P.map(q => [q[0] * u[0] + q[1] * u[1], -q[0] * u[1] + q[1] * u[0]]), x0 = Math.min(...J.map(q => q[0])), x1 = Math.max(...J.map(q => q[0])), z0 = Math.min(...J.map(q => q[1])), z1 = Math.max(...J.map(q => q[1])), w = x1 - x0, d = z1 - z0, cx = (x0 + x1) / 2, cz = (z0 + z1) / 2, X = cx * u[0] - cz * u[1], Z = cx * u[1] + cz * u[0], fill = A / (w * d);
      const M = new T.Matrix4().makeRotationY(-Math.atan2(u[1], u[0])).setPosition(X, 0, Z).premultiply(RM), tx = p.x - RO[0] - X, tz = p.z - RO[1] - Z, side = -tx * u[1] + tz * u[0] > 0 ? 1 : -1, zf = side * d / 2, far = edge > 95, trade = use === 'store' || use === 'mixed' || use === 'hotel';
      const at = (x, z) => M.clone().multiply(new T.Matrix4().makeTranslation(x, 0, z)), face = () => { // 1階の店先と庇
        const W = Math.min(w * 0.8, 24), k = r() * 16 | 0; if (W < 4) return; b.box('plain', M, 0, 1.6, zf, W + 0.4, 3.2, 0.24, '#7b756b', { all: 1 }); storefront(b, M, W, 0.1, 2.95, zf + side * 0.14, side, r, trade ? SIGNCAT[k] : 7, 0); b.box('plain', M, 0, 3.3, zf + side * 0.45, W + 0.8, 0.2, 1.1, '#d9d6cd', { all: 1 }); if (trade) b.box('sign', M, 0, 3.85, zf + side * 0.18, Math.min(3, W * 0.5), 0.95, 0.14, '#fff', { cell: cellH(k), all: 1 }); };
      if (solid) { if (near && h > 5 && use !== 'house' && fill > 0.6) face(); b.flat('under', M, 0, 0.03, 0, w + 2.4, d + 2.4, '#fff', 0, [[0, 0], [1, 0], [1, 1], [0, 1]]); return; }
      if (use === 'shed' || A < 42) { extrude(b, r() < 0.5 ? 'corr' : 'plain', P, 0, Math.min(h, 6), pick(r, ['#d9d6cd', '#b9b0a0', '#a9b3b6', '#c7cfc9']), '#7f7d78'); return; }
      if (use === 'house' || (use === 'mixed' && !near && h < 10)) {
        if (fill > 0.8) { const t = w >= d || near; yard = near ? clamp(edge - 15.8, 0.4, 9) : 2.4; house(b, t ? M : M.clone().multiply(new T.Matrix4().makeRotationY(Math.PI / 2)), (t ? w : d) - 0.5, wallH(h, 5.5), (t ? d : w) - 0.5, r, t ? side : 1, far); yard = 9; }
        else { const hh = wallH(h, 5.5), rc = pick(r, ROOFC); extrude(b, 'house', P, 0, hh, pick(r, ['#ffffff', '#efe2c8', '#dcd3c4', '#e4cdb8', '#c7d2d3']), null, 1 / 11); outer(P, (q, e, l, v) => { if (l > 1) b.quad('plain', RM, [onWall(q, v, -0.5, 0.5, hh - 0.1), onWall(q, v, l + 0.5, 0.5, hh - 0.1), onWall(q, v, l, -1.6, hh + 1.1), onWall(q, v, 0, -1.6, hh + 1.1)], rc); }); cap(b, 'plain', P, hh + 0.75, rc); }
        return;
      }
      if (KIT && wst && b.hb && (use !== 'factory' || a[0] > -845) && A > 50 && h > 8 && a[0] > -3700 && (ext ? WESTG.near(X + RO[0], Z + RO[1], -420, 420)[1] < 260 : a[0] > -845 ? edge < 190 : near ? w > 44 || fill <= 0.86 || (h > 13 && d > 19) : h > 16 && edge < 85)) { // 西口〜大通りの大きな建物
        const mall = h > 50 && Math.hypot(X + RO[0] + 236, Z + RO[1] + 103) < 40, st = mall ? 'mall' : use === 'hotel' ? 'hotel' : use === 'apart' || (use === 'mixed' && r() < 0.6) ? 'apart' : r() < (h > 24 ? 0.62 : 0.4) ? 'glass' : 'office'; kitTower(b.hb, P, h, st, r, ext ? WESTG.near(X + RO[0], Z + RO[1], -420, 420)[1] < 75 : edge < 48);
        const kk = PKIND[use]; extrude(b.lb, kk === 'panel' || kk === 'plain' || kk === 'house' ? 'office' : kk, P, 0, h, pick(r, ['#ffffff', '#efe3d2', '#dfe3e4']), '#a19f98', 1 / 13); b.flat('under', M, 0, 0.03, 0, w + 2.4, d + 2.4, '#fff', 0, [[0, 0], [1, 0], [1, 1], [0, 1]]);
        if (mall) outer(P, (q, e, l, v) => { if (l > 50) wallSign(grp, 'トナリエ宇都宮', 21, 3.0, q, v, l / 2, 27, '#f4f3ee', '#1f2a36'); }); return;
      }
      if (near && fill > 0.86 && w > 6.5 && use !== 'factory' && h > 5.5) {
        const kind = h < 8.5 ? 'plain' : use === 'store' ? (r() < 0.5 ? 'glass' : 'office') : use === 'mixed' ? 'apart' : use === 'public' ? 'office' : use, n = Math.max(1, Math.round(w / 19)), D = d > 21 ? 15 : d, sh = trade || r() < 0.55;
        if (w > 44) { building(b, M, w - 0.3, h, d, kind, r, side, sh); return; }
        for (let i = 0; i < n; i++) front(b, at((i - (n - 1) / 2) * w / n, zf - side * D / 2), w / n - 0.25, h, D, kind, r, side, sh);
        if (d > D) b.box(kind === 'glass' ? 'panel' : kind, at(0, -side * D / 2), 0, h / 2, 0, w - 0.4, h, d - D, pick(r, ['#ffffff', '#efe3d2', '#dfe3e4', '#d9c4ac']), { uvs: 1 / 13, top: '#9b9a95' });
        return;
      }
      if (use === 'store' && h < 10 && A > 180) { shop(b, grp, P, M, w, d, A, h, r, side, null, 0, 0); return; }
      const kind = use === 'factory' ? (A > 500 ? 'factory' : 'corr') : r() < 0.35 && use === 'apart' ? 'brick' : r() < 0.4 && use === 'office' ? 'ribbon' : use === 'store' && h > 9 ? (r() < 0.5 ? 'office' : 'ribbon') : PKIND[use], hex = pick(r, ['#ffffff', '#efe3d2', '#dfe3e4', '#d9c4ac', '#e6dccb']);
      if (fill > 0.9 && !far && w > 7 && d > 7 && kind !== 'factory' && kind !== 'corr' && h > 8) { const t = w >= d; building(b, t ? M : M.clone().multiply(new T.Matrix4().makeRotationY(Math.PI / 2)), t ? w : d, h, t ? d : w, PKIND[use] === 'panel' ? 'office' : kind === 'ribbon' || kind === 'brick' ? kind : PKIND[use], r, t ? side : 1, false); return; }
      extrude(b, kind, P, 0, h, hex, '#a19f98', kind === 'factory' ? 1 / 16 : 1 / 13); outer(P, (q, e, l, v) => { if (l > 1.5) panel(b, 'plain', q, v, l / 2, l + 0.1, h - 0.4, 0.95, 0.08, '#d5d3cb'); });
      if (inPoly(P, X, Z)) { if (h > 9 && A > 90) b.box('plain', M, 0, h + 1.2, 0, 3.4, 2.4, 3, '#cfccc4'); if (A > 160) for (let i = -1; i < 2; i++) b.box('metal', M, i * 1.7, h + 0.5, d * 0.22, 1.1, 1, 0.9, '#b7babb'); }
      if (near && h > 5) face();
    }); if (wst) lift(null);
    // あき地：月極駐車場と庭木
    (PS[ci] || []).forEach(([s, l, big]) => { const M = frame(s, l / 10, 0, true), q = r(); if (big) { b.flat('asphalt', M, 0, -0.012, 0, 16, 13, '#dcdcda'); for (let i = -2; i < 3; i++) { b.flat('paint', M, i * 2.7 + 1.35, 0.006, 2, 0.1, 5, WHITE); if (r() < 0.5) carStatic(b, M.clone().multiply(new T.Matrix4().makeRotationY(Math.PI / 2).setPosition(i * 2.7, 0, 2)), pick(r, CARC)); } } else if (q < 0.62) { b.flat('grass', M, 0, -0.02, 0, 5, 5, '#d9ecb0', 0.1); if (q < 0.42) tree(b, M, 0, 0, 3.4 + r() * 3.4, r, null, 1); } });
  }
  const SLOPES = [[HILL[0], HILL[3]], [DALE[0], DALE[3]]];
  function town(b, grp, r, ci) {
    const D = byChunk.get(ci); if (!D) return; const mid = ci * CH + CH / 2, sl = SLOPES.some(([p, q]) => mid > p - 320 && mid < q + 320), lf = sl ? (x, z) => terrainY(projS(x - RO[0], z - RO[1], mid)[0]) : null;
    b.woods = true; D.cells.forEach(c => landCell(LM3 && siteCell(c.x + 10, c.z + 10) ? VOID : b, c, r, lf)); b.woods = false; D.roads.forEach(R => townRoad(b, R, r, lf)); D.b.forEach(([a, i]) => { const h = siteOf(a, 2); townBuilding(h ? VOID : b, h ? VOIDG : grp, a, i, r, sl); }); { const q = rng(ci + 7401); (PX[ci] || []).forEach(a => { if (a[0] >= EREAL0 && !siteOf(a, 2)) townBuilding(b, grp, a, -1, q, sl); }); } VOID.g = {}; VOID.I = null; VOIDG.clear(); VOIDG.userData.own.length = 0;
    ARENA.forEach(a => { if (Math.floor(a[4] / CH) === ci) arena(b, grp, a); });
    // 線路を平面で横切る道路
    const hit = []; XE.forEach(([s, w, sk]) => { if (Math.floor(s / CH) !== ci || isStreet(s) || s > TRACK_END || deckY(s) > 0.4 || hit.some(h => Math.abs(h - s) < 5)) return; hit.push(s);
      const M = frame(s, 0, 0, true), W = w / 2 + 0.5, sh = clamp(sk, -0.8, 0.8), Q = (z0, z1, y0, y1) => b.quad('asphalt', M, [[-W + sh * z1, y1, z1], [W + sh * z1, y1, z1], [W + sh * z0, y0, z0], [-W + sh * z0, y0, z0]], '#fff', undefined, true); Q(-4, 4, 0.19, 0.19); Q(4, 7, 0.19, 0.0); Q(-7, -4, 0, 0.19);
      for (const k of [-1, 1]) { b.flat('paint', M, -k * W / 2 + sh * k * 5, 0.2, k * 5, W - 0.6, 0.4, WHITE); if (!signals.some(g => Math.abs(g.s - s) < 16)) { b.cyl('metal', M, k * (W + 0.8), 1.5, k * 4.9, 0.05, 0.05, 3, '#c9cccd', 6); b.box('plain', M, k * (W + 0.8), 2.7, k * 4.9, 0.75, 0.75, 0.05, '#f2c21a', { all: 1 }); } } });
    if (Math.floor(TRACK_END / CH) === ci) { // 線路の終わり：車止めと、その先の中央分離帯
      const M = frame(TRACK_END, 0, 0, true); for (const l of [LANE_LRT_MAIN, LANE_LRT_OPP]) { b.box('plain', M, 0.6, 0.55, l, 0.5, 1.1, 2.2, '#c94a2f'); b.box('plain', M, 0.33, 0.75, l, 0.05, 0.25, 2.2, '#f4f4f4'); }
      const g = new T.Group(); g.userData.own = grp.userData.own; g.applyMatrix4(M); grp.add(g); bigSign(g, '線路はここまで', 2.6, 0.6, 1.6, 1.7, 0, -Math.PI / 2, '#f7c600', '#17181b');
    }
  }

  // --- 清原中央通りなど、線路のわきの道路を流れる車 ---
  const flow2 = { group: new T.Group(), cars: [] };
  {
    scene.add(flow2.group); const L3 = E.FL.map(a => fine(unpack(a), 8)), lanes = [];
    const mk = (Q, off) => { let d = 0; const D = Q.map((p, i) => i ? d += Math.hypot(p[0] - Q[i - 1][0], p[1] - Q[i - 1][1]) : 0), st = []; signals.forEach(g => { if (!g.side) return; let m = 40, at = 0; Q.forEach((p, i) => { const q = sampleRoute(g.s), h = Math.hypot(p[0] + RO[0] - q.x, p[1] + RO[1] - q.z); if (h < m) { m = h; at = D[i]; } }); if (m < 40) st.push([at - 13, g]); }); lanes.push({ P: Q, D, L: d, off, st }); };
    mk(L3[0], -1.9); mk(L3[0].slice().reverse(), -1.9); for (const o of [-1.9, 1.9]) { mk(L3[1].slice().reverse(), o); mk(L3[2], o); }
    lanes.forEach((l, li) => { const n = l.L > 1000 ? 6 : 5; for (let i = 0; i < n; i++) { let g = new T.Group(); const b = new Batch(), k = (i * 5 + li * 3) % 11, fl = !!FLEET; if (fl) g = FLEET.add(k === 9 ? 'Bus' : k === 4 || k === 7 ? 'Truck' : 'Car_' + CARK[k % 7], k === 9 ? '#1f7a4a' : k === 4 ? '#e4e7e8' : k === 7 ? '#2f6ea3' : CARCOL[(i * 3 + li) % 12], flow2.group); else if (k === 4) truckInto(b, ID, '#e9ebeb', 6); else if (k === 7) truckInto(b, ID, '#2f6ea3', 3.6); else if (k === 9) busInto(b, ID, 1); else carInto(b, ID, CARCOL[(i * 3 + li) % 12], CARK[k % 7], 1); if (!fl) { b.build(g); flow2.group.add(g); } g.rotation.order = 'YZX'; flow2.cars.push({ g, l, d: (i + 0.17 * li) * l.L / n % l.L, v: 11, max: 11 + (k % 4), h: k === 4 || k === 9 ? 5.6 : k === 7 ? 3.6 : 2.4 }); } });
  }
  function updateFlow2(dt, s) {
    flow2.group.visible = s > 6500 && s < 10700; if (!flow2.group.visible) return;
    flow2.cars.forEach(c => {
      const l = c.l; let lim = 99; l.st.forEach(([at, g]) => { if (g.isRed || g.isYellow) { const d = at - c.h - c.d; if (d > -1.5 && d < 60) lim = Math.min(lim, d); } });
      flow2.cars.forEach(o => { if (o === c || o.l !== l) return; const d = o.d - c.d - o.h - c.h - 1.8; if (d > -6 && o.d > c.d && d < 45) lim = Math.min(lim, d); });
      const want = lim < 60 ? Math.min(c.max, Math.sqrt(Math.max(0, lim) * 5)) : c.max; c.v += clamp(want - c.v, -7 * dt, 2 * dt); if (lim <= 0.2) c.v = 0;
      c.d += c.v * dt; if (c.d > l.L && !flow2.cars.some(o => o !== c && o.l === l && o.d < 14)) c.d = 0;
      const [x, z, ux, uz] = flowAt(l, c.d); c.g.position.set(RO[0] + x - uz * l.off, 0.01, RO[1] + z + ux * l.off); c.g.rotation.y = -Math.atan2(uz, ux);
    });
  }

  // --- 峰町交差点：国道4号を流れる車と信号 ---
  const mine = { group: new T.Group(), cars: [], a: {}, b: {} };
  {
    const G = mine.group; G.applyMatrix4(frame(OVER.c, 0, 0, true)); worldGroup.add(G);
    for (const o of [mine.a, mine.b]) for (const c of 'gyr') o[c] = lampMat();
    const sb = new Batch();
    for (let i = 0; i < 4; i++) { // a=国道4号, b=鬼怒通りの側道
      const M = new T.Matrix4().makeRotationY(i * Math.PI / 2).multiply(new T.Matrix4().makeTranslation(i % 2 ? 14.5 : 13.6, 0, i % 2 ? -13.2 : -14.2)), o = i % 2 ? mine.a : mine.b;
      sb.cyl('metal', M, 0, 3, 0, 0.09, 0.13, 6, POLE, 9); sb.box('metal', M, 0, 5.6, 1.5, 0.1, 0.1, 3, POLE, { all: 1 }); sb.box('metal', M, 0, 5.2, 2.6, 0.24, 0.48, 1.5, '#d8dadb', { all: 1 });
      [...'gyr'].forEach((c, j) => { const q = new T.Mesh(lensG, o[c]); q.position.set(-0.14, 5.2, 2.13 + j * 0.47); q.applyMatrix4(M); G.add(q); });
    }
    sb.build(G);
    for (let i = 0; i < 14; i++) {
      let g = new T.Group(); const b = new Batch(), d = i % 2 ? 1 : -1, fl = !!FLEET; if (fl) g = i % 6 === 4 ? FLEET.add('Truck', '#2f6ea3', G) : FLEET.add('Car_' + CARK[carNo++ % 7], CARCOL[(i * 5) % 12], G); else if (i % 6 === 4) truckInto(b, ID, '#e9ebeb', 3.6); else carStatic(b, ID, CARCOL[(i * 5) % 12]);
      if (!fl) { b.build(g); G.add(g); } g.rotation.y = -d * Math.PI / 2; mine.cars.push({ g, d, x: d * (3.4 + ((i >> 1) % 2) * 5.1), z: -240 + i * 34, v: 12 });
    }
  }
  // 国道が青の時間と側道が青の時間（全赤をはさんで交代）
  const minePhase = t => { const q = t % 46; return { a: q < 22 ? 'g' : q < 25 ? 'y' : 'r', b: q >= 27 && q < 41 ? 'g' : q >= 41 && q < 44 ? 'y' : 'r' }; };
  function updateMine(t, dt, s) {
    mine.group.visible = Math.abs(s - OVER.c) < 700; if (!mine.group.visible) return;
    const P = minePhase(t); for (const k of 'ab') for (const c of 'gyr') mine[k][c].color.copy(P[k] === c ? lampOn[c] : lampOff[c]);
    mine.cars.forEach(c => {
      let lim = 99; const p = c.z * c.d;
      if (P.a !== 'g') { const d = -21 - p; if (d > -1.5 && d < 60) lim = d; }
      mine.cars.forEach(o => { if (o === c || o.x !== c.x) return; const d = o.z * c.d - p - 6.4; if (d > -5 && d < 50) lim = Math.min(lim, d); });
      const want = lim < 60 ? Math.min(13, Math.sqrt(Math.max(0, lim) * 5)) : 13; c.v += clamp(want - c.v, -6 * dt, 2 * dt); if (lim <= 0.2) c.v = 0;
      c.z += c.d * c.v * dt; if (c.z * c.d > 262 && !mine.cars.some(o => o !== c && o.x === c.x && o.z * c.d < -250)) c.z = -c.d * 262;
      c.g.position.set(c.x, 0.02, c.z);
    });
  }

  // =========================================================================
  // 7. 空・光・ミニマップ
  // =========================================================================
  await BOOT.step(0.69, '空と光を準備中');
  const pmrem = new T.PMREMGenerator(renderer);
  const envMaps = {}, skies = {};
  // 霞：近くは澄み、中景は青みを帯びて薄れ、遠景で空の地平の色に溶ける（空気遠近）
  T.ShaderChunk.fog_fragment = `#ifdef USE_FOG
	float fogT = clamp((fogDepth - fogNear * 0.5) / (fogFar - fogNear * 0.5), 0.0, 1.0), fogFactor = (1.0 - exp(-fogT * (0.25 + 2.7 * fogT))) / 0.948;
	gl_FragColor.rgb = mix(gl_FragColor.rgb, fogColor * mix(vec3(0.80, 0.91, 1.10), vec3(1.0), smoothstep(0.25, 0.92, fogFactor)), min(fogFactor, 1.0));
#endif`;
  const skyDomeMat = new T.MeshBasicMaterial({ side: T.BackSide, fog: false, depthWrite: false, toneMapped: false });
  const skyDome = addMesh(new T.SphereGeometry(1500, 48, 24), skyDomeMat, 0, 0, 0, scene, false); skyDome.renderOrder = -1; skyDome.receiveShadow = false;
  const hemiLight = new T.HemisphereLight(0xffffff, 0x888888, 1); scene.add(hemiLight);
  const keyLight = new T.DirectionalLight(0xffffff, 3); keyLight.castShadow = true;
  keyLight.shadow.mapSize.set(2048, 2048); keyLight.shadow.bias = -0.0004; keyLight.shadow.normalBias = 0.06;
  Object.assign(keyLight.shadow.camera, { left: -62, right: 62, top: 62, bottom: -62, near: 10, far: 330 });
  scene.add(keyLight, keyLight.target);
  const ENV = {
    day:    { sky: [['0', '#2a6cb8'], ['.25', '#5b9ad6'], ['.42', '#a5cbe8'], ['.5', '#d9e6ec'], ['1', '#a9b39f']], fog: '#c4d8e6', near: 200, far: 1150, sun: [0.52, 0.72, 0.46], key: '#fff1d6', ki: 4.9, hs: '#bfd8f8', hg: '#948e84', hi: 1.45, expo: 0.93, win: 0, lamp: 0.05, pool: 0, sign: 0.05, st: 0.25, wet: 0, bth: 2.8, bloom: 0.07, sat: 0.97, con: 0.17, tint: [1.0, 1.0, 1.0] },
    rain:   { sky: [['0', '#1f3560'], ['.2', '#3d5d94'], ['.34', '#7590ba'], ['.43', '#b4b3c6'], ['.475', '#e6c0ac'], ['.5', '#f8dcc0'], ['1', '#454b58']], fog: '#8f99b3', near: 60, far: 760, sun: [-0.84, 0.30, 0.40], key: '#ffdcc2', ki: 1.75, hs: '#a6b6da', hg: '#5b5d68', hi: 1.62, expo: 1.05, win: 0.72, lamp: 5.5, pool: 0.30, sign: 0.9, st: 0.6, wet: 1, bth: 2.1, bloom: 0.28, sat: 1.02, con: 0.13, tint: [1.0, 0.995, 1.015] },
    sunset: { sky: [['0', '#2c4676'], ['.22', '#6a7eac'], ['.34', '#94a0bd'], ['.42', '#c9aeb0'], ['.46', '#e6bd9e'], ['.485', '#f3cd9c'], ['.5', '#fbe0b4'], ['1', '#5d5650']], fog: '#c2a096', near: 120, far: 900, sun: [-0.86, 0.36, 0.36], key: '#ffb983', ki: 4.0, hs: '#a9b4dc', hg: '#6c625c', hi: 1.15, expo: 0.98, win: 0.55, lamp: 1.6, pool: 0.16, sign: 0.45, st: 0.5, wet: 0, bth: 2.2, bloom: 0.20, sat: 0.97, con: 0.12, tint: [1.0, 1.0, 1.0] },
    night:  { sky: [['0', '#050914'], ['.32', '#0c1730'], ['.46', '#1d2b48'], ['.5', '#33405c'], ['1', '#0c1018']], fog: '#1a2338', near: 70, far: 750, sun: [0.4, 0.75, 0.5], key: '#9ab4ff', ki: 1.5, hs: '#8296c4', hg: '#6d6358', hi: 1.7, expo: 1.2, win: 1.05, lamp: 4.2, pool: 0.85, sign: 0.9, st: 0.9, wet: 0, bth: 1.5, bloom: 0.38, sat: 0.78, con: 0.10, tint: [1.02, 1.0, 0.99] }
  };
  // 空は補正なし、地面は ACES を通して描くので、霞の色は「補正後に空の地平と同じ色になる値」を逆算する
  const fogFor = E => {
    const fit = v => (v * (v + 0.0245786) - 0.000090537) / (v * (0.983729 * v + 0.4329510) + 0.238081), k = E.expo / 0.6;
    const f = c => { const r = c[0] * k, g = c[1] * k, b = c[2] * k, R = fit(0.59719 * r + 0.35458 * g + 0.04823 * b), G = fit(0.07600 * r + 0.90834 * g + 0.01566 * b), B = fit(0.02840 * r + 0.13383 * g + 0.83777 * b); return [1.60475 * R - 0.53108 * G - 0.07367 * B, -0.10208 * R + 1.10813 * G - 0.00605 * B, -0.00327 * R - 0.07276 * G + 1.07602 * B]; };
    const w = col(E.fog), T0 = [w.r, w.g, w.b], c = T0.slice(); for (let i = 0; i < 60; i++) { const q = f(c); for (let j = 0; j < 3; j++) c[j] = clamp(c[j] * Math.pow(T0[j] / Math.max(q[j], 1e-4), 0.7), 1e-4, 6); } return new T.Color(c[0], c[1], c[2]);
  };
  function buildSky(mode) {
    const E = ENV[mode], WD = 2048, H = 1024, [c, x] = makeCanvas(WD, H), r = rng(mode.length * 9);
    const g = x.createLinearGradient(0, 0, 0, H); E.sky.forEach(([o, k]) => g.addColorStop(+o, k)); x.fillStyle = g; x.fillRect(0, 0, WD, H);
    const [sx, sy, sz] = new T.Vector3(...E.sun).normalize().toArray(), U = ((Math.atan2(sz, -sx) / (2 * Math.PI)) + 1) % 1 * WD, Vv = Math.acos(sy) / Math.PI * H;
    const glow = (rad, stops) => { for (const o of [-WD, 0, WD]) { const q = x.createRadialGradient(U + o, Vv, 0, U + o, Vv, rad); stops.forEach(([p, k]) => q.addColorStop(p, k)); x.fillStyle = q; x.fillRect(U + o - rad, Vv - rad, rad * 2, rad * 2); } };
    if (mode === 'night') {
      for (let i = 0; i < 700; i++) { x.fillStyle = `rgba(255,255,255,${0.15 + r() * 0.7})`; const q = 0.6 + r() * 1.3; x.fillRect(r() * WD, r() * H * 0.44, q, q); }
      glow(110, [[0, 'rgba(200,215,255,.5)'], [1, 'rgba(120,150,255,0)']]); x.fillStyle = '#f5f3e4'; x.beginPath(); x.arc(U, Vv, 11, 0, 7); x.fill();
    } else {
      glow(mode === 'day' ? 300 : 520, mode === 'day' ? [[0, 'rgba(255,255,255,1)'], [0.05, 'rgba(255,252,238,.95)'], [0.16, 'rgba(255,250,230,.4)'], [1, 'rgba(255,255,255,0)']] : [[0, 'rgba(255,246,214,1)'], [0.05, 'rgba(255,226,160,.95)'], [0.3, 'rgba(255,186,128,.26)'], [1, 'rgba(255,140,80,0)']]);
    }
    // 積雲：小さな塊を重ねて上面を明るく、底を暗く
    const lit = { day: ['255,255,255', '178,194,210'], sunset: ['255,214,186', '132,112,140'], night: ['58,72,104', '24,32,52'], rain: ['255,214,196', '98,110,146'] }[mode];
    { // 雲：上空の平面に置いた雲を見上げる投影。地平に近いほど詰まって見え、太陽側が明るい
      const w = 1024, h = 168, y0 = 0.155, y1 = 0.494, [cc, cx] = makeCanvas(w, h), im = cx.createImageData(w, h), D = im.data, tb = new Float32Array(65536); for (let i = 0; i < 65536; i++) tb[i] = r();
      const N = (x, y) => { const i = Math.floor(x), j = Math.floor(y), f = x - i, g = y - j, u = f * f * (3 - 2 * f), v = g * g * (3 - 2 * g), T0 = (a, b) => tb[((a & 255) << 8) | (b & 255)]; return (T0(i, j) * (1 - u) + T0(i + 1, j) * u) * (1 - v) + (T0(i, j + 1) * (1 - u) + T0(i + 1, j + 1) * u) * v; };
      const F = (x, y) => N(x, y) * 0.50 + N(x * 2.03 + 7, y * 2.03) * 0.25 + N(x * 4.1, y * 4.1 + 3) * 0.13 + N(x * 8.3 + 1, y * 8.3) * 0.075 + N(x * 16.7, y * 16.7) * 0.045;
      const A = lit[0].split(',').map(Number), B = lit[1].split(',').map(Number), az = Math.atan2(sz, -sx), dx = Math.cos(az) * 0.22, dz = Math.sin(az) * 0.22, th = { day: 0.535, sunset: 0.50, rain: 0.49, night: 0.52 }[mode], op = { day: 0.95, sunset: 0.85, rain: 0.85, night: 0.6 }[mode];
      for (let j = 0; j < h; j++) { const el = (0.5 - (y0 + (y1 - y0) * (j + 0.5) / h)) * Math.PI, d = 1.5 / Math.tan(el + 0.055); for (let i = 0; i < w; i++) {
        const a = i / w * 2 * Math.PI, X = Math.cos(a) * d + 40, Y = Math.sin(a) * d + 40, q = F(X, Y), k = clamp((q - th) / 0.13, 0, 1), o = (j * w + i) * 4; if (k <= 0) continue;
        const s1 = F(X + dx, Y + dz), L = clamp(0.62 + (q - s1) * 3.2 - Math.max(0, q - th - 0.09) * 1.6, 0, 1), al = k * k * (3 - 2 * k) * op * clamp((el - 0.02) / 0.10, 0, 1) * clamp((1.09 - el) / 0.3, 0, 1);
        for (let c0 = 0; c0 < 3; c0++) D[o + c0] = B[c0] + (A[c0] - B[c0]) * L; D[o + 3] = 255 * al; } }
      cx.putImageData(im, 0, 0); x.imageSmoothingQuality = 'high'; x.drawImage(cc, 0, H * y0, WD, H * (y1 - y0));
    }
    // 四方の低い山並み（北西の日光連山は別の板 ranges に描く）
    const ridge = (h, k) => { x.beginPath(); x.moveTo(0, H * 0.52); for (let i = 0; i <= WD; i += 4) x.lineTo(i, H * 0.5 - h(i / WD)); x.lineTo(WD, H * 0.52); x.fill(k); };
    const wob = u => Math.sin(u * 81.7) * 2.2 + Math.sin(u * 188.5) * 1.3 + Math.sin(u * 402) * 0.8, gs = (u, m, w) => Math.exp(-(((u - m) / w) ** 2));
    x.fillStyle = { day: 'rgba(112,138,140,.75)', sunset: 'rgba(84,66,78,.85)', night: 'rgba(13,18,30,1)', rain: 'rgba(150,140,164,.75)' }[mode];
    ridge(u => Math.max(0, 4 + wob(u * 2) * 0.8 + 5 * gs(u, 0.8, 0.12) + 4 * gs(u, 0.45, 0.1)));
    { // 地平は地面の霞と同じ色へなめらかに溶かし、空と地面の境目に線を出さない
      const f = new T.Color(E.fog), k = [f.r, f.g, f.b].map(v => Math.round(v * 255)).join(), hz = x.createLinearGradient(0, H * 0.440, 0, H * 0.5); hz.addColorStop(0, `rgba(${k},0)`); hz.addColorStop(0.55, `rgba(${k},.30)`); hz.addColorStop(0.9, `rgba(${k},.86)`); hz.addColorStop(1, `rgba(${k},1)`); x.fillStyle = hz; x.fillRect(0, H * 0.440, WD, H * 0.061); x.fillStyle = `rgb(${k})`; x.fillRect(0, H * 0.5, WD, H * 0.5);
    }
    return toTex(c, false);
  }
  // 日光連山・男体山：北西の地平に立つ帯。層ごとに空気の色へ溶かし、尾根と沢の陰影を付ける
  const RANGE_R = 1390, RU = [0.655, 1.055], RH = 9.4 * Math.PI / 180, RB = -0.55 * Math.PI / 180, rangeTex = {};
  const RANGE_C = { day: { near: [78, 108, 104], far: [104, 134, 166], haze: [200, 217, 228], sun: 1 }, rain: { near: [58, 62, 92], far: [92, 92, 132], haze: [178, 166, 182], sun: -1 }, sunset: { near: [82, 76, 88], far: [128, 118, 140], haze: [204, 172, 160], sun: -1 }, night: { near: [9, 14, 27], far: [17, 25, 46], haze: [40, 53, 80], sun: 1 } };
  function paintRange(mode) {
    const w = 3072, h = 200, [c, x] = makeCanvas(w, h), im = x.createImageData(w, h), D = im.data, fg = new T.Color(ENV[mode].fog), K = Object.assign({}, RANGE_C[mode], { haze: [fg.r * 255, fg.g * 255, fg.b * 255] });
    const hsh = (i, j) => { const v = Math.sin(i * 127.1 + j * 311.7) * 43758.5453; return v - Math.floor(v); };
    const n1 = (p, s) => { const i = Math.floor(p), f = p - i, q = f * f * (3 - 2 * f); return hsh(i, s) * (1 - q) + hsh(i + 1, s) * q; };
    const fb = (p, s) => n1(p, s) * 0.5 + n1(p * 2.1, s + 1) * 0.27 + n1(p * 4.3, s + 2) * 0.15 + n1(p * 9.1, s + 3) * 0.08;
    const cone = (u, m, l, r, e = 1.2) => Math.pow(Math.max(0, 1 - Math.abs(u - m) / (u < m ? l : r)), e), bump = (u, m, q) => Math.exp(-(((u - m) / q) ** 2));
    // 仰角[度]：奥=白根・太郎・高原山、中=男体山（端正な円錐）と女峰・赤薙の連なり、手前=前日光と低い丘
    const L = [
      { t: 0, f: u => 1.5 * bump(u, 0.925, 0.035) + 1.7 * bump(u, 0.80, 0.03) + 1.3 * bump(u, 0.735, 0.04) + 0.9 + (fb(u * 95, 1) - 0.5) * 1.1 },
      { t: 0.3, f: u => { const dome = (m, w, e, h) => { const d = Math.abs(u - m) / w; return d >= 1.9 ? 0 : h * (d < 1 ? 1 - 0.42 * Math.pow(d, e) : 0.58 * Math.pow(Math.max(0, 1 - (d - 1) / 0.9), 1.5)); }; return Math.max(dome(0.866, 0.030, 2.3, 4.7) + 0.16 * bump(u, 0.858, 0.006), dome(0.925, 0.020, 1.5, 3.5), dome(0.952, 0.024, 1.4, 3.7) + 0.2 * Math.sin(u * 900) * bump(u, 0.95, 0.02), dome(0.985, 0.022, 1.3, 2.9), dome(0.815, 0.026, 1.4, 2.5)) + (fb(u * 210, 7) - 0.5) * 0.34; } },
      { t: 0.68, f: u => 1.35 + 0.75 * Math.sin(u * 44) * Math.sin(u * 17 + 1) + (fb(u * 120, 11) - 0.5) * 1.3 },
      { t: 1, f: u => 0.55 + (fb(u * 150, 17) - 0.5) * 0.9 }
    ];
    const tb = RB * 57.2958, th = RH * 57.2958;
    for (let i = 0; i < w; i++) {
      const u = RU[0] + (RU[1] - RU[0]) * i / w, e = 0.0007, edge = Math.min(1, Math.min(i, w - i) / 260), H = L.map(l => l.f(u) * edge), S = L.map((l, k) => (l.f(u + e) - l.f(u - e)));
      for (let j = 0; j < h; j++) {
        const y = tb + (th - tb) * (1 - (j + 0.5) / h), o = (j * w + i) * 4; let al = 0;
        for (let k = 0; k < 4; k++) { // 奥から手前へ重ねる（稜線は1画素ぶんだけ背後の層となじませる）
          const dn = H[k] - y, a = clamp(dn * 9, 0, 1); if (a <= 0) continue;
          const l = L[k]; let ph = u; if (k === 1) { let m = 0.866, bd = 9; for (const c of [0.866, 0.925, 0.952, 0.985, 0.815]) if (Math.abs(u - c) < bd) { bd = Math.abs(u - c); m = c; } ph = m + (u - m) * 1.7 / (0.75 + dn * 0.55) + (fb(u * 300 + dn * 5, 41) - 0.5) * 0.0022; }
          const g = fb(ph * 420 + (k === 1 ? 0 : dn * 0.9 * Math.sign(S[k] || 1)), 30 + k * 5) - 0.5, lit = 1 + 0.16 * clamp(S[k] * 1.6, -1, 1) * K.sun + g * (k === 1 ? 0.40 : 0.24) * clamp(dn * 1.4, 0, 1);
          const air = clamp(0.62 * Math.pow(1 - clamp(y / 4.2, 0, 1), 1.7) + (1 - l.t) * 0.10, 0, 0.92), under = al > 0 ? a : 1;
          const sn = k === 1 ? clamp((y - 2.0 + (fb(u * 260, 61) - 0.5) * 1.6) * 0.7, 0, 1) * clamp((fb(ph * 560, 77) + 0.10 * clamp(y - 3.6, 0, 1) - 0.47) * 6, 0, 1) * (mode === 'night' ? 0.10 : 0.50) : k === 0 ? clamp(y - 1.4, 0, 1) * 0.5 * clamp(fb(u * 500, 91) * 2 - 0.5, 0, 1) * (mode === 'night' ? 0.1 : 0.7) : 0;
          for (let q = 0; q < 3; q++) { const b0 = (K.far[q] + (K.near[q] - K.far[q]) * l.t) * lit, base = b0 + (Math.min(250, K.haze[q] * 1.10) - b0) * sn, v = base + (K.haze[q] - base) * air; D[o + q] = D[o + q] * (1 - under) + v * under; }
          al = al + (1 - al) * a;
        }
        D[o + 3] = 255 * al * clamp((y - tb) / 0.9, 0, 1) * 0.97;
      }
    }
    x.putImageData(im, 0, 0); return toTex(c, false);
  }
  const ranges = (() => {
    const n = 72, p = [], u = [], I = []; for (let i = 0; i <= n; i++) { const q = i / n, a = (RU[0] + (RU[1] - RU[0]) * q) * Math.PI * 2; for (const [e, v] of [[RB, 0], [RH, 1]]) { p.push(-Math.cos(a) * RANGE_R, Math.tan(e) * RANGE_R, Math.sin(a) * RANGE_R); u.push(q, v); } if (i < n) { const k = i * 2; I.push(k, k + 1, k + 2, k + 1, k + 3, k + 2); } }
    const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(p, 3)); g.setAttribute('uv', new T.Float32BufferAttribute(u, 2)); g.setIndex(I);
    const m = new T.Mesh(g, new T.MeshBasicMaterial({ transparent: true, fog: false, toneMapped: false, depthWrite: false, side: T.DoubleSide })); m.frustumCulled = false; m.renderOrder = -1; scene.add(m); return m;
  })();
  // 環境光の元：空のドームに、低いビル群・地面・太陽まわりの明るさを足して車体やガラスへの映り込みを作る
  function envScene(mode, tx) {
    const E = ENV[mode], es = new T.Scene(), r = rng(41), basic = (c, k = 1) => new T.MeshBasicMaterial({ color: col(c).multiplyScalar(k), side: T.DoubleSide }), box = (w, h, d, a, R, m) => { const q = new T.Mesh(new T.BoxGeometry(w, h, d), m); q.position.set(Math.cos(a) * R, h / 2 - 0.35, Math.sin(a) * R); q.lookAt(0, q.position.y, 0); es.add(q); };
    es.add(new T.Mesh(new T.SphereGeometry(20, 32, 20), new T.MeshBasicMaterial({ map: tx, side: T.BackSide })));
    const lum = { day: 0.62, rain: 0.34, sunset: 0.42, night: 0.06 }[mode], glow = { day: 0, rain: 1.5, sunset: 1.0, night: 1.6 }[mode], walls = ['#c9c2b4', '#a9adb0', '#8f7f70', '#d8d5cc', '#7f8b93'];
    for (let i = 0; i < 46; i++) { const a = i / 46 * Math.PI * 2, along = Math.abs(Math.cos(a)); if (along > 0.955) continue; const h = (0.7 + r() * 2.1) * (1 - along * 0.45); box(1.5 + r() * 0.5, h, 0.6, a, 11 + r() * 3, basic(walls[i % 5], lum)); if (glow && i % 2) box(0.9, h * 0.12, 0.05, a, 10.4, basic('#ffcf8a', glow)); }
    const g = new T.Mesh(new T.CircleGeometry(19, 40), basic(E.wet ? '#4a4e57' : '#8d8a82', mode === 'night' ? 0.10 : E.wet ? 0.55 : 0.85)); g.rotation.x = -Math.PI / 2; g.position.y = -0.4; es.add(g);
    if (mode !== 'night') { const q = new T.Mesh(new T.CircleGeometry(mode === 'day' ? 0.9 : 1.5, 24), basic(E.key, { day: 26, rain: 9, sunset: 14 }[mode])); q.position.set(...E.sun).normalize().multiplyScalar(18); q.lookAt(0, 0, 0); es.add(q); }
    return es;
  }
  const dir = new T.Vector3();
  function setEnv(mode) {
    const E = ENV[mode], tx = skies[mode] || (skies[mode] = buildSky(mode));
    skyDomeMat.map = tx; skyDomeMat.needsUpdate = true;
    if (!envMaps[mode]) envMaps[mode] = pmrem.fromScene(envScene(mode, tx), 0.015).texture;
    ranges.material.map = rangeTex[mode] || (rangeTex[mode] = paintRange(mode)); ranges.material.needsUpdate = true;
    scene.environment = envMaps[mode];
    for (const k in MAT) if (MAT[k].envMapIntensity === 1) MAT[k].envMapIntensity = k === 'glass' ? 0.8 : FAC[k] ? 0.35 : 0.22;
    if (!scene.fog) scene.fog = new T.Fog(0xffffff, 1, 2); scene.fog.color.copy(fogFor(E)); scene.fog.near = E.near; scene.fog.far = E.far;
    dir.set(...E.sun).normalize(); keyLight.color.copy(col(E.key)); keyLight.intensity = E.ki;
    hemiLight.color.copy(col(E.hs)); hemiLight.groundColor.copy(col(E.hg)); hemiLight.intensity = E.hi; renderer.toneMappingExposure = E.expo;
    for (const k in FAC) FAC[k].emissiveIntensity = E.win;
    BLD.uWin.value = E.win; BLD.uLmp.value = Math.max(0.35, E.lamp); BLD.uSgn.value = E.sign * 0.7; AMB.value = { day: 0.24, rain: 0.11, sunset: 0.13, night: 0.012 }[mode];
    MAT.lamp.emissiveIntensity = E.lamp; MAT.pool.opacity = E.pool; MAT.pool.visible = E.pool > 0; signMat.emissiveIntensity = vSignMat.emissiveIntensity = E.sign;
    cabinLightMat.emissiveIntensity = mode === 'day' ? 0.7 : 1.7;
    skyA.value.copy(col(E.sky[mode === 'day' ? 1 : 1][1])); skyB.value.copy(col(E.sky[E.sky.length - 2][1])).lerp(col(E.sky[E.sky.length - 3][1]), 0.55); if (mode === 'night') { skyA.value.multiplyScalar(0.8); skyB.value.multiplyScalar(0.8); }
    liftU.value = mode === 'sunset' || mode === 'rain' ? 0.10 : 0;
    if (mode === 'sunset' || mode === 'rain') skyB.value.lerp(skyA.value, 0.42);
    WET.uWet.value = E.wet; MAT.plain.roughness = E.wet ? 0.52 : 0.86; MAT.ballast.color.setScalar(E.wet ? 0.6 : 1); MAT.grass.color.setRGB(0.88, 0.84, 0.80).multiplyScalar(E.wet ? 0.8 : 1);
    MAT.rail.roughness = E.wet ? 0.14 : 0.24; MAT.metal.roughness = E.wet ? 0.3 : 0.42; germanPaintMat.envMapIntensity = oppPaintMat.envMapIntensity = E.wet ? 0.75 : 0.55; MAT.gloss.envMapIntensity = E.wet ? 0.8 : 0.6; ground.material.color.copy(col('#eef2df')).multiplyScalar(E.wet ? 0.72 : 1);
    applyLights();
  }
  function applyLights() {
    const on = GAME.lightsOn, m = GAME.env;
    headLedMat.emissiveIntensity = on ? 4.5 : 0.05;
    allCones.forEach(cn => { cn.visible = on && m !== 'day'; cn.material.opacity = m === 'night' ? 0.04 : m === 'rain' ? 0.018 : 0.012; });
    allSpots.forEach(sp => { sp.intensity = on ? (m === 'night' ? 46 : m === 'sunset' ? 14 : m === 'rain' ? 30 : 0) : 0; });
    syncInst(); syncTrain(m);
  }

  const mmCanvas = document.getElementById('minimap');
  const mmCtx = mmCanvas.getContext('2d');
  // 西側の区画を組み立てる部品（js/west.js）
  if (WD) WESTG = window.LRT_WEST({ crop, kitTower: (...a) => KIT && kitTower(...a), T, clamp, WD, WEST, WEND, CH, STATIONS, PLT, KIND, MAT, tier: () => Q.tier, sampleRoute, terrainY, railY, deckY, frame, rng, pick, tree, tuft, person, carStatic, strip, fine, unpack, projS, RO, RM, RA, bigSign, stationSign, wayMat, planeG, crossings, nearCross, midUse, isleOff, railK, wAt, YEL, WHITE, CARCOL });
  let mmPts = [], minX, maxX, minZ, maxZ; // 走っている系統の範囲だけを大きく描く。
  function mmFit(a, z) { mmPts = []; minX = minZ = 1e9; maxX = maxZ = -1e9; for (let s = a; ; s = Math.min(z, s + 50)) { const p = sampleRoute(s); mmPts.push(p); minX = Math.min(minX, p.x); maxX = Math.max(maxX, p.x); minZ = Math.min(minZ, p.z); maxZ = Math.max(maxZ, p.z); if (s >= z) break; } }

  // =========================================================================
  // 7b. 画質：濡れた路面の映り込み、光のにじみ、陰影、色調、端末に合わせた自動切替
  // =========================================================================
  const WET = { uWet: { value: 0 }, uRefl: { value: null }, uReflM: { value: new T.Matrix4() }, uReflOn: { value: 0 }, uPlane: { value: 0 } };
  const blackTex = new T.DataTexture(new Uint8Array([0, 0, 0, 255]), 1, 1, T.RGBAFormat); blackTex.needsUpdate = true; WET.uRefl.value = blackTex;
  // 雨上がりの路面。湿り具合（むら）→ 骨材の濡れ膜 → 水たまり の順に、粗さと映り込みを連続して変える。
  // road=1 の帯は UV が（横位置m, 距離m）×0.15 なので、わだちの艶と路肩にたまる水を車線の位置に合わせられる
  // 年数の経った路面：わだちの黒ずみ、油じみ、補修跡、路肩の土ぼこり、すり減った白線、レール脇の鉄さび
  const DUST = 'vec3(0.165, 0.146, 0.118)';
  const AGED = {
    road: `{ float dW = length(cameraPosition - vWP), nr = 1.0 - smoothstep(25.0, 120.0, dW); vec2 w = vWP.xz; float big = wF(w * 0.045 + 3.0) - 0.5, md = wF(w * 0.33) - 0.5;
  diffuseColor.rgb *= 0.93 + 0.34 * big + 0.20 * md; roughnessFactor += 0.05 * md;
  if (vRd.z > 0.5) { float l = abs(vRd.x), s = vRd.y; vec2 a = vec2(l - 7.2, l - 10.3), t = abs(abs(a) - 0.76);
    float tk = max(exp(-t.x * t.x * 7.0), exp(-t.y * t.y * 7.0)) * (0.55 + 0.6 * wN(vec2(vRd.x * 0.9, s * 0.03))), oil = max(exp(-a.x * a.x * 8.0), exp(-a.y * a.y * 8.0)) * smoothstep(0.35, 0.8, wN(vec2(vRd.x * 2.0, s * 0.19)));
    diffuseColor.rgb *= 1.0 - 0.20 * tk - 0.17 * oil; roughnessFactor -= 0.13 * tk;
    // 補修跡：車線ごとに、ところどころ色の違う四角い舗装と、縁の黒い目地材
    float li = step(8.75, l), cs = floor(s / 21.0), h = wH(vec2(cs, li + sign(vRd.x) * 3.0 + 11.0)), f = s - cs * 21.0, x = l - mix(5.75, 8.85, li); vec2 p0 = vec2(0.15 + h * 0.5, 2.0 + h * 6.0), p1 = vec2(1.9 + h, 7.0 + fract(h * 17.0) * 11.0), q = min(vec2(x, f) - p0, p1 - vec2(x, f)); float e = min(q.x, q.y) + (wN(w * 3.0) - 0.5) * 0.03, on = step(0.66, h);
    diffuseColor.rgb *= 1.0 + on * ((fract(h * 31.0) > 0.4 ? -0.20 : 0.12) * smoothstep(0.0, 0.02, e) - 0.42 * nr * exp(-e * e * 900.0));
    // 横断するひび割れの充填跡
    float cr = s + (wN(vec2(vRd.x * 0.8, floor(s / 13.0) * 7.0)) - 0.5) * 1.6, cf = abs(fract(cr / 13.0) - 0.5) * 13.0; diffuseColor.rgb *= 1.0 - 0.38 * nr * step(0.45, wH(vec2(floor(cr / 13.0), sign(vRd.x)))) * smoothstep(0.045, 0.015, cf);
    float g = max(smoothstep(11.1, 12.2, l), 1.0 - smoothstep(3.6, 4.7, l)) * (0.45 + 0.9 * wN(w * 0.9)); diffuseColor.rgb = mix(diffuseColor.rgb, ${DUST}, clamp(0.42 * g, 0.0, 0.6)); }
  roughnessFactor = clamp(roughnessFactor, 0.74, 0.96); }`,
    paint: `{ float dW = length(cameraPosition - vWP), nr = 1.0 - smoothstep(18.0, 70.0, dW), lm = smoothstep(0.18, 0.42, dot(diffuseColor.rgb, vec3(0.3, 0.59, 0.11))); vec2 w = vWP.xz; float wm = wF(w * 0.17 + 9.0), wz = wF(w * 1.3), wf = wN(w * 11.0) * 0.6 + wN(w * 27.0) * 0.4;
  float wear = smoothstep(0.42, 0.72, wm * 0.45 + wz * 0.40 + mix(0.5, wf, nr) * 0.22); if (lm > 0.5 && nr > 0.05 && wear * 0.75 + wf * 0.55 > 1.08) discard;
  diffuseColor.rgb = mix(diffuseColor.rgb * mix(1.0, 0.78 + 0.12 * wz, lm), vec3(0.135, 0.134, 0.130), wear * 0.58 * lm); roughnessFactor = mix(0.76, 0.92, wear); }`,
    pave: `{ float dW = length(cameraPosition - vWP), nr = 1.0 - smoothstep(12.0, 45.0, dW); vec2 w = vWP.xz; float big = wF(w * 0.06 + 21.0) - 0.5, md = wF(w * 0.55) - 0.5; diffuseColor.rgb *= 0.90 + 0.36 * big + 0.26 * md;
  vec2 gi = floor(w * 1.1), gf = fract(w * 1.1) - 0.2 - 0.6 * vec2(wH(gi), wH(gi + 5.0)); diffuseColor.rgb *= 1.0 - 0.34 * nr * step(0.62, wH(gi + 9.0)) * smoothstep(0.036, 0.024, length(gf)); roughnessFactor = clamp(roughnessFactor + 0.10 * md, 0.80, 0.97); }`,
    bed: `{ float dW = length(cameraPosition - vWP); vec2 w = vWP.xz; float l = abs(vRd.x), big = wF(w * 0.07) - 0.5, md = wF(w * 0.8) - 0.5, r = abs(abs(l - 1.75) - 0.5335), ru = exp(-r * r * 26.0) * (0.55 + 0.9 * wN(vec2(vRd.x * 6.0, vRd.y * 0.35))), c = l - 1.75;
  diffuseColor.rgb *= 0.90 + 0.34 * big + 0.22 * md; diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.150, 0.082, 0.045), clamp(0.46 * ru, 0.0, 0.6)); diffuseColor.rgb *= 1.0 - 0.26 * exp(-c * c * 7.0) * smoothstep(0.25, 0.75, wN(vec2(vRd.x * 2.5, vRd.y * 0.12)) + 0.15);
  diffuseColor.rgb = mix(diffuseColor.rgb, ${DUST}, 0.35 * smoothstep(2.75, 3.35, l) * (0.5 + wN(w))); roughnessFactor = clamp(roughnessFactor + 0.08 * md - 0.10 * ru, 0.80, 0.97); }`,
    lot: '{ vec2 w = vWP.xz; float big = wF(w * 0.035) - 0.5, md = wF(w * 0.4) - 0.5; diffuseColor.rgb *= 0.92 + 0.36 * big + 0.22 * md; }',
    edge: '{ vec2 w = vWP.xz; float md = wF(w * 0.9 + vWP.y * 3.0) - 0.5; diffuseColor.rgb = mix(vec3(dot(diffuseColor.rgb, vec3(0.3, 0.59, 0.11))), diffuseColor.rgb, 0.80); diffuseColor.rgb *= 0.86 + 0.30 * md; roughnessFactor = clamp(roughnessFactor + 0.10 * md, 0.78, 0.97); }'
  };
  function wetPatch(mat, puddle, refl = 1, road = 0, aged = '') {
    mat.onBeforeCompile = sh => {
      Object.assign(sh.uniforms, WET);
      sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vWP; varying float vUp; varying vec3 vRd;').replace('#include <project_vertex>', `#include <project_vertex>
vWP = (modelMatrix * vec4(transformed, 1.0)).xyz; vUp = (modelMatrix * vec4(normal, 0.0)).y; vRd = ${road === 2 ? 'vec3((uv.x - 0.5) * 6.7, uv.y / 0.16, 0.0)' : road ? 'vec3(uv / 0.15, step(0.995, color.r))' : 'vec3(0.0)'};`);
      sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>
varying vec3 vWP; varying float vUp; varying vec3 vRd;
uniform float uWet, uReflOn, uPlane; uniform sampler2D uRefl; uniform mat4 uReflM;
float wH(vec2 p){ p = fract(p * vec2(0.1031, 0.1130)); p += dot(p, p.yx + 33.33); return fract((p.x + p.y) * p.x); }
float wN(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * f * (f * (f * 6.0 - 15.0) + 10.0); return mix(mix(wH(i), wH(i + vec2(1., 0.)), f.x), mix(wH(i + vec2(0., 1.)), wH(i + vec2(1., 1.)), f.x), f.y); }
float wF(vec2 p){ return wN(p) * 0.52 + wN(mat2(0.8, 0.6, -0.6, 0.8) * p * 2.03 + 17.0) * 0.30 + wN(mat2(0.28, 0.96, -0.96, 0.28) * p * 4.1 + 5.0) * 0.18; }`)
        .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>
${AGED[aged] || ''}
float wUp = uWet * smoothstep(0.6, 0.9, vUp), wPud = 0.0, film = 0.5, trk = 0.0;
if (wUp > 0.0) {
  float dc = length(cameraPosition - vWP), fine = 1.0 - smoothstep(10.0, 45.0, dc), agg = 0.5;
  #ifdef USE_MAP
  agg = mix(0.5, clamp(dot(texelColor.rgb, vec3(3.0, 5.0, 2.0)), 0.0, 1.0), fine);
  #endif
  vec2 w = vWP.xz, wp = w + (vec2(wN(w * 0.21), wN(w * 0.21 + 31.0)) - 0.5) * 5.0;
  film = smoothstep(0.26, 0.74, wF(wp * 0.13));
  float lvl = wF(wp * 0.105 + 40.0), edge = 0.0, strk = 0.0;
  if (vRd.z > 0.5) {
    float l = abs(vRd.x); vec2 a = vec2(l - 7.2, l - 10.3); a = abs(abs(a) - 0.76 - (wN(vec2(vRd.y * 0.035, 3.0)) - 0.5) * 0.25);
    trk = max(exp(-a.x * a.x * 9.0), exp(-a.y * a.y * 9.0)) * smoothstep(0.18, 0.55, wN(vec2(vRd.x * 1.7, vRd.y * 0.055)) + 0.18);
    strk = wN(vec2(vRd.x * 3.4, vRd.y * 0.10)) - 0.5; edge = smoothstep(10.9, 12.1, l) * 0.10; lvl += edge - trk * 0.055 + strk * 0.03;
  }
  wPud = smoothstep(0.588, 0.640, lvl + (0.5 - agg) * 0.022) * ${puddle.toFixed(2)};
  film = clamp(film + strk * 0.35 + 0.55 * smoothstep(0.50, 0.60, lvl), 0.0, 1.0);
  diffuseColor.rgb *= mix(1.0, mix(mix(0.74, 0.50, film) * (1.0 - 0.10 * trk), 0.30, wPud), wUp);
  float rgh = mix(0.62, 0.34, film) - 0.14 * trk + 0.10 * (agg - 0.5);
  roughnessFactor = mix(roughnessFactor, mix(rgh, 0.045, wPud), wUp);
}`)
        .replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\n if (wUp > 0.0) normal = normalize(mix(normal, normalize((viewMatrix * vec4(0.0, 1.0, 0.0, 0.0)).xyz), wPud * wUp));')
        .replace('#include <lights_fragment_maps>', '#include <lights_fragment_maps>\n#if defined( USE_ENVMAP ) && defined( RE_IndirectSpecular )\n radiance *= mix(1.0, (1.0 - uReflOn) * mix(1.3, 3.4, wPud) + uReflOn * 0.35, wUp);\n#endif')
        .replace('gl_FragColor = vec4( outgoingLight, diffuseColor.a );', `if (wUp * uReflOn > 0.0) {
  float near = 1.0 - smoothstep(0.35, 0.9, abs(vWP.y - uPlane));
  if (near > 0.0) {
    vec4 q = uReflM * vec4(vWP, 1.0); vec2 uv = q.xy / q.w; vec3 V = cameraPosition - vWP;
    float d = length(V), cs = clamp(V.y / d, 0.0, 1.0), rr = mix(mix(1.0, 0.62, film) - 0.20 * trk, 0.0, wPud);
    // 粗い面ほど縦に長くにじむ（かすめる角度の反射は法線の乱れが縦方向にだけ強く効く）
    float sp = rr * 0.135 * smoothstep(0.5, 16.0, d) + 0.0015, lod = rr * 2.5 + wPud * 0.2;
    vec2 wob = (vec2(wN(vWP.xz * 2.3), wN(vWP.zx * 2.3 + 7.0)) - 0.5) * vec2(0.006, 0.010) * mix(1.0, 0.16, wPud) * clamp(14.0 / d, 0.10, 1.0);
    float j = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715)))) - 0.5; vec3 c = vec3(0.0); float ws = 0.0;
    for (int i = 0; i < 9; i++) { float k = (float(i) - 4.0 + j * 0.8) / 4.5, w = exp(-k * k * 2.0); vec3 s = texture2D(uRefl, clamp(uv + wob + vec2(0.0, k * sp), 0.002, 0.998), lod).rgb; c += min(s, vec3(6.0)) * w; ws += w; }
    c /= ws; float F = 0.02 + 0.98 * pow(1.0 - cs, 5.0), cl = dot(c, vec3(0.3, 0.5, 0.2));
    c = mix(vec3(cl), c, 0.70 + 0.30 * smoothstep(0.8, 2.2, max(c.r, max(c.g, c.b))));
    float kd = F * (mix(0.20, 0.52, film) + 0.16 * trk) + 0.018 + 0.030 * film, kp = F * 0.96 + 0.035;
    outgoingLight = outgoingLight * (1.0 - clamp(mix(kd, kp, wPud), 0.0, 0.94) * wUp * near * ${refl.toFixed(2)}) + c * clamp(mix(kd, kp, wPud), 0.0, 0.94) * wUp * near * ${refl.toFixed(2)};
  }
}
gl_FragColor = vec4( outgoingLight, diffuseColor.a );`);
    };
    mat.customProgramCacheKey = () => 'wet4_' + puddle + '_' + refl + road + aged; mat.needsUpdate = true;
  }
  wetPatch(MAT.asphalt, 1, 1, 1, 'road'); wetPatch(MAT.bed, 0.7, 1, 2, 'bed'); wetPatch(MAT.paint, 0.35, 0.6, 0, 'paint'); wetPatch(MAT.pave, 0.6, 0.85, 0, 'pave'); wetPatch(MAT.lot, 0.7, 1, 0, 'lot'); wetPatch(MAT.kerb, 0, 0.4, 0, 'edge'); wetPatch(MAT.tactile, 0, 0.5, 0, 'edge'); wetPatch(MAT.tactdot, 0, 0.5, 0, 'edge');
  const waterU = { value: 0 }, sunU = { value: dir }, skyA = { value: new T.Color() }, skyB = { value: new T.Color() }, rivOn = { value: 0 }, liftU = { value: 0 };
  // 水面：流れるさざ波の法線、空の映り込み（視線の角度で強さが変わる）、太陽のきらめき、浅瀬は川底の色が透ける
  MAT.water.onBeforeCompile = sh => {
    Object.assign(sh.uniforms, { uT2: waterU, uSun: sunU, uSkyA: skyA, uSkyB: skyB, uRiv: rivOn, uLift: liftU, uRefl: WET.uRefl, uReflM: WET.uReflM });
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nattribute float aShal; varying vec3 vWP; varying float vSh;').replace('#include <project_vertex>', '#include <project_vertex>\nvWP = (modelMatrix * vec4(transformed, 1.0)).xyz; vSh = aShal;');
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>
varying vec3 vWP; varying float vSh; uniform float uT2, uRiv, uLift; uniform vec3 uSun, uSkyA, uSkyB; uniform sampler2D uRefl; uniform mat4 uReflM; vec3 wNrm; float wRip;
float gH(vec2 p){ p = fract(p * vec2(0.1031, 0.1130)); p += dot(p, p.yx + 33.33); return fract((p.x + p.y) * p.x); }
vec3 vg(vec2 p){ vec2 i = floor(p), f = fract(p), u = f * f * f * (f * (f * 6.0 - 15.0) + 10.0), du = 30.0 * f * f * (f * (f - 2.0) + 1.0); float a = gH(i), b = gH(i + vec2(1, 0)), c = gH(i + vec2(0, 1)), d = gH(i + vec2(1, 1)); return vec3(du * (vec2(b - a, c - a) + (a - b - c + d) * u.yx), a + (b - a) * u.x + (c - a) * u.y + (a - b - c + d) * u.x * u.y); }`)
      .replace('#include <map_fragment>', `float shal = smoothstep(0.0, 1.0, vSh), bedN = vg(vWP.xz * 0.35).z * 0.5 + vg(vWP.xz * 1.7).z * 0.3 + vg(vWP.xz * 5.0).z * 0.2;
  diffuseColor.rgb = mix(vec3(0.014, 0.036, 0.043), vec3(0.055, 0.078, 0.066), smoothstep(0.0, 0.55, shal)); diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.27, 0.245, 0.19) * (0.55 + 0.7 * bedN), smoothstep(0.45, 1.0, shal));`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
{ vec2 p = vWP.xz; float dist = length(cameraPosition - vWP), f1 = 1.0 - smoothstep(12.0, 70.0, dist), f2 = 1.0 - smoothstep(50.0, 260.0, dist);
  mat2 R = mat2(0.80, 0.60, -0.60, 0.80), R2 = mat2(0.28, -0.96, 0.96, 0.28); float t = uT2; vec2 fl = vec2(0.12, 1.0) * t;
  // 風の当たる所と凪の所をゆっくり動く斑で分ける
  wRip = 0.62 + 0.42 * smoothstep(0.30, 0.72, vg(p * vec2(0.020, 0.009) + fl * 0.012).z * 0.6 + vg(R * p * 0.055 - fl * 0.02).z * 0.4);
  vec2 g = vg(p * vec2(0.22, 0.13) + fl * 0.16).xy * 0.034;
  g += (vg(R * p * vec2(0.72, 0.5) + fl * 0.42).xy * 0.055 + vg(R2 * p * 1.35 - fl.yx * 0.5).xy * 0.048) * f2;
  g += (vg(R * p * 3.1 + fl * 1.1).xy * 0.075 + vg(R2 * p * 6.3 + fl * 1.6).xy * 0.05) * f1; g *= wRip;
  wNrm = normalize(vec3(-g.x, 1.0, -g.y)); normal = normalize((viewMatrix * vec4(0.0, 1.0, 0.0, 0.0)).xyz); }`)
      .replace('gl_FragColor = vec4( outgoingLight, diffuseColor.a );', `{ vec3 V = normalize(cameraPosition - vWP), N = wNrm; float dist = length(cameraPosition - vWP), nv = max(dot(N, V), 0.02);
  float F = 0.02 + 0.98 * pow(1.0 - nv, 5.0); F = mix(F, F * 0.72, smoothstep(60.0, 400.0, dist)); F += (1.0 - F) * uLift;
  vec3 Rv = reflect(-V, N); float up = clamp(Rv.y + 0.05 * wRip * smoothstep(60.0, 300.0, dist), 0.0, 1.0); vec3 sky = mix(uSkyB, uSkyA, pow(up, 0.80));
  if (uRiv > 0.0) { vec4 q = uReflM * vec4(vWP, 1.0); vec2 uv = q.xy / q.w + vec2(N.x * 0.30, N.z * 0.55 - abs(N.x) * 0.10) * clamp(26.0 / dist, 0.10, 1.0); vec2 e = smoothstep(vec2(0.0), vec2(0.04), uv) * smoothstep(vec2(0.0), vec2(0.04), 1.0 - uv);
    vec3 rc = (texture2D(uRefl, clamp(uv, 0.002, 0.998)).rgb * 2.0 + texture2D(uRefl, clamp(uv + vec2(0.0, 0.010 * wRip), 0.002, 0.998)).rgb + texture2D(uRefl, clamp(uv - vec2(0.0, 0.010 * wRip), 0.002, 0.998)).rgb) * 0.25; sky = mix(sky, min(rc, vec3(2.0)), e.x * e.y * uRiv); }
  outgoingLight = outgoingLight * (1.0 - F) + sky * F;
  // 瀬の白波
  float rif = smoothstep(0.35, 0.62, shal) * (1.0 - smoothstep(0.80, 0.97, shal)) * smoothstep(0.60, 0.80, vg(vWP.xz * vec2(1.5, 0.55) + vec2(0.0, uT2 * 0.9)).z * 0.6 + vg(vWP.xz * 3.7 + vec2(uT2 * 0.3, uT2 * 1.5)).z * 0.4) * smoothstep(0.55, 0.75, vg(vWP.xz * 0.045).z);
  #if NUM_DIR_LIGHTS > 0
  outgoingLight += rif * 0.30 * directionalLights[0].color * max(uSun.y, 0.15);
  vec3 Hh = normalize(V + uSun); vec2 c = vWP.xz * 3.1; vec3 tw = vg(c + vec2(uT2 * 0.8, uT2 * 1.3)); vec3 Ng = normalize(vec3(N.x + (tw.x) * 0.11, 1.0, N.z + (tw.y) * 0.11));
  outgoingLight += directionalLights[0].color * (pow(max(dot(N, Hh), 0.0), 420.0) * 0.28 + pow(max(dot(Ng, Hh), 0.0), 1400.0) * 0.85) * wRip;
  #endif
}
gl_FragColor = vec4( outgoingLight, diffuseColor.a );`);
  };
  MAT.water.customProgramCacheKey = () => 'water2'; MAT.water.color = col('#ffffff'); MAT.water.metalness = 0; MAT.water.roughness = 1; MAT.water.envMapIntensity = 0.0;
  // 草地：遠くまで一色にならないよう、世界座標の大きな斑で枯れ色と濃い緑を混ぜる
  const macro = (mat, a, b, key) => { mat.onBeforeCompile = sh => { sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec2 vMW;').replace('#include <project_vertex>', '#include <project_vertex>\nvMW = (modelMatrix * vec4(transformed, 1.0)).xz;'); sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>
varying vec2 vMW; float mH(vec2 p){ p = fract(p * vec2(0.1031, 0.1130)); p += dot(p, p.yx + 33.33); return fract((p.x + p.y) * p.x); }
float mN(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(mH(i), mH(i + vec2(1., 0.)), f.x), mix(mH(i + vec2(0., 1.)), mH(i + vec2(1., 1.)), f.x), f.y); }`).replace('#include <map_fragment>', `#include <map_fragment>
 { float m = mN(vMW * 0.021) * 0.5 + mN(vMW * 0.083 + 9.0) * 0.3 + mN(vMW * 0.41) * 0.2, q = mN(vMW * 1.9) * 0.5 + mN(vMW * 5.3) * 0.5; diffuseColor.rgb *= mix(${a}, ${b}, smoothstep(0.32, 0.68, m)) * (0.80 + 0.40 * q); }`); }; mat.customProgramCacheKey = () => key; };
  chain(MAT.ballast, sh => { sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec2 vBl;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvBl = vec2((uv.x - 0.5) * 6.7, uv.y / 0.18);'); sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec2 vBl; float bh(vec2 p){ p = fract(p * vec2(0.1031, 0.1130)); p += dot(p, p.yx + 33.33); return fract((p.x + p.y) * p.x); } float bn(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(bh(i), bh(i + vec2(1., 0.)), f.x), mix(bh(i + vec2(0., 1.)), bh(i + vec2(1., 1.)), f.x), f.y); }').replace('#include <map_fragment>', '#include <map_fragment>\n{ float r = abs(abs(abs(vBl.x) - 1.75) - 0.5335), n = bn(vec2(vBl.x * 3.0, vBl.y * 0.4)), ru = exp(-r * r * 9.0) * (0.45 + 0.8 * n); diffuseColor.rgb = mix(diffuseColor.rgb, diffuseColor.rgb * vec3(0.95, 0.60, 0.38), clamp(ru, 0.0, 0.85)); diffuseColor.rgb *= 0.88 + 0.26 * bn(vBl * vec2(0.6, 0.09)); }'); }, 'rust');
  macro(MAT.grass, 'vec3(0.72, 0.78, 0.66)', 'vec3(1.16, 0.98, 0.82)', 'grass2');
  // 窓の奥の部屋：板1枚の窓に、視線の向きで動く四角い部屋（奥の壁・側壁・天井灯・床・家具・カーテン）を計算で描く
  // p=壁に沿った位置m, cs=部屋の幅と階高, k=視線が奥へ1m進むごとの横・縦の移動, lit=灯りの色, amb=昼の明るさ, fa=遠くで平均の色へ寄せる割合
  const ROOM = `
float rH(vec2 p){ p = fract(p * vec2(0.1031, 0.1130) + 0.17); p += dot(p, p.yx + 33.33); return fract((p.x + p.y) * p.x); }
vec3 roomIn(vec2 p, vec2 cs, vec2 k, vec3 lit, float amb, float fa){
  vec2 id = floor(p / cs), q = p - id * cs; float h = rH(id), h2 = rH(id + 31.7), h3 = rH(id + 77.1), D = 3.4 + h2 * 1.8, top = cs.y - 0.42;
  vec3 wc = mix(vec3(0.70, 0.62, 0.50), vec3(0.60, 0.65, 0.68), step(0.52, h2)) * (0.72 + 0.4 * h);
  float tx = k.x > 0.0 ? (cs.x - q.x) / max(k.x, 1e-4) : q.x / max(-k.x, 1e-4), ty = k.y > 0.0 ? max(top - q.y, 0.0) / max(k.y, 1e-4) : q.y / max(-k.y, 1e-4), t = min(D, min(tx, ty)); vec2 e = q + k * t; vec3 c; float gl = 0.0;
  if (t > D - 0.001) { c = wc; float f = step(e.y, 0.75 + 0.9 * h) * step(fract(e.x / cs.x + h3), 0.55); c = mix(c, mix(vec3(0.26, 0.17, 0.10), vec3(0.36, 0.38, 0.40), h2), f * 0.85); vec2 a = abs(e - vec2(cs.x * (0.25 + 0.5 * h3), 1.72)); c = mix(c, vec3(0.85, 0.83, 0.76) * (0.5 + h), step(a.x, 0.36) * step(a.y, 0.26) * step(0.35, h)); }
  else if (ty < tx) { if (k.y > 0.0) { c = vec3(0.78, 0.77, 0.73); gl = smoothstep(0.62, 0.54, abs(e.x - cs.x * 0.5)) * smoothstep(0.24, 0.18, abs(fract(t * 0.55 + 0.1) - 0.5)); } else c = mix(vec3(0.34, 0.24, 0.15), vec3(0.30, 0.31, 0.32), step(0.5, h2)); }
  else c = wc * 0.80;
  vec3 o = c * (amb * mix(1.0, 0.22, t / D) + lit * mix(0.75, 0.55, t / D)) + lit * gl * 1.5;
  float qx = q.x + k.x * 0.12, op = h3 > 0.88 ? 0.52 : h2 < 0.30 ? 0.0 : h2 < 0.72 ? 0.13 : 0.28, cm = op <= 0.0 ? 0.0 : max(1.0 - smoothstep(op * cs.x - 0.03, op * cs.x, qx), smoothstep(cs.x * (1.0 - op), cs.x * (1.0 - op) + 0.03, qx));
  vec3 cc = mix(vec3(0.84, 0.80, 0.70), mix(vec3(0.42, 0.50, 0.58), vec3(0.62, 0.42, 0.34), h), step(0.62, h3) * 0.6) * (0.80 + 0.20 * sin(qx * 41.0));
  o = mix(o, cc * (amb * 1.25 + lit * 0.42), cm);
  return mix(o, vec3(0.42, 0.40, 0.36) * (amb * 0.6 + lit * 0.75), fa);
}`;
  const AMB = { value: 0.2 }, COLS = { hotel: 6, house: 3, factory: 2, louver: 2, ribbon: 2 };
  // 窓だけ空を強く映す
  // 外壁は雨だれ・汚れ・足もとの跳ね返りで粗さと色を崩し、ガラスは板ごとのわずかな傾きとゆがみで映り込みを揺らす
  for (const k in FAC) { FAC[k].onBeforeCompile = sh => {
    sh.uniforms.uPlane = WET.uPlane; sh.uniforms.uAmb = AMB; sh.uniforms.uCols = { value: COLS[k] || 4 }; sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vFP; varying vec3 vFN;').replace('#include <project_vertex>', '#include <project_vertex>\nvFP = (modelMatrix * vec4(transformed, 1.0)).xyz; vFN = mat3(modelMatrix) * normal;');
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>
varying vec3 vFP; varying vec3 vFN; uniform float uPlane, uAmb, uCols; float fGls, fDst; vec2 fK, fU2;${ROOM}
float fH(vec2 p){ p = fract(p * vec2(0.1031, 0.1130)); p += dot(p, p.yx + 33.33); return fract((p.x + p.y) * p.x); }
float fN(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(fH(i), fH(i + vec2(1., 0.)), f.x), mix(fH(i + vec2(0., 1.)), fH(i + vec2(1., 1.)), f.x), f.y); }`)
      .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>
 { fGls = 1.0 - smoothstep(0.15, 0.5, roughnessFactor); vec2 fp = vec2(dot(vFP.xz, normalize(vec2(-vFN.z, vFN.x) + 1e-5)), vFP.y);
   fDst = length(cameraPosition - vFP);
   { // 窓は壁より20cm奥。斜めから見ると抱き（窓の側面）が見える
     vec3 Vw = cameraPosition - vFP, Nw = normalize(vFN), Tw = normalize(cross(vec3(0.0, 1.0, 0.0), Nw)); float vn = max(dot(Vw, Nw), 0.12 * fDst); fK = -vec2(dot(Vw, Tw), Vw.y) / vn;
     fU2 = vUv + clamp(fK, -2.5, 2.5) * 0.20 / 13.0 * (1.0 - smoothstep(80.0, 170.0, fDst)); float g2 = 1.0 - smoothstep(0.15, 0.5, texture2D(roughnessMap, fU2).g), rev = fGls * (1.0 - g2);
     diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.34, 0.32, 0.29) * (0.55 + 0.45 * step(fK.y, 0.0)), rev); roughnessFactor = mix(roughnessFactor, 0.85, rev); fGls *= g2; diffuseColor.rgb *= 1.0 - 0.93 * fGls; }
   float fd = 1.0 - smoothstep(60.0, 220.0, fDst), run = fN(vec2(fp.x * 3.1, fp.y * 0.16)) * 0.6 + fN(vec2(fp.x * 8.3, fp.y * 0.42)) * 0.4, blot = fN(fp * 0.33) * 0.6 + fN(fp * 1.27) * 0.4, foot = 1.0 - smoothstep(0.0, 1.3, vFP.y - uPlane), aoG = 1.0 - 0.46 * exp(-max(vFP.y - uPlane, 0.0) * 1.5) - 0.10 * exp(-max(vFP.y - uPlane, 0.0) * 0.35); diffuseColor.rgb *= aoG;
   { float nb = fN(vFP.xz * 0.027 + 5.0) - 0.5, nb2 = fN(vFP.zx * 0.046 + 40.0) - 0.5; vec3 dl = vec3(dot(diffuseColor.rgb, vec3(0.3, 0.59, 0.11))); diffuseColor.rgb = mix(dl, diffuseColor.rgb, 0.66 + 0.30 * nb2) * (0.95 + 0.36 * nb); roughnessFactor = mix(roughnessFactor + 0.22 * nb2, roughnessFactor, fGls); } // 隣どうしで褪せ方と艶を変える
   float dirt = (1.0 - fGls) * fd; diffuseColor.rgb *= 1.0 - dirt * (0.34 * smoothstep(0.46, 0.80, run) + 0.20 * (blot - 0.35) + 0.40 * foot * (0.6 + 0.6 * blot));
   roughnessFactor = clamp(roughnessFactor + dirt * (blot - 0.5) * 0.30 + fGls * fd * 0.10 * smoothstep(0.45, 0.85, blot), 0.06, 0.95); }`)
      .replace('#include <emissivemap_fragment>', `{ vec3 el = emissiveMapTexelToLinear(texture2D(emissiveMap, fU2)).rgb; vec2 ri = floor(fU2 * vec2(uCols, 4.0)); float hh = rH(ri + floor(vFP.xz / 40.0)); el *= mix(vec3(1.0, 0.80, 0.52), mix(vec3(1.0), vec3(0.80, 0.92, 1.10), step(0.72, hh)), step(0.42, hh)); totalEmissiveRadiance = fGls < 0.02 ? vec3(0.0) : roomIn(fU2 * 13.0, vec2(13.0 / uCols, 3.25), clamp(fK, -6.0, 6.0), el * emissive.r * 2.0, uAmb, smoothstep(90.0, 240.0, fDst)) * fGls; }`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
 if (fGls > 0.3) { vec2 fp = vec2(dot(vFP.xz, normalize(vec2(-vFN.z, vFN.x) + 1e-5)), vFP.y), pn = floor(fp / vec2(1.55, 1.62)); vec3 fw = vec3(fH(pn) - 0.5, fH(pn + 9.0) - 0.5, fH(pn + 23.0) - 0.5) * 0.050 + (vec3(fN(fp * 1.1), fN(fp * 1.1 + 7.0), fN(fp * 1.1 + 19.0)) - 0.5) * 0.045; normal = normalize(normal + fw * fGls); }`)
      .replace('#include <lights_fragment_maps>', '#include <lights_fragment_maps>\n#if defined( USE_ENVMAP ) && defined( RE_IndirectSpecular )\n radiance *= 1.0 + 3.2 * (1.0 - smoothstep(0.15, 0.5, roughnessFactor));\n#endif'); }; FAC[k].customProgramCacheKey = () => 'fac4'; }
  FAC.store.onBeforeCompile = storeShader; FAC.store.customProgramCacheKey = () => 'store1';

  const PP = window.POSTPROCESSING; // pmndrs/postprocessing 6.29.3（three r125〜r148 対応）
  const gl2 = !!PP && renderer.capabilities.isWebGL2 && !!(renderer.extensions.get('EXT_color_buffer_float') || renderer.extensions.get('EXT_color_buffer_half_float'));
  const fsCam = new T.OrthographicCamera(-1, 1, 1, -1, 0, 1), fsScene = new T.Scene(), fsQuad = new T.Mesh(new T.PlaneGeometry(2, 2)); fsQuad.frustumCulled = false; fsScene.add(fsQuad);
  const pass = (fragmentShader, uniforms) => new T.ShaderMaterial({ uniforms, fragmentShader, vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }', depthTest: false, depthWrite: false, toneMapped: false });
  const draw = (mat, rt) => { fsQuad.material = mat; renderer.setRenderTarget(rt); renderer.render(fsScene, fsCam); };
  const U = v => ({ value: v }), px = new T.Vector2();
  const DEPTH = 'uniform sampler2D tD; uniform float uN, uF; float lin(vec2 p){ float z = texture2D(tD, p).x * 2.0 - 1.0; return 2.0 * uN * uF / (uF + uN - z * (uF - uN)); }';
  const P = {
    ao: pass(`varying vec2 vUv; ${DEPTH} uniform vec2 uT, uP;
      vec3 pos(vec2 p){ float z = lin(p); return vec3((p * 2.0 - 1.0) * uP * z, -z); }
      void main(){
        float z = lin(vUv); if (z > 160.0) { gl_FragColor = vec4(1.0); return; }
        vec3 c = pos(vUv), r = pos(vUv + vec2(uT.x, 0.)) - c, l = c - pos(vUv - vec2(uT.x, 0.)), u = pos(vUv + vec2(0., uT.y)) - c, d = c - pos(vUv - vec2(0., uT.y));
        vec3 n = normalize(cross(abs(r.z) < abs(l.z) ? r : l, abs(u.z) < abs(d.z) ? u : d));
        float R = 1.5, a = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715)))) * 6.2832, o = 0.0, rs = min(R / (z * uP.y) * 0.5, 0.16);
        for (int i = 0; i < 12; i++) { float f = (float(i) + 0.5) / 12.0, t = a + float(i) * 2.39996; vec2 q = vUv + vec2(cos(t) * uP.y / uP.x, sin(t)) * rs * sqrt(f); vec3 v = pos(q) - c; float L = length(v); o += max(0.0, dot(n, v) / (L + 1e-4) - 0.10 - z * 0.0012) * (1.0 - smoothstep(R * 0.6, R * 1.6, L)); }
        gl_FragColor = vec4(vec3(mix(clamp(1.0 - o / 12.0 * 2.6, 0.0, 1.0), 1.0, smoothstep(90.0, 160.0, z))), 1.0);
      }`, { tD: U(null), uN: U(0.4), uF: U(1700), uT: U(new T.Vector2()), uP: U(new T.Vector2()) })
  };

  // high=映り込み＋陰影＋にじみ、mid=粗い映り込み＋にじみ、low=仕上げ処理なし
  const QN = { high: '高', mid: '標準', low: '軽' }, Q = { mode: 'auto', tier: 'high', rt: null, acc: 0, n: 0, bad: 0, skip: 3 };
  const phone = matchMedia('(pointer: coarse)').matches || Math.min(innerWidth, innerHeight) < 500;
  try { const v = localStorage.getItem('lrt-quality'); if (QN[v]) Q.mode = v; } catch { /* 保存できない環境 */ }
  const half = (w, h, o = {}) => new T.WebGLRenderTarget(Math.max(1, w | 0), Math.max(1, h | 0), Object.assign({ type: T.HalfFloatType, minFilter: T.LinearFilter, magFilter: T.LinearFilter, depthBuffer: false, stencilBuffer: false }, o));
  // --- pmndrs/postprocessing の合成 ---
  // シーン(HDR・MSAA) → [陰影 + BloomEffect + ToneMappingEffect(ACES) + 仕上げ] → FXAAEffect → 画面
  const maxOf = 'float l=max(texel.r,max(texel.g,texel.b));';
  class ShadeEffect extends (PP ? PP.Effect : Object) { // 深度だけから求める軽い SSAO。半分の解像度で描き、深度差を見てならす
    constructor() { super('ShadeEffect', `uniform sampler2D tA; uniform vec2 uAT; uniform float uAO;
      void mainImage(const in vec4 inputColor, const in vec2 uv, const in float depth, out vec4 outputColor) {
        vec3 c = inputColor.rgb;
        if (depth < 0.99999) { float z = -getViewZ(depth), s = 0.0, w = 0.0; for (int x = -2; x < 2; x++) for (int y = -2; y < 2; y++) { vec2 q = uv + (vec2(float(x), float(y)) + 0.5) * uAT; float k = 1.0 / (0.05 + abs(-getViewZ(readDepth(q)) - z)); s += texture2D(tA, q).r * k; w += k; } float a = s / w; c *= mix(vec3(1.0), mix(vec3(a), vec3(a * 0.92, a * 0.96, a), 0.5), uAO * (1.0 - smoothstep(1.2, 3.0, max(c.r, max(c.g, c.b))))); }
        outputColor = vec4(c, inputColor.a);
      }`, { attributes: PP.EffectAttribute.DEPTH, blendFunction: PP.BlendFunction.SRC, uniforms: new Map([['tA', U(null)], ['uAT', U(new T.Vector2())], ['uAO', U(1)]]) }); this.rt = half(1, 1, { type: T.UnsignedByteType }); this.uniforms.get('tA').value = this.rt.texture; }
    setDepthTexture(d) { P.ao.uniforms.tD.value = d; }
    setSize(w, h) { this.rt.setSize(Math.max(1, w >> 1), Math.max(1, h >> 1)); this.uniforms.get('uAT').value.set(2 / w, 2 / h); P.ao.uniforms.uT.value.set(2 / w, 2 / h); }
    update() { const ty = Math.tan(camera.fov * Math.PI / 360); P.ao.uniforms.uP.value.set(ty * camera.aspect, ty); draw(P.ao, this.rt); }
    dispose() { super.dispose(); this.rt.dispose(); }
  }
  // 時間帯ごとの色味・周辺減光・粒子。空は ACES を通さず元の色を保ち、にじみは半分だけ乗せる（空を白く飛ばさない）。ここで表示用の値（sRGB）にする
  class GradeEffect extends (PP ? PP.Effect : Object) {
    constructor(bloom) { super('GradeEffect', `uniform sampler2D tDep, tBl; uniform float uBl, uSat, uCon, uT; uniform vec3 uTint;
      void mainImage(const in vec4 inputColor, const in vec2 uv, out vec4 outputColor) {
        vec3 c = texture2D(tDep, uv).x > 0.99999 ? texture2D(inputBuffer, uv).rgb + texture2D(tBl, uv).rgb * uBl * 0.5 : inputColor.rgb;
        c = clamp(c, 0.0, 1.0); c = mix(12.92 * c, 1.055 * pow(c, vec3(1.0 / 2.4)) - 0.055, step(0.0031308, c));
        c *= uTint; float l = dot(c, vec3(0.299, 0.587, 0.114)); c = mix(vec3(l), c, uSat); c = mix(c, c * c * (3.0 - 2.0 * c), uCon);
        vec2 v = uv - 0.5; v.y = min(v.y, 0.0); c *= 1.0 - dot(v, v) * 0.38;
        c += (fract(sin(dot(gl_FragCoord.xy + uT, vec2(12.9898, 78.233))) * 43758.5453) - 0.5) * 0.012;
        outputColor = vec4(clamp(c, 0.0, 1.0), 1.0);
      }`, { blendFunction: PP.BlendFunction.SRC, uniforms: new Map([['tDep', U(null)], ['tBl', U(bloom.texture)], ['uBl', U(0)], ['uSat', U(1)], ['uCon', U(0)], ['uT', U(0)], ['uTint', U(new T.Vector3(1, 1, 1))]]) }); }
    setDepthTexture(d) { this.uniforms.get('tDep').value = d; }
  }
  function sizePost() {
    renderer.getDrawingBufferSize(px); const [w, h] = [px.x, px.y], k = Q.tier === 'high' ? 0.6 : 0.36;
    if (Q.rt && Q.rt.tier === Q.tier) { Q.rt.comp.setSize(); renderer.autoClear = true; Q.rt.refl.setSize(Math.max(1, w * k | 0), Math.max(1, h * k | 0)); Q.fr = 0; return; } // 大きさだけ変わった
    if (Q.rt) { Q.rt.comp.dispose(); Q.rt.refl.dispose(); Q.rt = null; }
    if (Q.tier === 'low') return;
    const o = { tier: Q.tier }, comp = o.comp = new PP.EffectComposer(renderer, { frameBufferType: T.HalfFloatType, multisampling: Math.min(Q.tier === 'high' ? 4 : 2, renderer.capabilities.maxSamples || 0) });
    comp.outputBuffer.dispose(); comp.outputBuffer = half(w, h, { type: T.UnsignedByteType }); // 1段目の出力は仕上がった色なので 8bit・MSAA なしで足りる
    const bloom = o.bloom = new PP.BloomEffect({ blendFunction: PP.BlendFunction.ADD, mipmapBlur: true, luminanceThreshold: 2, luminanceSmoothing: 2, intensity: 0, radius: 0.72, levels: 7 });
    // 明るさは最大の成分で測る（赤い尾灯や橙の行先表示も拾う）。点の強すぎる反射は抑えてちらつきを防ぐ
    const lm = bloom.luminanceMaterial, f = lm.fragmentShader.replace('float l=luminance(texel.rgb);', 'texel.rgb=min(texel.rgb,vec3(12.0));' + maxOf + 'texel.rgb/=1.0+l*0.15;'); if (f === lm.fragmentShader) console.warn('BloomEffect の明るさ判定を差し替えられませんでした'); lm.fragmentShader = f; lm.needsUpdate = true;
    o.grade = new GradeEffect(bloom); const fx = [bloom, new PP.ToneMappingEffect({ adaptive: false, mode: PP.ToneMappingMode.ACES_FILMIC }), o.grade]; if (Q.tier === 'high') fx.unshift(o.shade = new ShadeEffect());
    const main = new PP.EffectPass(camera, ...fx), aa = new PP.EffectPass(camera, new PP.FXAAEffect()); main.encodeOutput = aa.encodeOutput = false;
    comp.addPass(new PP.RenderPass(scene, camera)); comp.addPass(main); comp.addPass(aa); if (!comp.depthTexture) { const d = comp.createDepthTexture(); comp.passes.forEach(p => p.setDepthTexture(d)); }
    comp.setSize(); renderer.autoClear = true; // 鏡・映り込みの描画は自分で画面を消す
    o.refl = half(w * k, h * k, { depthBuffer: true, generateMipmaps: true, minFilter: T.LinearMipmapLinearFilter }); Q.fr = 0; Q.rt = o;
  }
  function applyTier(t) { VIEW = t === 'low' ? 620 : 900;
    if (!gl2) t = 'low';
    Q.tier = t; Q.skip = 1.5; Q.acc = Q.n = Q.bad = 0;
    const vw = viewport.clientWidth || innerWidth, vh = viewport.clientHeight || innerHeight, dpr = window.devicePixelRatio || 1, cap = { high: 2.4e6, mid: 1.2e6, low: 1.0e6 }[t];
    renderer.setPixelRatio(Math.min(t === 'high' ? 2 : dpr, { high: 2, mid: 1.6, low: 1.5 }[t], Math.max(0.7, Math.sqrt(cap / (vw * vh))))); renderer.setSize(vw, vh, false); // 大きさは CSS の 100% に任せる（iOS でアドレスバーが動いたとき、古い px のまま帯が残るため）
    const sm = { high: 3072, mid: 2048, low: 1024 }[t]; if (keyLight.shadow.mapSize.x !== sm) { keyLight.shadow.mapSize.set(sm, sm); if (keyLight.shadow.map) { keyLight.shadow.map.dispose(); keyLight.shadow.map = null; } }
    renderer.toneMapping = t === 'low' ? T.ACESFilmicToneMapping : T.NoToneMapping;
    WET.uReflOn.value = 0; WET.uRefl.value = blackTex; sizePost();
    const B = document.getElementById('btn-quality'); if (B) B.textContent = '画質 ' + (Q.mode === 'auto' ? '自動' : QN[t]);
  }
  const autoTier = () => phone ? 'mid' : 'high';
  document.getElementById('btn-quality').addEventListener('click', () => {
    const o = ['auto', 'high', 'mid', 'low']; Q.mode = o[(o.indexOf(Q.mode) + 1) % 4]; try { localStorage.setItem('lrt-quality', Q.mode); } catch { /* 保存できない環境 */ }
    applyTier(Q.mode === 'auto' ? autoTier() : Q.mode);
  });
  // 自動：約2秒ごとの平均が続けて27fpsを下回ったら一段下げる
  function watchFps() {
    const now = performance.now(), dt = Math.min(1, (now - (Q.last || now)) / 1000); Q.last = now;
    if (Q.mode !== 'auto' || Q.tier === 'low' || document.hidden) return; if ((Q.skip -= dt) > 0) return;
    Q.acc += dt; Q.n++; if (Q.acc < 2) return; Q.bad = Q.n / Q.acc < 27 ? Q.bad + 1 : 0; Q.acc = Q.n = 0; if (Q.bad >= 2) applyTier(Q.tier === 'high' ? 'mid' : 'low');
  }

  const vCam = new T.PerspectiveCamera(); vCam.matrixAutoUpdate = true;
  const _p = new T.Vector3(), _t = new T.Vector3(), _pl = new T.Plane(), _c4 = new T.Vector4(), _q4 = new T.Vector4();
  function renderReflection(y, FS) {
    if (camera.position.y - y < 0.15) return false;
    camera.updateMatrixWorld(); camera.getWorldDirection(_t); _t.multiplyScalar(20).add(camera.position); _p.copy(camera.position);
    _p.y = 2 * y - _p.y; _t.y = 2 * y - _t.y; vCam.position.copy(_p); vCam.up.set(0, -1, 0); vCam.lookAt(_t); vCam.near = camera.near; vCam.far = camera.far; vCam.updateMatrixWorld(); vCam.matrixWorldInverse.copy(vCam.matrixWorld).invert(); vCam.projectionMatrix.copy(camera.projectionMatrix);
    WET.uReflM.value.set(0.5, 0, 0, 0.5, 0, 0.5, 0, 0.5, 0, 0, 0.5, 0.5, 0, 0, 0, 1).multiply(vCam.projectionMatrix).multiply(vCam.matrixWorldInverse);
    // 路面より下を切る斜めの近クリップ面
    _pl.setFromNormalAndCoplanarPoint(_t.set(0, 1, 0), _p.set(0, y + 0.04, 0)).applyMatrix4(vCam.matrixWorldInverse); _c4.set(_pl.normal.x, _pl.normal.y, _pl.normal.z, _pl.constant);
    const m = vCam.projectionMatrix.elements; _q4.set((Math.sign(_c4.x) + m[8]) / m[0], (Math.sign(_c4.y) + m[9]) / m[5], -1, (1 + m[10]) / m[14]); _c4.multiplyScalar(2 / _c4.dot(_q4)); m[2] = _c4.x; m[6] = _c4.y; m[10] = _c4.z + 1; m[14] = _c4.w; vCam.projectionMatrixInverse.copy(vCam.projectionMatrix).invert();
    const c = Math.floor(FS / CH), hid = []; for (const [i, g] of chunks) if (Math.abs(i - c) > (Q.tier === 'high' ? 1 : 0) && g.visible) { g.visible = false; hid.push(g); }
    const pv = MAT.pool.visible; MAT.pool.visible = false; ground.visible = false; WET.uRefl.value = blackTex; WET.uReflOn.value = 0;
    renderer.setRenderTarget(Q.rt.refl); renderer.render(scene, vCam);
    hid.forEach(g => { g.visible = true; }); MAT.pool.visible = pv; ground.visible = true; WET.uRefl.value = Q.rt.refl.texture; WET.uReflOn.value = 1; return true;
  }
  const BLOOM_K = 5.4; // 段ごとの足し合わせから MipmapBlur の平均へ変わったぶんの強さ合わせ
  function renderFrame(t, FS, y) {
    watchFps(); MAT.pool.opacity = ENV[GAME.env].pool * clamp(1 - (camera.position.y - y - 14) / 60, 0.12, 1); // 街灯の光だまりは、高空から見ると白いもやに見えるので薄くする
    const inCab = GAME.camMode === 'cab' && !WALK.on; allCones.forEach(cn => { cn.material.visible = !inCab; });
    if (Q.tier === 'low') { renderer.setRenderTarget(null); renderer.render(scene, camera); return; }
    const o = Q.rt, E = ENV[GAME.env]; let did = false; WET.uPlane.value = y;
    // 標準画質の映り込みは2フレームに1回だけ描き直す
    nearU.value = !WALK.on && (GAME.camMode === 'chase' || GAME.camMode === 'hero') ? 1 : 0;
    const riv = o.refl && Q.tier !== 'low' && FS > RIVER[0] - 160 && FS < RIVER[1] + 160 && (camera.position.y - riverY) > 0.5; rivOn.value = 0;
    if (riv) { WET.uPlane.value = riverY; did = renderReflection(riverY, FS); rivOn.value = did ? (GAME.env === 'sunset' || GAME.env === 'rain' ? 0.6 : 1) : 0; } else if (o.refl && WET.uWet.value > 0) { if (Q.tier === 'mid' && (Q.fr = (Q.fr || 0) + 1) % 2 === 0 && WET.uReflOn.value) did = 'kept'; else did = renderReflection(y, FS); } if (!did) { WET.uReflOn.value = 0; WET.uRefl.value = blackTex; }
    if (did === true) renderer.shadowMap.autoUpdate = false;
    o.bloom.intensity = E.bloom * BLOOM_K; o.bloom.luminanceMaterial.threshold = E.bth; o.bloom.luminanceMaterial.smoothing = E.bth;
    { const u = o.grade.uniforms; u.get('uBl').value = E.bloom * BLOOM_K; u.get('uSat').value = E.sat; u.get('uCon').value = E.con; u.get('uT').value = (t * 60 | 0) % 97; u.get('uTint').value.set(...E.tint); }
    const now = performance.now(), dt = Math.min(0.1, (now - (o.t || now)) / 1000); o.t = now;
    renderer.autoClear = false; o.comp.render(dt); renderer.autoClear = true; renderer.shadowMap.autoUpdate = true; renderer.setRenderTarget(null);
  }

  function toMM(x, z) {
    const pad = 18;
    const sx = (mmCanvas.width - pad * 2) / (maxX - minX || 1);
    const sz = (mmCanvas.height - pad * 2) / (maxZ - minZ || 1);
    const sc = Math.min(sx, sz);
    const ox = (mmCanvas.width - (maxX - minX) * sc) / 2;
    const oz = (mmCanvas.height - (maxZ - minZ) * sc) / 2;
    return [ox + (x - minX) * sc, oz + (z - minZ) * sc];
  }
  function drawMinimap(heroPt, oppPt, targetIdx) {
    mmCtx.clearRect(0, 0, mmCanvas.width, mmCanvas.height);
    // Real track polyline
    mmCtx.strokeStyle = 'rgba(255,255,255,0.45)'; mmCtx.lineWidth = 4; mmCtx.lineCap = 'round';
    mmCtx.beginPath();
    mmPts.forEach((p, i) => { const [mx, my] = toMM(p.x, p.z); if (i === 0) mmCtx.moveTo(mx, my); else mmCtx.lineTo(mx, my); });
    mmCtx.stroke();
    // 停留場
    STATIONS.forEach((st, idx) => {
      if (idx < GAME.lo || idx > GAME.hi) return;
      const sp = sampleRoute(st.s, 0);
      const [mx, my] = toMM(sp.x, sp.z);
      // 停車できた駅は、PERFECT が金、GREAT・GOOD が緑の丸にチェック。行き過ぎは橙、通過は赤い輪
      const k = GAME.done[idx], cur = idx === targetIdx, ok = k === 'PERFECT' || k === 'GREAT' || k === 'GOOD'; mmCtx.beginPath(); mmCtx.arc(mx, my, cur ? 6.5 : ok ? 6.6 : k ? 4.6 : 3.4, 0, Math.PI * 2);
      if (k === 'MISS' && !cur) { mmCtx.strokeStyle = '#ef4444'; mmCtx.lineWidth = 2.4; mmCtx.stroke(); } else { mmCtx.fillStyle = k === 'PERFECT' ? '#ffd029' : ok ? '#22c55e' : k ? '#f97316' : cur ? '#ffffff' : '#aeb7c4'; mmCtx.fill(); }
      if (cur) { mmCtx.strokeStyle = '#38bdf8'; mmCtx.lineWidth = 3; mmCtx.stroke(); } if (ok) { mmCtx.strokeStyle = '#0b0e14'; mmCtx.lineWidth = 2.2; mmCtx.beginPath(); mmCtx.moveTo(mx - 3, my + 0.2); mmCtx.lineTo(mx - 0.8, my + 2.6); mmCtx.lineTo(mx + 3.2, my - 2.6); mmCtx.stroke(); }
    });
    LIMIT_ZONES.forEach(z => { if (z.s1 < STATIONS[GAME.lo].s - 40 || z.s0 > STATIONS[GAME.hi].s + 40) return; const q = sampleRoute((z.s0 + z.s1) / 2), [mx, my] = toMM(q.x, q.z); mmCtx.strokeStyle = '#ff6b5e'; mmCtx.lineWidth = 3; mmCtx.beginPath(); mmCtx.arc(mx, my, 7, 0, Math.PI * 2); mmCtx.stroke(); });
    // Oncoming train dot
    const [ox, oy] = toMM(oppPt.x, oppPt.z);
    mmCtx.fillStyle = '#38bdf8'; mmCtx.beginPath(); mmCtx.arc(ox, oy, 5, 0, Math.PI * 2); mmCtx.fill();
    // Hero train dot
    const [hx, hy] = toMM(heroPt.x, heroPt.z);
    mmCtx.fillStyle = '#ffffff'; mmCtx.beginPath(); mmCtx.arc(hx, hy, 7, 0, Math.PI * 2); mmCtx.fill();
    mmCtx.strokeStyle = '#ef4444'; mmCtx.lineWidth = 2.5; mmCtx.stroke();
  }

  // =========================================================================
  // 8. TWO-HANDLE DRIVING GAME ENGINE (SEPARATE MASCON + BRAKE LEVERS!)
  // =========================================================================
  const GAME = {
    env: 'rain',
    route: 'east', lo: E0, hi: STATIONS.length - 1, // 走る系統と、その両端の停留場
    sHero: STATIONS[E0].s,
    sOpp: STATIONS[E0].s + 700,
    dir: 1,         // +1 = bound for 19 芳賀・高根沢工業団地, -1 = bound for 01 宇都宮駅東口
    speed: 0,       // world units/sec
    pwr: 0,         // Mascon handle: 0(N), 1(P1), 2(P2), 3(P3), 4(P4)
    brk: 2,         // Brake handle:  0(緩解), 1(B1), 2(B2), 3(B3), 4(B4), 5(EB)
    score: 0,
    targetIdx: E0 + 1,
    grade: 0,       // 進行方向から見た勾配（＋=上り）
    doorsOpen: false,
    doorProg: 0, doorWait: 0,
    lightsOn: true,
    camMode: 'chase',
    phase: 'READY',
    boardTimer: 0,
    atsLocked: false,
    over: false,   // 曲線で制限超過 → ATS速度照査ブレーキ
    approach: { maxBrk: 0, abruptOps: 0, creepTime: 0, active: false },
    viol: 0, combo: 0, done: {}, shown: 0 // 前の駅からの違反の数、連続停車、停留場ごとの評価、表示中の得点
  };
  const SUI = window.LRT_STOP, penalty = n => { GAME.score = Math.max(0, GAME.score - n); GAME.viol++; };
  function resetApproach() {
    GAME.approach = { maxBrk: 0, abruptOps: 0, creepTime: 0, active: false };
  }

  const MAX_SPEED = TOP_KMH / 3.6; // 最高速度 70km/h（区間ごとの上限は lineCap）
  // 力行：40km/hまでは一定の加速、そこから上は出力一定で速度に反比例して伸びが鈍る。空気抵抗は速度の2乗
  const BASE_SPEED = 40 / 3.6, traction = (n, v, cap) => n * 0.65 * Math.min(1, BASE_SPEED / Math.max(v, 0.1)) * clamp((cap - v) / 0.15, 0, 1);
  const drag = v => v > 0 ? 0.08 + 0.00035 * v * v : 0;
  // 勾配：編成の前後の台車のあいだの高低差から求める（s の増える向きに上りが＋）
  const gradeAt = s => (railY(Math.min(ROUTE_LEN, s + 10)) - railY(Math.max(-WEST, s - 10))) / 20, GRAV = 9.81;
  const notchRead = document.getElementById('notch-readout');
  const handleKnob = document.getElementById('handle-knob');
  const handleTrack = document.getElementById('handle-track');
  const fbEl = document.getElementById('feedback');
  let fbTimer = null;

  function showBanner(title, sub, col = '#f4c400', gridRows = null, dur = 2800) {
    document.getElementById('fb-title').textContent = title;
    document.getElementById('fb-title').style.color = col;
    document.getElementById('fb-sub').textContent = sub;
    const gEl = document.getElementById('fb-grid');
    if (gridRows && gridRows.length) {
      gEl.innerHTML = gridRows.map(([k, v]) => `<span>${k}</span><b>${v}</b>`).join('');
      gEl.style.display = 'grid';
    } else {
      gEl.style.display = 'none';
    }
    fbEl.style.borderColor = col; fbEl.classList.add('show');
    clearTimeout(fbTimer); fbTimer = setTimeout(() => fbEl.classList.remove('show'), dur);
  }

  // Unified notch value: -5=EB, -4=B4, -3=B3, -2=B2, -1=B1, 0=N, +1=P1, +2=P2, +3=P3, +4=P4
  function getNotch() { return GAME.brk > 0 ? -GAME.brk : GAME.pwr; }

  function updateLeversUI() {
    const n = getNotch();
    notchRead.textContent = n === 0 ? 'N' : (n === -5 ? 'EB' : (n < 0 ? 'B' + (-n) : 'P' + n));
    notchRead.className = 'lever-readout' + (n === -5 ? ' eb' : (n < 0 ? ' brk' : (n > 0 ? ' pwr' : '')));
    // Top (6%) = EB (-5), Center (55.5%) = N (0), Bottom (94%) = P4 (+4)
    const frac = (n + 5) / 9;
    handleKnob.style.top = (6 + frac * 88) + '%';
    handleKnob.classList.toggle('active', n !== 0 && n !== -5);
    handleKnob.classList.toggle('eb', n === -5);
  }

  function setNotch(raw) {
    ensureAudio();
    const next = clamp(Math.round(raw), -5, 4);
    const prev = getNotch();
    if (INC.locked) return; // 事故処理のあいだは操作できない
    if (GAME.atsLocked && next > -5 && GAME.speed > 0.05) {
      showBanner('ATS作動中', '完全停車後に解除されます', '#ef4444'); return;
    }
    if (GAME.doorsOpen && next > 0) {
      showBanner('ドア確認', 'ドアを閉めてから発車！', '#ef4444'); return;
    }
    if (GAME.approach.active && Math.abs(next - prev) >= 2) GAME.approach.abruptOps++;
    if (next < 0) {
      GAME.pwr = 0; GAME.brk = -next;
      if (GAME.approach.active && GAME.brk > GAME.approach.maxBrk) GAME.approach.maxBrk = GAME.brk;
    } else {
      GAME.brk = 0; GAME.pwr = next;
    }
    updateLeversUI();
  }
  function setBrake(v) { setNotch(-clamp(Math.round(v), 0, 5)); }

  // Drag anywhere along the single continuous vertical track (Top=EB, Middle=N, Bottom=P4)
  {
    let active = false;
    const applyFromY = clientY => {
      const r = handleTrack.getBoundingClientRect();
      const frac = clamp((clientY - r.top) / r.height, 0, 1);
      setNotch(Math.round(frac * 9) - 5);
    };
    handleTrack.addEventListener('pointerdown', e => {
      active = true; handleTrack.setPointerCapture(e.pointerId); applyFromY(e.clientY);
    });
    handleTrack.addEventListener('pointermove', e => { if (active) applyFromY(e.clientY); });
    handleTrack.addEventListener('pointerup', () => { active = false; });
    handleTrack.addEventListener('pointercancel', () => { active = false; });
  }

  // 停止位置までの残り[m]。行き過ぎは負
  const toStop = () => (STATIONS[GAME.targetIdx].s - GAME.sHero) * GAME.dir;
  // ドアを開けた時点の停止誤差で評価し、内訳つきで加点する
  function scoreStop() {
    const st = STATIONS[GAME.targetIdx], err = Math.abs(toStop()), rank = SUI.rankOf(err), A = GAME.approach, over = rank === 'OVER';
    const smoothPts = clamp(100 - (A.maxBrk >= 5 ? 60 : A.maxBrk === 4 ? 25 : 0) - Math.min(40, A.abruptOps * 12) - Math.min(40, Math.round(A.creepTime * 6)), 0, 100); // 非常・強いブレーキ、急なレバー操作、手前ののろのろ運転で減る
    GAME.combo = over ? 0 : GAME.combo + 1;
    const rows = [['停車精度', { PERFECT: 500, GREAT: 400, GOOD: 250, OVER: 50 }[rank]], ['なめらかな運転', smoothPts], ['信号・速度遵守', GAME.viol ? 0 : 100]]; if (GAME.combo > 1) rows.push([`連続停車コンボ ×${GAME.combo}`, 100]);
    const from = GAME.score; GAME.score += rows.reduce((t, q) => t + q[1], 0); GAME.done[GAME.targetIdx] = rank; GAME.viol = 0; GAME.lastStop = { rank, err, rows, gain: GAME.score - from };
    SUI.say(''); SUI.guide(null); SUI.door(false); SUI.card({ name: `${st.code} ${st.name}`, rank, err, rows, from, to: GAME.score }); AU.rank(rank); resetApproach();
  }

  // ドア：押してから動き出すまで [閉, 開] と、動いている時間。実録音の駆動音の長さに合わせてある
  const DOOR_LAG = [1.1, 0.35], DOOR_RUN = [1.55, 1.5];
  function toggleDoors() {
    ensureAudio(); if (INC.locked) return;
    if (GAME.speed > 0.25) { showBanner('停車確認', '停車してからドアを開けてください', '#ef4444'); return; }
    if (ownBusy()) { showBanner('乗降中', 'お客様の乗り降りが終わるまでお待ちください', '#f59e0b'); return; }
    if (!GAME.doorsOpen && GAME.phase === 'DRIVING') { const d = toStop(); if (d > SUI.OK && d < SUI.NEAR) { AU.nudge(); GAME.askDoor = GAME.nudged = true; SUI.shake(); return; } }
    GAME.doorsOpen = !GAME.doorsOpen; GAME.doorWait = DOOR_LAG[+GAME.doorsOpen];
    document.getElementById('btn-doors').classList.toggle('active', GAME.doorsOpen);
    if (soundEnabled) { ensureAudio(); sndDoor(GAME.doorsOpen); }
    if (GAME.doorsOpen && GAME.phase === 'STOPPED') {
      GAME.phase = 'BOARDED'; GAME.boardTimer = 1.6; scoreStop(); if (GAME.targetIdx === (GAME.dir > 0 ? GAME.hi : GAME.lo)) arrive();
      document.getElementById('mission-status').textContent = 'お客様乗降中...';
    } else if (!GAME.doorsOpen && GAME.phase === 'BOARDED') {
      const next = GAME.targetIdx + GAME.dir;
      if (next < GAME.lo || next > GAME.hi) {
        GAME.dir *= -1; onReverse();
        GAME.targetIdx = clamp(GAME.targetIdx + GAME.dir, GAME.lo, GAME.hi);
        showBanner('終点折返し!', '反対方面へ出発進行', '#38bdf8');
      } else {
        GAME.targetIdx = next;
      }
      GAME.phase = 'DRIVING';
      document.getElementById('mission-status').textContent = 'レバーを下に下げて発車！';
    }
  }

  // 終点：無事故ボーナスを加え、停車の得点カードのあとにリザルトを出す
  function arrive() {
    const { bonus, stats } = INC.finish(), done = Object.values(GAME.done), n = GAME.hi - GAME.lo, to = STATIONS[GAME.targetIdx].name; GAME.score += bonus;
    const rows = [['停車した停留場', `${done.filter(v => v !== 'MISS').length} / ${n}`], ['無事故ボーナス', stats.hits ? '0点（接触事故あり）' : stats.full ? `+${stats.clean}点` : '対象外（途中から運転）', stats.hits ? 'bad' : stats.full ? 'good' : ''], ['ヒヤリハット回避', `${stats.near}回（+${stats.nearPts}点）`, stats.near ? 'good' : ''], ['接触事故', `${stats.hits}回`, stats.hits ? 'bad' : 'good'], ['信号冒進', `${stats.runs}回`, stats.runs ? 'bad' : 'good'], ['遅延', stats.delay ? `+${stats.delay}秒` : 'なし', stats.delay ? 'bad' : 'good']];
    SUI.result({ to, rows, score: GAME.score });
  }
  const horn = () => { AU.horn(); INC.horn(); };
  document.getElementById('btn-doors').addEventListener('click', toggleDoors);
  document.getElementById('btn-horn').addEventListener('click', horn);
  document.getElementById('btn-eb-quick').addEventListener('click', () => setBrake(5));
  document.getElementById('btn-sound').addEventListener('click', e => {
    soundEnabled = !soundEnabled;
    e.currentTarget.textContent = soundEnabled ? '音ON' : '音OFF';
    e.currentTarget.classList.toggle('active', soundEnabled);
    AU.mute(!soundEnabled); if (soundEnabled) AU.unlock();
  });
  document.getElementById('btn-env').addEventListener('click', e => {
    const order = ['rain', 'day', 'sunset', 'night'];
    const labels = { rain: '雨上がり', day: '昼', sunset: '夕暮れ', night: 'ナイト' };
    GAME.env = order[(order.indexOf(GAME.env) + 1) % order.length];
    setEnv(GAME.env); e.currentTarget.textContent = labels[GAME.env];
  });
  document.getElementById('btn-lights').addEventListener('click', e => {
    GAME.lightsOn = !GAME.lightsOn; e.currentTarget.classList.toggle('active', GAME.lightsOn);
    applyLights();
  });
  document.getElementById('btn-dir').addEventListener('click', () => {
    if (INC.locked) return;
    if (GAME.speed > 0.3) { showBanner('停車確認', '停車してから折り返してください', '#f59e0b'); return; }
    GAME.dir *= -1; onReverse(); retarget();
    showBanner('折返し', endName() + '行', '#38bdf8');
  });
  // 系統：両端の停留場と、進行方向ごとの行き先
  const ROUTES = { west: { lo: 0, hi: E0, dir: -1, e: 'c', o: 'o' }, all: { lo: 0, hi: STATIONS.length - 1, dir: -1, e: 'e', o: 'o' }, east: { lo: E0, hi: STATIONS.length - 1, dir: 1, e: 'e', o: 'c' } };
  const endName = () => STATIONS[GAME.dir > 0 ? GAME.hi : GAME.lo].name;
  function retarget() { // いまの位置と向きから、次に止まる停留場を決める
    let t = -1; if (GAME.dir > 0) { for (let i = GAME.lo; i <= GAME.hi; i++) if (STATIONS[i].s > GAME.sHero + 20) { t = i; break; } } else for (let i = GAME.hi; i >= GAME.lo; i--) if (STATIONS[i].s < GAME.sHero - 20) { t = i; break; }
    if (t < 0) { GAME.dir *= -1; t = GAME.dir > 0 ? GAME.lo + 1 : GAME.hi - 1; } GAME.targetIdx = t;
  }
  function useRoute(k) { const r = ROUTES[k]; GAME.route = k; GAME.lo = r.lo; GAME.hi = r.hi; destSet = { 1: destEnd[r.e], '-1': destEnd[r.o] }; mmFit(STATIONS[r.lo].s - 10, STATIONS[r.hi].s + 10); }
  function startRoute(k, rev) { // 系統を選んで、始発の停留場から運転を始める
    if (WALK.on) walkLeave(false); SUI.closeResult(); useRoute(k); const d = ROUTES[k].dir * (rev ? -1 : 1); GAME.dir = d; const i = d > 0 ? GAME.lo : GAME.hi;
    Object.assign(GAME, { sHero: STATIONS[i].s, targetIdx: i + d, speed: 0, pwr: 0, brk: 2, doorsOpen: false, phase: 'READY', atsLocked: false, over: false, score: 0, shown: 0, viol: 0 }); document.getElementById('btn-doors').classList.remove('active'); resetApproach(); updateLeversUI(); onReverse(); updateChunks(GAME.sHero, 99);
    document.getElementById('mission-status').textContent = 'レバーを下に下げて発車！'; showBanner(endName() + ' 行', `${STATIONS[i].name} から出発`, '#38bdf8');
  }

  function onReverse() {
    GAME.done = {}; GAME.combo = 0; GAME.phase = GAME.phase === 'STOPPED' ? 'DRIVING' : GAME.phase; SUI.say(''); SUI.door(false);
    GAME.oppOn = true; GAME.sOpp = GAME.sHero + GAME.dir * 700; GAME.over = false; GAME.gapT = 0;
    heroTrain.placeAt(GAME.sHero, GAME.dir); snapCam(GAME.camMode); resetFollow(); INC.begin();
  }
  // Camera Presets
  const CAM_PRESETS = {
    chase:  { fwd: -28, side: -6.4, up: 6.8, tgtFwd: 3, tgtUp: 1.2 },
    cab:    TRAIN3 ? { fwd: 11.55, side: 0, up: 2.20, tgtFwd: 32, tgtUp: -1.0 } : { fwd: 11.75, side: -0.15, up: 2.28, tgtFwd: 32, tgtUp: 1.7 },
    hero:   { fwd: 25,  side: 9.5, up: 3.4, tgtFwd: 4, tgtUp: 1.9 },
    aerial: { fwd: -30, side: 24, up: 48, tgtFwd: 12, tgtUp: 0 }
  };
  // 運転台視点は先頭車に固定。ドラッグで見回せる（離すと正面へ戻る）
  const cabV = new T.Vector3(), cabLook = { yaw: 0, pitch: 0 };
  function cabCam() {
    const o = CAM_PRESETS.cab, A = heroTrain.carA; A.updateMatrixWorld();
    const lx = o.fwd - CARX;
    camera.position.copy(cabV.set(lx, o.up, o.side).applyMatrix4(A.matrixWorld));
    const c = Math.cos(cabLook.yaw), s = Math.sin(cabLook.yaw);
    controls.target.copy(cabV.set(lx + c * 20, o.up - 1.75 + cabLook.pitch * 20, o.side + s * 20).applyMatrix4(A.matrixWorld));
    camera.lookAt(controls.target);
  }
  Object.defineProperty(RUN, 'dir', { get: () => GAME.dir });
  // 注視点からカメラまでの間に建物などがあるか（樹木・ガラス・影の板は数えない）
  const ray = new T.Raycaster(), rayA = new T.Vector3(), rayB = new T.Vector3();
  function blocked(a, b) {
    rayA.set(...a); rayB.set(...b).sub(rayA); ray.far = rayB.length() + 1.5; ray.set(rayA, rayB.normalize());
    for (const [i, g] of chunks) { if (Math.abs((i + 0.5) * CH - GAME.sHero) > CH * 1.5) continue; for (const o of g.children) { if (o.isMesh && !o.isInstancedMesh && !o.material.transparent && !o.material.alphaTest && ray.intersectObject(o, false).length) return true; } }
    return false;
  }
  function snapCam(mode) {
    GAME.camMode = mode; document.body.classList.toggle('cabcam', mode === 'cab'); { const L = heroTrain.carA.userData.lamps; if (L) L.visible = mode !== 'cab'; }
    const p = heroTrain.placeAt(GAME.sHero, GAME.dir);
    const o = CAM_PRESETS[mode] || CAM_PRESETS.chase;
    const fx = Math.cos(p.heading) * GAME.dir, fz = -Math.sin(p.heading) * GAME.dir;
    if (mode === 'cab') { cabCam(); return; }
    const wide = camera.aspect < 0.8 ? 1.4 : 1; // 縦画面では引いて編成全体を収める
    let sd = o.side * GAME.dir, up = o.up; if (mode === 'chase' && SHELTER3 && GAME.sHero < 80) { sd = (wide > 1 ? 0.7 : 5.2) * GAME.dir; up = wide > 1 ? 4.2 : 4.9; } // 東口は上屋の屋根をよけて線路側から
    if (mode === 'hero') { // 線路に沿った位置から、建物に入らず見通しのきく候補を選ぶ
      const D = GAME.dir, base = D > 0 ? LANE_LRT_MAIN : LANE_LRT_OPP, g = sampleRoute(GAME.sHero + D * o.tgtFwd, base); let best = null;
      for (const [f, l] of [[o.fwd, o.side], [22, 6.5], [22, -6.5], [19, 4.6], [24, -9.5], [16, 3.8]]) {
        const q = sampleRoute(GAME.sHero + D * f * wide, base + D * l), P = [q.x, Math.max(q.y, p.y) + o.up * wide, q.z]; best = best || P;
        if (!blocked([g.x, p.y + 3.6, g.z], P)) { best = P; break; }
      }
      controls._d.theta = controls._d.phi = 0; controls.target.set(g.x, p.y + o.tgtUp, g.z); camera.position.set(...best); controls.update(); return;
    }
    controls._d.theta = controls._d.phi = 0; controls.target.set(p.x + fx * o.tgtFwd, p.y + o.tgtUp, p.z + fz * o.tgtFwd);
    camera.position.set(p.x + fx * o.fwd * wide + p.nx * sd, p.y + up * wide, p.z + fz * o.fwd * wide + p.nz * sd);
    controls.update();
  }
  document.getElementById('cam-group').querySelectorAll('button[data-cam]').forEach(btn => {
    btn.addEventListener('click', () => {
      document.getElementById('cam-group').querySelectorAll('button').forEach(b => b.classList.remove('active'));
      btn.classList.add('active'); snapCam(btn.dataset.cam);
    });
  });

  // German Tram Livery Swatches
  const cGrp = document.getElementById('color-group');
  [
    { name: 'ライトライン イエロー', hex: '#f8b800' },
    { name: 'ブルー', hex: '#0055a4' },
    { name: 'ティール', hex: '#008c95' },
    { name: 'レッド', hex: '#c8102e' },
    { name: 'ホワイト', hex: '#eef2f6' }
  ].forEach((lv, i) => {
    const b = document.createElement('button'); b.type = 'button';
    b.className = 'swatch' + (i === 0 ? ' active' : '');
    b.style.background = lv.hex; b.title = lv.name;
    b.addEventListener('click', () => {
      germanPaintMat.color.set(lv.hex).convertSRGBToLinear();
      cGrp.querySelectorAll('.swatch').forEach(x => x.classList.remove('active')); b.classList.add('active');
    });
    cGrp.appendChild(b);
  });

  // Keyboard bindings (W/S = Mascon Power, ArrowUp/ArrowDown or J/K = Brake Lever, Space = EB)
  window.addEventListener('keydown', e => {
    if (e.key === 'ArrowUp' || e.key === 'w' || e.key === 'W') setNotch(getNotch() - 1);      // Up = Brake
    else if (e.key === 'ArrowDown' || e.key === 's' || e.key === 'S') setNotch(getNotch() + 1); // Down = Accel
    else if (e.key === ' ') { e.preventDefault(); setNotch(-5); }                                // Space = EB
    else if (e.key === 'd' || e.key === 'D') toggleDoors();
    else if ((e.key === 'h' || e.key === 'H') && !e.repeat) horn();
  });

  function resize() {
    const w = viewport.clientWidth || window.innerWidth, h = viewport.clientHeight || window.innerHeight;
    applyTier(Q.tier); camera.aspect = w / h; camera.updateProjectionMatrix();
  }
  window.addEventListener('resize', resize);
  { let w0 = 0, h0 = 0, tm = 0; const chk = () => { clearTimeout(tm); tm = setTimeout(() => { const w = viewport.clientWidth, h = viewport.clientHeight; if (w && h && (w !== w0 || h !== h0)) { w0 = w; h0 = h; resize(); } }, 60); }; if (window.ResizeObserver) new ResizeObserver(chk).observe(viewport); if (window.visualViewport) visualViewport.addEventListener('resize', chk); }
  Q.tier = Q.mode === 'auto' ? autoTier() : Q.mode; resize(); setEnv('rain'); updateLeversUI();
  // 交差点の出来事（車の進入・歩行者の信号無視・接触の処理）。まとめ描きの台数を決める seal の前に用意する
  const INC = window.LRT_INCIDENT_SCENE({ T, GAME, walking: () => WALK.on, XC, SUI, AU, CARS, signals, trafficCars, STATIONS, TRAM_HALF, LIMIT_ZONES, sampleRoute, crossPath, onPath, scene, camera, walker, walkPose, crewStand: p => crewStand(p), updateLeversUI, showBanner, penalty,
    makeCar: (kind, hex) => { if (FLEET) return FLEET.add('Car_' + kind, hex, scene); const g = new T.Group(), b = new Batch(); carInto(b, ID, hex, kind, 0); b.build(g); scene.add(g); return g; } });
  if (FLEET) FLEET.seal();
  for (let i = 0, n = -1; chunks.size !== n; i++) { n = chunks.size; await BOOT.step(0.72 + 0.045 * Math.min(i, 5), '宇都宮の街をつくっています'); updateChunks(GAME.sHero, 1); }
  heroTrain.placeAt(GAME.sHero, GAME.dir); oppTrain.placeAt(GAME.sOpp, -1);
  snapCam('chase');

  // =========================================================================
  // 8c. 実際に乗って録音した音（走行音・ドア・放送・メロディー）
  // =========================================================================
  const SND = { said: '', beepAt: 0 }, sndPlay = AU.clip, sndHush = AU.hush;
  // ドア：開＝チャイムと到着放送、閉＝チャイム→閉まる音→「発車します」
  function sndDoor(open) {
    sndHush(); const i = GAME.targetIdx - E0, home = GAME.route === 'east', up = GAME.dir < 0 && home, now = AU.now(); if (!AU.doorRec(open, DOOR_LAG[+open])) AU.door(open, 1, DOOR_LAG[+open]);
    if (!AU.buf) { AU.bell(open); return; } // 録音がまだ読めていないとき
    if (open) {
      // 到着：チャイム→「○○です」。宇都宮駅東口と行き先は実際の車内放送
      let d; if (i === 0 && up) d = sndPlay('arr0', 0, 1, true);
      else { d = sndPlay('chime', 0, 1, true); if (GAME.phase === 'STOPPED') { d += 0.15;
        d += sndPlay(i < 0 ? 'n' + STATIONS[GAME.targetIdx].code : 'n' + i, d, 1, true); /* 西側は停留場番号で引く */ if (up) { d += 0.8; d += sndPlay('dest', d, 1, true); } } }
      SND.beepAt = now + Math.max(4.45, d + 0.6);
    } else { sndPlay('chime', 0, 1, true); sndPlay('dep', 2.9, 1, true); SND.said = ''; }
  }
  const CURV = () => Math.abs(sampleRoute(GAME.sHero + 2).heading - sampleRoute(GAME.sHero - 2).heading) / 4;
  function sndStep() {
    if (!AU.ready) return; const s = GAME.sHero, v = GAME.speed, on = soundEnabled, now = AU.now();
    AU.step({ v, s, pwr: GAME.pwr, brk: GAME.brk, over: GAME.over, doors: GAME.doorsOpen, walk: WALK.on, curve: CURV(), wet: WET.uWet.value > 0, hollow: deckY(s) > 1.5 });
    if (!AU.buf) return;
    if (GAME.doorsOpen && on && !WALK.on && now > SND.beepAt) { sndPlay('beep', 0, 0.8); SND.beepAt = now + 4.05; }
    // 発車して速度が乗ったら次の停留場の放送
    const key = GAME.targetIdx + '|' + GAME.dir, d = (STATIONS[GAME.targetIdx].s - GAME.sHero) * GAME.dir;
    if (on && !WALK.on && GAME.phase === 'DRIVING' && SND.said !== key && v > 3.5 && now > AU.busy + 0.4 && d > 60) { SND.said = key; const i = GAME.targetIdx - E0; if (i < 0) { const end = GAME.targetIdx === 0; sndPlay(end ? 'mel' : 'ding', 0, 1, true); sndPlay('s' + STATIONS[GAME.targetIdx].code, end ? 8.9 : 2, 1, true); return; } sndPlay(i === 18 ? 'mel' : 'ding', 0, 1, true); let t = i === 18 ? 8.9 : 2; t += sndPlay('s' + i, t, 1, true); if (i === 0 && GAME.targetIdx === (GAME.dir > 0 ? GAME.hi : GAME.lo)) { t += 0.8; t += sndPlay('mel', t, 1, true); sndPlay('term', t + 0.3, 1, true); } }
    if (WALK.on && AU.speaking()) sndHush();
  }
  for (const e of ['pointerup', 'touchend', 'keydown']) window.addEventListener(e, () => ensureAudio(), { passive: true });

  // =========================================================================
  // 8d. 対向列車：停留場に止まり、ドアを開けて人が乗り降りしてから発車する
  // =========================================================================
  const OPP = { done: -1, at: -1, t: 0, open: false, prog: 0, prev: null, od: 0, crew: [], doors: null };
  const makeCrew = (n, seed) => Array.from({ length: n }, (_, i) => { const w = walker(i + seed); w.mesh.visible = false; scene.add(w.mesh); return Object.assign(w, { on: i < 4, path: null, u: 0, leg: 0, wait: 0 }); });
  const crewStand = p => { if (p.B) { for (const k in p.B) { p.B[k].rotation.z = 0; if (!/Arm/.test(k)) p.B[k].rotation.set(0, 0, 0); } p.B.Hips.position.y = p.hy; p.B.FArmL.rotation.z = p.B.FArmR.rotation.z = 0.22; return; } for (const k of ['legL', 'legR', 'armL', 'armR', 'kneeL', 'kneeR']) p[k].rotation.z = 0; };
  OPP.crew = makeCrew(6, 40);
  const oppStopS = i => STATIONS[i].sd[-GAME.dir > 0 ? 0 : 1];
  const OPP_NEAR = 200;
  function oppReset() { OPP.done = OPP.at = -1; OPP.t = 0; OPP.open = false; OPP.prog = 0; OPP.set = -1; OPP.crew.forEach(p => { p.mesh.visible = false; p.path = null; }); }
  // ホーム上の点。along=進行方向の位置, out=ドアの線からホーム奥への距離
  function doorPt(sc, od, along, out) { const s = sc + od * along, p = sampleRoute(s, isIsle(sc) ? -od * (1.75 + isleOff(s) - 1.45 - out) : -od * (3.2 + out)); return new T.Vector3(p.x, p.y + 0.33 + 0.17 * railK(s), p.z); }
  const DOOR_AT = TRAIN3 ? [10.45, 3.75, -6.23, -10.45] : [8.4, 2.4, -2.4, -8.4]; // 編成の中心から見たドアの位置（前から）
  // 乗る人：ドアの脇で待って中へ。降りる人：先に出て、ホームを歩いて立ち止まる
  function crewSet(crew, sc, od, seed) {
    const r = rng(seed);
    crew.forEach((p, n) => {
      const a = DOOR_AT[n < 4 ? n : n - 3], q = 0.9 * (n % 2 ? 1 : -1); p.a = a; p.n = n;
      p.path = p.on ? [doorPt(sc, od, a + q, 0.75 + r() * 0.4), doorPt(sc, od, a, 0.55), doorPt(sc, od, a, -0.75)] : [doorPt(sc, od, a, -0.75), doorPt(sc, od, a, 0.6), doorPt(sc, od, a + (n % 2 ? 4.5 : -4.5), 0.75)];
      p.u = 0; p.leg = 0; p.wait = p.on ? 3.2 + r() * 1.4 : 0.9 + r() * 0.5; p.mesh.visible = p.on; p.mesh.position.copy(p.path[0]); walkPose(p, 0); crewStand(p);
      const d = doorPt(sc, od, a, -0.75); p.mesh.rotation.y = Math.atan2(-(d.z - p.path[0].z), d.x - p.path[0].x);
    });
  }
  function crewStep(crew, t, dt) {
    crew.forEach(p => {
      if (!p.path || t < p.wait || p.leg > 1) return;
      const A = p.path[p.leg], B = p.path[p.leg + 1], L = Math.max(0.01, A.distanceTo(B)); p.mesh.visible = true; p.u += 1.15 * dt; const u = Math.min(1, p.u / L);
      p.mesh.position.lerpVectors(A, B, u); p.mesh.rotation.y = Math.atan2(-(B.z - A.z), B.x - A.x); walkPose(p, t * 5.2);
      if (u >= 1) { p.leg++; p.u = 0; if (p.leg > 1) { if (p.on) p.mesh.visible = false; else crewStand(p); } }
    });
  }
  // 速度を決めたあと、位置を進める前に呼ぶ
  function oppStation(dt) {
    const od = -GAME.dir; if (OPP.od !== od || (OPP.prev !== null && Math.abs(GAME.sOpp - OPP.prev) > 20)) { OPP.od = od; oppReset(); }
    if (OPP.at < 0) {
      for (let i = 0; i < STATIONS.length; i++) {
        const d = (oppStopS(i) - GAME.sOpp) * od; if (i === OPP.done || d < -1 || d > OPP_NEAR) continue;
        if (OPP.set !== i) { OPP.set = i; crewSet(OPP.crew, oppStopS(i), od, i * 7 + 3); }
        GAME.vOpp = Math.min(GAME.vOpp, Math.max(0.25, Math.sqrt(2 * 0.9 * Math.max(0, d - 0.05))));
        if (d <= Math.max(0.08, GAME.vOpp * dt)) { GAME.sOpp = oppStopS(i); GAME.vOpp = 0; OPP.at = i; OPP.t = 0; }
      }
    }
    if (OPP.at >= 0) {
      GAME.vOpp = 0; const was = OPP.t, last = OPP.at === (od > 0 ? STATIONS.length - 1 : 0); OPP.t += dt;
      const flip = (o, k) => { OPP.open = o; const far = Math.abs(GAME.sOpp - (WALK.on ? WALK.s : GAME.sHero)); if (AU.buf && soundEnabled && !WALK.on && far < 45 && AU.now() > AU.busy) sndPlay(k, 0, 0.35 * (1 - far / 45)); };
      if (was < 1 && OPP.t >= 1) flip(true, 'chime');
      if (!last && was < 9 && OPP.t >= 9) flip(false, 'chime');
      // 発車：すぐ前の信号が青になるまで停留場で待つ
      if (!last && OPP.t >= 11 && !signals.some(g => (g.isRed || g.isYellow || INC.holdOpp(g.s)) && !(g.only && g.only !== od) && (d => d > -1 && d < 40)((g.s - od * g.half - GAME.sOpp) * od - TRAM_HALF))) { OPP.done = OPP.at; OPP.at = -1; }
    }
    OPP.prog += ((OPP.open ? 1 : 0) - OPP.prog) * Math.min(1, dt * 5.5);
    const a = clamp(OPP.prog / 0.28, 0, 1), b = clamp((OPP.prog - 0.22) / 0.78, 0, 1);
    const sd = OPP.at >= 0 && isIsle(oppStopS(OPP.at)) ? 1 : -1; if (OPP.sd !== sd) { OPP.sd = sd; OPP.doors = oppTrain.doors.filter(d => d.k === (d.mesh.parent.parent === oppTrain.carB ? -sd : sd)); }
    OPP.doors.forEach(d => { d.mesh.position.z = d.cz + (d.oz - d.cz) * a; d.mesh.position.x = d.cx + (d.ox - d.cx) * b; });
    if (OPP.at >= 0) crewStep(OPP.crew, OPP.t - 1, dt);
  }

  // 自分の電車：次の停留場で人が待ち、ドアを開けると実際に止まった位置のドアから乗り降りする
  const OWN = { crew: makeCrew(7, 60), key: '', i: -1, go: false, t: 0 };
  function ownCrew(dt) {
    const dir = GAME.dir, key = i => i + '|' + dir;
    const i = STATIONS.findIndex((st, k) => { const d = (st.s - GAME.sHero) * dir; return d > -6 && d < OPP_NEAR && key(k) !== OWN.key; });
    // 発車したあと次の停留場に近づいたら、そこで待つ人を用意する
    if (i >= 0 && !GAME.doorsOpen) { OWN.key = key(i); OWN.i = i; OWN.go = false; OWN.t = 0; crewSet(OWN.crew, STATIONS[i].s, dir, i * 11 + (dir > 0 ? 5 : 6)); }
    if (OWN.i < 0) return;
    if (GAME.doorsOpen && !OWN.go && GAME.speed < 0.3 && Math.abs(STATIONS[OWN.i].s - GAME.sHero) < 6 && OWN.key === key(OWN.i)) {
      OWN.go = true; OWN.t = 0; const sc = GAME.sHero;
      OWN.crew.forEach((p, n) => { p.wait = p.on ? 3.1 + (n % 3) * 0.35 : 1.35 + (n % 3) * 0.3; if (p.on) { p.path[1] = doorPt(sc, dir, p.a, 0.55); p.path[2] = doorPt(sc, dir, p.a, -0.75); } else p.path = [doorPt(sc, dir, p.a, -0.75), doorPt(sc, dir, p.a, 0.6), doorPt(sc, dir, p.a + (n % 2 ? 4.5 : -4.5), 0.75)]; });
    }
    if (OWN.go) { OWN.t += dt; crewStep(OWN.crew, OWN.t, dt); }
  }
  // まだドアを通っている（これから通る）人がいるか
  const ownBusy = () => GAME.doorsOpen && OWN.go && OWN.t < 12 && OWN.crew.some(p => p.leg < (p.on ? 2 : 1));

  // =========================================================================
  // 8b. 散策モード：電車を止めたまま、沿線を高速でスライドして見て回る
  // =========================================================================
  const WALK = { on: false, s: 30, goal: null, run: 0, v: 0, speed: 100, view: 'left', yaw: 0, pitch: -0.02, lat: -14.4, h: 1.7, held: 0, keep: null, move: 0 };
  const WALK_VIEWS = {
    left:  { name: '左歩道', lat: -14.4, h: 1.7, pitch: 0.02 },
    right: { name: '右歩道', lat: 14.4, h: 1.7, pitch: 0.02 },
    track: { name: '線路', lat: -1.75, h: 2.4, pitch: -0.03 },
    low:   { name: '上空', lat: 0, h: 30, pitch: -0.36 },
    high:  { name: '高空', lat: 0, h: 120, pitch: -0.85 }
  };
  const WALK_SPOTS = [[98, '駅東口の急カーブ'], [1010, '駅東公園'], [OVER.c, '峰立体（国道4号）'], [2690, 'ベルモール'], [3310, '平出高架橋（鬼怒通りと立体交差）'], [3790, '平石車両基地'], [3896, '新4号国道をくぐる'], [4310, '平石中央小学校'], [5210, '鬼怒川橋梁'], [6240, '飛山の谷'], [6633, '飛山城通りの高架'], [7700, '清原工業団地'], [9100, 'グリーンスタジアム'], [10200, '野高谷高架橋'], [11174, 'ゆいの杜の街'], [12720, '芳賀工業団地'], [13434, '芳賀の谷'], [13860, 'かしの森公園'], [14900, '終点の先の道']];
  const W$ = id => document.getElementById(id);
  const lastS = ROUTE_LEN - 5, firstS = WD ? WEND + 6 : 5, wKm = s => `${s < 30 ? '西へ' : ''}${(Math.abs(s - 30) / 1000).toFixed(2)}km`;
  if (WD) WALK_SPOTS.unshift(...[[-9700, '大谷資料館（地下採掘場跡）'], [-9400, '大谷景観公園'], [-9204, '大谷寺'], [-9120, '平和観音'], [-8921, '大谷の休憩所'], [-8500, '大谷石の切り通し'], [-6897, '東北自動車道'], [-3582, '栃木県立美術館'], [-2114, '東武宇都宮駅前の段丘'], [-1645, '二荒山神社'], [-700, '田川を渡る高架橋'], [-419, 'JR宇都宮駅西口'], [-281, 'JR駅 2階コンコース']]);
  {
    W$('walk-ticks').innerHTML = STATIONS.map(st => `<i style="left:${(st.s - firstS) / (lastS - firstS) * 100}%"></i>`).join('');
    W$('walk-jump').innerHTML = '<option value="">駅・見どころへ移動</option><optgroup label="停留場">' + STATIONS.map(st => `<option value="${st.s}">${st.code} ${st.name}</option>`).join('') + '</optgroup><optgroup label="見どころ">' + WALK_SPOTS.map(([s, n]) => `<option value="${s}">${n}</option>`).join('') + '</optgroup>';
    W$('walk-views').innerHTML = Object.entries(WALK_VIEWS).map(([k, v]) => `<button type="button" data-v="${k}" aria-pressed="false">${v.name}</button>`).join('');
    W$('walk-speeds').innerHTML = [30, 100, 300, 1000].map(v => `<button type="button" data-k="${v}" aria-pressed="false">${v}</button>`).join('');
    W$('walk-range').max = lastS; W$('walk-range').min = firstS;
  }
  // 左右の歩道に立てない場所（駅前広場・鬼怒川の堤防）では線路寄りに寄せる
  function walkLat(s, lat) {
    if (Math.abs(lat) < 9) return lat;
    if (s < 0) return s < -8450 ? (lat > 0 ? 13.4 + isleOff(s) : -5.6 - 4 * clamp((-s - 9590) / 40, 0, 1)) : s > -845 && s < -20 ? Math.sign(lat) * (3.7 + 1.15 * hump(s, -318, -306, -256, -244, 1)) : Math.sign(lat) * (14.4 - 6 * clamp((s + 20) / 20, 0, 1));
    const tight = Math.max(1 - smooth(clamp((s - 122) / 40, 0, 1)), hump(s, 4860, 4900, 5530, 5570, 1), hump(s, 3835, 3860, 3930, 3955, 1));
    if (isSide(s)) return lat > 0 ? (s < 8260 ? 15.6 : 8) : s < 8290 ? -8 : -6.7; // 清原は道路のわき
    return Math.sign(lat) * (Math.abs(lat) + (8.4 - Math.abs(lat)) * tight);
  }
  const walkY = (s, lat) => isStreet(s) || s < 119 || Math.abs(lat) < 5 ? surfY(s, lat) : terrainY(s);
  function walkPlace() {
    const s = WALK.s; let i = 0; while (i < STATIONS.length - 1 && STATIONS[i + 1].s <= s) i++;
    const near = STATIONS.find(t => Math.abs(t.s - s) < 25), nx = STATIONS[Math.min(i + 1, STATIONS.length - 1)];
    return near ? near.name : s < STATIONS[0].s ? STATIONS[0].name : STATIONS[i].name + ' 〜 ' + nx.name;
  }
  function walkUI() {
    W$('walk-place').textContent = walkPlace();
    W$('walk-sub').textContent = `${wKm(WALK.s)}地点　${roadName(WALK.s)}`;
    if (!WALK.held) W$('walk-range').value = WALK.goal ?? WALK.s;
    W$('walk-back').setAttribute('aria-pressed', WALK.run < 0); W$('walk-fwd').setAttribute('aria-pressed', WALK.run > 0);
    W$('walk-back').textContent = WALK.run < 0 ? '■ 停止' : '◀ 戻る'; W$('walk-fwd').textContent = WALK.run > 0 ? '■ 停止' : '進む ▶';
  }
  function walkMarks() {
    W$('walk-views').querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', b.dataset.v === WALK.view));
    W$('walk-speeds').querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', +b.dataset.k === WALK.speed));
  }
  function walkGo(s) { WALK.run = 0; WALK.v = 0; WALK.goal = clamp(s, firstS, lastS); }
  function walkView(k) { WALK.view = k; WALK.pitch = WALK_VIEWS[k].pitch; walkMarks(); }
  function walkEnter() {
    if (WALK.on) return;
    WALK.keep = { speed: GAME.speed, pwr: GAME.pwr, brk: GAME.brk };
    GAME.speed = 0; GAME.pwr = 0;
    Object.assign(WALK, { on: true, s: GAME.sHero, goal: null, run: 0, v: 0, yaw: GAME.dir > 0 ? 0 : Math.PI, move: 0 });
    controls._d.theta = controls._d.phi = 0; controls._scale = 1;
    const v = WALK_VIEWS[WALK.view]; WALK.lat = v.lat; WALK.h = v.h; WALK.pitch = v.pitch;
    document.body.classList.add('walk'); fbEl.classList.remove('show'); walkMarks(); walkUI();
  }
  function walkLeave(drive) {
    if (!WALK.on) return;
    WALK.on = false; WALK.move = 0; walkKeys.clear(); document.body.classList.remove('walk');
    controls._d.theta = controls._d.phi = 0; controls._scale = 1;
    if (drive) { // 今いる場所に電車を置いて運転を始める
      GAME.sHero = clamp(WALK.s, SMIN, TRACK_END - 16); GAME.pwr = 0; GAME.brk = 2; GAME.speed = 0; GAME.doorsOpen = false; GAME.atsLocked = false;
      W$('btn-doors').classList.remove('active');
      if (GAME.sHero < STATIONS[GAME.lo].s - 25 || GAME.sHero > STATIONS[GAME.hi].s + 25) useRoute('all'); // 系統の外なら直通にする
      retarget(); GAME.done = {}; GAME.phase = 'DRIVING'; resetApproach(); updateLeversUI(); INC.begin();
      W$('mission-status').textContent = 'レバーを下に下げて発車！';
    } else Object.assign(GAME, WALK.keep);
    GAME.over = false; GAME.sOpp = GAME.sHero + GAME.dir * 700;
    updateChunks(GAME.sHero, 99); snapCam(GAME.camMode); resetFollow();
  }
  // 毎フレーム：位置を進めてカメラを置く
  function walkStep(dt) {
    const key = (walkKeys.has('f') ? 1 : 0) - (walkKeys.has('b') ? 1 : 0), face = Math.cos(WALK.yaw) >= 0 ? 1 : -1;
    const want = (key ? key * face : WALK.run) * WALK.speed / 3.6;
    if (key || controls._scale !== 1) WALK.goal = null;
    if (WALK.goal !== null) { // スライダー・ジャンプ：滑るように追いつく
      const d = WALK.goal - WALK.s; WALK.s += Math.sign(d) * Math.min(Math.abs(d), Math.max(4, Math.min(3200, Math.abs(d) * 5)) * dt);
      if (Math.abs(WALK.goal - WALK.s) < 0.05) WALK.goal = null;
    } else {
      WALK.v += (want - WALK.v) * Math.min(1, dt * 5); if (Math.abs(WALK.v) < 0.02 && !want) WALK.v = 0;
      // ホイール・ピンチでも前後に動く
      WALK.s += WALK.v * dt - Math.log(controls._scale) * 90 * face;
    }
    controls._scale = 1;
    if (WALK.s <= firstS || WALK.s >= lastS) { WALK.s = clamp(WALK.s, firstS, lastS); WALK.run = 0; WALK.v = 0; }
    // 見回し
    WALK.yaw += controls._d.theta * 0.3; WALK.pitch = clamp(WALK.pitch - controls._d.phi * 0.22, -1.5, 1.1);
    controls._d.theta *= Math.pow(0.001, dt); controls._d.phi *= Math.pow(0.001, dt);
    controls._d.theta *= 0.7; controls._d.phi *= 0.7;
    const V = WALK_VIEWS[WALK.view], q = Math.min(1, dt * 5); WALK.lat += (V.lat - WALK.lat) * q; WALK.h += (V.h - WALK.h) * q;
    const lat = walkLat(WALK.s, WALK.lat), p = sampleRoute(WALK.s, lat), a = p.heading + WALK.yaw, cp = Math.cos(WALK.pitch);
    camera.position.set(p.x, walkY(WALK.s, lat) + WALK.h, p.z);
    controls.target.set(p.x + Math.cos(a) * cp * 10, camera.position.y + Math.sin(WALK.pitch) * 10, p.z - Math.sin(a) * cp * 10);
    camera.lookAt(controls.target);
    walkUI();
  }
  const walkKeys = new Set();
  W$('btn-walk').addEventListener('click', walkEnter);
  W$('walk-more').addEventListener('click', () => { const p = W$('walk-panel').classList.toggle('open'); W$('walk-more').setAttribute('aria-expanded', p); W$('walk-more').textContent = p ? 'たたむ' : 'メニュー'; });
  W$('walk-exit').addEventListener('click', () => walkLeave(false));
  W$('walk-drive').addEventListener('click', () => walkLeave(true));
  const runBtn = d => () => { WALK.goal = null; WALK.run = WALK.run === d ? 0 : d; };
  W$('walk-fwd').addEventListener('click', runBtn(1)); W$('walk-back').addEventListener('click', runBtn(-1));
  W$('walk-prev').addEventListener('click', () => { const at = WALK.goal ?? WALK.s; walkGo([...STATIONS].reverse().find(t => t.s < at - 8)?.s ?? STATIONS[0].s); });
  W$('walk-next').addEventListener('click', () => { const at = WALK.goal ?? WALK.s; walkGo(STATIONS.find(t => t.s > at + 8)?.s ?? STATIONS[STATIONS.length - 1].s); });
  W$('walk-jump').addEventListener('change', e => { if (e.target.value) walkGo(+e.target.value); e.target.value = ''; e.target.blur(); });
  W$('walk-turn').addEventListener('click', () => { WALK.yaw += Math.PI; });
  W$('walk-views').addEventListener('click', e => { const b = e.target.closest('button'); if (b) walkView(b.dataset.v); });
  W$('walk-speeds').addEventListener('click', e => { const b = e.target.closest('button'); if (b) { WALK.speed = +b.dataset.k; walkMarks(); } });
  {
    const R = W$('walk-range');
    R.addEventListener('pointerdown', () => { WALK.held = 1; }); for (const n of ['pointerup', 'pointercancel', 'blur']) R.addEventListener(n, () => { WALK.held = 0; });
    R.addEventListener('input', () => walkGo(+R.value));
  }
  W$('walk-copy').addEventListener('click', async () => {
    const y = ((WALK.yaw % 6.2832) + 6.2832) % 6.2832, dirs = ['芳賀方面', '芳賀に向かって左', '宇都宮駅方面', '芳賀に向かって右'][Math.round(y / (Math.PI / 2)) % 4];
    const txt = `【散策地点】${walkPlace()}（${wKm(WALK.s)}・${roadName(WALK.s)}）視点:${WALK_VIEWS[WALK.view].name} 向き:${dirs}`, B = W$('walk-copy');
    try { await navigator.clipboard.writeText(txt); B.textContent = 'コピーしました'; } catch { W$('walk-text').value = txt; W$('walk-text').hidden = false; W$('walk-text').select(); B.textContent = '下の文を選んでコピー'; }
    setTimeout(() => { B.textContent = '場所をコピー'; }, 2500);
  });
  // 運転用のキー操作より先に受け取る
  const WK = { ArrowUp: 'f', w: 'f', W: 'f', ArrowDown: 'b', s: 'b', S: 'b' };
  window.addEventListener('keydown', e => {
    if (!WALK.on) return;
    if (e.key !== 'Escape' && /INPUT|SELECT|TEXTAREA/.test(e.target.tagName)) { e.stopImmediatePropagation(); return; }
    if (WK[e.key]) { walkKeys.add(WK[e.key]); e.preventDefault(); }
    else if (e.key === 'ArrowLeft' || e.key === 'a') { controls._d.theta += 0.12; e.preventDefault(); }
    else if (e.key === 'ArrowRight' || e.key === 'd') { controls._d.theta -= 0.12; e.preventDefault(); }
    else if (e.key === 'Escape') walkLeave(false);
    e.stopImmediatePropagation();
  }, true);
  window.addEventListener('keyup', e => { if (WK[e.key]) walkKeys.delete(WK[e.key]); });
  window.addEventListener('blur', () => { walkKeys.clear(); WALK.held = 0; });

  // =========================================================================
  // 9. MAIN SIMULATION LOOP
  // =========================================================================
  await BOOT.step(0.97, '出発準備中');
  // =========================================================================
  // 8e. 運転台の計器・レバー、水面、遠景を毎フレーム動かす
  // =========================================================================
  let meterAt = -9, levA = 0;
  // 計器の台紙：1=丸い速度計 2=車両状態 3=制御段と保安 4=停留場案内（タッチパネル）
  const dialFace = (() => {
    const [c, x] = makeCanvas(512, 512); x.fillStyle = '#0b0d0f'; x.fillRect(0, 0, 512, 512); x.translate(256, 256); x.strokeStyle = '#e9eef1'; x.fillStyle = '#eef3f6'; x.textAlign = 'center'; x.textBaseline = 'middle';
    for (let v = 0; v <= 80; v += 2) { const a = (-225 + v * 270 / 80) * Math.PI / 180, big = v % 10 === 0; x.lineWidth = big ? 8 : 4; x.beginPath(); x.moveTo(Math.cos(a) * 236, Math.sin(a) * 236); x.lineTo(Math.cos(a) * (big ? 200 : 214), Math.sin(a) * (big ? 200 : 214)); x.stroke(); if (big) { x.font = '700 44px "Segoe UI",Arial,sans-serif'; x.fillText(v, Math.cos(a) * 160, Math.sin(a) * 160); } }
    x.font = '600 34px "Segoe UI",Arial,sans-serif'; x.fillText('km/h', 0, 92); x.strokeStyle = '#e8261c'; x.lineWidth = 10; x.beginPath(); x.arc(0, 0, 232, (-225 + 70 * 3.375) * Math.PI / 180, (-225 + 80 * 3.375) * Math.PI / 180); x.stroke(); return c;
  })();
  const gradeEl = document.getElementById('grade-val'), gradeTxt = () => { const g = Math.round(GAME.grade * 1000); return (g > 0 ? '+' : '') + (g || 0) + '‰'; };
  function drawMeter() {
    const [c, x] = meterCv, n = getNotch(), kmh = GAME.speed * 3.6, st = STATIONS[GAME.targetIdx], d = Math.round((st.s - GAME.sHero) * GAME.dir);
    const F = (w, z) => { x.font = `${w} ${z}px ${JP}`; }, fit = (s, X, Y, w) => { x.fillText(s, X, Y, w); };
    x.textBaseline = 'middle'; x.drawImage(dialFace, 0, 0);
    { x.save(); x.translate(256, 256); x.rotate((-225 + lineCap(GAME.sHero) * 3.375) * Math.PI / 180); x.fillStyle = '#ffd23c'; x.beginPath(); x.moveTo(204, 0); x.lineTo(238, -15); x.lineTo(238, 15); x.fill(); x.restore(); }
    { const a = (-225 + Math.min(80, kmh) * 3.375) * Math.PI / 180; x.save(); x.translate(256, 256); x.rotate(a); x.fillStyle = '#ff7a1a'; x.beginPath(); x.moveTo(-46, -9); x.lineTo(206, -3); x.lineTo(206, 3); x.lineTo(-46, 9); x.fill(); x.fillStyle = '#202428'; x.beginPath(); x.arc(0, 0, 26, 0, 7); x.fill(); x.restore(); }
    // 車両状態
    x.fillStyle = '#071019'; x.fillRect(512, 0, 512, 512); x.fillStyle = '#123049'; x.fillRect(512, 0, 512, 44); x.fillStyle = '#123049'; x.fillRect(512, 256, 512, 44); x.fillStyle = '#d9e8f3'; x.textAlign = 'left'; F(700, 28); x.fillText('車両状態', 530, 23); x.fillText('ドア', 530, 279);
    F(700, 34); [['架線電圧', `${745 + Math.round(Math.sin(performance.now() / 900) * 6) - GAME.pwr * 9} V`, '#e8f2fa'], ['ブレーキ', GAME.brk ? (GAME.brk === 5 ? '非常' : 'B' + GAME.brk) : '緩解', GAME.brk ? '#ffc93c' : '#5fe08c'], ['勾配', gradeTxt(), Math.abs(GAME.grade) < 0.02 ? '#e8f2fa' : '#ffc93c']].forEach(([k, v, h], i) => { x.fillStyle = '#8fa6b8'; x.fillText(k, 532, 84 + i * 62); x.fillStyle = h; x.fillText(v, 780, 84 + i * 62); });
    { const o = GAME.doorsOpen, y = 348; x.fillStyle = '#c9d6df'; for (const [X, w] of [[536, 142], [690, 156], [858, 142]]) x.fillRect(X, y, w, 74); x.fillStyle = '#071019'; for (const X of [560, 620, 716, 770, 886, 944]) x.fillRect(X, y + 14, 34, 26); x.fillStyle = o ? '#ff5a3c' : '#35d98a'; for (const X of [596, 726, 880, 960]) x.fillRect(X, y - 16, 28, 12); F(800, 40); x.fillStyle = o ? '#ff6a4a' : '#5fe08c'; x.fillText(o ? '扉 開' : '全扉 閉', 536, 468); }
    // 制御段（下の左1/4だけを画面に使う）
    x.fillStyle = '#061018'; x.fillRect(1024, 256, 512, 256); for (let i = 0; i < 9; i++) { const v = 4 - i, on = v < 0 ? n <= v : v > 0 ? n >= v : n === 0, Y = 268 + i * 26; x.fillStyle = on ? (v < 0 ? '#ffc93c' : v > 0 ? '#45d67e' : '#fff') : '#1b2a38'; x.fillRect(1130, Y, 130, 20); F(700, 20); x.fillStyle = '#b9c9d6'; x.fillText(v > 0 ? 'P' + v : v < 0 ? 'B' + -v : 'N', 1080, Y + 11); }
    // 停留場案内
    let g = null, gd = 1e9; signals.forEach(q => { if (q.only && q.only !== GAME.dir) return; const e = (q.s - GAME.dir * q.half - GAME.sHero) * GAME.dir - TRAM_HALF; if (e > -6 && e < gd) { gd = e; g = q; } });
    x.fillStyle = '#dfe7ec'; x.fillRect(1536, 0, 512, 512); x.fillStyle = '#17181b'; x.fillRect(1536, 0, 512, 78); x.fillStyle = '#f7c600'; x.fillRect(1536, 78, 512, 8); x.fillStyle = '#fff'; F(700, 40); fit(endName() + ' 行', 1552, 40, 480);
    x.fillStyle = '#4b5a66'; F(700, 36); x.fillText('次は', 1556, 122); x.fillStyle = '#101418'; F(800, 66); fit(`${st.code || ''} ${st.name}`, 1556, 186, 470); F(800, 76); x.fillStyle = '#0d5cab'; x.textAlign = 'right'; x.fillText(`${d} m`, 2030, 282);
    x.textAlign = 'left'; F(700, 36); x.fillStyle = '#4b5a66'; x.fillText('信号', 1556, 284); { const near = g && gd < 280, go = near && g.ph === 'A'; if (near && g.lrt && go) { x.fillStyle = '#14181c'; x.beginPath(); x.arc(1690, 284, 36, 0, 7); x.fill(); x.fillStyle = '#ffc21a'; x.beginPath(); for (const [a, b] of [[0, -28], [24, -2], [9, -2], [9, 26], [-9, 26], [-9, -2], [-24, -2]]) x.lineTo(1690 + a, 284 + b); x.fill(); } else { x.fillStyle = !near ? '#9aa7b1' : g.isRed ? '#e8261c' : g.isYellow ? (g.lrt ? '#3d464e' : '#f0a800') : '#12a865'; x.beginPath(); x.arc(1690, 284, 32, 0, 7); x.fill(); } x.fillStyle = !near ? '#6c7780' : go ? '#0f7a48' : '#c4201a'; F(800, 34); x.fillText(!near ? '先なし' : go ? '進行' : g.isRed ? '停止' : '注意', 1734, 284); }
    ['運行', '放送', '運賃', '表示'].forEach((s, i) => { x.fillStyle = i ? '#fff' : '#0d5cab'; x.fillRect(1550 + i * 123, 376, 114, 108); x.fillStyle = i ? '#1b2a38' : '#fff'; F(700, 38); x.textAlign = 'center'; x.fillText(s, 1607 + i * 123, 430); });
    meterMat.map.needsUpdate = true;
  }
  // 運転台のカメラ画面：車外の後方確認・車内・側面を順ぐりに小さく描く（高画質のときだけ）
  const mCam = new T.PerspectiveCamera(58, 1.9, 0.3, 260), camP = new T.Vector3(), camT = new T.Vector3(); mCam.layers.enable(1); let camN = 0, camAt = -9;
  const CAMV = [[[1.95, 3.1, -1.52], [-14, 1.0, -2.6], 1], [[1.95, 3.1, 1.52], [-14, 1.0, 2.6], 1], [[3.6, 2.7, -1.35], [14, 0.2, -4.5], 1], [[1.2, 2.9, 0], [-8, 1.2, 0.1], 0]];
  function cabCams(t) {
    if (!TRAIN3 || Q.tier !== 'high' || GAME.camMode !== 'cab' || WALK.on || t - camAt < 0.09) return; camAt = t;
    const i = camN++ % 4, [p, q] = CAMV[i], M = heroTrain.carA.matrixWorld; mCam.position.copy(camP.set(...p).applyMatrix4(M)); mCam.lookAt(camT.set(...q).applyMatrix4(M)); mCam.updateMatrixWorld();
    const on = WET.uReflOn.value, au = renderer.shadowMap.autoUpdate, tm = renderer.toneMapping, c = Math.floor(GAME.sHero / CH), hid = []; WET.uReflOn.value = 0; renderer.shadowMap.autoUpdate = false; renderer.toneMapping = T.ACESFilmicToneMapping;
    for (const [k, g] of chunks) if (Math.abs(k - c) > 1 && g.visible) { g.visible = false; hid.push(g); }
    camMat.map = blackTex; camRT.viewport.set(i % 2 * 256, (1 - (i >> 1)) * 256, 256, 256); camRT.scissor.copy(camRT.viewport); camRT.scissorTest = true; renderer.setRenderTarget(camRT); renderer.render(scene, mCam); renderer.setRenderTarget(null);
    camMat.map = camRT.texture; hid.forEach(g => { g.visible = true; }); WET.uReflOn.value = on; renderer.shadowMap.autoUpdate = au; renderer.toneMapping = tm;
  }
  function animateScenery(t, dt, pF) {
    waterU.value = t; ranges.position.set(pF.x, pF.y, pF.z);
    if (mascon) { const n = getNotch(); levA += (n * (n > 0 ? 0.11 : 0.09) - levA) * Math.min(1, dt * 14); mascon.rotation.z = levA; }
    if (TRAIN3 && t - meterAt > (GAME.camMode === 'cab' && !WALK.on ? 0.1 : 2)) { meterAt = t; drawMeter(); }
    cabCams(t);
  }
  // 動作確認用（URL に ?debug を付けたときだけ）
  if (/[?&]debug\b/.test(location.search)) window.__LRT = { GAME, OWN, WALK, heroTrain, oppTrain, renderer, scene, camera, controls, snapCam, setEnv, SIGT, XROAD, projS, RO, unpack, XC, turnPath, crossPath, PLAT, BAY, phaseAt, setDir: d => { if (GAME.dir !== d) document.getElementById('btn-dir').click(); }, startRoute, useRoute, gradeAt, MAT, railUp, surfY, isStreet, isleOff, edgeOut, overTrack, WD, WEST, WESTG, railY, terrainY, deckY, E0, walkGo, walkView, walkEnter, walkLeave, setNotch, toggleDoors, signals, trafficCars, chunks, Q, STATIONS, INC, ENV, applyTier, T, sampleRoute, poleLat, nearCross, nearX, ROUTE_LEN, LIMIT_ZONES, lineCap, get ready() { return BOOT.done; } };
  let last = null; // 追従カメラの前回位置。?route= で開くと下の startRoute がすぐ使うので、先に用意する
  // 路線の選択：起動したときと、右上の「路線」ボタンで開く。URL の ?route=west|all|east（&rev=1 で逆向き）でも選べる
  {
    const M = document.getElementById('route-menu'), open = v => { M.hidden = !v; }, q = new URLSearchParams(location.search), k = q.get('route');
    M.addEventListener('click', e => { const b = e.target.closest('[data-route]'); if (b) { ensureAudio(); open(false); startRoute(b.dataset.route, b.dataset.rev === '1'); } else if (e.target.closest('#route-close')) open(false); });
    document.getElementById('btn-route').addEventListener('click', () => { if (INC.locked) return; if (GAME.speed > 0.3) { showBanner('停車確認', '停車してから路線を選んでください', '#f59e0b'); return; } open(true); });
    if (!WD) document.getElementById('btn-route').hidden = true; useRoute('east'); INC.begin();
    if (WD && ROUTES[k]) startRoute(k, q.get('rev') === '1'); else if (WD && !q.has('debug')) open(true);
  }
  const clock = new T.Clock(); let frames = 0;
  function resetFollow() { last = null; }
  const stopMark = new T.Group(); scene.add(stopMark);
  { const m = new T.Mesh(new T.PlaneGeometry(0.7, 2.7), new T.MeshBasicMaterial({ color: 0x18e07a, transparent: true, opacity: 0.4, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -5, polygonOffsetUnits: -5 })); m.rotation.x = -Math.PI / 2; stopMark.add(m); }
  renderer.setAnimationLoop(() => {
    const rawDt = Math.min(clock.getDelta(), 0.25), dt = Math.min(rawDt, 0.05);
    const t = clock.elapsedTime;

    // Real-scale 1:1 physics (m/s & m/s^2)
    const capKmh = lineCap(GAME.sHero), powerAccel = traction(GAME.pwr, GAME.speed, capKmh / 3.6);
    const brakeDecel = INC.locked ? INC.decel : GAME.brk === 5 ? 4.8 : GAME.brk * 0.80;
    // 坂：重力の線路方向の成分。上りで減速、下りで加速する
    const gr = gradeAt(GAME.sHero) * GAME.dir, slope = -GRAV * gr / Math.hypot(1, gr); GAME.grade += (gr - GAME.grade) * Math.min(1, dt * 6);
    const still = GAME.speed < 0.02, held = GAME.doorsOpen || GAME.doorProg > 0.01 || GAME.brk > 0 || (GAME.phase !== 'DRIVING' && !GAME.pwr);
    let netAccel = (GAME.over ? 0 : powerAccel) - Math.max(brakeDecel, GAME.over ? 1.9 : 0) - drag(GAME.speed) + slope;
    // 転動防止：停車中はドア・ブレーキ・ホームで保持し、上り坂で力が足りなくても後ろへは下がらない。下り坂は 6‰ を超えると自然に動き出す
    if (still && (held || netAccel < 0.06)) { GAME.speed = 0; netAccel = 0; }
    GAME.speed = clamp(GAME.speed + netAccel * dt, 0, MAX_SPEED);

    GAME.sHero = clamp(GAME.sHero + GAME.dir * GAME.speed * dt, SMIN, TRACK_END - 16); if ((GAME.sHero <= SMIN && GAME.dir < 0) || (GAME.sHero >= TRACK_END - 16 && GAME.dir > 0)) GAME.speed = 0;
    if (WALK.on) walkStep(rawDt);
    const FS = WALK.on ? WALK.s : GAME.sHero;
    // 対向列車：急カーブでは制限速度まで落とす。終端で消えたら前方遠くに再登場
    const vCruise = (() => { // 区間の上限の約95%。先のカーブや低い区間へは、手前から無理のない減速で合わせる
      const o = -GAME.dir, S = GAME.sOpp; let v = lineCap(S) / 3.6 * 0.945;
      const near = (a, b, to) => { const d = o > 0 ? a - S : S - b, past = o > 0 ? S - b : a - S; if (past < 45 && d < 260) v = Math.min(v, Math.sqrt(to * to + 2 * 0.9 * Math.max(0, d - 45))); };
      LIMIT_ZONES.forEach(z => near(z.s0, z.s1, z.kmh / 3.6 * 0.9)); LINE_ZONES.forEach(z => { if (z[2] < TOP_KMH) near(z[0], z[1], z[2] / 3.6 * 0.945); }); return v;
    })();
    GAME.vOpp = (GAME.vOpp ?? 10.5) + clamp(vCruise - (GAME.vOpp ?? 10.5), -1.6 * dt, 0.8 * dt);
    // 対向列車も信号を守る：赤は必ず停止線の手前で止まり、黄は無理なく止まれるときだけ止まる
    const od = -GAME.dir; GAME.oppHold = false;
    for (const g of signals) {
      const hold = INC.holdOpp(g.s); if (!(g.isRed || g.isYellow || hold) || (g.only && g.only !== od)) continue;
      const d = (g.s - od * g.half - GAME.sOpp) * od - TRAM_HALF - 1.2; if (d < -1 || d > 170) continue;
      const v = GAME.vOpp, lim = d < 0.3 ? 0 : Math.sqrt(2 * 1.2 * d);
      if (v > lim && (g.isRed || v * v <= 2 * 1.35 * Math.max(d, 0.01))) { GAME.vOpp = lim; GAME.oppHold = true; }
    }
    oppStation(dt); ownCrew(dt);
    GAME.sOpp -= GAME.dir * GAME.vOpp * dt; OPP.prev = GAME.sOpp;
    if ((FS - GAME.sOpp) * GAME.dir > 300 || GAME.sOpp < SMIN + 14 || GAME.sOpp > TRACK_END - 20) {
      const ns = FS + GAME.dir * 850; GAME.oppOn = ns > SMIN + 184 && ns < TRACK_END - 60;
      GAME.sOpp = GAME.oppOn ? ns : FS + GAME.dir * 400;
    }
    oppTrain.show(GAME.oppOn !== false);

    const pHero = heroTrain.placeAt(GAME.sHero, GAME.dir);
    const pOpp  = oppTrain.placeAt(clamp(GAME.sOpp, SMIN, TRACK_END - 16), -GAME.dir);
    updateChunks(FS, WALK.on ? 2 : 1);
    const pF = WALK.on ? sampleRoute(FS) : pHero;

    // Keep ground plane & sky dome centered around player train across the 14.5 km real world
    ground.position.x = pF.x;
    ground.position.z = pF.z; ground.position.y = SLOPES.some(([p, q], i) => FS > p - 1100 && FS < q + 1100) ? (FS > 9000 ? HILL[4] : DALE[4]) - 0.5 : FS < -640 ? Math.min(terrainY(FS), terrainY(FS - 700), terrainY(Math.min(-660, FS + 700))) - 4 : -0.34;
    groundTex.offset.set((pF.x / 10) % 1, (-pF.z / 10) % 1);
    skyDome.position.x = pF.x;
    skyDome.position.z = pF.z;

    sndStep();

    // Camera follow
    // 列車の向きの変化に合わせてカメラも回す（90度カーブでも追従）
    if (WALK.on) { /* walkStepでカメラを配置済み */ } else if (GAME.camMode === 'cab') {
      cabLook.yaw = clamp(cabLook.yaw - controls._d.theta * 0.5, -1.9, 1.9); cabLook.pitch = clamp(cabLook.pitch + controls._d.phi * 0.25, -0.35, 0.35);
      controls._d.theta = controls._d.phi = 0; controls._scale = 1;
      if (!controls._drag) { const q = Math.pow(0.12, dt); cabLook.yaw *= q; cabLook.pitch *= q; }
      cabCam();
    } else if (last) {
      const lead = sampleRoute(GAME.sHero + GAME.dir * 5).heading, a = lead - last.h, c = Math.cos(a), s = Math.sin(a);
      for (const v of [camera.position, controls.target]) {
        const ox = v.x - last.x, oz2 = v.z - last.z;
        v.set(pHero.x + ox * c + oz2 * s, v.y + pHero.y - last.y, pHero.z - ox * s + oz2 * c);
      }
    }
    last = { x: pHero.x, y: pHero.y, z: pHero.z, h: sampleRoute(GAME.sHero + GAME.dir * 5).heading };
    // 影のちらつきを抑えるため、光源を影テクセル単位で動かす
    const la = WALK.on ? Math.cos(WALK.yaw) * (WALK.h > 60 ? 40 : 24) : GAME.dir * 14, fx = pF.x + Math.cos(pF.heading) * la, fz = pF.z - Math.sin(pF.heading) * la;
    keyLight.target.position.set(Math.round(fx * 2) / 2, pF.y, Math.round(fz * 2) / 2);
    keyLight.position.copy(keyLight.target.position).addScaledVector(dir, 170);

    // Wheels & Doors
    heroTrain.wheels.forEach(w => { w.rotation.z -= (GAME.speed / 0.3) * dt; });
    oppTrain.wheels.forEach(w => { w.rotation.z -= (GAME.vOpp / 0.3) * dt; });
    if (GAME.doorWait > 0) GAME.doorWait -= dt; else { const k = +GAME.doorsOpen, q = dt / DOOR_RUN[k]; GAME.doorProg = clamp(GAME.doorProg + (k ? q : -q), 0, 1); }
    const popT = smooth(clamp(GAME.doorProg / 0.24, 0, 1)); // 外へ押し出してから横へすべる
    const slideT = smooth(clamp((GAME.doorProg - 0.16) / 0.84, 0, 1));
    const doorSide = isIsle(GAME.sHero) ? 1 : -1; // ホームは進行方向の左側（終点の大谷資料館だけは島式で右側）
    heroTrain.doors.forEach(d => {
      if (d.k !== (d.mesh.parent.parent === heroTrain.carB ? -doorSide : doorSide)) return;
      d.mesh.position.z = d.cz + (d.oz - d.cz) * popT;
      d.mesh.position.x = d.cx + (d.ox - d.cx) * slideT;
    });

    // Release ATS lock once train is completely stopped
    if (GAME.atsLocked && GAME.speed < 0.05) {
      GAME.atsLocked = false;
      showBanner('ATS解除', '進行の信号と制限30km/hを確認して発車', '#38bdf8');
    }

    // Traffic Signals, Mandatory Red Stop (ATS EB), and 30 km/h Intersection Speed Limit
    const kmh = GAME.speed * 3.6;
    let nearestSig = null, nearestSigDist = Infinity;
    signals.forEach(sg => {
      const [ph, , rem] = phaseAt(sg, t); // A=進行 B=止まれる速さなら止まる（電車の矢印は消灯） それ以外=停止
      sg.ph = ph; sg.phaseRem = rem; sg.rem = phaseAt(sg, t)[1]; sg.isYellow = ph === 'B'; sg.isRed = ph > 'B'; sg.carGo = ph === 'A'; paintSignal(sg, t);

      if (sg.only && sg.only !== GAME.dir) return;
      // 先頭から停止線までの距離
      const dAhead = (sg.s - GAME.dir * sg.half - GAME.sHero) * GAME.dir - TRAM_HALF;
      const inX = sg.cross && dAhead < 2 && dAhead > -(sg.half * 2 + TRAM_HALF * 2);
      if (dAhead > -6 && dAhead < nearestSigDist) {
        nearestSigDist = dAhead; nearestSig = sg;
      }

      // 交差点内は30km/h制限
      if (inX && kmh > 32 && !sg.speedWarned) {
        sg.speedWarned = true;
        penalty(80);
        playFanfare(false);
        showBanner('制限30km/h超過!', `交差点速度 ${Math.round(kmh)}km/h  -80 pts`, '#f59e0b');
      } else if (Math.abs(dAhead) > 80) {
        sg.speedWarned = false;
      }

      // Mandatory Red Signal Stop -> ATS Emergency Stop (EB forced + penalty!)
      if (sg.isRed && GAME.speed > 0.25 && dAhead <= 0.4 && dAhead >= -4.5 && !sg.warned) {
        sg.warned = true;
        GAME.atsLocked = true;
        GAME.pwr = 0;
        GAME.brk = 5;
        updateLeversUI();
        penalty(300); INC.ran(sg);
        playFanfare(false);
        GAME.sigWait = null; showBanner('信号冒進 -300点', sg.lrt ? '黄矢印が出ていないのに進入　ATSが緊急停止' : '赤信号で進入　ATSが緊急停止', '#ef4444', null, 3600);
      } else if (Math.abs(dAhead) > 25) {
        sg.warned = false;
      }
      // 停止線の手前で赤を守って止まり、進行の現示で発車できたら加点
      if (sg.isRed && GAME.speed < 0.05 && dAhead > 0.2 && dAhead < 18 && GAME.phase === 'DRIVING') GAME.sigWait = sg;
      if (GAME.sigWait === sg && dAhead < -1) { GAME.sigWait = null; if (!sg.warned && !sg.isRed) { GAME.score += 50; showBanner('信号よし！', sg.lrt ? '黄矢印を確認して進行  +50 pts' : '青を確認して進行  +50 pts', '#facc15', null, 1800); } }
    });

    INC.step(dt, t);

    // Update Signal & 30km/h Limit HUD Badge
    const sigDot = document.getElementById('sig-dot');
    const sigTxt = document.getElementById('sig-txt');
    const limBadge = document.getElementById('limit-badge');
    const speedEl = document.getElementById('speed-val');
    const nearIntersection = signals.some(sg => { if (!sg.cross) return false; const d = (sg.s - GAME.sHero) * GAME.dir; return d < Math.max(95, (GAME.speed ** 2 - 69) / 2.4 + 40) + sg.half + TRAM_HALF && d > -(sg.half + TRAM_HALF); });
    if (nearestSig && nearestSigDist <= 320) {
      const L = nearestSig.lrt, asp = nearestSig.isRed ? '赤 停止' : nearestSig.isYellow ? (L ? '矢印消灯 停止準備' : '黄 減速') : L ? '黄矢印 進行' : '青 進行';
      sigDot.className = 'sig-dot' + (nearestSig.isRed ? ' red' : nearestSig.isYellow ? (L ? ' off' : ' yellow') : L ? ' arrow' : '');
      sigTxt.textContent = `${L ? '電車信号' : '信号'} ${asp} 残${Math.ceil(nearestSig.phaseRem)}s ・ ${nearestSigDist > 0 ? Math.round(nearestSigDist) + 'm' : '通過中'}`;
    } else {
      sigDot.className = 'sig-dot' + (isStreet(GAME.sHero) ? ' arrow' : '');
      sigTxt.textContent = isStreet(GAME.sHero) ? '次信号: この先 黄矢印で進行' : '次信号: この先 青で進行';
    }
    if (nearIntersection) {
      limBadge.style.display = 'inline-block';
      limBadge.classList.toggle('warn', kmh > 30);
      speedEl.classList.toggle('over', kmh > 32);
    } else {
      limBadge.style.display = 'none';
      speedEl.classList.remove('over');
    }

    // 曲線の速度制限：編成の最後部が抜けるまで有効
    const limRow = document.getElementById('lim-row');
    let zone = null, zd = 0;
    LIMIT_ZONES.forEach(z => {
      const ent = (GAME.dir > 0 ? z.s0 - GAME.sHero : GAME.sHero - z.s1) - TRAM_HALF, ext = (GAME.dir > 0 ? z.s1 - GAME.sHero : GAME.sHero - z.s0) + TRAM_HALF;
      if (ext <= 0 || ent > 320) { if (z.hit && (ext < -20 || ent > 60)) z.hit = false; return; }
      if (!zone || ent < zd) { zone = z; zd = ent; zone.ext = ext; }
    });
    const inZone = zone && zd <= 0;
    if (inZone && kmh > zone.kmh + 3 && !zone.hit) {
      zone.hit = true; penalty(80); playFanfare(false);
      showBanner(`制限${zone.kmh}km/h超過!`, `半径${zone.R}mの急カーブを${Math.round(kmh)}km/hで進入  -80 pts`, '#ef4444', null, 3200);
    }
    if (inZone && kmh > zone.kmh + 3) GAME.over = true;       // ATS速度照査で自動減速
    // 区間の最高速度：低い区間へ速いまま入ると、同じくATSが自動で落とす
    const lowKmh = LINE_ZONES.reduce((m, z) => { const d = (GAME.dir > 0 ? z[0] - GAME.sHero : GAME.sHero - z[1]) - TRAM_HALF; return z[2] < capKmh && d > 0 && d < 320 && (!m || d < m.d) ? { d, k: z[2] } : m; }, null);
    const lineOver = kmh > capKmh + 3;
    if (lineOver && !GAME.lineHit) { GAME.lineHit = true; penalty(80); playFanfare(false); showBanner(`制限${capKmh}km/h超過!`, `併用軌道へ${Math.round(kmh)}km/hで進入  -80 pts`, '#ef4444', null, 3200); }
    if (kmh < capKmh) GAME.lineHit = false;
    if (lineOver) GAME.over = true;
    if (GAME.over && (!inZone || kmh <= zone.kmh) && kmh <= capKmh + 0.2) GAME.over = false;
    document.getElementById('cap-val').textContent = capKmh; speedEl.classList.toggle('over', speedEl.classList.contains('over') || kmh > capKmh + 0.6);
    if (!zone || (lowKmh && lowKmh.d < zd)) {
      if (lowKmh || lineOver) {
        const fast = lineOver || (kmh > lowKmh.k + 0.5 && lowKmh.d < Math.max(20, (GAME.speed ** 2 - (lowKmh.k / 3.6) ** 2) / 1.6));
        limRow.style.display = 'flex'; limRow.className = 'lim-row' + (fast ? ' over' : '');
        document.getElementById('lim-num').textContent = lineOver ? capKmh : lowKmh.k;
        document.getElementById('lim-txt').textContent = lineOver ? 'ATS作動 自動減速中' : `併用軌道 ${lowKmh.k}km/hまで ${Math.round(lowKmh.d)}m`;
      } else limRow.style.display = 'none';
    } else if (zone) {
      const over = kmh > zone.kmh + (inZone ? 0.5 : 0) && (inZone || zd < Math.max(20, (GAME.speed ** 2 - (zone.kmh / 3.6) ** 2) / 1.6));
      limRow.style.display = 'flex'; limRow.className = 'lim-row' + (over ? ' over' : inZone ? ' in' : '');
      document.getElementById('lim-num').textContent = zone.kmh;
      const side = zone.left === (GAME.dir > 0) ? '左' : '右';
      document.getElementById('lim-txt').textContent = GAME.over ? 'ATS作動 自動減速中' : inZone ? `${side}急カーブ通過中 あと${Math.ceil(zone.ext)}m` : `${side}急カーブ R${zone.R}まで ${Math.round(zd)}m`;
      if (inZone && kmh > zone.kmh + 0.5) speedEl.classList.add('over'); else if (!nearIntersection) speedEl.classList.remove('over');
    }
    { const ms = document.getElementById('mission-status'); if ((GAME.sHero > 135 || GAME.sHero < 0) && ms.textContent.startsWith('すぐ左へ')) ms.textContent = '黄矢印で進行・赤で停止　交差点は30km/h以下'; }
    document.getElementById('road-name').textContent = roadName(GAME.sHero);

    // Next Station Distance & Ideal-Stop Deviation Scoring
    const st = STATIONS[GAME.targetIdx];
    const signedDist = (st.s - GAME.sHero) * GAME.dir;
    document.getElementById('next-station').textContent = `${st.code} ${st.name}`;
    document.getElementById('dist-val').textContent = Math.round(signedDist);
    speedEl.textContent = Math.round(kmh);
    if (GAME.shown !== GAME.score) { const e = GAME.score - GAME.shown, n = Math.sign(e) * Math.max(1, Math.ceil(Math.abs(e) * Math.min(1, dt * 3.2))); GAME.shown = Math.abs(e) <= Math.abs(n) ? GAME.score : GAME.shown + n; }
    document.getElementById('score-val').textContent = GAME.shown.toLocaleString() + ' pts';
    SUI.strip(STATIONS, GAME.done, GAME.targetIdx, GAME.lo, GAME.hi);
    { const g = gradeTxt(); if (gradeEl.textContent !== g) { gradeEl.textContent = g; gradeEl.className = 'grade-read' + (GAME.grade > 0.0095 ? ' up' : GAME.grade < -0.0095 ? ' down' : ''); } }

    // Track final-approach telemetry (within 180m of station)
    if (GAME.phase === 'DRIVING' && signedDist <= 180 && signedDist >= -6) {
      if (!GAME.approach.active) {
        GAME.approach = { maxBrk: GAME.brk, abruptOps: 0, creepTime: 0, active: true };
      }
      if (GAME.brk > GAME.approach.maxBrk) GAME.approach.maxBrk = GAME.brk;
      if (signedDist > 22 && kmh < 12 && GAME.speed > 0.1) GAME.approach.creepTime += dt;
    }

    // 停止位置の目印（先頭が止まる位置に緑の枠）
    { const e = st.s + GAME.dir * TRAM_HALF, sp = sampleRoute(e, -GAME.dir * (1.75 + isleOff(e)));
      stopMark.position.set(sp.x, sp.y + 0.09, sp.z); stopMark.rotation.y = sp.heading; stopMark.children[0].material.opacity = 0.42 + Math.sin(t * 5) * 0.22; }

    // 停止位置ガイドと停車の案内
    const halt = GAME.speed < 0.08, tight = GAME.phase === 'DRIVING' || GAME.phase === 'STOPPED'; SUI.guide(tight && !WALK.on ? signedDist : null, st.name);
    if (GAME.phase === 'DRIVING' && halt && signedDist > SUI.OK && (GAME.askDoor || signedDist <= 25 && !(nearestSig && nearestSig.isRed && nearestSigDist > -1 && nearestSigDist < signedDist))) { if (!GAME.nudged) { GAME.nudged = true; AU.nudge(); } SUI.say('go', `あと ${signedDist.toFixed(1)}m 進んでください`); }
    else if (GAME.phase === 'DRIVING') { if (GAME.speed > 0.4) GAME.nudged = GAME.askDoor = false; if (GAME.speed > 0.25 || signedDist > 25) SUI.say(''); }
    if (halt && signedDist <= SUI.OK && signedDist >= -SUI.PAST && GAME.phase === 'DRIVING') {
      GAME.phase = 'STOPPED'; const over = signedDist < -SUI.OK, gold = Math.abs(signedDist) <= SUI.GOLD;
      SUI.door(true); if (over) { AU.nudge(); SUI.say('over', `オーバーラン（+${(-signedDist).toFixed(1)}m）`); } else { AU.stopOk(gold); SUI.say(gold ? 'gold' : 'ok', '停車OK！ドアを開けてください'); }
      document.getElementById('mission-status').textContent = over ? '行き過ぎ：「ドア」は開けられます' : '「ドア」を開けてください';
    } else if (GAME.phase === 'STOPPED' && GAME.speed > 0.4) { // ドアを開けずに動き出した
      GAME.phase = 'DRIVING'; SUI.say(''); SUI.door(false); document.getElementById('mission-status').textContent = '停止位置に合わせて停車';
    } else if (GAME.phase === 'READY' && GAME.speed > 0.4) {
      GAME.phase = 'DRIVING'; GAME.viol = 0;
      resetApproach();
      document.getElementById('mission-status').textContent = GAME.dir > 0 && GAME.sHero > 0 && GAME.sHero < 120 ? 'すぐ左へ急カーブ！15km/h以下で' : GAME.sHero > -800 && GAME.sHero < 120 ? '60‰の坂を上ってJR駅の2階へ' : '黄矢印で進行・赤で停止　交差点は30km/h以下';
    } else if (GAME.phase === 'BOARDED') {
      GAME.boardTimer -= dt;
      if (GAME.boardTimer <= 0 && !ownBusy()) document.getElementById('mission-status').textContent = '「ドア」を閉めて発車';
    } else if (GAME.phase === 'DRIVING' && signedDist < -7) {
      const next = GAME.targetIdx + GAME.dir;
      if (next >= GAME.lo && next <= GAME.hi) {
        GAME.done[GAME.targetIdx] = 'MISS'; GAME.combo = 0; GAME.targetIdx = next; resetApproach(); SUI.say(''); SUI.door(false);
        showBanner('通過/オーバーラン', '次の駅で停車しましょう', '#f59e0b');
      }
    }

    // 並走車：道路のある区間だけを走り、赤信号と前の車で止まる
    trafficCars.forEach(tc => {
      if (tc.inc) return; if (INC.frozen(tc.mesh)) { tc.v = 0; return; }
      if (turning(tc, dt, FS)) return;
      let lim = 99; const ln = laneOf(tc);
      signals.forEach(sg => { if (!sg.cross || (!INC.blocks(sg.s) && (tc.turn && tc.turn.c === sg.s ? sg.ph === 'C' && sg.rem > 1.2 && (WALK.on || !INC.occupied(sg.s)) : sg.carGo))) return; const d = (sg.s - tc.dir * 13.5 - tc.s) * tc.dir - tc.L; if (d > -1 && d < 45) lim = Math.min(lim, d); });
      trafficCars.forEach(o => { if (o === tc || (o.turn && o.turn.u >= 0) || (laneOf(o) !== ln && !(o.turn && o.lat === ln && (o.turn.c - o.s) * o.dir > 47))) return; const d = (o.s - tc.s) * tc.dir - o.L - tc.L - 1.8; if (d > -o.L - tc.L && d < 40) lim = Math.min(lim, d); });
      if (tc.lat * tc.lat > 80) { // 側道は峰町交差点の信号に従う
        const d = (OVER.c - tc.dir * 17 - tc.s) * tc.dir - tc.L; if (minePhase(t).b !== 'g' && d > -1 && d < 45) lim = Math.min(lim, d);
      }
      const want = lim < 40 ? Math.min(tc.max, Math.sqrt(Math.max(0, lim) * 4)) : tc.max;
      tc.v += clamp(want - tc.v, -5 * dt, 1.7 * dt); if (lim <= 0.2) tc.v = 0;
      tc.s += tc.dir * tc.v * dt;
      const rel = tc.s - FS;
      if (Math.abs(rel) > 330) { const ns = FS - Math.sign(rel) * (240 + Math.random() * 80); if (!trafficCars.some(o => o !== tc && o.lat === tc.lat && Math.abs(o.s - ns) < 14)) tc.s = ns; }
      const ok = (tc.s > 126 || tc.s < -862) && !(tc.lat * tc.lat > 80 && oneLane(tc.s)) && tc.s < ROUTE_LEN - 5 && isStreet(tc.s); tc.mesh.visible = ok; if (!ok) return;
      // 内側の車線は陸橋へ、外側の車線は側道へ分かれる
      const nr = clamp(1 - (Math.abs(tc.s - OVER.c) - 252) / 40, 0, 1), sh = tc.turn ? smooth(clamp((62 - (tc.turn.c - tc.s) * tc.dir) / 16, 0, 1)) : 0, la = Math.abs(tc.lat) < 8 ? tc.lat * (1 - 0.25 * smooth(nr)) * (1 - sh) - tc.dir * 4.62 * sh : tc.lat;
      const p = sampleRoute(tc.s, la);
      tc.mesh.position.set(p.x, p.y, p.z); tc.mesh.rotation.y = p.heading + (tc.dir > 0 ? 0 : Math.PI);
      tc.mesh.rotation.z = Math.atan((surfY(tc.s + 1.5, la) - surfY(tc.s - 1.5, la)) / 3) * tc.dir;
      tc.wheels.forEach(w => { w.rotation.z -= (tc.v / 0.32) * dt; });
    });
    updateCross(dt, FS); updateMine(t, dt, FS);
    updateFlow(dt, FS); updateFlow2(dt, FS); if (FLEET) FLEET.sync(FS);
    peds.forEach((pd, i) => { // 横に並ぶ相手とは左右によけ、よけきれなければ歩をゆるめる
      let go = 1, sh = 0; for (let j = 0; j < peds.length; j++) { const o = peds[j]; if (j === i || o.k !== pd.k) continue; const ds = (o.s - pd.s) * pd.dir, dl = pd.lat - o.lat; if (Math.abs(ds) > 2.4 || Math.abs(dl) > 0.72) continue; sh += (dl === 0 ? (i > j ? 1 : -1) : Math.sign(dl)) * (0.72 - Math.abs(dl)); if (ds > 0 && ds < 1.3 && o.dir === pd.dir) go = 0.45; }
      if (signals.some(g => g.cross && !g.side && !(g.ph === 'A' && g.rem > 9) && (d => d > 8.4 && d < 10.2)((g.s - pd.s) * pd.dir))) { go = 0; pd.go = Math.min(pd.go, 0.12); } // 脇道の横断は本線側が青のときだけ
      pd.lat = clamp(pd.lat + (clamp(sh * 3, -0.7, 0.7) + (sh ? 0 : clamp(pd.off - pd.lat, -0.25, 0.25))) * dt, -0.85, 0.75); pd.go += (go - pd.go) * Math.min(1, dt * 3);
      pd.s += pd.dir * pd.speed * pd.go * dt; if (go || Math.abs(Math.sin(pd.ph)) > 0.12) pd.ph += 5.2 * pd.speed * Math.max(pd.go, 0.35) / (1.25 * pd.h) * dt; if (!go) pd.go = Math.max(0, pd.go - dt);
      const rel = pd.s - FS; if (Math.abs(rel) > 160) pd.s = FS - 112 + ((i * 0.618034) % 1) * 224; else if (Math.abs(rel) > 120) pd.s = FS - Math.sign(rel) * (104 + Math.random() * 14);
      const ok = (pd.s > 126 || pd.s < -862) && !(Math.abs(pd.s - OVER.c) < 13) && pd.s < ROUTE_LEN - 5 && isStreet(pd.s); pd.mesh.visible = ok; if (!ok) return;
      const p = sampleRoute(pd.s, pd.k * (SIDEWALK + pd.lat));
      pd.mesh.position.set(p.x, p.y + 0.15, p.z); pd.mesh.rotation.y = p.heading + (pd.dir > 0 ? 0 : Math.PI);
      walkPose(pd, pd.ph);
    });

    // Flowing Kinugawa River surface + subtle speed-based dynamic FOV for cinematic feel!
    texWater.offset.y -= dt * 0.03;
    const targetFov = WALK.on ? 62 : (GAME.camMode === 'cab' ? 58 : 42) + (GAME.speed / MAX_SPEED) * 8.0;
    if (Math.abs(camera.fov - targetFov) > 0.04) {
      camera.fov += (targetFov - camera.fov) * Math.min(1, dt * 4);
      camera.updateProjectionMatrix();
    }

    drawMinimap(pF, pOpp, GAME.targetIdx);
    if (GAME.camMode !== 'cab' && !WALK.on) controls.update();
    animateScenery(t, dt, pF);
    const jolt = WALK.on ? null : INC.shake(dt); // 揺れは描く間だけ足して、追従の計算に残さない
    renderFrame(t, FS, WALK.on ? walkY(WALK.s, walkLat(WALK.s, WALK.lat)) : pHero.y); if (jolt) camera.position.sub(jolt);
    if (++frames === 3) BOOT.finish();
  });
})().catch(e => window.LRT_BOOT ? window.LRT_BOOT.fail(e) : console.error(e));
