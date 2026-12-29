"""Offline lighting for BLACK ICE with Cycles (CPU).

python bake.py view  <png> cam=x,y,z,tx,ty,tz[,fov][;next...] [layers=both|base] [spp=48] [size=960x540]
python bake.py atlas <int|props|ext|tun|terrain|probes> <base|mains> <outdir> [spp=64] [scale=1]
Result of a bake is irradiance/pi, i.e. what a white diffuse surface would show, stored as float .npy.
"""
import sys, os, math, pickle, time
import numpy as np, bpy
HERE = os.path.dirname(os.path.abspath(__file__)); B = pickle.load(open(f'{HERE}/bake.pkl', 'rb')); MATS, ALB = B['mats'], B['albedo']; names = list(MATS)
opt = dict(a.split('=', 1) for a in sys.argv[2:] if '=' in a); pos = [a for a in sys.argv[2:] if '=' not in a]; mode = sys.argv[1]
layer = opt.get('layers', 'both') if mode == 'view' else pos[1]
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = 'CYCLES'; cy = sc.cycles; cy.device = 'CPU'; cy.samples = int(opt.get('spp', 48)); cy.use_adaptive_sampling = mode == 'view'; cy.max_bounces = 7; cy.diffuse_bounces = 6; cy.sample_clamp_indirect = 4; cy.sample_clamp_direct = 0; cy.caustics_reflective = cy.caustics_refractive = False; sc.view_settings.view_transform = 'AgX' if mode == 'view' else 'Raw'
if 'threads' in opt: sc.render.threads_mode = 'FIXED'; sc.render.threads = int(opt['threads'])
img = None
def material(n):
    m = MATS[n]; a = np.array(ALB.get(m.get('t'), (.5, .5, .5)), float).reshape(-1)[:3] if m.get('t') else np.zeros(3); col = np.clip(a * m['c'], .01, .88)
    M = bpy.data.materials.new(n); M.use_nodes = True; t = M.node_tree; t.nodes.clear(); o = t.nodes.new('ShaderNodeOutputMaterial'); d = t.nodes.new('ShaderNodeBsdfDiffuse'); d.inputs[0].default_value = (*col, 1); t.links.new(d.outputs[0], o.inputs[0])
    if m.get('flag') == 'emit' and mode == 'view' and (m['power'] == 'base' or layer == 'both'): e = t.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = (*m['c'], 1); e.inputs[1].default_value = m['e'] * .5; t.links.new(e.outputs[0], o.inputs[0])
    if m.get('flag') == 'chain': tr = t.nodes.new('ShaderNodeBsdfTransparent'); mx = t.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value = .82; t.links.new(d.outputs[0], mx.inputs[1]); t.links.new(tr.outputs[0], mx.inputs[2]); t.links.new(mx.outputs[0], o.inputs[0])
    n_ = t.nodes.new('ShaderNodeTexImage'); n_.name = 'BAKE'; t.nodes.active = n_; return M
mats = [material(n) for n in names]
def mesh(name, V, F, M=None, uv=None, N=None, smooth=True):
    me = bpy.data.meshes.new(name); F = np.asarray(F, np.int32); me.vertices.add(len(V)); me.vertices.foreach_set('co', np.asarray(V, np.float32).ravel()); me.loops.add(F.size); me.loops.foreach_set('vertex_index', F.ravel()); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(0, F.size, 3, dtype=np.int32))
    if uv is not None: l = me.uv_layers.new(name='lm'); l.data.foreach_set('uv', np.asarray(uv, np.float32)[F.ravel()].ravel())
    me.update(); ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob)
    if M is None: me.materials.append(mats[names.index('snow')])
    else:
        used = np.unique(M); lut = np.zeros(len(names), np.int32); lut[used] = np.arange(len(used)); [me.materials.append(mats[i]) for i in used]; me.polygons.foreach_set('material_index', lut[M].astype(np.int32))
    if smooth and N is not None: me.polygons.foreach_set('use_smooth', np.ones(len(F), bool)); me.normals_split_custom_set_from_vertices(np.asarray(N, float).tolist())
    return ob
obs = {}
for a, d in B['atlases'].items(): obs[a] = mesh(a, d['V'], d['F'], d['M'], d['UV1'], d['N'])
T = B['terrain']; H = T['H']; ny, nx = H.shape; X, Y = np.meshgrid(T['x0'] + np.arange(nx) * T['res'], T['y0'] + np.arange(ny) * T['res']); V = np.stack([X, Y, H], -1).reshape(-1, 3); i = (np.arange(nx - 1) + np.arange(ny - 1)[:, None] * nx).ravel(); cx, cyy = V[i, 0] + .25, V[i, 1] + .25; keep = np.ones(len(i), bool)
for x0, y0, x1, y1 in T['holes']: keep &= ~((cx > x0) & (cx < x1) & (cyy > y0) & (cyy < y1))
i = i[keep]; F = np.concatenate([np.c_[i, i + 1, i + nx + 1], np.c_[i, i + nx + 1, i + nx]]); uv = np.c_[(V[:, 0] - T['x0']) / (T['x1'] - T['x0']), (V[:, 1] - T['y0']) / (T['y1'] - T['y0'])]; obs['terrain'] = mesh('terrain', V, F, None, uv); obs['terrain'].data.polygons.foreach_set('use_smooth', np.ones(len(F), bool))
# closed door leaves keep the spaces separate; trees are plain cones
tv, tf = [], []
for x, y, z, s, _ in B['trees']:
    for r, h0, h1 in ((1.25, 1.4, 3.6), (.95, 3.0, 5.6)): o = len(tv); tv += [(x + r * s * math.cos(a), y + r * s * math.sin(a), z + h0 * s) for a in np.arange(7) * .8976] + [(x, y, z + h1 * s)]; tf += [(o + j, o + (j + 1) % 7, o + 7) for j in range(7)] + [(o + (j + 1) % 7, o + j, o + 7) for j in range(0)]
trees = mesh('trees', tv, tf, np.full(len(tf), names.index('dark')))
for (x, y, z, w, yaw) in B.get('doors', []):
    c, s = math.cos(yaw), math.sin(yaw); P = [(x + c * a * w / 2 - s * b * .02, y + s * a * w / 2 + c * b * .02, z + h) for h in (0, 2.12) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; Q = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)]; f = [t for q in Q for t in ((q[0], q[1], q[2]), (q[0], q[2], q[3]))]; mesh('door', P, f, np.full(len(f), names.index('door')))
import mathutils
for l in B['lights']:
    if layer != 'both' and l['group'] != layer: continue
    L = bpy.data.lights.new('l', {'area': 'AREA', 'point': 'POINT', 'spot': 'SPOT'}[l['kind']]); L.energy = l['power'] * (1 if l['kind'] == 'area' else 2.2); L.color = l['color']; o = bpy.data.objects.new('l', L); sc.collection.objects.link(o)
    d = mathutils.Vector(l['d']).normalized(); u = mathutils.Vector(l['u']); u = (u - d * u.dot(d)).normalized(); zc = -d; yv = zc.cross(u); m = mathutils.Matrix((u, yv, zc)).transposed().to_4x4(); m.translation = mathutils.Vector(l['p']); o.matrix_world = m
    if l['kind'] == 'area': L.shape = 'RECTANGLE'; L.size, L.size_y = l['size']; L.spread = math.radians(170)
    else: L.shadow_soft_size = l['size'][0]
    if l['kind'] == 'spot': L.spot_size = math.radians(l['angle']); L.spot_blend = .7
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; bg = nt.nodes['Background'] if 'Background' in nt.nodes else nt.nodes.new('ShaderNodeBackground')
SKY = (.072, .098, .142)
if layer in ('base', 'both'):   # blizzard sky: soft blue, a little brighter overhead and towards the east
    g = nt.nodes.new('ShaderNodeTexGradient'); tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeVectorMath'); mp.operation = 'DOT_PRODUCT'; mp.inputs[1].default_value = (.28, .12, .62); ad = nt.nodes.new('ShaderNodeMath'); ad.operation = 'MULTIPLY_ADD'; ad.inputs[1].default_value = .75; ad.inputs[2].default_value = .72; nt.links.new(tc.outputs['Generated'], mp.inputs[0]); nt.links.new(mp.outputs['Value'], ad.inputs[0]); nt.links.new(ad.outputs[0], bg.inputs[1]); bg.inputs[0].default_value = (*SKY, 1)
else: bg.inputs[1].default_value = 0
t0 = time.time()
if mode == 'view':
    cam = bpy.data.cameras.new('c'); o = bpy.data.objects.new('c', cam); sc.collection.objects.link(o); sc.camera = o; cam.clip_start = .02; W, Hh = map(int, opt.get('size', '640x360').split('x')); sc.render.resolution_x, sc.render.resolution_y = W, Hh; cy.use_denoising = True; sc.render.use_persistent_data = True
    for i, cs in enumerate(opt['cam'].split(';')):   # colour is lifted per shot so dark spaces can be judged
        c = [float(v) for v in cs.split(',')]; o.location = c[:3]; o.rotation_euler = (mathutils.Vector(c[3:6]) - mathutils.Vector(c[:3])).to_track_quat('-Z', 'Y').to_euler(); cam.angle = math.radians(c[6] if len(c) > 6 else 80); sc.view_settings.exposure = c[7] if len(c) > 7 else float(opt.get('ev', 0)); sc.render.filepath = os.path.abspath(pos[0]).replace('.png', f'_{i}.png'); bpy.ops.render.render(write_still=True)
else:
    a, out = pos[0], pos[2]; sc_ = float(opt.get('scale', 1))
    if a == 'probes':
        P = np.array(B['probes']); n = len(P); r = .012; fv, ff, fu = [], [], []; dirs = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
        for j, p in enumerate(P):
            for q, d in enumerate(dirs):
                d = np.array(d, float); u = np.roll(np.abs(d), 1); v = np.cross(d, u); o = len(fv); fv += [p + r * (d + s * u + t * v) for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; ff += [(o, o + 1, o + 2), (o, o + 2, o + 3)]; fu += [((q * 4 + 4 * s) / 24, (j * 4 + 4 * t) / (4 * n)) for s, t in ((0, 0), (1, 0), (1, 1), (0, 1))]
        ob = mesh('probes', fv, ff, None, fu, smooth=False); W, Hh = 24, 4 * n
    else: ob = obs[a]; W, Hh = (int(1024 * sc_), int(2048 * sc_)) if a == 'terrain' else (int(B['atlases'][a]['size'] * sc_),) * 2
    img = bpy.data.images.new('t', W, Hh, float_buffer=True, alpha=True); img.generated_color = (0, 0, 0, 0)
    for m in mats: m.node_tree.nodes['BAKE'].image = img; m.node_tree.nodes.active = m.node_tree.nodes['BAKE']
    bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob
    if a != 'terrain': obs['terrain'].hide_set(False)
    bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, margin=0 if a == 'probes' else 6, margin_type='EXTEND', use_clear=True)
    px = np.empty(W * Hh * 4, np.float32); img.pixels.foreach_get(px); px = px.reshape(Hh, W, 4)
    if a == 'probes': px = px[..., :3].reshape(-1, 4, 6, 4, 3).mean((1, 3))
    np.save(f'{out}/{a}_{layer}.npy', px.astype(np.float32)); print(a, layer, 'mean', px[..., :3].mean((0, 1)), 'max', px[..., :3].max())
print('done %.0fs' % (time.time() - t0))
