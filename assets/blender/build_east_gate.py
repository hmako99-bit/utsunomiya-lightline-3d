"""宇都宮駅東口〜東西連絡スロープの街並み部品 → assets/models/east_gate.glb

  EG_Glass / EG_Noise  スロープ側壁の上のガラス手すり・防音パネル（2.5m、x=線路方向、y=0 が笠木の上）
  EG_Rib               側壁のコンクリートの付け柱（高さ 1m に作り、縦に伸ばして使う。外側が +z）
  EG_Shop_*            1階の路面店（幅 6m、正面 +z、z=0 が壁）    EG_Blade_*  縦型袖看板（z=0 が壁、+z へ張り出す）
  EG_Bridge            歩行者デッキ（長さ 18m、x 方向、y=0 が床）   EG_Bikes / EG_Rack  自転車3台・駐輪場の上屋
  EG_Bench / EG_Bollard  ベンチ・足元灯
blender -b --factory-startup --python build_east_gate.py -- norender
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from facade_kit import *

def mix(a, b, t): t = max(0, min(1, t)); return tuple(p + (q - p) * t for p, q in zip(lin(a) if isinstance(a, str) else a, lin(b) if isinstance(b, str) else b))


DK, STL, CON = '#33363a', '#aeb4b7', '#c4c0b6'


def glass_rail():
    b = HB()
    for x in (-1.23, 0.0): b.bx(METAL, (x - 0.025, 0, -0.03), (x + 0.025, 1.18, 0.03), STL, '-y')
    b.bx(METAL, (-1.25, 1.18, -0.045), (1.25, 1.23, 0.045), '#c9ced0'); b.bx(METAL, (-1.25, 0.03, -0.025), (1.25, 0.08, 0.025), STL)
    for a, c in ((-1.19, -0.04), (0.04, 1.21)): b.quad('LRT_Pane', [(a, 0.10, 0), (c, 0.10, 0), (c, 1.16, 0), (a, 1.16, 0)], '#e4f0ee', None, True)
    return b.obj('EG_Glass')


def noise():
    """防音パネル：下は吸音ルーバー、上は半透明の帯"""
    b = HB(); b.bx(METAL, (-1.25, 0, -0.07), (-1.17, 1.85, 0.07), '#8d9498', '-y')
    b.bx(METAL, (-1.17, 0.02, -0.04), (1.25, 1.18, 0.04), '#c8cbc6', '')
    for s in (1, -1):
        for i in range(7): y = 0.10 + i * 0.15; q = [(-1.15, y, s * 0.043), (1.23, y, s * 0.043), (1.23, y + 0.06, s * 0.043), (-1.15, y + 0.06, s * 0.043)]; b.q(FREE, q if s > 0 else q[::-1], '#7d827f')
    b.quad('LRT_Pane', [(-1.17, 1.20, 0), (1.25, 1.20, 0), (1.25, 1.80, 0), (-1.17, 1.80, 0)], '#dcebea', None, True); b.bx(METAL, (-1.25, 1.80, -0.05), (1.25, 1.86, 0.05), '#aeb4b7')
    return b.obj('EG_Noise')


def rib():
    b = HB(); b.bx(FREE, (-0.22, 0, -0.02), (0.22, 1, 0.13), '#cdc9be', '-z'); [b.q(FREE, [(e - 0.012, 0, 0.004), (e + 0.012, 0, 0.004), (e + 0.012, 1, 0.004), (e - 0.012, 1, 0.004)], '#77736a') for e in (-1.5, 1.5, 3.0)]
    return b.obj('EG_Rib')


def shop(name, sign, col, ink, st):
    """路面店：ガラスの正面、奥行きのある店内、庇、欄間看板、店先の小物"""
    b = HB(); r = random.Random(st + 3); f = Face((-3, 0, 0.0), (1, 0, 0), (0, 0, 1)); W = 6.0; D = 0.62
    WALL = ['#6d4c33', '#e7dcc7', '#eef0ee', '#3a2620'][st]; FR = ['#2e2620', '#5d4634', '#8f979a', '#21180f'][st]
    for a, c in ((0, 0.28), (W - 0.28, W)): fbox(b, f, FREE, a, c, 0, 4.5, 0, D, WALL)
    fbox(b, f, FREE, 0.28, W - 0.28, 3.25, 4.5, 0, D, WALL, 'lr')
    b.q(FREE, [f(0.28, 0.06, 0.03), f(W - 0.28, 0.06, 0.03), f(W - 0.28, 3.25, 0.03), f(0.28, 3.25, 0.03)], ['#8c6844', '#d6b78a', '#e9ecec', '#7c4a30'][st])
    b.quad('LRT_Lamp', [f(0.28, 2.9, 0.05), f(W - 0.28, 2.9, 0.05), f(W - 0.28, 3.2, 0.05), f(0.28, 3.2, 0.05)], ['#ffd9a0', '#ffe2b0', '#ffffff', '#ffc98a'][st])
    for j in range(3): fbox(b, f, FREE, 0.5, 3.6, 0.55 + j * 0.62, 0.60 + j * 0.62, 0.03, 0.40, FR, 'b')   # 棚と商品
    for i in range(27):
        j = i % 3; u = 0.62 + (i // 3) * 0.335; h = r.uniform(.14, .36); fbox(b, f, FREE, u, u + r.uniform(.16, .27), 0.60 + j * 0.62, 0.60 + j * 0.62 + h, 0.05, 0.33, mix(['#d9a566', '#c98a4a', '#4f9ac0', '#c4452f'][st], ['#7d5736', '#f0d9ae', '#e65a4a', '#e8c27a'][st], r.random()), 'b')
    fbox(b, f, FREE, 0.28, 3.75, 0.0, 0.42, 0.03, D - 0.04, WALL, 'lr')
    window(b, f, (0.28, 3.75, 0.42, 3.25), 0.08, WALL, FR, mull=(0.5,), trans=(0.80,), o=D, t=FREE, glass=False); window(b, f, (3.85, W - 0.28, 0.03, 3.25), 0.08, WALL, FR, mull=(0.5,), trans=(0.72,), o=D, t=FREE, glass=False)
    b.quad('LRT_Pane', [f(0.33, 0.45, D - 0.07), f(W - 0.33, 0.45, D - 0.07), f(W - 0.33, 3.2, D - 0.07), f(0.33, 3.2, D - 0.07)], '#dfe9ea'); [fbox(b, f, METAL, u, u + 0.03, 0.9, 1.5, D - 0.05, D + 0.02, '#c9ced0') for u in (4.68, 4.90)]
    fbox(b, f, FREE, 0.15, W - 0.15, 3.45, 4.25, D, D + 0.10, col); text(b, f, sign, W / 2, 3.86, 0.50, ink, D + 0.105, 0.03, width=W - 0.9)
    if st == 2:
        for i, c in enumerate(('#2f7f4a', '#ffffff', '#d9782a')): fbox(b, f, FREE, 0.15, W - 0.15, 3.30 + i * 0.05, 3.35 + i * 0.05, D, D + 0.11, c)
    else:                                                                                                  # 布の庇
        for i in range(12):
            a, c = 0.2 + i * (W - 0.4) / 12, 0.2 + (i + 1) * (W - 0.4) / 12; k = mix(col, '#f3ead8', 0.85 * (i % 2)); P = [f(a, 2.95, D + 1.15), f(c, 2.95, D + 1.15), f(c, 3.42, D + 0.02), f(a, 3.42, D + 0.02)]; b.q(FREE, P, k); b.q(FREE, [p - Vector((0, 0.012, 0)) for p in P[::-1]], mix(k, '#4a4038', 0.35)); b.q(FREE, [f(a, 2.76, D + 1.15), f(c, 2.76, D + 1.15), f(c, 2.95, D + 1.15), f(a, 2.95, D + 1.15)], k)
    fbox(b, f, FREE, 3.1, 3.65, 0.0, 0.95, D + 0.35, D + 0.41, '#2b2723', 'b'); fbox(b, f, FREE, 3.16, 3.59, 0.18, 0.88, D + 0.41, D + 0.415, '#e9e2cd', 'lrtb')
    for u in (0.55, 5.45): b.cyl('LRT_HWall', f(u, 0, D + 0.4), f(u, 0.42, D + 0.4), 0.17, 0.22, 8, '#9a8a78', '1'); b.ball('LRT_HWall', f(u, 0.72, D + 0.4), (0.30, 0.36, 0.30), '#4e6b33', 7, 5)
    if st in (0, 3): b.cyl('LRT_HWall', f(1.7, 0.70, D + 0.95), f(1.7, 0.74, D + 0.95), 0.34, 0.34, 12, '#8a6443'); b.cyl('LRT_HWall', f(1.7, 0, D + 0.95), f(1.7, 0.70, D + 0.95), 0.03, 0.03, 6, DK); [b.bx(FREE, f(1.7 + e - 0.19, 0.40, D + 0.76), f(1.7 + e + 0.19, 0.45, D + 1.14), '#5d4634') or [b.bx(METAL, f(1.7 + e + i - 0.015, 0, D + 0.80), f(1.7 + e + i + 0.015, 0.40, D + 1.10), DK) for i in (-.15, .15)] for e in (-0.72, 0.72)]
    return b.obj(name)


def blade(name, s, col, ink):
    """縦型の袖看板（下端 y=5.2）。両面に縦書き"""
    b = HB(); h = 0.86 * len(s) + 0.5; b.bx(METAL, (-0.13, 5.2, 0.28), (0.13, 5.2 + h, 1.32), col, '', 0.02)
    for y in (5.5, 5.2 + h - 0.3): b.bx(METAL, (-0.05, y, 0), (0.05, y + 0.08, 0.3), DK, '-z+z')
    for k in (1, -1):
        f = Face((k * 0.13, 0, 1.32 if k > 0 else 0.28), (0, 0, -k), (k, 0, 0)); rect(b, f, FREE, 0.05, 0.99, 5.27, 5.13 + h, 0.004, col)
        for i, c in enumerate(s): text(b, f, c, 0.52, 5.2 + h - 0.68 - i * 0.86, 0.70, ink, 0.012)
    return b.obj(name)


def bridge():
    """歩行者デッキ：白い箱桁、木目の床、ガラス手すり、足元灯"""
    b = HB(); L = 9.0; W = 2.1
    b.bx(FREE, (-L, -0.75, -W), (L, -0.04, W), '#e3e0d8', '-x+x'); b.bx(METAL, (-L, -0.30, -W - 0.06), (L, 0.10, -W), '#f0eee8', '-x+x'); b.bx(METAL, (-L, -0.30, W), (L, 0.10, W + 0.06), '#f0eee8', '-x+x')
    for i in range(14): z = -W + i * 0.3; b.q(FREE, [(-L, 0, z + 0.29), (L, 0, z + 0.29), (L, 0, z + 0.01), (-L, 0, z + 0.01)], mix('#a98a68', '#8d7053', (i * 7 % 5) / 5))
    for k in (-1, 1):
        z = k * (W - 0.02); b.bx(METAL, (-L, 1.12, z - 0.035), (L, 1.17, z + 0.035), '#c9ced0'); [b.bx(METAL, (x - 0.025, 0, z - 0.025), (x + 0.025, 1.12, z + 0.025), STL, '-y') for x in (-9 + 1.5 * i for i in range(13))]
        b.quad('LRT_Pane', [(-L, 0.08, z), (L, 0.08, z), (L, 1.10, z), (-L, 1.10, z)], '#e4f0ee', None, True); q = [(-L, 0.02, z - k * 0.05), (L, 0.02, z - k * 0.05), (L, 0.07, z - k * 0.05), (-L, 0.07, z - k * 0.05)]; b.quad('LRT_Lamp', q[::-1] if k > 0 else q, '#ffe0ac')
        for x in (-8.6, 8.6): b.cyl('LRT_HWall', (x, -6.0, k * 1.5), (x, -0.7, k * 1.5), 0.17, 0.17, 10, '#e6e3dc', '')
    b.quad('LRT_Lamp', [(-L + 1, -0.76, -0.1), (L - 1, -0.76, -0.1), (L - 1, -0.76, 0.1), (-L + 1, -0.76, 0.1)], '#ffe0ac')
    return b.obj('EG_Bridge')


def bike(b, x, z, col, a=0.0):
    R = Matrix.Rotation(a, 3, 'Y'); T = lambda p: tuple(R @ Vector(p) + Vector((x, 0, z))); tb = lambda P, r, c, n=4: b.tubeh(METAL, [T(p) for p in P], r, n, c, '')
    for u in (-0.53, 0.53):
        ring = [(u + math.cos(i * math.pi / 7) * 0.32, 0.335 + math.sin(i * math.pi / 7) * 0.32, 0) for i in range(15)]; tb(ring, 0.018, '#26282a', 4)
        for i in range(4): c, s = math.cos(i * 0.785 + 0.3) * 0.31, math.sin(i * 0.785 + 0.3) * 0.31; tb([(u - c, 0.335 - s, 0), (u + c, 0.335 + s, 0)], 0.004, '#c5c9cc', 3)
        tb([(u + math.cos(q) * 0.36, 0.335 + math.sin(q) * 0.36, 0) for q in (0.5, 1.1, 1.7, 2.4, 2.9)], 0.022, '#9ba1a4', 3)
    for P in ([(-0.53, 0.335, 0), (-0.10, 0.30, 0), (0.40, 0.72, 0), (0.53, 0.335, 0)], [(-0.10, 0.30, 0), (-0.22, 0.80, 0)], [(-0.53, 0.335, 0), (-0.19, 0.66, 0)], [(0.40, 0.72, 0), (0.36, 0.98, 0)]): tb(P, 0.018, col)
    tb([(0.26, 1.02, -0.26), (0.36, 0.98, 0), (0.26, 1.02, 0.26)], 0.013, '#c5c9cc'); b.t = FREE; b.ball('LRT_HWall', T((-0.24, 0.84, 0)), (0.13, 0.045, 0.085), '#1f2022', 7, 4)
    for q in ((0.50, 0.70), (0.50, 0.92), (0.80, 0.70), (0.80, 0.92)): pass
    for y in (0.72, 0.82, 0.92): tb([(0.50, y, -0.15), (0.78, y, -0.15), (0.78, y, 0.15), (0.50, y, 0.15), (0.50, y, -0.15)], 0.007, '#6d7275', 3)
    tb([(-0.10, 0.30, 0.02), (-0.02, 0.18, 0.10)], 0.012, '#5d6163', 3)


def bikes():
    b = HB(); [bike(b, i * 0.62 - 0.62, (i % 2) * 0.10, c, 1.35 + d) for i, (c, d) in enumerate((('#2f5f9a', 0.05), ('#c9cdd0', -0.06), ('#a33b32', 0.02)))]
    return b.obj('EG_Bikes')


def rack():
    """駐輪場の上屋（幅 6m）と車止めのレール"""
    b = HB(); b.q(FREE, [(-3.1, 0.02, 1.1), (3.1, 0.02, 1.1), (3.1, 0.02, -1.1), (-3.1, 0.02, -1.1)], '#9c9a92')
    for x in (-2.9, 0, 2.9): b.bx(METAL, (x - 0.05, 0, -1.0), (x + 0.05, 2.45, -0.9), '#8d9498', '-y'); b.tubeh(METAL, [(x, 2.35, -0.95), (x, 2.55, 0.2), (x, 2.45, 1.1)], 0.035, 5, '#8d9498')
    for i in range(6): z0, z1 = -1.1 + i * 0.4, -0.7 + i * 0.4; y = lambda z: 2.63 - 0.10 * (z - 0.2) ** 2; b.q(METAL, [(-3.1, y(z1), z1), (3.1, y(z1), z1), (3.1, y(z0), z0), (-3.1, y(z0), z0)], '#dfe3e2'); b.q(METAL, [(-3.1, y(z0) - 0.03, z0), (3.1, y(z0) - 0.03, z0), (3.1, y(z1) - 0.03, z1), (-3.1, y(z1) - 0.03, z1)], '#a3a8a8')
    b.tubeh(METAL, [(-2.9, 0.3, 0.55), (2.9, 0.3, 0.55)], 0.025, 5, '#b9bfc1'); b.box('LRT_Lamp', (0, 2.5, 0.1), (5.0, 0.04, 0.08), '#fff0d8')
    return b.obj('EG_Rack')


def bench():
    b = HB(); [b.bx(FREE, (-0.95, 0.42, -0.24 + i * 0.125), (0.95, 0.47, -0.13 + i * 0.125), mix('#a87c50', '#8f6740', i % 2)) for i in range(4)]; [b.bx(FREE, (x - 0.08, 0, -0.2), (x + 0.08, 0.42, 0.2), CON, '-y', 0.015) for x in (-0.7, 0.7)]
    b.box('LRT_Lamp', (0, 0.40, 0), (1.2, 0.02, 0.06), '#ffdca8'); return b.obj('EG_Bench')


def bollard():
    b = HB(); b.t = METAL; b.cyl('LRT_HWall', (0, 0, 0), (0, 0.72, 0), 0.075, 0.075, 10, '#3f4346', ''); b.cyl('LRT_Lamp', (0, 0.72, 0), (0, 0.82, 0), 0.066, 0.066, 10, '#ffdca8', ''); b.cyl('LRT_HWall', (0, 0.82, 0), (0, 0.88, 0), 0.08, 0.07, 10, '#3f4346', '01')
    return b.obj('EG_Bollard')


reset()
OB = [glass_rail(), noise(), rib(), shop('EG_Shop_Cafe', '珈琲とケーキ', '#3f5a48', '#f7ecd4', 0), shop('EG_Shop_Bakery', '石窯パン工房', '#a34f2a', '#fff3dc', 1), shop('EG_Shop_Mart', '駅前マート 24H', '#f4f6f4', '#1f6b3c', 2), shop('EG_Shop_Dining', '宮のぎょうざ', '#8f1f1a', '#ffe9b0', 3),
      blade('EG_Blade_0', '居酒屋', '#a3211c', '#fff3d0'), blade('EG_Blade_1', 'カフェ', '#f2ead8', '#4a2f1c'), blade('EG_Blade_2', '歯科医院', '#1f6fa3', '#ffffff'), blade('EG_Blade_3', '英会話', '#f0b41c', '#1d2a44'), bridge(), bikes(), rack(), bench(), bollard()]
bake_ao(OB, 0.5, 0.7, 14, 0.0, span=20, skip=('LRT_HGlass', 'LRT_Letter', 'LRT_Light', 'LRT_Lamp', 'LRT_Pane'))
for o in OB: print('@@', o.name, tri_count([o]))
if 'noexport' not in args(): export('east_gate.glb', OB)
