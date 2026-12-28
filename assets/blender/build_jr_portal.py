"""JR宇都宮駅の東西連絡（新幹線の高架下）の作り込み jr_portal.glb: [norender] [noexport]

動画版（video_shots/jr_2f_exit/jr_2f_exit.blend、読むだけで保存しない）から、PC箱桁・円柱・門形の H 鋼・鈑桁とボルト・
線状の照明器具（枠と乳白カバー）・配管を取り出し、JR_Hall と同じ原点に置く。
コンクリートは動画の素材（型枠の目地・セパ穴・雨だれ）を 3.6m 角に焼いた 1K 画像 3 枚を、鏡映しに並べて使う。
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lrt_common import *
import bmesh, tempfile, time, numpy as np
T0 = time.time(); VIDEO = os.path.join(ROOT, 'video_shots', 'jr_2f_exit', 'jr_2f_exit.blend'); tmp = tempfile.mkdtemp(prefix='jrp_'); SIZE = 1024
bpy.ops.wm.open_mainfile(filepath=VIDEO, load_ui=False); D = bpy.data.objects; sc = bpy.context.scene; sc.frame_set(1)
SLOT = {'Conc_Hero': ('LRT_Conc', '#bdb9af'), 'Conc_Soffit': ('LRT_Conc', '#aaa79f'), 'Steel_Galv': ('LRT_Metal', '#9da3a4'), 'Beam_Paint': ('LRT_Metal', '#8d989b'), 'Steel_Dark': ('LRT_Plain', '#2a2c2e'), 'Fitting_White': ('LRT_Plain', '#d6d5cf'),
        'Opal_Diffuser': ('LRT_Lamp', '#ffeccf'), 'Black_Plastic': ('LRT_Plain', '#191a1b'), 'Girder_Paint': ('LRT_Metal', '#7f8f94'), 'Inox': ('LRT_Metal', '#c4c8c9'), 'Warn_Plate': ('LRT_Plain', '#e2b622'), 'Rubber': ('LRT_Plain', '#101112'), 'Sig_Yellow': ('LRT_Lamp', '#ffb01e')}
hexlin = lambda h: [((int(h[i:i + 2], 16) / 255 + .055) / 1.055) ** 2.4 if int(h[i:i + 2], 16) > 10 else int(h[i:i + 2], 16) / 255 / 12.92 for i in (1, 3, 5)]
OB = []
for n in ('Portal_Hero', 'Station_Detail'):
    o = D[n]; bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world); bm.faces.ensure_lookup_table(); seen = set(); kill = []; moved = 0
    for f0 in bm.faces:                                               # つながった部品ごとに取捨と移動
        if f0 in seen: continue
        st, L = [f0], []; seen.add(f0)
        while st:
            f = st.pop(); L.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g not in seen: seen.add(g); st.append(g)
        V = {v for f in L for v in f.verts}; lo = [min(v.co[i] for v in V) for i in range(3)]; hi = [max(v.co[i] for v in V) for i in range(3)]; c = [(a + b) / 2 for a, b in zip(lo, hi)]; big = max(b - a for a, b in zip(lo, hi))
        if big < .034 or (abs(c[0] + 14.1) < .1 and abs(c[1] - 11.5) < .1) or (n == 'Station_Detail' and lo[0] > 1.5): kill += L; continue   # 細かすぎる粒、動画だけの目隠し壁、歩廊の制御箱
        if lo[1] > 10.2 and hi[1] < 13.0 and hi[0] < -.6:              # 駅舎の壁の中に入る円柱と雨どいは、壁の外へ寄せる
            for v in V: v.co.y += 5.6
            moved += 1
    bmesh.ops.delete(bm, geom=kill, context='FACES'); me = bpy.data.meshes.new(n); bm.to_mesh(me); bm.free()
    for m in o.data.materials: me.materials.append(m)
    q = D.new('P_' + n, me); sc.collection.objects.link(q); OB.append(q); print('@@', n, len(o.data.polygons), '->', len(me.polygons), 'moved', moved)
conc = D['Portal_Hero'].data.materials['Conc_Hero']
for o in list(D):
    if o not in OB: D.remove(o)

# --- コンクリート 3.6m 角の焼き込み（濡れの無い x=-57.6 付近の鉛直面） -----------------------------
me = bpy.data.meshes.new('tile'); me.from_pydata([(-57.6, 0, 0), (-54, 0, 0), (-54, 0, 3.6), (-57.6, 0, 3.6)], [], [(0, 1, 2, 3)]); u = me.uv_layers.new(name='UVMap')
for l, p in zip(u.data, ((0, 0), (1, 0), (1, 1), (0, 1))): l.uv = p
me.materials.append(conc); tile = D.new('tile', me); sc.collection.objects.link(tile); sc.render.engine = 'CYCLES'; use_gpu(sc); sc.cycles.samples = 16; sc.cycles.use_denoising = False
nt = conc.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); mo = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'); em = nt.nodes.new('ShaderNodeEmission'); tn = nt.nodes.new('ShaderNodeTexImage'); out = {}
def bake(key, kind, sock):
    im = bpy.data.images.new(key, SIZE, SIZE, float_buffer=True, alpha=False); im.colorspace_settings.name = 'Non-Color'; tn.image = im
    for k in nt.nodes: k.select = k == tn
    nt.nodes.active = tn
    if kind == 'EMIT': nt.links.new(sock, em.inputs['Color']); nt.links.new(em.outputs[0], mo.inputs['Surface'])
    else: nt.links.new(b.outputs[0], mo.inputs['Surface'])
    bpy.ops.object.select_all(action='DESELECT'); tile.select_set(True); bpy.context.view_layer.objects.active = tile; bpy.ops.object.bake(type=kind, use_clear=True, margin=0)
    a = np.empty(SIZE * SIZE * 4, np.float32); im.pixels.foreach_get(a); out[key] = a.reshape(SIZE, SIZE, 4)[..., :3]; print('@@ %.0fs' % (time.time() - T0), key, out[key].reshape(-1, 3).mean(0).round(3), out[key].reshape(-1, 3).std(0).round(3))
bake('col', 'EMIT', b.inputs['Base Color'].links[0].from_socket); bake('rough', 'EMIT', b.inputs['Roughness'].links[0].from_socket); bake('nor', 'NORMAL', None); D.remove(tile)
def image(name, a, srgb):
    if srgb: a = np.where(a <= .0031308, a * 12.92, 1.055 * np.clip(a, 0, None) ** (1 / 2.4) - .055)
    im = bpy.data.images.new(name, SIZE, SIZE, alpha=False); im.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'
    im.pixels.foreach_set(np.concatenate((np.clip(a, 0, 1), np.ones((SIZE, SIZE, 1))), 2).astype(np.float32).ravel()); im.filepath_raw = os.path.join(tmp, name + '.png'); im.file_format = 'PNG'; im.save(); im.pack(); return im
g = out['col'] / out['col'].reshape(-1, 3).mean(0) * .5                                  # 平均を 0.5 にそろえ、色は頂点色で決める
iC, iN, iO = image('conc_color', g, True), image('conc_normal', out['nor'], False), image('conc_orm', np.stack((np.ones((SIZE, SIZE)), out['rough'][..., 0], np.zeros((SIZE, SIZE))), 2), False)

M = {}
def mat(n):
    if n in M: return M[n]
    m = M[n] = bpy.data.materials.new(n); m.name = n; m.use_nodes = True; t = m.node_tree; p = t.nodes['Principled BSDF']; vc = t.nodes.new('ShaderNodeVertexColor'); vc.layer_name = 'Color'
    if n == 'LRT_Conc':
        T = []
        for im in (iC, iN, iO): k = t.nodes.new('ShaderNodeTexImage'); k.image = im; T.append(k)
        mx = t.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1; t.links.new(T[0].outputs[0], mx.inputs[6]); t.links.new(vc.outputs[0], mx.inputs[7]); t.links.new(mx.outputs[2], p.inputs['Base Color'])
        nm = t.nodes.new('ShaderNodeNormalMap'); t.links.new(T[1].outputs[0], nm.inputs['Color']); t.links.new(nm.outputs[0], p.inputs['Normal']); s = t.nodes.new('ShaderNodeSeparateColor'); t.links.new(T[2].outputs[0], s.inputs[0]); t.links.new(s.outputs[1], p.inputs['Roughness']); t.links.new(s.outputs[2], p.inputs['Metallic'])
    else:
        t.links.new(vc.outputs[0], p.inputs['Base Color'])
        if n == 'LRT_Lamp': p.inputs['Emission Color'].default_value = (1, .88, .7, 1); p.inputs['Emission Strength'].default_value = 4
    return m
for x in list(bpy.data.materials):
    if x.name.startswith('LRT_'): x.name = 'old_' + x.name
for q in OB:
    me = q.data; names = [m.name.split('.')[0] for m in me.materials]; me.transform(Matrix.Translation((-28.5, 0, 7.7)) @ Matrix.Rotation(math.pi, 4, 'Z'))
    for a in list(me.color_attributes): me.color_attributes.remove(a)
    ca = me.color_attributes.new('Color', 'FLOAT_COLOR', 'CORNER'); col = np.ones((len(me.loops), 4), np.float32); ux = me.uv_layers.new(name='UVMap'); uv = np.zeros((len(me.loops), 2), np.float32)
    for p in me.polygons:
        col[list(p.loop_indices), :3] = hexlin(SLOT[names[p.material_index]][1]); a = max(range(3), key=lambda i: abs(p.normal[i]))
        for l in p.loop_indices: c = me.vertices[me.loops[l].vertex_index].co; uv[l] = ((c.y, c.z) if a == 0 else (c.x, c.z) if a == 1 else (c.x, c.y)); uv[l] /= 3.6
    ca.data.foreach_set('color', col.ravel()); ux.data.foreach_set('uv', uv.ravel()); idx = {}; order = []
    for i, x in enumerate(names):
        s = SLOT[x][0]
        if s not in idx: idx[s] = len(order); order.append(s)
    k = [idx[SLOT[names[p.material_index]][0]] for p in me.polygons]; me.materials.clear(); [me.materials.append(mat(s)) for s in order]; me.polygons.foreach_set('material_index', k)
    me.color_attributes.active_color = me.color_attributes['Color']; me.color_attributes.render_color_index = 0
bpy.ops.object.select_all(action='DESELECT')
for q in OB: q.select_set(True)
bpy.context.view_layer.objects.active = OB[0]; bpy.ops.object.join(); o = OB[0]; o.name = 'JR_Portal'; o.data.name = 'JR_Portal'
bake_ao([o], .65, 1.6, 10, None); print('@@ ao %.0fs' % (time.time() - T0))
zz = [v.co.z for v in o.data.vertices]; xx = [v.co.x for v in o.data.vertices]; print('@@ box x', round(min(xx), 2), round(max(xx), 2), 'z', round(min(zz), 2), round(max(zz), 2))
export('jr_portal.glb', [o], images='WEBP', quality=82)
if 'norender' not in args():
    bpy.ops.import_scene.gltf(filepath=os.path.join(MODELS, 'jr_station_crossing.glb')); [setattr(q, 'hide_render', True) for q in D if q.name.startswith(('JR_Pier', 'JR_Cap'))]
    w = sc.world or bpy.data.worlds.new('w'); sc.world = bpy.data.worlds.new('w2'); sc.world.use_nodes = True; sc.world.node_tree.nodes['Background'].inputs[0].default_value = (.55, .65, .8, 1); sc.world.node_tree.nodes['Background'].inputs[1].default_value = 1
    sc.compositing_node_group = None; sc.render.use_compositing = False; sc.render.use_sequencer = False; sc.use_nodes = False if hasattr(sc, 'use_nodes') else None
    l = bpy.data.lights.new('s', 'SUN'); l.energy = 3; q = D.new('s', l); q.rotation_euler = (.7, -.5, .3); sc.collection.objects.link(q); c = D.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(c); sc.camera = c
    sc.view_settings.look = 'None'; sc.view_settings.exposure = 0; sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 800, 600, 100; sc.cycles.samples = 24; sc.cycles.use_denoising = True; sc.cycles.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; sc.render.image_settings.file_format = 'PNG'
    for n, p, t, f in (('jrp_out', (-15, 1.75, 10.4), (-40, .3, 11.2), 20), ('jrp_in', (-46, -4, 9.4), (-25, 0, 12.2), 24), ('jrp_side', (-52, -30, 4), (-22, -4, 11), 24)):
        c.location = p; c.rotation_euler = (Vector(t) - Vector(p)).to_track_quat('-Z', 'Y').to_euler(); c.data.lens = f; sc.render.filepath = os.path.join(HERE, 'preview', n + '.png') if os.path.isdir(os.path.join(HERE, 'preview')) else os.path.join(tmp, n + '.png'); bpy.ops.render.render(write_still=True); print('@@ shot', sc.render.filepath)
