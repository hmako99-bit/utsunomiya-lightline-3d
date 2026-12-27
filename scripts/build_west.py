"""西側（宇都宮駅東口 → JR宇都宮駅西口 → 大通り → 大谷街道 → 大谷資料館）の線形・標高・沿道のデータを作る。

使い方（Draco を解くため Blender の Python で動かす）:
  blender --background --factory-startup --python scripts/build_west.py [-- offline]

  1. OpenStreetMap（Overpass API）から道路・川・計画線「宇都宮西ライトレール線」を読み、路線の中心線を 1m ごとに並べる
     JR をまたぐ高架〜教育会館前は計画線、その先は大谷街道 → 県道188号 → 大谷景観公園の道をたどる
  2. 国土地理院の標高タイル（DEM5A）から地面の高さを取り、線路の縦断（最急 60‰）を決める
  3. Project PLATEAU の建物を外形＋高さだけの軽い形で取り込む
  4. js/west-data.js に書き出す

u = 宇都宮駅東口の線路端から西へ測った距離[m]。ゲーム内の位置 s = -u
出典：© OpenStreetMap contributors (ODbL)、国土地理院 標高タイル、国土交通省 Project PLATEAU（宇都宮市 2023年度）
"""
import concurrent.futures as cf, heapq, json, math, os, sys, time, urllib.parse, urllib.request
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT / 'scripts'))
import import_plateau as PL
CACHE = Path(os.environ.get('WEST_CACHE', ROOT / 'backup' / 'west_cache')); OFF = 'offline' in sys.argv; UA = {'User-Agent': 'lrt-map-import/1.0'}
T = (3625.0, 479.0)                                     # 実測座標 → ゲーム座標（駅東口の停留場どうしを重ねる）
xz = lambda lo, la: (lambda p: (p[0] + T[0], p[1] + T[1]))(PL.to_xz(lo, la))
inv = lambda x, z: (PL.LO0 + (x - T[0] - PL.OX) / PL.KX, PL.LA0 - (z - T[1] - PL.OZ) / PL.KZ)
gauss = lambda a, s: np.convolve(np.pad(a, 4 * int(s) + 1, mode='edge'), (lambda k: k / k.sum())(np.exp(-0.5 * (np.arange(-4 * int(s) - 1, 4 * int(s) + 2) / s) ** 2)), 'valid')

BOX = '36.5480,139.8060,36.6080,139.9030'
QUERY = {'roads': f'[out:json][timeout:90];way["highway"~"^(motorway|motorway_link|trunk|trunk_link|primary|primary_link|secondary|secondary_link|tertiary|tertiary_link|unclassified|residential)$"]({BOX});out geom tags;',
         'land': f'[out:json][timeout:90];(way["waterway"~"river|stream|riverbank"]({BOX});way["natural"~"water|cliff|bare_rock|wood"]({BOX});relation["natural"="water"]({BOX});way["railway"]({BOX});node["highway"="traffic_signals"]({BOX});way["leisure"="park"]({BOX});way["landuse"~"forest|farmland|grass|quarry"]({BOX}););out geom tags;'}


def osm(k):
    f = CACHE / 'osm' / (k + '.json')
    if not f.exists():
        if OFF: raise FileNotFoundError(f)
        f.parent.mkdir(parents=True, exist_ok=True); d = urllib.request.urlopen(urllib.request.Request('https://overpass-api.de/api/interpreter', data=urllib.parse.urlencode({'data': QUERY[k]}).encode(), headers=UA), timeout=150).read(); json.loads(d); f.write_bytes(d)
    return json.loads(f.read_text(encoding='utf8'))['elements']


# ---- 標高 --------------------------------------------------------------------------------
Zm, tiles = 15, {}
def tile_xy(lo, la): n = 2 ** Zm; return (lo + 180) / 360 * n, (1 - math.asinh(math.tan(math.radians(la))) / math.pi) / 2 * n


def tile(k):
    f = CACHE / 'dem' / f'{k[0]}_{k[1]}.npy'
    if f.exists(): return np.load(f)
    if OFF: raise FileNotFoundError(f)
    A = None
    for t in ('dem5a', 'dem5b', 'dem'):
        z, x, y = (15, *k) if t != 'dem' else (14, k[0] // 2, k[1] // 2)
        try: d = urllib.request.urlopen(urllib.request.Request(f'https://cyberjapandata.gsi.go.jp/xyz/{t}/{z}/{x}/{y}.txt', headers=UA), timeout=30).read().decode()
        except OSError: continue
        B = np.array([[np.nan if v == 'e' else float(v) for v in l.split(',')] for l in d.strip().split('\n')])
        if t == 'dem': B = np.kron(B[(k[1] % 2) * 128:(k[1] % 2) * 128 + 128, (k[0] % 2) * 128:(k[0] % 2) * 128 + 128], np.ones((2, 2)))
        A = B if A is None else np.where(np.isnan(A), B, A)
        if not np.isnan(A).any(): break
    f.parent.mkdir(parents=True, exist_ok=True); np.save(f, A); return A


def dem(P):
    q = [tile_xy(*inv(*p)) for p in P]; K = sorted({(int(x), int(y)) for x, y in q} - set(tiles))
    for k, a in zip(K, cf.ThreadPoolExecutor(6).map(tile, K)): tiles[k] = a
    return np.array([tiles[(int(x), int(y))][int(y % 1 * 256), int(x % 1 * 256)] for x, y in q])


# ---- 中心線 ------------------------------------------------------------------------------
def road_path(R, W):
    """経由地を結ぶ道路（幹線を優先）の折れ線"""
    G = {}
    for e in R:
        t = e['tags']; h = t['highway']
        if 'motorway' in h: continue
        f = 0.8 if t.get('name') in ('大通り', '大谷街道') else {'trunk': 1, 'primary': 1, 'secondary': 1, 'tertiary': 1.6}.get(h, 3.5); P = [(round(q['lon'], 7), round(q['lat'], 7)) for q in e['geometry']]
        for a, b in zip(P, P[1:]): L = math.dist(xz(*a), xz(*b)) * f; G.setdefault(a, []).append((b, L)); G.setdefault(b, []).append((a, L))
    ns = [min(G, key=lambda n: math.dist(xz(*n), xz(lo, la))) for la, lo in W]; out = [ns[0]]
    for a, b in zip(ns, ns[1:]):
        D, V, q = {a: 0}, {}, [(0, a)]
        while q:
            d, u = heapq.heappop(q)
            if u == b: break
            if d > D[u]: continue
            for v, c in G[u]:
                if d + c < D.get(v, 1e18): D[v] = d + c; V[v] = u; heapq.heappush(q, (d + c, v))
        s = [b]
        while s[-1] != a: s.append(V[s[-1]])
        out += s[::-1][1:]
    return [xz(*p) for p in out]


def fillet(W):
    """[x, z, R] の列を、直線＋円弧の点列にする"""
    P = [np.array(W[0][:2], float)]
    for a, m, b in zip(W, W[1:], W[2:]):
        p, a, b = (np.array(v[:2], float) for v in (m, a, b)); R = m[2]; u = (p - a) / np.linalg.norm(p - a); v = (b - p) / np.linalg.norm(b - p); ang = math.atan2(u[0] * v[1] - u[1] * v[0], u @ v)
        if abs(ang) < 0.01: P.append(p); continue
        g = math.copysign(1, ang); tl = R * math.tan(abs(ang) / 2); c = p - u * tl; o = c + np.array([-u[1], u[0]]) * R * g; P.append(c); a0 = math.atan2(*(c - o)[::-1]); n = max(4, int(R * abs(ang)))
        P += [o + R * np.array([math.cos(a0 + ang * i / n), math.sin(a0 + ang * i / n)]) for i in range(1, n + 1)]
    return P + [np.array(W[-1][:2], float)]


def resample(P, step=1.0):
    P = np.array(P, float); d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; k = np.r_[True, np.diff(d) > 1e-6]; P, d = P[k], d[k]; s = np.arange(0, d[-1], step); return np.stack([np.interp(s, d, P[:, i]) for i in (0, 1)], 1)


def line(R, L):
    # 駅東口 → 北へ → R30 で西へ → JR をまたぐ → R30 で南へ（西口ホーム）→ R30 で大通りへ。計画線の形をゲームの駅前に合わせる
    JR = [(0, 0), (0, -199, 30), (-150, -199, 30), (-184, 3, 30), (-526, -62)]
    prop = []; ways = [[xz(q['lon'], q['lat']) for q in e['geometry']] for e in L if e['type'] == 'way' and e['tags'].get('railway') == 'proposed' and e['tags'].get('service') != 'yard']
    cur = (-526, -62)
    while ways:                                          # 計画線を大通りから西へつなぐ
        w = min(ways, key=lambda w: min(math.dist(w[0], cur), math.dist(w[-1], cur))); ways.remove(w); w = w if math.dist(w[0], cur) < math.dist(w[-1], cur) else w[::-1]
        if math.dist(w[0], cur) > 30: break
        if w[-1][0] < cur[0]: prop += w; cur = w[-1]
    road = road_path(R, [(36.57362, 139.85552), (36.59119, 139.82282), (36.5958, 139.8195), (36.59925, 139.82154)]); road = [p for p in road if p[0] < prop[-1][0] - 60]
    fx = lambda la, lo: xz(lo, la)
    tail = [road[-1], fx(36.59938, 139.82196), fx(36.59900, 139.82288), fx(36.59972, 139.82402)]   # 乙女橋の先、資料館の駐車場わきまで
    west = resample(prop + road + tail[1:]); s = 21                                                    # 交差点の角は半径 30〜40m 相当に丸める
    west = np.stack([gauss(west[:, i], s) for i in (0, 1)], 1); P = resample(np.vstack([resample(fillet(JR))[:-25], west[25:]]))
    P2 = np.stack([gauss(P[:, i], 9) for i in (0, 1)], 1); k = np.clip((np.arange(len(P)) - 760) / 60, 0, 1)[:, None] * (np.arange(len(P)) < 1100)[:, None]; P = resample(P * (1 - k) + P2 * k)
    return P


def main():
    t0 = time.time(); R, L = osm('roads'), osm('land'); P = line(R, L); N = len(P)
    # 5m ごとの方位だけを残し、ゲームと同じ式で積分し直した線を以後の基準にする。向きは s が増える側（東向き）
    d = np.gradient(P, axis=0); h = np.unwrap(np.arctan2(d[:, 1], -d[:, 0])); h += -math.pi / 2 - h[0] if abs(h[0] + math.pi / 2) < 0.3 else 0; H = [round(float(h[min(i, N - 1)]) * 1e4) for i in range(0, N + 5, 5)]
    hd = lambda u: (H[int(u // 5)] + (H[int(u // 5) + 1] - H[int(u // 5)]) * (u % 5) / 5) / 1e4
    Q = [(0.0, 0.0)]
    for u in range(N - 1): a = (hd(u) + hd(u + 1)) / 2; Q.append((Q[-1][0] - math.cos(a), Q[-1][1] + math.sin(a)))
    Q = np.array(Q); print('@@ length', N, 'integration drift max %.2f m' % np.hypot(*(Q - P).T).max()); P = Q; HD = np.array([hd(u) for u in range(N)])

    def proj(p, lo=0, hi=None):
        q = P[lo:hi]; dd = (q[:, 0] - p[0]) ** 2 + (q[:, 1] - p[1]) ** 2; i = int(dd.argmin()) + lo; a = HD[i]; dx, dz = p[0] - P[i, 0], p[1] - P[i, 1]; return i, dx * math.sin(a) + dz * math.cos(a), dx * math.cos(a) - dz * math.sin(a)   # u, 右(+s 向き), 前
    names = {}
    sig = sorted((proj(xz(e['lon'], e['lat'])) + (e['tags'].get('name', ''),) for e in L if e['type'] == 'node')); sig = [q for q in sig if abs(q[1]) < 22 and abs(q[2]) < 3 and q[0] > 850]; print('@@ signals', [(q[0], q[3]) for q in sig])
    near = lambda la, lo: min((q[0] for q in sig), key=lambda u: abs(u - proj(xz(lo, la))[0]))
    # 停留場の交差点（千鳥配置）。数字はその場所の経緯度で、いちばん近い信号へ寄せる
    X = {'03': near(36.5598, 139.8931), '04': near(36.5608, 139.8886), '05': near(36.5614, 139.8859), '06': near(36.5615, 139.8830), '07': near(36.5617, 139.8800), '08': near(36.5620, 139.8757), '09': near(36.5629, 139.8712), '10': near(36.5651, 139.8677), '11': near(36.5681, 139.8637), '12': near(36.5713, 139.8593), '13': near(36.5736, 139.8557), '14': near(36.5775, 139.8494)}
    E4 = min(proj(xz(q['lon'], q['lat'])) for e in R if e['tags'].get('ref') == 'E4' for q in e['geometry'] if abs(proj(xz(q['lon'], q['lat']))[1]) < 60)[0]
    spot = {k: proj(xz(lo, la)) for k, la, lo in (('museum', 36.56744, 139.86614), ('shrine', 36.56243, 139.88537), ('kannon', 36.59603, 139.82021), ('oyaji', 36.59673, 139.82058), ('shiryokan', 36.59996, 139.82475), ('ohashi', 36.59133, 139.82245), ('terrace', 36.59495, 139.81779), ('keikan', 36.59843, 139.82111), ('tonarie', 36.56024, 139.89695), ('expwy', 36.5835, 139.8354))}; spot['E4'] = (E4, 0, 0)
    ohashi = spot['ohashi'][0]; S = {'02': 420, '15': E4 - 95, '16': ohashi + 62, '17': spot['kannon'][0] - 34, '18': N - 42}
    print('@@ X', X, 'S', S); print('@@ spots', {k: [round(v) for v in q] for k, q in spot.items()})

    # 地面：駅前は 0、川の手前から実際の標高。電柱や橋の上の値を避けて前後左右の中央値をならす
    lat = lambda u, l: (P[u, 0] + l * math.sin(HD[u]), P[u, 1] + l * math.cos(HD[u])); us = range(0, N, 5); base = float(dem([(0.0, 30.0)])[0])
    g = np.median([dem([lat(u, l) for u in us]) for l in (-6, 0, 6)], 0); g = np.interp(np.arange(N), list(us), g) - base; e0 = N - 330; g[e0:] = np.interp(np.arange(e0, N), [e0, N - 90, N], [np.median(g[e0 - 30:e0]), 150.0 - base, 150.4 - base]); k = np.clip((np.arange(N) - 560) / 160, 0, 1); G = gauss(g, 14) * k * k * (3 - 2 * k)
    dam = [(q[0], q[1]) for q in ((proj(xz(g_['lon'], g_['lat']))) for e in L if e['type'] == 'way' and e['tags'].get('name') in ('田川', '姿川') for g_ in e['geometry']) if abs(q[1]) < 40]
    U = np.arange(N, dtype=float); bump = lambda c, a, b: np.clip((b - np.abs(U - c)) / (b - a), 0, 1)

    def fit(Y, zones, curve=4e4, soft=8):
        """zones=[中心, 半幅, 勾配] の中を決めた勾配に近づけつつ、元の高さからのずれと勾配の変わり方を小さくする（5m ごとの最小二乗）"""
        k = np.arange(0, N, 5).tolist(); n = len(k); d0, d1, d2 = [1.0] * n, [0.0] * n, [0.0] * n; r = [0.0] * n   # 対称な五重対角行列の帯
        for i, u in enumerate(k):
            d0[i] = 0.03 if any(abs(u - c) < a + soft for c, a, _ in zones) else 1.0; r[i] = d0[i] * float(Y[u])
        for i in range(1, n - 1):
            q = curve / 625; d0[i - 1] += q; d0[i] += 4 * q; d0[i + 1] += q; d1[i - 1] -= 2 * q; d1[i] -= 2 * q; d2[i - 1] += q
        for i in range(n - 1):
            g = next((g for c, a, g in zones if abs(k[i] + 2.5 - c) < a), None)
            if g is not None: w = 3e6 / 25; d0[i] += w; d0[i + 1] += w; d1[i] -= w; r[i] -= w * 5 * g; r[i + 1] += w * 5 * g
        for i in range(n):                               # ガウスの消去法
            if i + 1 < n: f = d1[i] / d0[i]; d0[i + 1] -= f * d1[i]; r[i + 1] -= f * r[i]; e1 = d1[i + 1] - f * d2[i]
            if i + 2 < n: f = d2[i] / d0[i]; d0[i + 2] -= f * d2[i]; r[i + 2] -= f * r[i]
            if i + 1 < n: d1[i + 1] = e1
        x = [0.0] * (n + 2)
        for i in range(n - 1, -1, -1): x[i] = (r[i] - d1[i] * x[i + 1] - d2[i] * x[i + 2]) / d0[i]
        return np.interp(np.arange(N), k, x[:n])
    st = [(x, 58, float(np.clip((G[x + 58] - G[x - 58]) / 116, -0.004, 0.004))) for c, x in X.items() if c != '07'] + [(v, 24, float(np.clip((G[min(N - 1, int(v) + 24)] - G[int(v) - 24]) / 48, -0.003, 0.003))) for c, v in S.items() if c != '02']
    st = [z if z[0] < N - 60 else (N - 34, 40, 0.0) for z in st]; G = fit(G, st + [(X['07'], 14, 0.007)])
    # 線路：07 東武宇都宮駅前だけは、段丘の坂の中でもホームを 8‰ に保ち、道路と段差をつける
    rail = fit(G, [(X['07'], 57, 0.008)], 2.5e4, 95); mix = np.clip((np.abs(U - X['07']) - 170) / 70, 0, 1); rail = rail * (1 - mix) + G * mix
    # 高架：60‰ で上り、JR と西口ホームは水平、田川を渡って宮の橋の先で地上へ
    TOP, up0, dn1 = 7.7, 14, X['03'] - 62
    def ramp(a, dist, H):   # 60‰ の直線勾配＋前後 26m の縦曲線
        g60 = 0.0595; v = 26; L_ = H / g60 + v; x = np.clip(U - a, 0, L_); return np.where(x < v, g60 * x * x / 2 / v, np.where(x > L_ - v, H - g60 * (L_ - x) ** 2 / 2 / v, g60 * (x - v / 2))), L_
    up, Lu = ramp(up0, 0, TOP); q = N - 1 - U; dn_h = TOP - G[int(dn1)]; g60, v = 0.0595, 26; Ld = dn_h / g60 + v; x = np.clip(dn1 - U, 0, Ld); dn = np.where(x < v, g60 * x * x / 2 / v, np.where(x > Ld - v, dn_h - g60 * (Ld - x) ** 2 / 2 / v, g60 * (x - v / 2)))
    via = np.where(U < 520, up, dn + G[int(dn1)]); w = U < dn1; rail = np.where(w, via, rail); GR = np.gradient(rail) * 1000
    print('@@ up ramp end', round(up0 + Lu), 'down ramp start', round(dn1 - Ld), 'grade max/min %.1f / %.1f' % (GR.max(), GR.min()), 'at', int(GR.argmax()), int(GR.argmin()))
    print('@@ platform grades', {c: (round(float(np.abs(GR[int(x) - 52:int(x) - 20]).max()), 1), round(float(np.abs(GR[int(x) + 20:int(x) + 52]).max()), 1)) for c, x in X.items()}, {c: round(float(np.abs(GR[int(v) - 18:int(v) + 18]).max()), 1) for c, v in S.items()}); print('@@ terrace', [(i, round(float(G[X['07'] + i] - G[X['07']]), 2), round(float(rail[X['07'] + i] - G[X['07'] + i]), 2)) for i in range(-160, 220, 20)])

    # 大谷：横方向の起伏（線路の地面からの高さ、0.1m 単位）
    A0 = int(ohashi) // 10 * 10 - 700; OFFS = [-230, -170, -125, -90, -65, -45, -30, -20, -13, 13, 20, 30, 45, 65, 90, 125, 170, 230]; rows = []
    for u in range(A0, N + 9, 10): v = min(u, N - 1); e = dem([lat(v, l) for l in OFFS]) - base - G[v]; rows.append(e)
    rows = np.array(rows); rows = (np.vstack([rows[:1], rows[:-1]]) + 2 * rows + np.vstack([rows[1:], rows[-1:]])) / 4; relief = np.round(rows * 10).astype(int).tolist()
    # 川：線路に沿う姿川と、またぐ田川など
    water = []
    for e in L:
        if e['type'] != 'way' or e['tags'].get('waterway') not in ('river',) or e['tags'].get('tunnel'): continue
        D = resample([xz(q['lon'], q['lat']) for q in e['geometry']], 10); cur = []
        for p in list(D) + [None]:
            v = p is not None and proj(p); ok = v and abs(v[1]) < 210 and abs(v[2]) < 6
            if ok: cur.append((v[0], round(v[1] * 10)))
            else:
                if len(cur) > 2: water.append([{'姿川': 0, '田川': 1}.get(e['tags'].get('name'), 2)] + [k for q in cur for k in q])
                cur = []
    print('@@ water', len(water))

    # 道幅（中心から建物側の端まで）。都心は両側の歩道まで 15.8m、大谷は片側に道路 1 本
    scen0 = int(ohashi) + 100; half = lambda u, l: 16.0 if u < scen0 else (17.5 if l > 0 else 7.0)
    roads, occ = [], []
    for e in R:
        h_ = e['tags']['highway']
        if 'motorway' in h_: continue
        W = {'trunk': 13, 'primary': 12, 'secondary': 9, 'tertiary': 8, 'unclassified': 5.5}.get(h_.replace('_link', ''), 4.8); D = resample([xz(q['lon'], q['lat']) for q in e['geometry']], 10)
        if np.min((D[:, 0:1] - P[None, ::10, 0]) ** 2 + (D[:, 1:2] - P[None, ::10, 1]) ** 2) > 150 ** 2: continue
        lim = 150 if W > 5.6 else 95; cur = []
        for p in list(D) + [None]:
            v = p is not None and proj(p); ok = v and v[0] > 560 and v[0] < N - 4 and half(v[0], v[1]) - 1 < abs(v[1]) < lim and abs(v[2]) < 1.2 and not (cur and (abs(cur[-1][0] - v[0]) > 24 or cur[-1][1] * v[1] < 0))
            if ok: cur.append((v[0], v[1]))
            else:
                if len(cur) > 1:
                    K = cur[:]; j = 1
                    while j < len(K) - 1:
                        if PL._seg(K[j - 1], K[j + 1], K[j])[0] < 0.4: K.pop(j)
                        else: j += 1
                    roads.append([round(W * 10), min(int(q[0]) for q in K)] + [round(k * m) for q in K for k, m in zip(q, (1, 10))])
                cur = [(v[0], v[1])] if v and ok else []
    print('@@ roads', len(roads))

    # 建物：外形と高さだけ
    real = P - np.array(T); PL.WIDTH = PL.WIDE = 135.0; PL.ARGS = ['offline'] if OFF else []; B = PL.buildings(PL.tiles(0, real)); out = []; drop = 0
    for b in B:
        F = PL.outline(b['tri']); T3 = b['tri']; hh = float(T3[:, :, 1].max() - T3[:, :, 1].min())
        if F is None or len(F) < 3 or not 1.8 < hh < 160: continue
        A = PL.area(F)
        if A < 14: continue
        F = [(p[0] + T[0], p[1] + T[1]) for p in F]; c = (sum(p[0] for p in F) / len(F), sum(p[1] for p in F) / len(F)); u, l, f = proj(c)
        if abs(f) > 5 or abs(l) > 135: continue
        a = HD[u]; q = [((p[0] - P[u, 0]) * math.cos(a) - (p[1] - P[u, 1]) * math.sin(a), (p[0] - P[u, 0]) * math.sin(a) + (p[1] - P[u, 1]) * math.cos(a)) for p in F]; k = 1 if l > 0 else -1; e = min(k * p[1] for p in q); w = half(u, l)
        if u < 640:      # 駅の構内と西口広場は作り込むので除く
            if max(p[0] for p in F) > -150 or min(math.dist(p, P[i]) for p in F for i in range(250, 760, 4)) < (12 if u < 560 else 9): drop += 1; continue
        if max(p[0] for p in F) - min(p[0] for p in F) > 260: continue
        # 線路のほかの部分（曲線の先）にかかる建物は作らない
        if any((lambda v: abs(v[1]) < (half(*v[:2]) - 2) and abs(v[2]) < 2 and abs(v[0] - u) > 25)(proj(p)) for p in F): drop += 1; continue
        push = 0
        if e < w + 0.4:
            if e < w - 5.5: drop += 1; continue          # いまの道幅の建物（線路のために広げる分）
            push = w + 0.4 - e
        q = [(p[0], p[1] + k * push) for p in q]; kd = PL.kind_of(b['use'], A, hh)
        if e > 34 and len(q) > 4 or len(q) > 10:          # 奥の建物は外接する長方形で足りる
            (ax, ay), (bx, by) = max(zip(q, q[1:] + q[:1]), key=lambda s: math.dist(*s)); D = math.dist((ax, ay), (bx, by)); cx, cy = (bx - ax) / D, (by - ay) / D; xs = [p[0] * cx + p[1] * cy for p in q]; ys = [-p[0] * cy + p[1] * cx for p in q]
            r = A / max(1, (max(xs) - min(xs)) * (max(ys) - min(ys)))
            if e > 34 or r > 0.8: q = [(X_ * cx - Y_ * cy, X_ * cy + Y_ * cx) for X_, Y_ in ((min(xs), min(ys)), (max(xs), min(ys)), (max(xs), max(ys)), (min(xs), max(ys)))]
        if min(k * p[1] for p in q) < w: continue
        out.append([-u, round(hh * 10), PL.KINDS.index(kd), 0] + [round(v * 10) for p in q for v in p])
    out.sort(key=lambda a: a[0]); print('@@ buildings', len(out), 'dropped', drop)
    J = {'len': N, 'H': H, 'G': [round(float(G[min(u, N - 1)]) * 1000) for u in range(0, N + 5, 5)], 'Y': [round(float(rail[min(u, N - 1)]) * 1000) for u in range(0, N + 5, 5)], 'x': X, 'st': {k: round(v) for k, v in S.items()}, 'via': [0, dn1], 'spot': {k: [round(v, 1) for v in q[:2]] for k, q in spot.items()}, 'scen': scen0, 'rel0': A0, 'off': OFFS, 'rel': relief, 'water': water, 'R': roads, 'W': out}
    f = ROOT / 'js' / 'west-data.js'; f.write_text('// 出典：© OpenStreetMap contributors、国土地理院 標高タイル、国土交通省 Project PLATEAU（宇都宮市 2023年度）を加工して作成。scripts/build_west.py が書き出す\nwindow.LRT_WESTDATA = ' + json.dumps(J, ensure_ascii=False, separators=(',', ':')) + ';\n', encoding='utf8')
    import gzip; print('@@ west-data.js', f.stat().st_size, 'gz', len(gzip.compress(f.read_bytes())), 'done %.1fs' % (time.time() - t0))


if __name__ == '__main__': main()
