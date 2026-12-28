"""動画版（video_shots/jr_2f_exit/jr_2f_exit.blend）の HU300 をゲーム用に取り出し、塗装を焼いて GLB にする。
  blender -b --factory-startup --python build_hu300_game.py
動画の .blend は読むだけで、保存しない。出力：car_end.glb（塗装の画像つき）, car_mid.glb（同じ画像を使う）

塗装（黄・黒）の面だけを 1 枚の展開図に並べ、動画の素材から次を焼く
  色  : 下地の色に掛ける係数（むら・雨だれ・パネルの継ぎ目）。車体色の切り替えができるよう、黄色そのものは入れない
  ORM : R=遮蔽 G=透明層の粗さ/0.35 B=汚れの量（ゲーム側で土の色を混ぜる）
  法線: パネルの継ぎ目・面のうねり
"""
import sys, os, subprocess, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lrt_common import *
import bmesh, functools, time, numpy as np
T0 = time.time(); print = functools.partial(print, flush=True)
VIDEO = os.path.join(ROOT, 'video_shots', 'jr_2f_exit', 'jr_2f_exit.blend'); BASE = '60ff23d'   # BASE: 標記（ロゴ・車番）だけは動画で外してあるので、この版の GLB から戻す
SIZE = 2048
tmp = tempfile.mkdtemp(prefix='hu300_')
bpy.ops.wm.open_mainfile(filepath=VIDEO, load_ui=False); D = bpy.data.objects; sc = bpy.context.scene; sc.frame_set(1)

def slot(o, i):
    n = o.data.materials[i].name.split('.')[0]
    return {'HU300_Yellow': 'LRT_Paint', 'HU300_Black': 'LRT_Gloss', 'Tram_Glass': 'LRT_Glass', 'Tram_Metal': 'LRT_Metal', 'LED_Dest': 'LRT_Dest', 'Saloon_Light': 'LRT_Light', 'Meter': 'LRT_Meter', 'Cam': 'LRT_Cam',
            'Mirror_Back': 'LRT_Mirror', 'Mirror': 'LRT_Mirror', 'Head_LED': 'LRT_Head', 'Lamp_Lens': 'LRT_Pane', 'Tail_Off': 'LRT_Tail'}.get(n, 'LRT_Plain')
DRESS = {'Cab_Panel': (.085, .088, .090), 'Black_Plastic': (.012, .012, .013), 'Wiper_Rubber': (.006, .006, .006), 'Cab_Grain': (.030, .032, .036), 'Cab_Fabric': (.030, .035, .045),
         'Cab_LED_0': (.10, 1, .25), 'Cab_LED_1': (1, .40, .05), 'Cab_LED_2': (.6, .8, 1), 'Cab_LED_3': (1, .06, .03), 'Cab_Screen': (.06, .16, .24)}

keep = {}; paint_objs = []
def take(o, name, car, drop=()):
    """世界座標に関係なく、車体の中心を原点にした部品として写し取る"""
    q = o.copy(); me = q.data = o.data.copy(); q.parent = None; q.animation_data_clear(); sc.collection.objects.link(q); q.matrix_world = Matrix.Translation(o.location) if o.parent and o.parent.name.startswith('Car_') else Matrix()
    q.rotation_euler = (0, 0, 0); q.scale = (1, 1, 1); q.name = 'G_' + car + name; q['src'] = o.name; keep.setdefault(car, {})[name] = q
    bm = bmesh.new(); bm.from_mesh(me); bad = [i for i, m in enumerate(me.materials) if m.name.split('.')[0] in drop]
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in bad], context='FACES'); bm.to_mesh(me); bm.free()
    if 'Color' not in me.color_attributes: me.color_attributes.new('Color', 'FLOAT_COLOR', 'CORNER')
    return q
F = [n for n in D.keys() if D[n].type == 'MESH' and D[n].parent and D[n].parent.name in ('Car_F', 'Car_M') and n.rsplit('_', 1)[-1] in 'FM' and not n.startswith(('Sit', 'Strap', 'Body_Water'))]
for n in F: take(D[n], n[:-2], n[-1])
take(D['Cab_Dress'], 'CabDress', 'F', ('Cap_Navy', 'Cap_Band', 'Shirt')); take(D['Wiper_New'], 'Wiper', 'F')
glass = [(D[n], D[n].parent.name) for n in D.keys() if n.endswith('_Glass') and D[n].parent and D[n].parent.name in F]
print('@@ parts', {c: sorted(k) for c, k in keep.items()}, 'glass', len(glass))

# --- 塗装面の展開 -------------------------------------------------------------------
for c in keep:
    for n, q in keep[c].items():
        me = q.data; hot = [i for i, m in enumerate(me.materials) if m.name.split('.')[0] in ('HU300_Yellow', 'HU300_Black')]
        if not hot or not any(p.material_index in hot for p in me.polygons): continue
        paint_objs.append(q); me.uv_layers.new(name='Atlas'); me.uv_layers.active = me.uv_layers['Atlas']
        for p in me.polygons: p.select = p.material_index in hot
        for e in me.edges: e.select = False
        for v in me.vertices: v.select = False
        for p in me.polygons:
            if p.select:
                for v in p.vertices: me.vertices[v].select = True
bpy.ops.object.select_all(action='DESELECT')
for q in paint_objs: q.select_set(True)
bpy.context.view_layer.objects.active = paint_objs[0]
bpy.ops.object.mode_set(mode='EDIT'); bpy.context.tool_settings.mesh_select_mode = (False, False, True)
bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=.0012, area_weight=.3, correct_aspect=False, scale_to_bounds=False)
bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(margin=.0012, rotate=True); bpy.ops.object.mode_set(mode='OBJECT')
A3 = AU = 0
for q in paint_objs:
    me = q.data; uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers['Atlas'].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
    for p in me.polygons:
        if p.select: u = uv[list(p.loop_indices)]; AU += abs(np.sum(u[:, 0] * np.roll(u[:, 1], -1) - np.roll(u[:, 0], -1) * u[:, 1])) / 2; A3 += p.area
print('@@ atlas', len(paint_objs), 'objs area %.1f m2 fill %.2f texel %.1f mm' % (A3, AU, 1000 * math.sqrt(A3 / AU) / SIZE))

# 焼くときは車体ごとに 1 つへまとめた写しを使う（部品ごとに焼くと準備だけで何十分もかかる。継ぎ目の線もドアまで通る）
real, paint_objs = paint_objs, []
for c in keep:
    L = []
    for q in real:
        if q.name.startswith('G_' + c): k = q.copy(); k.data = q.data.copy(); sc.collection.objects.link(k); k.name = 'B_' + c; L.append(k)
    bpy.context.view_layer.update(); bpy.ops.object.select_all(action='DESELECT')
    for k in L: k.select_set(True)
    bpy.context.view_layer.objects.active = L[0]; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); bpy.ops.object.join(); L[0].data.uv_layers.active = L[0].data.uv_layers['Atlas']; paint_objs.append(L[0]); print('@@ joined', c, len(L[0].data.polygons), [u.name for u in L[0].data.uv_layers])
# --- 焼き込み ----------------------------------------------------------------------
GN = {g.name for g, _ in glass}
for o in list(D):                                    # 雨・街・駅を外さないと、部品ごとに全体を読み直して焼き込みが何十分もかかる
    if not o.name.startswith(('G_', 'B_')) and o.name not in GN: D.remove(o)
    elif not o.name.startswith('B_'): o.hide_render = True
print('@@ cleaned %.0fs' % (time.time() - T0))
sc.render.engine = 'CYCLES'; use_gpu(sc); sc.cycles.samples = 8; sc.render.use_persistent_data = True; sc.cycles.use_denoising = False; sc.render.bake.margin = 0; sc.render.bake.use_selected_to_active = False
if sc.world: sc.world.use_nodes = True
mats = {m for q in paint_objs for m in q.data.materials}; dummy = bpy.data.images.new('dummy', 8, 8); out = {}
def target(im):
    for m in mats:
        nt = m.node_tree; n = nt.nodes.get('BAKE') or nt.nodes.new('ShaderNodeTexImage'); n.name = 'BAKE'; n.image = im if m.name.split('.')[0] in ('HU300_Yellow', 'HU300_Black') else dummy; nt.nodes.active = n
        for k in nt.nodes: k.select = k == n
hot = [m for m in mats if m.name.split('.')[0] in ('HU300_Yellow', 'HU300_Black')]; info = {}
for m in hot:
    nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); mo = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'); mixes = [n for n in nt.nodes if n.type == 'MIX']
    rgba = lambda n: [s for s in n.inputs if s.type == 'RGBA']; first = next(n for n in mixes if n.blend_type == 'MULTIPLY' and any(l.from_node.type == 'VERTEX_COLOR' for s in rgba(n) for l in s.links))
    dirt = next(n for n in mixes if n.blend_type == 'MIX' and not rgba(n)[1].links and abs(rgba(n)[1].default_value[0] - .052) < 1e-4); fac = dirt.inputs['Factor'].links[0].from_socket
    for s in rgba(first):
        for l in list(s.links): nt.links.remove(l)
        s.default_value = (1, 1, 1, 1)
    info[m] = dict(nt=nt, b=b, mo=mo, em=nt.nodes.new('ShaderNodeEmission'), dirt=dirt, fac=fac, col=b.inputs['Base Color'].links[0].from_socket, cr=b.inputs['Coat Roughness'].links[0].from_socket, cn=b.inputs['Coat Normal'].links[0].from_socket)
def bake(key, kind, setup):
    im = bpy.data.images.new(key, SIZE, SIZE, float_buffer=True, alpha=False); im.colorspace_settings.name = 'Non-Color'; im.generated_color = (1, 1, 1, 1) if kind != 'NORMAL' else (.5, .5, 1, 1); target(im)
    for m, i in info.items(): setup(i)
    im.pixels.foreach_set(np.zeros(SIZE * SIZE * 4, np.float32)); im.update()                # 塗られていない所は 0（mask の判定に使う）
    for q in paint_objs:                             # 車端と中間車は同じ原点に重なっている。もう一方を隠して 1 台ずつ焼かないと、互いの車体に埋もれた面の遮蔽が真っ黒になる
        for k in paint_objs: k.hide_render = k != q; k.select_set(k == q)
        bpy.context.view_layer.objects.active = q; bpy.ops.object.bake(type=kind, use_clear=False, margin=0)
    a = np.empty(SIZE * SIZE * 4, np.float32); im.pixels.foreach_get(a); out[key] = a.reshape(SIZE, SIZE, 4)[..., :3]; print('@@ baked %.0fs' % (time.time() - T0), key, out[key].reshape(-1, 3).mean(0).round(3), out[key].reshape(-1, 3).min(0).round(3)); bpy.data.images.remove(im)
def emit(sock):
    def f(i): i['nt'].links.new(i[sock], i['em'].inputs['Color']); i['nt'].links.new(i['em'].outputs[0], i['mo'].inputs['Surface'])
    return f
bake('dirt', 'EMIT', emit('fac')); bake('rough', 'EMIT', emit('cr'))
def nodirt(i):
    for l in list(i['dirt'].inputs['Factor'].links): i['nt'].links.remove(l)
    i['dirt'].inputs['Factor'].default_value = 0; emit('col')(i)
bake('col', 'EMIT', nodirt)
def nrm(i): i['nt'].links.new(i['cn'], i['b'].inputs['Normal']); i['nt'].links.new(i['b'].outputs[0], i['mo'].inputs['Surface'])
bake('nor', 'NORMAL', nrm)
if sc.world: sc.world.light_settings.distance = .45
sc.cycles.samples = 64; bake('ao', 'AO', lambda i: None)
mask = (out['rough'][..., 0] > .01).astype(np.float32)[..., None]
def fill(a):                                         # 展開図のすき間を周りの色で埋め、縮小表示で黒がにじまないようにする
    L = [(a * mask, mask)]
    while L[-1][0].shape[0] > 4: c, w = (x.reshape(x.shape[0] // 2, 2, x.shape[1] // 2, 2, -1).sum((1, 3)) for x in L[-1]); L.append((c / np.maximum(w, 1e-6) * (w > 0), (w > 0).astype(np.float32)))
    c = L[-1][0]
    for q, w in L[-2::-1]: c = np.where(w > 0, q, c.repeat(2, 0).repeat(2, 1))
    return c
for k in out: out[k] = fill(out[k])

def image(name, a, srgb):
    if srgb: a = np.where(a <= .0031308, a * 12.92, 1.055 * np.clip(a, 0, None) ** (1 / 2.4) - .055)
    im = bpy.data.images.new(name, SIZE, SIZE, alpha=False); im.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'
    im.pixels.foreach_set(np.concatenate((np.clip(a, 0, 1), np.ones((SIZE, SIZE, 1))), 2).astype(np.float32).ravel()); im.filepath_raw = os.path.join(tmp, name + '.png'); im.file_format = 'PNG'; im.save(); im.pack(); return im
iC = image('hu300_color', out['col'], True); iN = image('hu300_normal', out['nor'], False)
iO = image('hu300_orm', np.stack((out['ao'][..., 0], np.clip(out['rough'][..., 0] / .35, 0, 1), out['dirt'][..., 0]), 2), False)

# --- 名前と素材をゲームの約束へ戻す ----------------------------------------------------
def color(me): return me.color_attributes['Color']
for c in keep:
    for n, q in keep[c].items():
        me = q.data; names = [m.name.split('.')[0] for m in me.materials]
        if n in ('CabDress', 'Wiper'):
            col = np.zeros((len(me.loops), 4), np.float32); col[:, 3] = 1
            for p in me.polygons: col[list(p.loop_indices), :3] = DRESS[names[p.material_index]]
            color(me).data.foreach_set('color', col.ravel()); new = ['LRT_Lamp' if x.startswith(('Cab_LED', 'Cab_Screen')) else 'LRT_Plain' for x in names]
        else: new = [slot(q, i) for i in range(len(names))]
        if 'UVMap' not in me.uv_layers: me.uv_layers.new(name='UVMap')
        if 'Atlas' in me.uv_layers:
            a = np.empty(len(me.loops) * 2, np.float32); me.uv_layers['Atlas'].data.foreach_get('uv', a); u = np.empty_like(a); me.uv_layers['UVMap'].data.foreach_get('uv', u); a, u = a.reshape(-1, 2), u.reshape(-1, 2)
            for p in me.polygons:
                if new[p.material_index] in ('LRT_Paint', 'LRT_Gloss'): u[list(p.loop_indices)] = a[list(p.loop_indices)]
            me.uv_layers['UVMap'].data.foreach_set('uv', u.ravel()); me.uv_layers.remove(me.uv_layers['Atlas'])
        me.uv_layers.active = me.uv_layers['UVMap']
        for i, x in enumerate(new): me.materials[i] = material(x)
        me.color_attributes.active_color = color(me); me.color_attributes.render_color_index = me.color_attributes.find('Color')

def join(dst, srcs):
    bpy.ops.object.select_all(action='DESELECT')
    for s in srcs: s.select_set(True)
    dst.select_set(True); bpy.context.view_layer.objects.active = dst; bpy.ops.object.join()
# ガラスは元の部品へ戻す
for g, par in glass:
    q = g.copy(); q.data = g.data.copy(); q.parent = None; sc.collection.objects.link(q); dst = keep[par[-1]][par[:-2]]; q.matrix_world = dst.matrix_world.copy(); me = q.data
    if 'Color' not in me.color_attributes: me.color_attributes.new('Color', 'FLOAT_COLOR', 'CORNER')
    if 'UVMap' not in me.uv_layers: me.uv_layers.new(name='UVMap')
    me.materials.clear(); me.materials.append(material('LRT_Glass')); join(dst, [q])
join(keep['F']['Cab'], [keep['F'].pop('CabDress')]); join(keep['F']['EndBody'], [keep['F'].pop('Wiper')])
# 標記と CabLow（対向電車用の簡略な運転台）は元の GLB から。黄色い手すりの色も元に戻す
for c, f, body in (('F', 'car_end', 'EndBody'), ('M', 'car_mid', 'MidBody')):
    p = os.path.join(tmp, f + '.glb'); open(p, 'wb').write(subprocess.run(['git', '-C', ROOT, 'show', f'{BASE}:assets/models/{f}.glb'], capture_output=True, check=True).stdout)
    old = set(D); bpy.ops.import_scene.gltf(filepath=p); new = [o for o in set(D) - old if o.type == 'MESH']
    for o in new:
        nm = o.name.split('.')[0]; o.data.name = 'old'
        if nm != body and nm != 'CabLow': continue
        mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); me = o.data
        for a in list(me.uv_layers)[1:]: me.uv_layers.remove(a)
        if me.uv_layers: me.uv_layers[0].name = 'UVMap'
        else: me.uv_layers.new(name='UVMap')
        me.color_attributes[0].name = 'Color'; names = [m.name.split('.')[0] for m in me.materials]
        for i, x in enumerate(names): me.materials[i] = material(x)
        if nm == 'CabLow': o.name = 'G_FCabLow'; keep['F']['CabLow'] = o; continue
        if c == 'F':
            from mathutils.kdtree import KDTree
            ca = me.color_attributes['Color']; pt = ca.domain == 'POINT'; Y = []
            for p_ in me.polygons:
                if names[p_.material_index] == 'LRT_Plain' and p_.center.x > 3.2:
                    v = ca.data[p_.vertices[0] if pt else p_.loop_start].color
                    if v[0] > .12 and v[0] > v[2] * 2: Y.append((p_.center.copy(), tuple(v)))
            kd = KDTree(len(Y)); [kd.insert(y[0], i) for i, y in enumerate(Y)]; kd.balance(); dm = keep['F'][body].data; dc = color(dm); hit = 0
            for p_ in dm.polygons:
                if p_.center.x > 3.2 and Y and dm.materials[p_.material_index].name.split('.')[0] == 'LRT_Plain':
                    _, i, d = kd.find(p_.center)
                    if d < .02:
                        hit += 1
                        for li in p_.loop_indices: dc.data[li if dc.domain == 'CORNER' else dm.loops[li].vertex_index].color = Y[i][1]
            print('@@ grab handles', len(Y), hit)
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.delete(bm, geom=[f for f in bm.faces if names[f.material_index] != 'LRT_Decal'], context='FACES'); bm.to_mesh(me); bm.free(); print('@@ decal', c, len(me.polygons)); join(keep[c][body], [o])

# --- 画像を素材につなぐ（車端の GLB だけに入れる） ---------------------------------------
def wire(m, on):
    nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    for n in [n for n in nt.nodes if n.name.startswith('TX')]: nt.nodes.remove(n)
    if not on: return
    def tex(im): t = nt.nodes.new('ShaderNodeTexImage'); t.name = 'TX' + im.name; t.image = im; return t
    nt.links.new(tex(iC).outputs[0], b.inputs['Base Color']); o = tex(iO); s = nt.nodes.new('ShaderNodeSeparateColor'); s.name = 'TXs'; nt.links.new(o.outputs[0], s.inputs[0]); nt.links.new(s.outputs[1], b.inputs['Roughness']); nt.links.new(s.outputs[2], b.inputs['Metallic'])
    q = nt.nodes.new('ShaderNodeNormalMap'); q.name = 'TXn'; nt.links.new(tex(iN).outputs[0], q.inputs['Color']); nt.links.new(q.outputs[0], b.inputs['Normal'])
    g = bpy.data.node_groups.get('glTF Material Output')
    if not g: g = bpy.data.node_groups.new('glTF Material Output', 'ShaderNodeTree'); g.interface.new_socket('Occlusion', in_out='INPUT', socket_type='NodeSocketFloat')
    k = nt.nodes.new('ShaderNodeGroup'); k.name = 'TXg'; k.node_tree = g; nt.links.new(s.outputs[0], k.inputs['Occlusion'])
sets = {c: list(keep[c].values()) for c in keep}; ALL = [q for c in sets for q in sets[c]]
for o in list(D):
    if o not in ALL: D.remove(o)
import re
for c, f in (('F', 'car_end.glb'), ('M', 'car_mid.glb')):
    for m in ('LRT_Paint', 'LRT_Gloss'): wire(bpy.data.materials[m], c == 'F')
    for o in ALL: o.hide_render = False
    for o in sets[c]: o.name = o.name[3:]; o.data.name = o.name
    for i in range(3): bpy.ops.outliner.orphans_purge(do_recursive=True) if c == 'F' and i == 0 else None
    export(f, sets[c], images='WEBP' if c == 'F' else False, quality=82, quant=(14, 11, 9, 13))
    for o in sets[c]: o.name = 'done_' + c + o.name
