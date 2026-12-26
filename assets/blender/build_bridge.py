"""鬼怒川橋梁の部品 bridge_parts.glb: [norender] [noexport] [only=...]

Pier … 上へ向かって広がる壁式橋脚。原点=地面、天端 y=6.75（桁下）。x=線路方向, z=横方向
Rail … 高欄（縦桟の灰色の柵、長さ2.5m）。原点=地覆の天端
桁は線形に沿って曲がり高さも変わるため、ゲーム側で断面を押し出して作る。
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lrt_common import *

CON = '#c9c6bd'


def pier():
    b = MB()
    n = 7
    K = [(-1.6, 0.92, 2.30), (0.0, 0.92, 2.30), (0.9, 0.90, 2.28), (3.2, 0.88, 2.26), (4.6, 0.90, 2.42), (5.6, 0.98, 2.80), (6.35, 1.10, 3.22), (6.75, 1.14, 3.34)]
    def ring(y, hx, hz):
        P = []
        for s in (1, -1):                                   # 両端が丸い小判形
            for i in range(n + 1):
                a = -math.pi / 2 + math.pi * i / n
                P.append(Vector((math.sin(a) * hx * -s, y, s * (hz - hx * 0.75 + math.cos(a) * hx * 0.75))))
        return P
    R = [ring(*k) for k in K]
    def col(i, j):
        y = (K[i][0] + K[i + 1][0]) / 2
        return ('LRT_Plain', '#8f8c82' if y < 0.5 else '#b5b2a8' if y < 1.5 else CON)   # 裾は水あかで暗い
    b.loft(R, col, closed=True, flip=True)
    m = len(R[0])
    b.face([b.add(p) for p in R[-1]], 'LRT_Plain', CON)
    for y in (0.9, 3.2):
        r = ring(y, 0.925 if y < 2 else 0.892, 2.31 if y < 2 else 2.272)
        b.tube('LRT_Plain', r + [r[0]], 0.012, 4, '#9c998f', caps='')                    # 打ち継ぎ目
    for z in (-1.9, 1.9): b.box('LRT_Plain', (0, 6.83, z), (0.9, 0.18, 0.75), '#3c3e40', skip='-y+y')   # 支承
    b.box('LRT_Plain', (0, -0.6, 0), (3.4, 0.9, 6.4), '#a9a69c', bevel=0.05, skip='-y')
    return b.obj('Pier', angle=40)


def rail():
    b = MB()
    W, C = 2.5, '#8f989d'
    b.box('LRT_Metal', (-W / 2 + 0.05, 0.52, 0), (0.09, 1.04, 0.07), C, bevel=0.008, skip='-y')
    b.box('LRT_Metal', (0, 1.07, 0), (W, 0.06, 0.075), '#a7b0b5', bevel=0.012, skip='-x+x')
    for y in (0.13, 0.94): b.box('LRT_Metal', (0, y, 0), (W, 0.035, 0.035), C, skip='-x+x')
    for i in range(16): b.box('LRT_Metal', (-W / 2 + 0.05 + (i + 1) * W / 17, 0.535, 0), (0.018, 0.78, 0.018), C, skip='-y+y')
    return b.obj('Rail')


reset()
O = [pier(), rail()]
bake_ao(O[:1], 0.6, 1.2, ground=-0.4); bake_ao(O[1:], 0.4, 0.25)
export('bridge_parts.glb', O)
if 'norender' not in args():
    O[1].location.x = 4
    stage()
    shot('bridge_pier', (8, 3.0, 9), (0.6, 3.2, 0), 34)
