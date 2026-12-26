"""停留場 station_shelter.glb

Shelter   … 標準停留場の上屋（長さ11m。2連で並べる）。東宿郷・ゆいの杜東などの実物写真に合わせた
ShelterE  … 宇都宮駅東口の銀色の大屋根（長さ12m。3連）
Kiosk     … 券売機・ICリーダー・ご利用方法の柱
Pylon     … LIGHTLINE の塔型サインと上屋端の枠
Fence / FenceLow … ホームの車道側に立つ黒い柵（長さ2.5m）。Low は遠景用
原点＝ホーム中心線上のレール面高さ、-z=線路側、+z=車道側。ホーム床は y=0.32。
使い方: blender --background --factory-startup --python build_station.py -- [norender] [noexport] [only=...]
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lrt_common import *

BLK, STEEL, YEL = '#26272a', '#2f3134', '#f2ab00'
WOOD = ['#8c4f2f', '#83492b', '#965636', '#7b4428']
STONE = ['#b9b7b0', '#aeaca5']
F = 0.32
L = 11.0
PX = (-4.125, -1.375, 1.375, 4.125)


def lean_bar(b, x0, x1, z):
    """腰を預ける2段の木のバー（鋳物の支柱つき）"""
    for y, dz in ((F + 0.86, 0.02), (F + 0.66, -0.10)):
        b.box('LRT_Plain', ((x0 + x1) / 2, y, z + dz), (x1 - x0, 0.055, 0.075), WOOD[0], bevel=0.014)
    n = max(2, round((x1 - x0) / 1.3) + 1)
    for i in range(n):
        x = x0 + 0.10 + (x1 - x0 - 0.20) * i / (n - 1)
        b.tube('LRT_Metal', [(x, F, z + 0.10), (x, F + 0.42, z + 0.10), (x, F + 0.64, z - 0.04), (x, F + 0.92, z + 0.055)], [0.036, 0.030, 0.026, 0.020], 7, '#53585c')
        b.cyl('LRT_Metal', (x, F, z + 0.10), (x, F + 0.014, z + 0.10), 0.075, seg=10, col='#8b9094', caps='1')


def bench(b, x, z, w=1.5):
    """石の台に木の座面を載せたベンチ"""
    b.box('LRT_Plain', (x, F + 0.19, z), (w, 0.38, 0.40), STONE[0], bevel=0.012, skip='-y')
    for i in range(4):
        b.box('LRT_Plain', (x, F + 0.405, z - 0.156 + i * 0.104), (w + 0.02, 0.045, 0.088), WOOD[i % 4], bevel=0.008, skip='-y')


def shelter():
    b = MB()
    zb = 0.98                                                                    # 柱とガラスの列
    for x in PX:
        b.box('LRT_Metal', (x, F + 1.42, zb), (0.10, 2.84, 0.17), BLK, bevel=0.006, skip='-y')
        b.box('LRT_Metal', (x, F + 0.010, zb), (0.24, 0.020, 0.30), '#3d4043', bevel=0.004, skip='-y')
        b.box('LRT_Metal', (x, 3.05, -0.02), (0.07, 0.13, 2.02), BLK, skip='+y')   # 片持ちの腕
    for z in (-1.06, zb):                                                        # 桁
        b.box('LRT_Metal', (0, 3.06, z), (L, 0.15, 0.08), BLK, skip='-x+x')
    # 水平の薄い屋根。小口は黒、上面は明るい鋼板
    b.box('LRT_Metal', (0, 3.185, -0.03), (L, 0.10, 2.36), BLK, skip='-x+x+y')
    b.quad('LRT_Plain', [(-L / 2, 3.236, 1.15), (L / 2, 3.236, 1.15), (L / 2, 3.236, -1.21), (-L / 2, 3.236, -1.21)], '#c9cdd0')
    for i in range(1, 8): b.box('LRT_Plain', (-L / 2 + L * i / 8, 3.246, -0.03), (0.03, 0.02, 2.30), '#aeb3b7', skip='-y')
    # 軒裏：線路に直交する木のルーバー
    n = 54
    for i in range(n):
        x = -L / 2 + L * (i + 0.5) / n
        if min(abs(x - p) for p in PX) < 0.07: continue
        b.box('LRT_Plain', (x, 3.045, -0.04), (0.085, 0.045, 1.94), WOOD[(i * 7) % 4], skip='+y-z+z')
    b.quad('LRT_Plain', [(-L / 2, 3.13, -1.05), (L / 2, 3.13, -1.05), (L / 2, 3.13, 0.95), (-L / 2, 3.13, 0.95)], '#1a1412')
    b.box('LRT_Lamp', (0, 3.012, 0.62), (L - 0.4, 0.016, 0.055), '#ffffff', skip='+y')
    b.box('LRT_Metal', (0, 3.030, 0.62), (L - 0.3, 0.03, 0.10), '#1d1e20', skip='+y')
    # ガラスの背壁
    for x0, x1 in zip(PX, PX[1:]):
        a, c = x0 + 0.05, x1 - 0.05
        b.quad('LRT_Pane', [(a, F + 0.10, zb), (c, F + 0.10, zb), (c, 2.33, zb), (a, 2.33, zb)], '#ffffff', two=True)
        for y in (F + 0.08, 2.35, 2.82): b.box('LRT_Metal', ((a + c) / 2, y, zb), (c - a, 0.045, 0.06), STEEL, skip='-x+x')
        for i in (0.10, 0.90): b.box('LRT_Plain', ((a + c) / 2, 1.42 + (i - 0.1) * 0.06, zb - 0.004), (c - a, 0.022, 0.004), '#e8ecee', skip='-x+x')
        b.box('LRT_Plain', ((a + c) / 2, 2.585, zb + 0.03), (c - a, 0.42, 0.03), '#17181a', skip='-x+x')      # 駅名帯の下地（文字はゲーム側）
    lean_bar(b, -3.95, -1.55, 0.72); lean_bar(b, 1.55, 3.95, 0.72)
    bench(b, -0.62, 0.62, 0.95); bench(b, 0.62, 0.62, 0.95)
    # つり下げの発車案内
    for x in (0.0,):
        b.box('LRT_Gloss', (x, 2.60, -0.30), (0.14, 0.36, 1.50), '#101113', bevel=0.010)
        for z in (-0.85, 0.25): b.cyl('LRT_Metal', (x, 2.78, z), (x, 3.04, z), 0.018, seg=6, col=BLK, caps='')
    b.box('LRT_Plain', (3.4, 2.93, -0.62), (0.16, 0.08, 0.08), '#e6e8e8', bevel=0.015)
    b.cyl('LRT_Plain', (-3.4, 3.00, -0.5), (-3.4, 2.93, -0.5), 0.08, 0.10, 10, '#d9dcdc')
    return b.obj('Shelter')


def shelter_e():
    """宇都宮駅東口：丸柱と、折れ面パネルの銀色の軒裏"""
    b = MB()
    W = 12.0
    SIL, SIL2 = '#d3d7da', '#bcc2c6'
    for x in (-3.0, 3.0):
        b.cyl('LRT_Metal', (x, F, 0.72), (x, 3.55, 0.72), 0.115, 0.105, 18, SIL2, caps='')
        b.cyl('LRT_Metal', (x, F, 0.72), (x, F + 0.02, 0.72), 0.19, seg=18, col='#8d9398', caps='1')
        b.box('LRT_Plain', (x, 1.72, 0.606), (0.13, 0.50, 0.01), YEL)
    # 屋根：線路側へ上がる大きな板。軒裏は折れ面
    pr = [(1.75, 3.42), (1.75, 3.74), (-1.62, 4.02), (-1.70, 3.98), (-1.66, 3.86), (-0.55, 3.52), (0.60, 3.40)]
    n = 6
    X = [-W / 2 + W * i / n for i in range(n + 1)]
    C = ['#8d9499', '#dfe3e5', SIL, SIL, SIL, '#c6cbce', SIL2]
    b.loft([[(x, y, z) for z, y in pr] for x in X], lambda i, j: ('LRT_Metal' if j in (0, 2, 3) else 'LRT_Plain', C[j]), closed=True, smooth=False, flip=True)
    for x, s in ((-W / 2, -1), (W / 2, 1)):
        P = [(x, y, z) for z, y in pr]
        b.face([b.add(p) for p in (P if s < 0 else P[::-1])], 'LRT_Metal', '#a9b0b5')
    for x in X[1:-1]:                                                            # パネルの目地
        for (z0, y0), (z1, y1) in zip(pr[4:], pr[5:] + pr[:1]):
            b.quad('LRT_Plain', [(x - 0.008, y0 - 0.003, z0), (x + 0.008, y0 - 0.003, z0), (x + 0.008, y1 - 0.003, z1), (x - 0.008, y1 - 0.003, z1)], '#7f868b', two=True)
    for x in X: b.box('LRT_Metal', (x, 3.915, 0.05), (0.09, 0.10, 3.30), '#b3b9bd', rot=rotX(0.083), skip='-y')   # 屋上の骨組み
    for z, y in ((-1.0, 4.03), (0.2, 3.93), (1.2, 3.85)): b.box('LRT_Metal', (0, y + 0.06, z), (W, 0.07, 0.07), '#aab1b6', skip='-x+x')
    b.box('LRT_Lamp', (0, 3.445, 0.02), (W - 0.6, 0.012, 0.07), '#ffffff', rot=rotX(0.104), skip='+y')
    # 黒い案内板と黄色い帯、石のベンチ
    for x in (-0.05,):
        b.box('LRT_Gloss', (x, F + 1.32, 1.05), (3.30, 2.40, 0.16), '#141517', bevel=0.012)
        b.box('LRT_Plain', (x, F + 2.03, 0.963), (3.30, 0.13, 0.010), YEL)
        b.quad('LRT_Info', [(x + 1.50, F + 0.82, 0.962), (x - 1.50, F + 0.82, 0.962), (x - 1.50, F + 1.92, 0.962), (x + 1.50, F + 1.92, 0.962)], '#ffffff', [(0, 0), (1, 0), (1, 1), (0, 1)])
        # 広場側（裏面）にも帯と案内図
        b.box('LRT_Plain', (x, F + 2.03, 1.137), (3.30, 0.13, 0.010), YEL)
        b.quad('LRT_Info', [(x - 1.50, F + 0.82, 1.138), (x + 1.50, F + 0.82, 1.138), (x + 1.50, F + 1.92, 1.138), (x - 1.50, F + 1.92, 1.138)], '#ffffff', [(0, 0), (1, 0), (1, 1), (0, 1)])
        for i in range(3): bench(b, x - 1.02 + i * 1.02, 0.70, 0.92)
    lean_bar(b, -5.6, -3.4, 0.86)
    # つり下げの発車案内
    b.box('LRT_Gloss', (0.0, 2.72, -0.55), (0.14, 0.36, 1.50), '#101113', bevel=0.010)
    for z in (-1.10, 0.0): b.cyl('LRT_Metal', (0.0, 2.90, z), (0.0, 3.58, z), 0.018, seg=6, col=SIL2, caps='')
    return b.obj('ShelterE')


def kiosk():
    """券売機・ICカードリーダー・ご利用方法の柱"""
    b = MB()
    b.box('LRT_Plain', (0, F + 0.05, 0.62), (0.78, 0.10, 0.52), '#3a3d40', bevel=0.01, skip='-y')
    b.box('LRT_Gloss', (0, F + 0.90, 0.64), (0.74, 1.62, 0.46), '#1c1e21', bevel=0.030, skip='-y')
    b.box('LRT_Gloss', (0, F + 1.63, 0.405), (0.70, 0.12, 0.02), YEL, bevel=0.006)
    b.quad('LRT_Meter', [(0.27, F + 1.10, 0.405), (-0.27, F + 1.10, 0.405), (-0.27, F + 1.48, 0.405), (0.27, F + 1.48, 0.405)], '#ffffff', [(0.36, 0.1), (0.64, 0.1), (0.64, 0.9), (0.36, 0.9)])
    b.box('LRT_Metal', (0, F + 1.02, 0.40), (0.60, 0.04, 0.04), '#9aa0a5', bevel=0.006)
    for x, w, c in ((-0.18, 0.16, '#0b0c0d'), (0.06, 0.10, '#2f6fae'), (0.22, 0.10, '#0b0c0d')):
        b.box('LRT_Plain', (x, F + 0.90, 0.405), (w, 0.09, 0.012), c, bevel=0.003)
    b.box('LRT_Plain', (0, F + 0.50, 0.402), (0.44, 0.20, 0.014), '#0a0b0c', bevel=0.004)
    for x, c in ((-1.15, YEL), (-1.62, '#2a7fc0')):
        b.box('LRT_Metal', (x, F + 0.012, 0.55), (0.26, 0.024, 0.26), '#50555a', bevel=0.006, skip='-y')
        b.box('LRT_Gloss', (x, F + 0.50, 0.56), (0.13, 0.98, 0.10), '#2a2d31', bevel=0.025)
        b.box('LRT_Gloss', (x, F + 1.06, 0.53), (0.25, 0.30, 0.10), c, bevel=0.03, rot=rotX(0.45))
        b.box('LRT_Plain', (x, F + 1.085, 0.478), (0.18, 0.18, 0.014), '#101317', bevel=0.004, rot=rotX(0.45))
        b.box('LRT_Lamp', (x, F + 1.090, 0.468), (0.11, 0.11, 0.008), '#7fd0ff', rot=rotX(0.45))
    # 「ご利用方法」の黒い柱：白い文字組みを細い帯で表す
    x = 1.25
    b.box('LRT_Gloss', (x, F + 0.98, 0.80), (0.48, 1.90, 0.10), '#17181b', bevel=0.012, skip='-y')
    r = random.Random(4)
    for y, w, c in ((1.78, 0.30, '#f2f4f4'), (1.70, 0.22, '#c9ced2')): b.box('LRT_Plain', (x + (0.36 - w) / 2, F + y, 0.747), (w, 0.028, 0.003), c)
    for j, y in enumerate((1.52, 1.12, 0.72)):
        b.box('LRT_Plain', (x + 0.12, F + y - 0.02, 0.747), (0.12, 0.12, 0.003), ('#e9ecec', '#e9ecec', '#d2362c')[j])
        for i in range(6):
            w = 0.18 + r.random() * 0.14
            b.box('LRT_Plain', (x + 0.18 - w / 2 , F + y - 0.12 - i * 0.032, 0.747), (w, 0.011, 0.003), '#d5dadc')
    return b.obj('Kiosk')


def pylon():
    """上屋の端に立つ塔型サイン（ロゴはゲーム側で貼る）と、番線案内の枠。原点=上屋の端、x+ が外側"""
    b = MB()
    b.box('LRT_Metal', (0.10, F + 1.45, 0.98), (0.12, 2.90, 0.22), BLK, bevel=0.006, skip='-y')
    b.box('LRT_Gloss', (0.10, 3.62, 0.72), (0.14, 1.00, 0.70), '#1a1b1d', bevel=0.010)
    b.box('LRT_Gloss', (0.06, 2.82, -0.05), (0.12, 0.36, 2.10), '#17181a', bevel=0.008)
    return b.obj('Pylon')


def fence(low=False):
    b = MB()
    W, T, y0 = 2.5, '#26282b', 0.12
    b.box('LRT_Plain', (0, 0.07, 0.0), (W, 0.14, 0.18), '#b4b2ab', skip='-y-x+x')
    if low:
        for y in (0.30, 1.06): b.box('LRT_Plain', (0, y, 0), (W, 0.045, 0.045), T, skip='-x+x')
        for i in range(5): b.box('LRT_Plain', (-W / 2 + (i + 0.5) * W / 5, 0.68, 0), (0.05, 0.74, 0.03), T, skip='-y+y')
        return b.obj('FenceLow')
    b.box('LRT_Metal', (-W / 2 + 0.04, 0.62, 0), (0.07, 1.00, 0.07), T, bevel=0.006, skip='-y')
    b.box('LRT_Metal', (0, 1.08, 0), (W, 0.055, 0.060), T, bevel=0.010, skip='-x+x')
    for y in (0.30, 0.96): b.box('LRT_Metal', (0, y, 0), (W, 0.035, 0.035), T, skip='-x+x')
    for i in range(17):
        x = -W / 2 + 0.04 + (i + 1) * (W) / 18
        b.box('LRT_Metal', (x, 0.63, 0), (0.018, 0.64, 0.018), T, skip='-y+y')
    return b.obj('Fence')


reset()
O = [shelter(), shelter_e(), kiosk(), pylon(), fence(), fence(True)]
for o in O[:4]: bake_ao([o], 0.7, 0.55, ground=F)
for o in O[4:]: bake_ao([o], 0.5, 0.3, ground=0)
export('station_shelter.glb', O)
if 'norender' not in args():
    S, E, K, P, N, NL = O
    K.location.x += 2.9; P.location.x += 5.5
    N.location.x -= 8; E.location.x = 20; NL.location.x = -11
    stage(ground=F)
    shot('station_iso', (-8.5, 2.6, -6.5), (0, 1.8, 0.4), 34)
    shot('station_close', (-3.2, 1.95, -1.0), (1.8, 1.6, 0.8), 26)
    shot('station_east', (11.5, 2.4, -7.0), (20, 2.1, 0.4), 34)
    shot('station_fence', (-6.8, 1.4, -2.4), (-8.6, 0.7, 0.0), 34)
