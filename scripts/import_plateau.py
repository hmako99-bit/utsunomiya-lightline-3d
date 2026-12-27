"""国土交通省 Project PLATEAU 宇都宮市（2023年度）の建築物モデルを、沿線だけ取り出してゲーム用に変換する。

使い方（Blender 5.3 の Python・numpy・Draco を使うので Blender から実行する）:
  blender --background --factory-startup --python scripts/import_plateau.py -- [stats] [offline]

  1. PLATEAU の 3D Tiles（LOD2・テクスチャなし。LOD2 が無い建物は LOD1）の目次を読み、
     線路から WIDTH m 以内にかかるタイルだけを CACHE へ取得する（2回目からは取得しない）
  2. Draco を解いて建物ごとに分け、壁と屋根に仕分ける
  3. ゲームの座標へ合わせて assets/models/plateau.glb と js/plateau-data.js を書き出す

自動取得できない環境では、G空間情報センターの「3D都市モデル（Project PLATEAU）宇都宮市（2023年度）」から
「3D Tiles, MVT」を手で落とし、建築物 LOD2（no_texture）の data フォルダーと tileset.json を CACHE へ置いて offline を付ける。

出典：国土交通省 Project PLATEAU（https://www.mlit.go.jp/plateau/） 3D都市モデル 宇都宮市 2023年度
"""
import concurrent.futures as cf, ctypes, json, math, os, struct, sys, time, urllib.request
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
BASE = 'https://assets.cms.plateau.reearth.io/assets/37/26f560-ce23-4faf-9ce9-4d185946bc98/09201_utsunomiya-shi_city_2023_citygml_2_op_bldg_3dtiles_lod2_no_texture/'
CACHE = Path(os.environ.get('PLATEAU_CACHE', ROOT / 'backup' / 'plateau_cache'))  # backup/ は git の対象外
ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
WIDTH, WIDE = 250.0, 330.0  # 線路からの幅[m]。WIDE は建て込んだ駅東口〜陽東

# ---- 座標 -------------------------------------------------------------------------------
# 経緯度 → ゲームの実測座標（東=+x 南=+z, m）。route-data.js の建物と OpenStreetMap の同じ建物を突き合わせて求めた値
LA0, LO0, OX, OZ = 36.5548, 139.9447, 420.05, 22.27
_e2 = 6.69437999014e-3; _w = 1 - _e2 * math.sin(math.radians(LA0)) ** 2; KX = math.radians(6378137 / math.sqrt(_w) * math.cos(math.radians(LA0))); KZ = math.radians(6378137 * (1 - _e2) / _w ** 1.5)
to_xz = lambda lon, lat: ((lon - LO0) * KX + OX, -(lat - LA0) * KZ + OZ)


def ecef_to_llh(p):
    a, e2 = 6378137.0, 6.69437999014e-3; b = a * math.sqrt(1 - e2); x, y, z = p[:, 0], p[:, 1], p[:, 2]
    r = np.hypot(x, y); t = np.arctan2(z * a, r * b); ep = (a * a - b * b) / (b * b)
    la = np.arctan2(z + ep * b * np.sin(t) ** 3, r - e2 * a * np.cos(t) ** 3); n = a / np.sqrt(1 - e2 * np.sin(la) ** 2)
    return np.degrees(np.arctan2(y, x)), np.degrees(la), r / np.cos(la) - n


# 線路の中心線（実測座標, 1m ごと）。s=2700 から先は route-data.js の線形、手前は OpenStreetMap の上下線の中央
def load_line():
    t = (ROOT / 'js' / 'route-data.js').read_text(encoding='utf8'); R = json.loads(t[t.index('{'):t.rindex('}') + 1]); H, S0 = R['H'], R['S0']
    hd = lambda s: (lambda q: H[int(q)] + (H[int(q) + 1] - H[int(q)]) * (q - int(q)))(min(max((s - S0) / 10, 0), len(H) - 1.001))
    P = {4230: tuple(R['at'])}
    for i in range(4230, 14530): h = (hd(i) + hd(i + 1)) / 2; P[i + 1] = (P[i][0] + math.cos(h), P[i][1] - math.sin(h))
    for i in range(4230, 2700, -1): h = (hd(i - 1) + hd(i)) / 2; P[i - 1] = (P[i][0] - math.cos(h), P[i][1] + math.sin(h))
    W = json.loads((ROOT / 'scripts' / 'west_line.json').read_text(encoding='utf8'))['line']  # 東から西へ、1点 = [経度, 緯度]
    W = [to_xz(*p) for p in W]; k = min(range(len(W) - 1), key=lambda i: _seg(W[i], W[i + 1], P[2700])[0]); d, t = _seg(W[k], W[k + 1], P[2700])
    print('@@ west line gap at s=2700: %.2f m' % d); pts = [P[2700]] + W[k + 1:]; s = 2700; cx, cz = pts[0]; j = 1
    while s > 0 and j < len(pts):
        L = math.hypot(pts[j][0] - cx, pts[j][1] - cz)
        if L < 1: j += 1; continue
        cx += (pts[j][0] - cx) / L; cz += (pts[j][1] - cz) / L; s -= 1; P[s] = (cx, cz)
    print('@@ line starts at s=%d' % s); lo = min(P); a = np.array([P[i] for i in range(lo, 14531)]); return lo, a


def _seg(a, b, p):
    dx, dz = b[0] - a[0], b[1] - a[1]; t = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dz) / (dx * dx + dz * dz + 1e-9))); return math.hypot(a[0] + dx * t - p[0], a[1] + dz * t - p[1]), t


# ---- 取得 -------------------------------------------------------------------------------
def get(u):
    f = CACHE / u
    if not f.exists():
        if 'offline' in ARGS: raise FileNotFoundError(f)
        f.parent.mkdir(parents=True, exist_ok=True); q = urllib.request.Request(BASE + u, headers={'User-Agent': 'lrt-plateau-import/1.0', 'Accept-Encoding': 'gzip'})
        for i in range(3):
            try:
                with urllib.request.urlopen(q, timeout=40) as r: d = r.read(); gz = r.headers.get('Content-Encoding') == 'gzip'
                break
            except OSError:
                if i == 2: raise
                time.sleep(1 + i)
        if gz: import gzip; d = gzip.decompress(d)
        f.with_suffix('.part').write_bytes(d); f.with_suffix('.part').replace(f)
    return f.read_bytes()


def tiles(lo, line):
    """いちばん細かい段のタイルのうち、線路から WIDTH m 以内にかかるもの"""
    out, near = [], line[::20]
    def walk(n):
        kids = n.get('children', []); W, S, E, N = [math.degrees(v) for v in n['boundingVolume']['region'][:4]]; x0, z1 = to_xz(W, S); x1, z0 = to_xz(E, N)
        d = np.hypot(np.maximum(0, np.maximum(x0 - near[:, 0], near[:, 0] - x1)), np.maximum(0, np.maximum(z0 - near[:, 1], near[:, 1] - z1))).min()
        if d > WIDE: return
        if not kids: out.append(n['content'].get('uri') or n['content']['url'])
        for k in kids: walk(k)
    walk(json.loads(get('tileset.json'))['root']); return out


# ---- 3D Tiles（b3dm + Draco）を解く ------------------------------------------------------
_dll = None
def draco():
    global _dll
    if _dll: return _dll
    import addon_utils; addon_utils.enable('io_scene_gltf2'); from io_scene_gltf2.io.com.library import dll_path
    d = ctypes.cdll.LoadLibrary(str(dll_path('bf_intern_draco_bridge', 'Draco').resolve())); v, u, z, b = ctypes.c_void_p, ctypes.c_uint32, ctypes.c_size_t, ctypes.c_bool
    for n, r, a in (('Create', v, []), ('Release', None, [v]), ('Decode', b, [v, v, z]), ('ReadAttribute', b, [v, u, z, ctypes.c_char_p]), ('GetVertexCount', u, [v]), ('GetIndexCount', u, [v]), ('GetAttributeByteLength', z, [v, u]), ('CopyAttribute', None, [v, u, v]), ('ReadIndices', b, [v, z]), ('GetIndicesByteLength', z, [v]), ('CopyIndices', None, [v, v])):
        f = getattr(d, 'decoder' + n); f.restype = r; f.argtypes = a
    _dll = d; return d


def read_b3dm(b):
    _, L, fj, fb, bj, bb = struct.unpack('<6I', b[4:28]); o = 28; F = json.loads(b[o:o + fj]); o += fj + fb; T = json.loads(b[o:o + bj]); tb = b[o + bj:o + bj + bb]; g = b[o + bj + bb:]; n = F['BATCH_LENGTH']
    ty = {'BYTE': 'i1', 'UNSIGNED_BYTE': 'u1', 'SHORT': '<i2', 'UNSIGNED_SHORT': '<u2', 'INT': '<i4', 'UNSIGNED_INT': '<u4', 'FLOAT': '<f4', 'DOUBLE': '<f8'}
    col = lambda k: (lambda v: [None] * n if v is None else v if isinstance(v, list) else np.frombuffer(tb, ty[v['componentType']], n, v['byteOffset']).tolist())(T.get(k))
    jl = struct.unpack('<I', g[12:16])[0]; J = json.loads(g[20:20 + jl]); B = g[28 + jl:]; C = np.array(J.get('extensions', {}).get('CESIUM_RTC', {}).get('center', [0, 0, 0]) if 'RTC_CENTER' not in F else F['RTC_CENTER'], float)
    D = draco(); out = []
    for me in J['meshes']:
        for p in me['primitives']:
            e = p['extensions']['KHR_draco_mesh_compression']; bv = J['bufferViews'][e['bufferView']]; q = B[bv.get('byteOffset', 0):bv.get('byteOffset', 0) + bv['byteLength']]
            d = D.decoderCreate(); assert D.decoderDecode(d, q, len(q))
            def at(k, ct, t, w):
                i = e['attributes'][k]; assert D.decoderReadAttribute(d, i, ct, t); m = D.decoderGetAttributeByteLength(d, i); r = ctypes.create_string_buffer(m); D.decoderCopyAttribute(d, i, r); return np.frombuffer(r.raw, w)
            pos = at('POSITION', 5126, b'VEC3', '<f4').reshape(-1, 3).astype(float); a = J['accessors'][p['attributes']['_BATCHID']]; bid = at('_BATCHID', a['componentType'], b'SCALAR', {5121: 'u1', 5123: '<u2', 5125: '<u4', 5126: '<f4'}[a['componentType']]).astype(int)
            assert D.decoderReadIndices(d, 5125); m = D.decoderGetIndicesByteLength(d); r = ctypes.create_string_buffer(m); D.decoderCopyIndices(d, r); ix = np.frombuffer(r.raw, '<u4').reshape(-1, 3).astype(int); D.decoderRelease(d); out.append((pos, bid, ix))
    # 3D Tiles の規約：glTF は y-up、タイルは z-up
    X = []
    for pos, bid, ix in out:
        w = np.stack([pos[:, 0], -pos[:, 2], pos[:, 1]], 1); w += C if 'RTC_CENTER' in F else np.array([C[0], C[1], C[2]]); X.append((w, bid, ix))
    return n, col, X


def buildings(names):
    B = []
    with cf.ThreadPoolExecutor(6) as ex: raw = list(ex.map(get, names))
    print('@@ tiles %d, %.1f MB' % (len(raw), sum(map(len, raw)) / 1e6))
    for u, b in zip(names, raw):
        n, col, X = read_b3dm(b); ids, lod, use, mh, st, zm, nm = (col(k) for k in ('gml_id', '_lod', 'bldg:usage', 'bldg:measuredHeight', 'bldg:storeysAboveGround', '_zmin', 'gml:name'))
        for w, bid, ix in X:
            lo, la, h = ecef_to_llh(w); x, z = to_xz(lo, la); P = np.stack([x, h, z], 1); tb = bid[ix[:, 0]]
            for i in np.unique(tb): B.append(dict(id=ids[i], lod=lod[i], use=use[i], mh=mh[i], st=st[i], name=nm[i], tri=P[ix[tb == i]]))
    return B



# ---- 建物の外形 --------------------------------------------------------------------------
def outline(tri):
    """真下を向いた面の外周。いちばん大きい輪だけを使い、一直線上の点と 0.25m 未満の出入りは省く"""
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]); L = np.linalg.norm(n, axis=1) + 1e-9; y0 = tri[:, :, 1].min(); f = tri[(np.abs(n[:, 1]) / L > 0.7) & (tri[:, :, 1].max(1) < y0 + 0.4)]
    if not len(f): return None
    key = lambda p: (round(p[0] * 20), round(p[2] * 20)); E, V = {}, {}
    for t in f:
        k = [key(p) for p in t]
        if len(set(k)) < 3: continue
        for a, b, p in zip(k, k[1:] + k[:1], t):
            V[a] = (p[0], p[2])
            if (b, a) in E: E[(b, a)] -= 1; E[(b, a)] or E.pop((b, a))
            else: E[(a, b)] = E.get((a, b), 0) + 1
    nx = {}
    for a, b in E: nx.setdefault(a, []).append(b)
    best = None
    while nx:
        a = next(iter(nx)); loop = [a]; c = nx[a].pop(); nx[a] or nx.pop(a)
        while c != a and c in nx and len(loop) < 5000: loop.append(c); d = nx[c].pop(); nx[c] or nx.pop(c); c = d
        P = [V[k] for k in loop]
        if len(P) > 2 and c == a and (best is None or abs(area(P)) > abs(area(best))): best = P
    if best is None: return None
    P = best
    for tol in (0.08, 0.25):
        go = True
        while go and len(P) > 4 - (tol < 0.1):
            d = [(_seg(P[i - 1], P[(i + 1) % len(P)], P[i])[0], i) for i in range(len(P))]; m, i = min(d); go = m < tol
            if go: P = P[:i] + P[i + 1:]
    return P if area(P) > 0 else P[::-1]


area = lambda P: sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(P, P[1:] + P[:1])) / 2


def obb(P):
    a, b = max(zip(P, P[1:] + P[:1]), key=lambda e: math.dist(*e)); L = math.dist(a, b); u = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
    X = [p[0] * u[0] + p[1] * u[1] for p in P]; Z = [-p[0] * u[1] + p[1] * u[0] for p in P]; return max(X) - min(X), max(Z) - min(Z)


KINDS = ['house', 'apart', 'office', 'store', 'hotel', 'factory', 'public', 'shed', 'mixed']
def kind_of(use, A, h):
    k = {'住宅': 'house', '共同住宅': 'apart', '店舗等併用住宅': 'mixed', '店舗等併用共同住宅': 'mixed', '作業所併用住宅': 'house', '業務施設': 'office', '商業施設': 'store', '商業系複合施設': 'store', '宿泊施設': 'hotel', '工場': 'factory', '運輸倉庫施設': 'factory', '文教厚生施設': 'public', '官公庁施設': 'public'}.get(use)
    if A < 42 and h < 5: return 'shed'
    if k == 'house' and (A > 330 or h > 11.5): k = 'apart'
    if k is None: k = 'house' if A < 230 and h < 9.5 else 'apart' if h > 14 and A < 900 else 'factory' if A > 900 and h < 14 else 'office'
    return k


# ---- 塗りつぶし判定（1m 格子） ------------------------------------------------------------
class Grid:
    def __init__(s, x0, z0, x1, z1): s.o = (x0, z0); s.g = np.zeros((int(z1 - z0) + 1, int(x1 - x0) + 1), np.uint8)
    def cells(s, P):
        P = np.asarray(P, float) - s.o; a = np.maximum(0, np.floor(P.min(0)).astype(int)); b = np.minimum([s.g.shape[1] - 1, s.g.shape[0] - 1], np.ceil(P.max(0)).astype(int))
        if (b < a).any(): return None
        X, Z = np.meshgrid(np.arange(a[0], b[0] + 1) + 0.5, np.arange(a[1], b[1] + 1) + 0.5); r = np.zeros(X.shape, bool)
        for p, q in zip(P, np.roll(P, -1, 0)):
            if p[1] != q[1]: r ^= ((p[1] > Z) != (q[1] > Z)) & (X < (q[0] - p[0]) * (Z - p[1]) / (q[1] - p[1]) + p[0])
        return (slice(a[1], b[1] + 1), slice(a[0], b[0] + 1)), r
    def fill(s, P, v=1):
        c = s.cells(P)
        if c: s.g[c[0]] |= (c[1] * v).astype(np.uint8)
    def hit(s, P, v=255):
        c = s.cells(P)
        if not c or not c[1].any(): return 0.0
        return float(((s.g[c[0]] & v) > 0)[c[1]].mean())
    def strip(s, P, w, v=1):
        for a, b in zip(P, P[1:]):
            L = math.dist(a, b)
            if L > 0.01: nx, nz = -(b[1] - a[1]) / L * w / 2, (b[0] - a[0]) / L * w / 2; s.fill([(a[0] + nx, a[1] + nz), (b[0] + nx, b[1] + nz), (b[0] - nx, b[1] - nz), (a[0] - nx, a[1] - nz)], v)


def game_line():
    """game.js の WAYPOINTS から、駅東口〜陽東のゲーム内の線路（1m ごとの位置と方位）を作る"""
    import re
    t = (ROOT / 'js' / 'game.js').read_text(encoding='utf8'); W = json.loads('[' + re.sub(r'\s+', ' ', re.search(r'const WAYPOINTS = \[[^\n]*\n(.*?)\n  \];', t, re.S)[1]) + ']'); P = [(0.0, 0.0)]; c = tuple(map(float, W[0][:2])); carry = 0
    def walk(q):
        nonlocal c, carry
        L = math.dist(c, q); d = 1 - carry
        while d <= L: P.append((c[0] + (q[0] - c[0]) / L * d, c[1] + (q[1] - c[1]) / L * d)); d += 1
        carry = L - (d - 1); c = q
    for i in range(1, 4):
        (px, pz, R), a, b = W[i], W[i - 1], W[i + 1]; l1, l2 = math.dist((px, pz), a[:2]), math.dist((px, pz), b[:2]); u, v = ((px - a[0]) / l1, (pz - a[1]) / l1), ((b[0] - px) / l2, (b[1] - pz) / l2)
        ang = math.atan2(u[0] * v[1] - u[1] * v[0], u[0] * v[0] + u[1] * v[1]); tl = R * math.tan(abs(ang) / 2); g = math.copysign(1, ang); walk((px - u[0] * tl, pz - u[1] * tl))
        ox, oz = c[0] - u[1] * R * g, c[1] + u[0] * R * g; a0 = math.atan2(c[1] - oz, c[0] - ox); arc = R * abs(ang); d = 1 - carry
        while d <= arc: P.append((ox + math.cos(a0 + g * d / R) * R, oz + math.sin(a0 + g * d / R) * R)); d += 1
        carry = arc - (d - 1); c = (ox + math.cos(a0 + ang) * R, oz + math.sin(a0 + ang) * R)
    return np.array(P)


heads = lambda P: np.unwrap(np.arctan2(-np.gradient(P[:, 1]), np.gradient(P[:, 0])))
WEST = 2800                                             # ここから東はゲームの線路が実測と同じ形
CROSS = [168, 430, 830, 1530, 1890, 2130, 2490, 2772]   # ゲームの信号交差点（千鳥配置の停留場は交差点の両側）


STATION = [(-140, -460, -72, 640), (-80, -62, 13, 119), (-68, -72, 13, 2), (9, -18, 59, 66), (-78, 88, 40, 120), (-54, 118, 64, 142), (72, 6, 105, 34), (72, -60, 100, -32), (15, -76, 53, -48)]  # 作り込み済みの駅前（x0, z0, x1, z1）


def main():
    import bpy
    sys.path.insert(0, str(ROOT / 'assets' / 'blender')); t0 = time.time(); lo, line = load_line(); names = tiles(lo, line); B = buildings(names); G = game_line(); GH = heads(G); LH = heads(line); W = json.loads((ROOT / 'scripts' / 'west_line.json').read_text(encoding='utf8'))
    t = (ROOT / 'js' / 'route-data.js').read_text(encoding='utf8'); R = json.loads(t[t.index('{'):t.rindex('}') + 1]); un = lambda a, i: [(a[j] / 10, a[j + 1] / 10) for j in range(i, len(a), 2)]
    def proj(p): d = (line[:, 0] - p[0]) ** 2 + (line[:, 1] - p[1]) ** 2; i = int(d.argmin()); h = LH[i]; dx, dz = p[0] - line[i, 0], p[1] - line[i, 1]; return i + lo, dx * math.sin(h) + dz * math.cos(h), dx * math.cos(h) - dz * math.sin(h)
    def local(p, s): i = s - lo; h = LH[i]; dx, dz = p[0] - line[i, 0], p[1] - line[i, 1]; return dx * math.cos(h) - dz * math.sin(h), dx * math.sin(h) + dz * math.cos(h)      # (進行方向, 右)
    def world(q, s): h = GH[s]; return G[s, 0] + q[0] * math.cos(h) + q[1] * math.sin(h), G[s, 1] - q[0] * math.sin(h) + q[1] * math.cos(h)
    C = []
    for b in B:
        P = outline(b['tri']); T = b['tri']; y0 = T[:, :, 1].min(); h = float(T[:, :, 1].max() - y0)
        if P is None or len(P) < 3 or not 1.8 < h < 160: continue
        A = area(P); c = (sum(p[0] for p in P) / len(P), sum(p[1] for p in P) / len(P))
        if A < 12: continue
        s, l, _ = proj(c)
        if math.dist(c, line[s - lo]) > (WIDE if s < WEST else WIDTH): continue
        C.append(dict(b, P=P, A=A, c=c, s=s, l=l, h=h, y0=y0, k=kind_of(b['use'], A, h)))
    print('@@ in corridor', len(C), '%.1fs' % (time.time() - t0))

    # --- 1. 線形が実測の区間：いまの建物に実際の高さを与え、足りない建物を足す ---
    X0, X1 = int(line[:, 0].min()) - 700, int(line[:, 0].max()) + 700; Z0, Z1 = int(line[:, 1].min()) - 700, int(line[:, 1].max()) + 700; own = Grid(X0, Z0, X1, Z1); idx = np.full(own.g.shape, -1, np.int32); hm = {}
    for i, b in enumerate(C):
        q = own.cells(b['P'])
        if q: idx[q[0]][q[1]] = i
    used = set()
    def height(a):
        q = own.cells(un(a, 2)); own.fill(un(a, 2), 1)
        if not q or not q[1].any(): return 0
        v = idx[q[0]][q[1]]; n = len(v); v = v[v >= 0]
        if len(v) < n * 0.35: return 0
        u, k = np.unique(v, return_counts=True); used.update(int(i) for i, m in zip(u, k) if m > 0.25 * C[i]['A']); return round(max(((C[i]['h'], m) for i, m in zip(u, k)), key=lambda t: t[1])[0] * 10)
    hB = [height(a) for a in R['B']]; hE = [height(a) for a in R['E']['B']]
    for a in R['R'] + R['E']['R']: own.strip(un(a, 1), a[0] + 1, 2)
    own.strip([tuple(p) for p in line[2700 - lo:].tolist()][::5], 13, 2); own.strip([tuple(p) for p in line[10585 - lo:].tolist()][::5], 33, 2); own.strip([tuple(p) for p in line[2700 - lo:3150 - lo].tolist()][::5], 33, 2)
    for a in R['T']: own.strip(un(a, 1), 26, 2)
    own.fill(un(R['SCH'], 0), 2); more = []
    for i, b in enumerate(C):
        if b['s'] < WEST or i in used or b['A'] < 20 or b['s'] >= 13000 or own.hit(b['P']) > 0.04: continue
        more.append([b['s'], round(b['h'] * 10), KINDS.index(b['k'])] + [round(v * 10) for p in b['P'] for v in p]); own.fill(b['P'], 1)
    print('@@ heights B %d/%d E %d/%d, extra %d' % (sum(v > 0 for v in hB), len(hB), sum(v > 0 for v in hE), len(hE), len(more)))

    # --- 2. 駅東口〜陽東：線路からの距離と向きを保ったまま、ゲームの線路に沿わせる ---
    N = min(len(G), 3100); occ = Grid(-420, -460, 3200, 640); box = lambda x0, z0, x1, z1: [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]; g = [tuple(p) for p in G[:N].tolist()]
    occ.strip(g[100:][::4], 31.7); occ.strip(g[:104][::4], 24)
    for c in CROSS: occ.fill([world(q, c) for q in ((-11.2, -166), (11.2, -166), (11.2, 166), (-11.2, 166))])
    occ.fill([world(q, 1180) for q in ((-16, -290), (16, -290), (16, 290), (-16, 290))])                 # 国道4号
    for a, b, l0, l1 in ((936, 1084, -230, -110), (2566, 2800, 13, 400)): occ.fill([world(q, (a + b) // 2) for q in ((-(b - a) / 2, l0), ((b - a) / 2, l0), ((b - a) / 2, l1), (-(b - a) / 2, l1))])   # 駅東公園・ベルモール
    for q in STATION: occ.fill(box(*q))   # 線路と駅舎・広場・ライトキューブ・ウツノミヤテラス・通りの駅前端
    west = [b for b in C if b['s'] < WEST]; out, L2, drop, moved = [], [], 0, 0
    west.sort(key=lambda b: (min(abs(local(p, b['s'])[1]) for p in b['P']) >= 24, -b['A'] * b['h']))
    for b in west:
        s = b['s']; q = [local(p, s) for p in b['P']]; k = 1 if b['l'] > 0 else -1; e = min(k * p[1] for p in q); push = 0
        if s > 110 and e < 16.1:
            if e < 14.6: drop += 1; continue             # 街路の拡幅前の建物（測量は 2021 年）
            push = 16.1 - e
        ok = None
        for d in (0, 2, -2, 4, -4, 7, -7, 10, -10, 13, -13) if s > 130 else (0,):
            Q = [(p[0] + d, p[1] + k * push) for p in q]; w = [world(p, min(s, len(G) - 1)) for p in Q]
            if occ.hit(w) <= 0.05: ok = (d, Q, w); break
        if not ok: drop += 1; continue
        d, Q, w = ok; moved += d != 0; occ.fill(w); F = b['tri']; prism = b['lod'] == 1
        if not prism:   # 屋根まで平らなら外形＋高さで足りる
            n = np.cross(F[:, 1] - F[:, 0], F[:, 2] - F[:, 0]) / 2; vol = -float((F[:, :, 1].mean(1) - b['y0']) @ n[:, 1]); vol = abs(vol); prism = vol > 0.93 * b['A'] * b['h'] or b['A'] < 45
        rec = [s, round(b['h'] * 10), KINDS.index(b['k']), 0 if prism else 1] + [round(v * 10) for p in Q for v in p]; out.append(rec)
        if not prism: L2.append((b, s, d, k * push))
    print('@@ west placed %d (LOD2 mesh %d), dropped %d, shifted %d' % (len(out), len(L2), drop, moved))
    roads = []
    for r in W['roads']:
        P = [to_xz(*p) for p in r[2:]]; D = [P[0]]
        for a, b in zip(P, P[1:]): n = max(1, int(math.dist(a, b) / 12)); D += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(1, n + 1)]
        cur = []
        for p in D + [None]:
            v = p and proj(p); good = v and v[0] < WEST - 60 and math.hypot(v[1], v[2]) < 350 and (abs(v[1]) > 15.9 and abs(v[2]) < 1.5 if v[0] > 95 else abs(v[1]) > 13)
            if good: w = world((v[2] if v[0] < 2 else 0, v[1]), min(v[0], len(G) - 1)); good = not any(x0 < w[0] < x1 and z0 < w[1] < z1 for x0, z0, x1, z1 in STATION) and not (cur and math.dist(cur[-1][1], w) > 26)
            if good: cur.append((v[0], w))
            else:
                if len(cur) > 1:
                    K = [w for _, w in cur]; j = 1
                    while j < len(K) - 1:
                        if _seg(K[j - 1], K[j + 1], K[j])[0] < 0.25: K.pop(j)
                        else: j += 1
                    roads.append([round(r[0] * 10), cur[len(cur) // 2][0]] + [round(v * 10) for p in K for v in p]); occ.strip(K, r[0] + 1.5, 2)
                cur = []
    # あき地：駐車場と植木
    rnd = np.random.default_rng(9201); spots = []
    for i in range(34000):
        s = int(rnd.integers(60, WEST - 60)); l = float(rnd.uniform(22, 245)) * (1 if rnd.random() < 0.5 else -1); big = i < 9000; a, e = (8.5, 7) if big else (2.6, 2.6); w = [world(q, min(s, len(G) - 1)) for q in ((-a, l - e), (a, l - e), (a, l + e), (-a, l + e))]
        if occ.hit(w) == 0: occ.fill(w, 4); spots.append([s, round(l * 10), 1 if big else 0])
    print('@@ roads', len(roads), 'spots', len(spots), [sum(x[2] == i for x in spots) for i in (0, 1)])

    # --- 3. 屋根の形がある建物を区画ごとにまとめて GLB へ ---
    import lrt_common as lc
    lc.reset(); mats, objs, FAC = {}, [], {'house': 'house', 'apart': 'apart', 'office': 'office', 'store': 'panel', 'hotel': 'hotel', 'factory': 'factory', 'public': 'ribbon', 'shed': 'plain', 'mixed': 'brick'}; group = {}
    TINT = {'apart': ['#ffffff', '#efe3d2', '#d9c4ac', '#e3e6e8', '#c9a58a'], 'hotel': ['#f4ead8', '#d8d4cc', '#b98f72', '#ffffff'], 'office': ['#ffffff', '#dfe3e4', '#cdbfae', '#b7a18c'], 'house': ['#ffffff', '#efe2c8', '#dcd3c4', '#c7d2d3', '#e4cdb8'], 'factory': ['#ffffff', '#dfe8ec', '#ece6d4'], 'brick': ['#ffffff', '#e8cdb6', '#cdb2a0', '#d9d9d4', '#b98f72'], 'ribbon': ['#ffffff', '#e4ddd0', '#c9d3d8'], 'panel': ['#ffffff', '#e2e6e6', '#d6cfc2', '#8f979c'], 'plain': ['#efe9dc', '#d9d3c7']}
    rgb = lambda x: tuple(lc.lin(x))[:3] + (1,)
    for b, s, d, push in L2:
        T = b['tri']; hsh = sum(map(ord, b['id'])); f = FAC[b['k']]; f = ('office', 'ribbon', 'brick')[hsh % 3] if f == 'panel' and T[:, :, 1].max() - b['y0'] > 9 else f; tint = rgb(TINT[f][hsh % len(TINT[f])]); roof = rgb(['#5b5f66', '#6d5146', '#474b52', '#7c6a58'][hsh % 4]); flat = rgb('#a5a49f')
        n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); L = np.linalg.norm(n, axis=1); keep = L > 1e-3; T, n = T[keep], n[keep] / L[keep][:, None]; walls = {}
        wp = lambda p: (lambda q: (lambda w: (w[0], p[1] - b['y0'], w[1]))(world((q[0] + d, q[1] + push), s)))(local((p[0], p[2]), s))
        put = lambda m, tri, uv, c: group.setdefault((s // 200, m), []).append(([wp(p) for p in tri], uv, c))
        for t, v in zip(T, n):
            if v[1] < -0.3 and t[:, 1].max() < b['y0'] + 0.5: continue
            if abs(v[1]) > 0.3: put('plain', t, [(0, 0)] * 3, flat if v[1] > 0.985 or v[1] < 0 else roof); continue
            a = math.atan2(v[2], v[0]); u = (-math.sin(a), math.cos(a)); walls.setdefault((round(a / 0.05), round((t[0, 0] * math.cos(a) + t[0, 2] * math.sin(a)) * 2)), []).append((t, u))
        for tr in walls.values():
            u = tr[0][1]; X = [p[0] * u[0] + p[2] * u[1] for t, _ in tr for p in t]; x0, x1 = min(X), max(X); r = max(0.25, round((x1 - x0) / 13 * 4) / 4)
            for t, _ in tr: put(f if x1 - x0 > 1.6 else 'plain', t, [(-(p[0] * u[0] + p[2] * u[1] - x1) / (x1 - x0 + 1e-6) * r, (p[1] - b['y0']) / 13) for p in t], tint)
    for (ci, m), F in sorted(group.items()):
        me = bpy.data.meshes.new('m'); V = [(p[0], -p[2], p[1]) for t, _, _ in F for p in t]; me.from_pydata(V, [], [(i, i + 1, i + 2) for i in range(0, len(V), 3)])
        uv = me.uv_layers.new(name='UVMap').data; ca = me.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER').data; j = 0
        for t, q, c in F:
            for i in range(3): uv[j].uv = q[i]; ca[j].color = c; j += 1
        mt = mats.get(m) or mats.setdefault(m, bpy.data.materials.new('PLT_' + m)); me.materials.append(mt); o = bpy.data.objects.new('C%d_%s' % (ci, m), me); bpy.context.scene.collection.objects.link(o); objs.append(o)
    lc.MODELS = str(ROOT / 'assets' / 'models'); lc.export('plateau.glb', objs, quant=(14, 8, 8, 12))
    J = {'credit': '国土交通省 Project PLATEAU 宇都宮市 2023年度', 'K': KINDS, 'W': sorted(out, key=lambda a: a[0]), 'R': roads, 'P': spots, 'hB': hB, 'hE': hE, 'X': more}
    p = ROOT / 'js' / 'plateau-data.js'; p.write_text('// 出典：国土交通省 Project PLATEAU（3D都市モデル 宇都宮市 2023年度）を加工して作成。道路は © OpenStreetMap contributors。scripts/import_plateau.py が書き出す\nwindow.LRT_PLATEAU = ' + json.dumps(J, ensure_ascii=False, separators=(',', ':')) + ';\n', encoding='utf8', newline='\n')
    import gzip; print('@@ plateau-data.js', p.stat().st_size, 'gz', len(gzip.compress(p.read_bytes()))); print('@@ done %.1fs' % (time.time() - t0))


if __name__ == '__main__': main()
