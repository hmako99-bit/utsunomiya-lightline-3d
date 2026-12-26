"""HU300形（ライトライン）3車体連接：car_end / car_mid / bellows

使い方: blender --background --factory-startup --python build_train.py -- end|mid|bellows [norender] [only=nose,side]
形は実車写真（側面・正面・屋上・運転台）から寸法比を読み取って作った。
  ・黒い車体に、涙滴形の運転室側窓と前面の黒いマスクを囲む黄色のフレーム
  ・ドアは片側4枚。A車左 1・中間車 1・B車右 2 の点対称（端の車は同じ形を 180°回して使う）
ゲームの既存値に一致：幅2.65m、車体間隔 CARX=9.6m、全長29.5m、床面 0.37m、架線 5.0m。
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lrt_common import *
from skin import *

BLACK, DARK, SKIRT = '#0b0c0f', '#15171a', '#1c1e21'
LINING, PILLAR, FLOOR = '#d4d6d4', '#83888c', '#5c6064'
YRAIL, SEATK, SEATG, YHEAD = '#f0b400', '#1d2024', '#6d757c', '#e9b800'
REAR = -4.55
SEC = [(0.22, 1.280), (0.5, 1.314), (0.9, 1.325), (1.7, 1.325), (2.3, 1.322), (2.7, 1.306), (3.0, 1.258), (3.2, 1.170), (3.34, 1.040), (3.43, 0.88), (3.48, 0.70)]
TIP = [(0.22, 4.78), (0.35, 4.95), (0.5, 5.06), (0.7, 5.13), (0.9, 5.15), (1.1, 5.125), (1.3, 5.04), (1.7, 4.80), (2.1, 4.49), (2.5, 4.13), (2.85, 3.76), (3.05, 3.49), (3.2, 3.22), (3.33, 2.90), (3.42, 2.56), (3.48, 2.20)]
XS, SEAM = 1.55, 1.80
FD, RD = (0.20, 1.50), (-4.02, -2.72)        # 前ドア・後ドア（右側だけ）
DY = (0.30, 2.72)                              # ドア開口の高さ
WY = (1.27, 2.66)                              # 客室窓の高さ
BG = -1.25                                     # 端の車の台車位置
# 運転室側窓（側面図）
TEAR = smooth_curve([(1.83, 1.00), (2.35, 1.03), (2.9, 1.13), (3.4, 1.27), (3.78, 1.42), (4.00, 1.58), (4.06, 1.76), (3.96, 2.02), (3.70, 2.32), (3.32, 2.62), (2.85, 2.86), (2.35, 3.00), (1.83, 3.05)], 4)
# 前面マスクの縁（正面図の半幅）
MASK = [(0.22, 0.60), (0.34, 0.72), (0.5, 0.80), (0.8, 0.868), (1.3, 0.90), (1.9, 0.905), (2.5, 0.885), (2.9, 0.855), (3.15, 0.815), (3.3, 0.775), (3.40, 0.735), (3.48, 0.695)]
STRIPE = [(REAR, 0.545), (-3.3, 0.545), (-2.2, 0.575), (-1.2, 0.635), (-0.4, 0.695), (0.2, 0.735), (1.49, 0.80), (1.50, 0.97), (SEAM, 0.97)]


def stripe_y(x): return interp(STRIPE, x)
def wedge_y(x): return interp([(-1.5, 3.47), (-0.6, 3.36), (0.4, 3.235), (1.2, 3.145), (SEAM, 3.09)], x)


def lining(b, k, segs, doors, x0, x1):
    """客室の内張り（窓の下・上・柱）"""
    z = k * 1.262
    def q(xa, xb, ya, yb, col, za=z, zb=None):
        zb = za if zb is None else zb
        P = [(xa, ya, za), (xb, ya, za), (xb, yb, zb), (xa, yb, zb)]
        b.quad('LRT_Plain', P[::-1] if k > 0 else P, col)
    for (a, c), wins in segs:
        n = max(1, round((c - a) / 0.9))
        for i in range(n):
            p, r = a + (c - a) * i / n, a + (c - a) * (i + 1) / n
            q(p, r, 0.37, 0.95, '#3d4247'); q(p, r, 0.95, WY[0] - 0.02, '#b98d52')       # 腰板は木目調
            q(p, r, WY[1] + 0.02, 3.05, '#dfe0dd', z, k * 1.19)
        xs = [a] + [t for w in wins for t in w] + [c]
        for p, r in zip(xs[::2], xs[1::2]):
            q(p, r, WY[0] - 0.02, WY[1] + 0.02, '#4a4f55')
    for a, c in doors:
        q(a, c, DY[1], 3.05, '#dfe0dd', z, k * 1.19)


def seat(b, x, z, d):
    """座面・背もたれ・黄色い枕カバー。d=+1 で前向き"""
    b.box('LRT_Plain', (x, 0.60, z), (0.42, 0.44, 0.42), '#2a2d31', skip='-y')
    b.box('LRT_Plain', (x + 0.02 * d, 0.85, z), (0.46, 0.09, 0.44), SEATG, bevel=0.03, skip='-y')
    R = rotZ(0.16 * d)
    c = Vector((x - 0.24 * d, 1.20, z))
    b.box('LRT_Plain', c, (0.09, 0.72, 0.44), SEATK, bevel=0.03, rot=R, skip='-y-x' if d > 0 else '-y+x')
    b.quad('LRT_Plain', [c + R @ Vector((-0.045 * d, y, z_)) for y, z_ in ((-0.36, -0.19), (-0.36, 0.19), (0.33, 0.19), (0.33, -0.19))], SEATK, two=True)
    f = R @ Vector((0.048 * d, 0, 0))
    b.box('LRT_Plain', c + f + R @ Vector((0, -0.10, 0)), (0.012, 0.36, 0.34), SEATG, rot=R, skip='-x' if d > 0 else '+x')
    b.box('LRT_Plain', c + f + R @ Vector((0, 0.19, 0)), (0.014, 0.18, 0.30), YHEAD, rot=R, skip='-x' if d > 0 else '+x')
    b.tube('LRT_Metal', [(x - 0.29 * d, 1.45, z - 0.20), (x - 0.33 * d, 1.62, z - 0.17), (x - 0.33 * d, 1.62, z + 0.17), (x - 0.29 * d, 1.45, z + 0.20)], 0.014, 4, '#2b2e32', caps='')


PEOPLE = [('#34495e', '#221c19'), ('#7a3b3b', '#2a201b'), ('#d8d2c4', '#4a3424'), ('#3e5b45', '#16120f'), ('#8894a3', '#8d8a86'), ('#a9813a', '#1f1814')]


def rider(b, x, z, n, stand=False, d=1):
    """窓越しに見える乗客。肩・腕・首・髪のある姿で、座る人は手をひざに、立つ人は片手でつり革を持つ"""
    top, hair = PEOPLE[n % 6]
    y, SK, fem = 0.44 if stand else 0.0, ('#d9ac8b', '#cfa07c', '#e2b797')[n % 3], n % 2 == 1
    k = 0.95 if fem else 1.0
    P = lambda u, v, w: (x + u * d, v + y, z + w * k)
    if stand:
        for q in (-0.085, 0.085):
            b.tube('LRT_Plain', [(x, 1.36, z + q), (x + 0.01 * d, 0.90, z + q), (x, 0.44, z + q)], [0.088, 0.066, 0.050], 7, '#23272f', caps='')
            b.box('LRT_Plain', (x + 0.04 * d, 0.405, z + q), (0.25, 0.07, 0.09), '#17181a', bevel=0.012, skip='-y')
    else:
        for q in (-0.09, 0.09):
            b.tube('LRT_Plain', [(x - 0.06 * d, 0.94, z + q), (x + 0.34 * d, 0.95, z + q), (x + 0.39 * d, 0.90, z + q), (x + 0.38 * d, 0.45, z + q)], [0.085, 0.072, 0.066, 0.048], 7, '#2b303a', caps='')
    # 胴：腰から肩へ広がり、首の付け根へすぼまる
    b.lathe('LRT_Plain', [(0.82, 0), (0.86, 0.14), (0.95, 0.30), (1.0, 0.42), (0.94, 0.50), (0.66, 0.555), (0.32, 0.585)], 12, top, Matrix.Translation((x, 0.88 + y, z)), (0.122, 1, 0.200 * k))
    for q in (-1, 1):
        up = stand and q == (1 if n % 4 < 2 else -1)
        L = [P(0, 1.385, 0.185 * q), P(0.04, 1.52, 0.27 * q), P(0.09, 1.78, 0.20 * q)] if up else [P(0, 1.385, 0.185 * q), P(-0.02, 1.14, 0.245 * q), P(0.17 if not stand else 0.05, 0.985 if not stand else 0.90, (0.12 if not stand else 0.24) * q)]
        b.tube('LRT_Plain', L, [0.062, 0.050, 0.038], 7, top, caps='')
        b.ball('LRT_Plain', L[-1], (0.040, 0.034, 0.034), SK, 6, 4)
    b.cyl('LRT_Plain', P(0, 1.43, 0), P(0.012, 1.56, 0), 0.048, seg=8, col=SK, caps='')
    b.ball('LRT_Plain', P(0.016, 1.628, 0), (0.088, 0.112, 0.072), SK, 12, 8)
    b.ball('LRT_Plain', P(0.104, 1.612, 0), (0.014, 0.020, 0.012), SK, 5, 4)
    for q in (-1, 1): b.ball('LRT_Plain', P(0.0, 1.622, 0.074 * q), (0.018, 0.027, 0.010), SK, 5, 4)
    b.ball('LRT_Plain', P(-0.012, 1.672, 0), (0.094, 0.086, 0.082), hair, 12, 8)
    b.ball('LRT_Plain', P(-0.045, 1.630 if not fem else 1.585, 0), (0.062, 0.085 if not fem else 0.135, 0.076 if not fem else 0.082), hair, 10, 7)


def interior(b, x0, x1, seats, folk, poles):
    n = round((x1 - x0) / 1.8)
    for i in range(n):
        a, c = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
        b.quad('LRT_Plain', [(a, 0.37, 1.26), (c, 0.37, 1.26), (c, 0.37, -1.26), (a, 0.37, -1.26)], FLOOR)
        b.quad('LRT_Plain', [(a, 3.05, -1.2), (c, 3.05, -1.2), (c, 3.05, 1.2), (a, 3.05, 1.2)], '#eceae4')
    for z in (-0.52, 0.52):
        b.box('LRT_Light', ((x0 + x1) / 2, 3.035, z), (x1 - x0 - 0.3, 0.03, 0.13), '#ffffff', skip='+y-x+x')
        b.cyl('LRT_Metal', (x0 + 0.2, 2.42, z * 1.3), (x1 - 0.2, 2.42, z * 1.3), 0.015, seg=5, col='#c9ccce', caps='')
        x = x0 + 0.6
        while x < x1 - 0.4:                       # つり革
            b.box('LRT_Plain', (x, 2.32, z * 1.3), (0.012, 0.18, 0.02), '#5a5f64', skip='+y-y')
            b.box('LRT_Plain', (x, 2.18, z * 1.3), (0.025, 0.09, 0.12), '#1a1c1f')
            x += 0.95
    for x, z in poles:
        b.cyl('LRT_Metal', (x, 0.38, z), (x, 3.04, z), 0.018, seg=6, col=YRAIL, caps='')
    for x, z, d in seats: seat(b, x, z, d)
    for i, (x, z, st, d) in enumerate(folk): rider(b, x, z, i, st, d)


def side_tools(b, S, k, wins, doors, x0, x1):
    """窓の縁・見切り・ドア枠（右左それぞれ）"""
    for w in wins:
        P = [S.fx(x, y) for x, y in w]
        S.reveal(b, P, k, 0, -0.05, 'LRT_Plain', '#111316')
    for a, c in doors:
        P = [S.fx(x, y) for x, y in ((a, DY[0]), (a, DY[1]), (c, DY[1]), (c, DY[0]))]
        S.reveal(b, P, k, 0, -0.10, 'LRT_Plain', '#101215', closed=False)
        z = k * 1.29
        b.box('LRT_Metal', ((a + c) / 2, 0.30, z), (c - a, 0.05, 0.07), '#3b3f43')
        b.box('LRT_Metal', ((a + c) / 2, 0.372, k * 1.20), (c - a, 0.012, 0.12), '#a8adb0', skip='-y')
        b.box('LRT_Plain', ((a + c) / 2, 0.375, k * 1.10), (c - a, 0.012, 0.06), YRAIL, skip='-y')


def text_decal(b, S, k, xa, xb, ya, yb, uv, off=0.004):
    """側面に貼る文字。uv は (u0, v0, u1, v1)。左右どちらも外から見て読める向き"""
    P = [S.at(*S.fx(x, y), k, off)[0] for x, y in ((xa, ya), (xb, ya), (xb, yb), (xa, yb))]
    u0, v0, u1, v1 = uv
    if k > 0: b.quad('LRT_Decal', P, '#ffffff', [(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
    else: b.quad('LRT_Decal', [P[1], P[0], P[3], P[2]], '#ffffff', [(u0, v0), (u1, v0), (u1, v1), (u0, v1)])


UV_LOGO, UV_NUM, UV_ICON = (0.0, 0.5, 0.75, 1.0), (0.0, 0.0, 0.5, 0.5), (0.5, 0.0, 1.0, 0.5)


def door(name, cx, k, h):
    """両開きプラグドアの片側。全面ガラス＋黒枠。原点＝扉の中心（既存ロジックが x/z を動かす）"""
    b = MB()
    y0, y1, w = DY[0] + 0.045 - 1.7, DY[1] - 0.01 - 1.7, 0.322
    K = '#0d0e11'
    for s in (1, -1):
        z = s * 0.018
        def f(mat, xa, xb, ya, yb, col, zz=z):
            P = [(xa, ya, zz), (xb, ya, zz), (xb, yb, zz), (xa, yb, zz)]
            b.quad(mat, P if s > 0 else P[::-1], col)
        f('LRT_Gloss', -w, w, y0, y0 + 0.16, K); f('LRT_Gloss', -w, w, y1 - 0.09, y1, K)
        f('LRT_Gloss', -w, -w + 0.045, y0 + 0.16, y1 - 0.09, K); f('LRT_Gloss', w - 0.045, w, y0 + 0.16, y1 - 0.09, K)
    P = [(-w + 0.045, y0 + 0.16, 0.012 * k), (w - 0.045, y0 + 0.16, 0.012 * k), (w - 0.045, y1 - 0.09, 0.012 * k), (-w + 0.045, y1 - 0.09, 0.012 * k)]
    b.quad('LRT_Glass', P if k > 0 else P[::-1], '#ffffff')
    for x in (-w, w): b.box('LRT_Gloss', (x, (y0 + y1) / 2, 0), (0.014, y1 - y0, 0.036), K)
    for y in (y0, y1): b.box('LRT_Gloss', (0, y, 0), (2 * w, 0.014, 0.036), K)
    # 合わせ目の黄色い縦の手すり（実車で外からいちばん目立つ部品）
    x = -h * (w - 0.095)
    b.box('LRT_Paint', (x, 0.20, -k * 0.045), (0.034, 1.30, 0.034), '#ffffff', bevel=0.008)
    for y in (-0.40, 0.80): b.box('LRT_Metal', (x, y, -k * 0.028), (0.02, 0.03, 0.03), '#55595e')
    if h > 0:   # 開ボタン
        b.cyl('LRT_Metal', (-w + 0.022, -0.40, k * 0.016), (-w + 0.022, -0.40, k * 0.030), 0.020, seg=10, col='#c8ccd0')
        b.cyl('LRT_Plain', (-w + 0.022, -0.40, k * 0.030), (-w + 0.022, -0.40, k * 0.034), 0.014, seg=10, col='#2fa84f')
    return b.obj(name, (cx, 1.7, k * 1.297), local=True)


def bogie(b, x):
    for k in (1, -1):
        b.box('LRT_Metal', (x, 0.36, k * 0.86), (2.0, 0.13, 0.12), '#3a3e43', bevel=0.03)
        b.box('LRT_Metal', (x, 0.27, k * 0.86), (0.62, 0.12, 0.13), '#33373b', bevel=0.03)
        for w in (-0.9, 0.9):
            b.box('LRT_Metal', (x + w, 0.30, k * 0.86), (0.28, 0.22, 0.17), '#474c51', bevel=0.04)
            b.cyl('LRT_Metal', (x + w, 0.30, k * 0.93), (x + w, 0.30, k * 0.965), 0.075, seg=10, col='#8b9095')
        for w in (-0.34, 0.34):
            b.cyl('LRT_Plain', (x + w, 0.40, k * 0.86), (x + w, 0.47, k * 0.86), 0.10, seg=8, col='#15171a')
        b.box('LRT_Plain', (x, 0.17, k * 0.80), (1.2, 0.06, 0.09), '#23262a')
        b.tube('LRT_Metal', [(x - 0.5, 0.22, k * 0.95), (x + 0.5, 0.40, k * 0.95)], 0.022, 5, '#6c7277')
    b.box('LRT_Plain', (x, 0.32, 0), (0.5, 0.2, 1.5), '#1c1e21')


def axle(name, x):
    b = MB()
    for k in (1, -1):
        prof = [(0.05, -0.075), (0.20, -0.07), (0.215, -0.04), (0.265, -0.065), (0.300, -0.065), (0.300, 0.03), (0.325, 0.045), (0.24, 0.06)]
        col = lambda i, j: '#5b6065' if i < 2 else '#a9afb4' if i in (3, 4) else '#7c8287'
        M = Matrix.Translation((0, 0, k * 0.56)) @ (Matrix.Rotation(math.pi / 2, 4, 'X') if k < 0 else Matrix.Rotation(-math.pi / 2, 4, 'X'))
        b.lathe('LRT_Metal', prof, 16, col, M)
        for i in range(4):
            a = i * math.pi / 2
            b.box('LRT_Metal', (math.cos(a) * 0.13, math.sin(a) * 0.13, k * 0.638), (0.035, 0.035, 0.02), '#c3c8cc', skip='-z' if k > 0 else '+z')
    b.cyl('LRT_Metal', (0, 0, -0.5), (0, 0, 0.5), 0.055, seg=6, col='#3d4145', caps='')
    return b.obj(name, (x, 0.3, 0), local=True)


# ---------------------------------------------------------------- 屋上（黒い機器が枠の中に並ぶ）
def cap_roof(b, S, x1):
    """肩から中央へのゆるい丸み"""
    n = max(3, round((x1 - S.x0) / 1.1))
    X = [S.x0 + (x1 - S.x0) * i / n for i in range(n + 1)]
    Z = [(0.70, 3.48), (0.45, 3.503), (0, 3.512), (-0.45, 3.503), (-0.70, 3.48)]
    b.loft([[(x, y, z) for z, y in Z] for x in X], lambda i, j: ('LRT_Gloss', BLACK), closed=False, flip=True)


def louver(b, x, y, z, L, h, k, n=5, col='#0a0b0c'):
    for i in range(n):
        b.box('LRT_Plain', (x, y + h * (i + 0.5) / n, z), (L, h / n * 0.45, 0.014), col, skip='-z' if k > 0 else '+z')


def hvac(b, x, L, w=1.52, h=0.24):
    y = 3.50
    b.box('LRT_Plain', (x, y + h / 2, 0), (L, h, w), '#8f9599', bevel=0.05, skip='-y')
    b.box('LRT_Plain', (x, y + h + 0.006, 0), (L * 0.94, 0.012, w * 0.90), '#a4aaae', bevel=0.004, skip='-y')
    for i in range(2):
        cx = x + (i - 0.5) * L * 0.46
        b.cyl('LRT_Plain', (cx, y + h, 0), (cx, y + h + 0.045, 0), 0.36, 0.33, 20, '#6c7175', caps='')
        b.cyl('LRT_Plain', (cx, y + h + 0.012, 0), (cx, y + h + 0.016, 0), 0.33, seg=20, col='#141618', caps='1')
        for a in range(5):
            b.box('LRT_Metal', (cx, y + h + 0.030, 0), (0.60, 0.006, 0.055), '#3a3e42', rot=rotY(a * math.pi / 5) @ rotX(0.4), skip='-y')
        for r in (0.13, 0.24):
            ring = [(cx + math.cos(t) * r, y + h + 0.046, math.sin(t) * r) for t in (i2 * math.pi / 6 for i2 in range(13))]
            b.tube('LRT_Metal', ring, 0.006, 3, '#8c9195', caps='', smooth=False)
    for k in (1, -1):
        louver(b, x, y + 0.03, k * (w / 2 + 0.004), L * 0.86, h - 0.08, k, 5, '#54595d')


def case(b, x, L, w, h, col='#24272a', z=0, ribs=3):
    y = 3.50
    b.box('LRT_Plain', (x, y + 0.02 + h / 2, z), (L, h, w), col, bevel=0.025, skip='-y')
    for i in range(ribs):
        b.box('LRT_Plain', (x + (i - (ribs - 1) / 2) * L / max(1, ribs), y + 0.02 + h + 0.008, z), (0.04, 0.02, w * 0.92), '#3a3e42', skip='-y')
    for k in (1, -1):
        for e in (1, -1):
            b.box('LRT_Metal', (x + e * L * 0.38, y + h * 0.55, z + k * (w / 2 + 0.008)), (0.05, 0.06, 0.016), '#7b8085')


def rails(b, x0, x1, yo=0.0):
    """機器を囲む側枠"""
    for k in (1, -1):
        b.box('LRT_Gloss', ((x0 + x1) / 2, 3.545 + yo, k * 0.86), (x1 - x0, 0.15, 0.035), BLACK, bevel=0.008)
        n = round((x1 - x0) / 1.1)
        for i in range(n + 1):
            x = x0 + 0.08 + (x1 - x0 - 0.16) * i / n
            b.box('LRT_Metal', (x, 3.52, k * 0.80), (0.04, 0.10, 0.09), '#3a3e42')


def cables(b, x0, x1, z, n=3):
    for i in range(n):
        q = z + i * 0.05
        b.tube('LRT_Plain', [(x0, 3.53, q), (x0 + (x1 - x0) * 0.35, 3.535, q + 0.02), (x0 + (x1 - x0) * 0.7, 3.53, q - 0.01), (x1, 3.53, q)], 0.016, 5, '#0f1012', caps='')


def end_wall(b, S, x, s):
    """妻面：幌のまわりの額縁と通路の内側"""
    O = [S.pos(max(0, x - S.x0), v) for v in [S.v0 + (S.v1 - S.v0) * i / 14 for i in range(15)]]
    I = [Vector((x, clamp(p.y, 0.36, 3.02), min(1.10, p.z * 0.88) if p.y < 3.0 else p.z * 0.8)) for p in O]
    for k in (1, -1):
        for a, c, d, e in zip(O, O[1:], I[1:], I):
            P = [(q.x, q.y, q.z * k) for q in (a, c, d, e)]
            b.quad('LRT_Plain', P if s * k < 0 else P[::-1], '#121417')
    P = [(x, O[-1].y, O[-1].z), (x, O[-1].y, -O[-1].z), (x, I[-1].y, -I[-1].z), (x, I[-1].y, I[-1].z)]
    b.quad('LRT_Plain', P if s < 0 else P[::-1], '#121417')


def under(b, S, x0, x1, bg):
    for xa, xb in ((x0, bg - 1.2), (bg + 1.2, x1)):
        b.box('LRT_Plain', ((xa + xb) / 2, 0.265, 0), (xb - xa, 0.17, 2.44), '#101113', skip='+y')
    b.box('LRT_Plain', (bg, 0.44, 0), (2.4, 0.06, 2.3), '#0d0e10', skip='+y')


# ---------------------------------------------------------------- 先頭車
def glass_front(S):
    """前面窓の輪郭（右半分。q が先頭中央に達するところで終わる開いた線）"""
    pts = [(0.0, 1.325)]
    side = [(0.62, 1.325), (0.745, 1.345), (0.805, 1.43), (0.822, 1.60), (0.822, 2.0), (0.805, 2.4), (0.785, 2.66), (0.765, 2.90), (0.735, 3.02), (0.655, 3.065)]
    top = [(0.0, 3.085)]
    P = [(0.0, 1.325), (0.2, 1.325), (0.4, 1.325)] + side + [(0.4, 3.08), (0.2, 3.085)] + top
    return [S.fz(z, y) for z, y in P]


def build_end():
    b = MB()
    hl = MB()                                       # 灯具は別部品（運転台視点では隠す）
    S = Skin(SEC, REAR, XS, TIP, a=2.75, b=4.0)
    fy = lambda P: [S.fx(x, y) for x, y in P]
    mask = [S.fz(interp(MASK, y), y) for y in [0.22 + (3.48 - 0.22) * i / 30 for i in range(31)]]
    tear = fy(TEAR)
    ws = glass_front(S)
    in_ws = lambda q, v: inside(ws + [(S.q1 + 1, ws[-1][1]), (S.q1 + 1, ws[0][1])], q, v)
    stripe = [S.fx(x, stripe_y(x)) for x in [REAR + (FD[0] - REAR) * i / 16 for i in range(17)]]
    st2 = [S.fx(x, stripe_y(x)) for x in (FD[1], 1.65, SEAM)]
    wedge = [S.fx(x, wedge_y(x)) for x in [-1.5 + (SEAM + 1.5) * i / 14 for i in range(15)]]
    seam = [(SEAM - S.x0, S.v0 + (S.v1 - S.v0) * i / 20) for i in range(21)]
    grille = [S.fz(z, y) for z, y in [(0.0, 0.60), (0.35, 0.60), (0.60, 0.585), (0.70, 0.40), (0.72, 0.30)]]
    step = lambda q, v: 0.55 if q < S.q0 - 0.3 and v < 2.75 else 0.30 if q < S.q0 else 0.17 if q > S.q0 + 1.6 else 0.23

    for k in (1, -1):
        doors = [FD, RD] if k > 0 else [FD]
        spans = [(-2.66, -1.26), (-1.20, 0.14)] if k > 0 else [(-4.12, -2.74), (-2.68, -1.29), (-1.23, 0.14)]
        wins = [round_rect(a, c, WY[0], WY[1], 0.05) for a, c in spans]
        dr = [[S.fx(x, y) for x, y in ((a, DY[0]), (c, DY[0]), (c, DY[1]), (a, DY[1]))] for a, c in doors]
        wq = [fy(w) for w in wins]
        rq = [fy(offset_poly(w, 0.018)) for w in wins]
        V, F = S.mesh([mask, ws, [p for p in stripe], st2, wedge, seam, grille], [tear, fy(offset_poly(TEAR, 0.03))] + dr + wq + rq, step)
        tout = fy(offset_poly(TEAR, 0.03))
        wheel = lambda x, y: abs(x - BG) < 1.2 and y < 0.30

        def pick(x, y, z, q, v):
            if any(inside(d, q, v) for d in dr) or wheel(x, y): return None
            if any(inside(w, q, v) for w in wq) or inside(tear, q, v) or in_ws(q, v): return ('LRT_Glass', '#ffffff')
            if any(inside(w, q, v) for w in rq): return ('LRT_Plain', '#4a4e52')
            if x > XS and abs(z) < interp(MASK, y):
                return ('LRT_Gloss', '#050607' if y < 0.6 and abs(z) < 0.71 and y < lut([(0, 0.60), (0.35, 0.60), (0.60, 0.585), (0.70, 0.40), (0.72, 0.30)], abs(z))[0] else BLACK)
            if inside(tout, q, v) or x < SEAM + 0.06 and 0.97 < y < 3.09 and x > 1.5: return ('LRT_Gloss', '#060708')
            if x > SEAM: return ('LRT_Paint', '#ffffff')
            if y < stripe_y(x) or y > wedge_y(x) and x > -1.5: return ('LRT_Paint', '#ffffff')
            return ('LRT_Gloss', BLACK)
        S.emit(b, V, F, pick, k)

        # 運転室の内張り：外板と同じ割り方で内側に張る
        def pick_in(x, y, z, q, v):
            if x < SEAM + 0.02 or y < 0.95 or y > 3.2 or inside(tear, q, v) or in_ws(q, v): return None
            return ('LRT_Plain', '#24272b' if y < 1.33 and abs(z) < 0.95 else '#1a1c1f' if y > 2.95 and abs(z) < 0.9 else PILLAR)
        S.emit(b, V, F, pick_in, k, -0.055, True)
        S.reveal(b, tear, k, 0, -0.055, 'LRT_Plain', '#0c0d0f')
        S.reveal(b, ws, k, 0, -0.055, 'LRT_Plain', '#0c0d0f', closed=False)
        side_tools(b, S, k, wins, doors, REAR, SEAM)
        # 窓柱の内側：握り棒とスピーカー
        ps = [S.at(*S.fz(0.885, y), k, -0.115)[0] for y in (1.70, 1.76, 2.00, 2.24, 2.30)]
        ps[0] = S.at(*S.fz(0.885, 1.69), k, -0.06)[0]; ps[-1] = S.at(*S.fz(0.885, 2.31), k, -0.06)[0]
        b.tube('LRT_Plain', ps, 0.013, 8, '#e3b400')
        p, n = S.at(*S.fz(0.89, 2.56), k, -0.066)
        q = n.to_track_quat('Z', 'Y').to_matrix()
        b.box('LRT_Plain', p, (0.12, 0.17, 0.02), '#3a3e42', bevel=0.008, rot=q)
        for i in range(6): b.box('LRT_Plain', p - n * 0.012 + q @ Vector((0, -0.055 + i * 0.022, 0)), (0.085, 0.008, 0.006), '#15171a', rot=q)

        # 継ぎ目：前頭部の縦割り、裾の点検ふた、胴の割り線
        ln = lambda P, w, c, off=0.0025: S.ribbon(b, 'LRT_Gloss', P, w, c, k, off)
        ln([(SEAM - S.x0, S.yv(y)) for y in [0.24 + (3.44 - 0.24) * i / 16 for i in range(17)]], 0.012, '#07080a')
        ln([S.fx(x, y) for x, y in smooth_curve([(3.05, 1.075), (3.5, 0.985), (4.0, 0.955), (4.45, 0.95)], 4)], 0.010, '#b98a00')
        ln([S.fz(z, 0.955) for z in (0.85, 0.7, 0.5, 0.25, 0.0)], 0.010, '#000000')
        for xa in ((-2.55, -1.05) if k > 0 else (-4.0, -2.5, -0.95)):
            ln([S.fx(x, y) for x, y in ((xa, 0.31), (xa, 0.435), (xa + 0.9, 0.435), (xa + 0.9, 0.31))], 0.009, '#b98a00')
        ln([S.fx(x, 2.80) for x in (REAR + 0.02, -3.0, -1.5, 0.0, 1.0, SEAM - 0.02)], 0.008, '#25282c')
        ln(grille, 0.012, '#33373b')
        P = [(p[0], p[1]) for p in mask]
        ln([p for p in P if p[1] > S.yv(3.0)], 0.012, '#c9ccca', 0.003)        # マスク上端の銀の縁
        # 側面のルーバー・車外スピーカー・標記
        for y in ([0.86, 1.05] if k < 0 else [1.14]):
            louver(b, REAR + 0.27 if k < 0 else 1.64, y, k * 1.327, 0.24 if k < 0 else 0.13, 0.15, k, 5)
        if k < 0:
            for y in (2.05, 2.35): louver(b, REAR + 0.24, y, k * 1.326, 0.16, 0.13, k, 4)
        text_decal(b, S, k, *((-0.98, 0.10) if k > 0 else (-0.98, 0.10)), 0.86, 1.13, UV_LOGO)
        if k < 0: text_decal(b, S, k, -4.25, -3.65, 1.02, 1.20, UV_NUM)
        text_decal(b, S, k, 0.70, 1.00, 2.76, 2.90, UV_ICON)
        if k > 0: text_decal(b, S, k, -3.52, -3.22, 2.76, 2.90, UV_ICON)

        # 前照灯・尾灯：前面窓の下隅に「し」の字に並ぶ LED
        arm = [(0.742, 1.78), (0.744, 1.725), (0.742, 1.67), (0.735, 1.615), (0.722, 1.562), (0.700, 1.514), (0.668, 1.474), (0.628, 1.444), (0.582, 1.424), (0.534, 1.412)]
        for i, (z, y) in enumerate(arm):
            q, v = S.fz(z, y)
            P, n = S.at(q, v, k, 0.004)
            Q = S.at(*S.fz(*arm[min(i + 1, len(arm) - 1)]), k, 0.004)[0] - S.at(*S.fz(*arm[max(i - 1, 0)]), k, 0.004)[0]
            Q.normalize(); W = n.cross(Q); R = Matrix((Q, W, n)).transposed()
            hl.box('LRT_Plain', P, (0.046, 0.052, 0.006), '#101214', rot=R, skip='-z')
            hl.box('LRT_Head', P + n * 0.004, (0.026, 0.040, 0.004), '#ffffff', rot=R, skip='-z')
        for i in range(5):
            z, y = 0.655 - i * 0.042, 1.545 - i * 0.017
            P, n = S.at(*S.fz(z, y), k, 0.004)
            hl.cyl('LRT_Tail', P, P + n * 0.005, 0.014, 0.012, 7, '#ffffff', caps='1')
        P, n = S.at(*S.fz(0.66, 0.80), k, 0.0)                                  # 裾の四角い補助灯
        R = Matrix((Vector((0, 0, -1)), Vector((0, 1, 0)), Vector((1, 0, 0)))).transposed()
        b.box('LRT_Plain', P, (0.12, 0.075, 0.03), '#1e2124', bevel=0.008, rot=n.to_track_quat('Z', 'Y').to_matrix())
        b.box('LRT_Metal', P + n * 0.016, (0.09, 0.05, 0.01), '#a5acb2', rot=n.to_track_quat('Z', 'Y').to_matrix())
        # 肩の小さな黄色い後方確認カメラ
        c = S.at(*S.fx(1.95, 3.20), k, 0)[0]
        b.box('LRT_Paint', c + Vector((-0.05, 0.03, k * 0.06)), (0.22, 0.07, 0.16), '#ffffff', bevel=0.028)
        b.cyl('LRT_Metal', c + Vector((-0.16, 0.03, k * 0.09)), c + Vector((-0.168, 0.03, k * 0.09)), 0.022, seg=8, col='#16212a')

    # 裾のくぼみの縁、底、屋根
    top = [S.pos(q, S.v1) for q, _ in S.top if q > SEAM - S.x0 - 0.5]
    b.loft([[p, (p.x, 3.503, p.z * 0.6), (p.x, 3.512, 0), (p.x, 3.503, -p.z * 0.6), (p.x, p.y, -p.z)] for p in top], lambda i, j: ('LRT_Gloss', BLACK), closed=False, flip=True)
    cap_roof(b, S, top[0].x)
    bq = [S.pos(q, S.v0) for q in [S.q0 + (S.q1 - S.q0) * i / 14 for i in range(15)]]
    for p, q in zip(bq, bq[1:]):
        b.quad('LRT_Plain', [(p.x, p.y, -p.z), (q.x, q.y, -q.z), (q.x, q.y, q.z), (p.x, p.y, p.z)], '#0c0d0f')
    under(b, S, REAR, XS, BG)
    end_wall(b, S, REAR, -1)

    text_front(b, S)
    dest_front(b, S)
    wipers(b, S)

    for k, dd in ((1, [FD, RD]), (-1, [FD])):
        g = []
        edges = [REAR] + [t for d in sorted(dd) for t in d] + [1.62]
        ww = [(-2.66, -1.26), (-1.20, 0.14)] if k > 0 else [(-4.12, -2.74), (-2.68, -1.29), (-1.23, 0.14)]
        for a, c in zip(edges[::2], edges[1::2]):
            g.append(((a, c), [w for w in ww if a < w[0] < c]))
        lining(b, k, g, dd, REAR, 1.62)
    seats = [(-0.55, 0.98, -1), (-0.55, 0.53, -1), (-1.75, 0.98, 1), (-1.75, 0.53, 1), (-0.55, -0.98, -1), (-0.55, -0.53, -1), (-1.75, -0.98, 1), (-1.75, -0.53, 1), (-3.0, -0.98, 1), (-3.0, -0.53, 1), (-3.85, -0.98, 1), (-3.85, -0.53, 1)]
    folk = [(-0.55, 0.98, False, -1), (-1.75, -0.98, False, 1), (-3.0, -0.98, False, 1), (-0.55, -0.53, False, -1), (-3.6, 0.35, True, 1), (0.45, 0.25, True, -1), (-3.85, -0.53, False, 1)]
    interior(b, REAR, 1.62, seats, folk, [(0.1, 0.78), (0.1, -0.78), (1.42, 0.78), (1.42, -0.78), (-2.62, 0.78), (-4.1, 0.78)])
    bogie(b, BG)
    # 屋上
    rails(b, -4.45, 0.35)
    hvac(b, -3.35, 2.0)
    case(b, -0.05, 0.62, 1.30, 0.20); case(b, 0.95, 0.75, 1.05, 0.13, '#1b1d20', ribs=2)
    b.box('LRT_Plain', (1.75, 3.60, 0), (1.05, 0.03, 1.30), '#0f1012', bevel=0.012)       # 運転室上の日よけ板
    for x in (1.35, 2.05):
        for z in (-0.5, 0.5): b.cyl('LRT_Metal', (x, 3.50, z), (x, 3.60, z), 0.018, seg=6, col='#2a2d30', caps='')
    b.cyl('LRT_Plain', (0.45, 3.52, 0.62), (0.45, 3.80, 0.62), 0.055, seg=12, col='#b9bec2')          # アンテナ
    b.cyl('LRT_Plain', (0.45, 3.80, 0.62), (0.45, 3.82, 0.62), 0.07, seg=12, col='#8b9094')
    cables(b, -2.3, 0.3, -0.72); cables(b, -2.3, 0.3, 0.62, 2)
    cab_common(b, S)
    c1, c2 = MB(), MB()
    cab(c1, S); cab_low(c2)
    O = [hl.obj('HeadLamps'), b.obj('EndBody', angle=50), c1.obj('Cab', angle=50), c2.obj('CabLow', angle=50)]
    if 'export' not in args() and 'norender' not in args(): bpy.data.objects.remove(O.pop())
    for k, n, dd in ((-1, 'L', [FD]), (1, 'R', [FD, RD])):
        for i, (a, c) in enumerate(dd):
            for h, l in ((-1, 'A'), (1, 'B')):
                O.append(door(f'Door_{n}{i + 1}_{l}', (a + c) / 2 + h * 0.325, k, h))
    O += [axle('Axle_1', BG - 0.9), axle('Axle_2', BG + 0.9), lever(), panto()]
    return O


def text_front(b, S):
    """正面右下の車番"""
    P = []
    for z, y in ((0.27, 1.05), (0.62, 1.05), (0.62, 1.20), (0.27, 1.20)):
        P.append(S.at(*S.fz(z, y), -1, 0.004)[0])
    b.quad('LRT_Decal', [P[1], P[0], P[3], P[2]][::1], '#ffffff', [(UV_NUM[2], UV_NUM[1]), (UV_NUM[0], UV_NUM[1]), (UV_NUM[0], UV_NUM[3]), (UV_NUM[2], UV_NUM[3])][::1])


def dest_front(b, S):
    """窓ガラスのすぐ内側に見える行先表示"""
    Z = [-0.52 + 1.04 * i / 14 for i in range(15)]
    lo, hi, bl, bh = [], [], [], []
    for z in Z:
        k = 1 if z >= 0 else -1
        lo.append(S.at(*S.fz(abs(z), 2.70), k, 0.010)[0]); hi.append(S.at(*S.fz(abs(z), 2.95), k, 0.010)[0])
    n = len(Z) - 1
    for i in range(n):
        u, w = 1 - i / n, 1 - (i + 1) / n
        b.quad('LRT_Dest', [lo[i], hi[i], hi[i + 1], lo[i + 1]], '#ffffff', [(u, 0), (u, 1), (w, 1), (w, 0)])


def wipers(b, S):
    """中央下を軸に、斜めに寝た2本腕の大型ワイパー"""
    G = lambda z, y, o: S.at(*S.fz(abs(z), y), 1 if z >= 0 else -1, o)[0]
    a = G(0.10, 1.27, 0.03)
    n = S.at(*S.fz(0.1, 1.27), 1)[1]
    b.cyl('LRT_Plain', G(0.10, 1.27, 0.0), G(0.10, 1.27, 0.05), 0.045, 0.035, 12, '#101113')
    b.cyl('LRT_Plain', G(0.02, 1.25, 0.0), G(0.02, 1.25, 0.045), 0.035, 0.03, 12, '#101113')
    for z0, y0, z1, y1, r in ((0.10, 1.27, -0.40, 1.95, 0.016), (0.02, 1.25, -0.46, 1.90, 0.011)):
        b.tube('LRT_Plain', [G(z0 + (z1 - z0) * t, y0 + (y1 - y0) * t, 0.05 + 0.02 * math.sin(math.pi * t)) for t in (0, 0.25, 0.5, 0.75, 1)], [r, r, r * 0.9, r * 0.8, r * 0.7], 6, '#0b0c0d')
    z0, y0, z1, y1 = -0.02, 1.50, -0.62, 2.36
    b.tube('LRT_Plain', [G(z0 + (z1 - z0) * t / 8, y0 + (y1 - y0) * t / 8, 0.022) for t in range(9)], 0.011, 4, '#08090a', flat=(1.0, 2.0))
    b.box('LRT_Plain', G(-0.43, 1.925, 0.05), (0.05, 0.05, 0.09), '#0c0d0e', bevel=0.012)


# ---------------------------------------------------------------- 運転台（実車の写真に合わせる）
CAB_X = 3.02      # 計器盤の下端
UVM = {'speed': (0.0, 0.0, 0.25, 1.0), 'left': (0.25, 0.0, 0.5, 1.0), 'cam': (0.5, 0.0, 0.75, 1.0), 'touch': (0.75, 0.0, 1.0, 1.0)}


def cab_common(b, S):
    """全車に付く仕切りと床"""
    b.box('LRT_Plain', (2.55, 0.62, 0), (1.80, 0.5, 2.20), '#3a3d40', skip='-y')
    b.box('LRT_Plain', (1.64, 0.95, 0), (0.05, 1.16, 2.42), '#3d4247')
    b.box('LRT_Plain', (1.64, 2.90, 0), (0.06, 0.30, 2.30), '#2a2d31')
    for z in (-1.18, -0.38, 0.42, 1.18): b.box('LRT_Plain', (1.64, 2.1, z), (0.055, 1.35, 0.055), '#2a2d31', skip='+y-y')
    b.quad('LRT_Glass', [(1.64, 1.52, -1.15), (1.64, 1.52, 1.15), (1.64, 2.76, 1.15), (1.64, 2.76, -1.15)], '#ffffff', two=True)
    b.box('LRT_Plain', (2.26, 3.07, 0), (1.20, 0.04, 1.90), '#d9dbdb', skip='+y')
    b.box('LRT_Light', (2.25, 3.045, 0), (0.8, 0.012, 0.14), '#ffffff', skip='+y')


def cab_low(b):
    """後ろの車・対向車用のごく軽い運転台"""
    b.box('LRT_Plain', (3.35, 1.18, 0), (0.75, 0.62, 2.0), '#aeb4b9', skip='-y')
    b.box('LRT_Plain', (3.22, 1.60, 0), (0.05, 0.36, 1.9), '#17191c', rot=rotZ(-0.62))
    b.box('LRT_Plain', (1.98, 1.30, 0.0), (0.48, 0.12, 0.50), SEATK); b.box('LRT_Plain', (1.74, 1.64, 0.0), (0.11, 0.62, 0.48), SEATK, rot=rotZ(0.10))
    b.box('LRT_Plain', (1.98, 1.05, 0.0), (0.12, 0.4, 0.12), '#2a2d30')


def cab(b, S):
    WH, WH2, KK, K2, GR = '#d3d7da', '#aeb4b9', '#17191c', '#0d0e10', '#5c6268'
    b.box('LRT_Plain', (2.98, 2.985, 0), (0.30, 0.13, 1.40), '#1c1e21', bevel=0.03)            # 前上の機器箱
    b.box('LRT_Plain', (3.33, 2.85, 0), (0.016, 0.26, 1.24), '#0f1113', bevel=0.006, rot=rotZ(0.80))   # 日よけ（行先表示器の裏）

    # 白い机の下部と棚
    b.box('LRT_Plain', (3.42, 1.10, 0), (0.62, 0.62, 2.0), WH2, bevel=0.02)
    b.box('LRT_Plain', (3.10, 1.16, 0), (0.04, 0.46, 0.92), KK)
    # 計器盤：5面に折れて運転士を囲む。面ごとに (中心z, 中心x, 向き, 幅)
    tilt = 0.62                                                       # 立ち上がり（垂直からの倒れ）
    H = 0.40
    hinge = [(-1.06, 2.60), (-0.70, 2.99), (-0.27, 3.07), (0.27, 3.07), (0.70, 2.99), (1.06, 2.60)]
    F = []
    for i in range(5):
        (za, xa), (zb, xb) = hinge[i], hinge[i + 1]
        A, B = Vector((xa, 1.440, za)), Vector((xb, 1.440, zb))
        u = (B - A).normalized()
        out = Vector((u.z, 0, -u.x)).normalized()                     # 前方（運転士から遠い側）
        if out.x < 0: out = -out
        up = (Vector((0, 1, 0)) * math.cos(tilt) + out * math.sin(tilt)).normalized()
        nr = u.cross(up).normalized()
        if nr.x > 0: nr = -nr
        F.append((A, B, u, up, nr))
        C, D = B + up * H, A + up * H
        b.quad('LRT_Plain', [A, B, C, D] if (B - A).cross(D - A).dot(nr) > 0 else [D, C, B, A], KK)
    tops = []
    for i, (z, x) in enumerate(hinge):                                # 折れ目で面どうしをつなぐ
        L = [F[j][3] for j in (i - 1, i) if 0 <= j < 5]
        m = sum(L, Vector()) / len(L)
        tops.append(Vector((x, 1.440, z)) + m * H)
    for i in range(5):
        A, B, u, up, nr = F[i]
        for p, q, t in ((B, B + up * H, tops[i + 1]), (A + up * H, A, tops[i])):
            if (q - p).cross(t - p).length > 1e-6: b.quad('LRT_Plain', [p, q, t], KK, two=True)
    # 盤の上のひさしと、窓下まで続く黒い棚
    rim = [t + Vector((0.0, 0.0, 0)) for t in tops]
    lip = [t + Vector((-0.045, 0.018, 0)) for t in tops]
    for i in range(5):
        b.quad('LRT_Plain', [lip[i], lip[i + 1], rim[i + 1] + Vector((0.06, 0.022, 0)), rim[i] + Vector((0.06, 0.022, 0))], K2, two=True)
        b.quad('LRT_Plain', [lip[i] + Vector((0, -0.022, 0)), lip[i + 1] + Vector((0, -0.022, 0)), lip[i + 1], lip[i]], '#1f2225', two=True)
    far = [S.at(*S.fz(clamp(abs(t.z) * 0.86, 0, 0.93), 1.30), 1 if t.z > 0 else -1, -0.07)[0] if 0 < i < 5 else Vector((3.3, 1.30, 1.12 if t.z > 0 else -1.12)) for i, t in enumerate(tops)]
    for i in range(5):
        a, c = rim[i] + Vector((0.06, 0.022, 0)), rim[i + 1] + Vector((0.06, 0.022, 0))
        m0, m1 = (a + far[i]) / 2 + Vector((0, 0.02, 0)), (c + far[i + 1]) / 2 + Vector((0, 0.02, 0))
        b.quad('LRT_Plain', [a, c, m1, m0], '#131517', two=True); b.quad('LRT_Plain', [m0, m1, far[i + 1], far[i]], '#131517', two=True)

    def on(i, s, t, off=0.0):
        """面 i の上の点。s=横 0..1, t=縦 0..1"""
        A, B, u, up, nr = F[i]
        return A.lerp(B, s) + up * (H * t) + nr * off

    def frame(i, s, t):
        A, B, u, up, nr = F[i]
        return Matrix((u, up, nr)).transposed()

    def screen(i, s0, s1, t0, t1, uv=None, bez='#08090a', rim_=0.012, mat='LRT_Meter'):
        A, B, u, up, nr = F[i]
        w, h = (B - A).length * (s1 - s0), H * (t1 - t0)
        c = on(i, (s0 + s1) / 2, (t0 + t1) / 2)
        b.box('LRT_Plain', c + nr * 0.004, (w + rim_ * 2, h + rim_ * 2, 0.020), bez, bevel=0.005, rot=frame(i, 0, 0), skip='-z')
        P = [on(i, s0, t0, 0.0155), on(i, s1, t0, 0.0155), on(i, s1, t1, 0.0155), on(i, s0, t1, 0.0155)]
        U = [(uv[0], uv[1]), (uv[2], uv[1]), (uv[2], uv[3]), (uv[0], uv[3])]
        if (P[1] - P[0]).cross(P[3] - P[0]).dot(nr) < 0: P, U = P[::-1], U[::-1]
        b.quad(mat, P, '#ffffff', U)

    def sub(name, u0, v0, u1, v1):
        a, c, d, e = UVM[name]
        return (a + (d - a) * u0, c + (e - c) * v0, a + (d - a) * u1, c + (e - c) * v1)

    def lamp(i, s, t, hue, r=0.020):
        """ひさし付きの表示灯"""
        A, B, u, up, nr = F[i]
        c = on(i, s, t)
        b.cyl('LRT_Plain', c, c + nr * 0.012, r * 1.35, r * 1.25, 12, '#0a0b0c')
        b.ball('LRT_Plain', c + nr * 0.010, (r * 0.92, r * 0.92, r * 0.42), hue[0], 12, 6, rot=frame(i, 0, 0))
        L = c - up * (r * 1.35 + 0.013) + nr * 0.002                                     # 名札
        b.box('LRT_Plain', L, (0.050, 0.014, 0.003), '#c9ced1', rot=frame(i, 0, 0), skip='-z')
        for e, wd in ((-0.011, 0.016), (0.009, 0.020)): b.box('LRT_Plain', L + u * e + nr * 0.002, (wd, 0.006, 0.001), '#23272b', rot=frame(i, 0, 0), skip='-z')
        P = [c + (u * math.cos(a) + up * math.sin(a)) * r * 1.35 + nr * z for a in (math.pi * j / 6 for j in range(7)) for z in (0.0,)]
        Q = [c + (u * math.cos(a) + up * math.sin(a)) * r * 1.35 + nr * (0.012 + 0.030 * math.sin(a)) for a in (math.pi * j / 6 for j in range(7))]
        for j in range(6): b.quad('LRT_Plain', [P[j], P[j + 1], Q[j + 1], Q[j]], '#0c0d0e', two=True)

    # 左の面：車内カメラ2段
    screen(0, 0.18, 0.86, 0.54, 0.92, sub('left', 0, 0.5, 1, 1)); screen(0, 0.18, 0.86, 0.08, 0.46, (0.5, 0, 1, 0.5), mat='LRT_Cam')
    # 中左：前方カメラと側面カメラ
    screen(1, 0.22, 0.88, 0.60, 0.94, (0, 0.5, 0.5, 1), mat='LRT_Cam'); screen(1, 0.10, 0.62, 0.06, 0.52, sub('cam', 0, 0, 0.5, 0.5))
    # 中央：丸い速度計と表示灯
    A, B, u, up, nr = F[2]
    c = on(2, 0.5, 0.40)
    b.cyl('LRT_Metal', c, c + nr * 0.022, 0.128, 0.124, 36, '#23262a', caps='')
    b.cyl('LRT_Metal', c + nr * 0.022, c + nr * 0.012, 0.124, 0.110, 36, '#4a4f54', caps='')
    n = 36
    ring = [c + nr * 0.012 + (u * math.cos(2 * math.pi * j / n) + up * math.sin(2 * math.pi * j / n)) * 0.111 for j in range(n)]
    a_, c0, d_, e_ = UVM['speed']
    uvs = [((a_ + d_) / 2 + (d_ - a_) / 2 * 0.98 * math.cos(2 * math.pi * j / n), 0.5 + 0.49 * math.sin(2 * math.pi * j / n)) for j in range(n)]
    flipn = (ring[1] - ring[0]).cross(ring[2] - ring[0]).dot(nr) < 0
    idx = [b.add(p) for p in (ring[::-1] if flipn else ring)]
    b.face(idx, 'LRT_Meter', '#ffffff', False, uvs[::-1] if flipn else uvs)
    for s, t, hue in ((0.50, 0.92, ('#d9e2e6', 1)), (0.24, 0.84, ('#e8a21a', 1)), (0.76, 0.84, ('#3c6ea8', 0)), (0.10, 0.62, ('#3f7a55', 0)), (0.10, 0.36, ('#c8201a', 1)), (0.10, 0.12, ('#e8a21a', 1)), (0.90, 0.62, ('#8b6a2a', 0)), (0.90, 0.36, ('#c8201a', 0)), (0.90, 0.12, ('#c8201a', 1))):
        lamp(2, s, t, hue)
    b.box('LRT_Plain', on(2, 0.5, 0.80, 0.004), (0.104, 0.040, 0.012), '#0b0d0e', bevel=0.006, rot=frame(2, 0, 0)); b.box('LRT_Plain', on(2, 0.5, 0.80, 0.011), (0.088, 0.026, 0.003), '#1f7d49', rot=frame(2, 0, 0), skip='-z')
    for e in (-0.028, -0.008, 0.012, 0.030): b.box('LRT_Plain', on(2, 0.5, 0.80, 0.0135) + F[2][2] * e, (0.013, 0.013, 0.001), '#d9f5e3', rot=frame(2, 0, 0), skip='-z')
    # 中右：カメラ
    screen(3, 0.12, 0.78, 0.60, 0.94, (0.5, 0.5, 1, 1), mat='LRT_Cam'); screen(3, 0.38, 0.90, 0.06, 0.52, (0, 0, 0.5, 0.5), mat='LRT_Cam')
    # 右の面：銀枠のタッチパネルと非常停止
    screen(4, 0.10, 0.84, 0.10, 0.72, UVM['touch'], '#b7bcc0', 0.026)
    p = on(4, 0.62, 0.88)
    b.cyl('LRT_Plain', p, p + F[4][4] * 0.012, 0.030, seg=14, col='#e8b820'); b.cyl('LRT_Plain', p + F[4][4] * 0.012, p + F[4][4] * 0.040, 0.021, 0.026, 14, '#d4201a')
    for i in (0, 1, 3, 4):                                             # ねじ
        for s in (0.04, 0.96):
            for t in (0.06, 0.94): b.cyl('LRT_Metal', on(i, s, t), on(i, s, t, 0.004), 0.006, seg=5, col='#6d7377', caps='1')

    # 手前の白い棚（スイッチが並ぶ）
    shelf = [(2.62, 1.360), (2.60, 1.385), (2.62, 1.405), (3.10, 1.440)]
    b.loft([[(x, y, z) for x, y in shelf] for z in (-0.70, 0.0, 0.70)], lambda i, j: ('LRT_Plain', WH), closed=False, flip=True)
    b.quad('LRT_Plain', [(2.62, 1.360, 0.70), (2.62, 1.360, -0.70), (3.10, 1.33, -0.70), (3.10, 1.33, 0.70)], WH2, two=True)
    for z in (-0.70, 0.70): b.quad('LRT_Plain', [(x, y, z) for x, y in shelf] + [(3.10, 1.33, z)], WH2, two=True)
    on_sh = lambda x: 1.405 + (x - 2.62) * 0.073
    for z, hue, r in ((-0.44, '#0f1113', 0.020), (-0.35, '#0f1113', 0.020), (0.02, '#c8201a', 0.017), (0.14, '#c9ced2', 0.020), (0.25, '#0f1113', 0.022), (0.34, '#2a63b8', 0.015)):
        x = 2.82
        y = on_sh(x)
        b.cyl('LRT_Metal', (x, y - 0.002, z), (x, y + 0.006, z), r * 1.6, seg=12, col='#8d9398')
        b.cyl('LRT_Plain', (x, y + 0.006, z), (x, y + 0.032, z), r, r * 0.85, 10, hue)
        if hue == '#0f1113': b.box('LRT_Plain', (x, y + 0.038, z), (0.045, 0.018, 0.012), '#1b1d20', bevel=0.004, rot=rotY(0.7 + z))
    b.cyl('LRT_Plain', (2.84, on_sh(2.84), -0.15), (2.84, on_sh(2.84) + 0.018, -0.15), 0.036, seg=16, col='#e8b820')
    b.cyl('LRT_Plain', (2.84, on_sh(2.84) + 0.018, -0.15), (2.84, on_sh(2.84) + 0.052, -0.15), 0.024, 0.034, 16, '#d4201a')
    for z in (-0.58, 0.50):                                            # 傾いた小箱
        b.box('LRT_Plain', (2.92, 1.455, z), (0.13, 0.055, 0.16), WH, bevel=0.008, rot=rotZ(0.45))
        b.box('LRT_Plain', (2.905, 1.485, z), (0.06, 0.008, 0.11), '#1a1c1f', rot=rotZ(0.45))
    # 左のひじ掛け台：マスコン
    b.box('LRT_Plain', (2.42, 1.10, -0.92), (0.66, 0.62, 0.36), KK, bevel=0.015)
    b.box('LRT_Plain', (2.42, 1.425, -0.92), (0.70, 0.04, 0.40), WH, bevel=0.012)
    b.box('LRT_Plain', (2.42, 1.448, -0.92), (0.42, 0.010, 0.16), '#1b1d20', bevel=0.004)
    b.box('LRT_Metal', (2.42, 1.455, -0.92), (0.34, 0.006, 0.030), '#090a0b')
    b.box('LRT_Plain', (2.62, 1.455, -0.78), (0.07, 0.03, 0.05), '#1b1d20', bevel=0.006)              # 逆転器
    b.tube('LRT_Plain', [(2.62, 1.47, -0.78), (2.68, 1.50, -0.76)], [0.010, 0.013], 6, '#0c0d0e')
    # 右の白い机・受話器・黄色いボタン
    b.box('LRT_Plain', (2.40, 1.08, 0.92), (0.72, 0.66, 0.40), KK, bevel=0.015)
    b.box('LRT_Plain', (2.40, 1.425, 0.90), (0.76, 0.04, 0.46), WH, bevel=0.012)
    b.box('LRT_Plain', (2.30, 1.462, 0.84), (0.20, 0.035, 0.055), '#15171a', bevel=0.014, rot=rotY(0.3))
    for i in range(4): b.box('LRT_Plain', (2.62 , 1.452, 0.76 + i * 0.055), (0.036, 0.018, 0.040), '#e8b820', bevel=0.004)
    b.tube('LRT_Metal', [(2.66, 1.36, 0.47), (2.50, 1.37, 0.47), (2.50, 1.30, 0.47)], 0.014, 8, '#b4bac0')   # 手すり
    # 運転席
    b.box('LRT_Plain', (1.98, 1.30, 0.0), (0.48, 0.12, 0.50), SEATK, bevel=0.04)
    b.box('LRT_Plain', (1.74, 1.64, 0.0), (0.11, 0.62, 0.48), SEATK, bevel=0.05, rot=rotZ(0.10))
    b.cyl('LRT_Metal', (1.98, 0.87, 0.0), (1.98, 1.26, 0.0), 0.06, seg=10, col='#6c7277')
    # 丸ミラー（左右）
    for k in (1, -1):
        c = Vector((3.05, 2.42, k * 0.98))
        b.tube('LRT_Plain', [(3.2, 2.86, k * 0.98), (3.12, 2.74, k * 0.99), c + Vector((0.02, 0.10, 0))], 0.009, 6, '#101113')
        d = Vector((-0.9, -0.12, -k * 0.42)).normalized()
        b.cyl('LRT_Plain', c - d * 0.02, c, 0.085, 0.098, 20, '#0c0d0e')
        b.ball('LRT_Mirror', c - d * 0.012, (0.090, 0.090, 0.026), '#d5dde2', 18, 8, rot=d.to_track_quat('Z', 'Y').to_matrix())


def lever():
    """ワンハンドルマスコン。原点＝回転軸（左のひじ掛け台）"""
    b = MB()
    b.cyl('LRT_Metal', (0, 0.0, 0), (0, 0.125, 0), 0.009, 0.008, 10, '#c5cace')
    b.cyl('LRT_Plain', (0, 0.0, 0), (0, 0.030, 0), 0.020, 0.012, 12, '#15171a')
    b.ball('LRT_Gloss', (0, 0.150, 0), 0.034, '#08090a', 18, 11)
    return b.obj('MasconLever', (2.42, 1.452, -0.92), local=True)


def panto():
    """シングルアームパンタグラフ：すり板の上面が架線(5.03m)に触れる。台車の真上に置く"""
    p = MB()
    G, H, X = '#2d3135', '#4d5359', BG
    for z in (-0.42, 0.42):
        p.box('LRT_Metal', (X, 3.70, z), (1.30, 0.045, 0.055), G, bevel=0.01)
        for x in (-0.5, 0.5):
            p.lathe('LRT_Gloss', [(0.03, 0), (0.055, 0.02), (0.033, 0.04), (0.055, 0.06), (0.033, 0.08), (0.055, 0.10), (0.03, 0.125)], 10, '#7d8488', Matrix.Translation((X + x, 3.55, z)))
    for x in (-0.55, 0.55): p.box('LRT_Metal', (X + x, 3.70, 0), (0.055, 0.045, 0.86), G, bevel=0.01)
    P = lambda x, y, z=0: Vector((X + x, y, z))
    knee, head = P(0.86, 4.30), P(-0.02, 4.90)
    p.cyl('LRT_Metal', P(-0.42, 3.77, -0.26), P(-0.42, 3.77, 0.26), 0.05, seg=10, col=H)
    p.tube('LRT_Metal', [P(-0.42, 3.77), P(0.2, 4.03), knee], [0.052, 0.046, 0.036], 8, H)
    p.tube('LRT_Metal', [P(-0.10, 3.73, 0.09), knee + Vector((0.09, -0.09, 0.05))], 0.014, 6, G)
    p.cyl('LRT_Metal', knee + Vector((0, 0, -0.15)), knee + Vector((0, 0, 0.15)), 0.045, seg=10, col=G)
    for k in (1, -1):                                                 # 上枠はハの字の2本
        p.tube('LRT_Metal', [knee + Vector((0, 0, k * 0.12)), head + Vector((0, -0.03, k * 0.34))], [0.024, 0.018], 7, H)
    p.tube('LRT_Metal', [knee + Vector((0.05, 0.05, 0)), head + Vector((0.02, -0.06, 0))], 0.009, 5, G)
    p.cyl('LRT_Metal', head + Vector((0, -0.03, -0.44)), head + Vector((0, -0.03, 0.44)), 0.016, seg=7, col=G)
    for z in (-0.42, 0.42): p.tube('LRT_Metal', [head + Vector((-0.17, 0.06, z)), head + Vector((0, -0.03, z)), head + Vector((0.17, 0.06, z))], 0.012, 6, G)
    for dx in (-0.17, 0.17):
        L = [(-0.84, -0.20), (-0.79, -0.09), (-0.70, -0.02), (-0.58, 0.0), (0.58, 0.0), (0.70, -0.02), (0.79, -0.09), (0.84, -0.20)]
        p.tube('LRT_Metal', [(head.x + dx, 4.985 + y, z) for z, y in L], 0.017, 6, '#8d9499')
        p.box('LRT_Plain', (head.x + dx, 5.008, 0), (0.042, 0.028, 1.10), '#17181a')
    p.tube('LRT_Plain', [P(-0.30, 3.76, 0.30), P(0.05, 3.80, 0.33), P(0.30, 3.76, 0.30)], 0.05, 8, '#1b1d20')     # 上げばね
    p.box('LRT_Metal', P(-0.30, 3.76, -0.30), (0.30, 0.09, 0.11), '#6d7479', bevel=0.02)
    return p.obj('Pantograph')


# ---------------------------------------------------------------- 中間車
def build_mid():
    b = MB()
    X0, X1 = -4.55, 4.55
    S = Skin(SEC, X0, X1)
    D = (3.10, 4.40)
    W0 = [(-3.86, -2.16), (-2.10, -0.40), (-0.34, 1.32), (1.38, 3.04)]
    step = lambda q, v: 0.55 if v < 2.75 else 0.32
    for k in (1, -1):
        f = -1 if k > 0 else 1                                      # 右側はドア位置が前後逆（点対称）
        fl = lambda s: tuple(sorted((s[0] * f, s[1] * f)))
        d, spans = fl(D), [fl(w) for w in W0]
        wins = [round_rect(a, c, WY[0], WY[1], 0.05) for a, c in spans]
        fy = lambda P: [S.fx(x, y) for x, y in P]
        dr = fy([(d[0], DY[0]), (d[1], DY[0]), (d[1], DY[1]), (d[0], DY[1])])
        wq, rq = [fy(w) for w in wins], [fy(offset_poly(w, 0.018)) for w in wins]
        V, F = S.mesh([[S.fx(X0 + 9.1 * i / 14, 0.545) for i in range(15)]], [dr] + wq + rq, step)
        def pick(x, y, z, q, v):
            if inside(dr, q, v) or abs(x) < 1.2 and y < 0.30: return None
            if any(inside(w, q, v) for w in wq): return ('LRT_Glass', '#ffffff')
            if any(inside(w, q, v) for w in rq): return ('LRT_Plain', '#4a4e52')
            return ('LRT_Paint', '#ffffff') if y < 0.545 else ('LRT_Gloss', BLACK)
        S.emit(b, V, F, pick, k)
        side_tools(b, S, k, wins, [d], X0, X1)
        ln = lambda P, w, c: S.ribbon(b, 'LRT_Gloss', P, w, c, k, 0.0025)
        for xa in (-2.6, -0.45, 1.7): ln([S.fx(x, y) for x, y in ((xa, 0.31), (xa, 0.435), (xa + 0.9, 0.435), (xa + 0.9, 0.31))], 0.009, '#b98a00')
        ln([S.fx(x, 2.80) for x in (X0 + 0.02, -3, -1.5, 0, 1.5, 3, X1 - 0.02)], 0.008, '#25282c')
        for y in (0.86, 1.05): louver(b, -f * 4.25, y, k * 1.327, 0.26, 0.15, k, 5)
        for y in (2.05, 2.35): louver(b, -f * 4.25, y, k * 1.326, 0.18, 0.13, k, 4)
        n = -f * 3.75
        text_decal(b, S, k, n - 0.30, n + 0.30, 1.02, 1.20, UV_NUM)
        text_decal(b, S, k, (d[0] + d[1]) / 2 - 0.15, (d[0] + d[1]) / 2 + 0.15, 2.76, 2.90, UV_ICON)
        segs = [((X0, d[0]), spans if f > 0 else []), ((d[1], X1), spans if f < 0 else [])]
        lining(b, k, [((a, c), sorted(w)) for (a, c), w in segs], [d], X0, X1)
    cap_roof(b, S, X1); under(b, S, X0, X1, 0); end_wall(b, S, X0, -1); end_wall(b, S, X1, 1)
    seats, folk = [], []
    for x, d in ((-0.55, 1), (0.55, -1)):
        for z in (0.98, 0.53, -0.98, -0.53): seats.append((x, z, d))
    for x in (1.55, 2.45): seats += [(x, 0.98, 1), (x, 0.53, 1)]
    for x in (-1.55, -2.45): seats += [(x, -0.98, -1), (x, -0.53, -1)]
    folk = [(-0.55, 0.98, False, 1), (0.55, -0.98, False, -1), (1.55, 0.98, False, 1), (-1.55, -0.53, False, -1), (2.45, 0.53, False, 1), (3.4, -0.2, True, 1), (-2.45, -0.98, False, -1), (-3.3, 0.3, True, -1), (0.55, 0.53, False, -1)]
    interior(b, X0, X1, seats, folk, [(3.0, -0.78), (4.45, -0.78), (-3.0, 0.78), (-4.45, 0.78), (-1.1, 0.3), (1.1, -0.3)])
    bogie(b, 0)
    rails(b, -4.45, 4.45)
    hvac(b, -2.95, 2.0); hvac(b, 2.95, 2.0)
    case(b, -1.15, 1.05, 1.30, 0.22); case(b, 0.05, 0.85, 1.05, 0.17, '#303439'); case(b, 1.2, 1.0, 1.30, 0.22)
    cables(b, -4.4, -1.8, -0.74); cables(b, 1.8, 4.4, -0.74); cables(b, -1.6, 1.6, 0.68, 2)
    O = [b.obj('MidBody', angle=50)]
    for k, s in ((-1, 'L'), (1, 'R')):
        for h, l in ((-1, 'A'), (1, 'B')):
            O.append(door(f'Door_{s}1_{l}', -k * 3.75 + h * 0.325, k, h))
    return O + [axle('Axle_1', -0.9), axle('Axle_2', 0.9)]


def build_bellows():
    """幅0.54mで作り、ゲーム側で両車体の妻面に合わせて頂点を曲げる。明るい灰色の細かいひだ"""
    b = MB()
    n, half_l = 22, 0.27
    def ring(x, d):
        P = []
        for y, z in smooth_curve([(0.30, 1.05), (0.42, 1.27), (0.9, 1.315), (2.3, 1.312), (2.75, 1.29), (3.05, 1.235), (3.25, 1.13), (3.38, 0.97), (3.46, 0.74), (3.48, 0.3)], 2):
            P.append((x, y - (0.03 if y > 3.2 else 0) - d * (1 if y > 3.2 else 0), z - 0.012 - d))
        return P + [(x, y, -z) for x, y, z in P[::-1]]
    R = [ring(-half_l + 2 * half_l * i / n, 0.0 if i % 2 else 0.055) for i in range(n + 1)]
    b.loft(R, lambda i, j: ('LRT_Plain', '#8d9295' if i % 2 else '#63686b'), closed=True, smooth=False, flip=True)
    return [b.obj('Bellows')]


def main():
    A = args() or ['end']
    render = 'norender' not in A
    reset()
    if A[0] == 'end':
        O = build_end(); bake_ao(O, 0.60, 0.50, ground=0.0); export('car_end.glb', O)
        if render:
            stage()
            shot('car_end_front', (11.6, 2.0, -5.2), (1.9, 1.75, 0), 45)
            shot('car_end_nose', (8.6, 1.7, 1.9), (4.0, 1.75, 0.0), 45)
            shot('car_end_side', (0.3, 1.8, 12.0), (0.3, 1.75, 0), 38)
            shot('car_end_left', (0.3, 1.8, -12.0), (0.3, 1.75, 0), 38)
            shot('car_end_roof', (6.5, 6.5, 5.0), (-0.5, 3.2, 0), 45)
            shot('car_end_cab', (1.98, 2.10, 0.0), (22.0, 0.6, 0.0), 19)
    elif A[0] == 'mid':
        O = build_mid(); bake_ao(O, 0.60, 0.50, ground=0.0); export('car_mid.glb', O)
        if render:
            stage()
            shot('car_mid_iso', (6.5, 6.0, 7.5), (0, 2.6, 0), 42)
            shot('car_mid_side', (0, 1.8, 12.5), (0, 1.8, 0), 38)
            shot('car_mid_bogie', (1.2, 0.7, 3.6), (0, 0.5, 1.0), 45)
    else:
        O = build_bellows(); bake_ao(O, 0.85, 0.12); export('bellows.glb', O)
        if render:
            stage(); shot('bellows', (2.6, 2.2, 4.6), (0, 1.8, 0), 40)


main()
