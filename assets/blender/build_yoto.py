"""陽東〜平出の沿道 yoto.glb: [norender] [noexport]

現地で見た沿道の姿（宇都宮大学陽東キャンパス停留場の手前〜平出高架橋）をもとにした部品。
建物は正面が +z、原点は正面中央の地面。柵・電柱は原点が足元。店名などは実在の商標を使わず一般的な言葉にしている。
YT_Cinema だけは敷地の輪郭（東=+x, 南=+z）に合わせ、原点は CIN（game.js の YTC と同じ値）。
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from facade_kit import *

CIN = (-854.0, -86.0)
GALV, CONC, DARK_B, SOOT = '#aab0b3', '#b9b5ab', '#3a322c', '#2b2d2f'


def place(x, z, a=0.0, y=0.0): return Matrix.Translation(Vector((x, y, z))) @ Matrix.Rotation(a, 4, 'Y')
def sides(w, d): return [(Face((-w / 2, 0, 0), (1, 0, 0), (0, 0, 1)), w), (Face((w / 2, 0, 0), (0, 0, -1), (1, 0, 0)), d), (Face((w / 2, 0, -d), (-1, 0, 0), (0, 0, -1)), w), (Face((-w / 2, 0, -d), (0, 0, 1), (-1, 0, 0)), d)]
def top(b, w, d, y, col, t=FREE): b.q(t, [(-w / 2, y, 0), (w / 2, y, 0), (w / 2, y, -d), (-w / 2, y, -d)], col)
def row(L, n, w, y0, y1, m=0.0): g = (L - 2 * m) / n; return [(m + g * (i + 0.5) - w / 2, m + g * (i + 0.5) + w / 2, y0, y1) for i in range(n)]


def body(b, w, d, h, holes, col, t=PAINT, base=None, frame='#4a4d4f', mull=(0.5,), dep=0.12, roof='#96958f', cap=0.45, capc=None, cy=(0.7,)):
    """四角い建物。holes = 4面（正面・東・裏・西）それぞれの窓"""
    for (f, L), hs in zip(sides(w, d), holes):
        wall(b, f, t, 0, L, 0, h, hs, col, cy=cy, base=base)
        for q in hs: window(b, f, q, dep, col, frame, mull=mull if q[1] - q[0] > 1.1 else (), t=PAINT)
        fbox(b, f, PAINT, 0, L, h, h + cap, -0.18, 0.06, capc or col, 'lrb'); b.q(PAINT, [f(L, h, -0.18), f(0, h, -0.18), f(0, h + cap, -0.18), f(L, h + cap, -0.18)], capc or col)
    top(b, w, d, h + 0.02, roof)


def gable(b, w, d, e, r, wallc, roofc, ov=0.6, along='x', t=ROOF):
    """切妻屋根（棟は x 方向）と妻壁"""
    X, Z = w / 2 + ov, d / 2 + ov; k = r / (d / 2); y = e - k * ov
    for s in (1, -1):
        q = [(-X, y, -d / 2 + s * Z), (X, y, -d / 2 + s * Z), (X, e + r, -d / 2), (-X, e + r, -d / 2)]
        b.q(t, [(a, c + 0.16, z) for a, c, z in (q if s > 0 else q[::-1])], roofc); b.q(PAINT, q[::-1] if s > 0 else q, '#d8d2c6')
        q = [(-X, y, -d / 2 + s * Z), (X, y, -d / 2 + s * Z), (X, y + 0.16, -d / 2 + s * Z), (-X, y + 0.16, -d / 2 + s * Z)]; b.q(FREE, q if s > 0 else q[::-1], '#8d857a')
        b.t = PAINT; x = s * w / 2; p = [(x, e, 0), (x, e, -d), (x, e + r, -d / 2)]; b.face([b.add(v) for v in (p if s > 0 else p[::-1])], 'LRT_HWall', wallc)
        for g in (1, -1): q = [(s * X, y, -d / 2 + g * Z), (s * X, e + r, -d / 2), (s * X, e + r + 0.16, -d / 2), (s * X, y + 0.16, -d / 2 + g * Z)]; b.q(FREE, q if s * g < 0 else q[::-1], '#8d857a')


# =============================== 柵・電柱・標識 ===============================
def pole(b, tr):
    """コンクリート電柱 12m：腕金・がいし・引込線の束・足場ボルト。tr=変圧器つき"""
    b.cyl('LRT_Plain', (0, 0, 0), (0, 12, 0), 0.19, 0.12, 12, '#cbc7bd'); b.cyl('LRT_Plain', (0, 0.0, 0), (0, 0.06, 0), 0.26, 0.26, 12, '#8d8a82')
    b.cyl('LRT_Plain', (0, 2.2, 0), (0, 3.4, 0), 0.186, 0.182, 12, '#a39d91', '')                                   # 貼り紙防止の帯
    for y, w in ((11.4, 1.9), (10.5, 1.9), (9.0, 1.3)):
        b.box('LRT_Metal', (0.0, y, 0), (0.08, 0.09, w), GALV)
        for k in (-1, 0, 1):
            z = k * (w / 2 - 0.08) if k else 0.26
            b.cyl('LRT_Plain', (0, y + 0.04, z), (0, y + 0.2, z), 0.045, 0.035, 7, '#e6e2d8'); b.cyl('LRT_Plain', (0, y + 0.09, z), (0, y + 0.12, z), 0.075, 0.075, 7, '#d9d4c8')
        for s in (-1, 1): b.tube('LRT_Metal', [(0, y - 0.5, 0), (0, y, s * w * 0.32)], 0.018, 5, GALV)
    b.box('LRT_Metal', (0.2, 7.2, 0), (0.1, 0.1, 0.5), GALV); b.tube('LRT_Plain', [(0.16, 7.0, 0.14), (0.2, 7.1, 0.3), (0.16, 7.35, 0.1), (0.2, 7.2, -0.25), (0.16, 7.0, 0.14)], 0.03, 5, '#1c1d1e')
    b.box('LRT_Plain', (0.0, 6.4, 0.27), (0.62, 0.2, 0.18), '#26282a', 0.03)                                          # 通信線の接続箱
    b.tube('LRT_Plain', [(-0.17, 0.0, 0.1), (-0.15, 6.8, 0.1)], 0.03, 5, '#8f8c85')
    for i in range(11): a = -1 if i % 2 else 1; b.cyl('LRT_Metal', (0, 2.8 + i * 0.62, a * 0.15), (0, 2.8 + i * 0.62, a * 0.33), 0.012, 0.012, 5, GALV)
    if tr:
        for s in (-1, 1):
            b.cyl('LRT_Metal', (0.0, 7.9, s * 0.5), (0.0, 8.75, s * 0.5), 0.27, 0.27, 14, '#b9bcba'); b.cyl('LRT_Metal', (0, 8.75, s * 0.5), (0, 8.83, s * 0.5), 0.29, 0.24, 14, '#a5a9a8')
            for q in (-1, 1): b.cyl('LRT_Plain', (q * 0.13, 8.82, s * 0.5), (q * 0.13, 9.0, s * 0.5), 0.035, 0.025, 6, '#e6e2d8')
            for i in range(8): an = i * math.pi / 4; b.box('LRT_Metal', (math.cos(an) * 0.285, 8.3, s * 0.5 + math.sin(an) * 0.285), (0.05, 0.6, 0.02), '#a5a9a8', 0, Matrix.Rotation(-an, 3, 'Y'), '-y+y')
        b.box('LRT_Metal', (0, 7.86, 0), (0.16, 0.08, 1.5), GALV)
    return b.obj('YT_PoleT' if tr else 'YT_Pole')


def net(name, h, post, wire):
    """メッシュフェンス 2m：線材は LRT_Net（1m あたり uv 1）"""
    b = MB(); b.cyl('LRT_Metal', (-1, 0, 0), (-1, h + 0.05, 0), 0.03, 0.03, 8, post)
    for x in (-1,): b.box('LRT_Plain', (x, 0.03, 0), (0.16, 0.06, 0.16), CONC, 0, None, '-y')
    b.quad('LRT_Net', [(-1, 0.07, 0), (1, 0.07, 0), (1, h, 0), (-1, h, 0)], wire, [(0, 0), (2, 0), (2, h), (0, h)])
    b.tube('LRT_Metal', [(-1, h, 0), (1, h, 0)], 0.012, 5, wire, ''); b.tube('LRT_Metal', [(-1, 0.1, 0), (1, 0.1, 0)], 0.008, 4, wire, '')
    b.tube('LRT_Metal', [(-1, h * 0.66, 0.03), (1, h * 0.66, 0.03)], 0.008, 4, wire, '')
    return b.obj(name)


def pipe():
    """軌道と車道の間の柵 5m：こげ茶の支柱と横桟、縦桟（LRT_Bars）、足元のコンクリートブロック"""
    b = MB()
    for x in (-2.5, 0.0): b.box('LRT_Metal', (x, 0.55, 0), (0.07, 1.0, 0.07), DARK_B, 0, None, '-y'); b.box('LRT_Plain', (x, 0.12, 0), (1.35, 0.24, 0.3), '#c9c6bd', 0.03, None, '-y')
    for y in (1.02, 0.34): b.box('LRT_Metal', (0, y, 0), (5, 0.055, 0.05), DARK_B)
    b.quad('LRT_Bars', [(-2.5, 0.34, 0), (2.5, 0.34, 0), (2.5, 1.02, 0), (-2.5, 1.02, 0)], DARK_B, [(0, 0), (5, 0), (5, 1), (0, 1)])
    return b.obj('YT_Pipe')


def vrail():
    """高架の高欄に載る こげ茶の柵 5m"""
    b = MB()
    for x in (-2.5, -0.5, 1.5): b.box('LRT_Metal', (x + 0.0, 0.5, 0), (0.09, 1.0, 0.1), DARK_B, 0, None, '-y')
    for y in (0.98, 0.14): b.box('LRT_Metal', (0, y, 0), (5, 0.06, 0.07), DARK_B)
    b.quad('LRT_Bars', [(-2.5, 0.14, 0), (2.5, 0.14, 0), (2.5, 0.98, 0), (-2.5, 0.98, 0)], DARK_B, [(0, 0), (5, 0), (5, 1), (0, 1)])
    return b.obj('YT_VRail')


def cone():
    b = MB(); O = '#e8541e'; b.cyl('LRT_Plain', (0, 0, 0), (0, 0.05, 0), 0.13, 0.12, 12, '#2c2c2c'); b.cyl('LRT_Plain', (0, 0.05, 0), (0, 0.78, 0), 0.045, 0.04, 10, O)
    for y in (0.42, 0.62): b.cyl('LRT_Gloss', (0, y, 0), (0, y + 0.09, 0), 0.048, 0.048, 10, '#f4f4ee', '')
    return b.obj('YT_Cone')


def chev():
    """ホームの擁壁に付く矢羽根板"""
    b = MB(); b.box('LRT_Plain', (0, 0.0, 0), (0.62, 0.44, 0.03), '#1b1c1d')
    for s in (1, -1): q = [(-0.18, 0, 0.018), (0.02, 0, 0.018), (0.2, s * 0.2, 0.018), (0.0, s * 0.2, 0.018)]; b.quad('LRT_Gloss', q if s > 0 else q[::-1], '#e6e21c')
    return b.obj('YT_Chev')


def disc(b, c, r, o, col, n=24): b.face([b.add((c[0] + math.cos(i * 2 * math.pi / n) * r, c[1] + math.sin(i * 2 * math.pi / n) * r, c[2] + o)) for i in range(n)], 'LRT_Gloss', col)


def roadsign():
    """最高速度と駐車禁止の標識柱（めっき）。正面 +z"""
    b = HB(); b.cyl('LRT_Metal', (0, 0, 0), (0, 3.7, 0), 0.05, 0.05, 10, GALV)
    for y in (3.35, 2.7):
        b.cyl('LRT_Metal', (0, y, 0.05), (0, y, 0.075), 0.3, 0.3, 24, '#c9cdcf'); disc(b, (0, y, 0.077), 0.3, 0, '#c81f25')
    disc(b, (0, 3.35, 0.079), 0.235, 0, '#f4f4f0'); disc(b, (0, 2.7, 0.079), 0.235, 0, '#1f3f9a')
    text(b, Face((0, 0, 0.081), (1, 0, 0), (0, 0, 1)), '40', 0, 3.35, 0.26, '#1f3f9a', 0.0, 0, 'LRT_Plain')
    c = math.sqrt(0.5); q = [(-0.17 * c * 1.4 - 0.02, 2.7 + 0.17 * c * 1.4 - 0.02, 0.082), (0.17 * c * 1.4 - 0.02, 2.7 - 0.17 * c * 1.4 - 0.02, 0.082), (0.17 * c * 1.4 + 0.02, 2.7 - 0.17 * c * 1.4 + 0.02, 0.082), (-0.17 * c * 1.4 + 0.02, 2.7 + 0.17 * c * 1.4 + 0.02, 0.082)]; b.quad('LRT_Gloss', q, '#c81f25')
    return b.obj('YT_Sign')


def lattice():
    """送電鉄塔 44m"""
    b = MB(); H, C = 44.0, '#b4b9ba'; hw = lambda y: 3.4 - 2.75 * min(1, y / 34) if y < 34 else 0.65
    Y = [0, 6, 11.5, 16.5, 21, 25, 28.5, 31.5, 34, 37, 40, H]; K = [(1, 1), (-1, 1), (-1, -1), (1, -1)]
    P = lambda k, y: Vector((K[k][0] * hw(y), y, K[k][1] * hw(y)))
    for y0, y1 in zip(Y, Y[1:]):
        for k in range(4):
            j = (k + 1) % 4; b.tube('LRT_Metal', [P(k, y0), P(k, y1)], 0.09, 4, C, ''); b.tube('LRT_Metal', [P(k, y0), P(j, y1)], 0.045, 3, C, ''); b.tube('LRT_Metal', [P(j, y0), P(k, y1)], 0.045, 3, C, ''); b.tube('LRT_Metal', [P(k, y1), P(j, y1)], 0.045, 3, C, '')
    for y, L in ((34, 4.6), (37.4, 4.0), (40.8, 3.4)):
        for s in (-1, 1):
            for z in (-0.6, 0.6): b.tube('LRT_Metal', [(0, y, z), (0, y + 0.25, s * L)], 0.05, 4, C, ''); b.tube('LRT_Metal', [(0, y + 1.3, z), (0, y + 0.25, s * L)], 0.04, 3, C, '')
            for i in range(5): b.cyl('LRT_Plain', (0, y - 0.05 - i * 0.24, s * L), (0, y - 0.12 - i * 0.24, s * L), 0.15, 0.15, 7, '#dcdad2')
    b.tube('LRT_Metal', [(0, H, 0), (0, H + 1.6, 0)], 0.05, 4, C)
    return b.obj('YT_Pylon')


# =============================== 平出高架橋 ===============================
def vpier():
    """上が広がる橋脚。高さ 1 に正規化（柱頭は別に扱わず一体で伸ばす）"""
    b = MB(); n = 8; R = lambda t: 1.7 + 2.2 * max(0, (t - 0.45) / 0.55) ** 2
    for i in range(n):
        t0, t1 = i / n, (i + 1) / n; a, c = R(t0), R(t1); g = '#b5b2a8' if i % 2 else '#bab7ad'
        for s in (1, -1):
            q = [(-0.95, t0, s * a), (0.95, t0, s * a), (0.95, t1, s * c), (-0.95, t1, s * c)]; b.quad('LRT_Plain', q if s > 0 else q[::-1], g)
            q = [(s * 0.95, t0, a), (s * 0.95, t0, -a), (s * 0.95, t1, -c), (s * 0.95, t1, c)]; b.quad('LRT_Plain', q if s > 0 else q[::-1], g)
    b.quad('LRT_Plain', [(-0.95, 1, 3.9), (0.95, 1, 3.9), (0.95, 1, -3.9), (-0.95, 1, -3.9)], '#c4c1b8')
    return b.obj('YT_VPier')


def vpole():
    """片側から両線を吊る めっきの架線柱。原点=高欄の内側、+z が線路側"""
    b = MB(); b.cyl('LRT_Plain', (0, -0.1, 0), (0, 7.4, 0), 0.13, 0.12, 14, '#c3c8ca'); b.box('LRT_Metal', (0, 0.05, 0), (0.42, 0.1, 0.42), '#8f9599')
    b.box('LRT_Plain', (0, 6.35, 3.0), (0.1, 0.14, 6.1), '#c3c8ca'); b.tube('LRT_Metal', [(0, 7.2, 0.05), (0, 6.42, 2.6)], 0.022, 5, '#c3c8ca')
    for z in (2.4, 5.9):
        b.cyl('LRT_Metal', (0, 5.72, z), (0, 6.3, z), 0.025, 0.025, 6, '#c3c8ca'); b.cyl('LRT_Plain', (0, 5.95, z), (0, 6.15, z), 0.06, 0.06, 8, '#7a4a38')
        b.tube('LRT_Metal', [(0, 5.72, z - 0.75), (0, 5.72, z + 0.55)], 0.022, 6, '#c3c8ca'); b.tube('LRT_Metal', [(0, 5.7, z - 0.7), (0, 5.12, z)], 0.014, 5, '#c3c8ca')
    return b.obj('YT_VPole')


# =============================== 沿道の小物 ===============================
def tyres():
    b = MB(); r = random.Random(4)
    for i in range(9):
        for j in range(r.choice((4, 6, 7, 8))):
            x, z = (i % 5) * 0.8 + r.uniform(-0.05, 0.05) - 1.7, -(i // 5) * 0.85 + r.uniform(-0.05, 0.05); y = j * 0.205; c = r.choice(('#1d1e20', '#242527', '#191a1b'))
            b.cyl('LRT_Plain', (x, y + 0.02, z), (x, y + 0.2, z), 0.335, 0.335, 14, c, ''); b.cyl('LRT_Plain', (x, y + 0.2, z), (x, y + 0.205, z), 0.335, 0.2, 14, '#2d2e30', '')
        b.cyl('LRT_Plain', (x, y + 0.12, z), (x, y + 0.13, z), 0.2, 0.2, 12, '#0c0c0d')
    return b.obj('YT_Tyres')


def bluegate():
    """タイヤ店の青い看板（出入口）。正面 +z"""
    b = HB(); f = Face((0, 0, 0.1), (1, 0, 0), (0, 0, 1)); b.bx(METAL, (-1.5, 0.05, -0.1), (1.5, 3.4, 0.1), '#1d2fb4', '-y', 0.02)
    text(b, f, 'タイヤ', 0, 2.72, 0.62, '#f0d22a', 0.005); text(b, f, 'サービス', 0, 1.98, 0.6, '#f0d22a', 0.005); rect(b, f, PAINT, -1.32, 1.32, 1.02, 1.52, 0.004, '#c9232b'); text(b, f, '出入口', 0, 1.27, 0.36, '#ffffff', 0.008)
    for s in (1, -1): q = [f(s * 1.2, 1.27, 0.008), f(s * 0.86, 1.41, 0.008), f(s * 0.86, 1.13, 0.008)]; b.t = PAINT; b.face([b.add(p) for p in (q if s > 0 else q[::-1])], 'LRT_HWall', '#ffffff')
    return b.obj('YT_BlueGate')


def canopy():
    """青い折板屋根の作業場 12x8"""
    b = HB(); w, d = 12.0, 8.0
    for x in (-5.7, 0, 5.7):
        for z in (-0.3, -7.7): b.bx(METAL, (x - 0.09, 0, z - 0.09), (x + 0.09, 4.2, z + 0.09), '#6f8fb0', '-y')
    b.bx(METAL, (-6.3, 4.2, -8.4), (6.3, 4.5, 0.6), '#6786a8', '', 0.0)
    for i in range(26): x = -6.3 + 0.24 + i * 0.485; b.bx(METAL, (x - 0.07, 4.5, -8.4), (x + 0.07, 4.62, 0.6), '#7f9dbd', '-y')
    fs = sides(w, d); f, L = fs[2]; rect(b, f, METAL, 0, L, 0, 4.2, 0, '#c9cccb'); b.q(METAL, [f(L, 0, -0.05), f(0, 0, -0.05), f(0, 4.2, -0.05), f(L, 4.2, -0.05)], '#a9adad')
    for x, z, h, c in ((-3.5, -6.6, 1.7, '#b8442f'), (1.0, -6.8, 2.0, '#4a5b66'), (3.6, -6.4, 1.2, '#2f6ea3')): b.bx(METAL, (x - 0.9, 0, z - 0.5), (x + 0.9, h, z + 0.5), c, '-y', 0.03)
    return b.obj('YT_Canopy')


def boards():
    """広告板・裏から見た看板・駐車場の案内塔"""
    O = []
    b = HB()
    for x in (-3.6, 0, 3.6): b.bx(METAL, (x - 0.09, 0, -0.35), (x + 0.09, 4.9, -0.17), '#8f9599', '-y')
    for i, (c, s) in enumerate((('#f4f4f0', ''), ('#f4f4f0', '広告募集'), ('#dfe5ea', ''))):
        x = (i - 1) * 3.4; b.bx(PAINT, (x - 1.6, 1.7, -0.16), (x + 1.6, 4.8, 0.0), c, '', 0.02); f = Face((x, 0, 0), (1, 0, 0), (0, 0, 1))
        for j, ch in enumerate(s): text(b, f, ch, 0, 4.25 - j * 0.68, 0.55, '#c9342b', 0.006)
    O.append(b.obj('YT_AdBoard'))
    b = MB()
    b.box('LRT_Plain', (0, 1.75, 0.03), (3.3, 3.1, 0.05), '#e9ebea')
    for x in (-1.6, -0.55, 0.55, 1.6): b.box('LRT_Metal', (x, 1.7, -0.05), (0.07, 3.4, 0.1), '#d5d9da', 0, None, '-y')
    for y in (0.24, 1.3, 2.3, 3.28): b.box('LRT_Metal', (0, y, -0.05), (3.3, 0.07, 0.09), '#d5d9da')
    for x in (-1.6, 1.6): b.tube('LRT_Metal', [(x, 3.1, -0.1), (x, 0, -1.3)], 0.04, 6, '#d5d9da')
    O.append(b.obj('YT_BackPanel'))
    b = HB(); f = Face((0, 0, 0.17), (1, 0, 0), (0, 0, 1)); g = Face((0, 0, -0.17), (-1, 0, 0), (0, 0, -1))
    b.bx(METAL, (-0.75, 0.0, -0.15), (0.75, 4.6, 0.15), '#1c3f8f', '-y', 0.03)
    for F in (f, g): rect(b, F, PAINT, -0.5, 0.5, 2.35, 3.35, 0.0, '#ffffff'); text(b, F, 'P', 0, 2.85, 0.82, '#1c3f8f', 0.006); text(b, F, '駐車場', 0, 3.95, 0.42, '#ffffff', 0.006); text(b, F, '入口', 0, 1.65, 0.55, '#ffffff', 0.006); rect(b, F, PAINT, -0.6, 0.6, 0.7, 1.05, 0.0, '#c9342b')
    O.append(b.obj('YT_PSign'))
    return O


# =============================== 北側（左手）の建物 ===============================
def dealer():
    """オレンジの帯をまわした自動車販売店 48x24。左に整備場、右にガラス張りの2階建て"""
    b = HB(); OR, W0_ = '#e0622a', '#ece9e2'
    b.M = place(-10, 0); w, d, h = 28.0, 22.0, 5.4                                    # 整備場（柱と奥まったシャッター）
    for f, L in sides(w, d)[1:]: rect(b, f, PAINT, 0, L, 0, h, 0, W0_)
    f, L = sides(w, d)[0]
    for i in range(6): x = i * L / 5; x = min(L - 0.45, max(0.45, x)); fbox(b, f, PAINT, x - 0.4, x + 0.4, 0, 4.2, -0.6, 0.1, OR if i % 2 == 0 else '#d9d5cc', 'b')
    rect(b, f, METAL, 0, L, 0, 4.2, -1.9, '#8a8c8a')
    for i in range(14): fbox(b, f, METAL, 0, L, 0.2 + i * 0.28, 0.24 + i * 0.28, -1.9, -1.87, '#a5a7a5', 'lr')
    fbox(b, f, PAINT, -0.3, L, 4.2, 5.6, -2, 0.7, W0_, 'l'); fbox(b, f, PAINT, -0.34, L, 4.75, 5.15, 0.6, 0.74, OR, 'l'); top(b, w, d, h + 0.02, '#9a9993')
    b.M = place(14, 0); w, d, h = 20.0, 20.0, 7.8
    hs = [[(0.6 + i * 3.14, 3.4 + i * 3.14, 0.35, 3.0) for i in range(6)] + [(0.6 + i * 3.14, 3.4 + i * 3.14, 3.9, 6.2) for i in range(6)], [(0.8 + i * 3.1, 3.4 + i * 3.1, y, y + 2.3) for i in range(5) for y in (0.5, 3.9)], [], [(1, 4, 5.8, 7.0)]]
    body(b, w, d, h, hs, W0_, frame='#dfe0dc', mull=(0.33, 0.67), dep=0.1, cap=0.7)
    for f, L in sides(w, d)[:2]: fbox(b, f, PAINT, -0.12, L + 0.12, 6.75, 7.15, 0, 0.12, OR, ''); fbox(b, f, PAINT, 0, L, 3.15, 3.75, 0, 0.1, '#e7b7a0', 'lr')
    text(b, sides(w, d)[0][0], 'AUTO SALON', 6.5, 7.75, 0.62, '#c9502a', 0.1, 0.06); b.M = None
    return b.obj('YT_Dealer', angle=30)


def whitetower():
    """塔屋つきの白い4階建て 16x28、1階の前に平屋の濃い店舗"""
    b = HB(); w, d, h, C = 16.0, 28.0, 13.4, '#efeee8'
    fl = lambda n, L, ww: [q for k in range(4) for q in row(L, n, ww, 0.9 + k * 3.3 + 0.25, 2.5 + k * 3.3 + 0.25, 0.8)]
    body(b, w, d, h, [fl(3, w, 2.6), fl(6, d, 2.6), fl(3, w, 2.6), fl(6, d, 2.6)], C, frame='#7b8488', cap=0.8)
    for f, L in sides(w, d):
        for k in range(1, 4): fbox(b, f, PAINT, 0, L, k * 3.3 + 0.2, k * 3.3 + 0.34, 0, 0.08, '#d9d8d1', 'lr')
    b.M = place(-3.6, -3.0, 0, h); body(b, 6.4, 6.6, 6.4, [[], [], [], []], C, cap=0.3); f = sides(6.4, 6.6)
    for q in (0, 3): text(b, f[q][0], '工業ビル', 3.2, 4.6, 1.15, '#3f6f63', 0.02, 0.06)
    b.M = place(0, 5.2); body(b, 15.6, 5.2, 3.6, [row(15.6, 5, 2.6, 0.3, 2.7, 0.3), [], [], []], '#3b4745', frame='#23282a', cap=0.5); b.M = None
    for x in (3, 5.5): b.tubeh(METAL, [(x, h, -6), (x, h + 4.2, -6)], 0.04, 5, GALV)
    return b.obj('YT_WhiteTower', angle=30)


def apart5():
    """ベージュのタイル張り5階建てマンション 20x14。ベランダは西寄り"""
    b = HB(); w, d, C, F = 20.0, 14.0, '#cdbfae', 3.05; h = 5 * F + 0.4
    hs = [[(x, x + 1.9, k * F + 0.35, k * F + 2.4) for k in range(1, 5) for x in (1.4, 5.0, 9.4, 13.0)] + [(17.6, 18.6, k * F + 1.1, k * F + 2.2) for k in range(1, 5)], [q for k in range(5) for q in row(d, 3, 1.5, k * F + 1.0, k * F + 2.2)], [q for k in range(5) for q in row(w, 6, 1.4, k * F + 1.0, k * F + 2.2)], [q for k in range(5) for q in row(d, 2, 1.2, k * F + 1.0, k * F + 2.2)]]
    body(b, w, d, h, hs, C, TILE, frame='#3c3a38', cap=0.6, capc='#b9aa98')
    f, L = sides(w, d)[0]
    for k in range(1, 5):
        for a in (0.4, 8.4):
            fbox(b, f, PAINT, a, a + 7.6, k * F - 0.05, k * F + 0.12, 0, 1.45, '#e4dccf'); fbox(b, f, TILE, a, a + 7.6, k * F + 0.12, k * F + 1.15, 1.33, 1.45, '#d8ccbc', 'b'); b.q(TILE, [f(a + 7.6, k * F + 0.12, 1.33), f(a, k * F + 0.12, 1.33), f(a, k * F + 1.15, 1.33), f(a + 7.6, k * F + 1.15, 1.33)], '#b9ad9e')
            for x in (a + 0.9, a + 4.8): fbox(b, f, METAL, x, x + 0.8, k * F + 0.2, k * F + 0.8, 0.1, 0.42, '#e2e3df')
    for x in (0.3, 8.1, 16.1): fbox(b, f, PAINT, x - 0.12, x + 0.12, 0, h, 1.36, 1.6, '#efe9df', 'b')
    fbox(b, f, TILE, 14.0, 19.6, 0, 3.0, 0, 2.6, '#4a4038', 'b'); rect(b, f, PAINT, 15.0, 18.6, 0.1, 2.4, 2.61, '#6b5a46')
    return b.obj('YT_Apart5', angle=30)


def siding():
    """炭色のサイディングの2階建て（片流れ屋根）10x11"""
    b = HB(); w, d, C = 10.0, 11.0, '#4b4a4a'
    hs = [[(2.0, 2.6, 4.2, 5.6), (6.4, 8.0, 0.9, 2.2)], [(2, 3.6, 4.2, 5.4), (7, 8.6, 1.0, 2.2)], [(3, 5, 1, 2.2)], [(7.2, 7.8, 4.0, 5.4)]]
    for (f, L), q in zip(sides(w, d), hs):
        wall(b, f, TILE, 0, L, 0, 6.2, q, C, cy=(0.7,))
        for x in q: window(b, f, x, 0.08, C, '#d9dbd8', t=PAINT)
    A = [(-5.0, 6.2, 0), (5.0, 6.2, 0), (5.0, 7.9, 0), (-5.0, 6.7, 0)]; b.q(TILE, A, C); b.q(TILE, [(x, y, -d) for x, y, _ in A[::-1]], C); b.q(TILE, [(5, 6.2, 0), (5, 6.2, -d), (5, 7.9, -d), (5, 7.9, 0)], C); b.q(TILE, [(-5, 6.2, -d), (-5, 6.2, 0), (-5, 6.7, 0), (-5, 6.7, -d)], C)
    q = [(-5.5, 6.7, 0.5), (5.5, 8.02, 0.5), (5.5, 8.02, -d - 0.5), (-5.5, 6.7, -d - 0.5)]; b.q(METAL, q, '#2f3133'); b.q(FREE, [(x, y - 0.14, z) for x, y, z in q[::-1]], '#262728'); b.q(FREE, [(-5.5, 6.56, 0.5), (5.5, 7.88, 0.5), (5.5, 8.02, 0.5), (-5.5, 6.7, 0.5)], '#262728')
    b.tubeh(METAL, [(4.8, 0.1, 0.07), (4.8, 7.4, 0.07)], 0.04, 6, '#2b2c2d')
    return b.obj('YT_Siding', angle=30)


def oldshop():
    """こげ茶の腰屋根がかかる2軒つづきの古い店 18x9"""
    b = HB(); w, d, h, C = 18.0, 9.0, 7.0, '#e2dac8'
    hs = [[(0.8, 3.6, 0.2, 2.3), (4.6, 8.0, 0.4, 2.3), (9.8, 13.4, 0.4, 2.3), (14.4, 17.2, 0.2, 2.3), (1.2, 4.0, 3.9, 5.1), (5.0, 7.8, 3.9, 5.1), (10.2, 13.0, 3.9, 5.1), (14.0, 16.8, 3.9, 5.1)], [(2, 4, 3.9, 5.1)], [], [(5, 7, 3.9, 5.1)]]
    body(b, w, d, h, hs, C, frame='#5b5348', mull=(0.25, 0.5, 0.75), roof='#5a4038', cap=0.1)
    f, L = sides(w, d)[0]
    q = [f(-0.2, 5.35, 0.75), f(L + 0.2, 5.35, 0.75), f(L + 0.2, 7.3, 0.0), f(-0.2, 7.3, 0.0)]; b.q(METAL, q, '#5e3b33'); b.q(FREE, [f(L + 0.2, 5.35, 0), f(L + 0.2, 5.35, 0.75), f(-0.2, 5.35, 0.75), f(-0.2, 5.35, 0)][::-1], '#8a7a68')
    for i in range(37): x = i * L / 36; b.q(METAL, [f(x - 0.03, 5.38, 0.77), f(x + 0.03, 5.38, 0.77), f(x + 0.03, 7.3, 0.03), f(x - 0.03, 7.3, 0.03)], '#4b2d27')
    for x in (0.0, 8.9, L - 0.18): fbox(b, f, PAINT, x, x + 0.18, 0, 5.35, 0, 0.5, '#d3cab6', 'b')
    fbox(b, f, PAINT, 0.3, 8.7, 2.45, 3.35, 0, 0.35, '#2f2b28'); text(b, f, 'そば処', 4.5, 2.9, 0.62, '#f2efe6', 0.36, 0.03); fbox(b, f, PAINT, 9.3, 17.6, 2.45, 3.5, 0, 0.4, '#ecd21f'); text(b, f, 'お食事処', 13.4, 2.98, 0.72, '#1d5a3a', 0.41, 0.03)
    fbox(b, f, PAINT, 0.4, 4.4, 2.2, 2.44, 0, 0.9, '#2d4b3e')
    for x in (1.0, 12.0): b.bx(METAL, (x - 9 + 0, h + 0.1, -5), (x - 8.2, h + 1.0, -4.3), '#c9cbc6', '-y')
    return b.obj('YT_OldShop', angle=30)


def hotel():
    """ベージュの細長いホテル 11x20、10階。屋上に緑の文字"""
    b = HB(); w, d, F, C = 11.0, 20.0, 3.0, '#d8c3a2'; h = 10 * F + 0.6
    hs = [[(5.0, 6.0, k * F + 1.0, k * F + 2.1) for k in range(1, 10)] + [(1, 4, 0.2, 2.5), (6.5, 10, 0.2, 2.5)], [q for k in range(1, 10) for q in row(d, 7, 1.3, k * F + 0.9, k * F + 2.2)], [(5.0, 6.0, k * F + 1.0, k * F + 2.1) for k in range(1, 10)], [q for k in range(1, 10) for q in row(d, 7, 1.3, k * F + 0.9, k * F + 2.2)]]
    body(b, w, d, h, hs, C, frame='#6a6a66', cap=0.7)
    for f, L in sides(w, d):
        for k in range(1, 11): rect(b, f, PAINT, 0, L, k * F + 0.02, k * F + 0.08, 0.012, '#bda888')
    f = sides(w, d)
    for x in (1.2, 5.5, 9.8): b.bx(METAL, (x - 5.6, h, -0.5), (x - 5.4, h + 1.6, -0.35), '#9aa09f', '-y')
    text(b, f[0][0], 'HOTEL', 5.5, h + 1.9, 1.7, '#2f9a6a', -0.35, 0.14); b.bx(PAINT, (-2.5, h, -14), (2.5, h + 2.8, -8), C, '-y')
    return b.obj('YT_Hotel', angle=30)


def orangeshop():
    """オレンジの瓦を載せた2階建ての店 18x15。1階は板張りの看板帯"""
    b = HB(); w, d, h, C = 18.0, 15.0, 5.9, '#ece4d6'
    hs = [[(1.0, 3.4, 0.2, 2.2), (4.6, 6.0, 0.1, 2.2), (7.2, 10.4, 0.5, 2.2), (11.6, 14.0, 0.2, 2.2), (15, 17, 0.5, 2.2)] + [(x, x + 1.8, 3.9, 5.1) for x in (1.6, 5.8, 10.2, 14.4)], [(3, 5, 3.9, 5.1), (9, 11, 3.9, 5.1)], [(3, 5, 1, 2.2)], [(9, 11, 3.9, 5.1)]]
    for (f, L), q in zip(sides(w, d), hs):
        wall(b, f, PAINT, 0, L, 0, h, q, C, cy=(0.7,))
        for x in q: window(b, f, x, 0.1, C, '#5b4a3c', mull=(0.5,), t=PAINT)
    gable(b, w, d, h, 2.0, C, '#d2672a'); f, L = sides(w, d)[0]
    fbox(b, f, PAINT, 0, L + 0.1, 2.45, 3.45, 0, 0.3, '#8a5a38')
    for y in (2.68, 2.92, 3.18): rect(b, f, PAINT, 0, L, y, y + 0.025, 0.305, '#5f3c25')
    text(b, f, '住まいの工房', 8.4, 2.95, 0.6, '#fbf6ec', 0.31, 0.04)
    for i in range(12): y = i * 0.27; b.bx(METAL, (-w / 2 - 1.2, y + 0.18, -1.5 - i * 0.27 - 0.28), (-w / 2 - 0.1, y + 0.22, -1.5 - i * 0.27), '#6b625a')      # 外階段
    for x in (-1.2, -0.12): b.tubeh(METAL, [(-w / 2 + x, 1.0, -1.4), (-w / 2 + x, 4.2, -4.7)], 0.03, 5, '#6b625a'); b.tubeh(METAL, [(-w / 2 + x, 0.1, -1.4), (-w / 2 + x, 3.3, -4.7)], 0.05, 5, '#6b625a')
    return b.obj('YT_OrangeShop', angle=30)


def garage():
    """白い平屋の車庫。大きな開口と長い看板帯 16x18"""
    b = HB(); w, d, h, C = 16.0, 18.0, 5.0, '#eeede8'
    fs = sides(w, d)
    for f, L in fs[1:]: rect(b, f, PAINT, 0, L, 0, h, 0, C)
    f, L = fs[0]; wall(b, f, PAINT, 0, L, 0, h, [(1.0, 11.2, 0, 3.2), (12.2, 14.8, 0.1, 2.5)], C); rect(b, f, FREE, 1.0, 11.2, 0, 3.2, -3.5, '#54575a'); window(b, f, (12.2, 14.8, 0.1, 2.5), 0.1, C, '#3b3d3e', mull=(0.5,), t=PAINT)
    for x, s in ((1.0, 1), (11.2, -1)): q = [f(x, 0, 0), f(x, 0, -3.5), f(x, 3.2, -3.5), f(x, 3.2, 0)]; b.q(PAINT, q if s > 0 else q[::-1], '#b9b9b4')
    b.q(PAINT, [f(1.0, 3.2, 0), f(11.2, 3.2, 0), f(11.2, 3.2, -3.5), f(1.0, 3.2, -3.5)][::-1], '#a3a39e')
    fbox(b, f, PAINT, -0.6, L + 4.0, 3.6, 4.7, 0, 1.0, '#f6f5f1'); text(b, f, 'garage', 9.5, 4.15, 0.62, '#2f3234', 1.01, 0.03); top(b, w, d, h + 0.02, '#b9b9b2')
    for x in (0.4, L + 3.4): fbox(b, f, METAL, x, x + 0.16, 0, 3.6, 0.7, 0.86, '#d5d8d6', 'tb')
    return b.obj('YT_Garage', angle=30)


# =============================== 南側（右手）の建物 ===============================
def showroom():
    """黒い外壁と石調タイルのモデルハウス風の2階建て 26x12。深い軒"""
    b = HB(); w, d, h = 26.0, 12.0, 6.6; BK, ST = '#2c2d2e', '#6a655c'
    hs = [[(1.4, 2.0, 3.6, 5.8), (2.3, 2.9, 3.6, 5.8), (1.4, 2.0, 0.6, 2.7), (2.3, 2.9, 0.6, 2.7)] + [(9.2 + i * 1.0, 10.0 + i * 1.0, 3.6, 5.8) for i in range(5)] + [(9.2 + i * 1.0, 10.0 + i * 1.0, 0.5, 2.9) for i in range(5)] + [(17.0, 20.4, 0.1, 2.7), (21.6, 25.0, 3.4, 5.6)], [(3, 6, 3.4, 5.4)], [], [(3, 5, 3.4, 5.4)]]
    for (f, L), q in zip(sides(w, d), hs):
        wall(b, f, TILE, 0, L, 0, h, q, BK, cy=(0.7,), cu=(7.0, 16.0) if L > 20 else (), base=(lambda m, n: ST if 7.0 < m < 16.0 else BK) if L > 20 else None)
        for x in q: window(b, f, x, 0.14, BK, '#1c1d1e', t=PAINT)
    b.bx(PAINT, (-w / 2 - 0.9, h, -d - 0.9), (w / 2 + 0.9, h + 0.42, 1.5), '#232425', '', 0.0); b.q(PAINT, [(-w / 2 - 0.8, h - 0.01, 1.4), (-w / 2 - 0.8, h - 0.01, 0), (w / 2 + 0.8, h - 0.01, 0), (w / 2 + 0.8, h - 0.01, 1.4)], '#8a6a4a')
    f = sides(w, d)[0][0]; fbox(b, f, PAINT, 16.4, 21.2, 2.9, 3.1, 0, 1.6, '#232425')
    return b.obj('YT_Showroom', angle=30)


def cube():
    """白い箱形の住宅 9x9"""
    b = HB(); w, d, h, C = 9.0, 9.0, 6.4, '#eceae5'
    hs = [[(1.0, 2.9, 3.7, 5.0), (5.6, 7.8, 0.2, 2.2), (5.6, 7.8, 3.5, 5.4)], [(2, 2.7, 3.6, 5.2), (5.5, 7.0, 1.0, 2.1)], [(2, 4, 1, 2.1), (5, 7, 3.8, 5)], [(3, 3.7, 3.6, 5.2), (6, 7.4, 1, 2.1)]]
    body(b, w, d, h, hs, C, frame='#4c4f51', cap=0.35, roof='#a5a49e'); f = sides(w, d)[0][0]
    fbox(b, f, METAL, 5.2, 8.4, 3.2, 3.34, 0, 1.3, '#dcdad4'); fbox(b, f, METAL, 5.2, 8.4, 3.34, 4.3, 1.24, 1.3, '#8f9496', 'b'); fbox(b, f, PAINT, 3.3, 4.6, 0.05, 2.25, 0, 0.05, '#5a4638'); fbox(b, f, PAINT, 3.0, 4.9, 2.45, 2.58, 0, 1.0, '#4c4f51')
    return b.obj('YT_Cube', angle=30)


def corner():
    """歩道ぎわに建つ明るい灰色のサイディングの2階建て 18x10。たて樋・面格子・給湯器"""
    b = HB(); w, d, h, C = 18.0, 10.0, 6.0, '#c9c9c6'
    hs = [[(1.6, 3.0, 1.2, 2.3), (5.4, 6.9, 1.2, 2.3), (9.2, 10.7, 1.2, 2.3), (13.6, 15.4, 1.0, 2.3)] + [(x, x + 1.5, 3.9, 5.1) for x in (1.6, 5.4, 9.2, 13.8)], [(2, 3.6, 3.9, 5.1), (6, 7.6, 1.1, 2.3)], [(4, 6, 1, 2.2)], [(2.4, 4.0, 3.9, 5.1), (6.4, 7.8, 1.1, 2.3)]]
    for (f, L), q in zip(sides(w, d), hs):
        wall(b, f, TILE, 0, L, 0, h, q, C, cy=(0.4,), base=lambda m, n: '#8f8f8b' if n < 0.4 else C)
        for x in q: window(b, f, x, 0.08, C, '#3b2f28', t=PAINT)
        fbox(b, f, PAINT, 0, L, 3.05, 3.2, 0, 0.04, '#3a4048', 'lr')
        for x in (0.12, L - 0.12): fbox(b, f, PAINT, x - 0.08, x + 0.08, 0.4, h, 0, 0.05, '#3a4048', 'tb')
    f = sides(w, d)[0][0]
    for a, c, y0, y1 in hs[0][:3]:
        for i in range(8): x = a + 0.05 + i * (c - a - 0.1) / 7; fbox(b, f, METAL, x - 0.02, x + 0.02, y0 - 0.1, y1 + 0.1, 0.06, 0.1, '#33261f', 'tb')
    for x in (4.2, 12.2): b.tubeh(METAL, [f(x, 0.1, 0.09), f(x, 5.9, 0.09)], 0.05, 6, '#3a4048')
    fbox(b, f, METAL, 16.2, 16.9, 0.75, 1.75, 0, 0.26, '#e6e7e3')
    for x in (16.35, 16.55, 16.75): b.tubeh(METAL, [f(x, 0.05, 0.13), f(x, 0.75, 0.13)], 0.025, 5, '#e6e7e3')
    gable(b, w, d, h, 1.7, C, '#4d5056')
    return b.obj('YT_Corner', angle=30)


def cafe():
    """黒い平屋（片流れ屋根）の飲食店 14x11。緑ののぼり"""
    b = HB(); w, d, C = 14.0, 11.0, '#2f2a27'; H0, H1 = 5.6, 3.6
    hs = [[(1.2, 4.6, 0.8, 2.4), (5.6, 7.2, 0.1, 2.3), (8.2, 12.8, 0.8, 2.4)], [], [], []]
    fs = sides(w, d); f, L = fs[0]; wall(b, f, TILE, 0, L, 0, H0, hs[0], C)
    for x in hs[0]: window(b, f, x, 0.1, C, '#8a6a4a', mull=(0.33, 0.67), t=PAINT)
    rect(b, fs[2][0], TILE, 0, L, 0, H1, 0, C)
    b.q(TILE, [(7, 0, 0), (7, 0, -d), (7, H1, -d), (7, H0, 0)], C); b.q(TILE, [(-7, 0, -d), (-7, 0, 0), (-7, H0, 0), (-7, H1, -d)], C)
    q = [(-7.5, H0 + 0.2, 0.9), (7.5, H0 + 0.2, 0.9), (7.5, H1, -d - 0.5), (-7.5, H1, -d - 0.5)]; b.q(METAL, q, '#3f4042'); b.q(FREE, [(x, y - 0.18, z) for x, y, z in q[::-1]], '#231f1c'); b.q(FREE, [(-7.5, H0 + 0.02, 0.9), (7.5, H0 + 0.02, 0.9), (7.5, H0 + 0.2, 0.9), (-7.5, H0 + 0.2, 0.9)], '#231f1c')
    fbox(b, f, PAINT, 3.4, 10.6, 3.3, 4.5, 0, 0.12, '#b3352b'); text(b, f, 'お食事処', 7.0, 3.9, 0.85, '#fbf3df', 0.125, 0.04)
    for x in (-6.2, 6.4): b.tubeh(METAL, [(x, 0, 2.2), (x, 2.7, 2.2)], 0.015, 5, '#e6e6e2'); b.q(PAINT, [(x, 0.7, 2.2), (x + 0.5, 0.7, 2.2), (x + 0.5, 2.6, 2.2), (x, 2.6, 2.2)], '#7ab63a'); b.q(PAINT, [(x + 0.5, 0.7, 2.19), (x, 0.7, 2.19), (x, 2.6, 2.19), (x + 0.5, 2.6, 2.19)], '#7ab63a')
    return b.obj('YT_Cafe', angle=30)


def greybox():
    """高架橋の手前に建つ 灰褐色の3階建て 30x17"""
    b = HB(); w, d, h, C = 30.0, 17.0, 9.8, '#77706a'
    hs = [[(2, 3.4, 6.9, 7.7), (10, 11.4, 6.9, 7.7), (18, 19.4, 6.9, 7.7), (4, 5.4, 3.8, 4.8), (24, 26.6, 0.1, 2.4)], [(4, 5.2, 7, 8), (11, 12.2, 7, 8)], [], [(3.0, 5.4, 3.6, 5.0), (7.6, 8.2, 6.8, 8.1), (11.6, 12.5, 0.1, 2.2)]]
    body(b, w, d, h, hs, C, frame='#2c2e30', cap=0.35, capc='#5a5550'); f = sides(w, d)[3][0]; b.tubeh(METAL, [f(15.5, 0.1, 0.1), f(15.5, 9.8, 0.1)], 0.06, 6, '#5a5550')
    fbox(b, f, METAL, 13.4, 14.4, 0.3, 1.2, 0, 0.4, '#dfe0dc')
    return b.obj('YT_GreyBox', angle=30)


# =============================== ベルモールの映画館・フィットネス棟 ===============================
def cinema():
    """サーモンピンクの大壁に白い横縞。1階は白く、大きな告知板が並ぶ"""
    b = HB(); P = [(x - CIN[0], z - CIN[1]) for x, z in CINP]; H, G = 16.2, 4.4; SA, WH = '#d08a70', '#dfe0dd'
    for f, L in edges(P):
        front = f.N.z < -0.5
        if L < 2: rect(b, f, PAINT, 0, L, 0, H, 0, SA); continue
        rect(b, f, PAINT, 0, L, 0, G, 0, '#d9d7d0'); fbox(b, f, PAINT, 0, L, G, G + 1.0, 0, 0.9 if front else 0.25, '#e9e9e5', '')
        st = [(0, L * 0.24), (L * 0.78, L)] if L > 40 else []                                                             # 白い横縞の部分
        us = sorted({0, L, *[x for q in st for x in q]})
        for a, c in zip(us, us[1:]):
            if any(q[0] <= a and c <= q[1] for q in st):
                y = G + 1.0; n = 6; k = (H - y) / n
                for i in range(n): rect(b, f, PAINT, a, c, y + i * k, y + i * k + k * 0.36, 0, SA); rect(b, f, PAINT, a, c, y + i * k + k * 0.36, y + (i + 1) * k, 0, WH)
            else:
                m = max(1, round((c - a) / 9))
                for i in range(m): rect(b, f, PAINT, a + (c - a) * i / m, a + (c - a) * (i + 1) / m, G + 1.0, H, 0, SA)
                for i in range(1, m): x = a + (c - a) * i / m; rect(b, f, PAINT, x - 0.04, x + 0.04, G + 1.0, H, 0.012, '#b0705a')
        fbox(b, f, PAINT, 0, L, H, H + 0.4, -0.2, 0.12, '#b77660', 'lr'); b.q(PAINT, [f(L, H, -0.2), f(0, H, -0.2), f(0, H + 0.4, -0.2), f(L, H + 0.4, -0.2)], '#b77660')
        if L > 10:                                                                                                       # 屋上の目隠しルーバー
            n = int(L / 1.6)
            for i in range(n + 1): x = min(L - 0.1, 0.1 + i * 1.6); b.q(METAL, [f(x - 0.05, H + 0.4, -1.2), f(x + 0.05, H + 0.4, -1.2), f(x + 0.05, H + 2.2, -1.2), f(x - 0.05, H + 2.2, -1.2)], '#5f6467')
            for y in (H + 0.6, H + 1.3, H + 2.1): fbox(b, f, METAL, 0, L, y, y + 0.12, -1.22, -1.16, '#6b7073', 'lr')
        if front and L > 30:
            c = L / 2
            for i in range(5): x = L * (0.12 + i * 0.19); hs = (x - 3, x + 3, 0.2, 3.4); fbox(b, f, PAINT, hs[0] - 0.2, hs[1] + 0.2, 0, 3.6, 0, 0.1, '#8d8c86', 'b'); b.quad('LRT_HGlass', [f(hs[0], 0.2, 0.11), f(hs[1], 0.2, 0.11), f(hs[1], 3.4, 0.11), f(hs[0], 3.4, 0.11)])
            u = L * 0.60; fbox(b, f, PAINT, u - 8.5, u + 8.5, 11.2, 13.8, 0, 0.35, '#26282b'); text(b, f, 'CINEMAS', u, 12.5, 1.6, '#f4f4f0', 0.36, 0.1)       # f は左→右。通りから見て右寄りが映画館
            u = L * 0.36; text(b, f, 'FITNESS', u, 12.2, 1.9, '#e9e6da', 0.02, 0.25); text(b, f, 'スポーツクラブ', u, 14.3, 0.9, '#e9e6da', 0.02, 0.12)
            for u, w, y0, y1, bg, s, c2 in ((L * 0.30, 11, 2.0, 7.6, '#f1efe8', '会員募集中', '#b3252c'), (L * 0.52, 13, 1.6, 7.8, '#f1efe8', 'スポーツクラブ', '#b3252c'), (L * 0.80, 19, 1.2, 8.4, '#101318', 'LARGE SCREEN', '#cfe3f2')):
                fbox(b, f, PAINT, u - w / 2, u + w / 2, y0, y1, 1.0, 1.35, bg); fbox(b, f, PAINT, u - w / 2, u + w / 2, y1 - 1.0, y1, 1.35, 1.38, c2 if bg != '#101318' else '#1b222b', ''); text(b, f, s, u, y1 - 0.5, 0.7, '#ffffff', 1.39); r = random.Random(int(u))
                for i in range(9): x0 = u - w / 2 + 0.5 + (i % 3) * (w - 1) / 3; y = y0 + 0.4 + (i // 3) * (y1 - y0 - 1.8) / 3; rect(b, f, PAINT, x0, x0 + (w - 1) / 3 - 0.3, y, y + (y1 - y0 - 1.8) / 3 - 0.2, 1.36, r.choice(('#7fa9bd', '#d9b48a', '#8fb58a', '#c98a86', '#dfe5e8') if bg != '#101318' else ('#24425f', '#3f6f8f', '#8a7a52', '#1d2c3f')))
                for x in (u - w / 2 + 0.6, u + w / 2 - 0.6): fbox(b, f, METAL, x - 0.1, x + 0.1, 0, y0, 1.05, 1.25, '#8f9599', 'tb')
    slab(b, FREE, P, H + 0.05, '#a3a19a')
    for x, z, w, d, h in ((-30, 8, 16, 10, 3.4), (6, 14, 12, 12, 3.8), (30, 6, 14, 9, 3.0)): b.bx(PAINT, (x - w / 2, H, z - d / 2), (x + w / 2, H + h, z + d / 2), '#bfc2c1', '-y')
    return b.obj('YT_Cinema', angle=30)


CINP = [(-897.7, -128.2), (-907.7, -129.3), (-913.0, -118.7), (-918.6, -95.9), (-918.6, -95.0), (-918.8, -91.6), (-919.4, -84.0), (-914.5, -80.3), (-910.0, -76.5), (-856.8, -70.7), (-813.3, -65.8), (-814.0, -60.5), (-809.0, -60.0), (-808.5, -65.2), (-794.4, -63.7), (-794.1, -66.1), (-793.5, -70.4), (-793.0, -75.0), (-788.4, -112.2), (-787.9, -116.2)]

reset()
OB = [pole(MB(), False), pole(MB(), True), net('YT_NetW', 1.2, '#e6e8e6', '#eceeec'), net('YT_NetB', 1.5, '#1f2021', '#222324'), pipe(), vrail(), cone(), chev(), roadsign(), lattice(), vpier(), vpole(), tyres(), bluegate(), canopy(), *boards()]
small = list(OB)
big = [fn() for fn in (dealer, whitetower, apart5, siding, oldshop, hotel, orangeshop, garage, showroom, cube, corner, cafe, greybox)]; cine = [cinema()]
bake_ao(small, 0.55, 0.5, 16, None, span=30); bake_ao(big, 0.72, 1.7, 24, 0.0, span=60, skip=('LRT_HGlass', 'LRT_Letter')); bake_ao(cine, 0.7, 2.4, 20, 0.0, span=160, skip=('LRT_HGlass', 'LRT_Letter'))
OB += big + cine
for o in OB: print('@@', o.name, tri_count([o]))
if 'noexport' not in args(): export('yoto.glb', OB)
if 'norender' not in args():
    for i, o in enumerate(small): o.matrix_world = Matrix.Translation(((i % 9) * 6 - 24, -40 - (i // 9) * 10, 0))
    small[9].matrix_world = Matrix.Translation((60, 70, 0)); x = -120.0
    W = dict(YT_Dealer=50, YT_WhiteTower=18, YT_Apart5=22, YT_Siding=13, YT_OldShop=20, YT_Hotel=14, YT_OrangeShop=22, YT_Garage=22, YT_Showroom=29, YT_Cube=12, YT_Corner=20, YT_Cafe=17, YT_GreyBox=32)
    for o in big: w = W[o.name]; o.matrix_world = Matrix.Translation((x + w / 2, 0, 0)); x += w + 1
    cine[0].matrix_world = Matrix.Translation((0, 400, 0)) @ Matrix.Rotation(math.pi, 4, 'Z')
    stage(None, (-0.35, 0.7, 0.6)); bpy.ops.mesh.primitive_plane_add(size=3000, location=(0, 0, -0.02)); m = bpy.data.materials.new('_g'); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.2, 0.2, 0.19, 1); bpy.context.object.data.materials.append(m)
    c = bpy.data.objects.new('_cam', bpy.data.cameras.new('_cam')); bpy.context.scene.collection.objects.link(c); bpy.context.scene.camera = c; c.data.clip_end = 2000
    shot('yt_a', (-75, 7, 44), (-75, 6, 0), 20); shot('yt_b', (0, 7, 44), (0, 7, 0), 20); shot('yt_c', (85, 6, 48), (85, 4, 0), 18); shot('yt_small', (-2, 5, 68), (0, 3, 44), 22); shot('yt_cine', (0, 9, -300), (0, 9, -400), 20)
