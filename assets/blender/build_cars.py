"""並走車・対向車 traffic_cars.glb: [norender] [noexport] [only=...]

ボディは「かご」（窓・柱・屋根の線に沿った格子）を細分割曲面でなめらかにし、タイヤハウスはブーリアンで抜く。
灯火・ドアの筋・グリル・モールは、できた曲面へ投影して貼る。
車は x=前、原点＝接地面の中心。車輪は共通の Wheel を4つ置く（回転はゲーム側）。
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lrt_common import *

GLASS, TRIM = '#0c1115', '#15171a'
# x: 後端 / 後窓下 / 後窓上 / 前窓上 / 前窓下 / 前端。L,W,wb,r はゲーム側 CARS と同じ
CARS = {
    'sedan': dict(L=2.28, W=0.88, wb=1.36, r=0.33, nose=0.70, cowl=0.93, belt=0.93, belt2=0.98, roof=1.44, tail=1.02, xb0=-1.66, xb1=-0.86, xf1=0.10, xf0=1.06, top=0.60, pil=[-0.36], trunk=1),
    'hatch': dict(L=2.02, W=0.85, wb=1.26, r=0.32, nose=0.72, cowl=0.96, belt=0.96, belt2=1.03, roof=1.51, tail=1.03, xb0=-1.90, xb1=-1.44, xf1=0.16, xf0=1.08, top=0.60, pil=[-0.34, -1.16], trunk=0),
    'suv': dict(L=2.25, W=0.92, wb=1.36, r=0.37, nose=0.90, cowl=1.09, belt=1.09, belt2=1.15, roof=1.67, tail=1.14, xb0=-2.12, xb1=-1.66, xf1=0.16, xf0=1.04, top=0.66, pil=[-0.36, -1.28], trunk=0),
    'van': dict(L=2.35, W=0.87, wb=1.42, r=0.33, nose=0.84, cowl=1.03, belt=1.02, belt2=1.03, roof=1.84, tail=1.06, xb0=-2.26, xb1=-2.06, xf1=0.80, xf0=1.74, top=0.70, pil=[0.18, -1.12], trunk=0),
    'kei': dict(L=1.70, W=0.74, wb=1.18, r=0.29, nose=0.84, cowl=0.99, belt=0.98, belt2=0.99, roof=1.77, tail=1.02, xb0=-1.64, xb1=-1.52, xf1=0.60, xf0=1.12, top=0.62, pil=[-0.24, -1.00], trunk=0),
}


def body(name, D):
    """細分割曲面のボディ。返り値は (メッシュオブジェクト, 投影用 BVH)"""
    L, W, wb, r = D['L'], D['W'], D['wb'], D['r']
    arch = r + 0.062
    def wid(x):
        e = abs(x) / L
        return W * (1 - 0.030 * e ** 2 - 0.085 * e ** 7)
    def belt(x):
        return lerp(D['belt'], D['belt2'], clamp((x - D['xf0']) / (D['xb0'] - D['xf0']), 0, 1))
    def lerp(a, b, t): return a + (b - a) * t
    def low(x, w, yb):
        """サイドの4点（裾→最大幅→肩）"""
        e = abs(x) / L
        y0 = 0.20 + 0.05 * e ** 8
        return [(x, y0, w * 0.93), (x, y0 + 0.13, w * 0.985), (x, lerp(y0, yb, 0.62), w * 1.0), (x, yb - 0.065, w * 0.972)]
    cols = []   # 各列 9点
    def hoodcol(x, yh, crown):
        w = wid(x)
        return low(x, w, yh) + [(x, yh, w * 0.925), (x, yh + crown * 0.45, w * 0.83), (x, yh + crown * 0.75, w * 0.70), (x, yh + crown, w * 0.36), (x, yh + crown * 1.08, 0)]
    def roofcol(xl, xt, yr, bul=0.0, yb=None):
        w = wid(xl); yb = yb or belt(xl); t = D['top']
        return low(xl, w, yb) + [(xl, yb, w * 0.925), (xt, yr - 0.075, t + 0.055), (xt + bul * 0.25, yr - 0.022, t - 0.05), (xt + bul * 0.8, yr + 0.004, t * 0.5), (xt + bul, yr + 0.012, 0)]
    xf0, xf1, xb0, xb1 = D['xf0'], D['xf1'], D['xb0'], D['xb1']
    hy = lambda x: D['cowl'] - (D['cowl'] - D['nose']) * ((x - xf0) / (L - xf0)) ** 1.8
    # 後ろ
    tb = 0.02
    cols.append(hoodcol(-L, D['tail'] - (0.07 if D['trunk'] else 0.02), tb)); tag = ['b']
    if xb0 + L > 0.30:
        for x in (-L + 0.10, (-L + xb0) / 2): cols.append(hoodcol(x, D['tail'] - 0.012, 0.03)); tag.append('b')
    cols.append(hoodcol(xb0, D['tail'], 0.03)); tag.append('rg')
    cols.append(roofcol(max(xb0 + 0.16, lerp(xb0, xb1, 0.72)), xb1, D['roof'] - 0.035, -0.05)); tag.append('c')
    P = sorted(D['pil'])
    for p in P:
        for q, t in ((p - 0.05, 'p'), (p + 0.05, 'c')):
            u = clamp((q - xb1) / (xf1 - xb1), 0, 1)
            cols.append(roofcol(q, q, D['roof'] - 0.035 + 0.05 * math.sin(math.pi * u) ** 0.8)); tag.append(t)
    m = (P[-1] + xf1) / 2
    if xf1 - P[-1] > 0.42: cols.append(roofcol(m, m, D['roof'] + 0.008)); tag.append('c')
    cols.append(roofcol(lerp(xf0, xf1, 0.55), xf1, D['roof'] - 0.032, 0.07)); tag.append('fg')
    c = hoodcol(xf0, D['cowl'], 0.02)
    c = c[:5] + [(x + 0.03 * (1 - (z / W) ** 2) * 2, y, z) for x, y, z in c[5:]]
    cols.append(c); tag.append('b')
    for x in ((xf0 + L) / 2, L - 0.26, L - 0.07):
        if x > cols[-1][0][0] + 0.10: cols.append(hoodcol(x, hy(x), 0.045)); tag.append('b')
    cols.append(hoodcol(L, hy(L) - 0.05, 0.02)); tag.append('b')
    n = len(cols)
    V, F, M = [], [], []
    G = [[None] * 17 for _ in range(n)]
    for i, c in enumerate(cols):
        for j in range(9):
            x, y, z = c[j]
            G[i][j] = len(V); V.append((x, y, z))
        for j in range(8):
            x, y, z = c[j]
            G[i][16 - j] = len(V); V.append((x, y, -z))
    for i in range(n - 1):
        for j in range(16):
            k = min(j, 15 - j)
            mat = 0
            if k == 4 and tag[i] in ('c', 'fg'): mat = 1
            if k == 4 and tag[i] == 'p': mat = 1
            if k in (6, 7) and tag[i] in ('fg', 'rg'): mat = 1
            if k == 4 and tag[i] == 'rg' and not D['trunk']: mat = 1
            F.append((G[i][j], G[i + 1][j], G[i + 1][j + 1], G[i][j + 1])); M.append(mat)
    # 前後の面
    for i, s in ((0, -1), (n - 1, 1)):
        g = [[None] * 9 for _ in range(5)]
        for j in range(5):
            for a in range(9):
                if j == 4: g[j][a] = G[i][4 + a]
                elif a == 0: g[j][a] = G[i][j]
                elif a == 8: g[j][a] = G[i][16 - j]
                else:
                    zt = V[G[i][4 + a]][2]
                    x, y, z = V[G[i][j]]
                    z = zt / V[G[i][4]][2] * z
                    g[j][a] = len(V); V.append((x + s * 0.055 * (1 - (z / W) ** 2), y, z))
        for a in range(1, 8):
            x, y, z = V[g[4][a]]; V[g[4][a]] = (x + s * 0.035 * (1 - (z / W) ** 2), y, z)
        for j in range(4):
            for a in range(8):
                q = (g[j][a], g[j][a + 1], g[j + 1][a + 1], g[j + 1][a])
                F.append(q if s > 0 else q[::-1]); M.append(0)
        rim = [g[0][a] for a in range(9)]
        if i == 0: r0 = rim
        else: r1 = rim
    # 床
    lo = [G[i][0] for i in range(n)]; lo2 = [G[i][16] for i in range(n)]
    F.append(tuple(lo[::-1] + r0[1:-1] + lo2 + r1[1:-1][::-1])); M.append(2)
    me = bpy.data.meshes.new(name)
    me.from_pydata([(x, -z, y) for x, y, z in V], [], F)
    for q in ('LRT_CarPaint', 'LRT_Gloss', 'LRT_Plain'): me.materials.append(material(q))
    me.polygons.foreach_set('material_index', M)
    me.polygons.foreach_set('use_smooth', [True] * len(F))
    cr = me.attributes.new('crease_edge', 'FLOAT', 'EDGE')
    fl = set(F[-1])
    fe = {tuple(sorted((F[-1][k], F[-1][(k + 1) % len(F[-1])]))) for k in range(len(F[-1]))}
    fm = {}
    for f, m_ in zip(F, M):
        for k in range(len(f)): fm.setdefault(tuple(sorted((f[k], f[(k + 1) % len(f)]))), set()).add(m_)
    for e in me.edges:
        k = tuple(sorted(e.vertices))
        cr.data[e.index].value = 1.0 if k in fe else (0.45 if fm.get(k) == {0, 1} else 0.0)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.objects.active = o
    # 法線の手本（細かい分割）と、実際に使う粗い分割
    hi = o.copy(); hi.data = me.copy(); bpy.context.scene.collection.objects.link(hi)
    for q, lv in ((hi, 3), (o, 1)):
        m_ = q.modifiers.new('s', 'SUBSURF'); m_.levels = m_.render_levels = lv
    dg = bpy.context.evaluated_depsgraph_get()
    ev = hi.evaluated_get(dg).data
    hv = [v.co.copy() for v in ev.vertices]
    bvh = BVHTree.FromPolygons(hv, [tuple(p.vertices) for p in ev.polygons])
    hn = [v.normal.copy() for v in ev.vertices]
    hf = [tuple(p.vertices) for p in ev.polygons]
    cut = []
    for c in (wb, -wb):
        for s in (1, -1):
            bpy.ops.mesh.primitive_cylinder_add(vertices=26, radius=arch, depth=0.42, location=(c, s * (W - 0.05), r + 0.012), rotation=(math.pi / 2, 0, 0))
            q = bpy.context.object; q.data.materials.append(material('LRT_Plain')); cut.append(q)
            m_ = o.modifiers.new('b', 'BOOLEAN'); m_.operation = 'DIFFERENCE'; m_.object = q; m_.solver = 'EXACT'
    dg = bpy.context.evaluated_depsgraph_get()
    res = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    for q in cut + [hi, o]: bpy.data.objects.remove(q)
    return res, bvh, hn, hv, hf


def car(name, D):
    from mathutils.interpolate import poly_3d_calc
    L, W, wb, r = D['L'], D['W'], D['wb'], D['r']
    res, bvh, hn, hv, hf = body(name, D)
    b = MB()
    arch = r + 0.062
    names = [m.name for m in res.materials]
    ids = {}
    def snap(co):   # 細かい曲面の法線を写す
        loc, _, fi, d = bvh.find_nearest(co)
        f = hf[fi]
        w = poly_3d_calc([hv[i] for i in f], loc)
        n = Vector()
        for i, k in zip(f, w): n += hn[i] * k
        return Vector((n.x, n.z, -n.y)).normalized()
    for p in res.polygons:
        mt = names[p.material_index]
        c = p.center
        well = mt == 'LRT_Plain'
        col = '#ffffff' if mt == 'LRT_CarPaint' else GLASS if mt == 'LRT_Gloss' else '#0a0b0c'
        idx = []
        for vi in p.vertices:
            k = (vi, mt)
            if k not in ids:
                co = res.vertices[vi].co
                j = b.add((co.x, co.z, -co.y)); ids[k] = j
                if not well: b.vn[j] = snap(co)
            idx.append(ids[k])
        b.face(idx, mt, col, not well)
    # ---- 曲面への投影
    def ray(o, d):
        h = bvh.ray_cast(Vector((o[0], -o[2], o[1])), Vector((d[0], -d[2], d[1])))
        if h[0] is None: return None
        return Vector((h[0].x, h[0].z, -h[0].y)), Vector((h[1].x, h[1].z, -h[1].y))
    side = lambda x, y, s: ray((x, y, s * 4), (0, 0, -s))
    front = lambda z, y: ray((8, y, z), (-1, 0, 0))
    rear = lambda z, y: ray((-8, y, z), (1, 0, 0))
    topd = lambda x, z: ray((x, 5, z), (0, -1, 0))
    def fan(sg, a, y, s):  # 角に回り込む水平の放射
        C = Vector((sg * (L - 0.62), y, 0)); d = Vector((sg * math.cos(a), 0, s * math.sin(a)))
        return ray(C + d * 5, -d)
    def patch(mat, col, G, off=0.004):
        """G=[[(点, 法線)]] の格子を貼る"""
        if any(q is None for g in G for q in g): return
        I = [[b.add(p + n * off) for p, n in g] for g in G]
        for g, q in zip(I, G):
            for k, (_, n) in zip(g, q): b.vn[k] = n
        for i in range(len(I) - 1):
            for j in range(len(I[0]) - 1):
                f = [I[i][j], I[i][j + 1], I[i + 1][j + 1], I[i + 1][j]]
                pv = [b.v[k] for k in f]
                nn = (pv[1] - pv[0]).cross(pv[3] - pv[0])
                b.face(f if nn.dot(G[i][j][1]) > 0 else f[::-1], mat, col, True)
    def line(P, w, col, mat='LRT_Plain', off=0.003):
        P = [q for q in P if q]
        if len(P) < 2: return
        A, B = [], []
        for i, (p, n) in enumerate(P):
            d = (P[min(i + 1, len(P) - 1)][0] - P[max(0, i - 1)][0]).normalized()
            t = n.cross(d).normalized() * w / 2
            A.append((p - t, n)); B.append((p + t, n))
        patch(mat, col, [A, B], off)
    seq = lambda a, c, n: [a + (c - a) * i / n for i in range(n + 1)]
    GAP = '#101214'
    bl = lambda x: D['belt'] + (D['belt2'] - D['belt']) * clamp((x - D['xf0']) / (D['xb0'] - D['xf0']), 0, 1)
    P0 = D['pil'][0]
    yf = D['nose']
    tall = D['roof'] > 1.5
    for s in (1, -1):
        # ドアの筋
        xa = min(D['xf0'] - 0.16, wb - arch - 0.05)
        line([side(xa + 0.06 * (1 - t) ** 2, 0.27 + (bl(xa) - 0.31) * t, s) for t in seq(0, 1, 5)], 0.010, GAP)
        line([side(P0, y, s) for y in seq(0.27, bl(P0) - 0.02, 4)], 0.010, GAP)
        xr = -wb + arch * 0.55
        line([side(xr - 0.10 * t + (0.24 * max(0, 0.45 - t) ** 1.2 * 2), 0.27 + (bl(xr) - 0.31) * t, s) for t in seq(0, 1, 6)], 0.010, GAP)
        line([side(x, 0.27, s) for x in seq(-wb + arch + 0.04, wb - arch - 0.02, 5)], 0.010, GAP)
        # サイドシルの黒、窓下のモール
        patch('LRT_Plain', TRIM, [[side(x, y, s) for x in seq(-wb + arch + 0.02, wb - arch - 0.02, 5)] for y in (0.215, 0.255)])
        line([side(x, bl(x) + 0.004, s) for x in seq(D['xb0'] + 0.10 if not D['trunk'] else D['xb0'] + 0.18, D['xf0'] - 0.10, 10)], 0.016, '#14171a' if name in ('kei', 'van') else '#aab0b5', 'LRT_Metal')
        # 窓の柱（黒い樹脂）
        for p in D['pil'] + ([D['xf0'] - 0.42] if name in ('van', 'kei') else []):
            y1p = D['roof'] - 0.10
            line([side(p, y, s) for y in seq(bl(p) + 0.02, y1p, 4)], 0.075 if p in D['pil'] else 0.035, '#2b2f33', off=0.005)
        # 取っ手
        for x in (P0 + 0.17, (P0 - 0.78 if not name == 'kei' else P0 - 0.66)):
            q = side(x, bl(x) - 0.135, s)
            if q: b.box('LRT_CarPaint', q[0] + q[1] * 0.018, (0.17, 0.026, 0.024), '#ffffff', bevel=0.009); line([side(x + d, bl(x) - 0.145, s) for d in (-0.07, 0.07)], 0.05, '#2a2d30')
        # ドアミラー
        mx = D['xf0'] - 0.24
        q = side(mx, bl(mx) + 0.03, s)
        zz = abs(q[0].z) if q else W
        b.box('LRT_Plain', (mx + 0.01, bl(mx) + 0.055, s * (zz + 0.03)), (0.05, 0.03, 0.10), TRIM)
        b.ball('LRT_CarPaint', (mx, bl(mx) + 0.115, s * (zz + 0.125)), (0.075, 0.072, 0.105), '#ffffff', 10, 6)
        b.quad('LRT_Metal', [(mx - 0.066, bl(mx) + 0.115 + v, s * (zz + 0.125) + u * s) for u, v in (((-0.075, -0.045), (0.075, -0.045), (0.075, 0.045), (-0.075, 0.045)) if s < 0 else ((0.075, -0.045), (-0.075, -0.045), (-0.075, 0.045), (0.075, 0.045)))], '#b8c4cc')
        # 前照灯：黒いハウジングの中に光る帯
        hh = 0.15 if tall else 0.125
        y1 = yf - 0.055
        slim = name in ('sedan', 'suv')
        A = seq(0.50 if slim else 0.62, 1.12, 14)
        patch('LRT_Gloss', '#16191d', [[fan(1, a, y1 - hh * (1 - t) * (0.72 + 0.28 * (1 - i / 14) if slim else 1) , s) for i, a in enumerate(A)] for t in (0, 0.5, 1)], 0.007)
        patch('LRT_Head', '#ffffff', [[fan(1, a, y1 - hh * (0.70 - 0.40 * t), s) for a in seq(A[0] + 0.05, 0.92, 10)] for t in (0, 1)], 0.011)
        patch('LRT_Metal', '#c9d0d4', [[fan(1, a, y1 - 0.016 - 0.02 * t, s) for a in seq(A[0] + 0.03, 1.06, 10)] for t in (0, 1)], 0.010)
        # フォグ・バンパーの黒
        patch('LRT_Plain', TRIM, [[fan(1, a, 0.36 + 0.12 * t, s) for a in seq(0.72, 0.92, 7)] for t in (0, 0.5, 1)], 0.008)
        # 尾灯
        ty = D['tail'] - 0.05
        if tall:
            patch('LRT_Tail', '#ffffff', [[fan(-1, a, ty - 0.24 + 0.26 * t, s) for a in seq(0.84, 1.10, 10)] for t in (0, 0.5, 1)], 0.009)
            patch('LRT_Metal', '#d8c8c4', [[fan(-1, a, ty - 0.30 + 0.05 * t, s) for a in seq(0.84, 1.10, 10)] for t in (0, 1)], 0.009)
        else:
            patch('LRT_Tail', '#ffffff', [[fan(-1, a, ty - 0.15 + 0.10 * t, s) for a in seq(0.56, 1.14, 14)] for t in (0, 1)], 0.009)
        # ボンネットの筋
        line([topd(x, s * W * (0.80 - 0.06 * (x - D['xf0']) / (L - D['xf0']))) for x in seq(D['xf0'] + 0.03, L - 0.12, 6)], 0.009, GAP)
        # タイヤハウスの縁
        lip = '#131518' if name == 'suv' else None
        if lip:
            for c in (wb, -wb):
                line([side(c + (arch + 0.030) * math.cos(a), r + (arch + 0.030) * math.sin(a), s) for a in seq(-0.18, math.pi + 0.18, 16)], 0.062, lip)
    zs = seq(-1, 1, 12)
    # 顔：グリル・下の開口・ナンバー
    gw = 0.50 if name in ('sedan', 'suv', 'hatch') else 0.42
    gy = (yf - 0.20, yf - 0.075) if name != 'suv' else (yf - 0.30, yf - 0.07)
    patch('LRT_Gloss', '#0d0f11', [[front(W * gw * z * (0.92 + 0.08 * t), gy[0] + (gy[1] - gy[0]) * t) for z in zs] for t in (0, 0.5, 1)])
    for k in range(1, 4): line([front(W * gw * z * 0.93, gy[0] + (gy[1] - gy[0]) * k / 4) for z in zs], 0.009, '#8f969b', 'LRT_Metal', 0.007)
    patch('LRT_Plain', '#0b0c0d', [[front(W * 0.62 * z * (0.92 + 0.08 * t), 0.27 + 0.13 * t) for z in zs] for t in (0, 1)])
    e = front(0, (gy[0] + gy[1]) / 2)
    b.ball('LRT_Metal', e[0] + Vector((0.006, 0, 0)), (0.008, 0.036, 0.048), '#e2e6e8', 10, 4)
    line([topd(L - 0.12 + 0.05 * (1 - z * z), W * 0.74 * z) for z in zs], 0.009, GAP)
    # 後ろ：ナンバー・バンパー・ハッチの筋
    pl = '#f0cf2e' if name == 'kei' else '#eef0ee'
    e = front(0, 0.47); b.box('LRT_Plain', e[0] + Vector((0.012, 0, 0)), (0.012, 0.165, 0.33), pl)
    py = D['tail'] - (0.30 if D['trunk'] else 0.36)
    e = rear(0, py)
    patch('LRT_Plain', TRIM, [[rear(0.24 * z, py + 0.115 * t) for z in seq(-1, 1, 2)] for t in (-1, 1)])
    b.box('LRT_Plain', e[0] + Vector((-0.014, 0, 0)), (0.012, 0.165, 0.33), pl)
    patch('LRT_Plain', TRIM, [[rear(W * 0.78 * z, 0.27 + 0.10 * t) for z in zs] for t in (0, 1)])
    line([rear(W * 0.80 * z, 0.52 if not D['trunk'] else 0.60) for z in zs], 0.010, GAP)
    for s in (1, -1): line([rear(s * W * 0.80, y) for y in seq(0.52, D['tail'] - 0.34, 3)], 0.010, GAP)
    # ワイパー
    for z0, z1 in ((0.42, -0.06), (-0.06, -0.52)):
        P = [topd(D['xf0'] - 0.02 - 0.05 * t, z0 + (z1 - z0) * t) for t in seq(0, 1, 3)]
        if all(P): b.tube('LRT_Plain', [p + n * 0.012 for p, n in P], 0.008, 4, '#0a0b0c', caps='')
    if name in ('kei', 'van', 'suv', 'hatch'):  # 屋根後端のひさし
        x = D['xb1']
        P = [topd(x + 0.02, z * D['top'] * 0.92) for z in zs]
        if all(P): b.loft([[p + Vector((0.05, 0.004, 0)), p + Vector((-0.12, 0.004, 0)), p + Vector((-0.12, -0.02, 0)), p + Vector((0.02, -0.02, 0))] for p, n in P], lambda i, j: ('LRT_CarPaint', '#ffffff'), closed=True, smooth=False, flip=True)
    return b.obj('Car_' + name, angle=40)


def wheel():
    """半径1・幅1に正規化した車輪（z が車軸）。外側は +z"""
    b = MB()
    T = Matrix.Rotation(math.pi / 2, 4, 'X')
    b.lathe('LRT_Plain', [(0.66, -0.5), (0.94, -0.5), (0.99, -0.40), (1.0, -0.25), (1.0, 0.25), (0.99, 0.40), (0.94, 0.5), (0.72, 0.5)], 22, '#17181a', T)
    b.lathe('LRT_Metal', [(0.72, 0.50), (0.69, 0.46), (0.665, 0.10), (0.0001, 0.06)], 22, lambda i, j: ('#c4c9cc', '#8c9195', '#1b1d1f')[i], T)
    for i in range(5):                                       # 2本組のスポーク
        for d in (-0.17, 0.17):
            a = i * 2 * math.pi / 5 + d
            u, w = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
            a0 = i * 2 * math.pi / 5 + d * 0.75
            p0 = Vector((math.cos(a0), math.sin(a0), 0)) * 0.13
            p1 = u * 0.69
            R = [[p0 - w * 0.050 + Vector((0, 0, 0.44)), p0 + w * 0.050 + Vector((0, 0, 0.44)), p0 + w * 0.065 + Vector((0, 0, 0.26)), p0 - w * 0.065 + Vector((0, 0, 0.26))],
                 [p1 - w * 0.040 + Vector((0, 0, 0.47)), p1 + w * 0.040 + Vector((0, 0, 0.47)), p1 + w * 0.055 + Vector((0, 0, 0.30)), p1 - w * 0.055 + Vector((0, 0, 0.30))]]
            b.loft(R, lambda i, j: ('LRT_Metal', '#c9ced1') if j != 2 else None, closed=True, smooth=False, flip=True)
    b.lathe('LRT_Metal', [(0.17, 0.20), (0.165, 0.44), (0.12, 0.47), (0.0001, 0.475)], 12, '#d5d9db', T)
    return b.obj('Wheel', angle=30)


def big(kind):
    """路線バス（長さ10.5m）と2t箱トラック（長さ6.2m）。角を丸めた断面を積む"""
    b = MB()
    bus = kind == 'Bus'
    L, W, H, ax, ar = (5.25, 1.23, 3.06, (3.1, -2.9), 0.57) if bus else (3.10, 0.94, 2.22, (2.16, -1.55), 0.46)
    ar0 = ar - 0.09
    WHT = '#f1efe8'
    x0 = -L if bus else 1.30
    def ring(x):
        e = clamp((x - (L - 0.28)) / 0.28, 0, 1) if x > 0 else (clamp((-L + 0.16 - x) / 0.16, 0, 1) if bus else 0)
        k = 1 - math.sqrt(max(0, 1 - e * e * 0.98))
        w = W * (1 - 0.13 * k)
        lo = 0.30
        for c in ax:
            if abs(x - c) < ar + 1e-6: lo = max(lo, ar0 + math.sqrt(max(0, ar * ar - (x - c) ** 2)))
        rake = 0 if bus else 1
        def X(y): return x - (rake * max(0, y - 1.15) * 0.30 * clamp((x - x0) / (L - x0), 0, 1) if not bus else 0.05 * k * (y / H) ** 2 * (1 if x > 0 else -1))
        yw0, yw1 = (1.36, 2.50) if bus else (1.20, 1.88)
        P = [(lo, w), (yw0 - 0.25, w), (yw0, w * 0.998), (yw1, w * 0.985), (H - 0.20, w * 0.965), (H - 0.07, w * 0.925), (H - 0.01, w * 0.80), (H, w * 0.4), (H + 0.004, 0)]
        P = [(X(y), max(y, lo + 0.002 * i), z) for i, (y, z) in enumerate(P)]
        return P + [(x_, y, -z) for x_, y, z in P[:-1][::-1]]
    X = {x0, L, L - 0.02, L - 0.07, L - 0.16, L - 0.28}
    if bus: X |= {-L + 0.01, -L + 0.05, -L + 0.16}
    for c in ax:
        X |= {x for x in (c + ar * math.cos(a) for a in (math.pi * i / 12 for i in range(13))) if x > x0}
    wins = [(-4.75, -3.60), (-3.54, -2.40), (-2.34, -1.20), (-1.14, 0.0), (0.40, 1.50), (1.70, 2.72), (2.78, 3.86)] if bus else [(1.52, 2.42)]
    for a, c in wins: X |= {a, c}
    X = sorted(X); X = [x for i, x in enumerate(X) if i == 0 or x - X[i - 1] > 0.012 or x == L]
    rows = [ring(x) for x in X]
    m = len(rows[0])
    def fn(i, j):
        k = min(j, m - 2 - j); xm = (X[i] + X[i + 1]) / 2
        if k == 2:
            if any(a < xm < c for a, c in wins): return ('LRT_Gloss', GLASS)
            return ('LRT_Gloss', '#15181b') if bus and -4.8 < xm < 4.6 else ('LRT_CarPaint', '#ffffff') if not bus else ('LRT_Gloss', WHT)
        if bus: return ('LRT_CarPaint', '#ffffff') if k == 1 or (k == 0 and xm < -1.2) else ('LRT_Gloss', WHT)
        return ('LRT_CarPaint', '#ffffff')
    b.loft(rows, fn, closed=False, flip=True)
    for i, s in ((0, -1), (len(rows) - 1, 1)):
        R = [b.add(p) for p in rows[i]]
        b.face(R if s < 0 else R[::-1], 'LRT_Gloss' if bus else 'LRT_CarPaint', WHT if bus else '#ffffff')
    b.box('LRT_Plain', (0, 0.46, 0), (2 * L - 0.7, 0.24, 2 * W - 0.5), '#0c0d0f', skip='+y')
    for c in ax: b.box('LRT_Plain', (c, ar0 + 0.15, 0), (2 * ar + 0.1, 2 * ar * 0.72, 2 * W - 0.60), '#08090a', skip='-y')
    xf = lambda y: L - (max(0, y - 1.15) * 0.30 if not bus else 0.05 * (y / H) ** 2)
    def fq(mat, z0, z1, y0, y1, col, o):
        b.quad(mat, [(xf(y0) + o, y0, z1), (xf(y0) + o, y0, z0), (xf(y1) + o, y1, z0), (xf(y1) + o, y1, z1)], col)
    def rq(mat, z0, z1, y0, y1, col, o, x=-L):
        b.quad(mat, [(x - o, y0, z0), (x - o, y0, z1), (x - o, y1, z1), (x - o, y1, z0)], col)
    w = W * 0.86
    if bus:
        fq('LRT_Gloss', -w, w, 1.22, 2.50, GLASS, 0.006); fq('LRT_Plain', -0.95, 0.95, 2.56, 2.88, '#0a0b0c', 0.008); fq('LRT_Lamp', -0.85, 0.85, 2.62, 2.82, '#ff9d2c', 0.012)
        fq('LRT_CarPaint', -w, w, 0.98, 1.14, '#ffffff', 0.005)
        rq('LRT_Gloss', -w * 0.9, w * 0.9, 1.62, 2.46, GLASS, 0.006); rq('LRT_Lamp', -0.45, 0.45, 2.60, 2.80, '#ff9d2c', 0.012); rq('LRT_Plain', -0.55, 0.55, 2.55, 2.85, '#0a0b0c', 0.008)
        rq('LRT_Plain', -0.75, 0.75, 0.62, 1.10, '#26292c', 0.006)
        for i in range(6): rq('LRT_Plain', -0.72, 0.72, 0.65 + i * 0.075, 0.68 + i * 0.075, '#55595c', 0.010)
        for a, c in ((4.05, 4.70), (0.42, 1.48)):                                 # 左側（歩道側）の扉
            z = -W - 0.007
            b.quad('LRT_Gloss', [(c, 0.40, z), (a, 0.40, z), (a, 2.50, z), (c, 2.50, z)], GLASS)
            for x in (a, (a + c) / 2, c): b.box('LRT_Metal', (x, 1.45, z), (0.030, 2.1, 0.012), '#8b9094')
        b.box('LRT_Gloss', (-0.8, 3.16, 0), (3.0, 0.26, 1.6), '#dfe1df', bevel=0.07, skip='-y')
        b.box('LRT_Gloss', (2.6, 3.13, 0), (1.0, 0.18, 1.0), '#dfe1df', bevel=0.06, skip='-y')
        for s in (1, -1): b.box('LRT_Plain', (0.2, 0.62, s * (W + 0.002)), (3.6, 0.010, 0.006), '#8d8b85')
    else:
        fq('LRT_Gloss', -w * 0.96, w * 0.96, 1.24, 1.94, GLASS, 0.008); fq('LRT_Plain', -w * 0.55, w * 0.55, 0.78, 0.98, TRIM, 0.006)
        # 荷箱（アルミバン）
        b.box('LRT_Gloss', (-0.96, 1.86, 0), (4.20, 2.14, 2.02), '#eceeee', bevel=0.03)
        for s in (1, -1):
            for y in (0.83, 2.90): b.box('LRT_Metal', (-0.96, y, s * 1.012), (4.16, 0.07, 0.02), '#b9bec2')
            for x in (-3.02, 1.10): b.box('LRT_Metal', (x, 1.86, s * 1.012), (0.07, 2.08, 0.02), '#b9bec2')
            b.box('LRT_Plain', (0.20, 0.52, s * 0.92), (1.9, 0.05, 0.03), '#c9cdd0'); b.box('LRT_Plain', (0.20, 0.68, s * 0.92), (1.9, 0.05, 0.03), '#c9cdd0')
        rq('LRT_Metal', -0.02, 0.02, 0.86, 2.88, '#8e9498', 0.006, -3.06)
        for z in (-0.5, 0.5): b.cyl('LRT_Metal', (-3.075, 0.9, z), (-3.075, 2.85, z), 0.014, seg=6, col='#a5abaf', caps='')
        b.box('LRT_Plain', (-3.02, 0.50, 0), (0.08, 0.12, 1.8), '#2b2e31')
        b.quad('LRT_CarPaint', [(-2.4, 1.55, 1.018), (0.3, 1.55, 1.018), (0.3, 1.95, 1.018), (-2.4, 1.95, 1.018)]); b.quad('LRT_CarPaint', [(0.3, 1.55, -1.018), (-2.4, 1.55, -1.018), (-2.4, 1.95, -1.018), (0.3, 1.95, -1.018)])
    fq('LRT_Plain', -w, w, 0.32, 0.50, TRIM, 0.010); fq('LRT_Plain', -0.17, 0.17, 0.52, 0.68, '#eef0ee' if not bus else '#3f8f4f', 0.016)
    rx = -L if bus else -3.06
    for s in (1, -1):
        z = s * w * 0.78
        fq('LRT_Gloss', z - 0.20, z + 0.20, 0.62, 0.90, '#14171a', 0.012); fq('LRT_Head', z - 0.14, z + 0.14, 0.68, 0.83, '#ffffff', 0.018)
        rq('LRT_Tail', z - 0.10, z + 0.12, 0.60 if bus else 0.46, 0.98 if bus else 0.60, '#ffffff', 0.050 if not bus else 0.012, rx)
        my = 2.30 if bus else 1.55
        b.tube('LRT_Plain', [(L - 0.30, my + 0.30, s * (W - 0.03)), (L + 0.10, my + 0.32, s * (W + 0.14)), (L + 0.12, my + 0.12, s * (W + 0.16))], 0.018, 5, TRIM)
        b.box('LRT_Plain', (L + 0.11, my, s * (W + 0.16)), (0.08, 0.38, 0.19), TRIM, bevel=0.03)
    return b.obj(kind, angle=32)


reset()
want = [a for a in args() if a in CARS or a in ('Bus', 'Truck', 'Wheel')]
O = [car(n, D) for n, D in CARS.items() if not want or n in want]
O += [big(k) for k in ('Bus', 'Truck') if not want or k in want]
for o in O: bake_ao([o], 0.6, 0.35, rays=24, ground=0.0)
w = wheel(); bake_ao([w], 0.5, 0.4)
export('traffic_cars.glb', O + [w])
if 'norender' not in args():
    col = dict(Car_sedan='#eceeee', Car_hatch='#8d2320', Car_suv='#23456f', Car_van='#a8adb1', Car_kei='#7fa8b8', Bus='#1f7a4a', Truck='#2b5f9e')
    pos = dict(Car_sedan=(0, 0), Car_hatch=(0, 3.2), Car_suv=(0, 6.4), Car_van=(6.4, 0), Car_kei=(6.0, 3.2), Bus=(3.0, 13.0), Truck=(6.8, 7.4))
    for o in O:
        m = material('LRT_CarPaint').copy()
        mx = next(n for n in m.node_tree.nodes if n.type == 'MIX')
        [s for s in mx.inputs if s.type == 'RGBA'][1].default_value = (*lin(col[o.name]), 1)
        for q in range(len(o.data.materials)):
            if o.data.materials[q].name.startswith('LRT_CarPaint'): o.data.materials[q] = m
        x, z = pos[o.name]; o.location = (x, -z, 0)
        D = CARS.get(o.name[4:])
        ax, rr, ww, zz = ((D['wb'], -D['wb']), D['r'], 0.2, D['W'] - 0.10) if D else ((3.1, -2.9), 0.48, 0.28, 1.08) if o.name == 'Bus' else ((2.16, -1.55), 0.37, 0.22, 0.82)
        for a in ax:
            for s in (1, -1):
                c = w.copy(); bpy.context.scene.collection.objects.link(c)
                c.location = (x + a, -(z + s * zz), rr); c.scale = (rr, ww, rr); c.rotation_euler = (0, 0, 0 if s > 0 else math.pi)
    w.hide_render = True
    stage()
    shot('cars_front', (13.5, 3.2, -5.5), (3.0, 0.7, 3.0), 38)
    shot('cars_close', (4.4, 1.5, -3.6), (0.4, 0.7, 0.2), 38)
    shot('cars_bus', (13.5, 3.0, 17.5), (4.5, 1.4, 9.4), 36)
    shot('cars_rear', (-6.4, 2.6, -4.2), (0.8, 0.7, 2.2), 38)
