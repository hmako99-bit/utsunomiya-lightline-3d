"""沿線の施設 landmarks.glb: [norender] [noexport] [only=名前]

ベルモール／平出むつみ幼稚園／アークタウン／清原中央公園／かしの森公園。
敷地に据える部品は、実測の輪郭（OpenStreetMap）に合わせ「x=東, z=南」で書き、原点は ORIGIN（game.js の LMO と同じ値）。
看板・ベンチ・遊具などの小物は原点まわりに作り、ゲーム側で並べる（正面が +z）。
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from facade_kit import *

KINDER_NAME = '平出むつみ幼稚園'
ORIGIN = dict(LM_BellMall=(-1050, 0), LM_BellDeck=(-1142, -98), LM_Kinder=(-236, -163.5), LM_KinderYard=(-236, -132), LM_ArcHall=(-108.9, -63.3), LM_ArcSkate=(37.3, -53.1), LM_ArcShops=(-58.3, -130.5), LM_ArcOffice=(36, -160.6), LM_ArcFront=(-40, -95), LM_Kiyohara=(3856, 1060), LM_KiyoTennis=(3835, 922))
P4 = lambda P, k: [(x - ORIGIN[k][0], z - ORIGIN[k][1]) for x, z in P]
O3 = {}
WHITE, GREY = '#f1f2f0', '#9aa0a3'


def place(x, z, a=0.0, y=0.0): return Matrix.Translation(Vector((x, y, z))) @ Matrix.Rotation(a, 4, 'Y')


def shed(b, w, d): return Face((-w / 2, 0, d / 2), (1, 0, 0), (0, 0, 1)), Face((w / 2, 0, d / 2), (0, 0, -1), (1, 0, 0)), Face((w / 2, 0, -d / 2), (-1, 0, 0), (0, 0, -1)), Face((-w / 2, 0, -d / 2), (0, 0, 1), (-1, 0, 0))


def post(b, x, z, h, r=0.06, col='#b9bfc2', y=0.0, seg=6): b.tubeh(METAL, [(x, y, z), (x, y + h, z)], r, seg, col, '1')


# =============================== 1. ベルモール ===============================
def bellmall():
    b = HB(); k = 'LM_BellMall'
    P = P4([(-1109, -162), (-1113, -129), (-1108.5, -104), (-1114, -48), (-1107.5, -47.6), (-1110, -20), (-1117, -20), (-1134.6, 126.6), (-1050, 134.7), (-1049.4, 128), (-1010, 131), (-1001, 126), (-997, 118), (-985, 12), (-970, -130.4), (-1054.3, -140.2), (-1052.1, -156)], k)
    G, T1, H = 5.0, 16.2, 17.8
    CREAM, BASE, BAND, DEEP = '#ead6b2', '#b07a52', '#f6ecd8', '#d9b98c'
    for f, L in edges(P):
        N, front = f.N, f.N.z < -0.5 or f.N.x > 0.5
        n = max(1, round(L / (8.6 if front else 15))); w = L / n
        fbox(b, f, FREE, 0, L, 0, 0.55, 0, 0.12, '#8d6a4e', 'lrb')
        for i in range(n):
            a, c = i * w, (i + 1) * w; m = (a + c) / 2
            if front and w > 4.5:                                         # 1階の店先と、2・3階の奥まった窓
                hs = [(a + 1.0, c - 1.0, 0.55, 3.9)]
                wall(b, f, TILE, a, c, 0.55, G, hs, BASE, cy=(1.0,)); window(b, f, hs[0], 0.40, '#8a6040', '#3a3634', mull=(0.25, 0.5, 0.75), trans=(0.78,), fw=0.08, t=FREE)
                fbox(b, f, METAL, a + 0.8, c - 0.8, 3.95, 4.12, 0, 1.3, '#7a4a34')
                up = [(m - 2.2, m + 2.2, 6.9, 9.5), (m - 2.2, m + 2.2, 11.4, 14.0)] if i % 3 != 1 else [(m - 2.6, m + 2.6, 6.6, 14.6)]
                wall(b, f, TILE, a, c, G + 0.7, T1, up, CREAM)
                for h in up:
                    if h[3] - h[2] > 4:                                   # 濃い色の奥まった壁
                        rect(b, f, DARK, *h, -0.35, DEEP); window(b, f, h, 0.35, '#c9a377', DEEP, glass=False, fw=0.01, t=FREE)
                    else: window(b, f, h, 0.30, '#c9b08a', '#46423e', mull=(0.333, 0.667), trans=(0.72,), fw=0.07, t=FREE)
            else:
                rect(b, f, TILE, a, c, 0.55, G, 0, BASE); rect(b, f, TILE, a, c, G + 0.7, T1, 0, CREAM if i % 2 else DEEP)
        for i in range(n + 1): x = min(L, max(0, i * w)); fbox(b, f, TILE, max(0, x - 0.5), min(L, x + 0.5), 0.55, T1, 0, 0.32, '#c99f74' if front else CREAM, 'tb')
        fbox(b, f, PAINT, 0, L, G, G + 0.7, 0, 0.5, BAND, 'lr'); fbox(b, f, PAINT, -0.4, L + 0.4, T1, T1 + 0.55, 0, 0.75, BAND)
        rect(b, f, TILE, 0, L, T1 + 0.55, H, 0.1, CREAM); fbox(b, f, METAL, 0, L, H, H + 0.14, -0.35, 0.22, '#b9896a', 'lr')
        b.q(PAINT, [f(L, T1, -0.3), f(0, T1, -0.3), f(0, H, -0.3), f(L, H, -0.3)], '#cfc4b0')
    slab(b, FREE, P, T1 + 0.6, '#9b9a94')
    # 屋上：機械室、空調、駐車場の照明
    for x, z, w, d, h in ((-30, -100, 16, 12, 5), (20, -60, 14, 18, 6), (30, 40, 18, 14, 5), (-50, 60, 20, 14, 5.5)): b.bx(PAINT, (x - w / 2, T1, z - d / 2), (x + w / 2, T1 + h, z + d / 2), '#e2d2b4', '-y')
    for i in range(6): hvac(b, -50 + i * 4.2, -128, 3.0, T1 + 0.6, 2)
    # 正面玄関：弧を描くガラスのアトリウム
    f = next(f for f, L in edges(P) if f.N.z < -0.9 and L > 60); cu, R0, hw, n = 33.5, 19.5, 13.0, 8     # 辺の始まりは東の角
    a0 = math.asin(hw / R0); top = 14.6
    arc = [(cu + math.sin(-a0 + 2 * a0 * i / n) * R0, (math.cos(-a0 + 2 * a0 * i / n) - math.cos(a0)) * R0 + 2.0) for i in range(n + 1)]
    seg = [((cu - hw, 0.0), arc[0])] + list(zip(arc, arc[1:])) + [(arc[-1], (cu + hw, 0.0))]
    for (u0, o0), (u1, o1) in seg:
        A, B = f(u0, 0, o0), f(u1, 0, o1); L = (B - A).length; U = (B - A) / L; g = Face(A, U, U.cross(Vector((0, 1, 0))))
        rect(b, g, FREE, 0, L, 0, 0.35, 0.05, '#8d6a4e'); b.quad('LRT_HGlass', [g(0, 0.35), g(L, 0.35), g(L, top), g(0, top)], '#ffffff')
        for x in ((0.0, 0.5) if L > 2.5 else (0.0,)): fbox(b, g, METAL, x * L - 0.07, x * L + 0.07, 0.35, top, 0, 0.24, '#e9e4da', 'tb')
        for y in (3.4, 6.2, 9.0, 11.8): fbox(b, g, METAL, 0, L, y - 0.06, y + 0.06, 0, 0.16, '#e9e4da', 'lr')
        fbox(b, g, PAINT, -0.25, L + 0.25, top, top + 1.1, -0.4, 0.7, BAND, 'lr')
    slab(b, FREE, [(q.x, q.z) for q in ([f(cu - hw, 0, 0)] + [f(u, 0, o + 0.6) for u, o in arc] + [f(cu + hw, 0, 0)])], top + 1.1, '#cfc7b8')
    slab(b, PAINT, [(q.x, q.z) for q in ([f(cu - hw - 2, 0, 0.2)] + [f(cu + (u - cu) * 1.18, 0, o + 3.2) for u, o in arc] + [f(cu + hw + 2, 0, 0.2)])], 4.55, '#f3ead9'); slab(b, PAINT, [(q.x, q.z) for q in ([f(cu - hw - 2, 0, 0.2)] + [f(cu + (u - cu) * 1.18, 0, o + 3.2) for u, o in arc] + [f(cu + hw + 2, 0, 0.2)])], 4.25, '#fbf6ea', down=True)
    ca = [f(cu + (u - cu) * 1.18, 0, o + 3.2) for u, o in arc]
    for A, B in zip(ca, ca[1:]): b.q(METAL, [A + Vector((0, 4.25, 0)), B + Vector((0, 4.25, 0)), B + Vector((0, 4.55, 0)), A + Vector((0, 4.55, 0))], '#8c4a30')
    for A in ca[::2]: b.tubeh(FREE, [(A.x, 0, A.z + 0.5), (A.x, 4.3, A.z + 0.5)], 0.22, 10, '#efe4cf', '')
    # 玄関の上の看板壁
    fbox(b, f, TILE, cu - 17, cu + 17, T1 + 0.5, 25.4, -1.2, 0.55, '#a8482c'); fbox(b, f, PAINT, cu - 17.4, cu + 17.4, 25.4, 26.0, -1.5, 0.9, BAND)
    b.q(PAINT, [f(cu + 17, T1, -1.2), f(cu - 17, T1, -1.2), f(cu - 17, 25.4, -1.2), f(cu + 17, 25.4, -1.2)], '#c8b896')
    text(b, f, 'Bell Mall', cu, 22.2, 4.4, '#fff6e2', 0.56, 0.22); text(b, f, 'ベルモール', cu, 18.6, 1.7, '#fff6e2', 0.56, 0.1)
    # 鬼怒通り側へ張り出した棟の大看板
    f, L = next((f, L) for f, L in edges(P) if f.N.z < -0.9 and 50 < L < 60 and abs(f.O.z + 156) < 8)
    fbox(b, f, PAINT, L / 2 - 15, L / 2 + 15, 7.2, 14.6, 0.05, 0.6, '#fbf4e4'); text(b, f, 'Bell Mall', L / 2, 11.9, 4.2, '#a8321f', 0.61, 0.2); text(b, f, 'ベルモール', L / 2, 8.75, 1.8, '#a8321f', 0.61, 0.1)
    return b.obj(k, angle=30)


def belldeck():
    """自走式の立体駐車場（4層）"""
    b = HB(); W, D, F = 41.0, 62.0, 3.3
    fs = shed(b, W, D)
    for lv in range(1, 5):
        y = lv * F
        b.bx(FREE, (-W / 2, y - 0.28, -D / 2), (W / 2, y, D / 2), '#c9c4b8')
        for f, L in zip(fs, (W, D, W, D)):
            fbox(b, f, PAINT, 0, L, y - 0.35, y + 1.05, 0.0, 0.16, '#ecdcbd' if lv % 2 else '#e2cda6'); b.q(PAINT, [f(L, y, 0), f(0, y, 0), f(0, y + 1.05, 0), f(L, y + 1.05, 0)], '#cfc6b4')
            fbox(b, f, METAL, 0, L, y + 1.05, y + 1.12, -0.05, 0.2, '#9a6a4c', 'lr')
    for i in range(6):
        for j in range(9):
            if 0 < i < 5 and 0 < j < 8 and (i + j) % 2: continue
            x, z = -W / 2 + 0.5 + i * (W - 1) / 5, -D / 2 + 0.5 + j * (D - 1) / 8
            b.bx(FREE, (x - 0.3, 0, z - 0.3), (x + 0.3, 4 * F - 0.3, z + 0.3), '#bdb7aa', '-y+y')
    for lv in range(4):                                                         # 斜路
        z0, z1, y0, y1 = (-14, 14, lv * F, (lv + 1) * F) if lv % 2 == 0 else (14, -14, lv * F, (lv + 1) * F)
        q = [(-3.2, y0, z0), (3.2, y0, z0), (3.2, y1, z1), (-3.2, y1, z1)]; b.q(FREE, q if z1 < z0 else q[::-1], '#b9b4a8'); b.q(FREE, [(p[0], p[1] - 0.25, p[2]) for p in (q[::-1] if z1 < z0 else q)], '#8f8b82')
    # 階段室と P の看板
    b.bx(TILE, (W / 2 - 7, 0, -D / 2 - 3.2), (W / 2 - 1, 5 * F + 1.2, -D / 2 + 2.4), '#b07a52', '-y', 0.0); f = Face((W / 2 - 1, 0, -D / 2 - 3.2), (-1, 0, 0), (0, 0, -1))
    window(b, f, (1.6, 4.4, 0.1, 13.2), 0.02, BD, '#4a4744', mull=(0.5,), trans=(0.25, 0.5, 0.75), o=0.06, t=FREE)
    fbox(b, f, PAINT, 1.3, 4.7, 14.0, 17.0, 0, 0.2, '#1c56a8'); text(b, f, 'P', 3, 15.5, 2.5, '#ffffff', 0.21, 0.06)
    for x in (-14, 0, 14):
        for z in (-20, 0, 20): post(b, x, z, 4.2, 0.07, y=4 * F); b.bx(METAL, (x - 0.5, 4 * F + 4.15, z - 0.12), (x + 0.5, 4 * F + 4.25, z + 0.12), '#e6e8e6')
    return b.obj('LM_BellDeck', angle=30)


BD = '#8a6040'


def pylon():
    """通りに面した塔看板。幅4.6m・高さ13m、両面"""
    b = HB()
    for x in (-1.9, 1.9): b.bx(METAL, (x - 0.22, 0, -0.22), (x + 0.22, 13.0, 0.22), '#a8482c', '-y')
    b.bx(FREE, (-2.7, 0, -0.7), (2.7, 0.7, 0.7), '#8d6a4e', '-y', 0.04)
    for y0, y1, c in ((8.6, 12.7, '#fbf4e4'), (6.6, 8.4, '#a8482c'), (4.9, 6.4, '#fbf4e4'), (3.2, 4.7, '#fbf4e4')): b.bx(METAL, (-2.3, y0, -0.34), (2.3, y1, 0.34), c, '', 0.03)
    for f in (Face((0, 0, 0), (1, 0, 0), (0, 0, 1)), Face((0, 0, 0), (-1, 0, 0), (0, 0, -1))):
        text(b, f, 'Bell', 0, 11.5, 1.6, '#a8321f', 0.35, 0.05); text(b, f, 'Mall', 0, 9.75, 1.6, '#a8321f', 0.35, 0.05); text(b, f, 'ベルモール', 0, 7.5, 0.8, '#ffffff', 0.35, 0.04)
        text(b, f, 'シネマ・温泉', 0, 5.65, 0.6, '#4a3a30', 0.35); text(b, f, 'P 駐車場', 0, 3.95, 0.7, '#1c56a8', 0.35)
    return b.obj('LM_Pylon', angle=30)


# =============================== 2. 幼稚園 ===============================
def kinder():
    b = HB(); W, D, E = 49.6, 16.2, 6.9
    CR, SK, RF, WD = '#f7e6c4', '#e3a06a', '#b4532f', '#fbf3e2'
    S, Ea, N, We = shed(b, W, D)
    BAY = 7.6; x0 = 6.6
    # 南面：1階はテラスへ出る引き戸、2階は手すりつきの窓
    hs = []
    for i in range(5):
        a = x0 + i * BAY + 0.6
        hs += [(a, a + BAY - 1.2, 0.25, 2.65), (a, a + BAY - 1.2, 4.35, 6.15)]
    hs += [(46.0, 48.4, 1.0, 2.4), (46.0, 48.4, 4.5, 6.0)]
    wall(b, S, PAINT, 0, W, 0, E, hs, CR, cy=(0.6, 3.3), base=lambda m, n: SK if n < 0.6 else CR)
    for h in hs: window(b, S, h, 0.18, WD, '#f4f4f0', mull=(0.25, 0.5, 0.75) if h[1] - h[0] > 4 else (0.5,), trans=(0.74,) if h[2] < 1 else (), fw=0.07, t=PAINT)
    COL = ('#e2574c', '#f0a830', '#5aa469', '#4a90c2', '#e58fb1', '#8e7cc3')
    fbox(b, S, PAINT, x0, x0 + 5 * BAY, 3.18, 3.46, 0, 2.5, '#fbf3e2')                                 # テラスの屋根＝2階のバルコニー
    fbox(b, S, FREE, x0 - 0.2, x0 + 5 * BAY + 0.2, 0, 0.16, 0, 2.7, '#c9a27a', 'b')
    for i in range(6): x = x0 + i * BAY; b.tubeh(PAINT, [S(x, 0.16, 2.3), S(x, 3.2, 2.3)], 0.17, 10, COL[i], '')
    for i in range(39): x = x0 + 0.1 + i * 0.99; fbox(b, S, METAL, x - 0.03, x + 0.03, 3.46, 4.4, 2.36, 2.42, '#f6f1e6', 'tb')
    fbox(b, S, METAL, x0, x0 + 5 * BAY, 4.4, 4.5, 2.32, 2.48, '#d98f5a')
    for i in range(10): x = x0 + 2 + i * 3.8; b.t = PAINT; c = S(x, 3.93, 2.44); b.face([b.add(c + Vector((math.cos(q) * 0.27, math.sin(q) * 0.27, 0))) for q in (j * math.pi / 6 for j in range(12))], 'LRT_HWall', COL[i % 6])
    # 北・東・西
    nh = [(3 + i * 5.2, 5.4 + i * 5.2, y, y + 1.5) for i in range(9) for y in (1.1, 4.5)]
    wall(b, N, PAINT, 0, W, 0, E, nh, CR, base=lambda m, n: SK if n < 0.6 else CR, cy=(0.6,))
    for h in nh: window(b, N, h, 0.14, WD, '#f4f4f0', mull=(0.5,), t=PAINT)
    for f in (Ea, We):
        eh = [(2.0, 4.4, 1.0, 2.5), (D - 4.4, D - 2.0, 1.0, 2.5)] if f is Ea else [(D - 4.6, D - 2.2, 1.0, 2.5)]
        wall(b, f, PAINT, 0, D, 0, E, eh, CR, cy=(0.6,), base=lambda m, n: SK if n < 0.6 else CR)
        for h in eh: window(b, f, h, 0.16, WD, '#f4f4f0', mull=(0.5,), t=PAINT)
        b.t = PAINT; b.face([b.add(f(0, E, 0)), b.add(f(D, E, 0)), b.add(f(D / 2, E + 4.1, 0))], 'LRT_HWall', CR)
        c = f(D / 2, E + 1.9, 0.03); U = f.U; b.t = METAL
        b.face([b.add(c + U * (math.cos(q) * 0.75) + Vector((0, math.sin(q) * 0.75, 0))) for q in (j * math.pi / 8 for j in range(16))], 'LRT_HWall', '#e8b04a')
        b.quad('LRT_HGlass', [c + U * -0.42 + f.N * 0.02 + Vector((0, -0.42, 0)), c + U * 0.42 + f.N * 0.02 + Vector((0, -0.42, 0)), c + U * 0.42 + f.N * 0.02 + Vector((0, 0.42, 0)), c + U * -0.42 + f.N * 0.02 + Vector((0, 0.42, 0))])
    # 瓦の切妻屋根：軒の出 1.0m、厚み、棟
    k = 4.1 / (D / 2); ov = 1.0; X = W / 2 + 0.8
    for s in (1, -1):
        e, y = s * (D / 2 + ov), E - k * ov
        q = [(-X, y, e), (X, y, e), (X, E + 4.1, 0), (-X, E + 4.1, 0)]; b.q(ROOF, [(a, yy + 0.22, z) for a, yy, z in (q if s > 0 else q[::-1])], RF); b.q(PAINT, q[::-1] if s > 0 else q, '#e9dcc2')
        q = [(-X, y, e), (X, y, e), (X, y + 0.22, e), (-X, y + 0.22, e)]; b.q(FREE, q if s > 0 else q[::-1], '#fbf3e2')
        for g in (1, -1): q = [(g * X, y, e), (g * X, E + 4.1, 0), (g * X, E + 4.32, 0), (g * X, y + 0.22, e)]; b.q(FREE, q if s * g > 0 else q[::-1], '#fbf3e2')
    b.tubeh(FREE, [(-X, E + 4.36, 0), (X, E + 4.36, 0)], 0.2, 6, '#94401f')
    for x in (-8, 8): b.M = place(x, 4.2, 0, E + 1.2); dormer(b, CR, RF); b.M = None
    # 南西の角の塔：時計ととんがり屋根
    c, R, n, T = Vector((-W / 2 + 2.3, 0, D / 2 + 0.7)), 3.7, 14, 9.6
    for i in range(n):
        a, e = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n; A, B = c + Vector((math.sin(a) * R, 0, math.cos(a) * R)), c + Vector((math.sin(e) * R, 0, math.cos(e) * R)); L = (B - A).length; f = Face(A, (B - A) / L, ((B - A) / L).cross(Vector((0, 1, 0))))
        hs = [(0.28, L - 0.28, 1.0, 2.6), (0.28, L - 0.28, 4.2, 5.9)] if i % 2 == 0 else []
        wall(b, f, PAINT, 0, L, 0, T, hs, '#fbeed2', cy=(0.6,), base=lambda m, y: SK if y < 0.6 else '#fbeed2')
        for h in hs: window(b, f, h, 0.14, WD, '#f4f4f0', trans=(0.6,), t=PAINT)
        fbox(b, f, PAINT, -0.05, L + 0.05, 3.2, 3.5, 0, 0.12, '#e2574c', 'lr')
        P0, P1, tip = c + (A - c) * 1.28 + Vector((0, T - 0.2, 0)), c + (B - c) * 1.28 + Vector((0, T - 0.2, 0)), c + Vector((0, T + 4.6, 0)); b.t = ROOF
        b.face([b.add(P0), b.add(P1), b.add(tip)], 'LRT_HWall', '#3f77a8'); b.q(PAINT, [P1, P0, c + Vector((0, T - 0.2, 0)), c + Vector((0, T - 0.2, 0))], '#e9dcc2')
    b.tubeh(METAL, [c + Vector((0, T + 4.4, 0)), c + Vector((0, T + 6.2, 0))], 0.05, 5, '#e8b04a'); b.ball('LRT_Plain', c + Vector((0, T + 4.7, 0)), 0.28, '#f0b83c', 8, 6)
    for a in (-math.pi * 0.25, -math.pi * 0.75):                                              # 時計：南西と北西
        U, Nn = Vector((math.cos(a), 0, -math.sin(a))), Vector((math.sin(a), 0, math.cos(a))); f = Face(c + Nn * (R + 0.02), U, Nn)
        for r, o, col in ((0.98, 0.10, '#d98f5a'), (0.84, 0.13, '#ffffff')): b.t = PAINT; b.face([b.add(f(math.cos(q) * r, 7.5 + math.sin(q) * r, o)) for q in (j * math.pi / 10 for j in range(20))], 'LRT_HWall', col)
        for j in range(12): q = j * math.pi / 6; rect(b, f, FREE, math.sin(q) * 0.68 - 0.04, math.sin(q) * 0.68 + 0.04, 7.5 + math.cos(q) * 0.68 - 0.04, 7.5 + math.cos(q) * 0.68 + 0.04, 0.15, '#333333')
        rect(b, f, FREE, -0.035, 0.035, 7.45, 8.05, 0.16, '#222222'); rect(b, f, FREE, -0.4, 0.05, 7.46, 7.54, 0.16, '#222222')
    # 園名：線路に向く西の妻壁と、南面の2階
    fbox(b, We, PAINT, 0.7, 11.7, 3.35, 4.75, 0.02, 0.14, '#fffaf0'); text(b, We, KINDER_NAME, 6.2, 4.05, 1.12, '#b4432a', 0.15, 0.05, width=10.2)
    return b.obj('LM_Kinder', angle=30)


def dormer(b, wallc, roofc):
    f = Face((-1.5, 0, 2.2), (1, 0, 0), (0, 0, 1)); h = (0.5, 2.5, 0.5, 1.6)
    wall(b, f, PAINT, 0, 3, 0, 1.9, [h], wallc); window(b, f, h, 0.1, wallc, '#f4f4f0', mull=(0.5,), t=PAINT)
    b.t = PAINT; b.face([b.add(f(0, 1.9)), b.add(f(3, 1.9)), b.add(f(1.5, 3.0))], 'LRT_HWall', wallc)
    for s in (-1, 1):
        q = [(s * 1.5, 0, 2.2), (s * 1.5, 0, -1.6), (s * 1.5, 1.9, -1.6), (s * 1.5, 1.9, 2.2)]; b.q(PAINT, q if s > 0 else q[::-1], wallc)
        q = [(s * 1.8, 1.72, 2.5), (s * 1.8, 1.72, -3.0), (0, 3.08, -3.0), (0, 3.08, 2.5)]; b.q(ROOF, q if s > 0 else q[::-1], roofc); b.q(PAINT, [(x, y - 0.06, z) for x, y, z in (q[::-1] if s > 0 else q)], '#e9dcc2')


def kinderyard():
    """門・園名板・色つきの柵・砂場・別棟"""
    b = HB(); COL = ('#e2574c', '#f0a830', '#5aa469', '#4a90c2')
    x0, x1, z0, z1, g0, g1 = -26.5, 24.5, -21.5, 20.0, -13.0, -7.0          # 西側の門の範囲
    run = [((x0, g0), (x0, z0)), ((x0, z1), (x0, g1)), ((x1, z1), (x0, z1)), ((x1, z0), (x1, z1))]
    for A, B in run:
        L = math.hypot(B[0] - A[0], B[1] - A[1]); f = Face((A[0], 0, A[1]), ((B[0] - A[0]) / L, 0, (B[1] - A[1]) / L), (-(B[1] - A[1]) / L, 0, (B[0] - A[0]) / L))
        fbox(b, f, FREE, 0, L, 0, 0.28, -0.08, 0.08, '#cfc6b6', 'b'); b.q(FREE, [f(L, 0, -0.08), f(0, 0, -0.08), f(0, 0.28, -0.08), f(L, 0.28, -0.08)], '#cfc6b6')
        for y in (0.45, 1.12): b.t = METAL; b.box('LRT_HWall', f(L / 2, y, 0), (L if abs(f.U.x) > 0.5 else 0.05, 0.06, L if abs(f.U.z) > 0.5 else 0.05), '#f4efe4')
        n = int(L / 0.42)
        for i in range(n + 1): x = L * i / n; c = COL[(i // 6) % 4]; T = 1.34 if i % 6 else 1.5; rect(b, f, METAL, x - 0.06, x + 0.06, 0.3, T, 0.035, c); b.q(METAL, [f(x + 0.06, 0.3, -0.035), f(x - 0.06, 0.3, -0.035), f(x - 0.06, T, -0.035), f(x + 0.06, T, -0.035)], c)
    # 門柱とアーチの園名板（西向き）
    for z in (g0, g1): b.bx(TILE, (x0 - 0.45, 0, z - 0.45), (x0 + 0.45, 3.0, z + 0.45), '#c07a50', '-y', 0.0); b.bx(PAINT, (x0 - 0.55, 3.0, z - 0.55), (x0 + 0.55, 3.18, z + 0.55), '#fbf3e2'); b.ball('LRT_Lamp', (x0, 3.42, z), 0.24, '#fff0d0', 8, 6)
    f = Face((x0 - 0.02, 0, (g0 + g1) / 2), (0, 0, 1), (-1, 0, 0)); n = 10
    pt = [((i / n - 0.5) * 6.2, 3.5 + 0.75 * math.sin(math.pi * i / n)) for i in range(n + 1)]
    for (u0, y0), (u1, y1) in zip(pt, pt[1:]):
        for s in (1, -1): q = [f(u0, y0 - 0.1, s * 0.1), f(u1, y1 - 0.1, s * 0.1), f(u1, y1 + 0.95, s * 0.1), f(u0, y0 + 0.95, s * 0.1)]; b.q(PAINT, q if s > 0 else q[::-1], '#fffaf0')
        b.q(PAINT, [f(u0, y0 + 0.95, 0.1), f(u1, y1 + 0.95, 0.1), f(u1, y1 + 0.95, -0.1), f(u0, y0 + 0.95, -0.1)], '#e2574c'); b.q(PAINT, [f(u0, y0 - 0.1, -0.1), f(u1, y1 - 0.1, -0.1), f(u1, y1 - 0.1, 0.1), f(u0, y0 - 0.1, 0.1)], '#e2574c')
    m = len(KINDER_NAME)
    for i, ch in enumerate(KINDER_NAME): u = (i - (m - 1) / 2) * 0.68; text(b, f, ch, u, 3.9 + 0.75 * math.sin(math.pi * (u / 6.2 + 0.5)), 0.62, ('#c23b2e', '#d9861a', '#3f8a52', '#2f6fa8')[i % 4], 0.11, 0.03)
    for s in (1, -1):                                                       # 開いた門扉
        for i in range(8): b.bx(METAL, (x0 + 0.3 + i * 0.32, 0.15, (g0 if s > 0 else g1) + s * 0.45 - 0.02), (x0 + 0.36 + i * 0.32, 1.45, (g0 if s > 0 else g1) + s * 0.45 + 0.02), '#f0a830', '-y')
        for y in (0.2, 1.4): b.bx(METAL, (x0 + 0.3, y, (g0 if s > 0 else g1) + s * 0.45 - 0.03), (x0 + 2.7, y + 0.06, (g0 if s > 0 else g1) + s * 0.45 + 0.03), '#f0a830')
    # 砂場
    for lo, hi in (((9, 0, 6), (15, 0.3, 6.3)), ((9, 0, 10.7), (15, 0.3, 11)), ((9, 0, 6.3), (9.3, 0.3, 10.7)), ((14.7, 0, 6.3), (15, 0.3, 10.7))): b.bx(PAINT, lo, hi, '#c98a54', '-y', 0.03)
    b.q(FREE, [(9.3, 0.17, 10.7), (14.7, 0.17, 10.7), (14.7, 0.17, 6.3), (9.3, 0.17, 6.3)], '#d8c08c')
    # 平屋の別棟（遊戯室）
    b.M = place(17.6, -6.0); S, Ea, N, We = shed(b, 9.6, 15.0)
    for f, L in ((S, 9.6), (Ea, 15.0), (N, 9.6), (We, 15.0)):
        hs = [(1.2, L / 2 - 0.4, 0.3, 2.5), (L / 2 + 0.4, L - 1.2, 0.3, 2.5)]
        wall(b, f, PAINT, 0, L, 0, 3.4, hs, '#f7e6c4', cy=(0.6,), base=lambda m, y: '#e3a06a' if y < 0.3 else '#f7e6c4')
        for h in hs: window(b, f, h, 0.15, '#fbf3e2', '#f4f4f0', mull=(0.33, 0.67), t=PAINT)
    A = [(-5.7, 3.3, 8.4), (5.7, 3.3, 8.4), (5.7, 3.3, -8.4), (-5.7, 3.3, -8.4)]; R0, R1 = (0, 5.9, 4.2), (0, 5.9, -4.2)
    b.q(ROOF, [A[0], A[1], R0, R0], '#b4532f'); b.q(ROOF, [A[1], A[2], R1, R0], '#b4532f'); b.q(ROOF, [A[2], A[3], R1, R1], '#b4532f'); b.q(ROOF, [A[3], A[0], R0, R1], '#b4532f'); b.q(PAINT, A[::-1], '#e9dcc2'); b.M = None
    return b.obj('LM_KinderYard', angle=30)


# =============================== 遊具・ベンチ・東屋（各施設で共用） ===============================
def slide():
    """複合すべり台：2つの塔、すべり台、チューブ、登り網"""
    b = HB(); B, Y, R = '#2f78c4', '#f2b62c', '#de4d3f'
    for x, z, h, rf in ((-1.8, 0, 1.9, R), (2.2, 0, 1.5, Y)):
        for p in (-0.85, 0.85):
            for q in (-0.85, 0.85): post(b, x + p, z + q, h + 2.1, 0.055, B, seg=7)
        b.bx(METAL, (x - 0.9, h - 0.1, z - 0.9), (x + 0.9, h, z + 0.9), '#d8b45a')
        for y in (h + 0.45, h + 0.85): b.bx(METAL, (x - 0.9, y, z - 0.9), (x + 0.9, y + 0.05, z - 0.86), B)
        tip = (x, h + 3.0, z)
        for i in range(4): a, c = [(-1.15, 1.15), (1.15, 1.15), (1.15, -1.15), (-1.15, -1.15)][i], [(1.15, 1.15), (1.15, -1.15), (-1.15, -1.15), (-1.15, 1.15)][i]; q = [(x + a[0], h + 2.0, z + a[1]), (x + c[0], h + 2.0, z + c[1]), tip, tip]; b.quad('LRT_Gloss', q, rf, two=True)
    b.bx(METAL, (-0.95, 1.55, -0.6), (1.35, 1.65, 0.6), '#d8b45a')                              # 渡り橋
    for z in (-0.6, 0.6): b.tubeh(METAL, [(-0.9, 2.5, z), (1.3, 2.3, z)], 0.035, 6, R)
    def chute(x, z, h, L, col, w=0.36, dx=0):                                                 # 溝形の滑り面
        n = 9; rows = []
        for i in range(n + 1):
            t = i / n; y = h * (1 - t) ** 1.15 * (1 - 0.0 * t) + 0.22 * t; c = Vector((x + dx * t, y, z + 0.9 + L * t))
            rows.append([c + Vector(p) for p in ((-w - 0.07, 0.26, 0), (-w, 0.24, 0), (-w * 0.8, 0.02, 0), (w * 0.8, 0.02, 0), (w, 0.24, 0), (w + 0.07, 0.26, 0), (w * 0.9, -0.05, 0), (-w * 0.9, -0.05, 0))])
        b.loft(rows, lambda i, j: ('LRT_Gloss', col), True, True)
    chute(-1.8, 0, 1.9, 4.0, R); chute(2.2, 0, 1.5, 3.0, B); chute(2.2 + 0.0, 0, 1.5, 3.0, B)if False else None
    b.tube('LRT_Gloss', [(-2.6, 2.5, -0.1), (-3.4, 2.4, -0.1), (-4.2, 1.9, -0.4), (-4.7, 1.2, -1.2), (-4.7, 0.65, -2.2), (-4.7, 0.5, -2.9)], 0.45, 10, Y, '')   # チューブ滑り台
    for i in range(5): b.bx(METAL, (2.95 + i * 0.28, 1.35 - i * 0.29, -0.45), (3.25 + i * 0.28, 1.41 - i * 0.29, 0.45), '#d8b45a')
    for z in (-0.5, 0.5): b.tubeh(METAL, [(3.0, 2.3, z), (4.4, 0.95, z), (4.4, 0, z)], 0.035, 6, R, '')
    return b.obj('LM_Slide', angle=32)


def swing():
    b = HB()
    for x in (-3.0, 0, 3.0):
        for s in (-1, 1): b.tubeh(METAL, [(x, 2.3, 0), (x, 0, s * 1.05)], 0.05, 6, '#3f8fc0', '')
    b.tubeh(METAL, [(-3.15, 2.3, 0), (3.15, 2.3, 0)], 0.06, 7, '#f0b030')
    for x in (-2.25, -0.75, 0.75, 2.25):
        for e in (-0.22, 0.22): b.tubeh(METAL, [(x + e, 2.28, 0), (x + e, 0.5, 0)], 0.012, 4, '#8b8f92', '')
        b.box('LRT_Plain', (x, 0.48, 0), (0.5, 0.05, 0.2), '#c23b30')
    for s in (-1, 1):
        b.tubeh(METAL, [(-3.2, 0, s * 2.3), (-3.2, 0.6, s * 2.3), (3.2, 0.6, s * 2.3), (3.2, 0, s * 2.3)], 0.035, 5, '#e0574a', '')
    return b.obj('LM_Swing', angle=32)


def jungle():
    b = HB(); C = ('#de4d3f', '#f2b62c', '#2f78c4', '#4a9a5c'); n, p = 4, 0.62
    H = lambda i, j: 4 if 1 <= i <= 3 and 1 <= j <= 3 else 3
    for i in range(n + 1):
        for j in range(n + 1): x, z = (i - n / 2) * p, (j - n / 2) * p; h = 3 if 0 < i < n and 0 < j < n else 2; b.tubeh(METAL, [(x, 0, z), (x, h * p + 0.1, z)], 0.025, 4, C[(i + j) % 4], '')
    for k in range(1, 4):
        q = n / 2 if k < 3 else n / 2 - 1
        for i in range(n + 1):
            u = (i - n / 2) * p
            if abs(i - n / 2) > q: continue
            b.tubeh(METAL, [(-q * p, k * p, u), (q * p, k * p, u)], 0.022, 4, C[k % 4], ''); b.tubeh(METAL, [(u, k * p, -q * p), (u, k * p, q * p)], 0.022, 4, C[(k + 1) % 4], '')
    return b.obj('LM_Jungle', angle=32)


def bench():
    b = HB()
    for x in (-0.7, 0.7): b.bx(METAL, (x - 0.04, 0, -0.22), (x + 0.04, 0.40, 0.24), '#3b4043', '-y'); b.bx(METAL, (x - 0.04, 0.40, -0.26), (x + 0.04, 0.86, -0.20), '#3b4043')
    for i in range(4): b.bx(FREE, (-0.9, 0.40, -0.20 + i * 0.115), (0.9, 0.44, -0.105 + i * 0.115), '#a4744a')
    for i in range(3): b.bx(FREE, (-0.9, 0.53 + i * 0.12, -0.20), (0.9, 0.62 + i * 0.12, -0.165), '#a4744a')
    return b.obj('LM_Bench', angle=32)


def pavilion():
    """東屋：4本柱と方形屋根、縁台"""
    b = HB(); R, E = 2.9, 2.6
    b.bx(FREE, (-2.7, 0, -2.7), (2.7, 0.12, 2.7), '#b9b4a8', '-y', 0.02)
    for x in (-1.9, 1.9):
        for z in (-1.9, 1.9): b.bx(FREE, (x - 0.11, 0.12, z - 0.11), (x + 0.11, E, z + 0.11), '#7a5638', '-y+y')
    for s in (-1, 1): b.bx(FREE, (-2.3, E - 0.22, s * 1.9 - 0.08), (2.3, E, s * 1.9 + 0.08), '#6e4c32'); b.bx(FREE, (s * 1.9 - 0.08, E - 0.22, -2.3), (s * 1.9 + 0.08, E, 2.3), '#6e4c32')
    A = [(-R, E, R), (R, E, R), (R, E, -R), (-R, E, -R)]; tip = (0, E + 1.6, 0)
    for i in range(4): b.q(ROOF, [A[i], A[(i + 1) % 4], tip, tip], '#5c6358'); p, q = A[i], A[(i + 1) % 4]; b.q(FREE, [(p[0], E - 0.14, p[2]), (q[0], E - 0.14, q[2]), q, p], '#4b5048')
    b.q(FREE, [(p[0], E - 0.14, p[2]) for p in A[::-1]], '#8a6748')
    for z in (-1.35, 1.35): b.bx(FREE, (-1.4, 0.48, z - 0.2), (1.4, 0.55, z + 0.2), '#a4744a'); [b.bx(FREE, (x - 0.08, 0.12, z - 0.16), (x + 0.08, 0.48, z + 0.16), '#7a5638', '-y') for x in (-1.1, 1.1)]
    b.bx(FREE, (-0.7, 0.72, -0.4), (0.7, 0.79, 0.4), '#a4744a'); b.bx(FREE, (-0.12, 0.12, -0.12), (0.12, 0.72, 0.12), '#7a5638', '-y')
    return b.obj('LM_Pavilion', angle=32)


def toilet():
    b = HB(); S, Ea, N, We = shed(b, 7.2, 4.6)
    for f, L in ((S, 7.2), (Ea, 4.6), (N, 7.2), (We, 4.6)):
        hs = [(1.0, 2.0, 0.1, 2.2), (5.2, 6.2, 0.1, 2.2)] if f is S else [(L / 2 - 0.9, L / 2 + 0.9, 2.0, 2.5)]
        wall(b, f, TILE, 0, L, 0, 2.9, hs, '#c9a988', cy=(0.4,))
        for h in hs: window(b, f, h, 0.35, '#a98a6c', '#5a5f61', mull=() if f is S else (0.5,), glass=f is not S, t=FREE); (rect(b, f, FREE, *h, -0.35, '#3c3f40') if f is S else None)
    for s in (1, -1): q = [(-4.3, 2.75, s * 3.1), (4.3, 2.75, s * 3.1), (4.3, 4.1, 0), (-4.3, 4.1, 0)]; b.q(ROOF, q if s > 0 else q[::-1], '#5b4a3e'); b.q(FREE, [(x, y - 0.1, z) for x, y, z in (q[::-1] if s > 0 else q)], '#8a6748')
    for f in (Ea, We): b.t = TILE; b.face([b.add(f(0, 2.9)), b.add(f(4.6, 2.9)), b.add(f(2.3, 3.9))], 'LRT_HWall', '#c9a988')
    return b.obj('LM_Toilet', angle=32)


# =============================== 3. アークタウン ===============================
def rcol(b, x, z, h, r=0.16, col=WHITE, t=METAL): b.tubeh(t, [(x, 0, z), (x, h, z)], r, 9, col, '')


def archall():
    """大屋根の多目的広場：白い丸屋根、曲面の膜の庇、独立柱"""
    b = HB(); a = math.atan2(8.6, 53.5); b.M = place(0, 0, -a); W, D, H, C = 33.5, 54.2, 7.6, 3.0
    b.q(FREE, [(-W / 2 - 1, 0.05, D / 2 + 1), (W / 2 + 1, 0.05, D / 2 + 1), (W / 2 + 1, 0.05, -D / 2 - 1), (-W / 2 - 1, 0.05, -D / 2 - 1)], '#c6c1b5')
    n, m = 14, 6; arc = lambda t, o=0: (-W / 2 + W * t, H + C * math.sin(math.pi * t) + o)
    for i in range(n):
        for j in range(m):
            (x0, y0), (x1, y1) = arc(i / n), arc((i + 1) / n); z0, z1 = D / 2 - D * j / m, D / 2 - D * (j + 1) / m
            b.t = METAL; I = [b.add(p) for p in ((x0, y0 + 0.35, z0), (x1, y1 + 0.35, z0), (x1, y1 + 0.35, z1), (x0, y0 + 0.35, z1))]; b.face(I, 'LRT_HWall', '#f4f5f3', True); b.q(PAINT, [(x0, y0, z1), (x1, y1, z1), (x1, y1, z0), (x0, y0, z0)], '#e6e6e0')
        for s in (1, -1):
            (x0, y0), (x1, y1) = arc(i / n), arc((i + 1) / n); q = [(x0, y0 - 0.1, s * D / 2), (x1, y1 - 0.1, s * D / 2), (x1, y1 + 0.45, s * D / 2), (x0, y0 + 0.45, s * D / 2)]; b.q(METAL, q if s > 0 else q[::-1], WHITE)
    for s in (1, -1):                                                              # 側面の膜の庇：柱間ごとにふくらむ
        for j in range(m):
            rows = []
            for i in range(7):
                t = i / 6; z = D / 2 - D * (j + t) / m; q = math.sin(math.pi * t); rows.append([(s * (W / 2 - 0.05), H + 0.35, z), (s * (W / 2 + 1.5 + 0.6 * q), H - 0.2 + 0.35 * q, z), (s * (W / 2 + 2.6 + 0.9 * q), H - 1.5 + 0.6 * q, z)])
            for r0, r1 in zip(rows, rows[1:]):
                for i in range(2): b.quad('LRT_Plain', [r0[i], r0[i + 1], r1[i + 1], r1[i]], '#fbfbf7', two=True)
        for j in range(m + 1):
            z = D / 2 - D * j / m; z = min(D / 2 - 0.4, max(-D / 2 + 0.4, z)); rcol(b, s * (W / 2 - 0.6), z, H, 0.22)
            b.tubeh(METAL, [(s * (W / 2 - 0.6), H - 2.4, z), (s * (W / 2 + 2.3), H - 1.6, z)], 0.07, 6, WHITE, ''); b.tubeh(METAL, [(s * (W / 2 - 0.6), H - 2.6, z), (s * (W / 2 - 4.5), H + 0.75, z)], 0.09, 6, WHITE, '')
    for j in range(m + 1):                                                        # 梁
        z = D / 2 - 0.4 - (D - 0.8) * j / m; P = [(*arc(i / 10, -0.25), z) for i in range(11)]; b.tubeh(METAL, P, 0.13, 6, '#dfe2e2', ''); b.tubeh(METAL, [(-W / 2 + 0.4, H - 0.1, z), (W / 2 - 0.4, H - 0.1, z)], 0.05, 5, '#c9cdce', '')
    for x in (-9, 0, 9):
        for z in (-18, -6, 6, 18): b.quad('LRT_Lamp', [(x - 0.7, H + 1.35, z - 0.2), (x + 0.7, H + 1.35, z - 0.2), (x + 0.7, H + 1.35, z + 0.2), (x - 0.7, H + 1.35, z + 0.2)], '#fff6e4')
    for x, z in ((-8, 14), (-3, 17), (7, 12), (10, 3), (-9, 0), (3, -6)):          # 木のテーブル
        b.bx(FREE, (x - 0.9, 0.68, z - 0.4), (x + 0.9, 0.75, z + 0.4), '#b58453'); b.bx(FREE, (x - 0.1, 0.05, z - 0.1), (x + 0.1, 0.68, z + 0.1), '#7d5a3a', '-y')
        for s in (-1, 1): b.bx(FREE, (x - 0.9, 0.40, z + s * 0.75 - 0.14), (x + 0.9, 0.46, z + s * 0.75 + 0.14), '#b58453'); b.bx(FREE, (x - 0.08, 0.05, z + s * 0.75 - 0.08), (x + 0.08, 0.40, z + s * 0.75 + 0.08), '#7d5a3a', '-y')
    f = Face((0, 0, D / 2), (1, 0, 0), (0, 0, 1)); fbox(b, f, METAL, -8.2, 8.2, H + 0.4, H + 2.3, 0.0, 0.2, '#26292b'); text(b, f, 'ARC TOWN', 0, H + 1.35, 1.75, '#f4f5f3', 0.21, 0.08)
    b.M = None
    return b.obj('LM_ArcHall', angle=30)


def bowl(b, cx, cz, w, d, h, rad, flat, col, deck):
    """一段高いデッキに掘り込んだスケートボウル。rad=角の丸み、flat=底の広さの割合"""
    n = 36; rr = []
    for i in range(n):                                                          # 角丸長方形
        a = 2 * math.pi * i / n; c, s = math.cos(a), math.sin(a); e = 2.0 / 4.2; rr.append((abs(c) ** e * math.copysign(1, c), abs(s) ** e * math.copysign(1, s)))
    sq = [(p[0] / max(abs(p[0]), abs(p[1])), p[1] / max(abs(p[0]), abs(p[1]))) for p in rr]
    W, D = w / 2, d / 2; M = 1.9
    R = lambda P, a, c, y: [(cx + p[0] * a, y, cz - p[1] * c) for p in P]
    rows = [R(sq, W + M, D + M, 0), R(sq, W + M, D + M, h), R(rr, W, D, h)]
    N = 7
    for i in range(1, N + 1): t = i / N * math.pi / 2; q = rad * math.sin(t); y = h - 0.06 - (h - 0.12) * (1 - math.cos(t)) if False else 0.06 + (h - 0.06) * (1 - math.sin(t)); q = rad * (1 - math.cos(t)); rows.append(R(rr, W - q, D - q, y))
    b.t = FREE; b.loft(rows, lambda i, j: ('LRT_HWall', '#a9a69e' if i == 0 else deck if i == 1 else col), True, True)
    q = rad; b.face([b.add(p) for p in R(rr, W - q, D - q, 0.06)], 'LRT_HWall', col)
    P = R(rr, W, D, h + 0.02); b.tubeh(METAL, P + P[:1], 0.055, 5, '#d5d8d9', '')


def quarter(b, x, z, w, h, r, face, col):
    """クォーターパイプ。face=1 で +z 向き"""
    b.M = b.M @ place(x, z, 0 if face > 0 else math.pi); n = 7; pr = [(0, h)] + [(r * (1 - math.cos(i / n * math.pi / 2)) if False else r * math.sin(i / n * math.pi / 2) , h - (h - 0.03) * math.sin(i / n * math.pi / 2) ** 0.55 if False else 0.03 + (h - 0.03) * (1 - math.sin(i / n * math.pi / 2)) ) for i in range(1, n + 1)]
    pr = [(r * (1 - math.cos(t)), 0.03 + (h - 0.03) * (1 - math.sin(t))) for t in (i / n * math.pi / 2 for i in range(n + 1))]
    for (a, y0), (c, y1) in zip(pr, pr[1:]): b.t = FREE; I = [b.add(p) for p in ((-w / 2, y1, c), (w / 2, y1, c), (w / 2, y0, a), (-w / 2, y0, a))]; b.face(I, 'LRT_HWall', col, True)
    b.q(FREE, [(-w / 2, h, 0), (w / 2, h, 0), (w / 2, h, -1.6), (-w / 2, h, -1.6)], '#cbc8c0'); b.q(FREE, [(w / 2, 0, -1.6), (-w / 2, 0, -1.6), (-w / 2, h, -1.6), (w / 2, h, -1.6)], '#a29f97')
    for s in (1, -1):
        b.t = FREE; c = [b.add((s * w / 2, 0, -1.6)), b.add((s * w / 2, 0, 0))] + [b.add((s * w / 2, y, a)) for a, y in pr[::-1]][0:] + [b.add((s * w / 2, h, -1.6))]; c = [c[0]] + c[2:]; b.face(c if s > 0 else c[::-1], 'LRT_HWall', '#a29f97')
    b.tubeh(METAL, [(-w / 2, h, 0), (w / 2, h, 0)], 0.05, 6, '#d5d8d9')
    rail(b, [(-w / 2 + 0.05, -1.5), (w / 2 - 0.05, -1.5)], h, 1.05); b.M = MS


MS = None


def arcskate():
    """屋根つきスケートパーク：ボウル、クォーター、ファンボックス、階段、縁石、レール"""
    global MS
    b = HB(); a = math.atan2(14.1, 87.9); MS = b.M = place(0, 0, a) if False else place(0, 0, -a); W, D, H = 33.7, 89.0, 8.8
    CO, C2, DK = '#d3d1c9', '#c3c1b8', '#e4e2da'
    b.q(FREE, [(-W / 2, 0.05, D / 2), (W / 2, 0.05, D / 2), (W / 2, 0.05, -D / 2), (-W / 2, 0.05, -D / 2)], '#bab7ae')
    b.bx(METAL, (-W / 2, H, -D / 2), (W / 2, H + 1.25, D / 2), '#f2f3f1', '-y'); b.q(PAINT, [(-W / 2, H, -D / 2), (W / 2, H, -D / 2), (W / 2, H, D / 2), (-W / 2, H, D / 2)], '#dcdcd6')
    for i in range(8): z = -D / 2 + 5 + i * (D - 10) / 7; b.bx(METAL, (-W / 2 + 0.3, H - 0.65, z - 0.14), (W / 2 - 0.3, H, z + 0.14), '#6d7376', '+y')
    for x in (-10.5, 0, 10.5): b.bx(METAL, (x - 0.1, H - 0.4, -D / 2 + 1), (x + 0.1, H, D / 2 - 1), '#7c8285', '+y')
    for s in (-1, 1):
        for i in range(8): z = -D / 2 + 5 + i * (D - 10) / 7; rcol(b, s * (W / 2 - 1.0), z, H - 0.6, 0.24, '#5b6164'); b.tubeh(METAL, [(s * (W / 2 - 1.0), H - 3.0, z), (s * (W / 2 - 4.6), H - 0.6, z)], 0.09, 6, '#5b6164', '')
    for x in (-8, 0, 8):
        for i in range(7): z = -D / 2 + 10.6 + i * 11.3; b.quad('LRT_Lamp', [(x - 0.8, H - 0.42, z - 0.16), (x + 0.8, H - 0.42, z - 0.16), (x + 0.8, H - 0.42, z + 0.16), (x - 0.8, H - 0.42, z + 0.16)], '#fff8ea')
    MF = b.M; MS = b.M = MF @ Matrix.Rotation(math.pi, 4, 'Y')                             # 器具は線路側がストリート、奥がボウル
    bowl(b, 1.5, 27.0, 21.0, 19.0, 1.9, 2.6, 0.5, CO, DK); bowl(b, -3.5, 1.5, 15.0, 17.0, 1.35, 1.9, 0.5, C2, DK)
    quarter(b, -9.5, -39.5, 9, 1.8, 2.4, 1, '#c3cfce'); quarter(b, 0, -12.6, 24, 2.4, 3.0, -1, CO)
    # ファンボックス：両側の斜面、天面、中央の縁石とレール
    z, L, w, h = -27.0, 3.0, 3.4, 0.95
    for s in (1, -1): q = [(-w, 0.05, z + s * (L / 2 + 3.0)), (w, 0.05, z + s * (L / 2 + 3.0)), (w, h, z + s * L / 2), (-w, h, z + s * L / 2)]; b.q(FREE, q if s > 0 else q[::-1], '#4f8f93')
    b.q(FREE, [(-w, h, z + L / 2), (w, h, z + L / 2), (w, h, z - L / 2), (-w, h, z - L / 2)], DK)
    for s in (1, -1): b.t = FREE; q = [(s * w, 0.05, z + L / 2 + 3), (s * w, 0.05, z - L / 2 - 3), (s * w, h, z - L / 2), (s * w, h, z + L / 2)]; b.q(FREE, q if s > 0 else q[::-1], '#a29f97')
    b.bx(FREE, (-0.5, h, z - L / 2), (0.5, h + 0.4, z + L / 2), '#8f8c85', '-y'); [b.tubeh(METAL, [(s * 0.5, h + 0.4, z - L / 2), (s * 0.5, h + 0.4, z + L / 2)], 0.035, 5, '#d5d8d9') for s in (1, -1)]
    b.tubeh(METAL, [(2.4, 0.4, z + 4.2), (2.4, h + 0.45, z + 1.5), (2.4, h + 0.45, z - 1.5), (2.4, 0.4, z - 4.2)], 0.045, 6, '#e0b030'); [post(b, 2.4, z + q, h + 0.4, 0.035, '#e0b030') for q in (-1.4, 1.4)]
    # 階段・手すり・縁石・カーブボックス
    for i in range(4): b.bx(FREE, (7.6, 0.05, -30 + i * 0.42), (13.4, 0.05 + 0.17 * (4 - i), -29.58 + i * 0.42), DK, '-y')
    b.bx(FREE, (7.6, 0.05, -35), (13.4, 0.73, -30), DK, '-y'); b.tubeh(METAL, [(10.5, 1.45, -31), (10.5, 1.45, -30), (10.5, 0.78, -28.2), (10.5, 0.78, -27.6)], 0.04, 6, '#d5d8d9')
    for z in (-30.6, -28.0): post(b, 10.5, z, 1.4 if z < -30 else 0.76, 0.035, '#d5d8d9')
    for x, z, L in ((-12.2, -34, 5.5), (-12.2, -24, 4.0), (12.5, -20, 5.0), (12.0, 4.0, 6.0)): b.bx(FREE, (x - 0.55, 0.05, z - L / 2), (x + 0.55, 0.5, z + L / 2), '#8f8c85', '-y'); [b.tubeh(METAL, [(x + s * 0.55, 0.5, z - L / 2), (x + s * 0.55, 0.5, z + L / 2)], 0.03, 5, '#d5d8d9') for s in (1, -1)]
    MS = b.M = MF
    # 外周の柵：線路側と西は低く、見通せる
    for s in (-1, 1): rail(b, [(s * (W / 2 - 0.25), -D / 2 + 0.4), (s * (W / 2 - 0.25), D / 2 - 0.4)], 0.05, 1.2, 3)
    rail(b, [(-W / 2 + 0.25, D / 2 - 0.3), (W / 2 - 0.25, D / 2 - 0.3)], 0.05, 1.2, 3)
    f = Face((0, 0, D / 2), (1, 0, 0), (0, 0, 1)); text(b, f, 'ARC TOWN  SKATE PARK', 0, H + 0.62, 0.95, '#2a2d2f', 0.01, 0.07)
    f = Face((-W / 2, 0, 0), (0, 0, 1), (-1, 0, 0)); text(b, f, 'ARC TOWN', D / 2 - 11, H + 0.62, 0.95, '#2a2d2f', 0.01, 0.07)
    b.M = None
    return b.obj('LM_ArcSkate', angle=30)


def arcshops():
    b = HB(); W, D, H = 43.0, 17.3, 5.0; S, Ea, N, We = shed(b, W, D); DK = '#4a4d4c'
    hs = [(1.0 + i * 7.0, 7.0 + i * 7.0, 0.1, 3.2) for i in range(6)]
    wall(b, S, METAL, 0, W, 0, H, hs, DK, cy=(0.3,)); [window(b, S, h, 0.6, '#8a6a48', '#2b2e2f', mull=(0.25, 0.5, 0.75), trans=(0.78,), fw=0.07, t=FREE) for h in hs]
    for f, L in ((Ea, D), (N, W), (We, D)):
        n = int(L / 6); hs = [(L * (i + 0.5) / n - 1.2, L * (i + 0.5) / n + 1.2, 1.2, 2.6) for i in range(n)]; wall(b, f, METAL, 0, L, 0, H, hs, DK, cy=(0.3,)); [window(b, f, h, 0.12, DK, '#2b2e2f', mull=(0.5,), t=METAL) for h in hs]
    fbox(b, S, METAL, -1.0, W + 1.0, 3.5, 3.75, 0, 3.6, '#e9e6dd'); b.q(FREE, [S(W + 1, 3.495, 0), S(W + 1, 3.495, 3.6), S(-1, 3.495, 3.6), S(-1, 3.495, 0)][::-1], '#b58453')
    for i in range(8): x = 0.4 + i * (W - 0.8) / 7; b.tubeh(METAL, [S(x, 0, 3.3), S(x, 3.5, 3.3)], 0.07, 7, '#3b3f40', '')
    b.bx(FREE, (-W / 2, 0, D / 2), (W / 2, 0.1, D / 2 + 3.8), '#a88560', '-y')
    b.q(METAL, [(-W / 2, H, D / 2), (W / 2, H, D / 2), (W / 2, H, -D / 2), (-W / 2, H, -D / 2)], '#8a8d8a')
    for f, L in ((S, W), (Ea, D), (N, W), (We, D)): fbox(b, f, METAL, -0.1, L + 0.1, H - 0.02, H + 0.35, -0.15, 0.1, '#2f3232')
    for i in range(12):                                                                    # 太陽光パネル
        for j in range(3):
            x, z = -W / 2 + 2.2 + i * 3.4, 4.6 - j * 4.6; q = [(x - 0.0, H + 0.45, z), (x + 3.1, H + 0.45, z), (x + 3.1, H + 1.1, z - 3.4), (x, H + 1.1, z - 3.4)]; b.quad('LRT_Gloss', q, '#14213c'); b.q(METAL, [q[1], q[0], (q[0][0], H, z), (q[1][0], H, z)][::-1], '#9aa0a3'); b.q(METAL, [q[3], q[2], (q[2][0], H, z - 3.4), (q[3][0], H, z - 3.4)][::-1], '#7d8386')
    for u, s in ((8, '産直マルシェ'), (22, '園芸と花'), (35, 'カフェ')): text(b, S, s, u, 4.4, 0.78, '#f4efe2', 0.02, 0.05)
    for x in (-15, -8, -1, 6, 13):
        b.M = place(x, D / 2 + 2.2); b.cyl('LRT_Plain', (0, 0.1, 0), (0, 0.72, 0), 0.04, seg=6, col='#3b3f40'); b.cyl('LRT_Plain', (0, 0.72, 0), (0, 0.76, 0), 0.42, seg=12, col='#d8c4a0'); b.M = None
    return b.obj('LM_ArcShops', angle=30)


def arcoffice():
    b = HB(); a = math.atan2(10.6, 30.4); b.M = place(0, 0, -a); W, D, H = 32.2, 30.6, 5.6; S, Ea, N, We = shed(b, W, D)
    for f, L in ((S, W), (Ea, D), (N, W), (We, D)):
        n = int(L / 5.2); q = L / n; hs = [(i * q + 0.7, (i + 1) * q - 0.7, 0.4, 3.0) for i in range(n)]
        wall(b, f, PAINT, 0, L, 0, H, hs, '#e2e1dc', cy=(0.3, 3.5)); [window(b, f, h, 0.3, '#a98560', '#33383a', mull=(0.5,), trans=(0.75,), fw=0.06, t=FREE) for h in hs]
        for i in range(n + 1): x = i * q; fbox(b, f, FREE, max(0, x - 0.35), min(L, x + 0.35), 0, 3.4, 0, 0.12, '#a07850', 'tb')
        fbox(b, f, METAL, -0.6, L + 0.6, H, H + 0.4, -0.6, 0.9, '#f2f3f1')
    b.q(METAL, [(-W / 2, H + 0.4, D / 2), (W / 2, H + 0.4, D / 2), (W / 2, H + 0.4, -D / 2), (-W / 2, H + 0.4, -D / 2)], '#dfe1de')
    for i in range(4): hvac(b, -6 + i * 3, 0, 1.8, H + 0.4, 2)
    text(b, S, '管理棟  スポーツショップ', W / 2, 4.5, 0.8, '#33383a', 0.02, 0.05); b.M = None
    return b.obj('LM_ArcOffice', angle=30)


def arcfront():
    """敷地の外周の柵、停留場から続く屋根つき通路"""
    b = HB(); k = 'LM_ArcFront'; g = (0, -1)
    Q = P4([(55, -4), (57.5, -38), (65, -116), (76, -195), (16, -191), (-47.5, -189), (-140, -187), (-140, -141), (-143, -113), (-158, -12)], k)
    for i, (A, B) in enumerate(zip(Q, Q[1:])):
        L = math.hypot(B[0] - A[0], B[1] - A[1]); n = max(1, round(L / 3)); u = Vector(((B[0] - A[0]) / L, 0, (B[1] - A[1]) / L))
        for j in range(n + 1): p = Vector((A[0], 0, A[1])) + u * (L * j / n); post(b, p.x, p.z, 1.55, 0.03, '#5e6a64', seg=4)
        for y in (0.15, 0.6, 1.05, 1.5): p, q = Vector((A[0], y, A[1])), Vector((B[0], y, B[1])); b.tubeh(METAL, [p, q], 0.018, 4, '#5e6a64', '')
    # 通路の屋根：薄い白い板と細い柱、裏は木目、照明
    x0, x1, z, H = -53.0, 30.0, 77.0, 3.3
    b.bx(METAL, (x0, H, z - 2.3), (x1, H + 0.22, z + 2.3), WHITE, '-y'); b.q(FREE, [(x0, H, z - 2.3), (x1, H, z - 2.3), (x1, H, z + 2.3), (x0, H, z + 2.3)], '#b98a5a')
    n = 14
    for i in range(n + 1): x = x0 + 0.6 + (x1 - x0 - 1.2) * i / n; rcol(b, x, z - 1.7, H, 0.075); (b.quad('LRT_Lamp', [(x + 2.0, H - 0.01, z - 0.1), (x + 3.4, H - 0.01, z - 0.1), (x + 3.4, H - 0.01, z + 0.1), (x + 2.0, H - 0.01, z + 0.1)], '#fff3dc') if i < n else None)
    b.q(FREE, [(x0, 0.06, z + 2.3), (x1, 0.06, z + 2.3), (x1, 0.06, z - 2.3), (x0, 0.06, z - 2.3)], '#cbc5b8')
    return b.obj(k, angle=30)


def arcsign():
    """石の台に立つ金属の文字"""
    b = HB(); b.bx(FREE, (-4.2, 0, -0.5), (4.2, 0.95, 0.5), '#3a3c3d', '-y', 0.04); f = Face((0, 0, 0), (1, 0, 0), (0, 0, 1))
    text(b, f, 'ARC TOWN', 0, 1.62, 1.55, '#d9dcdd', -0.12, 0.24); text(b, f, 'アークタウン宇都宮   東部総合公園', 0, 0.5, 0.42, '#e8e6df', 0.51, 0.02)
    return b.obj('LM_ArcSign', angle=30)


# =============================== 4. 清原中央公園 ===============================
def kiyohara():
    """体育館：丸い主競技場と、かまぼこ屋根の副競技場"""
    b = HB(); k = 'LM_Kiyohara'; cx, cz = 3854 - 3856, 1026 - 1060; RX, RZ, H, n = 31.0, 42.0, 8.6, 40
    e = lambda a, r=1.0: Vector((cx + math.sin(a) * RX * r, 0, cz + math.cos(a) * RZ * r))
    for i in range(n):
        A, B = e(2 * math.pi * i / n), e(2 * math.pi * (i + 1) / n); L = (B - A).length; u = (B - A) / L; f = Face(A, u, u.cross(Vector((0, 1, 0)))); hs = [(0.7, L - 0.7, 0.4, 3.4), (0.7, L - 0.7, 6.2, 7.9)] if i % 5 else []
        wall(b, f, TILE, 0, L, 0, H, hs, '#d8c6ae', cy=(0.4, 4.2), base=lambda m, y: '#b79c80' if y < 4.2 else '#ded0ba')
        for h in hs: window(b, f, h, 0.35, '#b9a68c', '#444a4c', mull=(0.5,), fw=0.08, t=FREE)
        fbox(b, f, PAINT, -0.1, L + 0.1, 4.2, 4.7, 0, 0.4, '#efe7d8', 'lr'); fbox(b, f, FREE, -0.18, 0.18, 0, H, 0, 0.45, '#efe7d8', 'tb')
        fbox(b, f, METAL, -0.2, L + 0.2, H, H + 0.8, -0.3, 1.3, '#7e9aa6', 'lr')
        rows = [(1.03, H + 0.8), (0.84, H + 3.3), (0.6, H + 5.2), (0.32, H + 6.4), (0.0, H + 6.8)]
        for (r0, y0), (r1, y1) in zip(rows, rows[1:]):
            q = [e(2 * math.pi * i / n, r0) + Vector((0, y0, 0)), e(2 * math.pi * (i + 1) / n, r0) + Vector((0, y0, 0)), e(2 * math.pi * (i + 1) / n, r1) + Vector((0, y1, 0)), e(2 * math.pi * i / n, r1) + Vector((0, y1, 0))]; b.t = METAL; b.face([b.add(p) for p in q], 'LRT_HWall', '#8fa9b4' if i % 4 else '#7e9aa6', True)
    a = math.pi; f = Face(e(a) + Vector((0, 0, -0.6)), (-1, 0, 0), (0, 0, -1)); fbox(b, f, PAINT, -10.5, 10.5, 4.9, 8.2, -1.8, 0.0, '#efe7d8'); text(b, f, '清原体育館', 0, 6.55, 2.7, '#27435c', 0.01, 0.12)
    fbox(b, f, METAL, -7, 7, 3.5, 3.95, -1.5, 5.2, '#e9ebea'); [b.tubeh(METAL, [f(u, 0, 4.7), f(u, 3.5, 4.7)], 0.14, 8, '#d5d8d9', '') for u in (-6.2, -2, 2, 6.2)]
    # 副競技場
    b.M = place(3858.5 - 3856, 1118.5 - 1060, math.atan2(15.8, 63.7)); W, D, H = 76.0, 23.0, 7.4; S, Ea, N, We = shed(b, W, D)
    for f, L in ((S, W), (Ea, D), (N, W), (We, D)):
        m = round(L / 6.3); q = L / m; hs = [(i * q + 0.8, (i + 1) * q - 0.8, 4.4, 6.3) for i in range(m)]
        wall(b, f, TILE, 0, L, 0, H, hs, '#d8c6ae', cy=(0.4, 3.6), base=lambda m, y: '#b79c80' if y < 3.6 else '#ded0ba'); [window(b, f, h, 0.25, '#b9a68c', '#444a4c', mull=(0.5,), t=FREE) for h in hs]
    m = 12; ar = lambda t: (D / 2 + 0.9 - (D + 1.8) * t, H + 5.0 * math.sin(math.pi * t))
    for i in range(m):
        (z0, y0), (z1, y1) = ar(i / m), ar((i + 1) / m); X = W / 2 + 0.9
        for j in range(8): x0, x1 = -X + 2 * X * j / 8, -X + 2 * X * (j + 1) / 8; b.t = METAL; b.face([b.add(p) for p in ((x0, y0 + 0.1, z0), (x1, y0 + 0.1, z0), (x1, y1 + 0.1, z1), (x0, y1 + 0.1, z1))], 'LRT_HWall', '#8fa9b4' if j % 2 else '#7e9aa6', True)
        for s in (1, -1): q = [(s * W / 2, H - 0.05, z0), (s * W / 2, H - 0.05, z1), (s * W / 2, y1, z1), (s * W / 2, y0, z0)]; b.q(PAINT, q if s > 0 else q[::-1], '#efe7d8')
    b.M = None
    b.bx(PAINT, (-3, 0, 7), (13, 6.0, 48), '#e4d8c4', '-y')                                    # 渡り廊下
    return b.obj(k, angle=30)


def tennis():
    """テニスコート：敷地 38×66m の中に4面、金網、照明"""
    b = HB(); ox, oz = ORIGIN['LM_KiyoTennis']
    for x0, x1, z0, z1, n in ((3837, 3856.5, 914, 956, 1), (3816, 3834.5, 889.5, 929, 1)):
        x0, x1, z0, z1 = x0 - ox, x1 - ox, z0 - oz, z1 - oz; b.q(FREE, [(x0, 0.06, z1), (x1, 0.06, z1), (x1, 0.06, z0), (x0, 0.06, z0)], '#4f7f62')
        cx, cz = (x0 + x1) / 2, (z0 + z1) / 2; L = lambda a, c, d, e: b.quad('LRT_Plain', [(cx + a, 0.10, cz + e), (cx + c, 0.10, cz + e), (cx + c, 0.10, cz + d), (cx + a, 0.10, cz + d)], '#f4f5f3')
        b.q(FREE, [(cx - 5.49, 0.08, cz + 11.89), (cx + 5.49, 0.08, cz + 11.89), (cx + 5.49, 0.08, cz - 11.89), (cx - 5.49, 0.08, cz - 11.89)], '#3f6fa0')
        for a in (-5.49, -4.11, 4.05, 5.43): L(a, a + 0.08, -11.89, 11.89)
        for d in (-11.89, -6.4, 6.32, 11.81): L(-5.49 if abs(d) > 8 else -4.11, 5.49 if abs(d) > 8 else 4.11, d, d + 0.08)
        L(-0.04, 0.04, -6.4, 6.4)
        for s in (-1, 1): post(b, cx + s * 6.2, cz, 1.07, 0.05, '#3a4a40', 0.06)
        for y in (0.3, 0.6, 0.85): b.tubeh(METAL, [(cx - 6.2, y, cz), (cx + 6.2, y, cz)], 0.014, 4, '#2d3a33', '')
        b.box('LRT_Plain', (cx, 1.03, cz), (12.4, 0.07, 0.03), '#f4f5f3')
        P = [(x0, z0), (x1, z0), (x1, z1), (x0, z1), (x0, z0)]
        for A, B in zip(P, P[1:]):
            l = math.hypot(B[0] - A[0], B[1] - A[1]); m = round(l / 3)
            for i in range(m): post(b, A[0] + (B[0] - A[0]) * i / m, A[1] + (B[1] - A[1]) * i / m, 3.2, 0.035, '#46604f', seg=4)
            for y in (0.12, 0.65, 1.2, 1.75, 2.3, 2.8, 3.2): b.tubeh(METAL, [(A[0], y, A[1]), (B[0], y, B[1])], 0.016, 3, '#46604f', '')
        for x, z in ((x0 + 0.6, cz - 9), (x1 - 0.6, cz - 9), (x0 + 0.6, cz + 9), (x1 - 0.6, cz + 9)):
            post(b, x, z, 8.5, 0.09, '#c3c8ca'); s = 1 if x < cx else -1; b.bx(METAL, (x - 0.2, 8.4, z - 0.7), (x + 0.2, 8.75, z + 0.7), '#8d9497'); b.quad('LRT_Lamp', [(x + s * 0.21, 8.42, z + s * 0.6), (x + s * 0.21, 8.42, z - s * 0.6), (x + s * 0.21, 8.72, z - s * 0.6), (x + s * 0.21, 8.72, z + s * 0.6)], '#fff6e0')
    return b.obj('LM_KiyoTennis', angle=30)


def parksign(name, main, sub, w, stone, col):
    """自然石の台に園名"""
    b = HB(); f = Face((0, 0, 0), (1, 0, 0), (0, 0, 1)); n = 9
    b.bx(FREE, (-w / 2 - 0.5, 0, -0.8), (w / 2 + 0.5, 0.35, 0.8), '#8a857b', '-y', 0.05)
    r = random.Random(len(main) + int(w * 10)); top = [1.95 + 0.28 * math.sin(math.pi * i / n) + r.uniform(-0.05, 0.05) for i in range(n + 1)]
    for i in range(n):
        x0, x1 = -w / 2 + w * i / n, -w / 2 + w * (i + 1) / n
        b.q(FREE, [(x0, 0.35, 0.36), (x1, 0.35, 0.36), (x1, top[i + 1], 0.28), (x0, top[i], 0.28)], stone); b.q(FREE, [(x1, 0.35, -0.36), (x0, 0.35, -0.36), (x0, top[i], -0.28), (x1, top[i + 1], -0.28)], stone); b.q(FREE, [(x0, top[i], 0.28), (x1, top[i + 1], 0.28), (x1, top[i + 1], -0.28), (x0, top[i], -0.28)], stone)
    for s in (1, -1): i = n if s > 0 else 0; q = [(s * w / 2, 0.35, 0.36), (s * w / 2, 0.35, -0.36), (s * w / 2, top[i], -0.28), (s * w / 2, top[i], 0.28)]; b.q(FREE, q if s > 0 else q[::-1], stone)
    text(b, f, main, 0, 1.36, 0.95, col, 0.33, 0.05, width=w - 0.7); text(b, f, sub, 0, 0.62, 0.3, col, 0.355, 0.02, width=w - 0.7)
    return b.obj(name, angle=25)


reset()
want = [a[3:].split(',') for a in args() if a.startswith('lm=')]
MK = dict(LM_BellMall=bellmall, LM_BellDeck=belldeck, LM_Pylon=pylon, LM_Kinder=kinder, LM_KinderYard=kinderyard, LM_Slide=slide, LM_Swing=swing, LM_Jungle=jungle, LM_Bench=bench, LM_Pavilion=pavilion, LM_Toilet=toilet, LM_ArcHall=archall, LM_ArcSkate=arcskate, LM_ArcShops=arcshops, LM_ArcOffice=arcoffice, LM_ArcFront=arcfront, LM_ArcSign=arcsign, LM_Kiyohara=kiyohara, LM_KiyoTennis=tennis,
          LM_KiyoSign=lambda: parksign('LM_KiyoSign', '清原中央公園', 'KIYOHARA CENTRAL PARK', 7.4, '#a39d90', '#22313c'), LM_KashiSign=lambda: parksign('LM_KashiSign', 'かしの森公園', 'KASHINOMORI PARK', 6.8, '#9c958a', '#23402c'))
FAR = dict(LM_BellMall=(2.2, 200), LM_BellDeck=(2.4, 90), LM_ArcHall=(2.4, 80), LM_ArcSkate=(2.4, 90), LM_Kiyohara=(2.2, 140), LM_Kinder=(1.6, 60), LM_KinderYard=(1.2, 60), LM_ArcShops=(1.8, 60), LM_ArcOffice=(1.8, 60))
OB = {}
for k, fn in MK.items():
    if want and k[3:] not in want[0]: continue
    o = OB[k] = fn(); d, sp = FAR.get(k, (0.8, 120)); bake_ao([o], 0.72, d, 28, 0.0, span=sp, skip=('LRT_Lamp', 'LRT_HGlass', 'LRT_Letter'))
if not want: export('landmarks.glb', list(OB.values()))
else: print('@@', {k: tri_count([o]) for k, o in OB.items()})
if 'norender' not in args():
    # 確認用：施設ごとに離して並べる
    at = {}
    def put(k, x, z, a=0.0):
        if k not in OB: return
        o = OB[k]
        if k in at: o = o.copy(); bpy.context.scene.collection.objects.link(o)
        o.matrix_world = Matrix.Translation((x, -z, 0)) @ Matrix.Rotation(a, 4, 'Z'); at[k] = 1
    G = lambda k, X, Z: put(k, X + ORIGIN[k][0], Z + ORIGIN[k][1])
    for k, X, Z in (('LM_BellMall', 1050, 0), ('LM_BellDeck', 1050, 0), ('LM_Kinder', 1236, 160), ('LM_KinderYard', 1236, 160), ('LM_ArcHall', 2040, 60), ('LM_ArcSkate', 2040, 60), ('LM_ArcShops', 2040, 60), ('LM_ArcOffice', 2040, 60), ('LM_ArcFront', 2040, 60), ('LM_Kiyohara', -856, -900), ('LM_KiyoTennis', -856, -900)): G(k, X, Z)
    put('LM_Pylon', 92, -196, math.pi); put('LM_Slide', 996, 28); put('LM_Swing', 985, 42); put('LM_Jungle', 1010, 42); put('LM_ArcSign', 2026, 46 + 0.0); put('LM_Bench', 2000, 20); put('LM_KiyoSign', 2990, -27, math.pi)
    for k, x in (('LM_KashiSign', 4000), ('LM_Pavilion', 4009), ('LM_Bench', 4015), ('LM_Slide', 4022), ('LM_Toilet', 4034)): put(k, x, 0)
    stage(None, (-0.45, 0.72, -0.5) if any('only=bell' in a for a in args()) else (-0.45, 0.72, 0.55))
    bpy.ops.mesh.primitive_plane_add(size=12000, location=(2000, 0, -0.02)); m = bpy.data.materials.new('_g'); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.12, 0.17, 0.07, 1); bpy.context.object.data.materials.append(m)
    c = bpy.data.objects.new('_cam', bpy.data.cameras.new('_cam')); bpy.context.scene.collection.objects.link(c); bpy.context.scene.camera = c; c.data.clip_end = 2000
    shot('lm_bell', (92, 7, -235), (25, 9, -120), 26); shot('lm_bell2', (38, 4, -190), (46, 11, -135), 30)
    shot('lm_kinder', (948, 9, 52), (992, 4, 8), 28); shot('lm_kinder2', (962, 1.7, 17), (984, 4.6, 0), 24)
    shot('lm_arc', (1990, 10, 82), (2040, 2, -10), 24); shot('lm_arcskate', (2050, 3.2, 62), (2078, 1.5, 20), 26); shot('lm_archall', (1960, 2.2, 56), (1935, 5, 0), 24); shot('lm_arcfront', (2030, 2.0, 66), (2022, 2.0, 40), 26)
    shot('lm_kiyo', (2975, 6, -48), (3000, 5, 90), 26); shot('lm_kashi', (4014, 3.5, 22), (4016, 1.2, 0), 26)
