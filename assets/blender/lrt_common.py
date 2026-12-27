"""ライトライン用アセットの共通ライブラリ（Blender 5.3 / CLI 専用）

座標はすべてゲーム側と同じ「x=前, y=上, z=右」（m）で書き、Blender へは (x, -z, y) で渡す。
glTF 書き出し（+Y up）で元のゲーム座標へ戻る。
"""
import bpy, math, os, sys, random, json, struct
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
MODELS = os.path.join(ROOT, 'assets', 'models')
PREVIEW = os.path.join(HERE, 'preview')
for d in (MODELS, PREVIEW):
    os.makedirs(d, exist_ok=True)

clamp = lambda v, a, b: max(a, min(b, v))


def lin(h):
    """#rrggbb → リニア RGB"""
    if not isinstance(h, str):
        return tuple(h[:3])
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


# --- 素材：名前がゲーム側の素材に対応する（色は頂点カラーが持つ） -------------------
MATS = {  # 名前: (下地色, metallic, roughness, emission強さ, alpha, coat)
    'LRT_Paint': ('#f8b800', 0.0, 0.32, 0, 1, 1.0),
    'LRT_Gloss': ('#ffffff', 0.0, 0.18, 0, 1, 1.0),
    'LRT_Plain': ('#ffffff', 0.0, 0.75, 0, 1, 0),
    'LRT_Metal': ('#ffffff', 0.7, 0.38, 0, 1, 0),
    'LRT_Glass': ('#10181d', 0.2, 0.04, 0, 0.58, 0),
    'LRT_Pane': ('#bcd6e0', 0.1, 0.05, 0, 0.25, 0),
    'LRT_Light': ('#ffffff', 0.0, 0.5, 1.6, 1, 0),
    'LRT_Lamp': ('#ffffff', 0.0, 0.5, 2.5, 1, 0),
    'LRT_Head': ('#ffffff', 0.0, 0.3, 5.0, 1, 0),
    'LRT_Tail': ('#d01010', 0.0, 0.3, 1.6, 1, 0),
    'LRT_Dest': ('#ff9a1e', 0.0, 0.4, 0.9, 1, 0),
    'LRT_Meter': ('#2a6fa8', 0.0, 0.4, 0.9, 1, 0),
    'LRT_Info': ('#e9ecec', 0.0, 0.4, 0.4, 1, 0),
    'LRT_CarPaint': ('#ffffff', 0.0, 0.25, 0, 1, 1.0),
    'LRT_Leaf': ('#ffffff', 0.0, 0.9, 0, 1, 0),
    'LRT_Cam': ('#5a6a72', 0.0, 0.4, 0.6, 1, 0),
    'LRT_Mirror': ('#ffffff', 1.0, 0.03, 0, 1, 0),
    'LRT_HWall': ('#ffffff', 0.0, 0.84, 0, 1, 0),   # 建物の外壁（uv.x×8 = 仕上げの種類、ゲーム側で目地と凹凸を足す）
    'LRT_HGlass': ('#5d7480', 0.0, 0.06, 0, 1, 0),  # 建物の窓（ゲーム側で部屋の奥行きを描く）
    'LRT_Rock': ('#ffffff', 0.0, 0.92, 0, 1, 0),      # 大谷石（ミソ・削り跡・苔はゲーム側で足す。uv.x: 0=自然の岩 1=切り出した面）
    'LRT_Letter': ('#ffffff', 0.0, 0.45, 0, 1, 0),  # 看板の立体文字（夜は文字の色で光る）
    'LRT_Decal': ('#ffffff', 0.0, 0.4, 0, 0.0, 0),
    'LRT_Net': ('#ffffff', 0.3, 0.5, 0, 0.3, 0),     # 金網（網目はゲーム側の画像。uv 1 = 1m）
    'LRT_Bars': ('#ffffff', 0.3, 0.5, 0, 0.45, 0),   # 縦桟の柵（同上）
}


def material(name):
    m = bpy.data.materials.get(name)
    if m:
        return m
    base, metal, rough, em, alpha, coat = MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes.get('Principled BSDF')
    c = (*lin(base), 1)
    b.inputs['Base Color'].default_value = c
    b.inputs['Metallic'].default_value = metal
    b.inputs['Roughness'].default_value = rough
    b.inputs['Coat Weight'].default_value = coat
    b.inputs['Coat Roughness'].default_value = 0.05
    if em:
        b.inputs['Emission Color'].default_value = c
        b.inputs['Emission Strength'].default_value = em
    if alpha < 1:
        b.inputs['Alpha'].default_value = alpha
    at = nt.nodes.new('ShaderNodeVertexColor')
    at.layer_name = 'Color'
    mx = nt.nodes.new('ShaderNodeMix')
    mx.data_type = 'RGBA'
    mx.blend_type = 'MULTIPLY'
    mx.inputs['Factor'].default_value = 1
    cs = [s for s in mx.inputs if s.type == 'RGBA']
    cs[1].default_value = c
    nt.links.new(at.outputs['Color'], cs[0])
    nt.links.new([s for s in mx.outputs if s.type == 'RGBA'][0], b.inputs['Base Color'])
    if name == 'LRT_Leaf':
        leaf_nodes(nt, b, mx, cs[1])
    return m


def leaf_image():
    """葉むらの確認用テクスチャ（ゲームでは JS 側の leafTex を使うので GLB には入れない）"""
    im = bpy.data.images.get('leafprev')
    if im:
        return im
    import numpy as np
    N = 384
    a = np.zeros((N, N, 4), np.float32)
    yy, xx = np.mgrid[0:N, 0:N] / N * 2 - 1
    r = random.Random(7)
    for x, y, q, l, k in leaf_spray(r):
        u = (xx - x) * math.cos(q) + (yy - y) * math.sin(q)
        v = -(xx - x) * math.sin(q) + (yy - y) * math.cos(q)
        t = np.clip(u / l, 0, 1)
        w = l * 0.27 * np.sin(np.pi * t ** 0.8)
        m = (u > 0) & (u < l) & (np.abs(v) < w)
        g = k * (0.86 + 0.22 * (v > 0))
        for i, h in enumerate((0.25, 0.40, 0.10)):
            a[..., i][m] = (h * g)[m] if hasattr(g, 'shape') else h * g
        a[..., 3][m] = 1
    im = bpy.data.images.new('leafprev', N, N, alpha=True)
    im.pixels.foreach_set(a.ravel())
    im.update()
    return im


def leaf_spray(r):
    """小枝に付いた葉の並び [(x, y, 向き, 長さ, 明るさ)]。JS 側と同じ考え方"""
    out = []
    for t in range(11):
        a = t * 2.399 + r.random() * 0.5
        d = 0.16 + 0.50 * math.sqrt((t + 0.5) / 11)
        cx, cy = math.cos(a) * d, math.sin(a) * d
        n = 9 + int(r.random() * 5)
        for i in range(n):
            q = a + (i - n / 2) * 0.62 + r.random() * 0.5
            out.append((cx + math.cos(q) * 0.03, cy + math.sin(q) * 0.03, q, 0.17 + r.random() * 0.13, 0.62 + r.random() * 0.55))
    r.shuffle(out)
    return out


def leaf_nodes(nt, b, mx, sock):
    t = nt.nodes.new('ShaderNodeTexImage')
    t.image = leaf_image()
    nt.links.new(t.outputs['Color'], sock)
    nt.links.new(t.outputs['Alpha'], b.inputs['Alpha'])


# --- メッシュ組み立て ---------------------------------------------------------------
class MB:
    def __init__(s):
        s.v, s.f = [], []  # f: (頂点番号, 素材, 色, smooth, uv)
        s.M = None         # 追加する部品にかける行列（ゲーム座標）
        s.vn = {}          # 頂点番号→法線の指定（葉の球面法線など）

    def add(s, p):
        p = Vector(p)
        if s.M:
            p = s.M @ p
        s.v.append(p)
        return len(s.v) - 1

    def face(s, idx, mat, col, smooth=False, uv=None):
        s.f.append((tuple(idx), mat, lin(col), smooth, uv))

    def quad(s, mat, pts, col='#ffffff', uv=None, two=False):
        i = [s.add(p) for p in pts]
        s.face(i, mat, col, False, uv)
        if two:
            j = [s.add(p) for p in reversed(pts)]
            s.face(j, mat, col, False, uv[::-1] if uv else None)

    def box(s, mat, c, size, col='#ffffff', bevel=0, rot=None, skip=''):
        """skip: 作らない面を '+x-y' のように指定。bevel>0 で面取り"""
        h = [x / 2 for x in size]
        R = rot or Matrix.Identity(3)
        c = Vector(c)
        P = lambda x, y, z: c + R @ Vector((x, y, z))
        ax = [(0, 1, 2), (1, 2, 0), (2, 0, 1)]
        b = min(bevel, min(h) * 0.98)
        if b <= 0:
            for a, u, w in ax:
                for sg in (1, -1):
                    if ('+' if sg > 0 else '-') + 'xyz'[a] in skip:
                        continue
                    q = []
                    for du, dw in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                        p = [0, 0, 0]
                        p[a], p[u], p[w] = sg * h[a], du * h[u], dw * h[w]
                        q.append(P(*p))
                    s.quad(mat, q if sg > 0 else q[::-1], col)
            return
        # 面取り箱：各角を3頂点に割る
        ids = {}
        for sx in (1, -1):
            for sy in (1, -1):
                for sz in (1, -1):
                    sg = (sx, sy, sz)
                    for a in range(3):
                        p = [sg[i] * (h[i] if i == a else h[i] - b) for i in range(3)]
                        ids[(sg, a)] = s.add(P(*p))
        def emit(L, n):
            pts = [s.v[i] for i in L]
            nn = (pts[1] - pts[0]).cross(pts[2] - pts[0])
            nw = (s.M.to_3x3() if s.M else Matrix.Identity(3)) @ (R @ Vector(n))
            s.face(L if nn.dot(nw) > 0 else L[::-1], mat, col, False)
        for a, u, w in ax:
            for sg in (1, -1):
                if ('+' if sg > 0 else '-') + 'xyz'[a] in skip:
                    continue
                L = []
                for du, dw in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    k = [0, 0, 0]
                    k[a], k[u], k[w] = sg, du, dw
                    L.append(ids[(tuple(k), a)])
                n = [0, 0, 0]; n[a] = sg
                emit(L, n)
            for su in (1, -1):   # 稜：軸 a に平行
                for sw in (1, -1):
                    k0, k1 = [0] * 3, [0] * 3
                    k0[a], k1[a] = -1, 1
                    k0[u] = k1[u] = su
                    k0[w] = k1[w] = sw
                    n = [0, 0, 0]; n[u], n[w] = su, sw
                    emit([ids[(tuple(k0), u)], ids[(tuple(k1), u)], ids[(tuple(k1), w)], ids[(tuple(k0), w)]], n)
        for k in {kk[0] for kk in ids}:
            emit([ids[(k, 0)], ids[(k, 1)], ids[(k, 2)]], k)

    def cyl(s, mat, p0, p1, r0, r1=None, seg=10, col='#ffffff', caps='01', smooth=True):
        r1 = r0 if r1 is None else r1
        s.tube(mat, [p0, p1], [r0, r1], seg, col, caps, smooth)

    def tube(s, mat, pts, r, seg=8, col='#ffffff', caps='01', smooth=True, flat=None):
        """折れ線に沿う管。r は一定か各点の半径。flat=(縦,横) で断面を楕円にする"""
        pts = [Vector(p) for p in pts]
        R = list(r) if isinstance(r, (list, tuple)) else [r] * len(pts)
        rings, N = [], None
        for i, p in enumerate(pts):
            d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            if N is None:
                N = d.cross(Vector((0, 1, 0)) if abs(d.y) < 0.9 else Vector((1, 0, 0))).normalized()
            N = (N - d * N.dot(d)).normalized()
            B = d.cross(N)
            fu, fv = flat or (1, 1)
            rings.append([s.add(p + (N * math.cos(a) * fu + B * math.sin(a) * fv) * R[i]) for a in (2 * math.pi * k / seg for k in range(seg))])
        for i in range(len(rings) - 1):
            for k in range(seg):
                q = (k + 1) % seg
                s.face([rings[i][k], rings[i][q], rings[i + 1][q], rings[i + 1][k]], mat, col, smooth)
        if '0' in caps:
            s.face([s.add_raw(s.v[i]) for i in rings[0][::-1]], mat, col)
        if '1' in caps:
            s.face([s.add_raw(s.v[i]) for i in rings[-1]], mat, col)

    def add_raw(s, p):
        s.v.append(p.copy())
        return len(s.v) - 1

    def loft(s, rings, fn, closed=True, smooth=True, flip=False):
        """rings: 点列の列。fn(i, j) が (素材, 色) か None を返す"""
        ids = [[s.add(p) for p in r] for r in rings]
        m = len(rings[0])
        for i in range(len(ids) - 1):
            for j in range(m if closed else m - 1):
                k = fn(i, j)
                if not k:
                    continue
                q = (j + 1) % m
                L = [ids[i][j], ids[i][q], ids[i + 1][q], ids[i + 1][j]]
                s.face(L[::-1] if flip else L, k[0], k[1], smooth)
        return ids

    def lathe(s, mat, prof, seg, col, M=None, scale=(1, 1, 1), smooth=True):
        """prof: [(半径, 高さ)]。y 軸まわりに回す。M は置く場所"""
        M = M or Matrix.Identity(4)
        rings = [[M @ Vector((math.cos(a) * r * scale[0], y * scale[1], -math.sin(a) * r * scale[2])) for a in (2 * math.pi * k / seg for k in range(seg))] for r, y in prof]
        cf = col if callable(col) else (lambda i, j: col)
        return s.loft(rings, lambda i, j: (mat, cf(i, j)), True, smooth)

    def ball(s, mat, c, r, col, seg=8, ring=5, smooth=True, rot=None):
        r = (r, r, r) if not isinstance(r, (tuple, list)) else r
        M = Matrix.Translation(Vector(c)) @ (rot.to_4x4() if rot else Matrix.Identity(4))
        s.lathe(mat, [(max(1e-4, math.sin(math.pi * i / ring)), -math.cos(math.pi * i / ring)) for i in range(ring + 1)], seg, col, M, r, smooth)

    def tris(s):
        return sum(len(f[0]) - 2 for f in s.f)

    def obj(s, name, origin=(0, 0, 0), angle=38, local=False):
        """local=True なら頂点は原点まわりで書かれている（扉・車軸・レバーなど動く部品）"""
        o3 = Vector(origin)
        if local:
            s.v = [p + o3 for p in s.v]
        # つぶれた面（極の三角形など）を整理する
        F = []
        for idx, mat, col, sm, uv in s.f:
            keep, seen = [], []
            for n, i in enumerate(idx):
                p = s.v[i]
                if all((p - q).length > 2e-5 for q in seen):
                    seen.append(p); keep.append(n)
            if len(keep) < 3:
                continue
            F.append(([idx[n] for n in keep], mat, col, sm, [uv[n] for n in keep] if uv else None))
        me = bpy.data.meshes.new(name)
        me.from_pydata([((p - o3).x, -(p - o3).z, (p - o3).y) for p in s.v], [], [f[0] for f in F])
        names = []
        for f in F:
            if f[1] not in names:
                names.append(f[1])
        for n in names:
            me.materials.append(material(n))
        me.polygons.foreach_set('material_index', [names.index(f[1]) for f in F])
        me.polygons.foreach_set('use_smooth', [bool(f[3]) for f in F])
        ca = me.color_attributes.new('Color', 'FLOAT_COLOR', 'CORNER')
        uvl = me.uv_layers.new(name='UVMap') if any(f[4] for f in F) else None
        k = 0
        for f in F:
            for n in range(len(f[0])):
                ca.data[k].color = (*f[2], 1)
                if uvl and f[4]:
                    uvl.data[k].uv = f[4][n]
                k += 1
        me.color_attributes.active_color = ca
        me.color_attributes.render_color_index = 0
        me.update()
        me.set_sharp_from_angle(angle=math.radians(angle))
        if s.vn:
            base = [Vector(c.vector) for c in me.corner_normals]
            for li, l in enumerate(me.loops):
                n = s.vn.get(l.vertex_index)
                if n is not None:
                    base[li] = Vector((n.x, -n.z, n.y)).normalized()
            me.normals_split_custom_set(base)
        o = bpy.data.objects.new(name, me)
        o.location = (o3.x, -o3.z, o3.y)
        bpy.context.scene.collection.objects.link(o)
        bpy.context.view_layer.update()
        return o


# --- 隙間影（AO）を頂点カラーへ焼く ------------------------------------------------
def bake_ao(objs, strength=0.7, dist=0.6, rays=36, ground=None, span=40, skip=('LRT_Light', 'LRT_Lamp', 'LRT_Head', 'LRT_Tail', 'LRT_Dest', 'LRT_Meter', 'LRT_Info', 'LRT_Glass', 'LRT_Pane', 'LRT_Decal', 'LRT_Cam', 'LRT_Mirror', 'LRT_Letter'), occl_skip=('LRT_Letter', 'LRT_Glass', 'LRT_Pane', 'LRT_Decal')):
    V, P = [], []
    for o in objs:
        k = len(V)
        V += [o.matrix_world @ v.co for v in o.data.vertices]
        P += [[i + k for i in p.vertices] for p in o.data.polygons if o.data.materials[p.material_index].name not in occl_skip]
    if ground is not None:
        k = len(V)
        V += [Vector((x, y, ground)) for x, y in ((-span, -span), (span, -span), (span, span), (-span, span))]
        P.append([k, k + 1, k + 2, k + 3])
    bvh = BVHTree.FromPolygons(V, P)
    dirs = []
    for i in range(rays):  # 余弦重みの半球
        u, a = (i + 0.5) / rays, i * 2.399963
        r = math.sqrt(u)
        dirs.append((r * math.cos(a), r * math.sin(a), math.sqrt(1 - u)))
    for o in objs:
        me, W = o.data, o.matrix_world
        ca = me.color_attributes['Color'].data
        cache = {}
        cn = me.corner_normals
        for p in me.polygons:
            if me.materials[p.material_index].name in skip:
                continue
            cen = W @ p.center
            for li in p.loop_indices:
                vi = me.loops[li].vertex_index
                n = Vector(cn[li].vector)
                key = (vi, round(n.x, 1), round(n.y, 1), round(n.z, 1))
                if key not in cache:
                    q = W @ me.vertices[vi].co
                    q = q + (cen - q) * 0.04 + n * 0.006
                    t = n.orthogonal().normalized()
                    b = n.cross(t)
                    oc = 0
                    for x, y, z in dirs:
                        h = bvh.ray_cast(q, t * x + b * y + n * z, dist)
                        if h[0] is not None:
                            oc += 1 - h[3] / dist * 0.7
                    cache[key] = 1 - strength * oc / rays
                a = cache[key]
                c = ca[li].color
                ca[li].color = (c[0] * a, c[1] * a, c[2] * min(1, a * 1.03), 1)


def weather(objs, amt=0.25, dust=0.16, h=0.9, only=None, skip=('LRT_Light', 'LRT_Lamp', 'LRT_Head', 'LRT_Tail', 'LRT_Dest', 'LRT_Meter', 'LRT_Info', 'LRT_Glass', 'LRT_Pane', 'LRT_Decal', 'LRT_Cam', 'LRT_Mirror', 'LRT_Letter')):
    """汚れを頂点カラーへ足す：上向きの面のほこり、縦の雨だれ、足もとの跳ね返り。bake_ao のあとに呼ぶ"""
    from mathutils import noise
    for o in objs:
        me, W = o.data, o.matrix_world
        ca, cn = me.color_attributes['Color'].data, me.corner_normals
        for p in me.polygons:
            n_ = me.materials[p.material_index].name
            if n_ in skip or only and n_ not in only: continue
            for li in p.loop_indices:
                q, n = W @ me.vertices[me.loops[li].vertex_index].co, cn[li].vector
                run = noise.noise(Vector((q.x * 5.1, q.y * 5.1, q.z * 0.45))) * 0.5 + 0.5
                blot = noise.noise(q * 1.7 + Vector((9, 3, 1))) * 0.5 + 0.5
                up = max(0.0, n.z); foot = max(0.0, 1 - q.z / h) if h else 0
                a = 1 - amt * (0.55 * max(0, run - 0.42) * (1 - up) + 0.45 * (blot - 0.35))
                d = dust * (0.55 * up * (0.5 + blot) + 0.8 * foot * foot)
                c = ca[li].color
                ca[li].color = (max(0, c[0] * a * (1 - d) + 0.165 * d), max(0, c[1] * a * (1 - d) + 0.150 * d), max(0, c[2] * a * (1 - d) + 0.128 * d), 1)


def tri_count(objs):
    return sum(len(p.vertices) - 2 for o in objs for p in o.data.polygons)


def empty(name, loc):
    e = bpy.data.objects.new(name, None)
    e.location = (loc[0], -loc[2], loc[1])
    bpy.context.scene.collection.objects.link(e)
    return e


def export(name, objs, level=7, images=False, quality=86, quant=(14, 12, 9, 11)):
    if 'noexport' in args():
        return
    path = os.path.join(MODELS, name)
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    # 確認用テクスチャは GLB に入れない
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_yup=True, export_apply=True,
                              export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_image_format=images if isinstance(images, str) else 'JPEG' if images else 'NONE', export_image_quality=quality, export_animations=False,
                              export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=level,
                              export_draco_position_quantization=quant[0], export_draco_normal_quantization=quant[1], export_draco_color_quantization=quant[2], export_draco_texcoord_quantization=quant[3])
    b = open(path, 'rb').read()
    n = struct.unpack('<I', b[12:16])[0]
    js = json.loads(b[20:20 + n])
    draco = 'KHR_draco_mesh_compression' in js.get('extensionsUsed', [])
    ms = [o for o in objs if o.type == 'MESH']
    print(f'@@ {name} tris={tri_count(ms)} bytes={len(b)} draco={draco} prims={sum(len(m["primitives"]) for m in js.get("meshes", []))}')
    for o in ms:
        print(f'   - {o.name}: {tri_count([o])}')
    # 編集用の原本。GLB と同名の .blend を assets/blender/blend に残す
    d = os.path.join(HERE, 'blend')
    os.makedirs(d, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    p = os.path.join(d, name.replace('.glb', '.blend'))
    bpy.ops.wm.save_as_mainfile(filepath=p, compress=True, copy=True)
    scrub(p)


# --- 確認用レンダリング（CLAUDE.md の設定：Cycles GPU（OptiX 優先）/ 800x600 / 24spp） -----------
def scrub(path):
    """公開用：.blend に埋め込まれる保存元フォルダーの絶対パスを、同じ長さのままファイル名だけに置き換える"""
    import re
    import zstandard
    raw = zstandard.ZstdDecompressor().stream_reader(open(path, 'rb').read(), read_across_frames=True).read()
    base = b'//' + os.path.basename(path).encode()
    raw = re.sub(rb'[A-Za-z]:[\\\\/](?i:users)[\\\\/][^\x00]*', lambda m: base[:len(m[0])].ljust(len(m[0]), b'\0'), raw)
    open(path, 'wb').write(zstandard.ZstdCompressor(level=12).compress(raw))


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def use_gpu(sc):
    p = bpy.context.preferences.addons['cycles'].preferences
    sc.cycles.device = 'GPU'
    for kind in ('OPTIX', 'CUDA'):
        try:
            p.compute_device_type = kind
            p.get_devices()
            if any(d.type == kind for d in p.devices):
                for d in p.devices:
                    d.use = d.type == kind
                print('@@ render device', kind, [d.name for d in p.devices if d.use])
                return
        except Exception as e:
            print('@@', kind, 'unavailable:', e)
    raise RuntimeError('OptiX / CUDA の GPU が見つかりません')


def stage(ground=0.0, sun=(0.5, 0.75, 0.45)):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    use_gpu(sc)
    sc.cycles.samples = 24
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    sc.cycles.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    sc.cycles.max_bounces = 4
    sc.render.use_persistent_data = True
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 800, 600, 100
    sc.view_settings.view_transform = 'AgX'
    w = bpy.data.worlds.new('w')
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes.get('Background') or nt.nodes.new('ShaderNodeBackground')
    tc, sp, rp = nt.nodes.new('ShaderNodeTexCoord'), nt.nodes.new('ShaderNodeSeparateXYZ'), nt.nodes.new('ShaderNodeValToRGB')
    nt.links.new(tc.outputs['Generated'], sp.inputs[0])
    nt.links.new(sp.outputs['Z'], rp.inputs[0])
    nt.links.new(rp.outputs[0], bg.inputs[0])
    e = rp.color_ramp.elements
    e[0].position, e[0].color = 0.0, (0.75, 0.80, 0.86, 1)
    e[1].position, e[1].color = 0.6, (0.13, 0.29, 0.60, 1)
    bg.inputs[1].default_value = 0.9
    L = bpy.data.lights.new('sun', 'SUN')
    L.energy, L.angle = 3.6, 0.02
    o = bpy.data.objects.new('sun', L)
    o.rotation_euler = Vector((sun[0], -sun[2], sun[1])).to_track_quat('Z', 'Y').to_euler()
    sc.collection.objects.link(o)
    if ground is not None:
        bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, ground))
        g = bpy.context.object
        g.name = '_ground'
        m = bpy.data.materials.new('_g')
        m.use_nodes = True
        m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.20, 0.20, 0.21, 1)
        g.data.materials.append(m)


def shot(name, eye, tgt, lens=40):
    only = [a[5:].split(',') for a in args() if a.startswith('only=')]
    if only and not any(name.endswith(o) for o in only[0]):
        return
    sc = bpy.context.scene
    c = bpy.data.objects.get('_cam')
    if not c:
        c = bpy.data.objects.new('_cam', bpy.data.cameras.new('_cam'))
        sc.collection.objects.link(c)
        sc.camera = c
    c.data.lens = lens
    c.data.clip_start = 0.02
    G = lambda p: Vector((p[0], -p[2], p[1]))
    c.location = G(eye)
    c.rotation_euler = (G(tgt) - G(eye)).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(PREVIEW, name + '.png')
    bpy.ops.render.render(write_still=True)


def args():
    return sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []


def rotY(a): return Matrix.Rotation(a, 3, 'Y')
def rotX(a): return Matrix.Rotation(a, 3, 'X')
def rotZ(a): return Matrix.Rotation(a, 3, 'Z')
