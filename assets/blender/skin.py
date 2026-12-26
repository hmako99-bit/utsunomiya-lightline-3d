"""曲面スキン：断面と平面形を式で持ち、塗り分け線・窓・ドアの輪郭に沿って面を切る。

(q, v) … q=車体に沿った長さ（後端→先頭中央）、v=断面に沿った長さ（ほぼ高さ）。
境界線を拘束条件にした三角形分割なので、曲線の塗り分けがギザギザにならない。
法線は式から直接求めるため、映り込みが面の割り方に影響されない。
"""
from lrt_common import *
from mathutils.geometry import delaunay_2d_cdt
from bisect import bisect_right


def interp(K, x):
    """単調3次補間（段差の出ない輪郭線）"""
    n = len(K)
    if x <= K[0][0]: return K[0][1]
    if x >= K[-1][0]: return K[-1][1]
    i = next(k for k in range(n - 1) if x <= K[k + 1][0])
    d = [(K[k + 1][1] - K[k][1]) / (K[k + 1][0] - K[k][0]) for k in range(n - 1)]
    m = [d[0]] + [0 if d[k - 1] * d[k] <= 0 else 2 * d[k - 1] * d[k] / (d[k - 1] + d[k]) for k in range(1, n - 1)] + [d[-1]]
    h = K[i + 1][0] - K[i][0]
    t = (x - K[i][0]) / h
    return (2 * t ** 3 - 3 * t * t + 1) * K[i][1] + (t ** 3 - 2 * t * t + t) * h * m[i] + (-2 * t ** 3 + 3 * t * t) * K[i + 1][1] + (t ** 3 - t * t) * h * m[i + 1]


def lut(T, x):
    """[(x, y...)] の表引き（線形）"""
    k = [t[0] for t in T]
    i = clamp(bisect_right(k, x) - 1, 0, len(T) - 2)
    a, b = T[i], T[i + 1]
    t = clamp((x - a[0]) / max(1e-9, b[0] - a[0]), 0, 1)
    return [a[j] + (b[j] - a[j]) * t for j in range(1, len(a))]


def smooth_curve(P, n=12, closed=False):
    """点列を通る滑らかな曲線（Catmull-Rom）"""
    out, m = [], len(P)
    g = (lambda i: P[i % m]) if closed else (lambda i: P[clamp(i, 0, m - 1)])
    for i in range(m if closed else m - 1):
        a, b, c, d = g(i - 1), g(i), g(i + 1), g(i + 2)
        for k in range(n):
            t = k / n
            out.append(tuple(0.5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t ** 3) for j in range(len(b))))
    if not closed:
        out.append(tuple(P[-1]))
    return out


def round_rect(x0, x1, y0, y1, r, n=3):
    out = []
    for cx, cy, a0 in ((x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180), (x1 - r, y0 + r, 270)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            out.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    return out


def inside(P, x, y):
    r, j = False, len(P) - 1
    for i in range(len(P)):
        if (P[i][1] > y) != (P[j][1] > y) and x < (P[j][0] - P[i][0]) * (y - P[i][1]) / (P[j][1] - P[i][1]) + P[i][0]:
            r = not r
        j = i
    return r


def offset_poly(P, d):
    """多角形を外へ d だけ広げる（反時計回り）"""
    n, out = len(P), []
    for i in range(n):
        a, b, c = P[i - 1], P[i], P[(i + 1) % n]
        u = Vector((b[0] - a[0], b[1] - a[1]))
        w = Vector((c[0] - b[0], c[1] - b[1]))
        if u.length < 1e-6 or w.length < 1e-6:
            out.append(b); continue
        u.normalize(); w.normalize()
        m = Vector((u.y + w.y, -(u.x + w.x)))
        m = m.normalized() * (d / max(0.5, m.length / 2))
        out.append((b[0] + m.x, b[1] + m.y))
    return out


class Skin:
    def __init__(s, sec, x0, xs, tip=None, xe=None, a=2.6, b=3.7):
        """sec=[(y, 半幅)] 断面、x0=後端、xs=直線部の終わり、tip=[(y, 先端x)] で先頭部を付ける"""
        s.x0, s.xs, s.tip = x0, xs, tip
        D = smooth_curve([(y, z) for y, z in sec], 24)
        v, s.V = D[0][0], []
        for i, (y, z) in enumerate(D):
            if i:
                v += math.hypot(y - D[i - 1][0], z - D[i - 1][1])
            s.V.append((v, y, z))
        s.Y = [(y, v) for v, y, z in s.V]
        s.v0, s.v1 = s.V[0][0], s.V[-1][0]
        s.q0 = xs - x0
        s.PL = [(s.q0, 0.0, 1.0)]
        if tip:   # 平面形：超楕円を長さで並べ直す（基準は最も長い高さ）
            L, W, q, N = max(t for _, t in tip) - xs, max(z for _, z in sec), s.q0, 700
            pu, pw = 0.0, 1.0
            for i in range(1, N + 1):
                t = i / N * math.pi / 2
                u, w = math.sin(t) ** (2 / a), math.cos(t) ** (2 / b) if i < N else 0.0
                q += math.hypot((u - pu) * L, (w - pw) * W)
                s.PL.append((q, u, w)); pu, pw = u, w
        s.q1 = s.PL[-1][0]
        s.PU = [(u, q) for q, u, w in s.PL]
        s.PW = [(w, q) for q, u, w in s.PL][::-1]
        if tip:
            s.T = [(s.V[0][1] + (s.V[-1][1] - s.V[0][1]) * i / 400, interp(tip, s.V[0][1] + (s.V[-1][1] - s.V[0][1]) * i / 400)) for i in range(401)]

    def yv(s, y): return lut(s.Y, y)[0]
    def sec(s, v): return lut(s.V, v)

    def pos(s, q, v):
        y, z = s.sec(v)
        if q <= s.q0 or not s.tip:
            return Vector((s.x0 + q, y, z))
        u, w = lut(s.PL, q)
        return Vector((s.xs + (lut(s.T, y)[0] - s.xs) * u, y, z * w))

    def nrm(s, q, v):
        e = 0.012
        qa, qb, va, vb = max(0, q - e), min(s.q1, q + e), max(s.v0, v - e), min(s.v1, v + e)
        du = s.pos(qb, v) - s.pos(qa, v)
        if s.tip and q > s.q1 - 1e-4:
            du = Vector((0, 0, -1))
        n = du.cross(s.pos(q, vb) - s.pos(q, va))
        return n.normalized() if n.length > 1e-12 else Vector((0, 1, 0))

    def fx(s, x, y):
        """側面図の (x, y) → (q, v)"""
        if x <= s.xs or not s.tip:
            return (x - s.x0, s.yv(y))
        return (lut(s.PU, clamp((x - s.xs) / (lut(s.T, y)[0] - s.xs), 0, 1))[0], s.yv(y))

    def fz(s, z, y):
        """正面図の (|z|, y) → (q, v)"""
        return (lut(s.PW, clamp(z / s.sec(s.yv(y))[1], 0, 1))[0], s.yv(y))

    def mesh(s, curves, polys, step):
        """curves=開いた線, polys=閉じた輪郭。step(q, v) は点の間隔。(点, 三角形) を返す"""
        pts, edges = [], []
        def add(P, closed):
            k = len(pts)
            pts.extend(Vector(p) for p in P)
            n = len(P)
            edges.extend((k + i, k + (i + 1) % n) for i in range(n if closed else n - 1))
        def dense(a, b):
            n = max(1, round(math.hypot(b[0] - a[0], b[1] - a[1]) / (step((a[0] + b[0]) / 2, (a[1] + b[1]) / 2))))
            return [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n)]
        # 外周。先頭の中央は左右で同じ点になるよう一定間隔
        vs = [s.v0 + (s.v1 - s.v0) * i / 34 for i in range(35)]
        c = [(0, s.v0), (s.q1, s.v0), (s.q1, s.v1), (0, s.v1)]
        rim = []
        q = 0.0
        while q < s.q1 - 0.03:
            rim.append((q, s.v0)); q += step(q, s.v0)
        rim += [(s.q1, v) for v in vs[:-1]] if s.tip else dense(c[1], c[2])
        top = []
        q = 0.0
        while q < s.q1 - 0.03:
            top.append((q, s.v1)); q += step(q, s.v1)
        rim += [c[2]] + top[::-1][:-1] + dense(c[3], c[0])
        s.top = top + [c[2]]
        add(rim, True)
        for P in curves: add(P, False)
        for P in polys: add(P, True)
        nb = len(pts)
        cell = {}
        def put(p):
            cell.setdefault((int(p[0] / 0.1), int(p[1] / 0.1)), []).append(p)
        for a, b in edges:
            d = (pts[b] - pts[a]).length
            for i in range(int(d / 0.05) + 1):
                put(pts[a].lerp(pts[b], i * 0.05 / d if d > 1e-9 else 0))
        def free(p, r):
            n = int(r / 0.1) + 1
            for i in range(-n, n + 1):
                for j in range(-n, n + 1):
                    for o in cell.get((int(p[0] / 0.1) + i, int(p[1] / 0.1) + j), ()):
                        if (o[0] - p[0]) ** 2 + (o[1] - p[1]) ** 2 < r * r: return False
            return True
        v, row = s.v0, 0
        while v < s.v1:
            q = 0.0
            hs = 1e9
            while q < s.q1:
                h = step(q, v); hs = min(hs, h)
                p = (q + (h / 2 if row % 2 else 0), v)
                if p[0] < s.q1 - 0.02 and free(p, h * 0.62):
                    pts.append(Vector(p)); put(Vector(p))
                q += h * 0.9
            v += hs * 0.8; row += 1
        V, _, F, *_ = delaunay_2d_cdt(pts, edges, [], 0, 1e-5)
        out = []
        for f in F:
            a, b, c_ = (V[i] for i in f)
            ar = (b - a).cross(c_ - a)
            if abs(ar) < 1e-9: continue
            out.append(tuple(f) if ar > 0 else tuple(f[::-1]))
        return V, out

    def emit(s, b, V, F, pick, side=1, off=0.0, flip=False):
        """pick(重心の x, y, z, q, v) → (素材, 色) か None。side=-1 で左右反転"""
        ids = {}
        for f in F:
            q = sum(V[i].x for i in f) / 3
            v = sum(V[i].y for i in f) / 3
            p = s.pos(q, v)
            k = pick(p.x, p.y, p.z, q, v)
            if not k: continue
            L = []
            for i in f:
                key = (i, k)
                if key not in ids:
                    n = s.nrm(V[i].x, V[i].y)
                    P = s.pos(V[i].x, V[i].y) + n * off
                    n = -n if flip else n
                    j = b.add((P.x, P.y, P.z * side))
                    b.vn[j] = Vector((n.x, n.y, n.z * side))
                    ids[key] = j
                L.append(ids[key])
            b.face(L if (side > 0) != flip else L[::-1], k[0], k[1], True)

    def at(s, q, v, side=1, off=0.0):
        n = s.nrm(q, v)
        p = s.pos(q, v) + n * off
        return Vector((p.x, p.y, p.z * side)), Vector((n.x, n.y, n.z * side))

    def reveal(s, b, P, side, a, c, mat, col, closed=True):
        """開口の見込み：表面から a の位置と c の位置を結ぶ"""
        n = len(P)
        for i in range(n if closed else n - 1):
            p, r = P[i], P[(i + 1) % n]
            Q = [s.at(*p, side, a)[0], s.at(*r, side, a)[0], s.at(*r, side, c)[0], s.at(*p, side, c)[0]]
            b.quad(mat, Q, col, two=True)

    def ribbon(s, b, mat, P, w, col, side, off, uv=None):
        """(q, v) の線に沿う細い帯"""
        lo, hi = [], []
        for i, p in enumerate(P):
            a, c = P[max(0, i - 1)], P[min(len(P) - 1, i + 1)]
            d = Vector((c[0] - a[0], c[1] - a[1])).normalized()
            for L, k in ((lo, -1), (hi, 1)):
                j = b.add(s.at(p[0] - d.y * w / 2 * k, p[1] + d.x * w / 2 * k, side, off)[0])
                b.vn[j] = s.at(p[0], p[1], side)[1]
                L.append(j)
        for i in range(len(P) - 1):
            L = [lo[i], lo[i + 1], hi[i + 1], hi[i]]
            b.face(L if side > 0 else L[::-1], mat, col, True)
