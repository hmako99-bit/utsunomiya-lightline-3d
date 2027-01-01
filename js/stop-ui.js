// 停車まわりの表示：停止位置ガイド（残り60mから）、停車OKの案内、得点カード、路線の達成表示。
// 判定と加点は game.js が行い、ここは見せ方だけを受け持つ。置き場所は計器・レバー・操作ボタンを避けて決める。
(() => {
  const $ = id => document.getElementById(id), clamp = (v, a, b) => Math.min(b, Math.max(a, v));
  const NEAR = 60, PAST = 7, OK = 3.0, GOLD = 0.5; // ガイドの範囲、停車できる範囲、PERFECT の範囲[m]
  // 目盛りは停止位置に近いほど広げる（0.5m の差が見分けられるように）。0=60m手前 1=7m行き過ぎ
  const lg = d => Math.log(1 + Math.abs(d) / 4), A = lg(NEAR), Z = lg(PAST), at = d => (A - Math.sign(d) * lg(d)) / (A + Z);
  const RANK = { PERFECT: ['PERFECT!!', 'perfect'], GREAT: ['GREAT!', 'great'], GOOD: ['GOOD', 'good'], OVER: ['OVER', 'over'] };

  const box = document.createElement('div'); box.id = 'stop-ui';
  const pct = v => (v * 100).toFixed(2) + '%', zone = (c, m) => `<i class="sg-zone ${c}" style="left:${pct(at(m))};width:${pct(at(-m) - at(m))}"></i>`;
  box.innerHTML = `<div class="sg" id="sg" aria-hidden="true">
  <div class="sg-head"><span class="sg-name" id="sg-name"></span><span class="sg-read"><small id="sg-pre">あと</small><b id="sg-dist">60.0</b><small>m</small></span></div>
  <div class="sg-bar" id="sg-bar">${zone('ok', OK)}${zone('gold', GOLD)}${[40, 20, 10, 5].map(m => `<i class="sg-tick" style="left:${pct(at(m))}"><em>${m}</em></i>`).join('')}<i class="sg-line" style="left:${pct(at(0))}"></i>
    <svg class="sg-tram" id="sg-tram" viewBox="0 0 46 14"><path d="M0 13V2.5Q0 1 1.5 1H35q5 0 8 5.5l3 6.5z" fill="#f4c400"/><path d="M1.5 3H35q4 0 6.4 4.5H1.5z" fill="#11151c"/><path d="M15 1v12M29 1v12" stroke="#2b2f36" stroke-width="1.2"/></svg></div>
</div>
<div class="sm" id="sm" role="status"></div>
<div class="sc" id="sc" role="status"><div class="sc-st" id="sc-st"></div><div class="sc-top"><span class="sc-rank" id="sc-rank"></span><span class="sc-err" id="sc-err"></span></div><div class="sc-rows" id="sc-rows"></div><div class="sc-sum"><span>合計</span><b id="sc-total">0</b><small>pts</small><span class="sc-plus" id="sc-plus"></span></div></div>`;
  box.insertAdjacentHTML('afterbegin', '<div class="sa" id="sa" role="alert"><b id="sa-t"></b><span id="sa-s"></span></div>');
  document.body.appendChild(box);
  document.body.insertAdjacentHTML('beforeend', `<div class="route-menu" id="run-result" role="dialog" aria-modal="true" aria-label="リザルト" hidden><div class="route-in rr"><h2 id="rr-t"></h2><div class="rr-rows" id="rr-rows"></div><div class="rr-sum"><span>合計</span><b id="rr-total"></b><small>pts</small></div><button type="button" class="ui-btn" id="rr-close">閉じる（折返して続ける）</button></div></div>`);
  const sg = $('sg'), sm = $('sm'), sc = $('sc'), dist = $('sg-dist'), pre = $('sg-pre'), tram = $('sg-tram'), doorBtn = $('btn-doors'), fb = $('feedback');

  // --- 置き場所 ---
  const rect = q => { const e = document.querySelector(q); if (!e) return null; const r = e.getBoundingClientRect(); return r.width ? r : null; };
  function layout() {
    const W = innerWidth, H = innerHeight, hud = rect('.hud-top-left'), top = rect('.hud-top-right'), lev = rect('.lever-panel'), dock = rect('.center-dock'), g = 10;
    let x0 = g, x1 = W - g, y = g, w;
    if (W >= 700 || W > H) { // 横長：計器とレバーの間、上のボタン列の下
      if (hud) x0 = hud.right + g; if (lev) x1 = lev.left - g; w = Math.min(400, x1 - x0);
      let c = clamp(W / 2, x0 + w / 2, x1 - w / 2); if (top && c + w / 2 > top.left - g) y = top.bottom + g; else y = hud ? hud.top : 12; x0 = c - w / 2;
    } else { // 縦長：左上の計器の下。レバーの高さにかかる幅は使わない
      y = Math.max(hud ? hud.bottom : 0, top ? top.bottom : 0) + 8; if (lev && lev.top < y + 190) x1 = lev.left - 8; w = Math.min(400, x1 - x0); x0 += (x1 - x0 - w) / 2;
    }
    const low = Math.min(H - g, dock && dock.left < x0 + w && dock.right > x0 ? dock.top - 8 : H);
    box.style.left = Math.round(x0) + 'px'; box.style.top = Math.round(y) + 'px'; box.style.width = Math.round(w) + 'px'; box.classList.toggle('tight', low - y < 176);
    const busy = shown.g || shown.m || shown.c || shown.a; if (fb) fb.style.top = busy ? Math.round(y + box.offsetHeight + 10) + 'px' : ''; barW = $('sg-bar').clientWidth;
  }
  const shown = { g: false, m: '', c: false, a: '' }; let barW = 0, last = '', timer = 0, roll = null;
  addEventListener('resize', () => { if (shown.g || shown.m || shown.c || shown.a) layout(); });
  const toggle = (e, on) => e.classList.toggle('on', on);

  const UI = window.LRT_STOP = { NEAR, PAST, OK, GOLD, shown };
  UI.rankOf = d => { const e = Math.abs(d); return e <= GOLD ? 'PERFECT' : e <= 1.5 ? 'GREAT' : e <= OK ? 'GOOD' : 'OVER'; };
  // 毎フレーム：d=停止位置までの残り[m]（行き過ぎは負）。null で隠す
  UI.guide = (d, name) => {
    const on = d !== null && d <= NEAR && d >= -PAST;
    if (on !== shown.g) { shown.g = on; if (on) { $('sg-name').textContent = name; $('sg-name').title = name; } toggle(sg, on); layout(); }
    if (!on) return;
    const t = Math.abs(d).toFixed(1), key = t + (d < -0.05); if (key !== last) { last = key; dist.textContent = t; pre.textContent = d < -0.05 ? '行き過ぎ' : 'あと'; sg.dataset.z = Math.abs(d) <= GOLD ? 'gold' : Math.abs(d) <= OK ? 'ok' : d < 0 ? 'over' : ''; }
    tram.style.transform = `translateX(${(at(d) * barW).toFixed(1)}px) translateX(-100%)`;
  };
  // 案内：kind = ok / gold / go / over、空なら消す
  UI.say = (kind, text = '') => {
    const key = kind + text; if (key === shown.m) return; const was = shown.m.replace(/[-+0-9.]/g, ''); shown.m = kind ? key : '';
    if (kind) { sm.textContent = text; if (was !== key.replace(/[-+0-9.]/g, '')) { sm.className = 'sm ' + kind; void sm.offsetWidth; toggle(sm, true); layout(); } } else { toggle(sm, false); layout(); }
  };
  // 交差点の出来事：kind = warn（注意） info（退避中） crash（事故処理中。ほかの案内は隠す） safe（運転再開）、空なら消す
  UI.alert = (kind, title = '', sub = '') => {
    const key = kind ? kind + title + sub : ''; if (key === shown.a) return; shown.a = key; const e = $('sa'); box.classList.toggle('crash', kind === 'crash');
    if (kind) { $('sa-t').textContent = title; $('sa-s').textContent = sub; e.className = 'sa ' + kind; void e.offsetWidth; } toggle(e, !!kind); layout();
  };
  // 終点のリザルト：r = { to, rows:[[見出し, 値, good/bad]], score }。停車の得点カードが消えてから出す
  let rt = 0; const rr = $('run-result');
  UI.result = (r, wait = 3600) => {
    $('rr-t').textContent = `${r.to} に到着`; $('rr-rows').innerHTML = r.rows.map(([k, v, c]) => `<div><span>${k}</span><b class="${c || ''}">${v}</b></div>`).join(''); $('rr-total').textContent = r.score.toLocaleString();
    clearTimeout(rt); rt = setTimeout(() => { rr.hidden = false; }, wait);
  };
  UI.closeResult = () => { clearTimeout(rt); rr.hidden = true; }; $('rr-close').addEventListener('click', UI.closeResult);
  UI.shake = () => { sm.classList.remove('shake'); void sm.offsetWidth; sm.classList.add('shake'); };
  UI.door = on => { if (doorBtn) doorBtn.classList.toggle('pulse', on); };
  // 得点カード：r = { name, rank, err, rows:[[見出し, 点]], from, to }
  UI.card = (r, ms = 3500) => {
    const [label, cls] = RANK[r.rank], gain = r.to - r.from; sc.className = 'sc ' + cls; $('sc-st').textContent = r.name; $('sc-rank').textContent = label; $('sc-err').textContent = `停止誤差 ${r.err.toFixed(1)}m`;
    $('sc-rows').innerHTML = r.rows.map(([k, v], i) => `<div style="animation-delay:${0.16 + i * 0.13}s"><span>${k}</span><b class="${v ? '' : 'none'}">${v ? '+' + v : '0'}</b></div>`).join('');
    $('sc-plus').textContent = `+${gain} pts`; void sc.offsetWidth; shown.c = true; toggle(sc, true); layout();
    const t0 = performance.now(), el = $('sc-total'); cancelAnimationFrame(roll); el.textContent = r.from.toLocaleString();
    const step = t => { const k = clamp((t - t0 - 450) / 1100, 0, 1), e = 1 - Math.pow(1 - k, 3); el.textContent = Math.round(r.from + gain * e).toLocaleString(); if (k < 1 && shown.c) roll = requestAnimationFrame(step); }; roll = requestAnimationFrame(step);
    clearTimeout(timer); timer = setTimeout(UI.closeCard, ms);
  };
  UI.closeCard = () => { clearTimeout(timer); if (!shown.c) return; shown.c = false; toggle(sc, false); setTimeout(layout, 320); };
  // 路線の達成表示：左上の計器に停留場の数だけ点を並べる
  const strip = $('st-strip'); let dots = [];
  UI.strip = (names, done, cur, lo = 0, hi = names.length - 1) => { // lo〜hi=走る系統の停留場
    const n = hi - lo + 1; if (!strip) return; if (dots.length !== n) { strip.innerHTML = '<i></i>'.repeat(n); dots = [...strip.children]; }
    dots.forEach((e, i) => { const c = (done[i + lo] || '').toLowerCase() + (i + lo === cur ? ' cur' : ''); if (e.className !== c) e.className = c; });
    strip.setAttribute('aria-label', `停車できた停留場 ${Object.values(done).filter(v => v !== 'MISS').length} / ${n}`);
  };
})();
