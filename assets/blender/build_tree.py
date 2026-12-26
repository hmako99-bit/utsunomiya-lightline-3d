"""街路樹 street_tree.glb

幹→大枝→小枝を実際に枝分かれさせ、葉むらの板を小枝の先だけに付ける（芯の塊は使わない）。
Tree_A ケヤキ（扇形に開く） / Tree_B 丸い樹冠（クスノキ・モミジバフウ風） / Tree_C 株立ちの若木（駅前広場）
TreeLow_* は同じ枝ぶりから作る遠景用。高さ H=7m
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lrt_common import *

UP = Vector((0, 1, 0))
SPEC = {
    # 幹の高さ, 大枝の本数, 開き角, 枝の長さ, 小枝, 板の数, 板の大きさ, 株立ち
    'A': dict(seed=5, H=7.0, fork=0.27, limbs=8, open=(0.16, 0.62), llen=0.60, subs=6, cards=780, size=0.335, bark='#7d7468', stems=1, droop=0.10),
    'B': dict(seed=12, H=7.0, fork=0.30, limbs=12, open=(0.25, 1.28), llen=0.37, subs=5, cards=820, size=0.32, bark='#6d5f50', stems=1, droop=0.0),
    'C': dict(seed=23, H=7.0, fork=0.36, limbs=9, open=(0.20, 0.85), llen=0.36, subs=4, cards=470, size=0.285, bark='#8f8a80', stems=3, droop=0.16),
}


def grow(D):
    """枝の折れ線 [(点列, 太さ列)] と、葉の付く点 [(位置, 枝の向き, 房の番号)]"""
    r = random.Random(D['seed'])
    H = D['H']
    B, L = [], []
    def turn(d, a, t):
        x = d.cross(UP if abs(d.y) < 0.95 else Vector((1, 0, 0))).normalized()
        y = d.cross(x)
        return (d * math.cos(a) + (x * math.cos(t) + y * math.sin(t)) * math.sin(a)).normalized()
    def path(p, d, l, n, bend, up):
        P = [p.copy()]
        for i in range(n):
            d = (d + Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-1, 1))) * bend + UP * up).normalized()
            p = p + d * l / n
            P.append(p.copy())
        return P, d
    cl = 0
    for st in range(D['stems']):
        a = st * 2.4
        base = Vector((math.cos(a), 0, math.sin(a))) * (0.10 if D['stems'] > 1 else 0)
        lean = (UP + Vector((math.cos(a), 0, math.sin(a))) * (0.16 if D['stems'] > 1 else 0.02)).normalized()
        R = H * (0.0125 if D['stems'] > 1 else 0.0225)
        top = 0.80 if D['open'][1] > 0.8 else 0.52
        T, _ = path(base, lean, H * top, 7, 0.045, 0.03)
        B.append((T, [R * (1.45 if i == 0 else 1) * (1 - 0.80 * (i / 7) ** 1.2) for i in range(8)], 0))
        nl = max(3, D['limbs'] // D['stems'])
        for i in range(nl):
            u = (i + 0.5) / nl
            h = D['fork'] + (top - 0.04 - D['fork']) * (u if D['open'][1] > 0.8 else u * 0.72)
            k = h / top * 7
            j = min(6, int(k))
            p = T[j].lerp(T[j + 1], k - j)
            ang = D['open'][1] + (D['open'][0] - D['open'][1]) * u
            az = i * 2.399 + st * 1.3 + r.uniform(-0.25, 0.25)
            ln = H * D['llen'] * (1 - 0.42 * u if D['open'][1] > 0.8 else r.uniform(0.86, 1.06)) * r.uniform(0.9, 1.08)
            d = turn(UP, ang, az)
            P, e = path(p, d, ln, 5, 0.10, 0.05)
            rr = R * (0.52 - 0.18 * u)
            B.append((P, [rr * (1 - 0.82 * q / 5) for q in range(6)], 1))
            for m in range(D['subs']):
                t = 0.36 + 0.64 * (m + 0.6) / D['subs']
                q = min(4, int(t * 5))
                s = P[q].lerp(P[q + 1], t * 5 - q)
                dd = turn((P[q + 1] - P[q]).normalized(), r.uniform(0.55, 1.05), m * 2.4 + i)
                dd = (dd + UP * 0.18).normalized()
                sl = ln * r.uniform(0.26, 0.42) * (1.15 - 0.4 * t)
                S, _ = path(s, dd, sl, 3, 0.18, 0.02)
                B.append((S, [rr * 0.34, rr * 0.24, rr * 0.14, rr * 0.05], 2))
                for w in (0.30, 0.62, 0.98):
                    z = min(2, int(w * 3))
                    L.append((S[z].lerp(S[z + 1], w * 3 - z), dd, cl))
                cl += 1
            L.append((P[-1], e, cl)); cl += 1
        L.append((T[-1], UP, cl)); cl += 1
    return B, L


def cards(D, L, n, scale, seed):
    """葉むらの板：葉の付く点のまわりに散らす。[(中心, x軸, y軸, 半幅)]"""
    r = random.Random(seed)
    H, out = D['H'], []
    order = list(range(len(L)))
    r.shuffle(order)
    for i in range(n):
        p, d, _ = L[order[i % len(L)]]
        g = Vector((r.gauss(0, 1), r.gauss(0, 0.62), r.gauss(0, 1))) * D['size'] * 0.42
        c = p + g + Vector((0, -D['droop'] * r.random(), 0))
        z = (Vector((r.uniform(-1, 1), r.uniform(0.0, 1.5), r.uniform(-1, 1)))).normalized()      # 葉は上を向きたがる
        x = z.cross(d if abs(z.dot(d)) < 0.9 else Vector((1, 0, 0))).normalized()
        out.append((c, x, z.cross(x), D['size'] * r.uniform(0.78, 1.18) * scale))
    return out


def tree(name, D, lod=0):
    B, L = grow(D)
    H = D['H']
    b = MB()
    for P, R, lv in B:
        if lod and lv == 2: continue
        seg = ((9, 5, 3), (5, 3, 3))[lod][lv]
        if lod: P, R = P[::2] + ([P[-1]] if len(P) % 2 == 0 else []), R[::2] + ([R[-1]] if len(R) % 2 == 0 else [])
        k = len(b.v)
        b.tube('LRT_Plain', P, R, seg, D['bark'], caps='')
    K = cards(D, L, int(D['cards'] * (0.20 if lod else 1)), 1.95 if lod else 1.0, D['seed'] + 1)
    full = cards(D, L, D['cards'], 1.0, D['seed'] + 1)
    pts = [c for c, *_ in full]
    C = sum(pts, Vector()) / len(pts)
    ex = [max(0.5, sorted(abs(p[a] - C[a]) for p in pts)[int(len(pts) * 0.94)]) for a in range(3)]
    def occl(p):
        """上と外側にどれだけ葉が重なるか（樹冠の中の暗さ）"""
        o = 0.0
        out = (p - C); out = out.normalized() if out.length > 0.05 else UP
        for q in pts:
            e = q - p
            l = e.length
            if 0.12 < l < 2.0:
                e /= l
                o += max(0, e.dot(UP) - 0.25) * (1 - l / 2.0) + max(0, e.dot(out) - 0.35) * (1 - l / 2.0) * 0.6
        return o
    O = [occl(c) for c, *_ in K]
    md = sorted(O)[int(len(O) * 0.9)]
    r = random.Random(3)
    for (c, x, y, w), o in zip(K, O):
        g = clamp(1.04 - 0.72 * o / md, 0.30, 1.04) * r.uniform(0.90, 1.08)
        e = Vector(((c.x - C.x) / ex[0], (c.y - C.y) / ex[1] + 0.25, (c.z - C.z) / ex[2]))
        e = e.normalized() if e.length > 0.05 else UP
        z = x.cross(y)
        z = z if z.dot(e) > 0 else -z
        n = (e * 0.78 + z * 0.42 + UP * 0.10).normalized()              # 樹冠の球＋葉の向き
        k = len(b.v)
        warm = r.uniform(-0.05, 0.05)
        b.quad('LRT_Leaf', [c - x * w - y * w, c + x * w - y * w, c + x * w + y * w, c - x * w + y * w], (g * (1 + warm), g, g * (0.92 - warm)), [(0, 0), (1, 0), (1, 1), (0, 1)])
        for i, (u, v) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
            b.vn[k + i] = (n + (x * u + y * v) * 0.22).normalized()
    # 枝の付け根側を暗く
    return b.obj(name, angle=180)


def hedge():
    """中央帯の低い植え込み（長さ2.5m×幅1.1m×高さ0.6m）。刈り込んだ芯に葉の板を重ねる"""
    r = random.Random(9)
    b = MB()
    W, H, D = 2.5, 0.50, 0.42
    pr = [(D, 0.0), (D * 1.05, 0.22), (D * 0.98, H * 0.80), (D * 0.72, H), (0, H * 1.06), (-D * 0.72, H), (-D * 0.98, H * 0.80), (-D * 1.05, 0.22), (-D, 0.0)]
    X = [-W / 2 + W * i / 4 for i in range(5)]
    b.loft([[(x, y * (1 + 0.05 * math.sin(x * 5 + 1)), z * (1 + 0.05 * math.sin(x * 4))) for z, y in pr] for x in X], lambda i, j: ('LRT_Plain', '#1d2a12'), closed=False, flip=False)
    n = 84
    for i in range(n):
        t = r.random()
        a = r.uniform(-0.15, math.pi + 0.15)
        c = Vector((-W / 2 + W * (i + r.random()) / n, 0.20 + max(-0.10, math.sin(a)) * 0.34, math.cos(a) * D * 1.02))
        nn = Vector((r.uniform(-0.5, 0.5), max(0.15, math.sin(a)) + 0.2, math.cos(a) + r.uniform(-0.4, 0.4))).normalized()
        x = nn.cross(Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-1, 1)))).normalized(); y = nn.cross(x)
        w = r.uniform(0.17, 0.25)
        g = (0.55 + 0.50 * clamp((c.y - 0.05) / 0.5, 0, 1)) * r.uniform(0.85, 1.1)
        k = len(b.v)
        b.quad('LRT_Leaf', [c - x * w - y * w, c + x * w - y * w, c + x * w + y * w, c - x * w + y * w], (g, g, g * 0.9), [(0, 0), (1, 0), (1, 1), (0, 1)])
        e = Vector((0, math.sin(a) + 0.35, math.cos(a) * 0.9)).normalized()
        for q in range(4): b.vn[k + q] = (e + nn * 0.3).normalized()
    return b.obj('Hedge', angle=180)


reset()
want = [a for a in args() if a in SPEC] or list(SPEC)
O = [tree('Tree_' + k, SPEC[k]) for k in want]
W = [tree('TreeLow_' + k, SPEC[k], 1) for k in want]
E = [] if want != list(SPEC) else [hedge()]
export('street_tree.glb', O + W + E)
for o in E: o.location.x = 40
if 'norender' not in args():
    for i, o in enumerate(O + W): o.location.x = (i - (len(O + W) - 1) / 2) * 6.4
    stage()
    shot('tree_all', (0, 2.6, 34), (0, 3.4, 0), 36)
    x = O[0].location.x
    shot('tree_near', (x + 1.5, 1.7, 10.5), (x + 2.6, 3.7, 0), 30)
