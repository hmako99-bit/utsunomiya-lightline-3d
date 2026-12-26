"""人物を彫るための道具：距離場（SDF）で高精細な形を作り、軽いメッシュへ焼き付ける

座標はゲームと同じ（x=正面, y=上, z=右手）、単位は m。
"""
import bpy, math
import numpy as np
import openvdb
from mathutils import Matrix, Vector

F32 = np.float32


def smin(a, b, k):
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * k * 0.25


def smax(a, b, k): return -smin(-a, -b, k)


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


_T = np.random.default_rng(11).random((64, 64, 64)).astype(F32)


def noise(P, f, seed=0):
    """なめらかな値ノイズ 0..1。P=(n,3)、f は軸ごとの細かさでもよい"""
    q = P * np.asarray(f, F32) + seed * 7.31
    i = np.floor(q).astype(np.int32)
    t = q - i
    t = t * t * (3 - 2 * t)
    o = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                w = (t[:, 0] if a else 1 - t[:, 0]) * (t[:, 1] if b else 1 - t[:, 1]) * (t[:, 2] if c else 1 - t[:, 2])
                o = o + w * _T[(i[:, 0] + a) & 63, (i[:, 1] + b) & 63, (i[:, 2] + c) & 63]
    return o


class Grid:
    def __init__(s, lo, hi, vx):
        s.lo, s.vx = np.array(lo, F32), vx
        s.n = np.ceil((np.array(hi) - np.array(lo)) / vx).astype(int) + 1
        s.ax = [s.lo[i] + np.arange(s.n[i], dtype=F32) * vx for i in range(3)]
        s.P = []                                                     # 部品 [名前, 場, 色の関数]

    def part(s, name, col):
        f = np.full(s.n, 9.0, F32)
        s.P.append([name, f, col])
        return f

    def box(s, lo, hi, m=0.05):
        sl = []
        for i in range(3):
            a = int(np.clip(math.floor((lo[i] - m - s.lo[i]) / s.vx), 0, s.n[i] - 2))
            b = int(np.clip(math.ceil((hi[i] + m - s.lo[i]) / s.vx) + 1, a + 2, s.n[i]))
            sl.append(slice(a, b))
        X = s.ax[0][sl[0]][:, None, None]; Y = s.ax[1][sl[1]][None, :, None]; Z = s.ax[2][sl[2]][None, None, :]
        return tuple(sl), X, Y, Z

    # --- 形。(範囲, 距離) を返す
    def cap(s, p0, p1, r0, r1=None, sc=(1, 1, 1)):
        r1 = r0 if r1 is None else r1
        r = max(r0, r1) / min(sc)
        sl, X, Y, Z = s.box([min(a, b) - r for a, b in zip(p0, p1)], [max(a, b) + r for a, b in zip(p0, p1)])
        a = [q * k for q, k in zip(p0, sc)]; d = [(q - p) * k for p, q, k in zip(p0, p1, sc)]
        L = sum(q * q for q in d) or 1e-9
        x, y, z = X * sc[0] - a[0], Y * sc[1] - a[1], Z * sc[2] - a[2]
        t = np.clip((x * d[0] + y * d[1] + z * d[2]) / L, 0, 1)
        return sl, (np.sqrt((x - t * d[0]) ** 2 + (y - t * d[1]) ** 2 + (z - t * d[2]) ** 2) - (r0 + (r1 - r0) * t)).astype(F32)

    def ell(s, c, r, rot=None):
        m = max(r)
        sl, X, Y, Z = s.box([q - (m if rot else k) for q, k in zip(c, r)], [q + (m if rot else k) for q, k in zip(c, r)])
        x, y, z = X - c[0], Y - c[1], Z - c[2]
        if rot is not None:
            R = rot.transposed()
            x, y, z = (R[i][0] * x + R[i][1] * y + R[i][2] * z for i in range(3))
        k0 = np.sqrt((x / r[0]) ** 2 + (y / r[1]) ** 2 + (z / r[2]) ** 2)
        k1 = np.sqrt((x / r[0] ** 2) ** 2 + (y / r[1] ** 2) ** 2 + (z / r[2] ** 2) ** 2)
        return sl, (k0 * (k0 - 1) / np.maximum(k1, 1e-6)).astype(F32)

    def rbox(s, c, h, r, rot=None):
        m = math.sqrt(sum(q * q for q in h))
        sl, X, Y, Z = s.box([q - (m if rot else k) for q, k in zip(c, h)], [q + (m if rot else k) for q, k in zip(c, h)])
        x, y, z = X - c[0], Y - c[1], Z - c[2]
        if rot is not None:
            R = rot.transposed()
            x, y, z = (R[i][0] * x + R[i][1] * y + R[i][2] * z for i in range(3))
        q = [np.abs(v) - (k - r) for v, k in zip((x, y, z), h)]
        o = np.sqrt(sum(np.maximum(v, 0) ** 2 for v in q)) + np.minimum(np.maximum(np.maximum(q[0], q[1]), q[2]), 0) - r
        return sl, o.astype(F32)

    def col(s, K, e=2.3, m=0.05):
        """高さごとの断面をつないだ柱。K=[(y, 中心x, 奥行半径, 幅半径)]"""
        K = sorted(K)
        y0, y1 = K[0][0], K[-1][0]
        mx = max(max(k[2] + abs(k[1]), k[3]) for k in K)
        sl, X, Y, Z = s.box((-mx, y0, -mx), (mx, y1, mx), m)
        yy = Y[0, :, 0]
        t = [k[0] for k in K]
        def ip(i):
            fine = np.linspace(y0, y1, 400)
            v = np.interp(fine, t, [k[i] for k in K])
            w = np.hanning(41); w /= w.sum()
            v = np.convolve(np.pad(v, 20, 'edge'), w, 'valid')
            return np.interp(yy, fine, v).astype(F32)[None, :, None]
        cx, a, b = ip(1), ip(2), ip(3)
        q = ((np.abs(X - cx) / a) ** e + (np.abs(Z) / b) ** e) ** (1 / e)
        d = (q - 1) * np.minimum(a, b)
        return sl, np.maximum(np.maximum(d, y0 - Y), Y - y1).astype(F32)

    @staticmethod
    def add(f, S, k=0.0):
        sl, d = S
        f[sl] = smin(f[sl], d, k) if k else np.minimum(f[sl], d)

    @staticmethod
    def cut(f, S, k=0.004):
        sl, d = S
        f[sl] = smax(f[sl], -d, k)

    def near(s, f, w=0.03):
        """表面近くの点。(添字, 座標(n,3))"""
        i = np.nonzero(np.abs(f) < w)
        return i, np.stack([s.ax[k][i[k]] for k in range(3)], 1)

    def disp(s, f, fn, w=0.03):
        i, P = s.near(f, w)
        f[i] -= fn(P).astype(F32)                                    # 正の値で盛り上がる

    def sample(s, f, P):
        q = np.clip((P - s.lo) / s.vx, 0, np.array(s.n) - 1.001)
        i = q.astype(np.int32); t = (q - i).astype(F32); o = 0
        for a in (0, 1):
            for b in (0, 1):
                for c in (0, 1):
                    o = o + (t[:, 0] if a else 1 - t[:, 0]) * (t[:, 1] if b else 1 - t[:, 1]) * (t[:, 2] if c else 1 - t[:, 2]) * f[i[:, 0] + a, i[:, 1] + b, i[:, 2] + c]
        return o

    def union(s):
        u = s.P[0][1].copy()
        for p in s.P[1:]: np.minimum(u, p[1], out=u)
        return u

    def mesh(s, name):
        bg = s.vx * 4
        g = openvdb.FloatGrid(bg)
        u = s.union()
        for ax in range(3):                                          # 端は必ず閉じる
            for e in (0, -1):
                q = [slice(None)] * 3; q[ax] = e; u[tuple(q)] = np.maximum(u[tuple(q)], s.vx)
        g.copyFromArray(np.clip(u, -bg, bg))
        v, q = g.convertToQuads(0.0)
        s.U = u
        return obj_from(name, v * s.vx + s.lo, q)                    # 面は外向き

    def label(s, P):
        return np.argmin(np.stack([s.sample(p[1], P) for p in s.P]), 0)

    def paint(s, P):
        """点ごとの色(リニア)と上着マスク"""
        L = s.label(P)
        C, M = np.zeros((len(P), 3), F32), np.zeros(len(P), F32)
        for i, p in enumerate(s.P):
            m = L == i
            if m.any():
                c, k = p[2](P[m]); C[m] = c; M[m] = k
        return C, M


def obj_from(name, v, faces, check=True):
    """y上の座標の点と面から Blender のメッシュを作る"""
    me = bpy.data.meshes.new(name)
    w = np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1).astype(F32)
    me.vertices.add(len(w)); me.vertices.foreach_set('co', w.ravel())
    f = np.asarray(faces); k = f.shape[1]
    me.loops.add(f.size); me.loops.foreach_set('vertex_index', f.ravel().astype(np.int32))
    me.polygons.add(len(f)); me.polygons.foreach_set('loop_start', np.arange(len(f), dtype=np.int32) * k)
    me.update(calc_edges=True)
    if check: me.validate()
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def coords(o):
    a = np.empty(len(o.data.vertices) * 3, F32); o.data.vertices.foreach_get('co', a); a = a.reshape(-1, 3)
    return np.stack([a[:, 0], a[:, 2], -a[:, 1]], 1)


def set_coords(o, v):
    o.data.vertices.foreach_set('co', np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1).astype(F32).ravel()); o.data.update()


def only(o):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o


def lowpoly(hi, name, tris, smooth=3):
    """高精細メッシュから軽いメッシュを作る。細かなしわは画像に焼くので、ならしてから減らす"""
    o = hi.copy(); o.data = hi.data.copy(); o.name = name
    bpy.context.scene.collection.objects.link(o)
    only(o)
    def dec(t):
        m = o.modifiers.new('d', 'DECIMATE'); m.ratio = min(1, t / sum(len(p.vertices) - 2 for p in o.data.polygons)); m.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier='d')
    dec(24000)
    if smooth:
        m = o.modifiers.new('s', 'SMOOTH'); m.factor = 0.5; m.iterations = smooth
        bpy.ops.object.modifier_apply(modifier='s')
    dec(tris)
    return o


# --- 骨組みと変形 -------------------------------------------------------------------
BONES = ['Hips', 'Chest', 'Head', 'UArmR', 'FArmR', 'UArmL', 'FArmL', 'ThighR', 'ShinR', 'FootR', 'ThighL', 'ShinL', 'FootL']
PAR = [-1, 0, 1, 1, 3, 1, 5, 0, 7, 8, 0, 10, 11]
R3 = lambda ax, d: np.array(Matrix.Rotation(math.radians(d), 3, ax), F32)


def align(u, v):
    u, v = Vector(u).normalized(), Vector(v).normalized()
    return np.array(u.rotation_difference(v).to_matrix(), F32)


def pose_mats(J, rot, shift=(0, 0, 0)):
    """J: 関節位置(13,3)、rot: {骨名: 3x3（親に対する回転）}。骨ごとの (R, t) を返す"""
    out = []
    for i, n in enumerate(BONES):
        r = np.asarray(rot.get(n, np.eye(3)), F32)
        if PAR[i] < 0: R, t = r, J[0] + np.array(shift, F32) - r @ J[0]
        else:
            Rp, tp = out[PAR[i]]
            R = Rp @ r; t = Rp @ J[i] + tp - R @ J[i]
        out.append((R, t))
    return out


def lbs(P, W, M):
    o = np.zeros_like(P)
    for i, (R, t) in enumerate(M):
        o += W[:, i:i + 1] * (P @ R.T + t)
    return o


def leg_ik(hip, ank, l1, l2, yaw):
    """股から足首までの2本を折る。ひざは爪先の向きへ。(もも方向, すね方向)"""
    d = Vector(ank) - Vector(hip); L = min(d.length, (l1 + l2) * 0.9995); d.normalize()
    f = Vector((math.cos(yaw), 0, -math.sin(yaw))); f = (f - d * f.dot(d)).normalized()
    a = math.acos(max(-1, min(1, (l1 * l1 + L * L - l2 * l2) / (2 * l1 * L))))
    k = d * math.cos(a) * l1 + f * math.sin(a) * l1
    return k.normalized(), (d * L - k).normalized()
