"""建物の壁・窓・設備を組み立てる共通部品（build_buildings.py と build_landmarks.py で使う）

外壁 LRT_HWall の uv.x×8 は仕上げ：0=タイル(着色) 1=塗り壁(着色) 2=無着色 3=金属 4=タイル濃色(着色) 5=瓦屋根(無着色)
"""
from lrt_common import *

TILE, PAINT, FREE, METAL, DARK, ROOF = 0, 1, 2, 3, 4, 5
W0, W1 = '#e8e3d8', '#cfc8ba'            # 着色の元になる明るい壁色


class HB(MB):
    """仕上げの種類 t を uv に入れて面を作る"""
    t = TILE

    def face(s, idx, mat, col, smooth=False, uv=None):
        super().face(idx, mat, col, smooth, [(s.t / 8, 0.5)] * len(idx) if mat == 'LRT_HWall' else uv)

    def q(s, t, pts, col): s.t = t; s.quad('LRT_HWall', pts, col)

    def bx(s, t, lo, hi, col, skip='', bevel=0):
        """対角2点で箱。skip で見えない面を省く"""
        s.t = t; s.box('LRT_HWall', [(a + b) / 2 for a, b in zip(lo, hi)], [b - a for a, b in zip(lo, hi)], col, bevel, None, skip)

    def tubeh(s, t, pts, r, seg, col, caps='01'): s.t = t; s.tube('LRT_HWall', pts, r, seg, col, caps)


class Face:
    """壁の面：u=横（正面から見て左→右）, y=高さ, o=外への距離"""
    def __init__(s, O, U, N): s.O, s.U, s.N = Vector(O), Vector(U), Vector(N)
    def __call__(s, u, y, o=0.0): return s.O + s.U * u + Vector((0, y, 0)) + s.N * o


def rect(b, f, t, u0, u1, y0, y1, o, col): b.q(t, [f(u0, y0, o), f(u1, y0, o), f(u1, y1, o), f(u0, y1, o)], col)


def fbox(b, f, t, u0, u1, y0, y1, o0, o1, col, skip=''):
    """壁に付く箱（奥の面はいつも省く）。skip: l r t b"""
    rect(b, f, t, u0, u1, y0, y1, o1, col)
    if 'l' not in skip: b.q(t, [f(u0, y0, o0), f(u0, y0, o1), f(u0, y1, o1), f(u0, y1, o0)], col)
    if 'r' not in skip: b.q(t, [f(u1, y0, o1), f(u1, y0, o0), f(u1, y1, o0), f(u1, y1, o1)], col)
    if 't' not in skip: b.q(t, [f(u0, y1, o1), f(u1, y1, o1), f(u1, y1, o0), f(u0, y1, o0)], col)
    if 'b' not in skip: b.q(t, [f(u0, y0, o0), f(u1, y0, o0), f(u1, y0, o1), f(u0, y0, o1)], col)


def wall(b, f, t, u0, u1, y0, y1, holes, col, o=0.0, cu=(), cy=(), base=None):
    """穴のあいた壁。holes=[(u0,u1,y0,y1)]。cu, cy は影を細かく焼くための分割線"""
    us = sorted({u0, u1, *[h[0] for h in holes], *[h[1] for h in holes], *[c for c in cu if u0 < c < u1]})
    ys = sorted({y0, y1, *[h[2] for h in holes], *[h[3] for h in holes], *[c for c in cy if y0 < c < y1]})
    for i in range(len(us) - 1):
        for j in range(len(ys) - 1):
            m, n = (us[i] + us[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2
            if any(h[0] < m < h[1] and h[2] < n < h[3] for h in holes): continue
            rect(b, f, t, us[i], us[i + 1], ys[j], ys[j + 1], o, base(m, n) if base else col)


def window(b, f, h, d, rev, frame='#3b3d3e', mull=(), trans=(), fw=0.05, o=0.0, t=TILE, sill=None, glass=True):
    """奥まった窓：見込み（rev色）・枠・方立・無目・ガラス。d=壁面からガラスまでの深さ"""
    u0, u1, y0, y1 = h
    g = o - d
    b.q(t, [f(u0, y0, g), f(u0, y0, o), f(u0, y1, o), f(u0, y1, g)][::-1], rev)
    b.q(t, [f(u1, y0, o), f(u1, y0, g), f(u1, y1, g), f(u1, y1, o)][::-1], rev)
    b.q(t, [f(u0, y1, o), f(u1, y1, o), f(u1, y1, g), f(u0, y1, g)][::-1], rev)
    b.q(t, [f(u0, y0, g), f(u1, y0, g), f(u1, y0, o), f(u0, y0, o)][::-1], rev)
    if glass: b.quad('LRT_HGlass', [f(u0, y0, g), f(u1, y0, g), f(u1, y1, g), f(u0, y1, g)], '#ffffff')
    e = g + 0.045
    for a, c, p, r in ((u0, u1, y0, y0 + fw), (u0, u1, y1 - fw, y1), (u0, u0 + fw, y0 + fw, y1 - fw), (u1 - fw, u1, y0 + fw, y1 - fw)): rect(b, f, METAL, a, c, p, r, e, frame)
    for m in mull: x = u0 + (u1 - u0) * m; fbox(b, f, METAL, x - fw / 2, x + fw / 2, y0 + fw, y1 - fw, g, e + 0.02, frame, 'tb')
    for m in trans: y = y0 + (y1 - y0) * m; fbox(b, f, METAL, u0 + fw, u1 - fw, y - fw / 2, y + fw / 2, g, e + 0.01, frame, 'lr')
    if sill: fbox(b, f, FREE if sill[0] == '#' else t, u0 - 0.05, u1 + 0.05, y0 - 0.06, y0, o, o + 0.07, sill)


def aircon(b, x, y, z, s=1):
    """室外機：箱・吹き出し口の円・足"""
    b.bx(FREE, (x - 0.40, y + 0.05, z - 0.15), (x + 0.40, y + 0.63, z + 0.15), '#d9d8d0', '-y', 0.02)
    c = Vector((x - 0.09, y + 0.34, z + 0.153 * s))
    ids = [c + Vector((math.cos(a) * 0.215 * s, math.sin(a) * 0.215, 0)) for a in (i * math.pi / 5 for i in range(10))]
    b.t = FREE; b.face([b.add(p) for p in ids], 'LRT_HWall', '#4d5153')


def pipe(b, x, z, H, col='#a9a498'):
    b.tubeh(METAL, [(x, 0, z), (x, H, z)], 0.05, 6, col, '')


def rail(b, pts, y, h=1.1, n=2):
    for p, q in zip(pts, pts[1:]):
        for j in range(n): Y = y + h * (j + 1) / n; b.tubeh(METAL, [(p[0], Y, p[1]), (q[0], Y, q[1])], 0.022, 4, '#c3c7c8', '')
        L = math.hypot(q[0] - p[0], q[1] - p[1]); m = max(1, round(L / 1.6))
        for i in range(m + 1): x, z = p[0] + (q[0] - p[0]) * i / m, p[1] + (q[1] - p[1]) * i / m; b.tubeh(METAL, [(x, y, z), (x, y + h, z)], 0.02, 4, '#c3c7c8', '')


def hvac(b, x, z, w=1.0, y=0.18, fans=1):
    b.bx(FREE, (x - w / 2, y + 0.12, z - 0.42), (x + w / 2, y + 1.35, z + 0.42), '#c9cbc6', '-y', 0.03)
    for i in range(6): X = x - w / 2 + 0.08 + i * (w - 0.16) / 6; b.q(FREE, [(X, y + 0.25, z + 0.424), (X + (w - 0.16) / 6 - 0.03, y + 0.25, z + 0.424), (X + (w - 0.16) / 6 - 0.03, y + 1.05, z + 0.424), (X, y + 1.05, z + 0.424)], '#6e7272')
    for j in range(fans):
        c = Vector((x + (j - (fans - 1) / 2) * w / fans, y + 1.352, z)); r = min(0.34, w / fans * 0.42)
        b.t = METAL; b.face([b.add(c + Vector((math.cos(a) * r, 0, -math.sin(a) * r))) for a in (i * math.pi / 5 for i in range(10))], 'LRT_HWall', '#3f4345')
    for s in (-1, 1): b.bx(METAL, (x + s * w * 0.4 - 0.05, y - 0.02, z - 0.45), (x + s * w * 0.4 + 0.05, y + 0.12, z + 0.45), '#8f9393', '-y')


# --- 看板の文字と多角形の敷地 -----------------------------------------------------------
FONTS = {}


def text(b, f, s, u, y, h, col, o=0.0, depth=0.0, mat='LRT_Letter', width=None):
    """面 f の (u, y) を中心に、高さ h の文字を置く。depth>0 で側面つきの立体文字"""
    if 'f' not in FONTS:
        FONTS['f'] = bpy.data.fonts.load(os.path.join(os.environ.get('WINDIR', 'C:/Windows'), 'Fonts', 'BIZ-UDGothicB.ttc'))
    # 1文字ずつ形にして並べる。英数字は等幅の字間が間延びするので、字の幅に合わせて詰める
    G, x = [], 0.0
    for ch in s:
        if ch in ' \u3000': x += 0.38; continue
        key = (ch, bool(depth), round(depth / h, 3))
        if key not in FONTS:
            c = bpy.data.curves.new('_t', 'FONT'); c.body, c.font, c.size, c.resolution_u, c.fill_mode = ch, FONTS['f'], 1.0, 2, 'FRONT' if depth else 'BOTH'
            c.extrude = depth / 2 / h if depth else 0
            q = bpy.data.objects.new('_t', c); bpy.context.scene.collection.objects.link(q); bpy.context.view_layer.update()
            e = q.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = e.to_mesh()
            FONTS[key] = [tuple(v.co) for v in me.vertices], [tuple(p.vertices) for p in me.polygons]
            e.to_mesh_clear(); bpy.data.objects.remove(q); bpy.data.curves.remove(c)
        V, T = FONTS[key]
        a0, a1 = min(v[0] for v in V), max(v[0] for v in V)
        if ord(ch) < 0x250: G.append((V, T, x - a0 + 0.045)); x += a1 - a0 + 0.09
        else: G.append((V, T, x)); x += 1.0
    A = [(v[0] + d, v[1]) for V, _, d in G for v in V]
    x0, x1, y0, y1 = min(p[0] for p in A), max(p[0] for p in A), min(p[1] for p in A), max(p[1] for p in A)
    kx = min(1.0, width / ((x1 - x0) * h)) if width else 1.0
    for V, T, d in G:
        ids = [b.add(f(u + (v[0] + d - (x0 + x1) / 2) * h * kx, y + (v[1] - (y0 + y1) / 2) * h, o + v[2] * h + depth / 2)) for v in V]
        for p in T: b.face([ids[i] for i in p], mat, col)
    return (x1 - x0) * h * kx


def area(P): return sum(a[0] * c[1] - c[0] * a[1] for a, c in zip(P, P[1:] + P[:1])) / 2


def edges(P):
    """敷地の多角形 [(x, z)] の各辺を、外向きの壁の面として返す [(面, 長さ)]"""
    P = P[::-1] if area(P) > 0 else P
    out = []
    for a, c in zip(P, P[1:] + P[:1]):
        L = math.hypot(c[0] - a[0], c[1] - a[1]); u = ((c[0] - a[0]) / L, (c[1] - a[1]) / L)
        out.append((Face((a[0], 0, a[1]), (u[0], 0, u[1]), (-u[1], 0, u[0])), L))
    return out


def slab(b, t, P, y, col, mat='LRT_HWall', down=False):
    """水平な多角形"""
    from mathutils.geometry import tessellate_polygon
    b.t = t
    ids = [b.add((p[0], y, p[1])) for p in P]
    for tr in tessellate_polygon([[Vector((p[0], p[1], 0)) for p in P]]):
        a = area([P[i] for i in tr]); q = list(tr) if (a < 0) != down else list(tr)[::-1]
        b.face([ids[i] for i in q], mat, col)
