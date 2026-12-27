"""大谷の岩山と採石場、平和観音、大谷寺、大谷資料館 oya_scenery.glb: [norender] [noexport]

原点は足元の中央。岩は +z が線路側（正面）。uv.x=0 は風化した自然の岩、1 は機械で切った面。
  OY_CragA/B/C 奇岩   OY_Low 低い岩   OY_CutA/B 採石場の垂直な切り羽   OY_Kannon 高さ 27m の平和観音と岩壁
  OY_Temple 岩陰の観音堂   OY_Museum 資料館の入口と岩壁   OY_Store 石蔵   OY_Wall 石塀   OY_Plaza 石の広場の部材
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from facade_kit import *
from mathutils import noise

TUFF = ('#cfcdbd', '#c4c5b4', '#d6d2c2', '#bdc0ae', '#c9c4b2')
N = lambda x, y, z: noise.noise(Vector((x, y, z)))
FBM = lambda x, y, z: N(x, y, z) + 0.5 * N(x * 2.1 + 7, y * 2.1, z * 2.1) + 0.25 * N(x * 4.3, y * 4.3 + 3, z * 4.3)


def mix(a, b, t): t = max(0, min(1, t)); return tuple(p + (q - p) * t for p, q in zip(lin(a) if isinstance(a, str) else a, lin(b) if isinstance(b, str) else b))


def rockcol(x, y, z, up, seed, moss=0.8):
    c = mix(TUFF[0], TUFF[3], 0.5 + 0.8 * N(x * 0.13, y * 0.2, z * 0.13 + seed)); c = mix(c, '#8d8c7c', 0.35 + 0.9 * FBM(x * 0.35 + seed, y * 0.06, z * 0.35))      # 縦の雨だれ
    c = mix(c, '#5c5a4c', 0.9 * max(0, N(x * 0.5, y * 0.05, z * 0.5 + 9) - 0.12)); return mix(c, '#4f6333', moss * max(0, up - 0.45) * 2.2 + 0.3 * max(0, N(x * 0.3, y * 0.3, z * 0.3 + 4) - 0.2) * moss)


def rf(b, ids, cols, u=0.0):
    c = tuple(sum(q[i] for q in cols) / len(cols) for i in range(3)); b.face(ids, 'LRT_Rock', c, False, [(u, 0.5)] * len(ids))


def crag(name, w, d, h, seed, nu=52, nv=17, amp=2.2, lean=0.0):
    """風化した岩山：楕円を積み上げ、縦の割れ目・横の層・丸い頭をノイズで付ける"""
    b = MB(); P = []
    for j in range(nv + 1):
        t = j / nv; y = h * min(1, t * 1.16) if t < 0.86 else h * (0.9976 + 0.0024 * t); s = 1.0 if t < 0.55 else math.sqrt(max(0, 1 - ((t - 0.55) / 0.45) ** 2.6)); s = max(s, 0.03); row = []
        for i in range(nu):
            a = 2 * math.pi * i / nu; c, q = math.cos(a), math.sin(a); e = (abs(c) ** 3 + abs(q) ** 3) ** (-1 / 3); x, z = c * e * w / 2 * s, q * e * d / 2 * s
            crack = abs(N(math.cos(a) * 3.1 + seed, y * 0.035, math.sin(a) * 3.1)); led = 0.55 * math.sin(y * 0.9 + 3 * N(x * 0.05 + seed, 0, z * 0.05)) * (0.4 + N(a * 2, y * 0.3, seed) + 0.5)
            k = amp * (0.9 * FBM(x * 0.07 + seed, y * 0.10, z * 0.07) + 0.45 * FBM(x * 0.22, y * 0.24 + seed, z * 0.22)) - amp * 1.35 * max(0, 0.13 - crack) / 0.13 + led * amp * 0.28; k *= min(1, s * 1.7)
            y2 = y * (1 + 0.42 * t * N(math.cos(a) * 1.7 + seed, 2, math.sin(a) * 1.7)) + (h * 0.17 * FBM(x * 0.09 + seed, 5, z * 0.09) + 0.35 * N(x * 0.4, 1, z * 0.4 + seed)) * (t ** 1.5); row.append((x + c * k, max(-0.6, y2 if j else -0.6), z + q * k + lean * y2))
        P.append(row)
    ids = [[b.add(p) for p in r] for r in P]
    for j in range(nv):
        for i in range(nu):
            q = (i + 1) % nu; L = [(j, i), (j, q), (j + 1, q), (j + 1, i)]; v = [Vector(P[m][n]) for m, n in L]; n = (v[1] - v[0]).cross(v[3] - v[0]); n = n.normalized() if n.length > 1e-9 else Vector((0, 1, 0)); m = sum(v, Vector()) / 4
            rf(b, [ids[m_][n_] for m_, n_ in L][::-1], [rockcol(m.x, m.y, m.z, abs(n.y), seed)])
    t = [Vector(p) for p in P[-1]]; c = sum(t, Vector()) / nu; k = b.add(c)
    for i in range(nu): rf(b, [ids[-1][i], k, ids[-1][(i + 1) % nu]][::-1][::-1], [rockcol(c.x, c.y, c.z, 1, seed)])
    return b.obj(name, angle=34)


def cutblock(b, x0, x1, y0, y1, z0, z1, r, seed, skip='-y-z'):
    """切り出した直方体の岩。面は 2.4m ごとに色を変える（切り進めた段の跡）"""
    def f(a, u0, u1, v0, v1, at):
        nu, nv = max(1, round((u1 - u0) / 5)), max(1, round((v1 - v0) / 2.4))
        for i in range(nu):
            for j in range(nv):
                p0, p1, q0, q1 = u0 + (u1 - u0) * i / nu, u0 + (u1 - u0) * (i + 1) / nu, v0 + (v1 - v0) * j / nv, v0 + (v1 - v0) * (j + 1) / nv; pts = [at(p0, q0), at(p1, q0), at(p1, q1), at(p0, q1)]; m = [sum(p[k] for p in pts) / 4 for k in range(3)]
                c = mix(TUFF[0], TUFF[2], r.random()); c = mix(c, '#a7a797', 0.25 + 0.7 * FBM(m[0] * 0.10 + seed, m[1] * 0.05, m[2] * 0.1)); c = mix(c, '#7c7a6a', 0.5 * max(0, N(m[0] * 0.3, m[1] * 0.03, seed) - 0.1)); rf(b, [b.add(p) for p in pts], [c], 1.0 if a else 0.35)
    if '+z' not in skip: f(1, x0, x1, y0, y1, lambda u, v: (u, v, z1))
    if '-z' not in skip: f(1, x0, x1, y0, y1, lambda u, v: (x1 - u + x0, v, z0))
    if '+x' not in skip: f(1, z0, z1, y0, y1, lambda u, v: (x1, v, z1 - u + z0))
    if '-x' not in skip: f(1, z0, z1, y0, y1, lambda u, v: (x0, v, u))
    if '+y' not in skip: f(0, x0, x1, z0, z1, lambda u, v: (u, y1, z1 - v + z0))


def rim(b, x0, x1, y, z0, z1, seed, h=3.0, n=22):
    """切り羽の上に残る自然の岩と草"""
    m = 5; P = [[(x0 + (x1 - x0) * i / n, y + (h * (0.55 + FBM(i * 0.33 + seed, j * 0.5, 2) * 0.8) * math.sin(math.pi * min(1, (j + 0.25) / m)) if j else -0.05), z1 + 0.35 * N(i * 0.7, j, seed) - (z1 - z0) * j / m) for i in range(n + 1)] for j in range(m + 1)]; ids = [[b.add(p) for p in r] for r in P]
    for j in range(m):
        for i in range(n): c = P[j][i]; rf(b, [ids[j][i], ids[j][i + 1], ids[j + 1][i + 1], ids[j + 1][i]], [rockcol(c[0], c[1], c[2], 0.35 + 0.2 * j, seed, 1.0)])


def cut(name, w, h, seed, d=16):
    b = MB(); r = random.Random(seed); x = -w / 2; prev = 0
    while x < w / 2 - 0.1:
        k = min(w / 2 - x, r.choice((5.4, 7.2, 9.0, 10.8))); k = w / 2 - x if w / 2 - x - k < 4 else k; z = r.choice((0, -1.8, -3.6, -5.4)); H = h - r.choice((0, 0, 2.4, 4.8)); lo = r.choice((0, 0, 4.8, 7.2)); s = r.choice((1.8, 2.7, 3.6))
        cutblock(b, x, x + k, 0, H, -d, z, r, seed)
        if lo and z < -1: cutblock(b, x, x + k, 0, lo, z - 0.1, min(0.6, z + s), r, seed + 3)                               # 段（ベンチ）
        if r.random() < 0.4 and H > 14 and not lo:                                                                       # 横穴（坑口）
            a, c = x + k * 0.2, x + k * 0.8; b.quad('LRT_Rock', [(a, 0.0, z + 0.03), (c, 0.0, z + 0.03), (c, 5.4, z + 0.03), (a, 5.4, z + 0.03)], '#14150f', [(1, 0.5)] * 4)
        rim(b, x, x + k, H, -d, z, seed + x, r.uniform(1.2, 3.4), max(3, int(k / 1.5))); x += k
    return b.obj(name, angle=30)


def loftrow(b, y, rx, rz, cx=0, cz=0, n=44, fold=0.0, fp=0.0, fn=9, back=1.0):
    o = []
    for i in range(n):
        a = 2 * math.pi * i / n; s = math.sin(a); f = 1 + fold * math.cos(a * fn + fp) * (0.4 + 0.6 * max(0, s)); o.append((cx + math.cos(a) * rx * f, y, cz + s * rz * f * (1 if s > 0 else back)))
    return o


def kannon():
    """平和観音：採石場の壁に浮き彫りにした立像（高さ 26.93m）。宝冠・衣のひだ・水瓶・蓮台"""
    b = MB(); r = random.Random(31); D = -9.5                                                              # 像の背になる壁面
    for x0, x1, H, z in ((-34, -25, 24, 1.5), (-25, -17, 31, -1.8), (-17, -9.6, 36, -4.4), (9.6, 17, 37, -4.0), (17, 26, 32, -1.2), (26, 35, 26, 2.2)): cutblock(b, x0, x1, 0, H, -20, z, r, 31); rim(b, x0, x1, H, -20, z, x0, 3.0, 6)
    cutblock(b, -9.6, 9.6, 0, 37.5, -20, D, r, 5); rim(b, -9.6, 9.6, 37.5, -20, D, 2, 3.4, 12)
    for k in (-1, 1): cutblock(b, *(sorted((k * 9.6, k * 8.3))), 0, 33, D, -7.4, r, 8 + k)                              # 龕の縁
    S = 26.93 / 27.0; C0 = lin('#c9c7b8'); Z = D + 2.7
    def shade(y, i, n, q=0): t = 0.5 + 0.5 * N(i * 0.5, y * 0.35, q); return tuple(c * (0.80 + 0.26 * t) for c in C0)
    def loft(rows, q=0):
        ids = [[b.add((p[0] * S, p[1] * S, p[2])) for p in R] for R in rows]
        for j in range(len(ids) - 1):
            n = len(ids[j])
            for i in range(n): m = (i + 1) % n; b.face([ids[j + 1][i], ids[j + 1][m], ids[j][m], ids[j][i]], 'LRT_Rock', shade(rows[j][0][1], i, n, q), True, [(0.2, 0.5)] * 4)
        for R, s in ((ids[0], 1), (ids[-1], -1)): b.face(R[::s], 'LRT_Rock', C0, False, [(0.2, 0.5)] * len(R))
    # 蓮台
    loft([loftrow(b, y, a, a * 0.62, 0, Z, 44, f, 0, 14) for y, a, f in ((0, 6.2, 0), (0.9, 6.3, 0), (1.0, 5.2, 0.02), (1.5, 5.0, 0.03), (2.6, 5.9, 0.07), (2.75, 5.2, 0.03))])
    # 衣：すそは広がり、ひだは下ほど深い
    prof = [(2.7, 4.10, 2.5, .055), (3.4, 3.85, 2.4, .06), (5.0, 3.55, 2.25, .06), (7.0, 3.35, 2.2, .055), (9.0, 3.30, 2.2, .05), (11.0, 3.38, 2.25, .045), (12.6, 3.50, 2.3, .04), (14.2, 3.55, 2.35, .032), (15.8, 3.55, 2.35, .026), (17.2, 3.65, 2.35, .018), (18.4, 3.75, 2.2, .012), (19.2, 3.45, 2.0, .006), (19.8, 2.55, 1.75, 0), (20.2, 1.45, 1.4, 0), (20.9, 1.12, 1.2, 0)]
    loft([loftrow(b, y, a, c, 0, Z, 56, f, y * 0.35, 13) for y, a, c, f in prof])
    # 前に垂れる天衣（U字のひだ）と、腰の帯・瓔珞
    for y, w, dz in ((16.6, 2.4, .10), (15.4, 2.7, .14), (14.0, 2.9, .16), (12.4, 2.8, .14), (10.6, 2.6, .12), (8.6, 2.4, .10), (6.6, 2.2, .10)):
        pts = [(w * math.cos(a) * S, (y + 1.5 * (1 - math.sin(a))) * S - 0.6, Z + 2.18 * math.sin(a) + dz + 0.15) for a in [math.pi * (0.06 + 0.88 * i / 14) for i in range(15)]]; b.tube('LRT_Rock', pts, [0.10 + 0.13 * math.sin(math.pi * i / 14) for i in range(15)], 7, '#d3d1c3')
    for k in (-1, 1): b.tube('LRT_Rock', [(k * 3.3, 18.6, Z + 0.9), (k * 3.95, 15.5, Z + 1.2), (k * 4.05, 11.5, Z + 1.3), (k * 3.85, 7.5, Z + 1.5), (k * 4.2, 3.2, Z + 1.7)], [0.5, 0.46, 0.42, 0.38, 0.62], 9, '#c6c4b4')
    # 腕：右手は下げて与願印、左手は胸の前で水瓶
    b.tube('LRT_Rock', [(-3.35, 18.5, Z + 0.4), (-4.15, 15.8, Z + 1.0), (-3.75, 13.0, Z + 2.0), (-3.25, 10.6, Z + 2.7)], [0.95, 0.88, 0.76, 0.46], 12, '#cbc9ba'); b.ball('LRT_Rock', (-3.15, 9.7, Z + 2.85), (0.50, 0.95, 0.32), '#d0cec0', 10, 7)
    b.tube('LRT_Rock', [(3.35, 18.5, Z + 0.4), (4.05, 16.0, Z + 1.1), (3.1, 14.6, Z + 2.5), (1.55, 15.6, Z + 3.05)], [0.95, 0.90, 0.74, 0.44], 12, '#cbc9ba'); b.ball('LRT_Rock', (1.25, 15.95, Z + 3.15), (0.55, 0.62, 0.42), '#d0cec0', 10, 7)
    b.lathe('LRT_Rock', [(0.02, 0), (0.42, 0.1), (0.62, 0.7), (0.52, 1.25), (0.20, 1.6), (0.20, 2.1), (0.34, 2.3), (0.02, 2.32)], 14, '#c4c2b2', Matrix.Translation(Vector((1.2, 16.0, Z + 3.45))))
    # 頭：ふっくらした顔、伏せた目、鼻、口、長い耳、宝冠
    H = 22.9; b.ball('LRT_Rock', (0, H, Z + 0.35), (1.62, 2.15, 1.60), '#d2d0c2', 28, 18)
    b.tube('LRT_Rock', [(0, H + 0.75, Z + 1.86), (0, H + 0.1, Z + 2.10), (0, H - 0.18, Z + 2.12)], [0.13, 0.20, 0.25], 8, '#d2d0c2')
    for k in (-1, 1):
        b.tube('LRT_Rock', [(k * 0.18, H + 0.72, Z + 1.88), (k * 0.65, H + 0.92, Z + 1.77), (k * 1.12, H + 0.70, Z + 1.42)], [0.05, 0.08, 0.04], 6, '#a9a796'); b.tube('LRT_Rock', [(k * 0.30, H + 0.30, Z + 1.88), (k * 0.68, H + 0.22, Z + 1.80), (k * 1.05, H + 0.32, Z + 1.52)], [0.04, 0.07, 0.03], 6, '#77766a')
        b.ball('LRT_Rock', (k * 1.66, H - 0.10, Z + 0.35), (0.20, 0.92, 0.36), '#c9c7b8', 8, 6); b.ball('LRT_Rock', (k * 0.72, H - 0.45, Z + 1.35), (0.60, 0.62, 0.45), '#d2d0c2', 10, 7)
    b.tube('LRT_Rock', [(-0.42, H - 0.76, Z + 1.88), (0, H - 0.70, Z + 1.97), (0.42, H - 0.76, Z + 1.88)], [0.05, 0.10, 0.05], 6, '#9c8f80'); b.ball('LRT_Rock', (0, H - 1.5, Z + 1.45), (0.55, 0.36, 0.42), '#d0cec0', 10, 6); b.ball('LRT_Rock', (0, H + 1.18, Z + 1.80), (0.12, 0.12, 0.08), '#bdbbab', 8, 5)
    loft([loftrow(b, y, a, a * 0.98, 0, Z + 0.3, 40, f, 0, 12) for y, a, f in ((H + 1.15, 1.72, 0), (H + 1.45, 1.80, 0.01), (H + 1.5, 1.66, 0.02), (H + 2.4, 1.78, 0.05), (H + 2.9, 1.42, 0.07), (H + 3.3, 1.10, 0.03), (H + 3.9, 0.80, 0.02), (H + 4.1, 0.2, 0))], 3)
    for a in (-0.95, -0.48, 0, 0.48, 0.95): b.ball('LRT_Rock', (math.sin(a) * 1.76, H + 2.05, Z + 0.3 + math.cos(a) * 1.72), (0.26, 0.42, 0.18), '#d5d3c6', 8, 6)
    # 足元の石段と献花台
    for i in range(5): b.box('LRT_Rock', (0, 0.12 + 0.18 * i, 4.2 - i * 0.55), (9.0 - i * 0.6, 0.24 + 0.36 * i, 0.6), '#c9c6b6', skip='-y')
    b.box('LRT_Rock', (0, 1.5, 1.2), (3.0, 1.2, 1.1), '#d2cfc0', 0.05)
    return b.obj('OY_Kannon', angle=40)


def temple():
    """大谷寺：大きくせり出した岩の下に収まる朱塗りの観音堂と、仁王門"""
    b = HB(); nu, nv = 40, 22; W = 54.0; sec = [(0, 0), (0.4, 4), (0.6, 8), (1.5, 11), (5, 13.2), (10, 14.5), (14, 15.6), (15.2, 18), (13.5, 23), (9, 27), (2, 30), (-7, 31)]           # (前へ, 高さ)
    def at(t): q = t * (len(sec) - 1); i = min(len(sec) - 2, int(q)); f = q - i; return [sec[i][k] + (sec[i + 1][k] - sec[i][k]) * f for k in (0, 1)]
    P = []
    for j in range(nv + 1):
        z, y = at(j / nv); row = []
        for i in range(nu + 1): u = i / nu * 2 - 1; e = 1 - abs(u) ** 3.2; x = u * W / 2; n = FBM(x * 0.11, y * 0.13, z * 0.11 + 6); row.append((x + 1.2 * N(y * 0.2, x * 0.1, 3), max(-0.5, y * (0.30 + 0.70 * e) + 1.6 * n * min(1, y / 5)) if j else -0.5, -15 + z * e + 2.0 * n * min(1, y / 4) - 0.9 * max(0, 0.15 - abs(N(x * 0.2, y * 0.02, 8))) / 0.15))
        P.append(row)
    ids = [[b.add(p) for p in r] for r in P]
    for j in range(nv):
        for i in range(nu): v = [Vector(P[j][i]), Vector(P[j][i + 1]), Vector(P[j + 1][i])]; n = (v[1] - v[0]).cross(v[2] - v[0]).normalized(); rf(b, [ids[j][i], ids[j][i + 1], ids[j + 1][i + 1], ids[j + 1][i]], [rockcol(*v[0], n.y, 12)])
    # 観音堂 13×7.5m：朱の柱、白壁、緑の連子窓、銅板ぶきの屋根
    RED, WH, CU = '#a8321f', '#ece6d8', '#6f8f80'; w, d, z1 = 13.0, 7.5, -4.5; z0 = z1 - d
    b.bx(FREE, (-w / 2 - 1.4, 0, z0), (w / 2 + 1.4, 1.1, z1 + 1.6), '#bdb9a8', '-y-z'); b.bx(FREE, (-w / 2 + 0.2, 1.1, z0), (w / 2 - 0.2, 5.3, z1 - 0.12), WH, '-y-z')
    for i in range(6): x = -w / 2 + i * w / 5; b.cyl('LRT_Plain', (x, 1.1, z1), (x, 5.4, z1), 0.17, 0.17, 10, RED, ''); [b.bx(FREE, (x - 0.1 if x < 0 else x - 0.1, 1.1, z), (x + 0.1, 5.4, z + 0.2), RED, '-y') for z in (z0 + 1, z0 + 4) if i in (0, 5)]
    for y in (1.3, 3.0, 5.1): b.bx(FREE, (-w / 2 - 0.1, y - 0.1, z1 - 0.12), (w / 2 + 0.1, y + 0.1, z1 + 0.12), RED)
    for i in (0, 4): [b.bx(FREE, (-w / 2 + i * w / 5 + 0.35 + j * 0.19, 3.15, z1 - 0.1), (-w / 2 + i * w / 5 + 0.45 + j * 0.19, 4.9, z1), '#3f7a56', '-z') for j in range(10)]
    for i in (1, 2, 3): x = -w / 2 + (i + 0.5) * w / 5; b.q(FREE, [(x - 1.1, 1.4, z1 - 0.09), (x + 1.1, 1.4, z1 - 0.09), (x + 1.1, 4.9, z1 - 0.09), (x - 1.1, 4.9, z1 - 0.09)], '#5b2a1c' if i != 2 else '#2a1710'); [b.bx(FREE, (x - 1.05 + j * 0.42, 1.4, z1 - 0.08), (x - 0.99 + j * 0.42, 4.9, z1 - 0.03), RED, '-z') for j in range(6)]
    for i in range(6): b.bx(FREE, (-2.2, 0, z1 + 1.6 + i * 0.34), (2.2, 1.1 - i * 0.18, z1 + 1.94 + i * 0.34), '#c4c0b0', '-y-z')
    def roof(cx, zf, w, dep, y, h, col):
        n = 10; R = [[(cx - w / 2 * (1 - 0.24 * (t := j / 6)) + w * (1 - 0.24 * t) * i / n, y + h * (t ** 1.35) + 0.5 * (abs(i / n * 2 - 1) ** 3) * (1 - t), zf - dep * t) for i in range(n + 1)] for j in range(7)]; K = [[b.add(p) for p in q] for q in R]; b.t = FREE
        for j in range(6):
            for i in range(n): b.face([K[j][i], K[j][i + 1], K[j + 1][i + 1], K[j + 1][i]], 'LRT_HWall', col)
        for j in (0,): [b.q(FREE, [(R[0][i][0], R[0][i][1] - 0.28, zf - 0.05), (R[0][i + 1][0], R[0][i + 1][1] - 0.28, zf - 0.05), R[0][i + 1], R[0][i]], '#4a5f55') for i in range(n)]
        b.q(FREE, [(cx - w / 2, y - 0.05, zf - 0.2), (cx - w / 2, y - 0.05, zf - dep), (cx + w / 2, y - 0.05, zf - dep), (cx + w / 2, y - 0.05, zf - 0.2)], '#8d3a28'); b.bx(FREE, (cx - w * 0.38 - 0.3, y + h - 0.1, zf - dep - 0.3), (cx + w * 0.38 + 0.3, y + h + 0.5, zf - dep + 0.2), '#50665b')
    roof(0, z1 + 1.9, w + 4.2, 6.0, 5.5, 3.2, CU); roof(0, z1 + 3.4, 5.6, 4.2, 5.3, 1.7, CU)
    for k in (-1, 1): b.cyl('LRT_Plain', (k * 2.2, 0.2, z1 + 3.0), (k * 2.2, 5.4, z1 + 3.0), 0.16, 0.16, 10, RED, '')
    for x in (-3.4, 3.4): b.lathe('LRT_Rock', [(0.5, 0), (0.5, 0.25), (0.2, 0.35), (0.17, 1.2), (0.42, 1.35), (0.42, 1.5), (0.3, 1.55), (0.3, 1.95), (0.62, 2.05), (0.1, 2.5), (0.02, 2.7)], 6, '#c2bfae', Matrix.Translation(Vector((x, 0, 1.6))))
    # 仁王門（前庭の入口）
    zg = 9.0; b.bx(FREE, (-5.0, 0, zg - 2.6), (-1.9, 3.9, zg), WH, '-y'); b.bx(FREE, (1.9, 0, zg - 2.6), (5.0, 3.9, zg), WH, '-y')
    for x in (-5.0, -1.9, 1.9, 5.0): [b.cyl('LRT_Plain', (x, 0, z), (x, 4.2, z), 0.17, 0.17, 10, RED, '') for z in (zg, zg - 2.6)]
    for x in (-3.45, 3.45): b.q(FREE, [(x - 1.2, 0.8, zg + 0.02), (x + 1.2, 0.8, zg + 0.02), (x + 1.2, 3.5, zg + 0.02), (x - 1.2, 3.5, zg + 0.02)], '#241812'); [b.bx(FREE, (x - 1.2 + j * 0.3, 0.8, zg + 0.02), (x - 1.13 + j * 0.3, 3.5, zg + 0.07), RED, '-z') for j in range(9)]; b.ball('LRT_Plain', (x, 2.1, zg - 0.2), (0.55, 1.0, 0.2), '#8a3a26', 8, 6)
    b.bx(FREE, (-5.3, 3.9, zg - 2.7), (5.3, 4.3, zg + 0.12), RED); roof(0, zg + 1.2, 13.0, 2.5, 4.4, 1.9, '#5f6a6b')
    b.q(FREE, [(5.0, 6.3, zg - 1.3), (-5.0, 6.3, zg - 1.3), (-6.5, 4.4, zg - 3.8), (6.5, 4.4, zg - 3.8)], '#5f6a6b'); b.bx(FREE, (-1.0, 4.45, zg + 0.9), (1.0, 5.15, zg + 1.05), '#2b1d14'); text(b, Face((-1, 0, zg + 1.05), (1, 0, 0), (0, 0, 1)), '大谷寺', 1.0, 4.8, 0.46, '#e2c878', 0.02)
    return b.obj('OY_Temple', angle=36)


def blocks(b, f, L, H, r, col=0, bh=0.32, bw=0.92, o=0.0, base=0.0):
    """大谷石の石積み：1個ずつ色の違う切石"""
    n = max(1, round(H / bh))
    for j in range(n):
        m = max(1, round(L / bw)); u = -0.5 * (L / m) * (j % 2)
        for i in range(m + (j % 2)):
            a, c = max(0, u), min(L, u + L / m); u += L / m
            if c - a < 0.05: continue
            k = mix(TUFF[r.randrange(5)], '#8f8d7d', 0.12 + 0.42 * r.random()); y0, y1 = base + j * H / n, base + (j + 1) * H / n; g = 0.012
            b.face([b.add(p) for p in (f(a + g, y0 + g, o), f(c - g, y0 + g, o), f(c - g, y1 - g, o), f(a + g, y1 - g, o))], 'LRT_Rock', k, False, [(0.8, 0.5)] * 4)
    b.quad('LRT_Rock', [f(0, base, o - 0.012), f(L, base, o - 0.012), f(L, base + H, o - 0.012), f(0, base + H, o - 0.012)], '#6f6d60', [(0.8, 0.5)] * 4)


def store():
    """石蔵 7.2×5.4m：石積みの壁、観音開きの扉、置き屋根"""
    b = HB(); r = random.Random(6); w, d, h = 7.2, 5.4, 4.6
    F = [Face((-w / 2, 0, 0), (1, 0, 0), (0, 0, 1)), Face((w / 2, 0, 0), (0, 0, -1), (1, 0, 0)), Face((w / 2, 0, -d), (-1, 0, 0), (0, 0, -1)), Face((-w / 2, 0, -d), (0, 0, 1), (-1, 0, 0))]
    for f, L in zip(F, (w, d, w, d)): blocks(b, f, L, h, r); fbox(b, f, FREE, -0.06, L + 0.06, h - 0.35, h, 0, 0.14, '#c9c5b4')
    for k in (-1, 1):
        x = k * w / 2; G = [(x, h, 0), (x, h, -d), (x, h + 1.9, -d / 2)]; b.face([b.add(p) for p in (G if k > 0 else G[::-1])], 'LRT_Rock', '#bdbaa9', False, [(0.8, 0.5)] * 3)
    for s in (1, -1):
        z = lambda o: -d / 2 + s * (d / 2 + o); q = [(-w / 2 - 0.5, h - 0.05, z(0.6)), (w / 2 + 0.5, h - 0.05, z(0.6)), (w / 2 + 0.5, h + 2.15, -d / 2), (-w / 2 - 0.5, h + 2.15, -d / 2)]; b.q(ROOF, q if s > 0 else q[::-1], '#565b60'); b.q(FREE, [(a, c - 0.14, e) for a, c, e in (q[::-1] if s > 0 else q)], '#7c6a58')
    b.bx(FREE, (-w / 2 - 0.55, h + 2.05, -d / 2 - 0.18), (w / 2 + 0.55, h + 2.4, -d / 2 + 0.18), '#4a4f54')
    f = F[0]; fbox(b, f, FREE, w / 2 - 1.15, w / 2 + 1.15, 0, 2.6, 0, 0.12, '#d6d2c2', 'b'); rect(b, f, FREE, w / 2 - 0.85, w / 2 + 0.85, 0.12, 2.35, 0.125, '#2a231c')
    for k in (-1, 1): fbox(b, f, FREE, w / 2 + k * 1.35 - 0.42, w / 2 + k * 1.35 + 0.42, 0.15, 2.35, 0.1, 0.26, '#3f4a3e')
    fbox(b, f, FREE, w / 2 - 0.6, w / 2 + 0.6, 3.2, 3.95, 0, 0.1, '#d6d2c2'); rect(b, f, FREE, w / 2 - 0.4, w / 2 + 0.4, 3.3, 3.85, 0.105, '#241f1a')
    return b.obj('OY_Store')


def stonewall():
    b = MB(); r = random.Random(3); L = 8.0; H = 1.65
    for f in (Face((-L / 2, 0, 0.15), (1, 0, 0), (0, 0, 1)), Face((L / 2, 0, -0.15), (-1, 0, 0), (0, 0, -1))): blocks(b, f, L, H, r, bh=0.33, bw=0.9)
    b.box('LRT_Rock', (0, H + 0.08, 0), (L, 0.16, 0.44), '#c6c3b2'); return b.obj('OY_Wall')


def museum():
    """大谷資料館：切り立つ岩壁に囲まれた石の広場、入口の館、奥の坑口"""
    b = HB(); r = random.Random(77)
    for x0, x1, H, z in ((-46, -35, 27, 4), (-35, -26, 34, -1), (-26, -15, 38, -6), (-15, -4, 41, -9), (4, 14, 42, -9), (14, 24, 39, -5.5), (24, 34, 35, -0.5), (34, 46, 29, 5)): cutblock(b, x0, x1, 0, H, -24, z, r, 77); rim(b, x0, x1, H, -24, z, x0 + 3, 3.4, 7)
    cutblock(b, -4, 4, 9.0, 41, -24, -10.5, r, 9); rim(b, -4, 4, 41, -24, -10.5, 4, 3.0, 5)
    for k in (-1, 1): cutblock(b, *sorted((k * 4, k * 3.6)), 0, 9, -24, -10.5, r, 11)                                  # 坑口の奥行き
    b.quad('LRT_Rock', [(-4, 0, -19), (4, 0, -19), (4, 9, -19), (-4, 9, -19)], '#1b1a14', [(1, 0.5)] * 4); b.quad('LRT_Rock', [(-4, 9, -10.5), (4, 9, -10.5), (4, 9, -19), (-4, 9, -19)][::-1], '#4a4a3c', [(1, 0.5)] * 4)
    for x in (-3.4, 3.4): b.box('LRT_Light', (x, 0.25, -12), (0.2, 0.3, 0.2), '#ffd08a')
    # 入口の館：大谷石の壁と、深い軒、ガラスの受付
    w, d, h = 22.0, 9.0, 4.4; zf = 4.0; x0 = -20.0; f = Face((x0, 0, zf), (1, 0, 0), (0, 0, 1)); blocks(b, f, 7.0, h, r); g = Face((x0 + 15.5, 0, zf), (1, 0, 0), (0, 0, 1)); blocks(b, g, w - 15.5, h, r)
    window(b, f, (7.0, 15.5, 0.05, h - 0.5), 0.6, '#cfcbbb', '#2f3234', mull=(0.2, 0.4, 0.6, 0.8), t=FREE); fbox(b, f, FREE, 7.0, 15.5, h - 0.5, h, -0.6, 0, '#3a3835')
    for q, L in ((Face((x0 + w, 0, zf), (0, 0, -1), (1, 0, 0)), d), (Face((x0, 0, zf - d), (0, 0, 1), (-1, 0, 0)), d)): blocks(b, q, L, h, r)
    b.bx(FREE, (x0 - 1.2, h, zf - d - 0.5), (x0 + w + 1.2, h + 0.42, zf + 2.6), '#3d3b38'); b.bx(FREE, (x0 - 1.0, h - 0.04, zf - d), (x0 + w + 1.0, h + 0.01, zf + 2.4), '#a0764a', '+y')
    for i in range(7): b.box('LRT_Light', (x0 + 2 + i * 3, h - 0.06, zf + 1.3), (0.24, 0.04, 0.24), '#ffe0ac')
    for i in range(5): b.bx(FREE, (x0 + 0.4 + i * 5.3 - 0.14, 0, zf + 2.0), (x0 + 0.4 + i * 5.3 + 0.14, h, zf + 2.28), '#5a4632', '-y+y')
    text(b, g, '大谷資料館', 3.2, 3.3, 0.72, '#26231d', 0.03, 0.05); text(b, g, 'OYA HISTORY MUSEUM', 3.2, 2.55, 0.34, '#26231d', 0.03, 0.03, width=5.8)
    # 広場の石柱と案内石
    for x, z, k in ((8, 14, 3.4), (13, 12, 2.2), (18, 15, 4.2), (23, 11, 1.6)): cutblock(b, x - 0.7, x + 0.7, 0, k, z - 0.7, z + 0.7, r, 5, '-y')
    cutblock(b, 3.2, 8.4, 0, 2.3, 21.6, 22.6, r, 6, '-y'); text(b, Face((3.2, 0, 22.6), (1, 0, 0), (0, 0, 1)), '大谷石 地下採掘場跡', 2.6, 1.45, 0.42, '#2b2720', 0.02, 0.03, width=4.7)
    for x, z in ((-6, 17), (-1, 20), (12, 20)): b.bx(FREE, (x - 1.2, 0, z - 0.3), (x + 1.2, 0.46, z + 0.3), '#c9c5b4', '-y', 0.03)
    return b.obj('OY_Museum', angle=30)


reset()
OB = [crag('OY_CragA', 34, 20, 27, 3.1, 84, 24, 2.9), crag('OY_CragB', 24, 17, 34, 8.4, 74, 28, 2.8), crag('OY_CragC', 46, 22, 21, 14.7, 96, 21, 3.2), crag('OY_Low', 15, 10, 7.5, 21.3, 32, 9, 1.2), cut('OY_CutA', 48, 28, 5), cut('OY_CutB', 40, 22, 12), kannon(), temple(), museum(), store(), stonewall()]
skip = ('LRT_HGlass', 'LRT_Letter', 'LRT_Light')
bake_ao(OB[:6], 0.62, 5.0, 14, 0.0, span=80, skip=skip); bake_ao(OB[6:9], 0.66, 3.4, 16, 0.0, span=90, skip=skip); bake_ao(OB[9:], 0.6, 0.8, 14, 0.0, span=20, skip=skip)
for o in OB: print('@@', o.name, tri_count([o]))
if 'noexport' not in args(): export('oya_scenery.glb', OB)
if 'norender' not in args():
    X = dict(OY_CragA=(-90, 0), OY_CragB=(-60, 0), OY_CragC=(-24, 0), OY_Low=(6, 4), OY_CutA=(42, 0), OY_CutB=(90, 0), OY_Kannon=(0, 300), OY_Temple=(0, 600), OY_Museum=(0, 900), OY_Store=(300, 0), OY_Wall=(292, 0))
    for o in OB: x, z = X[o.name]; o.matrix_world = Matrix.Translation((x, -z, 0))
    stage(None, (0.35, 0.7, 0.6)); bpy.ops.mesh.primitive_plane_add(size=4000, location=(0, 0, -0.02)); m = bpy.data.materials.new('_g'); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.16, 0.17, 0.12, 1); bpy.context.object.data.materials.append(m)
    c = bpy.data.objects.new('_cam', bpy.data.cameras.new('_cam')); bpy.context.scene.collection.objects.link(c); bpy.context.scene.camera = c; c.data.clip_end = 3000
    shot('oy_rock', (0, 14, 118), (0, 12, 0), 18); shot('oy_kannon', (10, 4, 352), (0, 14, 292), 24); shot('oy_temple', (14, 6, 640), (0, 10, 592), 24); shot('oy_museum', (12, 5, 948), (-2, 13, 896), 20)
