"""信号機（signals.glb）: 鬼怒通りなど併用軌道の右折分離信号と、専用軌道の鉄道信号

使い方: blender --background --factory-startup --python build_signals.py -- [norender]
灯器は手前（-x）を向く。光る面はゲーム側が下の位置へ重ねる（消灯時はここで作った暗いレンズが見える）。
  SigMast   歩道の柱＋腕＋車用の薄型LED灯器（青・黄・赤  y=5.72, z=4.354/4.90/5.446）＋矢印灯（← ↑ →  y=5.20, 同じ z）
  SigArmLRT 腕の延長＋軌道用灯器（赤 y=6.066 / 黄 5.52 / 黄矢印 4.974, z=9.35）
  SigLRT    停止線わきの軌道用灯器（赤 y=3.674 / 黄 3.18 / 黄矢印 2.686, z=0, 上下線の間に立つ細い柱）
  SigCross  交差道路用（青・黄・赤  y=5.30, z=2.054/2.60/3.146）
  SigRail   専用軌道の色灯式信号機（赤 y=4.432 / 黄 3.86 / 青 3.288, z=0）
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lrt_common import *

POLE, POLE2, ALU, ALU2, BLK = '#453f39', '#38332e', '#5d6265', '#4b5053', '#17191b'
LENS = {'g': '#0b2a22', 'y': '#33270a', 'r': '#350b0b', 'a': '#101315'}


def visor(b, c, r, d, col, n=11):
    """灯器のひさし：下を開けた短い筒。先端は斜めに切る"""
    A = [math.radians(-30 + 240 * i / n) for i in range(n + 1)]
    f = [(c[0], c[1] + math.sin(a) * r, c[2] + math.cos(a) * r) for a in A]
    g = [(c[0] - d * (0.45 + 0.55 * max(0, math.sin(a))), c[1] + math.sin(a) * r - 0.006, c[2] + math.cos(a) * r) for a in A]
    for i in range(n): b.quad('LRT_Plain', [f[i], f[i + 1], g[i + 1], g[i]], col, two=True)


def lens(b, c, r, hue):
    """くぼんだ縁と、わずかに膨らんだ暗いレンズ"""
    M = Matrix.Translation(Vector(c)) @ Matrix.Rotation(math.pi / 2, 4, 'Z')
    b.lathe('LRT_Plain', [(r * 1.17, 0.000), (r * 1.17, 0.010), (r * 1.04, 0.010), (r * 1.02, 0.001)], 18, '#0d0f10', M)
    b.lathe('LRT_Gloss', [(r * 1.02, 0.001), (r * 0.72, 0.008), (r * 0.36, 0.012), (1e-4, 0.013)], 18, LENS[hue], M)


def head(b, x, y, z, hues, r=0.195, pitch=0.546, axis='z', col=ALU, d=0.090, visd=0.19):
    """薄型の灯器。x は前面の位置"""
    n = len(hues); L = pitch * (n - 1) + r * 2 + 0.16; H = r * 2 + 0.11
    size = (d, H, L) if axis == 'z' else (d, L, H)
    b.box('LRT_Metal', (x + d / 2, y, z), size, col, bevel=0.022)
    b.box('LRT_Plain', (x - 0.002, y, z), (0.006, size[1] - 0.05, size[2] - 0.05), BLK, skip='+x')
    for i in range(n + 1):                                            # 背面の放熱リブと継ぎ目
        t = -L / 2 + L * i / n
        c = (x + d + 0.006, y, z + t * 0.94) if axis == 'z' else (x + d + 0.006, y + t * 0.94, z)
        b.box('LRT_Metal', c, (0.014, H * 0.8, 0.018) if axis == 'z' else (0.014, 0.018, H * 0.8), ALU2, skip='-x')
    for i, h in enumerate(hues):
        o = pitch * (i - (n - 1) / 2)
        c = (x - 0.004, y, z + o) if axis == 'z' else (x - 0.004, y - o, z)
        lens(b, c, r, h); visor(b, (x - 0.004, c[1], c[2]), r * 1.20, visd, '#34383b')


def clamp_(b, z, y0, y1, r=0.05):
    """腕に灯器を吊る金具：Uバンドと平鋼、ボルト"""
    b.cyl('LRT_Metal', (0, y1, z - 0.035), (0, y1, z + 0.035), r + 0.014, seg=10, col='#777d80')
    b.box('LRT_Metal', (-0.045, (y0 + y1) / 2, z), (0.012, y1 - y0 + 0.05, 0.055), '#6d7376', bevel=0.003)
    for e in (0.25, 0.75): b.cyl('LRT_Metal', (-0.050, y0 + (y1 - y0) * e, z), (-0.062, y0 + (y1 - y0) * e, z), 0.011, seg=6, col='#9a9fa1', caps='1')


def pole(b, H, r0, r1, boxed=True):
    b.box('LRT_Plain', (0, 0.05, 0), (0.62, 0.10, 0.62), '#8f8c85', bevel=0.02, skip='-y')
    b.cyl('LRT_Metal', (0, 0.10, 0), (0, 0.125, 0), r0 * 2.05, seg=14, col='#5e5852', caps='1')
    for i in range(6):
        a = i * math.pi / 3; x, z = math.cos(a) * r0 * 1.65, math.sin(a) * r0 * 1.65
        b.cyl('LRT_Metal', (x, 0.12, z), (x, 0.17, z), 0.016, seg=6, col='#8d8f90', caps='1')
        b.quad('LRT_Metal', [(math.cos(a + .5) * r0 * 0.98, 0.12, math.sin(a + .5) * r0 * 0.98), (math.cos(a + .5) * r0 * 1.8, 0.12, math.sin(a + .5) * r0 * 1.8), (math.cos(a + .5) * r0 * 0.98, 0.30, math.sin(a + .5) * r0 * 0.98)], POLE2, two=True)
    ys = [0.12, 0.5, 1.2, 2.4, 3.8, 5.2, H]
    ys = [y for y in ys if y < H] + [H]
    b.tube('LRT_Metal', [(0, y, 0) for y in ys], [r0 + (r1 - r0) * y / H for y in ys], 14, POLE)
    b.ball('LRT_Metal', (0, H, 0), (r1, r1 * 0.55, r1), POLE2, 12, 4)
    if boxed:
        b.box('LRT_Metal', (0.02, 1.62, r0 + 0.10), (0.26, 0.52, 0.17), '#a6a9a6', bevel=0.014)     # 制御箱
        b.box('LRT_Metal', (0.02, 1.90, r0 + 0.10), (0.30, 0.02, 0.21), '#8c908e', bevel=0.004)
        b.cyl('LRT_Metal', (-0.115, 1.62, r0 + 0.07), (-0.125, 1.62, r0 + 0.07), 0.018, seg=8, col='#5d6163')
        b.tube('LRT_Plain', [(0.05, 1.36, r0 + 0.08), (0.05, 0.9, r0 + 0.045), (0.05, 0.2, r0 + 0.05)], 0.017, 6, '#3a3734')
        b.cyl('LRT_Metal', (0, 2.62, 0), (0, 2.66, 0), r0 * 0.99, seg=14, col='#7a7f82', caps='')
        for y in (1.15, 2.15): b.box('LRT_Plain', (-r0 * 0.93, y, 0), (0.012, 0.22, 0.12), '#c9b24a' if y < 2 else '#d8d8d2')


def mast():
    b = MB(); pole(b, 6.85, 0.135, 0.095)
    b.cyl('LRT_Metal', (0, 6.12, 0), (0, 6.44, 0), 0.125, seg=14, col=POLE2)
    b.tube('LRT_Metal', [(0, 6.28, 0.06), (0, 6.36, 1.4), (0, 6.40, 3.4), (0, 6.40, 5.62)], [0.074, 0.066, 0.058, 0.052], 10, POLE)
    b.tube('LRT_Metal', [(0, 5.55, 0.08), (0, 6.33, 1.55)], 0.026, 7, POLE2, caps='')                    # 斜めの支え
    head(b, -0.14, 5.72, 4.90, 'gyr'); head(b, -0.14, 5.20, 4.90, 'aaa', visd=0.17)
    for z in (4.62, 5.18): clamp_(b, z, 5.92, 6.40, 0.055); b.box('LRT_Metal', (-0.04, 5.46, z), (0.014, 0.16, 0.05), '#6d7376')
    b.tube('LRT_Plain', [(0.04, 6.34, 4.2), (0.06, 6.10, 4.35), (0.0, 5.92, 4.52)], 0.012, 6, '#1d1f21', caps='')
    b.box('LRT_Plain', (-0.012, 5.72, 3.05), (0.020, 0.42, 1.90), '#e6e8e6', bevel=0.004)                   # 交差点名の板（文字はゲーム側）
    for z in (2.35, 3.75): clamp_(b, z, 5.86, 6.385, 0.060)
    return b.obj('SigMast')


def lrt_head(b, x, y, z, r, pitch, visd):
    head(b, x, y, z, 'rya', r, pitch, 'y', '#3a3e41', 0.085, visd)
    H = pitch * 2 + r * 2 + 0.16
    b.box('LRT_Plain', (x + 0.04, y - H / 2 - 0.105, z), (0.016, 0.155, r * 2 + 0.20), '#e9ebe8', bevel=0.003)
    b.box('LRT_Plain', (x + 0.030, y - H / 2 - 0.105, z), (0.006, 0.125, r * 2 + 0.165), '#1c3f86', skip='+x')


def arm_lrt():
    b = MB()
    b.tube('LRT_Metal', [(0, 6.40, 5.60), (0, 6.42, 7.4), (0, 6.44, 9.62)], [0.052, 0.046, 0.038], 10, POLE)
    b.cyl('LRT_Metal', (0, 6.40, 5.52), (0, 6.40, 5.72), 0.066, seg=12, col=POLE2)
    b.ball('LRT_Metal', (0, 6.44, 9.62), 0.038, POLE2, 8, 4)
    lrt_head(b, -0.14, 5.52, 9.35, 0.195, 0.546, 0.21)
    for y in (6.05, 5.10): b.box('LRT_Metal', (-0.035, y, 9.35), (0.06, 0.05, 0.10), '#6d7376', bevel=0.006)
    b.cyl('LRT_Metal', (0, 6.46, 9.35), (0, 4.72, 9.35), 0.024, seg=8, col='#777d80')
    b.cyl('LRT_Metal', (0, 6.44, 9.31), (0, 6.44, 9.39), 0.055, seg=10, col='#777d80')
    return b.obj('SigArmLRT')


def lrt_post():
    b = MB()
    b.box('LRT_Plain', (0, 0.06, 0), (0.40, 0.12, 0.34), '#8f8c85', bevel=0.02, skip='-y')
    b.cyl('LRT_Metal', (0, 0.12, 0), (0, 0.14, 0), 0.115, seg=12, col='#5e5852', caps='1')
    b.tube('LRT_Metal', [(0, 0.12, 0), (0, 0.6, 0), (0, 1.8, 0), (0, 3.95, 0)], [0.060, 0.057, 0.053, 0.048], 12, POLE)
    b.ball('LRT_Metal', (0, 3.95, 0), (0.048, 0.03, 0.048), POLE2, 10, 4)
    lrt_head(b, -0.17, 3.18, 0.0, 0.1755, 0.494, 0.19)
    for y in (3.52, 2.96): b.box('LRT_Metal', (-0.055, y, 0), (0.07, 0.05, 0.09), '#6d7376', bevel=0.005); b.cyl('LRT_Metal', (0, y - 0.03, 0), (0, y + 0.03, 0), 0.064, seg=12, col='#777d80')
    for y, c in ((0.95, '#d9b21c'), (1.10, '#1b1c1d'), (1.25, '#d9b21c')): b.cyl('LRT_Plain', (0, y - 0.075, 0), (0, y + 0.075, 0), 0.061, seg=12, col=c, caps='')
    b.tube('LRT_Plain', [(0.05, 2.9, 0.02), (0.062, 2.2, 0.01), (0.066, 0.2, 0.01)], 0.010, 5, '#26282a', caps='')
    return b.obj('SigLRT')


def cross():
    b = MB(); pole(b, 5.75, 0.105, 0.080, False)
    b.tube('LRT_Metal', [(0, 5.55, 0.04), (0, 5.72, 0.9), (0, 5.76, 3.22)], [0.052, 0.046, 0.038], 9, POLE)
    head(b, -0.14, 5.30, 2.60, 'gyr')
    for z in (2.32, 2.88): clamp_(b, z, 5.50, 5.76, 0.042)
    return b.obj('SigCross')


def rail():
    """専用軌道の色灯式：黒い背板、上から赤・黄・青、はしごと銘板つき"""
    b = MB(); G = '#8e9597'
    b.box('LRT_Plain', (0, 0.10, 0), (0.50, 0.20, 0.50), '#8f8c85', bevel=0.02, skip='-y')
    b.tube('LRT_Metal', [(0, 0.15, 0), (0, 1.5, 0), (0, 3.0, 0), (0, 4.75, 0)], [0.078, 0.076, 0.073, 0.070], 12, G)
    b.ball('LRT_Metal', (0, 4.75, 0), (0.07, 0.035, 0.07), G, 10, 4)
    n = 20; P = []
    for i in range(n):
        a = 2 * math.pi * i / n; P.append((-0.085, 3.86 + math.sin(a) * 0.44 + (0.55 if math.sin(a) > 0 else -0.55), math.cos(a) * 0.44))
    b.quad('LRT_Plain', P, '#0e1011', two=True)
    head(b, -0.17, 3.86, 0.0, 'ryg', 0.1755, 0.572, 'y', '#1a1c1e', 0.10, 0.29)
    for y in (4.2, 3.5): b.cyl('LRT_Metal', (0, y - 0.03, 0), (0, y + 0.03, 0), 0.088, seg=12, col='#6f7577'); b.box('LRT_Metal', (-0.05, y, 0), (0.06, 0.05, 0.10), '#6f7577')
    b.box('LRT_Plain', (-0.075, 2.72, 0), (0.012, 0.34, 0.24), '#e9ebe8', bevel=0.003)
    b.box('LRT_Plain', (-0.083, 2.72, 0), (0.006, 0.05, 0.16), '#1b1c1d', skip='+x')
    b.box('LRT_Metal', (0.03, 1.45, 0.17), (0.24, 0.42, 0.18), '#a6a9a6', bevel=0.012)
    for z in (0.14, 0.40): b.cyl('LRT_Metal', (0.16, 0.2, z - 0.27), (0.16, 3.4, z - 0.27), 0.012, seg=5, col=G)
    for i in range(10): b.cyl('LRT_Metal', (0.16, 0.45 + i * 0.31, -0.13), (0.16, 0.45 + i * 0.31, 0.13), 0.009, seg=5, col=G)
    return b.obj('SigRail')


def main():
    reset()
    O = [mast(), arm_lrt(), lrt_post(), cross(), rail()]
    for o in O: bake_ao([o], 0.62, 0.28, ground=0.0); weather([o], 0.30)
    export('signals.glb', O)
    if 'norender' in args(): return
    M, A, L, C, R = O
    # 点灯した姿の確認用レンズ（書き出しには入れない）：Aの段階＝車は赤＋青矢印、電車は黄矢印
    k = MB(); em = lambda n, c: MATS.__setitem__(n, (c, 0, 0.4, 7.0, 1, 0))
    em('_R', '#ff2a18'); em('_G', '#19e6a0'); em('_Y', '#ffb814')
    def disc(m, x, y, z, r): k.cyl(m, (x, y, z), (x - 0.004, y, z), r, seg=20, col='#ffffff', caps='1')
    def arrow(m, x, y, z, a, s):
        P = [(-.045, -.13), (.045, -.13), (.045, .02), (.12, .02), (0, .15), (-.12, .02), (-.045, .02)]
        for T in ([0, 1, 2, 6], [5, 3, 4]): k.quad(m, [(x, y + s * (P[i][1] * math.cos(a) - P[i][0] * math.sin(a)), z + s * (P[i][0] * math.cos(a) + P[i][1] * math.sin(a))) for i in T], '#ffffff', two=True)
    disc('_R', -0.165, 5.72, 5.32, 0.14); arrow('_G', -0.165, 5.27, 4.48, -math.pi / 2, 0.9); arrow('_G', -0.165, 5.27, 4.90, 0, 0.9)
    arrow('_Y', -0.165, 5.14, 9.35, 0, 0.95); em_o = k.obj('_lit')
    L.location.x -= 1.5; L.location.y -= 9.35; C.location.y += 4.5; R.location.y += 7.5
    stage()
    shot('sig_full', (-11.0, 2.2, 5.6), (0, 3.7, 4.9), 30)
    shot('sig_car', (-2.7, 4.9, 3.7), (-0.05, 5.55, 4.85), 48)
    shot('sig_lrt', (-3.0, 4.6, 8.2), (-0.1, 5.5, 9.3), 48)
    shot('sig_post', (-4.0, 2.6, 8.3), (-1.55, 3.1, 9.35), 50)
    shot('sig_cross_rail', (-6.0, 2.6, -3.0), (0, 3.6, -5.2), 32)


main()
