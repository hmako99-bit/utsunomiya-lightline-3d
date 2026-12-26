"""沿線の反復プロップ（InstancedMesh 用）: -- pole | signal"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lrt_common import *

POLE, POLE2 = '#4a4038', '#5b5048'


# ---------------------------------------------------------------- 架線柱
def pole():
    """線路間のセンターポール。架線は y=5.03, z=±1.75（既存の架線と同じ位置）"""
    b = MB()
    b.box('LRT_Plain', (0, 0.10, 0), (0.46, 0.24, 0.46), '#a5a39c', bevel=0.03, skip='-y')
    b.cyl('LRT_Metal', (0, 0.22, 0), (0, 0.25, 0), 0.19, seg=12, col='#6b6158')
    for i in range(4):
        a = i * math.pi / 2 + math.pi / 4
        b.cyl('LRT_Metal', (math.cos(a) * 0.15, 0.25, math.sin(a) * 0.15), (math.cos(a) * 0.15, 0.30, math.sin(a) * 0.15), 0.018, seg=5, col='#aeb3b7', caps='1')
    b.tube('LRT_Metal', [(0, 0.25, 0), (0, 0.40, 0), (0, 3.2, 0), (0, 6.75, 0), (0, 6.84, 0)], [0.135, 0.120, 0.105, 0.082, 0.03], 12, POLE)
    b.cyl('LRT_Metal', (0, 1.10, 0), (0, 1.16, 0), 0.121, seg=12, col='#e0b012', caps='')
    b.cyl('LRT_Metal', (0, 5.62, 0), (0, 5.88, 0), 0.115, seg=12, col=POLE2)
    ins = [(0.018, 0), (0.05, 0.02), (0.022, 0.045), (0.05, 0.065), (0.022, 0.09), (0.05, 0.11), (0.018, 0.13)]
    for k in (1, -1):
        b.tube('LRT_Metal', [(0, 5.75, 0), (0, 5.78, k * 1.3), (0, 5.70, k * 2.55)], [0.055, 0.045, 0.028], 8, POLE)     # 弓なりの腕
        b.tube('LRT_Metal', [(0, 6.60, 0), (0, 5.742, k * 1.95)], 0.013, 5, POLE2, caps='')                                 # 吊り材
        b.lathe('LRT_Gloss', ins, 8, '#d8cdb8', Matrix.Translation((0, 5.74, k * 1.75)) @ Matrix.Rotation(math.pi, 4, 'X'))
        b.tube('LRT_Metal', [(0, 5.61, k * 1.75), (0, 5.08, k * 1.75)], 0.010, 5, '#6d7276')
        b.tube('LRT_Metal', [(0, 5.66, k * 2.42), (0, 5.36, k * 2.36), (0, 5.10, k * 1.78)], 0.014, 5, '#7a7f83')           # 曲線引き金具
        b.box('LRT_Metal', (0, 5.065, k * 1.75), (0.16, 0.05, 0.03), '#b07a3e', bevel=0.006)                              # イヤー
    b.obj_ = b.obj('Pole')
    c = MB()  # 照明アーム（併用軌道区間だけに付ける）
    for k in (1, -1):
        c.tube('LRT_Metal', [(0, 6.62, 0), (0, 6.86, k * 0.45), (0, 6.90, k * 1.55)], [0.04, 0.035, 0.022], 6, POLE)
        c.box('LRT_Metal', (0, 6.875, k * 1.15), (0.17, 0.045, 0.86), '#2f2b28', bevel=0.015)
        c.box('LRT_Lamp', (0, 6.848, k * 1.15), (0.12, 0.012, 0.74), '#ffffff', skip='+y')
    # 郊外・高架用：亜鉛めっきの銀色の柱に、まっすぐな鋼管の腕
    S, S2 = '#a9b1b5', '#8d969b'
    d = MB()
    d.box('LRT_Plain', (0, 0.10, 0), (0.52, 0.24, 0.52), '#b3b1a9', bevel=0.03, skip='-y')
    d.box('LRT_Metal', (0, 0.235, 0), (0.42, 0.03, 0.42), S2, bevel=0.004, skip='-y')
    d.tube('LRT_Metal', [(0, 0.25, 0), (0, 3.2, 0), (0, 6.95, 0)], [0.130, 0.118, 0.098], 12, S)
    d.cyl('LRT_Metal', (0, 6.95, 0), (0, 6.99, 0), 0.105, seg=12, col=S2, caps='1')
    d.cyl('LRT_Metal', (0, 5.50, 0), (0, 5.68, 0), 0.128, seg=12, col=S2)
    d.cyl('LRT_Metal', (0, 6.40, 0), (0, 6.52, 0), 0.118, seg=12, col=S2)
    for k in (1, -1):
        d.tube('LRT_Metal', [(0, 5.60, k * 0.1), (0, 5.60, k * 2.62)], 0.038, 8, S)
        d.tube('LRT_Metal', [(0, 6.46, k * 0.1), (0, 5.64, k * 2.05)], 0.016, 6, S2, caps='')
        d.lathe('LRT_Gloss', ins, 8, '#e4ded0', Matrix.Translation((0, 5.57, k * 1.75)) @ Matrix.Rotation(math.pi, 4, 'X'))
        d.tube('LRT_Metal', [(0, 5.44, k * 1.75), (0, 5.08, k * 1.75)], 0.010, 5, '#6d7276')
        d.tube('LRT_Metal', [(0, 5.57, k * 2.52), (0, 5.30, k * 2.46), (0, 5.10, k * 1.78)], 0.014, 5, S2)
        d.box('LRT_Metal', (0, 5.065, k * 1.75), (0.16, 0.05, 0.03), '#b07a3e', bevel=0.006)
    # 急カーブ用：線路の外側に立ち、長い腕で片側の架線を支える柱（車体の振れに当たらない）。腕は -z、碍子は z=-3.25
    side = []
    for name, C1, C2 in (('PoleSide', '#2c2623', '#231e1c'), ('PoleSideS', S, S2)):
        e = MB()
        e.box('LRT_Plain', (0, 0.10, 0), (0.46, 0.24, 0.46), '#a5a29a', bevel=0.03, skip='-y')
        e.tube('LRT_Metal', [(0, 0.20, 0), (0, 3.2, 0), (0, 6.75, 0)], [0.125, 0.112, 0.092], 12, C1)
        e.cyl('LRT_Metal', (0, 5.52, 0), (0, 5.70, 0), 0.125, seg=12, col=C2)
        e.tube('LRT_Metal', [(0, 5.62, -0.08), (0, 5.62, -3.62)], 0.040, 8, C1)
        e.tube('LRT_Metal', [(0, 6.60, -0.08), (0, 5.66, -2.75)], 0.017, 6, C2, caps='')
        e.lathe('LRT_Gloss', ins, 8, '#e4ded0', Matrix.Translation((0, 5.59, -3.25)) @ Matrix.Rotation(math.pi, 4, 'X'))
        e.tube('LRT_Metal', [(0, 5.46, -3.25), (0, 5.08, -3.25)], 0.010, 5, '#6d7276')
        e.box('LRT_Metal', (0, 5.065, -3.25), (0.16, 0.05, 0.03), '#b07a3e', bevel=0.006)
        side.append(e.obj(name))
    return [b.obj_, c.obj('PoleLamp'), d.obj('PoleS')] + side


# ---------------------------------------------------------------- 信号機
def hood(b, c, r, d, col):
    """灯器のひさし（上側3/4の薄い筒）。-x 向き"""
    n = 9
    A = [math.radians(-35 + 250 * i / n) for i in range(n + 1)]
    f = [(c[0], c[1] + math.sin(a) * r, c[2] + math.cos(a) * r) for a in A]
    g = [(c[0] - d * (0.55 + 0.45 * max(0, math.sin(a))), c[1] + math.sin(a) * r, c[2] + math.cos(a) * r) for a in A]
    for i in range(n):
        b.quad('LRT_Plain', [f[i], f[i + 1], g[i + 1], g[i]], col, two=True)


def signal():
    """RoadSignal: 横型3灯（青・黄・赤, レンズは x=-0.18 y=5.95 z=4.23/4.70/5.17）
       TramSignal: 縦型3灯＋黄矢印（レンズ x=-0.15 y=4.35/3.80/3.25、矢印 y=2.72）"""
    b = MB()
    b.cyl('LRT_Plain', (0, 0, 0), (0, 0.10, 0), 0.24, seg=12, col='#a5a39c', caps='1')
    b.tube('LRT_Metal', [(0, 0.08, 0), (0, 3.0, 0), (0, 6.75, 0)], [0.125, 0.11, 0.085], 10, POLE)
    b.ball('LRT_Metal', (0, 6.75, 0), 0.085, POLE, 8, 4)
    b.box('LRT_Metal', (-0.02, 1.35, 0.13), (0.22, 0.42, 0.14), '#b9bdbf', bevel=0.02)       # 制御箱
    b.tube('LRT_Metal', [(0, 6.05, 0), (0, 6.32, 1.2), (0, 6.36, 3.2), (0, 6.30, 5.42)], [0.065, 0.058, 0.048, 0.035], 8, POLE)
    for z in (4.32, 5.08):
        b.tube('LRT_Metal', [(0, 6.33, z), (-0.03, 6.17, z)], 0.018, 5, '#8b9094')
    b.box('LRT_Gloss', (-0.095, 5.95, 4.70), (0.13, 0.46, 1.48), '#dfe1e1', bevel=0.055)
    b.box('LRT_Plain', (-0.158, 5.95, 4.70), (0.012, 0.40, 1.42), '#1a1c1e', skip='+x')
    for z in (4.23, 4.70, 5.17):
        hood(b, (-0.165, 5.95, z), 0.195, 0.23, '#24272a')
    A = b.obj('RoadSignal')
    t = MB()
    t.cyl('LRT_Plain', (0, 0, 0), (0, 0.10, 0), 0.20, seg=12, col='#a5a39c', caps='1')
    t.tube('LRT_Metal', [(0, 0.08, 0), (0, 4.62, 0)], [0.09, 0.07], 10, POLE)
    t.ball('LRT_Metal', (0, 4.62, 0), 0.07, POLE, 8, 4)
    t.box('LRT_Metal', (0.0, 1.30, 0.10), (0.18, 0.34, 0.12), '#b9bdbf', bevel=0.015)
    t.box('LRT_Plain', (-0.055, 3.80, 0), (0.15, 1.74, 0.56), '#121417', bevel=0.05)
    t.box('LRT_Plain', (-0.132, 3.80, 0), (0.010, 1.80, 0.70), '#0b0c0e', bevel=0.004)        # 背面板
    for y in (4.35, 3.80, 3.25):
        hood(t, (-0.135, y, 0), 0.245, 0.24, '#1a1c1f')
    t.box('LRT_Plain', (-0.075, 2.68, 0), (0.14, 0.44, 0.44), '#121417', bevel=0.04)          # 黄矢印
    hood(t, (-0.142, 2.68, 0), 0.175, 0.18, '#1a1c1f')
    t.box('LRT_Plain', (-0.13, 2.32, 0), (0.016, 0.20, 0.52), '#f4f5f4', bevel=0.004)          # 「電車用」の札
    t.box('LRT_Plain', (-0.140, 2.32, 0), (0.006, 0.05, 0.40), '#1a3f8c')
    return [A, t.obj('TramSignal')]


def main():
    k = (args() or ['pole'])[0]
    reset()
    render = 'norender' not in args()
    if k == 'pole':
        O = pole(); bake_ao(O, 0.6, 0.3, ground=0.0); export('catenary_pole.glb', O)
        if render:
            stage()
            shot('pole_full', (7.5, 3.2, 7.0), (0, 3.6, 0), 38)
            shot('pole_head', (2.4, 5.2, 3.4), (0, 5.8, 0.6), 38)
    elif k == 'signal':
        O = signal(); bake_ao(O, 0.6, 0.3, ground=0.0); export('traffic_signal.glb', O)
        if render:
            O[1].location.y += 2.6
            stage()
            shot('signal_full', (-9.5, 3.0, 6.0), (0, 3.4, 1.4), 38)
            shot('signal_head', (-3.4, 5.4, 3.4), (0, 5.95, 4.6), 45)
            shot('signal_tram', (-3.4, 3.0, -1.2), (0, 3.5, -2.6), 42)


main()
