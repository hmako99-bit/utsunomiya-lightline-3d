"""道路まわりの植栽と足もと streetscape.glb: [norender] [noexport]

Planter_A..C … 中央帯の植栽帯 8m×1.5m（面取りした縁石ブロック・土・高さの違う低木・下草）
PlanterLow_* … 同じ配置から作る遠景用
TreePit      … 歩道の植樹ます 1.3m角（縁石・土・下草）   PoleBase … 柱の根巻きコンクリート
どれも接地面が y=0、長手が x
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lrt_common import *

UP = Vector((0, 1, 0))
# 低木の種類：(葉の色, 芯の色, 葉の大きさ, 縦横比, 刈り込みの強さ)
KIND = {
    'satsuki': ((0.56, 0.66, 0.44), '#1c2a12', 0.108, 0.80, 0.9),     # サツキ：丸く刈り込む
    'tsuge': ((0.70, 0.86, 0.46), '#24341a', 0.092, 0.95, 1.0),       # ツゲ：明るく細かい
    'abelia': ((0.96, 1.00, 0.52), '#2a3315', 0.125, 1.10, 0.35),     # アベリア：枝先が乱れる
    'shari': ((0.40, 0.54, 0.38), '#18240f', 0.120, 1.00, 0.6),       # シャリンバイ：濃い緑
    'nanten': ((0.98, 0.62, 0.40), '#2b1d13', 0.105, 1.20, 0.4),      # オタフクナンテン：赤みがさす
}
# (種類, x, z, 半径x, 半径z, 高さ)
MIX = {
    'A': [('satsuki', -3.15, 0.02, 0.62, 0.50, 0.46), ('satsuki', -2.15, -0.06, 0.66, 0.50, 0.52), ('tsuge', -1.10, 0.05, 0.56, 0.47, 0.40), ('shari', -0.10, -0.03, 0.62, 0.50, 0.66), ('abelia', 0.95, 0.04, 0.60, 0.50, 0.55), ('satsuki', 1.98, -0.04, 0.64, 0.50, 0.47), ('satsuki', 3.05, 0.04, 0.66, 0.48, 0.52)],
    'B': [('tsuge', -3.25, -0.02, 0.50, 0.44, 0.36), ('shari', -2.35, 0.05, 0.60, 0.49, 0.62), ('nanten', -1.50, -0.12, 0.42, 0.38, 0.36), ('satsuki', -0.55, 0.02, 0.70, 0.50, 0.50), ('satsuki', 0.60, -0.04, 0.68, 0.50, 0.46), ('abelia', 1.80, 0.02, 0.66, 0.50, 0.58), ('nanten', 2.68, 0.14, 0.40, 0.36, 0.34), ('tsuge', 3.38, -0.04, 0.44, 0.42, 0.40)],
    'C': [('abelia', -3.05, 0.0, 0.68, 0.50, 0.54), ('satsuki', -1.90, 0.04, 0.68, 0.50, 0.48), ('satsuki', -0.80, -0.05, 0.62, 0.50, 0.53), ('nanten', 0.08, 0.10, 0.42, 0.40, 0.38), ('tsuge', 0.95, -0.02, 0.62, 0.48, 0.42), ('tsuge', 1.95, 0.03, 0.60, 0.48, 0.44), ('shari', 3.05, -0.02, 0.66, 0.50, 0.64)],
}
L, W, R0, CW, CH = 4.0, 0.75, 0.42, 0.15, 0.19                        # 半長, 半幅, 角の丸み, 縁石の幅, 高さ


def outline(l, w, r, n):
    """角丸の輪郭。[(点, 外向き)] を等間隔ではなく直線部と角ごとに返す"""
    out = []
    for cx, cz, a0 in ((l - r, w - r, 0), (-(l - r), w - r, 90), (-(l - r), -(w - r), 180), (l - r, -(w - r), 270)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            out.append((Vector((cx + r * math.cos(a), 0, cz + r * math.sin(a))), Vector((math.cos(a), 0, math.sin(a)))))
    return out


def kerb(b, l, w, r, cw, ch, block, n, seed, base='#aeaba2', low=False):
    """縁石：面取りした断面を輪郭に沿って、ブロックごとに目地を空けて並べる"""
    rn = random.Random(seed)
    P = outline(l, w, r, n)
    runs = []
    for i in range(len(P)):
        (p, u), (q, v) = P[i], P[(i + 1) % len(P)]
        d = (q - p).length
        k = 1 if low else max(1, round(d / block))
        for j in range(k):
            a, c = j / k, (j + 1) / k
            runs.append((p.lerp(q, a), u.lerp(v, a).normalized(), p.lerp(q, c), v if c == 1 else u.lerp(v, c).normalized(), k > 1))
    c0 = Vector(lin(base))
    bv = 0.022
    prof = [(0, 0.0), (0, ch - bv), (-bv, ch), (-cw + bv * 0.6, ch), (-cw, ch - bv * 0.6), (-cw, ch - 0.07)] if not low else [(0, 0.0), (0, ch - 0.01), (-0.02, ch), (-cw, ch), (-cw, ch - 0.07)]
    for p, u, q, v, straight in runs:
        t = (q - p).normalized() * (0.0035 if straight and not low else 0)
        g = rn.uniform(0.86, 1.06)
        dk = rn.uniform(0.0, 0.10)
        A = [p + t + u * o + UP * y for o, y in prof]
        B = [q - t + v * o + UP * y for o, y in prof]
        for i in range(len(prof) - 1):
            s = g * (0.72 - dk if i == 0 else 1.0)                    # 車道側の立ち上がりは汚れて暗い
            col = tuple(x * s * w for x, w in zip(c0, (1.0, 1.0, 0.985)))
            b.quad('LRT_Plain', [B[i], A[i], A[i + 1], B[i + 1]], col)


def soil(b, l, w, nx, nz, y0, dome, seed, mound=()):
    r = random.Random(seed)
    cols = [lin('#57432f'), lin('#453525'), lin('#665039'), lin('#51422e')]
    V = {}
    for i in range(nx + 1):
        for j in range(nz + 1):
            x, z = -l + 2 * l * i / nx, -w + 2 * w * j / nz
            e = min(1, 4 * min(i / nx, 1 - i / nx) * nx / 6) * min(1, 2.4 * min(j / nz, 1 - j / nz))
            V[i, j] = Vector((x, y0 + dome * e + r.uniform(-0.008, 0.012), z))
    for i in range(nx):
        for j in range(nz):
            c = cols[r.randrange(4)]
            b.quad('LRT_Plain', [V[i, j + 1], V[i + 1, j + 1], V[i + 1, j], V[i, j]], c)


def shrub(b, r, kind, x, z, rx, rz, h, y0, cards, big=1.0, core=True):
    """低木1株：暗い芯の上に、葉むらの板を表面と少し内側へ重ねる"""
    leaf, dark, size, tall, trim = KIND[kind]
    if core:
        b.ball('LRT_Plain', (x, y0 + h * 0.36, z), (rx * 0.72, h * 0.46, rz * 0.72), dark, 9, 5)
    tint = 1 + r.uniform(-0.08, 0.08)
    lump = [r.uniform(0, 6.28) for _ in range(3)]
    for i in range(cards):
        u = (i + 0.5) / cards                                         # 上から下へ均等に散らす（らせん）
        el = math.asin(1 - 1.42 * u)
        a = i * 2.39996 + r.uniform(-0.25, 0.25)
        n = Vector((math.cos(el) * math.cos(a), math.sin(el), math.cos(el) * math.sin(a)))
        lm = 1 + 0.10 * math.sin(3 * a + lump[0]) * math.cos(el) + 0.07 * math.sin(5 * a + lump[1])
        out = r.uniform(0.90, 1.0 + 0.16 * (1 - trim)) * lm
        inner = r.random() < 0.22
        if inner: out *= 0.80
        c = Vector((x + n.x * rx * out, y0 + max(0.02, h * 0.42 + n.y * h * 0.56 * out), z + n.z * rz * out))
        nn = (Vector((n.x / rx, n.y / h * 1.4, n.z / rz)).normalized() * 1.0 + Vector((r.uniform(-1, 1), r.uniform(-0.3, 1), r.uniform(-1, 1))) * (0.42 + 0.45 * (1 - trim))).normalized()
        t = nn.cross(Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-1, 1)))).normalized()
        s = nn.cross(t)
        w = size * r.uniform(0.80, 1.22) * big
        hh = clamp((c.y - y0) / h, 0, 1)
        g = (0.50 + 0.86 * hh ** 0.9) * (0.62 if inner else 1.0) * r.uniform(0.82, 1.14) * tint
        warm = r.uniform(-0.07, 0.10) + (0.10 if hh > 0.75 and r.random() < 0.35 else 0)          # 新芽は黄みがかる
        col = (leaf[0] * g * (1 + warm), leaf[1] * g, leaf[2] * g * (1 - warm))
        k = len(b.v)
        b.quad('LRT_Leaf', [c - t * w - s * w * tall, c + t * w - s * w * tall, c + t * w + s * w * tall, c - t * w + s * w * tall], col, [(0, 0), (1, 0), (1, 1), (0, 1)])
        e = Vector((n.x, n.y * 0.9 + 0.35, n.z)).normalized()
        for q, (p1, p2) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
            b.vn[k + q] = (e * 0.8 + nn * 0.35 + (t * p1 + s * p2) * 0.18).normalized()


def tuft(b, r, x, z, y0, n, h, c='#3c5226'):
    """下草（タマリュウ）：細い葉を束ねる"""
    base = Vector(lin(c))
    for i in range(n):
        a = i * 6.283 / n + r.uniform(-0.3, 0.3)
        d = Vector((math.cos(a), 0, math.sin(a)))
        s = Vector((-d.z, 0, d.x)) * 0.012
        p = Vector((x, y0 - 0.01, z)) + d * 0.02
        q = p + d * h * r.uniform(0.6, 1.3) + UP * h * r.uniform(0.55, 1.1)
        g = r.uniform(0.75, 1.25)
        k = len(b.v)
        for L3 in ((p - s, p + s, q), (p + s, p - s, q)):
            b.face([b.add(v) for v in L3], 'LRT_Plain', tuple(v * g for v in base))
        for j in range(k, len(b.v)): b.vn[j] = (UP * 0.85 + d * 0.35).normalized()


def planter(name, mix, low=False):
    b = MB()
    seed = ord(name[-1])
    r = random.Random(seed)
    kerb(b, L, W, R0, CW, CH, 0.60, 1 if low else 4, seed, low=low)
    y0 = CH - 0.055
    soil(b, L - CW - (0.03 if low else -0.02), W - CW + (-0.02 if low else 0.02), 8 if low else 26, 2 if low else 5, y0, 0.05, seed)
    for k, x, z, rx, rz, h in mix:
        n = int((18 if low else 96) * (rx * rz / 0.32) ** 0.5 * (1.25 if k == 'tsuge' else 1))
        shrub(b, r, k, x, z, rx, rz, h, y0 + 0.03, n, 2.0 if low else 1.0)
    if not low:
        for i in range(26):                                           # 株の間と縁に下草
            e = r.random() < 0.6
            x = r.uniform(-3.7, 3.7)
            z = r.choice((-1, 1)) * r.uniform(0.44, 0.54) if e else r.uniform(-0.45, 0.45)
            tuft(b, r, x, z, y0 + 0.02, r.randint(6, 9), r.uniform(0.09, 0.15), r.choice(('#3c5226', '#46602c', '#2f4420', '#5a6a34')))
    return b.obj(name, angle=32)


def treepit():
    b = MB()
    r = random.Random(4)
    kerb(b, 0.65, 0.65, 0.12, 0.10, 0.075, 0.6, 1, 4, base='#a19f97')
    soil(b, 0.56, 0.56, 6, 6, 0.030, 0.035, 4)
    for i in range(15):
        a = i * 2.4
        d = r.uniform(0.26, 0.48)
        tuft(b, r, math.cos(a) * d, math.sin(a) * d, 0.045, r.randint(6, 9), r.uniform(0.08, 0.14), r.choice(('#3c5226', '#46602c', '#2f4420')))
    return b.obj('TreePit', angle=32)


def polebase():
    """根巻きコンクリート：面取りした台＋鋼の台座＋ボルト"""
    b = MB()
    b.box('LRT_Plain', (0, 0.055, 0), (0.62, 0.11, 0.62), '#97958d', bevel=0.022, skip='')
    b.cyl('LRT_Metal', (0, 0.11, 0), (0, 0.132, 0), 0.225, 0.225, 16, '#55565a')
    for i in range(6):
        a = i * math.pi / 3 + 0.3
        x, z = math.cos(a) * 0.185, math.sin(a) * 0.185
        b.cyl('LRT_Metal', (x, 0.132, z), (x, 0.160, z), 0.019, 0.019, 6, '#8d8f92', smooth=False)
    return b.obj('PoleBase', angle=32)


reset()
P = [planter('Planter_' + k, m) for k, m in MIX.items()]
Q = [planter('PlanterLow_' + k, m, True) for k, m in MIX.items()]
E = [treepit(), polebase()]
for o in P + Q + E:                                                   # 1つずつ、葉も影を落とす側に入れて焼く
    bake_ao([o], 0.62, 0.38, 22 if o in Q else 36, 0.0, skip=('LRT_Leaf',))
export('streetscape.glb', P + Q + E)
if 'norender' not in args():
    stage(sun=(0.35, 0.62, 0.70))
    for i, o in enumerate(P): o.location.y = (1 - i) * 3.0
    for i, o in enumerate(Q): o.location = (12, (1 - i) * 3.0, 0)
    E[0].location, E[1].location = (6.6, 0.8, 0), (6.6, -1.2, 0)
    shot('street_planters', (-6.8, 3.6, 7.6), (-0.2, 0.0, 0.2), 38)
    shot('street_planter_near', (-3.6, 1.25, 5.9), (-1.7, 0.30, 3.0), 40)
    shot('street_planter_low', (16.8, 3.2, 7.6), (12, 0.1, 0.4), 38)
    shot('street_bases', (8.9, 1.5, 1.8), (6.6, 0.05, 0.2), 42)
