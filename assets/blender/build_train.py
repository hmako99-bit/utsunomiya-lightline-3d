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


def interior(b, x0, x1, seats, poles):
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


def side_tools(b, S, k, wins, doors, x0, x1):
    """窓の縁・見切り・ドア枠（右左それぞれ）"""
    for w in wins:
        P = [S.fx(x, y) for x, y in w]
        S.reveal(b, P, k, 0, -0.05, 'LRT_Plain', '#111316')
        S.ribbon(b, 'LRT_Plain', [S.fx(x, y) for x, y in offset_poly(w, 0.006)] + [S.fx(*offset_poly(w, 0.006)[0])], 0.016, '#0b0c0d', k, 0.0045)   # 窓ゴム
    for a, c in doors:
        P = [S.fx(x, y) for x, y in ((a, DY[0]), (a, DY[1]), (c, DY[1]), (c, DY[0]))]
        S.reveal(b, P, k, 0, -0.10, 'LRT_Plain', '#101215', closed=False)
        e = 0.014
        S.ribbon(b, 'LRT_Plain', [S.fx(x, y) for x, y in ((a - e, DY[0]), (a - e, DY[1] + e), (c + e, DY[1] + e), (c + e, DY[0]))], 0.026, '#08090a', k, 0.004)     # 戸袋まわりの気密ゴム
        S.ribbon(b, 'LRT_Gloss', [S.fx(x, y) for x, y in ((a - 0.036, DY[0]), (a - 0.036, DY[1] + 0.036), (c + 0.036, DY[1] + 0.036), (c + 0.036, DY[0]))], 0.005, '#3a3f44', k, 0.003)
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
    for x in (-w, w): b.box('LRT_Plain', (x, (y0 + y1) / 2, 0), (0.018, y1 - y0, 0.044), '#070809', bevel=0.004)     # 戸先・戸尻のゴム
    g_ = [(-w + 0.045, y0 + 0.16), (w - 0.045, y0 + 0.16), (w - 0.045, y1 - 0.09), (-w + 0.045, y1 - 0.09)]
    for (xa, ya), (xb, yb) in zip(g_, g_[1:] + g_[:1]): b.box('LRT_Plain', ((xa + xb) / 2, (ya + yb) / 2, k * 0.0185), (abs(xb - xa) + 0.012, abs(yb - ya) + 0.012, 0.005), '#0a0b0c', skip='-z' if k > 0 else '+z')   # ガラスの縁ゴム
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
        for w in (-0.9, 0.9):                                        # 軸箱の締結ボルト・防振ゴム・砂まき管
            for a in range(4): b.cyl('LRT_Metal', (x + w + math.cos(a * 1.571 + 0.785) * 0.052, 0.30 + math.sin(a * 1.571 + 0.785) * 0.052, k * 0.962), (x + w + math.cos(a * 1.571 + 0.785) * 0.052, 0.30 + math.sin(a * 1.571 + 0.785) * 0.052, k * 0.974), 0.009, seg=5, col='#a4a9ad', caps='1')
            b.box('LRT_Plain', (x + w * 0.80, 0.415, k * 0.86), (0.13, 0.05, 0.14), '#0d0e0f', bevel=0.012)
            b.tube('LRT_Metal', [(x + w * 1.05, 0.44, k * 0.74), (x + w * 1.24, 0.30, k * 0.76), (x + w * 1.30, 0.10, k * 0.72)], 0.015, 6, '#5d5a55')
        for w in (-0.20, 0.20):                                       # コイルばね
            b.tube('LRT_Metal', [(x + w + math.cos(t * 0.9) * 0.052, 0.34 + t * 0.0058, k * 0.955 + math.sin(t * 0.9) * 0.030) for t in range(25)], 0.0085, 4, '#8a5a24', caps='', smooth=True)
        b.cyl('LRT_Metal', (x - 0.62, 0.33, k * 0.965), (x - 0.30, 0.43, k * 0.965), 0.024, seg=8, col='#a9aeb2'); b.cyl('LRT_Metal', (x - 0.62, 0.33, k * 0.965), (x - 0.47, 0.377, k * 0.965), 0.033, seg=8, col='#2d3135')
        b.tube('LRT_Plain', [(x - 0.95, 0.44, k * 0.80), (x - 0.4, 0.48, k * 0.82), (x + 0.3, 0.45, k * 0.80), (x + 0.95, 0.46, k * 0.80)], 0.012, 5, '#0c0d0e', caps='')
        b.box('LRT_Metal', (x + 0.58, 0.34, k * 0.955), (0.10, 0.13, 0.05), '#4e5357', bevel=0.012)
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
    """枠つきの羽板。羽は外へ下げて傾ける"""
    for i in range(n):
        b.box('LRT_Plain', (x, y + h * (i + 0.5) / n, z), (L, h / n * 0.62, 0.007), col, rot=rotX(-0.55 * k))
    f = '#1b1e21'
    for e in (-1, 1): b.box('LRT_Plain', (x + e * (L / 2 + 0.006), y + h / 2, z), (0.012, h + 0.024, 0.018), f, skip='-z' if k > 0 else '+z')
    for e in (0, 1): b.box('LRT_Plain', (x, y + h * e + (0.006 if e else -0.006), z), (L, 0.012, 0.018), f, skip='-z' if k > 0 else '+z')


def bolts(b, P, d, r=0.009, col='#8f9498'):
    """六角ボルトの頭。d=向き"""
    d = Vector(d)
    for p in P: b.cyl('LRT_Metal', p, Vector(p) + d * 0.007, r, seg=6, col=col, caps='1', smooth=False)


def insulator(b, x, y, z, h=0.13, r=0.046, col='#7a4a33', n=4):
    """ひだ付きの磁器がいし：上下は亜鉛めっきの金具"""
    p = [(r * 0.55, 0.0), (r * 0.55, 0.012)]
    for i in range(n):
        a = 0.012 + (h - 0.030) * i / n; c = (h - 0.030) / n
        p += [(r * 0.62, a + c * 0.10), (r, a + c * 0.34), (r * 0.94, a + c * 0.50), (r * 0.58, a + c * 0.90)]
    b.lathe('LRT_Gloss', p + [(r * 0.55, h - 0.018)], 14, col, Matrix.Translation((x, y, z)))
    b.cyl('LRT_Metal', (x, y - 0.004, z), (x, y + 0.012, z), r * 0.86, seg=10, col='#8d9296'); b.cyl('LRT_Metal', (x, y + h - 0.018, z), (x, y + h, z), r * 0.70, seg=10, col='#8d9296')


def conduit(b, P, r=0.017, col='#565b5f'):
    """電線管：両端の継手と、一定間隔の押さえ金具"""
    b.tube('LRT_Metal', P, r, 8, col, caps='')
    for p, q in ((P[0], P[1]), (P[-1], P[-2])):
        d = (Vector(q) - Vector(p)).normalized(); b.cyl('LRT_Metal', p, Vector(p) + d * 0.045, r * 1.45, seg=8, col='#7d8286')
    for p, q in zip(P, P[1:]):
        n = int((Vector(q) - Vector(p)).length / 0.6)
        for i in range(n):
            c = Vector(p).lerp(Vector(q), (i + 0.5) / n); b.box('LRT_Metal', (c.x, c.y - r * 0.2, c.z), (0.026, r * 2.2, r * 4.4), '#777c80')


def hvac(b, x, L, w=1.52, h=0.24):
    """屋根上の冷房装置：角の丸い筐体、側面の羽板、保護網つきの送風機2基"""
    y = 3.50; W, W2, D = '#8b8f91', '#9a9e9f', '#0e0f10'
    b.box('LRT_Plain', (x, y + h / 2, 0), (L, h, w), W, bevel=0.05, skip='-y')
    for i in (-1, 1): b.box('LRT_Plain', (x + i * L * 0.235, y + h + 0.004, 0), (L * 0.455, 0.012, w * 0.90), W2, bevel=0.004, skip='-y')     # 上面は2枚の点検ふた
    b.box('LRT_Plain', (x, y + h + 0.001, 0), (0.014, 0.004, w * 0.90), D, skip='-y')
    bolts(b, [(x + i * L * 0.235 + e * L * 0.215, y + h + 0.010, t * w * 0.42) for i in (-1, 1) for e in (-1, 1) for t in (-1, 0, 1)], (0, 1, 0), 0.011)
    for i in range(2):
        cx = x + (i - 0.5) * L * 0.46; t0 = y + h
        b.lathe('LRT_Plain', [(0.395, 0.008), (0.385, 0.030), (0.360, 0.052), (0.345, 0.050), (0.335, 0.020)], 28, '#5b6063', Matrix.Translation((cx, t0, 0)))
        b.cyl('LRT_Plain', (cx, t0 + 0.012, 0), (cx, t0 + 0.0125, 0), 0.340, seg=28, col=D, caps='1')
        for a in range(7):                                            # 羽根
            t = a * 2 * math.pi / 7; b.box('LRT_Plain', (cx + math.cos(t) * 0.19, t0 + 0.026, -math.sin(t) * 0.19), (0.25, 0.004, 0.105), '#33373a', rot=rotY(t) @ rotX(0.42))
        b.cyl('LRT_Metal', (cx, t0 + 0.014, 0), (cx, t0 + 0.046, 0), 0.060, 0.050, 14, '#70757a')
        for r in (0.105, 0.165, 0.225, 0.285, 0.340):                 # 保護網
            b.tube('LRT_Metal', [(cx + math.cos(q) * r, t0 + 0.057, math.sin(q) * r) for q in (j * math.pi / 10 for j in range(21))], 0.0048, 4, '#9da2a5', caps='', smooth=False)
        for a in range(8):
            t = a * math.pi / 4 + 0.2; b.cyl('LRT_Metal', (cx + math.cos(t) * 0.05, t0 + 0.053, math.sin(t) * 0.05), (cx + math.cos(t) * 0.352, t0 + 0.053, math.sin(t) * 0.352), 0.0048, seg=4, col='#9da2a5', caps='')
    for k in (1, -1):
        z = k * (w / 2 + 0.003)
        for i in (-1, 1):
            b.box('LRT_Plain', (x + i * L * 0.225, y + h * 0.48, z), (L * 0.40, h * 0.58, 0.004), '#16181a', skip='-z' if k > 0 else '+z')
            louver(b, x + i * L * 0.225, y + h * 0.21, k * (w / 2 + 0.010), L * 0.40, h * 0.54, k, 6, '#6d7275')
        bolts(b, [(x + e * L * 0.465, y + h * t, z) for e in (-1, 1) for t in (0.3, 0.7)], (0, 0, k), 0.010)
        for e in (-1, 1): b.tube('LRT_Metal', [(x + e * L * 0.44, y + h - 0.015, k * w * 0.485), (x + e * L * 0.44, y + h + 0.045, k * w * 0.470), (x + e * L * 0.40, y + h + 0.045, k * w * 0.470), (x + e * L * 0.40, y + h - 0.015, k * w * 0.485)], 0.007, 5, '#9a9fa2', caps='')   # つり手


def case(b, x, L, w, h, col='#24272a', z=0, ribs=3):
    """制御機器の箱：合わせ目のあるふた、蝶番、放熱フィン、警告札"""
    y = 3.50
    b.box('LRT_Plain', (x, y + 0.02 + h * 0.42, z), (L, h * 0.84, w), col, bevel=0.018, skip='-y')
    b.box('LRT_Plain', (x, y + 0.02 + h * 0.845, z), (L - 0.03, 0.010, w - 0.03), '#060707', skip='-y')
    b.box('LRT_Plain', (x, y + 0.02 + h * 0.93, z), (L + 0.012, h * 0.15, w + 0.012), col, bevel=0.012)
    n = max(5, round(L / 0.055))
    for i in range(n):                                                # ふたの上の放熱フィン
        b.box('LRT_Metal', (x + (i - (n - 1) / 2) * (L * 0.86) / n, y + 0.02 + h + 0.013, z), (0.010, 0.030, w * 0.62), '#3d4145', skip='-y')
    for e in (-1, 1): b.box('LRT_Plain', (x, y + 0.02 + h + 0.006, z + e * w * 0.40), (L * 0.88, 0.014, 0.03), '#33373b', skip='-y')
    bolts(b, [(x + e * (L / 2 - 0.035), y + 0.02 + h * 1.005, z + t * (w / 2 - 0.035)) for e in (-1, 1) for t in (-1, 1)], (0, 1, 0), 0.010)
    for k in (1, -1):
        for e in (1, -1):
            b.box('LRT_Metal', (x + e * L * 0.36, y + h * 0.80, z + k * (w / 2 + 0.010)), (0.045, 0.075, 0.018), '#8b9094', bevel=0.004)      # 掛け金
            b.box('LRT_Metal', (x + e * L * 0.36, y + 0.030, z + k * (w / 2 + 0.030)), (0.06, 0.020, 0.07), '#5f6468', skip='-y')              # 取付脚
        b.box('LRT_Plain', (x, y + h * 0.48, z + k * (w / 2 + 0.002)), (0.12, 0.075, 0.003), '#d8b21c', skip='-z' if k > 0 else '+z')


def rails(b, x0, x1, yo=0.0):
    """機器を囲む側枠"""
    for k in (1, -1):
        b.box('LRT_Gloss', ((x0 + x1) / 2, 3.545 + yo, k * 0.86), (x1 - x0, 0.15, 0.035), BLACK, bevel=0.008)
        n = round((x1 - x0) / 1.1)
        for i in range(n + 1):
            x = x0 + 0.08 + (x1 - x0 - 0.16) * i / n
            b.box('LRT_Metal', (x, 3.52, k * 0.80), (0.04, 0.10, 0.09), '#3a3e42')


def cables(b, x0, x1, z, n=3):
    """電線管の束"""
    for i in range(n):
        q = z + i * 0.055; r = (0.018, 0.014, 0.016)[i % 3]
        conduit(b, [(x0, 3.535, q), (x0 + (x1 - x0) * 0.46, 3.535, q), (x0 + (x1 - x0) * 0.54, 3.535, q + 0.018), (x1, 3.535, q + 0.018)], r, ('#565b5f', '#2b2e31', '#6d6a62')[i % 3])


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
            if any(inside(w, q, v) for w in rq): return ('LRT_Plain', '#17191b')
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
        def ln(P, w, c, off=0.0025):                                  # 暗い溝＋上側の面取りに当たる光
            S.ribbon(b, 'LRT_Plain', P, w * 0.8, c, k, off)
            if c != '#c9ccca': S.ribbon(b, 'LRT_Gloss', [(q + w * 0.55, v - w * 0.55) for q, v in P], 0.0028, '#6a6f73', k, off + 0.0004)
        for xa in (0.17, 1.53): ln([S.fx(xa, y) for y in (2.80, 2.95, 3.1, 3.25, 3.36)], 0.007, '#050607')
        ln([S.fx(x, 1.165) for x in (REAR + 0.02, -4.2)] if k < 0 else [S.fx(x, 1.165) for x in (-2.60, -1.9, -1.2, -0.5, 0.15)], 0.006, '#050607')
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
        # 暗い受け皿に沈んだLED：外周の縁 → 皿 → 反射鏡 → 発光部 → 透明カバー
        path = [S.fz(z, y) for z, y in arm]
        ext = [S.fz(0.741, 1.822)] + path + [S.fz(0.488, 1.404)]
        S.ribbon(hl, 'LRT_Gloss', ext, 0.092, '#1d2023', k, 0.0035); S.ribbon(hl, 'LRT_Plain', ext, 0.070, '#050606', k, 0.0050)
        for i, (z, y) in enumerate(arm):
            q, v = S.fz(z, y)
            P, n = S.at(q, v, k, 0.004)
            Q = S.at(*S.fz(*arm[min(i + 1, len(arm) - 1)]), k, 0.004)[0] - S.at(*S.fz(*arm[max(i - 1, 0)]), k, 0.004)[0]
            Q.normalize(); W = n.cross(Q); M = Matrix((Q, W, n)).transposed()
            ro = [P + M @ Vector((a * 0.021, c * 0.027, 0.014)) for a, c in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            ri = [P + M @ Vector((a * 0.012, c * 0.017, 0.003)) for a, c in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            for j in range(4):                                        # 四角い反射鏡（内向きのすり鉢）
                j2 = (j + 1) % 4; hl.quad('LRT_Metal', [ro[j], ro[j2], ri[j2], ri[j]], '#c3c8cc', two=True)
                eo = [P + M @ Vector((a * 0.0245, c * 0.0305, 0.004)) for a, c in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                hl.quad('LRT_Plain', [eo[j], eo[j2], ro[j2], ro[j]], '#0d0e10', two=True)
            hl.box('LRT_Head', P + n * 0.0045, (0.024, 0.034, 0.003), '#ffffff', rot=M, skip='-z')
        S.ribbon(hl, 'LRT_Pane', ext, 0.080, '#ffffff', k, 0.0215)      # 透明カバー
        for e in (0.040, -0.040):
            o = []
            for j, (q, v) in enumerate(ext):
                a, c = ext[max(0, j - 1)], ext[min(len(ext) - 1, j + 1)]; d = math.hypot(c[0] - a[0], c[1] - a[1]); o.append((q - (c[1] - a[1]) / d * e, v + (c[0] - a[0]) / d * e))
            A_ = [S.at(q, v, k, 0.0215)[0] for q, v in o]; B_ = [S.at(q, v, k, 0.003)[0] for q, v in o]
            for j in range(len(o) - 1): hl.quad('LRT_Gloss', [A_[j], A_[j + 1], B_[j + 1], B_[j]], '#15171a', two=True)
        for i in range(5):
            z, y = 0.655 - i * 0.042, 1.545 - i * 0.017
            P, n = S.at(*S.fz(z, y), k, 0.004); M = Matrix.Translation(P) @ n.to_track_quat('Y', 'Z').to_matrix().to_4x4()
            hl.lathe('LRT_Plain', [(0.0205, 0.0), (0.0200, 0.010), (0.0160, 0.010), (0.0150, 0.002)], 12, '#0c0d0f', M)
            hl.lathe('LRT_Tail', [(0.0150, 0.002), (0.0125, 0.0065), (0.0070, 0.0090), (1e-4, 0.0098)], 10, '#ffffff', M)
        P, n = S.at(*S.fz(0.66, 0.80), k, 0.0)                                  # 裾の四角い補助灯
        R = Matrix((Vector((0, 0, -1)), Vector((0, 1, 0)), Vector((1, 0, 0)))).transposed()
        b.box('LRT_Plain', P, (0.12, 0.075, 0.03), '#1e2124', bevel=0.008, rot=n.to_track_quat('Z', 'Y').to_matrix())
        b.box('LRT_Metal', P + n * 0.016, (0.09, 0.05, 0.01), '#a5acb2', rot=n.to_track_quat('Z', 'Y').to_matrix())
        # 肩の小さな黄色い後方確認カメラ
        c = S.at(*S.fx(1.98, 3.06), k, 0)[0]
        arm_ = [c + Vector((0.02, 0.0, -k * 0.02)), c + Vector((0.01, 0.035, k * 0.055)), c + Vector((-0.02, 0.048, k * 0.115))]
        b.tube('LRT_Gloss', arm_, [0.034, 0.026, 0.022], 10, BLACK, flat=(1.0, 1.5))
        b.cyl('LRT_Plain', c, c + (arm_[1] - arm_[0]).normalized() * 0.022, 0.050, 0.044, 14, '#0a0b0c')                          # 根元のゴム
        pc = arm_[2] + Vector((-0.02, 0.0, k * 0.018))
        b.tube('LRT_Paint', [pc + Vector((x, y_, 0)) for x, y_ in ((0.150, -0.006), (0.135, -0.004), (0.095, 0.0), (0.03, 0.002), (-0.06, 0.002), (-0.115, 0.0))], [0.004, 0.018, 0.034, 0.042, 0.041, 0.037], 14, '#ffffff', caps='', flat=(1.0, 0.82))
        b.tube('LRT_Plain', [pc + Vector((x, 0, 0)) for x in (-0.115, -0.128, -0.124, -0.112)], [0.037, 0.033, 0.026, 0.024], 14, '#08090a', caps='1', flat=(1.0, 0.82))
        for dy, r in ((0.010, 0.0125), (-0.013, 0.008)): b.lathe('LRT_Gloss', [(r * 1.25, 0.0), (r * 1.2, 0.006), (r, 0.004), (1e-4, 0.0075)], 12, '#142430', Matrix.Translation(pc + Vector((-0.112, dy, 0))) @ Matrix.Rotation(math.pi / 2, 4, 'Z'))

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
    interior(b, REAR, 1.62, seats, [(0.1, 0.78), (0.1, -0.78), (1.42, 0.78), (1.42, -0.78), (-2.62, 0.78), (-4.1, 0.78)])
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
    for x in (-2.18, -0.52): insulator(b, x, 3.515, -0.50, 0.15, 0.042)
    b.tube('LRT_Metal', [(-2.18, 3.672, -0.50), (-1.9, 3.69, -0.52), (-0.8, 3.69, -0.52), (-0.52, 3.672, -0.50)], 0.010, 6, '#8a5a3a', caps='')          # 高圧母線
    insulator(b, 0.42, 3.515, -0.46, 0.21, 0.050, '#8d9194', 6); b.cyl('LRT_Metal', (0.42, 3.725, -0.46), (0.42, 3.75, -0.46), 0.022, seg=8, col='#a5aaae')      # 避雷器
    b.tube('LRT_Metal', [(0.42, 3.742, -0.46), (0.25, 3.80, -0.47), (-0.2, 3.76, -0.49), (-0.52, 3.68, -0.50)], 0.007, 5, '#8a5a3a', caps='')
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
    """中央下を軸に、斜めに寝た2本腕の大型ワイパー。ばね・継手・ゴムの刃まで作る"""
    G = lambda z, y, o: S.at(*S.fz(abs(z), y), 1 if z >= 0 else -1, o)[0]
    N = lambda z, y: S.at(*S.fz(abs(z), y), 1 if z >= 0 else -1)[1]
    for z, y, r in ((0.10, 1.27, 0.045), (0.02, 1.25, 0.035)):            # 軸の台座と袋ナット
        P, n = G(z, y, 0.0), N(z, y)
        b.cyl('LRT_Plain', P, P + n * 0.018, r * 1.35, r * 1.25, 16, '#0c0d0e'); b.cyl('LRT_Plain', P + n * 0.018, P + n * 0.050, r, r * 0.8, 14, '#131517')
        b.cyl('LRT_Metal', P + n * 0.050, P + n * 0.062, r * 0.42, seg=6, col='#8b9094', smooth=False); b.ball('LRT_Metal', P + n * 0.062, r * 0.34, '#8b9094', 8, 4)
    line = lambda z0, y0, z1, y1, T, o: [G(z0 + (z1 - z0) * t, y0 + (y1 - y0) * t, o + 0.02 * math.sin(math.pi * t)) for t in T]
    T = (0, 0.25, 0.5, 0.75, 1)
    b.tube('LRT_Plain', line(0.10, 1.27, -0.40, 1.95, T, 0.050), [0.017, 0.016, 0.0145, 0.013, 0.012], 8, '#101214', flat=(0.65, 1.3))
    b.tube('LRT_Plain', line(0.02, 1.25, -0.46, 1.90, T, 0.050), [0.010, 0.010, 0.009, 0.009, 0.008], 6, '#101214')
    b.tube('LRT_Metal', line(0.055, 1.33, -0.115, 1.562, [i / 10 for i in range(11)], 0.066), 0.0075, 6, '#8d9296')                       # 押さえばね
    b.tube('LRT_Plain', [G(0.06, 1.24, 0.012), G(0.05, 1.34, 0.045), G(-0.22, 1.72, 0.062), G(-0.40, 1.94, 0.050)], 0.0045, 5, '#0a0b0c', caps='')   # 洗浄液の管
    z0, y0, z1, y1 = -0.02, 1.50, -0.62, 2.36
    at = lambda t, o: G(z0 + (z1 - z0) * t, y0 + (y1 - y0) * t, o)
    b.tube('LRT_Metal', [at(t / 10, 0.032) for t in range(11)], 0.0065, 5, '#24272a', flat=(1.5, 0.7))                                  # 刃を支える背骨
    b.tube('LRT_Plain', [at(t / 14, 0.013) for t in range(15)], 0.0085, 4, '#050606', flat=(0.55, 1.6))                                 # ゴムの刃
    for t0, t1 in ((0.08, 0.40), (0.60, 0.92)):                            # 爪のついた2段の枠
        m = (t0 + t1) / 2; b.tube('LRT_Plain', [at(t0, 0.028), at(m, 0.052), at(t1, 0.028)], 0.0065, 5, '#141618')
        for t in (t0, t1): b.box('LRT_Metal', at(t, 0.024), (0.016, 0.022, 0.026), '#2e3235', bevel=0.004)
    b.tube('LRT_Plain', [at(0.24, 0.054), at(0.50, 0.066), at(0.76, 0.054)], 0.008, 6, '#141618')
    b.box('LRT_Plain', G(-0.43, 1.925, 0.062), (0.045, 0.05, 0.085), '#0c0d0e', bevel=0.012); b.cyl('LRT_Metal', G(-0.40, 1.95, 0.05), G(-0.46, 1.90, 0.05), 0.007, seg=6, col='#8d9296')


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
    for i in range(10):                                               # EB・B4〜B1・N・P1〜P4 の刻みと色札
        x = 2.42 + (i - 5) * 0.034 * (1 if i else 1.06); c = '#d4201a' if i == 0 else '#e8a21a' if i < 5 else '#e9edef' if i == 5 else '#2fa86a'
        b.box('LRT_Plain', (4.84 - x, 1.4545, -0.888), (0.006, 0.003, 0.018), '#e9edef', skip='-y'); b.box('LRT_Plain', (4.84 - x, 1.4545, -0.868), (0.022, 0.003, 0.014), c, skip='-y')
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
    G, H, X = '#34383c', '#565c61', BG
    for z in (-0.42, 0.42):
        p.box('LRT_Metal', (X, 3.70, z), (1.30, 0.045, 0.055), G, bevel=0.01)
        for x in (-0.5, 0.5):
            insulator(p, X + x, 3.545, z, 0.135, 0.056)
            bolts(p, [(X + x + e, 3.7225, z) for e in (-0.035, 0.035)], (0, 1, 0), 0.009)
    for x in (-0.55, 0.55): p.box('LRT_Metal', (X + x, 3.70, 0), (0.055, 0.045, 0.86), G, bevel=0.01)
    P = lambda x, y, z=0: Vector((X + x, y, z))
    knee, head = P(0.86, 4.30), P(-0.02, 4.90)
    p.cyl('LRT_Metal', P(-0.42, 3.77, -0.26), P(-0.42, 3.77, 0.26), 0.050, seg=14, col=H)
    for z in (-0.27, 0.27): p.box('LRT_Metal', P(-0.42, 3.755, z), (0.13, 0.11, 0.035), G, bevel=0.014); bolts(p, [P(-0.42 + e, 3.77, z + (0.018 if z > 0 else -0.018)) for e in (-0.04, 0.04)], (0, 0, 1 if z > 0 else -1), 0.010)
    p.tube('LRT_Metal', [P(-0.42, 3.77), P(0.2, 4.03), knee], [0.052, 0.046, 0.036], 12, H)
    for t in (0.16, 0.90):                                            # 管の締め輪
        c = P(-0.42, 3.77).lerp(knee, t); d = (knee - P(-0.42, 3.77)).normalized(); p.cyl('LRT_Metal', c - d * 0.022, c + d * 0.022, 0.060 - t * 0.014, seg=12, col='#7d8388')
    p.tube('LRT_Metal', [P(-0.10, 3.73, 0.09), knee + Vector((0.09, -0.09, 0.05))], 0.014, 8, G)                        # つりあい棒
    for q in (P(-0.10, 3.73, 0.09), knee + Vector((0.09, -0.09, 0.05))): p.ball('LRT_Metal', q, 0.024, '#8a8f93', 8, 5)
    p.cyl('LRT_Metal', knee + Vector((0, 0, -0.15)), knee + Vector((0, 0, 0.15)), 0.045, seg=14, col=G)
    for k in (1, -1):                                                 # 上枠はハの字の2本
        p.tube('LRT_Metal', [knee + Vector((0, 0, k * 0.12)), head + Vector((0, -0.03, k * 0.34))], [0.024, 0.018], 9, H)
        p.cyl('LRT_Metal', knee + Vector((0, 0, k * 0.15)), knee + Vector((0, 0, k * 0.168)), 0.030, seg=6, col='#8f9498', smooth=False)
        a, c = knee + Vector((0, 0, k * 0.12)), head + Vector((0, -0.03, k * 0.34))
        p.tube('LRT_Plain', [a + Vector((0.02, 0.05, 0)), a.lerp(c, 0.10) + Vector((0.05, 0.055, 0)), a.lerp(c, 0.22) + Vector((0.01, 0.026, 0))], 0.0075, 5, '#9c5a33', caps='')     # 関節をまたぐ編組線
    a, c = knee.lerp(head, 0.45), 0.12 + 0.22 * 0.45; p.cyl('LRT_Metal', a + Vector((0, -0.0135, -c)), a + Vector((0, -0.0135, c)), 0.011, seg=7, col=G)           # 横つなぎ
    p.tube('LRT_Metal', [knee + Vector((0.05, 0.05, 0)), head + Vector((0.02, -0.06, 0))], 0.009, 6, G)
    p.cyl('LRT_Metal', head + Vector((0, -0.03, -0.44)), head + Vector((0, -0.03, 0.44)), 0.016, seg=9, col=G)
    for z in (-0.42, 0.42):
        p.tube('LRT_Metal', [head + Vector((-0.17, 0.06, z)), head + Vector((-0.06, -0.02, z)), head + Vector((0, -0.03, z)), head + Vector((0.06, -0.02, z)), head + Vector((0.17, 0.06, z))], 0.012, 7, G)
        for e in (-1, 1): p.tube('LRT_Metal', [head + Vector((e * 0.17 + math.cos(t * 1.3) * 0.015, 0.030 + t * 0.0030, z + math.sin(t * 1.3) * 0.015)) for t in range(16)], 0.0038, 4, '#a3a8ab', caps='')     # 舟体を支えるばね
    for dx in (-0.17, 0.17):
        L = [(-0.90, -0.27), (-0.86, -0.17), (-0.79, -0.08), (-0.70, -0.022), (-0.58, 0.0), (0.58, 0.0), (0.70, -0.022), (0.79, -0.08), (0.86, -0.17), (0.90, -0.27)]
        p.tube('LRT_Metal', [(head.x + dx, 4.985 + y, z) for z, y in L], [0.012, 0.014] + [0.017] * 6 + [0.014, 0.012], 8, '#9a9fa3')     # ホーン
        p.box('LRT_Metal', (head.x + dx, 4.988, 0), (0.050, 0.014, 1.12), '#a9aeb1', bevel=0.003)                                       # 舟体のアルミ
        for i in range(4): p.box('LRT_Plain', (head.x + dx, 5.010, (i - 1.5) * 0.274), (0.036, 0.030, 0.270), '#1b1b1d' if i % 2 else '#222224', bevel=0.004, skip='-y')   # 4つに分かれた炭素すり板
        for e in (-1, 1): p.box('LRT_Metal', (head.x + dx, 5.004, e * 0.560), (0.038, 0.020, 0.022), '#a3a8ab', bevel=0.004)
    p.tube('LRT_Metal', [P(-0.33 + t * 0.0105, 3.785 + math.cos(t * 1.15) * 0.034, 0.30 + math.sin(t * 1.15) * 0.034) for t in range(60)], 0.0070, 4, '#6a7075', caps='')     # 上げばね
    p.cyl('LRT_Metal', P(-0.36, 3.785, 0.30), P(0.34, 3.785, 0.30), 0.012, seg=7, col='#8d9296')
    p.box('LRT_Metal', P(-0.30, 3.76, -0.30), (0.30, 0.09, 0.11), '#6d7479', bevel=0.02); p.cyl('LRT_Metal', P(-0.15, 3.76, -0.30), P(0.10, 3.77, -0.30), 0.016, seg=8, col='#b3b8bb')
    p.tube('LRT_Plain', [P(-0.50, 3.72, 0.36), P(-0.62, 3.70, 0.44), P(-0.72, 3.60, 0.50), P(-0.78, 3.545, 0.52)], 0.018, 7, '#151618')                                  # 引き込み線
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
            if any(inside(w, q, v) for w in rq): return ('LRT_Plain', '#17191b')
            return ('LRT_Paint', '#ffffff') if y < 0.545 else ('LRT_Gloss', BLACK)
        S.emit(b, V, F, pick, k)
        side_tools(b, S, k, wins, [d], X0, X1)
        def ln(P, w, c):
            S.ribbon(b, 'LRT_Plain', P, w * 0.8, c, k, 0.0025); S.ribbon(b, 'LRT_Gloss', [(q + w * 0.55, v - w * 0.55) for q, v in P], 0.0028, '#6a6f73', k, 0.0029)
        for xa in (-3.05, 0.0, 3.05): ln([S.fx(xa, y) for y in (2.80, 2.95, 3.1, 3.25, 3.36)], 0.007, '#050607')
        ln([S.fx(x, 1.165) for x in sorted((f * -3.98, f * -2.0, 0.0, f * 2.0, f * 3.05))], 0.006, '#050607')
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
    seats = []
    for x, d in ((-0.55, 1), (0.55, -1)):
        for z in (0.98, 0.53, -0.98, -0.53): seats.append((x, z, d))
    for x in (1.55, 2.45): seats += [(x, 0.98, 1), (x, 0.53, 1)]
    for x in (-1.55, -2.45): seats += [(x, -0.98, -1), (x, -0.53, -1)]
    interior(b, X0, X1, seats, [(3.0, -0.78), (4.45, -0.78), (-3.0, 0.78), (-4.45, 0.78), (-1.1, 0.3), (1.1, -0.3)])
    bogie(b, 0)
    rails(b, -4.45, 4.45)
    hvac(b, -2.95, 2.0); hvac(b, 2.95, 2.0)
    case(b, -1.15, 1.05, 1.30, 0.22); case(b, 0.05, 0.85, 1.05, 0.17, '#303439'); case(b, 1.2, 1.0, 1.30, 0.22)
    cables(b, -4.4, -1.8, -0.74); cables(b, 1.8, 4.4, -0.74); cables(b, -1.6, 1.6, 0.68, 2)
    for x in (-4.2, -1.82, 1.82, 4.2): insulator(b, x, 3.515, 0.80 if abs(x) < 3 else 0.62, 0.14, 0.040)
    for e in (-1, 1): b.tube('LRT_Metal', [(e * 4.2, 3.662, 0.62), (e * 3.9, 3.70, 0.79), (e * 2.1, 3.70, 0.81), (e * 1.82, 3.662, 0.80)], 0.010, 6, '#8a5a3a', caps='')
    b.tube('LRT_Metal', [(-1.82, 3.662, 0.80), (0, 3.71, 0.82), (1.82, 3.662, 0.80)], 0.010, 6, '#8a5a3a', caps='')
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
    for e in (-1, 1):                                                 # 両端の取付枠
        A_, B_ = ring(e * half_l, -0.012), ring(e * (half_l - 0.022), -0.012)
        b.loft([A_, B_] if e < 0 else [B_, A_], lambda i, j: ('LRT_Metal', '#3c4044'), closed=True, smooth=False, flip=True)
    return [b.obj('Bellows')]


def main():
    A = args() or ['end']
    render = 'norender' not in A
    reset()
    if A[0] == 'end':
        O = build_end(); bake_ao(O, 0.74, 0.55, ground=0.0); weather(O, 0.10, 0.20, 0.62); export('car_end.glb', O)
        if render:
            stage()
            shot('car_end_front', (11.6, 2.0, -5.2), (1.9, 1.75, 0), 45)
            shot('car_end_nose', (8.6, 1.7, 1.9), (4.0, 1.75, 0.0), 45)
            shot('car_end_side', (0.3, 1.8, 12.0), (0.3, 1.75, 0), 38)
            shot('car_end_left', (0.3, 1.8, -12.0), (0.3, 1.75, 0), 38)
            shot('car_end_roof', (6.5, 6.5, 5.0), (-0.5, 3.2, 0), 45)
            shot('car_end_roof2', (-0.6, 5.4, -3.4), (-1.9, 3.6, 0), 34)
            shot('car_end_lamp', (5.9, 1.75, 1.75), (4.65, 1.56, 0.62), 60)
            shot('car_end_bogie', (0.4, 0.75, 3.3), (-1.2, 0.42, 1.0), 42)
            shot('car_end_cab', (1.98, 2.10, 0.0), (22.0, 0.6, 0.0), 19)
    elif A[0] == 'mid':
        O = build_mid(); bake_ao(O, 0.74, 0.55, ground=0.0); weather(O, 0.10, 0.20, 0.62); export('car_mid.glb', O)
        if render:
            stage()
            shot('car_mid_iso', (6.5, 6.0, 7.5), (0, 2.6, 0), 42)
            shot('car_mid_side', (0, 1.8, 12.5), (0, 1.8, 0), 38)
            shot('car_mid_bogie', (1.2, 0.7, 3.6), (0, 0.5, 1.0), 45)
            shot('car_mid_roof', (0.2, 5.3, 3.4), (2.0, 3.6, 0), 34)
    else:
        O = build_bellows(); bake_ao(O, 0.92, 0.13); weather(O, 0.45, 0.35, 1.0); export('bellows.glb', O)
        if render:
            stage(); shot('bellows', (2.6, 2.2, 4.6), (0, 1.8, 0), 40)


main()
