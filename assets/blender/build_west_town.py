"""都心と大谷街道の目印 west_town.glb: [norender] [noexport]   正面は +z、原点は足元の中央

  WT_Torii 二荒山神社の大鳥居   WT_Shrine 石段・神門のある丘   WT_Expwy 大谷街道をまたぐ東北自動車道（線路方向=x）
  WT_Terrace 大谷の休憩所   WT_Lantern 石灯籠   WT_Arrow パークアンドライドの案内塔
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from facade_kit import *

STONE, STONE2, WOOD, CU = '#bdb9ae', '#a5a197', '#8a6a4b', '#6c8a7d'


def torii():
    b = HB(); H, W = 9.2, 8.6; X = W / 2 - 0.9
    for k in (-1, 1):
        b.cyl('LRT_Plain', (k * X, 0.35, 0), (k * (X - 0.22), H - 0.75, 0), 0.52, 0.42, 20, WOOD, ''); b.cyl('LRT_Plain', (k * X, 0, 0), (k * X, 0.7, 0), 0.72, 0.62, 20, STONE)
        for z in (-1.7, 1.7): b.cyl('LRT_Plain', (k * X, 0, z), (k * X, 4.3, z), 0.26, 0.24, 12, WOOD); [b.bx(FREE, (k * X - 0.10, y, min(0, z) - 0.25), (k * X + 0.10, y + 0.32, max(0, z) + 0.25), WOOD) for y in (1.5, 3.4)]; b.bx(FREE, (k * X - 0.42, 4.3, z - 0.42), (k * X + 0.42, 4.44, z + 0.42), '#4e5a55')
    b.bx(FREE, (-W / 2 - 0.5, H - 2.9, -0.2), (W / 2 + 0.5, H - 2.3, 0.2), WOOD); b.bx(FREE, (-0.3, H - 2.3, -0.16), (0.3, H - 1.0, 0.16), WOOD)
    n = 14                                                          # 反りのある笠木と島木
    for y, h, d, w, c in ((H - 1.0, 0.5, 0.42, W / 2 + 1.3, WOOD), (H - 0.5, 0.42, 0.56, W / 2 + 1.75, '#4f6158')):
        P = [(-w + 2 * w * i / n, y + 0.42 * abs(2 * i / n - 1) ** 4) for i in range(n + 1)]
        for (x0, y0), (x1, y1) in zip(P, P[1:]):
            for z, s in ((d, 1), (-d, -1)): b.q(FREE, [(x0, y0, z), (x1, y1, z), (x1, y1 + h, z), (x0, y0 + h, z)][::s], c)
            b.q(FREE, [(x0, y0 + h, d), (x1, y1 + h, d), (x1, y1 + h, -d), (x0, y0 + h, -d)], c); b.q(FREE, [(x0, y0, -d), (x1, y1, -d), (x1, y1, d), (x0, y0, d)], c)
        for s in (-1, 1): x, y0 = P[0 if s < 0 else -1]; b.q(FREE, [(x, y0, d * s), (x, y0, -d * s), (x, y0 + h, -d * s), (x, y0 + h, d * s)][::-1][::-1], c)
    b.bx(FREE, (-0.75, H - 2.25, 0.18), (0.75, H - 1.05, 0.34), '#2f4a40'); text(b, Face((-0.75, 0, 0.34), (1, 0, 0), (0, 0, 1)), '二荒山', 0.75, H - 1.65, 0.42, '#e0c25a', 0.02)
    return b.obj('WT_Torii')


def curved_roof(b, w, zf, zb, y, h, col, inset=0.26):
    n, m = 12, 7; zc = (zf + zb) / 2
    for s in (1, -1):
        K = [[b.add(((i / n * 2 - 1) * w / 2 * (1 - inset * j / m), y + h * (j / m) ** 1.4 + 0.55 * abs(i / n * 2 - 1) ** 3 * (1 - j / m), zc + s * (zf - zc) * (1 - j / m))) for i in range(n + 1)] for j in range(m + 1)]; b.t = FREE
        for j in range(m):
            for i in range(n): f = [K[j][i], K[j][i + 1], K[j + 1][i + 1], K[j + 1][i]]; b.face(f if s > 0 else f[::-1], 'LRT_HWall', col)
    e = w / 2 * (1 - inset); b.bx(FREE, (-e - 0.2, y + h - 0.1, zc - 0.28), (e + 0.2, y + h + 0.55, zc + 0.28), '#4b6056')
    for k in (-1, 1): P = [(k * w / 2, y + 0.5, zf), (k * w / 2, y + 0.5, zb), (k * e, y + h, zc)]; b.t = FREE; b.face([b.add(p) for p in (P if k > 0 else P[::-1])], 'LRT_HWall', '#e8e2d4')
    b.q(FREE, [(-w / 2, y - 0.02, zb), (w / 2, y - 0.02, zb), (w / 2, y - 0.02, zf), (-w / 2, y - 0.02, zf)], '#8f6f52')


def shrine():
    """石段（95 段）と、上の神門・回廊。両脇は石垣と土手"""
    b = HB(); r = random.Random(2); W, z = 15.0, 0.0; y = 0.0; n = 0
    for run in (32, 32, 31):
        for i in range(run):
            b.q(FREE, [(-W / 2, y, z), (W / 2, y, z), (W / 2, y + 0.145, z), (-W / 2, y + 0.145, z)], '#b3afa4' if (n % 7) else '#a8a499'); y += 0.145; b.q(FREE, [(-W / 2, y, z), (W / 2, y, z), (W / 2, y, z - 0.33), (-W / 2, y, z - 0.33)], '#cbc7bb'); z -= 0.33; n += 1
        b.q(FREE, [(-W / 2, y, z), (W / 2, y, z), (W / 2, y, z - 2.4), (-W / 2, y, z - 2.4)], '#c6c2b6'); z -= 2.4
    H, Z = y, z; S = lambda q: max(0, min(H, H * (-q) / (-Z)))
    for k in (-1, 1):                                                # 袖石と土手、手すり
        m = 14
        for i in range(m):
            a, c = Z * i / m, Z * (i + 1) / m; ya, yc = S(a) + 0.7, S(c) + 0.7; x0, x1 = k * W / 2, k * (W / 2 + 0.7)
            b.q(FREE, [(x0, ya, a), (x1, ya, a), (x1, yc, c), (x0, yc, c)][::k], '#c2beb2'); b.q(FREE, [(x0, ya - 1.3, a), (x0, ya, a), (x0, yc, c), (x0, yc - 1.3, c)][::k], '#a9a59a'); g = []
            for q, h in ((a, ya), (c, yc)): g.append([(x1, h - 0.1, q), (k * 16, h * 0.86, q), (k * 24, h * 0.55, q), (k * 34, 0.0, q)])
            for j in range(3): P = [g[0][j], g[0][j + 1], g[1][j + 1], g[1][j]]; b.quad('LRT_Plain', P[::k], ('#39452a', '#414b2e', '#353f27')[(i + j) % 3])
        b.quad('LRT_Plain', [(k * 7.5, 0, 0.0), (k * 34, 0, 0.0), (k * 34, 0.0, 0.0), (k * 7.5, 0.7, 0.0)][::k], '#8f8b80')
        for x in (0.0, k * (W / 2 - 0.5)): b.tube('LRT_Metal', [(x, S(q) + 1.0, q) for q in (0, Z / 3, 2 * Z / 3, Z)], 0.035, 6, '#a9aeb0')
        b.quad('LRT_Plain', [(k * 7.5, H - 0.02, Z), (k * 34, 0, Z), (k * 34, 0, Z - 44), (k * 20, H - 0.02, Z - 44)][::k], '#39452a')
    b.q(FREE, [(-20, H, Z), (20, H, Z), (20, H, Z - 44), (-20, H, Z - 44)], '#cfcabb'); b.q(FREE, [(20, 0, Z - 44), (-20, 0, Z - 44), (-20, H, Z - 44), (20, H, Z - 44)], '#39452a')
    # 石垣：石段の両脇を、すこし内へ傾けて積む
    for k in (-1, 1):
        for j in range(6):
            x = 8.2 - (0.45 if j % 2 else 0)
            while x < 34:
                w = r.uniform(0.8, 1.35); x1 = min(34, x + w - 0.05); y0 = j * 0.58; g = r.randint(118, 158); c = '#%02x%02x%02x' % (g, g - 5, g - 16); b.bx(FREE, (min(k * x, k * x1), y0, -0.6), (max(k * x, k * x1), y0 + 0.54, 1.10 - j * 0.09 + r.uniform(0, 0.05)), c, '-z-y'); x += w
        b.bx(FREE, (min(k * 7.7, k * 34), 3.48, -0.6), (max(k * 7.7, k * 34), 3.72, 0.72), '#c2beb2', '-y')
        for i in range(17): x = k * (8.6 + i * 1.55); b.bx(FREE, (x - 0.13, 3.72, 0.0), (x + 0.13, 4.85, 0.26), '#cbc7bb', '-y')          # 石の玉垣
        for y in (4.05, 4.5): b.bx(FREE, (min(k * 8.4, k * 33.6), y, 0.06), (max(k * 8.4, k * 33.6), y + 0.16, 0.20), '#cbc7bb')
    # 拝殿：神門の奥に、ひとまわり大きい銅板葺きの屋根（千木・鰹木つき）
    zb = Z - 21.0; b.bx(FREE, (-12, H, zb - 13), (12, H + 1.5, zb + 1.2), STONE, '-y')
    for x in (-10.5, -7, -3.5, 3.5, 7, 10.5): b.cyl('LRT_Plain', (x, H + 1.5, zb), (x, H + 7.4, zb), 0.28, 0.28, 12, '#7b5b40', '')
    b.bx(FREE, (-10.6, H + 1.5, zb - 11), (10.6, H + 7.4, zb - 1.6), '#ece6d8', '-y'); [b.bx(FREE, (x - 1.4, H + 1.6, zb - 1.6), (x + 1.4, H + 5.6, zb - 1.5), '#6b4e36', '-y') for x in (-7, -3.5, 0, 3.5, 7)]
    b.bx(FREE, (-11.4, H + 7.3, zb - 11.6), (11.4, H + 7.8, zb + 0.9), '#8d6c4c'); curved_roof(b, 29.0, zb + 4.2, zb - 15.2, H + 7.9, 7.4, CU, 0.34); yr = H + 7.9 + 7.4; zr = zb - 5.5
    for i in range(7): x = -6.0 + i * 2.0; b.cyl('LRT_Plain', (x, yr + 0.72, zr - 0.95), (x, yr + 0.72, zr + 0.95), 0.2, 0.2, 10, '#8a6a4b')
    for k in (-1, 1):
        for s in (-1, 1): b.tube('LRT_Plain', [(k * 9.0, yr - 0.3, zr + s * 1.0), (k * 9.0, yr + 2.5, zr - s * 1.0)], 0.13, 6, '#7b5b40')
    # 神門：柱・扉・二重に見える深い軒
    z0 = Z - 5.0; b.bx(FREE, (-8, H, z0 - 6), (8, H + 0.6, z0 + 0.8), STONE, '-y')
    for x in (-6.4, -3.6, -1.7, 1.7, 3.6, 6.4): [b.cyl('LRT_Plain', (x, H + 0.6, q), (x, H + 5.6, q), 0.24, 0.24, 12, '#7b5b40', '') for q in (z0, z0 - 4.6)]
    for k in (-1, 1): b.bx(FREE, (min(k * 1.9, k * 6.2), H + 0.8, z0 - 2.4), (max(k * 1.9, k * 6.2), H + 5.2, z0 - 2.2), '#ece6d8', '-y')
    for y1 in (1.0, 3.6, 5.2): b.bx(FREE, (-6.6, H + y1, z0 - 0.12), (6.6, H + y1 + 0.24, z0 + 0.12), '#7b5b40')
    b.bx(FREE, (-7.4, H + 5.5, z0 - 5.2), (7.4, H + 5.9, z0 + 0.7), '#8d6c4c'); curved_roof(b, 20.0, z0 + 3.2, z0 - 7.8, H + 6.0, 4.0, CU)
    for k in (-1, 1): b.bx(FREE, (min(k * 7.6, k * 18), H + 0.3, z0 - 3.4), (max(k * 7.6, k * 18), H + 3.4, z0 - 1.6), '#ece6d8', '-y'); b.bx(FREE, (min(k * 7.6, k * 18.6), H + 3.4, z0 - 4.0), (max(k * 7.6, k * 18.6), H + 3.8, z0 - 1.0), CU); [b.bx(FREE, (k * (8.4 + i * 1.9) - 0.1, H + 0.3, z0 - 1.6), (k * (8.4 + i * 1.9) + 0.1, H + 3.4, z0 - 1.45), '#7b5b40', '-y') for i in range(6)]
    for i in range(7): x = -1.5 + i * 0.5; b.quad('LRT_Light', [(x - 0.14, H + 4.3, z0 + 0.3), (x + 0.14, H + 4.3, z0 + 0.3), (x + 0.14, H + 4.95, z0 + 0.3), (x - 0.14, H + 4.95, z0 + 0.3)], '#ffd28a')
    print('@@ shrine top', round(H, 2), 'depth', round(Z, 2)); return b.obj('WT_Shrine', angle=30)


def lantern():
    b = MB(); b.lathe('LRT_Plain', [(0.55, 0), (0.55, 0.3), (0.25, 0.42), (0.2, 1.5), (0.5, 1.68), (0.5, 1.85), (0.34, 1.9), (0.34, 2.4), (0.72, 2.5), (0.12, 3.0), (0.14, 3.2), (0.02, 3.4)], 6, STONE, None, (1, 1, 1), False); return b.obj('WT_Lantern')


def expwy():
    """高速道路の橋：線路方向 x に幅 24m（上下線 2 本の桁）、直交方向 z に 220m"""
    b = HB(); Y = 7.4; L = 110
    for x0, x1 in ((-12.2, -0.6), (0.6, 12.2)):
        b.bx(FREE, (x0, Y, -L), (x1, Y + 0.35, L), '#8a8b8a', '-y'); b.bx(FREE, (x0, Y - 0.25, -L), (x1, Y, L), '#b9b5ab', '+y')
        for i in range(5): x = x0 + 1.0 + i * (x1 - x0 - 2) / 4; b.bx(METAL, (x - 0.16, Y - 1.9, -46), (x + 0.16, Y - 0.25, 46), '#7f9a92', '+y')
        for x in (x0, x1 - 0.3): b.bx(FREE, (x, Y - 0.35, -L), (x + 0.3, Y + 1.3, L), '#cfccc3')
        for z0, z1 in ((-L, -46), (46, L)): b.bx(FREE, (x0, -0.4, z0), (x1, Y - 0.25, z1), '#6f7c4a' if False else '#a9a59b', '+y-y')
        for z in (-23.5, 23.5): b.bx(FREE, (x0 + 0.6, Y - 3.0, z - 1.0), (x1 - 0.6, Y - 1.9, z + 1.0), '#b1ada3'); [b.cyl('LRT_Plain', (x, 0, z), (x, Y - 3.0, z), 0.8, 0.8, 14, '#aaa69c', '') for x in (x0 + 3, x1 - 3)]
    for z in range(-100, 101, 25): b.bx(METAL, (-0.15, Y + 0.3, z - 0.15), (0.15, Y + 9, z + 0.15), '#9aa0a2'); [b.bx(METAL, (min(0, k * 2.6), Y + 8.9, z - 0.06), (max(0, k * 2.6), Y + 9.02, z + 0.06), '#9aa0a2') for k in (-1, 1)]
    for s in (1, -1): f = Face((s * 12.22, 0, s * 9), (0, 0, -s), (s, 0, 0)); fbox(b, f, FREE, 3.4, 14.6, Y - 1.75, Y - 0.45, 0, 0.12, '#0b7a45'); text(b, f, '東北自動車道', 9, Y - 1.1, 0.9, '#ffffff', 0.13)
    r = random.Random(3)
    for i in range(9): x, z = r.choice((-9.0, -4.4, 4.4, 9.0)), r.uniform(-100, 100); w, h, l, c = r.choice(((2.4, 3.4, 10.5, '#e4e7e8'), (1.8, 1.45, 4.5, '#a8adb1'), (1.8, 1.5, 4.4, '#23456f'), (2.3, 3.2, 8.5, '#2f6ea3'))); b.box('LRT_Gloss', (x, Y + 0.75 + h / 2, z), (w, h, l), c, 0.15); b.box('LRT_Plain', (x, Y + 0.6, z), (w * 0.9, 0.5, l * 0.9), '#1c1d1f')
    return b.obj('WT_Expwy', angle=30)


def terrace():
    """大谷の休憩所：大谷石の腰壁、木の列柱、薄い大屋根、全面ガラス"""
    b = HB(); w, d, h = 26.0, 11.0, 4.6
    b.bx(FREE, (-w / 2 - 2, 0, -d - 1), (w / 2 + 2, 0.35, 3.4), '#bfbbaa', '-y')
    fs = sides = [(Face((-w / 2, 0.35, 0), (1, 0, 0), (0, 0, 1)), w), (Face((w / 2, 0.35, 0), (0, 0, -1), (1, 0, 0)), d), (Face((w / 2, 0.35, -d), (-1, 0, 0), (0, 0, -1)), w), (Face((-w / 2, 0.35, -d), (0, 0, 1), (-1, 0, 0)), d)]
    for i, (f, L) in enumerate(fs): m = int(L // 4.2); hs = [(0.5 + j * (L - 0.5) / m, 0.5 + (j + 1) * (L - 0.5) / m - 0.5, 0.75, h - 0.6) for j in range(m)] if i != 2 else []; wall(b, f, FREE, 0, L, 0, h, hs, '#c8c5b4'); [window(b, f, q, 0.25, '#c8c5b4', '#2f3234', mull=(0.5,), t=FREE) for q in hs]
    b.bx(FREE, (-w / 2 - 2.6, h + 0.35, -d - 1.6), (w / 2 + 2.6, h + 0.72, 4.2), '#35332f'); b.q(FREE, [(-w / 2 - 2.5, h + 0.34, -d - 1.5), (w / 2 + 2.5, h + 0.34, -d - 1.5), (w / 2 + 2.5, h + 0.34, 4.1), (-w / 2 - 2.5, h + 0.34, 4.1)], '#b07f4e')
    for i in range(9): x = -w / 2 - 1.4 + i * (w + 2.8) / 8; b.bx(FREE, (x - 0.12, 0.35, 2.7), (x + 0.12, h + 0.35, 2.94), '#8a6443', '+y-y'); b.box('LRT_Lamp', (x, h + 0.31, 1.4), (0.2, 0.04, 0.2), '#ffffff')
    text(b, fs[0][0], 'OYA TERRACE', w / 2, h - 0.28, 0.42, '#2c2822', 0.02, 0.04); return b.obj('WT_Terrace')


def arrow():
    b = HB(); b.bx(FREE, (-1.5, 0, -0.2), (1.5, 6.0, 0.2), '#17345c', '-y'); f = Face((-1.5, 0, 0.2), (1, 0, 0), (0, 0, 1)); rect(b, f, FREE, 0.2, 2.8, 3.4, 5.7, 0.01, '#ffffff'); text(b, f, 'P+R', 1.5, 4.8, 0.95, '#17345c', 0.02); text(b, f, 'パークアンドライド', 1.5, 3.75, 0.26, '#17345c', 0.02, width=2.4)
    text(b, f, '大谷スマートIC前', 1.5, 2.6, 0.3, '#ffffff', 0.02, width=2.6); text(b, f, '電車のりば →', 1.5, 1.9, 0.3, '#f4c400', 0.02); return b.obj('WT_Arrow')


reset(); OB = [torii(), shrine(), lantern(), expwy(), terrace(), arrow()]; skip = ('LRT_HGlass', 'LRT_Letter', 'LRT_Light', 'LRT_Lamp')
bake_ao(OB[:1] + OB[2:3] + OB[4:], 0.6, 1.4, 14, None, skip=skip); bake_ao(OB[1:2] + OB[3:4], 0.6, 2.2, 12, None, skip=skip)
for o in OB: print('@@', o.name, tri_count([o]))
if 'noexport' not in args(): export('west_town.glb', OB)
if 'norender' not in args():
    for o, (x, z) in zip(OB, ((0, 14), (0, 0), (8, 10), (300, 0), (600, 0), (622, 6))): o.matrix_world = Matrix.Translation((x, -z, 0))
    stage(None, (0.35, 0.7, 0.6)); bpy.ops.mesh.primitive_plane_add(size=4000, location=(0, 0, -0.02)); m = bpy.data.materials.new('_g'); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.2, 0.2, 0.19, 1); bpy.context.object.data.materials.append(m)
    c = bpy.data.objects.new('_cam', bpy.data.cameras.new('_cam')); bpy.context.scene.collection.objects.link(c); bpy.context.scene.camera = c; c.data.clip_end = 3000
    shot('wt_shrine', (9, 4, 40), (0, 8, 0), 22); shot('wt_shrine2', (-20, 16, 40), (0, 14, -30), 24)
