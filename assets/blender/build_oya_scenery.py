"""大谷の岩山と採石場、平和観音、大谷寺、大谷資料館 oya_scenery.glb: [norender] [noexport]

原点は足元の中央。岩は +z が線路側（正面）。uv.x=0 は風化した自然の岩、1 は機械で切った面。
  OY_CragA/B/C 奇岩   OY_Low 低い岩   OY_CutA/B 採石場の垂直な切り羽   OY_Kannon 高さ 27m の平和観音と岩壁
  OY_Temple 岩陰の観音堂   OY_Museum 資料館の入口と岩壁   OY_Store 石蔵   OY_Wall 石塀   OY_Plaza 平和観音の石畳の広場
  OY_Ridge 岩と岩をつなぐ低い尾根   OY_Rubble 足元の岩屑   OY_Minka/OY_Minka2 民家   OY_Cafe/OY_Shop 石蔵風の店
  OY_Factory 石材の加工場   OY_Blocks 積んだ切石   OY_Cedar_A/B 杉（遠景の林用）
岩の色は面ごとでなく頂点ごとに塗り、細かい石肌は rock_color / rock_normal（継ぎ目のない 3.2m 角の画像）をゲーム側で三方向から貼る。
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from facade_kit import *
from mathutils import noise
import bmesh, tempfile, numpy as np

TUFF = ('#cfcdbd', '#c4c5b4', '#d6d2c2', '#bdc0ae', '#c9c4b2')
N = lambda x, y, z: noise.noise(Vector((x, y, z)))
FBM = lambda x, y, z: N(x, y, z) + 0.5 * N(x * 2.1 + 7, y * 2.1, z * 2.1) + 0.25 * N(x * 4.3, y * 4.3 + 3, z * 4.3)


def mix(a, b, t): t = max(0, min(1, t)); return tuple(p + (q - p) * t for p, q in zip(lin(a) if isinstance(a, str) else a, lin(b) if isinstance(b, str) else b))


def rockcol(x, y, z, up, seed, moss=0.8):
    c = mix(TUFF[0], TUFF[3], 0.5 + 0.8 * N(x * 0.13, y * 0.2, z * 0.13 + seed)); c = mix(c, '#8d8c7c', 0.35 + 0.9 * FBM(x * 0.35 + seed, y * 0.06, z * 0.35))      # 縦の雨だれ
    c = mix(c, '#5c5a4c', 0.9 * max(0, N(x * 0.5, y * 0.05, z * 0.5 + 9) - 0.12)); return mix(c, '#4f6333', moss * max(0, up - 0.45) * 2.2 + 0.3 * max(0, N(x * 0.3, y * 0.3, z * 0.3 + 4) - 0.2) * moss)


def rf(b, ids, cols, u=0.0):
    c = tuple(sum(q[i] for q in cols) / len(cols) for i in range(3)); b.face(ids, 'LRT_Rock', c, True, [(u, 0.5)] * len(ids))


def crag(name, w, d, h, seed, nu=52, nv=17, amp=2.2, lean=0.0):
    """風化した岩山：楕円を積み上げ、縦の割れ目・横の層・丸い頭をノイズで付ける"""
    b = MB(); P = []
    for j in range(nv + 1):
        t = j / nv; y = h * min(1, t * 1.16) if t < 0.86 else h * (0.9976 + 0.0024 * t); s = 1.0 if t < 0.55 else math.sqrt(max(0, 1 - ((t - 0.55) / 0.45) ** 2.6)); s = max(s, 0.03) * (1 + 0.20 * max(0, 1 - t / 0.16) ** 2); row = []
        for i in range(nu):
            a = 2 * math.pi * i / nu; c, q = math.cos(a), math.sin(a); e = (abs(c) ** 3 + abs(q) ** 3) ** (-1 / 3); x, z = c * e * w / 2 * s, q * e * d / 2 * s
            crack = abs(N(math.cos(a) * 3.1 + seed, y * 0.035, math.sin(a) * 3.1)); led = 0.55 * math.sin(y * 0.9 + 3 * N(x * 0.05 + seed, 0, z * 0.05)) * (0.4 + N(a * 2, y * 0.3, seed) + 0.5)
            k = amp * (0.9 * FBM(x * 0.07 + seed, y * 0.10, z * 0.07) + 0.45 * FBM(x * 0.22, y * 0.24 + seed, z * 0.22)) - amp * 1.05 * max(0, 0.17 - crack) / 0.17 + led * amp * 0.20; k *= min(1, s * 1.7)
            y2 = y * (1 + 0.42 * t * N(math.cos(a) * 1.7 + seed, 2, math.sin(a) * 1.7)) + (h * 0.17 * FBM(x * 0.09 + seed, 5, z * 0.09) + 0.35 * N(x * 0.4, 1, z * 0.4 + seed)) * (t ** 1.5); row.append((x + c * k, max(-0.6, y2 if j else -0.6), z + q * k + lean * y2))
        P.append(row)
    ids = [[b.add(p) for p in r] for r in P]
    for j in range(nv):
        for i in range(nu):
            q = (i + 1) % nu; L = [(j, i), (j, q), (j + 1, q), (j + 1, i)]; v = [Vector(P[m][n]) for m, n in L]; n = (v[1] - v[0]).cross(v[3] - v[0]); n = n.normalized() if n.length > 1e-9 else Vector((0, 1, 0)); m = sum(v, Vector()) / 4
            rf(b, [ids[m_][n_] for m_, n_ in L][::-1], [rockcol(m.x, m.y, m.z, abs(n.y), seed)])
    t = [Vector(p) for p in P[-1]]; c = sum(t, Vector()) / nu; k = b.add(c)
    for i in range(nu): rf(b, [ids[-1][i], k, ids[-1][(i + 1) % nu]][::-1][::-1], [rockcol(c.x, c.y, c.z, 1, seed)])
    return soften(b.obj(name, angle=80), seed)


def cutblock(b, x0, x1, y0, y1, z0, z1, r, seed, skip='-y-z'):
    """切り出した岩。角を不ぞろいに崩し、面はわずかに波打つ。色は soften() が頂点ごとに塗る"""
    small = min(x1 - x0, z1 - z0) < 2 or y1 - y0 < 3; e = 0.0 if small else 0.85
    def cuts(a, c, st, both=True):
        if c - a < 3 * e + 0.1 or not e: return [a, c]
        m = max(1, round((c - a - 2 * e) / st)); return [a] + [a + e + (c - a - 2 * e) * i / m for i in range(m + 1)] + [c]
    def warp(x, y, z):
        if small: return (x, y, z)
        k = 0.5 + 0.9 * abs(N(x * 0.31 + seed, y * 0.23, z * 0.31)); dx, dz, dy = min(x - x0, x1 - x), z1 - z, y1 - y; sx = 1 if x - x0 < x1 - x else -1; q = [x, y, z]
        if dx < 0.02 and dz < 0.02: q[0] += sx * 0.55 * k; q[2] -= 0.55 * k
        if dy < 0.02 and dz < 0.02: q[1] -= 0.45 * k; q[2] -= 0.45 * k
        w = 0.34 * FBM(x * 0.21 + 3, y * 0.13, z * 0.21 + seed); q[2] += w if dz < 1e-6 else 0; q[0] += w * sx * (1 if dx < 0.02 else 0); return tuple(q)
    def f(a, U, V, at):
        for i in range(len(U) - 1):
            for j in range(len(V) - 1): rf(b, [b.add(warp(*at(p, q))) for p, q in ((U[i], V[j]), (U[i + 1], V[j]), (U[i + 1], V[j + 1]), (U[i], V[j + 1]))], [lin(TUFF[0])], 1.0 if a else 0.35)
    X, Y, Z = cuts(x0, x1, 2.6), cuts(y0, y1, 2.0), cuts(z0, z1, 3.4)
    if not small: Y = [y0] + Y[2:]
    if '+z' not in skip: f(1, X, Y, lambda u, v: (u, v, z1))
    if '-z' not in skip: f(1, X, Y, lambda u, v: (x1 - u + x0, v, z0))
    if '+x' not in skip: f(1, [z1 - q + z0 for q in Z][::-1], Y, lambda u, v: (x1, v, z1 - u + z0))
    if '-x' not in skip: f(1, Z, Y, lambda u, v: (x0, v, u))
    if '+y' not in skip: f(0, X, [z1 - q + z0 for q in Z][::-1], lambda u, v: (u, y1, z1 - v + z0))


def soften(o, seed, moss=1.0):
    """岩の面をつなぎ、色を頂点ごとに塗り直す（面ごとの単色だとモザイクに見える）。uv.x>0.9 と 0.35 は切り羽"""
    me = o.data; bm = bmesh.new(); bm.from_mesh(me); uv = bm.loops.layers.uv.active; mi = [i for i, m in enumerate(me.materials) if m.name == 'LRT_Rock']
    V = {v for f in bm.faces if f.material_index in mi and (f.loops[0][uv].uv.x > .9 or f.loops[0][uv].uv.x < .5 and abs(f.loops[0][uv].uv.x - .2) > .01) for v in f.verts}
    bmesh.ops.remove_doubles(bm, verts=list(V), dist=.004); bm.to_mesh(me); bm.free(); me.set_sharp_from_angle(angle=math.radians(62))
    ca, U = me.color_attributes['Color'].data, me.uv_layers.active.data; top = {}
    for p in me.polygons:
        u = U[p.loop_start].uv.x
        if p.material_index not in mi or abs(u - .2) < .01 or abs(u - .8) < .01: continue
        if sum(ca[p.loop_start].color[:3]) < .06: continue                                        # 坑口の暗がりは残す
        if u > .3:
            for i in p.vertices: v = me.vertices[i].co; k = (round(v.x / 3), round(v.y / 6)); top[k] = max(top.get(k, 0), v.z)
    for p in me.polygons:
        u = U[p.loop_start].uv.x
        if p.material_index not in mi or abs(u - .2) < .01 or abs(u - .8) < .01 or sum(ca[p.loop_start].color[:3]) < .06: continue
        for li in p.loop_indices:
            v = me.vertices[me.loops[li].vertex_index]; x, y, z = v.co.x, v.co.z, -v.co.y; n = v.normal
            if u < .3: c = rockcol(x, y, z, max(0, n.z), seed, 0.8 * moss)
            else:                                                                               # 切り羽：明るい石肌に、上から垂れる雨だれと苔
                h = top.get((round(v.co.x / 3), round(v.co.y / 6)), y + 9); d = max(0, h - y); s = max(0, N(x * 0.75 + z * 0.6, y * 0.03, seed) + 0.42)
                c = mix('#d3cfbf', '#bfbfae', 0.5 + 0.9 * FBM(x * 0.10 + seed, y * 0.07, z * 0.10)); c = mix(c, '#d8cbb0', 0.45 * max(0, N(x * 0.06, y * 0.09, z * 0.06 + 5)) * 2)
                c = mix(c, '#77776a', min(0.62, 1.1 * s * math.exp(-d / 9))); c = mix(c, '#5d6d3f', moss * min(0.7, 1.2 * s * math.exp(-d / 3.2) + 0.45 * math.exp(-max(0, y) / 1.6) * s)); c = mix(c, '#5d6d3f', moss * 0.6 * max(0, n.z - .5))
            ca[li].color = (*c, 1)
    return o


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
    return soften(b.obj(name, angle=30), seed)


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
    return soften(b.obj('OY_Kannon', angle=40), 31)


def temple():
    """大谷寺：大きくせり出した岩の下に収まる朱塗りの観音堂と、仁王門"""
    b = HB(); nu, nv = 76, 34; W = 66.0; sec = [(0, 0), (0.4, 4), (0.6, 8), (1.5, 10.6), (4.5, 12.2), (8.5, 13.0), (11.2, 13.8), (11.6, 15.4), (8.8, 17.6), (4.4, 19.6), (-3, 21.6), (-12, 22.4)]           # (前へ, 高さ)
    def at(t): q = t * (len(sec) - 1); i = min(len(sec) - 2, int(q)); f = q - i; return [sec[i][k] + (sec[i + 1][k] - sec[i][k]) * f for k in (0, 1)]
    P = []
    for j in range(nv + 1):
        z, y = at(j / nv); row = []
        for i in range(nu + 1): u = i / nu * 2 - 1; e = (1 - abs(u) ** 2.4) * (0.90 + 0.16 * N(u * 5.3, 1.7, 4)); e = max(0, e); x = u * W / 2; n = FBM(x * 0.11, y * 0.13, z * 0.11 + 6); row.append((x + 1.2 * N(y * 0.2, x * 0.1, 3), max(-0.5, y * (0.16 + 0.84 * e) + (1.7 * n + 0.8 * N(x * 0.45, z * 0.3, 2)) * min(1, y / 5)) if j else -0.5, -15 + z * e + (2.3 * n + 0.7 * N(x * 0.5, y * 0.35, 9)) * min(1, y / 4) - 1.3 * max(0, 0.15 - abs(N(x * 0.2, y * 0.02, 8))) / 0.15))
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
    for k in (-1, 1):                                                                                 # 本堂前の石灯籠
        for z in (3.6, 6.2): b.lathe('LRT_Rock', [(0.42, 0), (0.42, 0.22), (0.18, 0.32), (0.15, 1.05), (0.36, 1.2), (0.36, 1.32), (0.26, 1.36), (0.26, 1.72), (0.54, 1.8), (0.1, 2.2), (0.02, 2.36)], 6, '#c2bfae', Matrix.Translation(Vector((k * 4.4, 0, z))))
    return soften(b.obj('OY_Temple', angle=36), 12)


def blocks(b, f, L, H, r, col=0, bh=0.32, bw=0.92, o=0.0, base=0.0):
    """大谷石の石積み：1個ずつ色・出入り・大きさの違う切石。目地は石より少し暗いだけの淡い色、足元は湿りと苔"""
    n = max(1, round(H / bh)); W = lambda c, y: mix(mix(c, '#8b8a72', 0.55 * max(0, 1 - y / 0.75) * (0.6 + 0.8 * r.random())), '#66733f', 0.34 * max(0, 1 - y / 0.42) * r.random())
    for j in range(n):
        m = max(1, round(L / bw)); u = -0.5 * (L / m) * (j % 2)
        for i in range(m + (j % 2)):
            a, c = max(0, u), min(L, u + L / m); u += L / m
            if c - a < 0.05: continue
            k = mix(TUFF[r.randrange(5)], r.choice(('#d8c8a8', '#b3ae9d', '#c9bda2', '#dcd6c6')), 0.15 + 0.5 * r.random()); y0, y1 = base + j * H / n, base + (j + 1) * H / n; g = r.uniform(0.003, 0.009); q = o + r.uniform(-0.010, 0.012)
            b.face([b.add(p) for p in (f(a + g, y0 + g, q), f(c - g, y0 + g * r.random(), q), f(c - g * r.random(), y1 - g, q), f(a + g, y1 - g, q))], 'LRT_Rock', W(k, y0), False, [(0.8, 0.5)] * 4)
    b.quad('LRT_Rock', [f(0, base, o - 0.016), f(L, base, o - 0.016), f(L, base + H, o - 0.016), f(0, base + H, o - 0.016)], '#a39f8e', [(0.8, 0.5)] * 4)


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
    # 軒先の垂木・破風板・雨樋、引き戸の庇とレール、石の基礎、妻の換気窓
    for s in (1, -1):
        z = -d / 2 + s * (d / 2 + 0.62); b.tubeh(METAL, [(-w / 2 - 0.5, h - 0.10, z), (w / 2 + 0.5, h - 0.14, z)], 0.07, 6, '#6b5a48')
        for i in range(12): x = -w / 2 - 0.35 + i * (w + 0.7) / 11; b.bx(FREE, (x - 0.04, h - 0.20, min(z, z - s * 0.6)), (x + 0.04, h - 0.10, max(z, z - s * 0.6)), '#5f4a37')
        for x in (-w / 2 - 0.42, w / 2 + 0.42): b.tubeh(METAL, [(x, h - 0.14, z - s * 0.06), (x, h - 0.5, z - s * 0.5), (x, 0.1, z - s * 0.5)], 0.045, 6, '#6b5a48')
    for k in (-1, 1):
        x = k * (w / 2 + 0.5)
        for s in (1, -1):
            q = [(x + k * 0.03, h - 0.30, -d / 2 + s * (d / 2 + 0.6)), (x + k * 0.03, h - 0.04, -d / 2 + s * (d / 2 + 0.6)), (x + k * 0.03, h + 2.16, -d / 2), (x + k * 0.03, h + 1.90, -d / 2)]; b.q(FREE, q if k * s < 0 else q[::-1], '#4c3b2c')
        fs = Face((k * w / 2, 0, -d / 2 - 0.35 * -k), (0, 0, -k), (k, 0, 0)); fbox(b, fs, FREE, 0, 0.7, h + 0.35, h + 1.0, 0, 0.07, '#d6d2c2'); [rect(b, fs, FREE, 0.08, 0.62, h + 0.44 + j * 0.13, h + 0.50 + j * 0.13, 0.075, '#3a332b') for j in range(4)]
    fbox(b, f, FREE, w / 2 - 1.6, w / 2 + 1.6, 2.66, 2.76, 0, 0.14, '#3a3a38'); fbox(b, f, FREE, w / 2 - 1.75, w / 2 + 1.75, 2.92, 3.02, 0, 0.95, '#565b60')
    for k in (-1, 1): fbox(b, f, FREE, w / 2 + k * 1.5 - 0.05, w / 2 + k * 1.5 + 0.05, 2.45, 2.92, 0, 0.7, '#5f4a37')
    for j in range(6): fbox(b, f, FREE, w / 2 - 0.80 + j * 0.27, w / 2 - 0.77 + j * 0.27, 0.14, 2.33, 0.12, 0.15, '#6b4d33')
    for f, L in zip(F, (w, d, w, d)): fbox(b, f, FREE, -0.08, L + 0.08, 0, 0.22, 0, 0.08, '#a9a593')
    return b.obj('OY_Store')


def cap_uv(b):
    """uv の無い岩の面に、石積みの印（0.8）を付ける"""
    b.f = [(i, m, c, k, u if u or m != 'LRT_Rock' else [(0.8, 0.5)] * len(i)) for i, m, c, k, u in b.f]; return b


def stonewall():
    b = MB(); r = random.Random(3); L = 8.0; H = 1.65
    for f in (Face((-L / 2, 0, 0.15), (1, 0, 0), (0, 0, 1)), Face((L / 2, 0, -0.15), (-1, 0, 0), (0, 0, -1))): blocks(b, f, L, H, r, bh=0.33, bw=0.9)
    for f in (Face((L / 2, 0, 0.15), (0, 0, -1), (1, 0, 0)), Face((-L / 2, 0, -0.15), (0, 0, 1), (-1, 0, 0))): blocks(b, f, 0.30, H, r, bh=0.33, bw=0.3)   # 小口（開いたままだと中の暗い面が見える）
    n = 9
    for i in range(n): x = -L / 2 + (i + 0.5) * L / n; b.box('LRT_Rock', (x, H + 0.08, 0), (L / n - 0.008, 0.16, 0.44), mix('#cdc8b5', '#a9a790', r.random()), 0.02)
    return cap_uv(b).obj('OY_Wall')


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
    return soften(b.obj('OY_Museum', angle=30), 77)


reset()
def plaza():
    """平和観音の前の広場（原点は OY_Kannon と同じ、+z が線路側）：石畳・参道・壇と石段・脇の石段・安全柵・ベンチ・案内板・灯り・植え込み"""
    b = HB(); r = random.Random(12); b.t = FREE
    for i in range(20):
        for j in range(18):                                                                      # 石畳：参道は大判、両側は色むらのある板石
            x, z = -22 + i * 2.2, 14.2 + j * 1.9; way = 8 <= i <= 11; c = mix('#dcd6c4', '#c3bca8', r.random()) if way else mix(mix('#bdb7a4', '#a39d8b', r.random()), '#8a9068', 0.25 * r.random()); g = 0.03
            b.q(FREE, [(x + g, 0.09, z + 1.9 - g), (x + 2.2 - g, 0.09, z + 1.9 - g), (x + 2.2 - g, 0.09, z + g), (x + g, 0.09, z + g)], c)
    b.q(FREE, [(-22.3, 0.075, 48.6), (22.3, 0.075, 48.6), (22.3, 0.075, 14.0), (-22.3, 0.075, 14.0)], '#8c8775')
    for k in (-1, 1): b.bx(FREE, (*[(-4.75, 0), (4.4, 0)][k > 0], 14.0), (*[(-4.4, 0.24), (4.75, 0.24)][k > 0], 48.5), '#cfcab8', '-y')
    # 壇（高さ 0.9m）と正面の石段
    b.bx(FREE, (-17, 0, 5.2), (-4.4, 0.9, 12.6), '#c8c3b0', '-y'); b.bx(FREE, (4.4, 0, 5.2), (17, 0.9, 12.6), '#c8c3b0', '-y'); b.bx(FREE, (-4.4, 0, 5.2), (4.4, 0.9, 11.2), '#d2cdba', '-y')
    for i in range(5): b.bx(FREE, (-4.4, 0, 11.2 + i * 0.36), (4.4, 0.9 - (i + 1) * 0.15, 11.56 + i * 0.36), mix('#d2cdba', '#bdb7a4', i % 2), '-y-z')
    # 脇の石段と見晴らし台（採石壁の足元へ上がる）
    for k in (-1, 1):
        a, c = sorted((k * 19.0, k * 22.2)); n = 20
        for i in range(n): b.bx(FREE, (a, 0, 12.6 - (i + 1) * 0.34), (c, (i + 1) * 0.165, 12.6 - i * 0.34), mix('#c9c4b1', '#b2ac99', r.random()), '-y-z')
        p, q = sorted((k * 18.2, k * 27.5)); b.bx(FREE, (p, 0, 3.0), (q, 3.3, 5.8), '#bfbaa7', '-y')
        for e in (0, 1):
            x = k * (18.85 + 3.5 * e); b.bx(FREE, (x - 0.16, 0, 5.8), (x + 0.16, 0.5, 12.7), '#a9a391', '-y'); b.tubeh(METAL, [(x, 1.0, 12.6), (x, 4.3, 5.8)], 0.035, 6, '#6e6a60'); [b.bx(METAL, (x - 0.03, 0.4 + t * 3.2, 12.5 - t * 6.7), (x + 0.03, 1.05 + t * 3.25, 12.56 - t * 6.7), '#6e6a60', '-y') for t in (0, .25, .5, .75, 1)]
        for x0, z0, x1, z1 in ((p, 5.75, k * 18.9 if k > 0 else k * 22.4, 5.75), (k * 22.4 if k > 0 else p, 5.75, q if k > 0 else k * 27.4, 5.75)):
            if x1 - x0 > 0.6: rail(b, [(x0, z0), (x1, z1)], 3.3)
    # 像の前の安全柵
    for k in (-1, 1): rail(b, [(k * 4.6, 5.5), (k * 16.8, 5.5)], 0.9); rail(b, [(k * 4.6, 12.4), (k * 16.8, 12.4)], 0.9)
    # ベンチ・灯り・案内板・植え込みの縁石
    for x in (-15.5, 15.5):
        for z in (20, 28, 36): b.bx(FREE, (x - 0.25, 0.38, z - 1.0), (x + 0.25, 0.48, z + 1.0), '#8a6443'); [b.bx(FREE, (x - 0.2, 0.09, z + e - 0.12), (x + 0.2, 0.38, z + e + 0.12), '#b9b4a2') for e in (-0.7, 0.7)]
    for x in (-6.4, 6.4):
        for z in (18, 27, 36, 45): b.bx(FREE, (x - 0.13, 0, z - 0.13), (x + 0.13, 2.5, z + 0.13), '#4a4038', '-y'); b.bx(FREE, (x - 0.24, 2.5, z - 0.24), (x + 0.24, 2.6, z + 0.24), '#3a332c'); b.box('LRT_Lamp', (x, 2.32, z), (0.3, 0.3, 0.3), '#ffe2b0')
    for x, t, u in ((-9.6, '平和観音', '高さ 26.93m　昭和29年完成'), (9.6, '大谷公園 案内図', '← 大谷寺　　大谷資料館 →')):
        f = Face((x - 1.4, 0, 45.6), (1, 0, 0), (0, 0, 1)); [fbox(b, f, FREE, e, e + 0.12, 0, 2.2, 0, 0.12, '#4a3a28') for e in (0.0, 2.68)]; fbox(b, f, FREE, -0.05, 2.85, 0.85, 2.05, 0.02, 0.10, '#e9e2cd'); fbox(b, f, FREE, -0.25, 3.05, 2.2, 2.32, -0.25, 0.4, '#4a3a28'); text(b, f, t, 1.4, 1.68, 0.30, '#2b241c', 0.11, width=2.5); text(b, f, u, 1.4, 1.18, 0.15, '#3f382d', 0.11, width=2.6)
    for k in (-1, 1):
        for z0, z1 in ((16, 24.5), (31.5, 41)): a, c = sorted((k * 9.4, k * 12.6)); b.bx(FREE, (a, 0, z0), (c, 0.42, z1), '#b7b29f', '-y+y'); b.q(FREE, [(a, 0.36, z1), (c, 0.36, z1), (c, 0.36, z0), (a, 0.36, z0)], '#5f6b3a'); b.bx(FREE, (a, 0.30, z0), (a + 0.25, 0.46, z1), '#cbc6b3', '-y'); b.bx(FREE, (c - 0.25, 0.30, z0), (c, 0.46, z1), '#cbc6b3', '-y')
    return b.obj('OY_Plaza')


def rubble():
    """岩の足元の岩屑：大小の割れ石"""
    b = MB(); r = random.Random(44)
    for i in range(17):
        a = r.random() * 6.283; d = 4.6 * math.sqrt(r.random()); q = 0.35 + 1.25 * r.random() ** 2.4; cx, cz = math.cos(a) * d * 1.5, math.sin(a) * d * 0.7; P = []
        for j in range(6):
            t = j / 5; w = math.sin(math.pi * (0.12 + 0.86 * t)); P.append([b.add((cx + math.cos(k * 0.785) * q * w * (1 + 0.32 * N(cx + math.cos(k * 0.785), t * 2, cz + math.sin(k * 0.785))), -0.25 * q + q * 1.15 * t, cz + math.sin(k * 0.785) * q * w * 0.8 * (1 + 0.32 * N(cx + 5 + math.cos(k * 0.785), t * 2, cz)))) for k in range(8)])
        for j in range(5):
            for k in range(8): rf(b, [P[j + 1][k], P[j + 1][(k + 1) % 8], P[j][(k + 1) % 8], P[j][k]], [lin('#b9b8a6')])
        rf(b, P[-1][::-1], [lin('#b9b8a6')])
    return soften(b.obj('OY_Rubble', angle=60), 7.7, 1.2)


def kawara(b, x0, x1, zf, zb, y, h, over=0.7, col='#4b5055'):
    """瓦の切妻屋根。棟は x 方向"""
    zc = (zf + zb) / 2; X0, X1 = x0 - over, x1 + over; sl = h / (zf - zc)
    for s in (1, -1):
        z = zc + s * (zf - zc + over); ye = y - over * sl; q = [(X0, ye, z), (X1, ye, z), (X1, y + h, zc), (X0, y + h, zc)]; b.q(ROOF, q if s > 0 else q[::-1], col); b.q(FREE, [(p[0], p[1] - 0.14, p[2]) for p in (q[::-1] if s > 0 else q)], '#8a745c'); b.q(FREE, ([(X0, ye - 0.14, z), (X1, ye - 0.14, z), (X1, ye, z), (X0, ye, z)])[::s], '#3d4145')
        for x, k in ((X0, -1), (X1, 1)): q = [(x, ye - 0.16, z), (x, ye + 0.04, z), (x, y + h + 0.04, zc), (x, y + h - 0.16, zc)]; b.q(FREE, q if k * s < 0 else q[::-1], '#5b4a3a')
    b.bx(FREE, (X0 - 0.05, y + h - 0.06, zc - 0.16), (X1 + 0.05, y + h + 0.26, zc + 0.16), '#3c4045')


def gable(b, x, zf, zb, y, h, k, col): zc = (zf + zb) / 2; q = [(x, y, zf), (x, y, zb), (x, y + h, zc)]; b.t = PAINT; b.face([b.add(p) for p in (q if k > 0 else q[::-1])], 'LRT_HWall', col)


def minka(name, st):
    """農村の民家。大谷石の腰壁、漆喰と板の壁、瓦屋根、縁側"""
    b = HB(); r = random.Random(st * 9); w, d = (13.0, 7.6) if st == 1 else (10.5, 7.2); h = 3.1 if st == 1 else 5.7; WL = '#ece4d2'; WD = '#6a5038'
    F = [(Face((-w / 2, 0, 0), (1, 0, 0), (0, 0, 1)), w), (Face((w / 2, 0, 0), (0, 0, -1), (1, 0, 0)), d), (Face((w / 2, 0, -d), (-1, 0, 0), (0, 0, -1)), w), (Face((-w / 2, 0, -d), (0, 0, 1), (-1, 0, 0)), d)]
    for i, (f, L) in enumerate(F):
        H = [(0.8 + j * 2.4, 2.6 + j * 2.4, 0.55 if i == 0 else 1.1, 2.3) for j in range(int((L - 1) / 2.4)) if i in (0, 2) or j == 1]; H += [(1.0 + j * 2.7, 2.7 + j * 2.7, 3.7, 4.9) for j in range(int((L - 1) / 2.7))] if st == 2 else []
        wall(b, f, PAINT, 0, L, 0, h, H, WL)
        for q in H: window(b, f, q, 0.09, WD, '#5a4632', mull=(0.5,), t=FREE)
        if i: blocks(b, f, L, 0.95, r, o=0.05, bh=0.32)
        for u in [0] + [L * j / 4 for j in range(1, 5)]: fbox(b, f, FREE, max(0, u - 0.07), min(L, u + 0.07), 0, h, 0, 0.05, WD, 'tb')
    fbox(b, F[0][0], FREE, 0.5, w - 0.5, 0.36, 0.46, 0, 0.95, '#9a7a56'); [b.bx(FREE, (-w / 2 + 0.7 + j * 2.2, 0, 0.78), (-w / 2 + 0.82 + j * 2.2, 0.36, 0.9), WD) for j in range(int((w - 1) / 2.2) + 1)]
    kawara(b, -w / 2, w / 2, 0, -d, h, 2.0); [gable(b, k * w / 2, 0, -d, h, 2.0, k, WL) for k in (-1, 1)]
    if st == 2: q = [(-w / 2 - 0.4, 2.75, 1.5), (w / 2 + 0.4, 2.75, 1.5), (w / 2 + 0.4, 3.35, 0), (-w / 2 - 0.4, 3.35, 0)]; b.q(ROOF, q, '#4b5055'); b.q(FREE, [(p[0], p[1] - 0.12, p[2]) for p in q[::-1]], '#8a745c')
    b.bx(FREE, (w / 2 - 3.0, 0, 0), (w / 2 - 1.2, 0.18, 1.2), '#aaa593', '-y'); b.box('LRT_Lamp', (w / 2 - 1.05, 2.15, 0.14), (0.14, 0.24, 0.14), '#ffdca8')
    return b.obj(name)


def cafe(name, sign, col):
    """石蔵を直した店：石積みの壁、正面はガラスと木の格子、深い庇、看板"""
    b = HB(); r = random.Random(len(name)); w, d, h = 11.0, 7.4, 4.8; F = [(Face((w / 2, 0, 0), (0, 0, -1), (1, 0, 0)), d), (Face((w / 2, 0, -d), (-1, 0, 0), (0, 0, -1)), w), (Face((-w / 2, 0, -d), (0, 0, 1), (-1, 0, 0)), d)]; f = Face((-w / 2, 0, 0), (1, 0, 0), (0, 0, 1))
    for g, L in F: blocks(b, g, L, h, r)
    blocks(b, f, 1.8, h, r); g = Face((w / 2 - 1.8, 0, 0), (1, 0, 0), (0, 0, 1)); blocks(b, g, 1.8, h, r); g = Face((-w / 2 + 1.8, 0, 0), (1, 0, 0), (0, 0, 1)); blocks(b, g, w - 3.6, h - 3.3, r, base=3.3)
    window(b, f, (1.8, w - 1.8, 0.12, 3.3), 0.35, '#c9c4b1', '#3a2d22', mull=(0.2, 0.4, 0.6, 0.8), trans=(0.78,), t=FREE); b.quad('LRT_Light', [f(2.1, 2.9, -0.30), f(w - 2.1, 2.9, -0.30), f(w - 2.1, 3.1, -0.30), f(2.1, 3.1, -0.30)], '#ffdba6')
    fbox(b, f, FREE, 1.2, w - 1.2, 3.36, 3.50, 0, 1.6, '#3d3a36'); b.q(FREE, [f(1.2, 3.35, 0), f(w - 1.2, 3.35, 0), f(w - 1.2, 3.35, 1.6), f(1.2, 3.35, 1.6)], '#a0764a'); [fbox(b, f, FREE, u - 0.07, u + 0.07, 0, 3.36, 1.4, 1.54, '#6b4d33') for u in (1.4, w - 1.4)]
    fbox(b, f, FREE, w / 2 - 2.4, w / 2 + 2.4, 3.72, 4.5, 0, 0.1, col); text(b, f, sign, w / 2, 4.11, 0.52, '#f3e6c8', 0.11, 0.03, width=4.4)
    for k in (-1, 1): x = k * w / 2; q = [(x, h, 0), (x, h, -d), (x, h + 2.3, -d / 2)]; b.face([b.add(p) for p in (q if k > 0 else q[::-1])], 'LRT_Rock', '#c2beac', False, [(0.8, 0.5)] * 3)
    kawara(b, -w / 2, w / 2, 0, -d, h, 2.3, 0.55, '#565b60')
    for x in (-3.4, 3.4): b.bx(FREE, (x - 0.5, 0.68, 2.3), (x + 0.5, 0.74, 3.3), '#9a7a56'); b.bx(FREE, (x - 0.05, 0, 2.75), (x + 0.05, 0.68, 2.85), '#3a332c'); [b.bx(FREE, (x + e - 0.2, 0.40, 2.6), (x + e + 0.2, 0.46, 3.0), '#6b4d33') for e in (-0.85, 0.85)]
    return b.obj(name)


def factory():
    """石材の加工場：波板の大屋根、開いた正面、天井クレーン、石を挽く台"""
    b = HB(); w, d, h = 24.0, 13.0, 7.0; C = '#a9b0ab'
    b.bx(METAL, (-w / 2, 0, -d), (w / 2, h, -d + 0.12), C, '-y'); [b.bx(METAL, (min(k * w / 2, k * (w / 2 - 0.12)), 0, -d), (max(k * w / 2, k * (w / 2 - 0.12)), h, 0), C, '-y') for k in (-1, 1)]; b.bx(METAL, (-w / 2, h - 1.6, -0.1), (w / 2, h, 0.05), '#8f9a96', '')
    for i in range(48): x = -w / 2 + i * w / 48; b.q(METAL, [(x + 0.1, h - 1.6, 0.07), (x + 0.2, h - 1.6, 0.07), (x + 0.2, h, 0.07), (x + 0.1, h, 0.07)], '#7f8a86')
    for s in (1, -1): z = -d / 2 + s * (d / 2 + 0.6); q = [(-w / 2 - 0.6, h - 0.1, z), (w / 2 + 0.6, h - 0.1, z), (w / 2 + 0.6, h + 1.9, -d / 2), (-w / 2 - 0.6, h + 1.9, -d / 2)]; b.q(METAL, q if s > 0 else q[::-1], '#6f7d86'); b.q(FREE, [(p[0], p[1] - 0.1, p[2]) for p in (q[::-1] if s > 0 else q)], '#5d625f')
    for k in (-1, 1): gable(b, k * w / 2, 0, -d, h, 1.9, k, C)
    for i in range(5): x = -w / 2 + 0.3 + i * (w - 0.6) / 4; b.bx(FREE, (x - 0.14, 0, -0.25), (x + 0.14, h - 1.6, 0.03), '#5f6b70')
    b.q(FREE, [(-w / 2, 0.05, 0), (w / 2, 0.05, 0), (w / 2, 0.05, -d), (-w / 2, 0.05, -d)], '#8f8c82'); b.bx(FREE, (-w / 2 + 0.3, h - 1.9, -7), (w / 2 - 0.3, h - 1.45, -6.6), '#d19a2a'); b.bx(FREE, (-3, h - 2.4, -7.3), (-1.8, h - 1.9, -6.3), '#c94a2f')
    for x, z in ((-7, -5), (1, -8), (7, -4)): b.box('LRT_Rock', (x, 0.9, z), (2.4, 1.2, 1.3), '#d2ccb8', 0.03); b.bx(FREE, (x - 1.4, 0.05, z - 0.8), (x + 1.4, 0.3, z + 0.8), '#5b5f60')
    b.box('LRT_Light', (0, h - 1.7, -4), (18, 0.08, 0.2), '#fff1d8'); f = Face((-w / 2, 0, 0.1), (1, 0, 0), (0, 0, 1)); text(b, f, '大谷石材', w / 2, h - 0.8, 0.95, '#2d3432', 0.02)
    return cap_uv(b).obj('OY_Factory')


def stoneyard():
    """出荷を待つ大谷石の切石の山"""
    b = MB(); r = random.Random(21)
    for cx, cz, nx, ny in ((-2.2, 0, 4, 4), (1.6, 0.3, 3, 3), (4.6, -0.2, 2, 2)):
        for j in range(ny):
            for i in range(nx - (j // 2)):
                for k in range(3): b.box('LRT_Rock', (cx + (i - (nx - 1) / 2) * 0.98 + r.uniform(-.04, .04), 0.27 + j * 0.47, cz + (k - 1) * 0.94 + r.uniform(-.05, .05)), (0.92, 0.42, 0.90), mix(TUFF[r.randrange(5)], '#d9ccae', r.random() * 0.6), 0.015)
            b.box('LRT_Plain', (cx, 0.03 + j * 0.47, cz), (nx * 0.9, 0.06, 0.08), '#8a6f4e')
    return cap_uv(b).obj('OY_Blocks')


def cedar(name, seed):
    """杉：細い円錐に葉の板を重ねた軽い形（高さ 12m）"""
    b = MB(); r = random.Random(seed * 71); H = 12.0; b.cyl('LRT_Plain', (0, -0.4, 0), (0, H * 0.72, 0), 0.20, 0.05, 5, '#5d4535', '')
    for i in range(34):
        t = i / 33; y = H * (0.20 + 0.75 * t); R = (1.95 if seed == 1 else 2.35) * (1 - t) ** 0.8 + 0.22; a = i * 2.399 + r.random() * 0.5; c = Vector((math.cos(a) * R * 0.52, y, math.sin(a) * R * 0.52)); s = R * 0.72 + 0.42; U = Vector((-math.sin(a), 0.1 * r.uniform(-1, 1), math.cos(a))); W = Vector((math.cos(a) * 0.45, 0.89, math.sin(a) * 0.45)) * -1
        k = 0.42 + 0.50 * t + r.uniform(-.08, .08); ids = [b.add(c + U * p * s + W * q * s * 1.15) for p, q in ((-1, 1), (1, 1), (1, -1), (-1, -1))]
        for q in ids: v = b.v[q]; b.vn[q] = Vector((v.x, (y - H * 0.35) * 0.12 + 0.35, v.z)).normalized()
        b.face(ids, 'LRT_Leaf', (k, k, k), True, [(0, 0), (1, 0), (1, 1), (0, 1)])
    return b.obj(name)


def rock_material():
    """継ぎ目のない 3.2m 角の岩肌：細かなざらつき、大きさも並びも不ぞろいのミソ（くぼみ）。rock_normal の青は粗さ"""
    S = 1024; g = np.random.default_rng(5); fy, fx = np.meshgrid(np.fft.fftfreq(S) * S, np.fft.fftfreq(S) * S, indexing='ij')
    def sp(lo, hi, beta, sx=1, sy=1):
        k = np.hypot(fx * sx, fy * sy); A = np.where((k >= lo) & (k <= hi), np.maximum(k, 1.0) ** -beta, 0); q = np.fft.ifft2(np.fft.fft2(g.standard_normal((S, S))) * A).real; return q / q.std()
    ss = lambda a, b_, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b_ - a), 0, 1))
    low, mid, fine = sp(1, 12, 1.0), sp(8, 70, 1.1), sp(60, 420, 0.6); den = sp(2, 9, 0.6)
    pit = np.maximum(ss(1.75, 2.45, sp(16, 42, 0.2, 0.75, 1.3) + 0.45 * den), 0.8 * ss(1.9, 2.6, sp(45, 110, 0.1) + 0.5 * den)); hgt = 0.55 * low * 0.35 + 0.30 * mid + 0.11 * fine - 1.6 * pit
    dx, dy = (np.roll(hgt, -1, 1) - np.roll(hgt, 1, 1)) * 1.15, (np.roll(hgt, -1, 0) - np.roll(hgt, 1, 0)) * 1.15; l = np.sqrt(dx * dx + dy * dy + 1); rough = np.clip(0.86 + 0.05 * mid + 0.08 * pit, 0, 1)
    v = 0.5 * (1 + 0.075 * low + 0.085 * mid + 0.07 * fine); col = np.stack([v * (1 + 0.020 * low), v, v * (1 - 0.030 * low)], 2); col = col * (1 - pit[..., None] * np.array([.42, .50, .60])); d = tempfile.mkdtemp(prefix='oya_')
    def image(name, a, srgb):
        a = np.clip(a, 0, 1); a = np.where(a <= .0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - .055) if srgb else a; im = bpy.data.images.new(name, S, S, alpha=False); im.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'
        im.pixels.foreach_set(np.concatenate((a, np.ones((S, S, 1))), 2).astype(np.float32).ravel()); im.filepath_raw = os.path.join(d, name + '.png'); im.file_format = 'PNG'; im.save(); im.pack(); return im
    C, M = image('rock_color', col, True), image('rock_normal', np.stack([0.5 - dx / l / 2, 0.5 - dy / l / 2, rough], 2), False); t = material('LRT_Rock').node_tree; p = t.nodes['Principled BSDF']; a, n, k = t.nodes.new('ShaderNodeTexImage'), t.nodes.new('ShaderNodeTexImage'), t.nodes.new('ShaderNodeNormalMap')
    a.image, n.image = C, M; t.links.new(a.outputs[0], p.inputs['Base Color']); t.links.new(n.outputs[0], k.inputs['Color']); t.links.new(k.outputs[0], p.inputs['Normal']); print('@@ rock pit %.3f' % pit.mean())


OB = [crag('OY_CragA', 34, 20, 27, 3.1, 96, 28, 3.3), crag('OY_CragB', 24, 17, 34, 8.4, 80, 32, 3.0), crag('OY_CragC', 46, 22, 21, 14.7, 112, 24, 3.7), crag('OY_Low', 15, 10, 7.5, 21.3, 44, 12, 1.5), cut('OY_CutA', 48, 28, 5), cut('OY_CutB', 40, 22, 12), kannon(), temple(), museum(), store(), stonewall(), plaza(), crag('OY_Ridge', 62, 17, 8.5, 33.7, 104, 16, 2.4), rubble(), minka('OY_Minka', 1), minka('OY_Minka2', 2), cafe('OY_Cafe', '石の蔵 CAFE', '#3b3029'), cafe('OY_Shop', '大谷みやげ', '#7a2f22'), factory(), stoneyard(), cedar('OY_Cedar_A', 1), cedar('OY_Cedar_B', 2)]
skip = ('LRT_HGlass', 'LRT_Letter', 'LRT_Light', 'LRT_Leaf', 'LRT_Lamp')
bake_ao(OB[:6], 0.62, 5.0, 14, 0.0, span=80, skip=skip); bake_ao(OB[6:9], 0.66, 3.4, 16, 0.0, span=90, skip=skip); bake_ao(OB[9:12], 0.55, 0.8, 14, 0.0, span=40, skip=skip); bake_ao(OB[12:13], 0.6, 4.0, 14, 0.0, span=60, skip=skip); bake_ao(OB[13:19], 0.55, 1.4, 14, 0.0, span=30, skip=skip)
rock_material()
for o in OB: print('@@', o.name, tri_count([o]))
if 'noexport' not in args(): export('oya_scenery.glb', OB, images='WEBP', quality=84)
if 'norender' not in args(): print('@@ 確認はゲーム画面で行う（岩肌の画像はゲーム側の三方向貼り付けでしか出ない）')
