"""Characters: MakeHuman core body (CC0) + our own winter clothing, rebound to a compact skeleton.

usage: python chars.py <makehuman-data/package> <skin texture dir> <assets dir> [preview.png]
Character space: metres, Y up, facing +Z, feet on y=0. Output: chars.bin / chars.json
"""
import sys, os, json, math, glob
import numpy as np, bpy, bmesh
from scipy.spatial import cKDTree, ConvexHull
from PIL import Image, ImageFilter
MH, SKIN, OUT = sys.argv[1:4]; PREVIEW = sys.argv[4] if len(sys.argv) > 4 else None; D_ = f'{MH}/public/data'
rng = np.random.default_rng(4)
def faces3(d):   # three.js JSON v3 faces
    f = d['faces']; i = 0; out = []
    while i < len(f):
        t = f[i]; i += 1; q = 4 if t & 1 else 3; v = f[i:i + q]; i += q; m = 0; uv = None
        if t & 2: m = f[i]; i += 1
        if t & 4: i += 1
        if t & 8: uv = f[i:i + q]; i += q
        if t & 16: i += 1
        if t & 32: i += q
        if t & 64: i += 1
        if t & 128: i += q
        tr = [(0, 1, 2)] + ([(0, 2, 3)] if q == 4 else []); out += [([v[a] for a in x], m, [uv[a] for a in x] if uv else [0, 0, 0]) for x in tr]
    return np.array([o[0] for o in out]), np.array([o[1] for o in out]), np.array([o[2] for o in out])
base = json.load(open(f'{D_}/models/human_full_size.json')); BV = np.array(base['vertices']).reshape(-1, 3); BF, BM, BT = faces3(base); BUV = np.array(base['uvs'][0]).reshape(-1, 2); GN = [m['DbgName'] for m in base['materials']]
TL = sorted(json.load(open(f'{MH}/src/json/targets/target-list.json'))['targets']); TI = {t.split('/')[-1].replace('.target', ''): i for i, t in enumerate(TL)}; TB = np.memmap(f'{D_}/targets/targets.bin', np.int16, 'r').reshape(len(TL), -1, 3)
grp = lambda n: np.unique(BF[BM == GN.index(n)])

# ---------------------------------------------------------------- skeleton: name, parent, joint helper, source bones
S2 = [('hips', None, 'pelvis', ['root', 'pelvis', 'spine05']), ('spine', 'hips', 'spine-3', ['spine04', 'spine03']), ('chest', 'spine', 'spine-2', ['spine02', 'spine01', 'breast']), ('neck', 'chest', 'neck', ['neck']), ('head', 'neck', 'head', ['*'])]
for s in 'LR':
    l = s.lower(); S2 += [(f'cla{s}', 'chest', f'{l}-clavicle', [f'clavicle.{s}', f'shoulder01.{s}']), (f'ua{s}', f'cla{s}', f'{l}-shoulder', [f'upperarm01.{s}', f'upperarm02.{s}']), (f'la{s}', f'ua{s}', f'{l}-elbow', [f'lowerarm01.{s}', f'lowerarm02.{s}']), (f'ha{s}', f'la{s}', f'{l}-hand', [f'wrist.{s}', *[f'metacarpal{i}.{s}' for i in range(1, 5)]])]
    for f in range(1, 6): S2 += [(f'f{f}{j}{s}', f'f{f}{j - 1}{s}' if j > 1 else f'ha{s}', f'{l}-finger-{f}-{j}', [f'finger{f}-{j}.{s}']) for j in range(1, 4)]
    S2 += [(f'th{s}', 'hips', f'{l}-upper-leg', [f'upperleg01.{s}', f'upperleg02.{s}']), (f'sh{s}', f'th{s}', f'{l}-knee', [f'lowerleg01.{s}', f'lowerleg02.{s}']), (f'ft{s}', f'sh{s}', f'{l}-ankle', [f'foot.{s}', 'metatarsal']), (f'to{s}', f'ft{s}', f'{l}-foot-1', ['toe'])]
BN = [b[0] for b in S2]; BI = {n: i for i, n in enumerate(BN)}; missing = [b[2] for b in S2 if 'joint-' + b[2] not in GN]
if missing: print('missing joints', missing, [g for g in GN if 'spine' in g or 'foot' in g or 'neck' in g or 'head' in g or 'pelvis' in g]); sys.exit(1)
def boneof(n):
    n = n.replace('____head', ''); side = n[-1] if n[-2:] in ('.L', '.R') else ''
    for nm, _, _, src in S2:
        for s in src:
            if s == n or (s in ('root', 'pelvis', 'spine05', 'breast', 'neck') and n.startswith(s)): return BI[nm]
            if s in ('metatarsal', 'toe') and n.startswith(s) and nm[-1] == side: return BI[nm]
    return BI['head']
B2 = np.array([boneof(b['name']) for b in base['bones']]); SW = np.zeros((len(BV), len(BN)), np.float32); ii, ww = np.array(base['skinIndices']).reshape(-1, 4), np.array(base['skinWeights']).reshape(-1, 4)
for c in range(4): np.add.at(SW, (np.arange(len(BV)), B2[ii[:, c]]), ww[:, c])
SW /= np.maximum(SW.sum(1, keepdims=True), 1e-6)
def morph(w, scale):
    V = BV.copy()
    for n, a in w.items(): V += TB[TI[n]].astype(float) * 1e-3 * a
    V *= .1 * scale; V[:, 1] -= V[np.unique(BF[BM == 0]), 1].min(); J = np.array([V[grp('joint-' + b[2])].mean(0) for b in S2]); return V, J

# ---------------------------------------------------------------- mesh helpers
def compact(V, F, *att): u, i = np.unique(F, return_inverse=True); return (V[u], i.reshape(F.shape), *[a[u] for a in att])
def vnormals(V, F):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); N = np.zeros_like(V)
    for c in range(3): np.add.at(N, F[:, c], n)
    return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
def adj(n, F):
    import scipy.sparse as sp
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); e = np.concatenate([e, e[:, ::-1]]); A = sp.csr_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (n, n)); A.data[:] = 1; return sp.diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A
def smooth(V, F, it, k=.5, X=None): X = V if X is None else X; A = adj(len(X), F); [X := X * (1 - k) + (A @ X) * k for _ in range(it)]; return X
def ob(V, F, name='o'):
    me = bpy.data.meshes.new(name); me.from_pydata(np.asarray(V).tolist(), [], np.asarray(F).tolist()); me.update(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o
def arr(o):
    dg = bpy.context.evaluated_depsgraph_get(); me = o.evaluated_get(dg).to_mesh(); me.calc_loop_triangles(); V = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', V); F = np.empty(len(me.loop_triangles) * 3, int); me.loop_triangles.foreach_get('vertices', F); return V.reshape(-1, 3), F.reshape(-1, 3)
def cap(V, F):
    """Weld, then close every open boundary with a fan to the centre of its loop."""
    from scipy.sparse import csr_matrix; from scipy.sparse.csgraph import connected_components
    _, first, inv = np.unique(np.round(V, 5), axis=0, return_index=True, return_inverse=True); V = V[first]; F = inv.reshape(-1)[F]; F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 2] != F[:, 0])]
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); s = {tuple(x) for x in e.tolist()}; o = np.array([x for x in s if (x[1], x[0]) not in s]).reshape(-1, 2)
    if not len(o): return V, F
    lab = connected_components(csr_matrix((np.ones(len(o)), (o[:, 0], o[:, 1])), (len(V),) * 2), directed=False)[1]; new = []
    for l in np.unique(lab[o[:, 0]]): m = o[lab[o[:, 0]] == l]; new += [(q, p, len(V)) for p, q in m.tolist()]; V = np.concatenate([V, [V[np.unique(m)].mean(0)]])
    return V, np.concatenate([F, new])
def voxel(parts, size, sm=6, tris=None):
    """Fuse closed shells into one skin."""
    V, F, o = [], [], 0
    for v, f in parts: V.append(v); F.append(f + o); o += len(v)
    x = ob(np.concatenate(V), np.concatenate(F)); m = x.modifiers.new('r', 'REMESH'); m.mode = 'VOXEL'; m.voxel_size = size; v, f = arr(x); bpy.data.objects.remove(x); v = smooth(v, f, sm); return v, f
def decimate(v, f, tris):
    x = ob(v, f); m = x.modifiers.new('d', 'DECIMATE'); m.ratio = min(1, tris / len(f)); r = arr(x); bpy.data.objects.remove(x); return r
def hullring(P, c, n=32, off=0.):
    """Radius of the convex outline of 2D points P around centre c at n angles."""
    h = P[ConvexHull(P).vertices] - c; a = np.arange(n) / n * 2 * math.pi; d = np.stack([np.cos(a), np.sin(a)], 1); r = np.zeros(n)
    for i in range(len(h)):
        p, q = h[i], h[(i + 1) % len(h)]; e = q - p; den = d[:, 0] * e[1] - d[:, 1] * e[0]; t = (p[0] * e[1] - p[1] * e[0]) / np.where(abs(den) < 1e-9, 1e-9, den); s = (p[0] * d[:, 1] - p[1] * d[:, 0]) / np.where(abs(den) < 1e-9, 1e-9, den); ok = (t > 0) & (s >= -1e-6) & (s <= 1 + 1e-6); r = np.where(ok, np.maximum(r, t), r)
    return c + d * (r + off)[:, None]
def rings(R, closed=True):
    """Loft a list of equal-length rings (each [n,3])."""
    n, m = len(R[0]), len(R); V = np.concatenate(R); F = [t for j in range(m - 1) for i in range(n) for t in ((j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n), (j * n + i, (j + 1) * n + (i + 1) % n, (j + 1) * n + i))]
    if closed: c0, c1 = len(V), len(V) + 1; V = np.concatenate([V, [R[0].mean(0)], [R[-1].mean(0)]]); F += [(c0, (i + 1) % n, i) for i in range(n)] + [(c1, (m - 1) * n + i, (m - 1) * n + (i + 1) % n) for i in range(n)]
    F = np.array(F); vol = np.einsum('ij,ij->', V[F[:, 0]], np.cross(V[F[:, 1]], V[F[:, 2]])); return V, (F if vol > 0 else F[:, ::-1])
def tube(P, r, n=8, closed=False):
    P = np.array(P, float); T = np.gradient(P, axis=0); 
    if closed: T = np.roll(P, -1, 0) - np.roll(P, 1, 0)
    T /= np.linalg.norm(T, axis=1, keepdims=True); u = np.cross(T[0], [0.1, 1, .2]); out = []; r = np.broadcast_to(r, len(P))
    for p, t, q in zip(P, T, r): u = u - t * (u @ t); u /= np.linalg.norm(u); v = np.cross(t, u); a = np.arange(n) / n * 2 * math.pi; out.append(p + q * (np.outer(np.cos(a), u) + np.outer(np.sin(a), v)))
    return rings(out + ([out[0]] if closed else []), not closed)
def rbox(c, s, R=np.eye(3), b=.006):
    x = ob([(sx * s[0] / 2, sy * s[1] / 2, sz * s[2] / 2) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]); m = x.modifiers.new('b', 'BEVEL'); m.width = b; m.segments = 2; v, f = arr(x); bpy.data.objects.remove(x); return v @ np.asarray(R).T + c, f
def fuse(*p): V, F, o = [], [], 0; [(V.append(v), F.append(f + (o if i == 0 else o))) or (o := o + len(v)) for i, (v, f) in enumerate(p)]; return np.concatenate(V), np.concatenate(F)
def n3(P, f, seed=0):   # cheap smooth 3D noise
    r = np.random.default_rng(seed); s = np.zeros(len(P))
    for _ in range(7): d = r.normal(size=3); d /= np.linalg.norm(d); s += np.sin(P @ d * f * r.uniform(.6, 1.6) * 6.283 + r.uniform(0, 6.28))
    return s / 3.2

class Char:
    def __init__(c, name, w, scale): c.name = name; c.V, c.J = morph(w, scale); c.parts = []; c.body = grp('body'); c.tree = cKDTree(c.V[c.body]); c.j = lambda n: c.J[BI[n]]
    def weights(c, P, k=8, it=6, F=None, only=None):
        ids = c.body if only is None else c.body[SW[c.body][:, [BI[b] for b in only]].sum(1) > .5]; d, i = cKDTree(c.V[ids]).query(P, k); w = 1 / np.maximum(d, 1e-4) ** 2; w /= w.sum(1, keepdims=True); W = np.einsum('ij,ijk->ik', w, SW[ids][i]); W = smooth(None, F, it, .5, W) if F is not None and it else W; return W / W.sum(1, keepdims=True)
    def add(c, mat, V, F, W, UV=None, N=None, col=None, tile=.4, seamUV=None):
        """seamUV: per-corner uv [nf,3,2]; vertices are split where corners disagree."""
        W = np.asarray(W, np.float32); N = vnormals(V, F) if N is None else N; col = np.ones(len(V)) if col is None else col
        if UV is None and seamUV is None:   # box projection by face
            n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); ax = abs(n).argmax(1); P = V[F]; seamUV = np.where((ax == 0)[:, None, None], P[..., [2, 1]], np.where((ax == 1)[:, None, None], P[..., [0, 2]], P[..., [0, 1]])) / tile
        if seamUV is not None:
            key = np.c_[F.reshape(-1), np.round(seamUV.reshape(-1, 2) * 2048)]; u, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); vi = F.reshape(-1)[first]; V, N, W, col, UV, F = V[vi], N[vi], W[vi], col[vi], seamUV.reshape(-1, 2)[first], inv.reshape(-1, 3)
        o = np.argsort(-W, 1)[:, :4]; ww = np.take_along_axis(W, o, 1); ww /= np.maximum(ww.sum(1, keepdims=True), 1e-6); c.parts.append(dict(mat=mat, V=V, N=N, UV=UV, F=F, I=o, W=ww, C=col))
    def rigid(c, mat, vf, bone, tile=.4): V, F = vf; W = np.zeros((len(V), len(BN))); W[:, BI[bone]] = 1; x, f2 = flat(V, F); c.add(mat, x, f2, np.repeat(W[:1], len(x), 0), tile=tile)
    def sub(c, sel, group='body'):
        F = BF[BM == GN.index(group)]; T = BT[BM == GN.index(group)]; m = sel(c.V[F].mean(1)) if callable(sel) else sel; return F[m], T[m]

def flat(V, F, ang=50):   # keep edges sharper than ang
    x = ob(V, F); me = x.data; me.polygons.foreach_set('use_smooth', np.ones(len(F), bool)); m = x.modifiers.new('e', 'EDGE_SPLIT'); m.split_angle = math.radians(ang); r = arr(x); bpy.data.objects.remove(x); return r

def cyl_uv(V, F, a, b, front, tile, circ):
    """Cylindrical metric UV about axis a->b with the seam away from 'front'."""
    ax = (b - a) / np.linalg.norm(b - a); e = front - ax * (front @ ax); e /= np.linalg.norm(e); g = np.cross(ax, e); d = V - a; t = np.arctan2(d @ g, d @ e) / (2 * math.pi) * circ; h = d @ ax; u = t[F]; m = u.max(1, keepdims=True) - u.min(1, keepdims=True) > circ / 2; u = np.where(m & (u < 0), u + circ, u); return np.stack([u, h[F]], -1) / tile

def coat(c, mat, hem, pad=.036, tris=7000, quilt=True, tile=.42, collar='fur', belt=True, hood=False):
    J = c.j; F, _ = c.sub(lambda p: p[:, 1] > hem - .02, 'helper-tights'); V, F, ids = compact(c.V, F, np.arange(len(c.V))); wrist = {s: J('la' + s) + (J('ha' + s) - J('la' + s)) * .97 for s in 'LR'}
    # drop anything past the wrists or above the neck
    keep = np.ones(len(F), bool); P = V[F].mean(1)
    for s in 'LR': ax = J('ha' + s) - J('la' + s); ax /= np.linalg.norm(ax); keep &= (P - wrist[s]) @ ax < 0
    keep &= P[:, 1] < J('neck')[1] + .045; V, F = compact(V, F[keep])[:2]; V, F = cap(V, F); V = smooth(V, F, 3); N = vnormals(V, F); hip, wa, ch = J('hips')[1], J('spine')[1] + .03, J('chest')[1]
    arm = np.minimum(1, np.maximum.reduce([np.clip((abs(V[:, 0]) - abs(J('uaL')[0])) / .06, 0, 1)])); off = pad * (1 - .12 * arm); off = off + .012 * np.exp(-((V[:, 1] - ch) / .12) ** 2) * (1 - arm); V = V + N * off[:, None]
    # skirt: convex outline of hips and thighs, flaring towards the hem
    core = c.V[c.body]; core = core[(SW[c.body][:, [BI[b] for b in ('hips', 'spine', 'thL', 'thR')]].sum(1) > .6)]; R = []
    for y in np.linspace(wa + .02, hem, 14):
        s = core[abs(core[:, 1] - max(y, hip - .22)) < .02][:, [0, 2]]; t = max(0, (wa - y) / (wa - hem)); r = hullring(s, s.mean(0), 40, pad * .95 + .028 * t ** 1.2); R.append(np.c_[r[:, 0], np.full(40, y), r[:, 1]])
    v, f = voxel([(V, F), rings(R)], .0115, 7); A = (J('uaL'), J('laL'), J('haL')); n = vnormals(v, f)
    # folds: pleats around the belt, rings at elbow and wrist, broad creases elsewhere
    ang = np.arctan2(v[:, 0], v[:, 2] - J('spine')[2]); tor = np.clip((abs(J('uaL')[0]) + .02 - abs(v[:, 0])) / .05, 0, 1); d = .0035 * n3(v * [1, .45, 1], 5.2, 1) + .0022 * n3(v * [1, .35, 1], 11, 2)
    if belt: g = np.exp(-((v[:, 1] - wa) / .085) ** 2) * tor; d += g * (-.012 + .006 * np.sin(ang * 23 + 2 * n3(v, 2, 3))) 
    d += tor * np.clip((wa - v[:, 1]) / (wa - hem), 0, 1) * .009 * np.sin(ang * 9 + 1.4 * n3(v, 1.5, 4))
    for s in 'LR':
        e, h = J('la' + s), J('ha' + s); ax = (h - e) / np.linalg.norm(h - e); ups = (e - J('ua' + s)) / np.linalg.norm(e - J('ua' + s)); q = (v - e) @ ax; on = (1 - tor) * (np.sign(v[:, 0]) == np.sign(e[0])); L = np.linalg.norm(h - e)
        d += on * (.007 * np.exp(-(q / .075) ** 2) * np.sin(q * 165 + 1.6 * n3(v, 4, 5)) + .006 * np.exp(-((q - L * .8) / .06) ** 2) * np.sin(q * 190 + n3(v, 5, 6)) + .003 * np.sin((v - e) @ ups * 95 + 2 * n3(v, 3, 7)))
    v = v + n * d[:, None]; v = smooth(v, f, 1)
    # hollow hem and cuffs so nothing looks capped
    n = vnormals(v, f); dn = np.clip((-n[:, 1] - .25) / .5, 0, 1) * np.clip((hem + .06 - v[:, 1]) / .03, 0, 1); dn = smooth(None, f, 4, .5, dn[:, None])[:, 0]; v[:, 1] += .075 * np.clip(dn * 1.25, 0, 1)
    v, f = decimate(v, f, tris); W = c.weights(v, 8, 10, f); t = np.clip((hip + .02 - v[:, 1]) / (hip - hem + .02), 0, 1) * .62; low = (v[:, 1] < hip + .03) & (abs(v[:, 0]) < abs(J('uaL')[0]) + .03); side = 1 / (1 + np.exp(-v[:, 0] / .035)); X = np.zeros_like(W); X[:, BI['hips']] = 1 - t; X[:, BI['thL']] = t * side; X[:, BI['thR']] = t * (1 - side); b = np.clip((hip + .05 - v[:, 1]) / .08, 0, 1)[:, None] * low[:, None]; W = W * (1 - b) + X * b
    # uv: torso and sleeves unrolled separately
    fc = v[f].mean(1); sl = abs(fc[:, 0]) > abs(J('uaL')[0]) + .015; uv = cyl_uv(v, f, np.array([0, 0, J('spine')[2]]), np.array([0, 1., J('spine')[2]]), np.array([0, 0, 1.]), tile, 1.26)
    for s in 'LR': m = sl & (np.sign(fc[:, 0]) == np.sign(J('la' + s)[0])); uv[m] = cyl_uv(v, f, J('ua' + s), J('ha' + s), np.array([0, .3, 1.]), tile, .5)[m] + 7
    tor = np.clip((abs(J("uaL")[0]) + .02 - abs(v[:, 0])) / .05, 0, 1); ao = np.clip(1 - .25 * np.exp(-((v[:, 1] - wa) / .03) ** 2) * tor * belt, 0, 1); c.add(mat, v, f, W, col=ao, seamUV=uv); c.coatTree = (cKDTree(v), W, v)
    core2 = v[abs(v[:, 0]) < abs(J('uaL')[0]) + .01]
    def ring(y, off, n=36, dz=0): s = core2[abs(core2[:, 1] - y) < .016][:, [0, 2]]; r = hullring(s, s.mean(0), n, off); return np.c_[r[:, 0], np.full(n, y + dz), r[:, 1]]
    c.ring = ring
    if belt: r = [ring(wa - .024, .002), ring(wa - .024, .0075), ring(wa + .024, .0075), ring(wa + .024, .002)]; bv, bf = rings(r, False); c.add('strap', bv, bf, c.weights(bv, 8, 0), tile=.3); fz = ring(wa, .009)[:, 2].max(); c.rigid('brass', rbox((0, wa, fz), (.062, .05, .008)), 'spine')
    # front placket, buttons, pockets
    fr = lambda x, y: float(core2[(abs(core2[:, 0] - x) < .02) & (abs(core2[:, 1] - y) < .02) & (core2[:, 2] > J('spine')[2])][:, 2].max(initial=J('spine')[2] + .1))
    for y in np.linspace(wa + .1, ch + .14, 4): z = fr(.0, y); a = np.arange(14) / 14 * 6.283; c.add('brass', *rings([np.c_[.012 + np.cos(a) * r, y + np.sin(a) * r, np.full(14, z + h)] for r, h in ((.0105, -.004), (.0105, .003), (.008, .005))]), np.eye(len(BN))[[BI['chest' if y > ch - .1 else 'spine']] * 44], tile=.1)
    for x in (-.115, .115):
        y = hip - .015; z = fr(x, y); p = rbox((x, y, z + .001), (.15, .17, .022), roty_(math.atan2(x, .2) * .9), .009); c.add(mat, *p, c.weights(p[0], 8, 0), tile=tile); q = rbox((x, y + .065, z + .013), (.158, .055, .01), roty_(math.atan2(x, .2) * .9), .004); c.add(mat, *q, c.weights(q[0], 8, 0), tile=tile, col=np.full(len(q[0]), .85))
    ny = J('neck')[1] + .012
    if collar:
        P = []
        for a in np.arange(22) / 22 * 6.283: P.append((math.sin(a) * .098, ny + .012 - .042 * math.cos(a) + .012 * abs(math.sin(a)), J('neck')[2] + .012 + math.cos(a) * .098))
        v, f = tube(P, .040 if collar == 'fur' else .024, 14, True); v, f = subdiv(v, f, 1); n = vnormals(v, f); v += n * (.006 * n3(v, 14, 8) + .003 * n3(v, 40, 9))[:, None] * (1 if collar == 'fur' else .3); W = c.weights(v, 8, 0, only=('chest', 'neck', 'claL', 'claR')); W[:, BI['chest']] += 1; c.add('fur' if collar == 'fur' else mat, v, f, W / W.sum(1, keepdims=True), tile=.16)
    if hood:
        P = [(math.sin(a) * .13, ny + .0 - .012 * math.cos(a), J('neck')[2] - .045 - math.cos(a) * .115) for a in np.linspace(-2.0, 2.0, 18)]; v, f = tube(P, .05 * np.sin(np.linspace(.35, 2.79, 18)) ** .7 + .008, 12); v, f = subdiv(v, f, 1); n = vnormals(v, f); v += n * (.008 * n3(v, 8, 10))[:, None]; W = np.zeros((len(v), len(BN))); W[:, BI['chest']] = 1; c.add(mat, v, f, W, tile=tile)
def roty_(a): c, s = math.cos(a), math.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def subdiv(v, f, l): x = ob(v, f); m = x.modifiers.new('s', 'SUBSURF'); m.levels = l; r = arr(x); bpy.data.objects.remove(x); return r

def trousers(c, mat, top, bottom=.24, pad=.022, tris=2600):
    J = c.j; F, _ = c.sub(lambda p: (p[:, 1] < top) & (p[:, 1] > bottom - .05), 'helper-tights'); V, F = compact(c.V, F)[:2]; V, F = cap(V, F); V = smooth(V, F, 4); V = V + vnormals(V, F) * pad; v, f = voxel([(V, F)], .012, 6); n = vnormals(v, f); d = .004 * n3(v * [1, .5, 1], 6, 11)
    for s in 'LR': q = v[:, 1] - J('sh' + s)[1]; on = np.sign(v[:, 0]) == np.sign(J('sh' + s)[0]); d += on * (.007 * np.exp(-(q / .07) ** 2) * np.sin(q * 150 + 2 * n3(v, 4, 12)) + .009 * np.exp(-((v[:, 1] - bottom - .05) / .06) ** 2) * (1 + .5 * np.sin(q * 160 + n3(v, 5, 13))))
    v += n * d[:, None]; v, f = decimate(v, f, tris); fc = v[f].mean(1); uv = np.zeros((len(f), 3, 2))
    for s in 'LR': m = np.sign(fc[:, 0]) == np.sign(J('sh' + s)[0]); uv[m] = cyl_uv(v, f, J('ft' + s), J('th' + s), np.array([0, 0, 1.]), .42, .56)[m]
    c.add(mat, v, f, c.weights(v, 8, 6, f), seamUV=uv)

def boots(c, mat='boot', top=.33):
    J = c.j; F, _ = c.sub(lambda p: p[:, 1] < top + .06); V, F = compact(c.V, F)[:2]
    for s in 'LR':
        sg = np.sign(J('ft' + s)[0]); m = np.sign(V[F].mean(1)[:, 0]) == sg; v, f = compact(V, F[m])[:2]; ank, toe = J('ft' + s), v[v[:, 2].argmax()]
        shaft = []; 
        for y in np.linspace(top, .085, 9): p = v[abs(v[:, 1] - y) < .024]; p = p[p[:, 2] < ank[2] + .08][:, [0, 2]]; r = hullring(p, p.mean(0), 28, .019 + .008 * (y > .28) + .002 * math.sin(y * 90)); shaft.append(np.c_[r[:, 0], np.full(28, y), r[:, 1]])
        d = toe - ank; d[1] = 0; d /= np.linalg.norm(d); sd = np.array([d[2], 0, -d[0]]); q = (v - ank); al, la, up = q @ d, q @ sd, v[:, 1]; foot = []; a0, a1 = al[up < .06].min(), al.max()
        for t in np.linspace(0, 1, 13):
            a = a0 + (a1 - a0) * t; w = (abs(al - a) < .014) & (up < .115); p = np.c_[la[w], up[w]]; p = np.r_[p, [[p[:, 0].min(), .0], [p[:, 0].max(), .0]]]; ctr = np.array([p[:, 0].mean(), p[:, 1].max() * .5]); r = hullring(p, ctr, 28, .011); r[:, 1] = np.maximum(r[:, 1], .012); foot.append(ank * [1, 0, 1] + d * (a + (-.012 if t == 0 else .016 if t == 1 else 0)) + r[:, :1] * sd + r[:, 1:] * [0, 1., 0])
        x, g = voxel([rings(shaft), rings(foot)], .0085, 9); nn = vnormals(x, g); x += nn * (.0025 * n3(x, 9, 14) + .004 * np.exp(-((x[:, 1] - .12) / .035) ** 2) * np.sin(x[:, 1] * 260))[:, None]; x[:, 1] = np.maximum(x[:, 1], .014); x, g = decimate(x, g, 1100); c.add(mat, x, g, c.weights(x, 8, 5, g), tile=.4)
        low = x[(x[:, 1] < .05)][:, [0, 2]]; r = hullring(low, low.mean(0), 30, .004); so = [np.c_[r[:, 0], np.full(30, y), r[:, 1]] for y in (.0, .027)]; w_, g_ = flat(*rings(so)); c.add('rubber', w_, g_, c.weights(w_, 6, 0), tile=.2)

def gloves(c, mat='glove'):
    J = c.j
    for s in 'LR':
        ax = J('ha' + s) - J('la' + s); L = np.linalg.norm(ax); ax /= L; F, _ = c.sub(lambda p: ((p - J('ha' + s)) @ ax > -.05) & (np.sign(p[:, 0]) == np.sign(J('ha' + s)[0])) & (np.linalg.norm(p - J('ha' + s), axis=1) < .28)); V, F, ids = compact(c.V, F, np.arange(len(c.V))); N = vnormals(V, F); V = smooth(V + N * .0042, F, 2); W = SW[ids]; 
        tr = cKDTree(V); V, F = decimate(V, F, 1700); W = W[tr.query(V)[1]]; c.add(mat, V, F, W, tile=.16)
        P = [J('ha' + s) - ax * t for t in (.0, .02, .05, .09)]; u = np.cross(ax, [0, 0, 1.]); u /= np.linalg.norm(u); w = np.cross(ax, u); a = np.arange(20) / 20 * 6.283; R = [p + r * (np.outer(np.cos(a), u) * 1.12 + np.outer(np.sin(a), w) * .92) for p, r in zip(P, (.034, .039, .043, .044))]; v, f = rings(R, False); v, f = subdiv(v, f, 1); W = np.zeros((len(v), len(BN))); t = np.clip((v - J('ha' + s)) @ ax / .05 + 1, 0, 1); W[:, BI['ha' + s]] = t; W[:, BI['la' + s]] = 1 - t; c.add(mat, v, f, W, tile=.16)

def head(c, mat, cut=None):
    """Skin of head and neck with original UVs. cut(p) removes hidden faces."""
    F, T = c.sub(lambda p: (p[:, 1] > c.j('neck')[1] - .03) & (abs(p[:, 0]) < .13) & ((True if cut is None else ~cut(p)))); W = SW; N = vnormals(c.V, BF[BM == 0]); u = BUV[T]; c.add(mat, c.V, F, W, N=N, seamUV=np.stack([u[..., 0], 1 - u[..., 1]], -1) if False else u)
def proxy(c, path, mat, grow=0., k=None):
    d = json.load(open(path)); F, _, T = faces3(d); UV = np.array(d['uvs'][0]).reshape(-1, 2); r, w, o = np.array(d['ref_vIdxs']), np.array(d['weights']), np.array(d['offsets'], float); r = r.reshape(len(r), -1); w = np.array(w, float).reshape(len(w), -1); V = np.einsum('ij,ijk->ik', w, c.V[r]) + o * .1 * (k or 1.); W = np.einsum('ij,ijk->ik', np.clip(w, 0, None), SW[r]); W /= np.maximum(W.sum(1, keepdims=True), 1e-6)
    if grow: V = V + vnormals(V, F) * grow
    c.add(mat, V, F, W, seamUV=UV[T]); return V, F
def ushanka(c, mat='hat', fur='fur'):
    H = c.V[c.body]; hb = SW[c.body][:, BI['head']] > .5; H = H[hb]; ey = (c.V[grp('helper-l-eye')].mean(0) + c.V[grp('helper-r-eye')].mean(0)) / 2; top = H[:, 1].max(); br = ey[1] + .036; tilt = lambda z: (z - ey[2]) * -.16
    def R(y, off, n=30): s = H[abs(H[:, 1] - min(y, top - .03)) < .01][:, [0, 2]]; r = hullring(s, H[abs(H[:, 1] - br) < .02][:, [0, 2]].mean(0), n, off); return np.c_[r[:, 0], y + tilt(r[:, 1]) * .35, r[:, 1]]
    ctr = R(br, 0).mean(0); q = [R(br, .013), R(br + .03, .015), R(br + .06, .016)]; b = q[-1]; q += [ctr + (b - ctr) * [s, 1, s] + [0, h, 0] for s, h in ((1.0, .028), (.93, .05), (.72, .066), (.4, .074), (.1, .076))]; v, f = subdiv(*rings(q), 1); v += vnormals(v, f) * (.002 * n3(v, 9, 20))[:, None]; hw = lambda n: np.eye(len(BN))[[BI['head']] * n]; c.add(mat, v, f, hw(len(v)), tile=.35)
    band = [R(br + h, o) for h, o in ((-.012, .012), (-.018, .026), (-.004, .037), (.03, .041), (.058, .036), (.068, .022), (.06, .014))]; v, f = subdiv(*rings(band, False), 1); n = vnormals(v, f); v += n * (.0045 * n3(v, 16, 21) + .003 * n3(v, 45, 22))[:, None]; c.add(fur, v, f, hw(len(v)), tile=.16)
    fl = rbox((0, br + .03, R(br + .03, .037)[:, 2].max() + .004), (.125, .078, .02), np.eye(3), .009); v, f = subdiv(*fl, 1); v[:, 2] -= (v[:, 0] / .0625) ** 2 * .018; v += vnormals(v, f) * (.004 * n3(v, 20, 23))[:, None]; c.add(fur, v, f, hw(len(v)), tile=.16)
    z = v[:, 2].max(); a = np.arange(18) / 18 * 6.283; v, f = flat(*rings([np.c_[np.cos(a) * r, br + .034 + np.sin(a) * r, np.full(18, z + h)] for r, h in ((.0125, -.006), (.0125, .001), (.0095, .003), (.0085, .0005))])); c.add('badge', v, f, hw(len(v)), tile=.1); return br
def eyes(c): proxy(c, glob.glob(f'{D_}/proxies/eyes/Low-Poly/*.json')[0], 'eye')
def balaclava(c, mat='knit'):
    ey = (c.V[grp('helper-l-eye')].mean(0) + c.V[grp('helper-r-eye')].mean(0)) / 2; F, _ = c.sub(lambda p: (p[:, 1] > c.j('neck')[1] - .02) & (abs(p[:, 0]) < .12)); V, F, ids = compact(c.V, F, np.arange(len(c.V))); V, F = cap(V, F); v, f = voxel([(V + vnormals(V, F) * .004, F)], .0065, 10); v += vnormals(v, f) * .005; fold = np.exp(-((v[:, 1] - (ey[1] - .14)) / .04) ** 2); v += vnormals(v, f) * (fold * .006 * np.sin(v[:, 1] * 240 + n3(v, 4, 30)))[:, None]
    p = v[f].mean(1); e = ((p[:, 0]) / .058) ** 4 + ((p[:, 1] - ey[1] - .004) / .024) ** 4 < 1; f = f[~(e & (p[:, 2] > ey[2] - .03))]; v, f = compact(v, f)[:2]; v, f = decimate(v, f, 2200); W = c.weights(v, 8, 4, f); c.add(mat, v, f, W, tile=.12)
    return ey
def glasses(c):
    L, R = c.V[grp('helper-l-eye')].mean(0), c.V[grp('helper-r-eye')].mean(0); z = max(L[2], R[2]) + .022; W = lambda n: np.eye(len(BN))[[BI['head']] * n]
    for e in (L, R): a = np.arange(26) / 26 * 6.283; v, f = tube(np.c_[e[0] * 1.05 + np.cos(a) * .0245, e[1] - .003 + np.sin(a) * .0205, np.full(26, z)], .0014, 6, True); c.add('wire', v, f, W(len(v))); s = np.sign(e[0]); v, f = tube([(e[0] * 1.05 + s * .0245, e[1] + .004, z), (s * .073, e[1] + .006, z - .012), (s * .078, e[1] + .008, z - .06), (s * .078, e[1] + .002, z - .105)], .0014, 6); c.add('wire', v, f, W(len(v)))
    v, f = tube([(-.011, L[1] + .003, z), (0, L[1] + .006, z + .003), (.011, L[1] + .003, z)], .0014, 6); c.add('wire', v, f, W(len(v)))
def webbing(c, officer=False):
    J = c.j; wa = J('spine')[1] + .03; r = c.ring(wa, .0)
    def at(a, off): i = np.argmin(abs(np.arctan2(r[:, 0], r[:, 2] - J('spine')[2]) - a)); d = np.array([math.sin(a), 0, math.cos(a)]); return r[i] + d * off, roty_(a)
    if not officer:
        for a in (-.75, .75): p, R = at(a, .03); c.rigid('canvas_g', fuse(rbox(p, (.125, .13, .062), R, .012), rbox(p + [0, .04, 0] + R @ [0, 0, .026], (.132, .06, .018), R, .006)), 'spine')
        p, R = at(-2.5, .045); c.rigid('metal_g', subdiv(*rbox(p + [0, -.03, 0], (.12, .17, .07), R, .025), 1), 'hips')
        # shoulder straps
        for s in (-1, 1):
            cv = c.coatTree[2]; q = lambda x: cv[abs(cv[:, 0] - x) < .02]; sh = J('neck')[1] - .055; P = []; X_ = lambda t: s * (.085 + .025 * math.sin(t * math.pi))
            for t in np.linspace(0, .4, 8): y = wa + .02 + (sh - wa) * t / .4; m = q(X_(t)); m = m[abs(m[:, 1] - y) < .025]; P.append((X_(t), y, m[:, 2].max() + .005))
            m = q(X_(.5)); i = m[:, 1].argmax(); P.append((X_(.5), m[i, 1] + .006, m[i, 2]))
            for t in np.linspace(.6, 1, 8): y = wa + .02 + (sh - wa) * (1 - t) / .4; m = q(X_(t)); m = m[abs(m[:, 1] - y) < .025]; P.append((X_(t), y, m[:, 2].min() - .005))
            P = np.array(P); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); X = np.array([1., 0, 0]); No = np.cross(X, T); R_ = [p + a * X * .019 + b * n * .0035 for p, n in zip(P, No) for a, b in ()] ; v, f = flat(*rings([np.array([p + X * .019 - n * .003, p + X * .019 + n * .003, p - X * .019 + n * .003, p - X * .019 - n * .003]) for p, n in zip(P, No)])); c.add('strap', v, f, c.weights(v, 8, 0), tile=.3)
    else:
        p, R = at(-1.35, .035); c.rigid('strap', fuse(rbox(p + [0, -.07, 0], (.05, .2, .1), R, .015)), 'hips')
        p, R = at(1.2, .03); c.rigid('canvas_g', rbox(p + [0, -.08, 0], (.2, .16, .04), R, .01), 'hips')

U = 'universal-male-young-averagemuscle-averageweight'
def soldier():
    c = Char('soldier', {'caucasian-male-young': 1, U: .7, 'universal-male-young-maxmuscle-averageweight': .3}, 1.05); trousers(c, 'trouser', c.j('hips')[1] + .02); coat(c, 'parka', c.j('hips')[1] - .2); boots(c); gloves(c); webbing(c); ey = balaclava(c); head(c, 'skin_a', lambda p: (((p[:, 0]) / .066) ** 2 + ((p[:, 1] - ey[1]) / .034) ** 2 > 1) | (p[:, 2] < ey[2] - .035)); eyes(c); ushanka(c); return c
def tavik():
    c = Char('tavik', {'caucasian-male-young': .35, 'caucasian-male-old': .65, U: .4, 'universal-male-old-averagemuscle-averageweight': .6}, 1.055); trousers(c, 'trouser', c.j('hips')[1] + .02); coat(c, 'greatcoat', c.j('hips')[1] - .36, .034, 7600, tile=.3); boots(c, 'bootleather', .36); gloves(c, 'gloveblack'); webbing(c, True); eyes(c); br = ushanka(c, 'hat', 'fur'); head(c, 'skin_t', lambda p: (p[:, 1] > br + .05)); proxy(c, f'{D_}/proxies/eyebrows/eyebrow006/eyebrow006.json', 'brow_t', .0008); return c
def quennell():
    c = Char('quennell', {'caucasian-female-young': .45, 'caucasian-female-old': .55, 'universal-female-young-averagemuscle-averageweight': .45, 'universal-female-old-averagemuscle-averageweight': .55}, 1.0); trousers(c, 'cord', c.j('hips')[1] + .02, .22, .014); coat(c, 'anorak', c.j('hips')[1] - .16, .03, 6400, tile=.5, collar='knit', belt=False, hood=True); boots(c, 'boot', .3); gloves(c, 'gloveknit'); eyes(c); head(c, 'skin_q'); proxy(c, f'{D_}/proxies/hair/ponytail01/ponytail01.json', 'hair_q', .001); proxy(c, f'{D_}/proxies/eyebrows/eyebrow003/eyebrow003.json', 'brow_q', .0008); glasses(c); return c
bpy.ops.wm.read_factory_settings(use_empty=True)
import time; t0 = time.time(); chars = [soldier(), tavik(), quennell()]; print('built %.0fs' % (time.time() - t0))

# ---------------------------------------------------------------- textures (MakeHuman team, CC0)
os.makedirs(f'{OUT}/models', exist_ok=True)
sk = lambda n: Image.open(f'{SKIN}/skin_{n}.jpg').convert('RGB')
def skin(out, a, b=None, t=0, size=1024, rough=1): im = sk(a); im = Image.blend(im, sk(b).resize(im.size), t) if b else im; im.resize((size, size), Image.LANCZOS).save(f'{OUT}/models/{out}.webp', quality=88)
skin('skin_a', 'young_caucasian_male', size=512); skin('skin_t', 'middleage_caucasian_male', 'old_caucasian_male', .35); skin('skin_q', 'middleage_caucasian_female', 'old_caucasian_female', .4)
def find(*p):
    for q in p:
        if os.path.exists(q): return q
import glob
Image.open(find(f'{D_}/proxies/eyes/Low-Poly/textures/grey_eye.png', *glob.glob(f'{D_}/proxies/eyes/*/textures/*'), *glob.glob(f'{SKIN}/eye*'))).convert('RGB').resize((256, 256)).save(f'{OUT}/models/eye.webp', quality=90)
h = Image.open(find(f'{D_}/proxies/hair/ponytail01/textures/ponytail01_diffuse.png')).convert('RGBA').resize((1024, 1024), Image.LANCZOS); a = np.asarray(h).astype(float); g = a[..., :3].mean(-1, keepdims=True); g = (g / max(g[a[..., 3] > 128].mean(), 1)); a[..., :3] = np.clip(g ** .8 * np.array([118, 104, 92]), 0, 255); Image.fromarray(a.astype(np.uint8)).save(f'{OUT}/models/hair_q.webp', quality=88)
for n, e, col in (('brow_t', 'eyebrow006', (44, 34, 26)), ('brow_q', 'eyebrow003', (78, 64, 54))): a = np.asarray(Image.open(glob.glob(f'{D_}/proxies/eyebrows/{e}/textures/*.png')[0]).convert('RGBA').resize((256, 256))).copy(); a[..., :3] = col; Image.fromarray(a).save(f'{OUT}/models/{n}.webp', quality=88)

# ---------------------------------------------------------------- export
blob = bytearray()
def put(x):
    while len(blob) % 4: blob.append(0)
    o = len(blob); blob.extend(np.ascontiguousarray(x).tobytes()); return o
meta = dict(bones=[[n, BI[p] if p else -1] for n, p, _, _ in S2], chars={})
for c in chars:
    by = {}
    for p in c.parts: by.setdefault(p['mat'], []).append(p)
    out = []
    for m, ps in by.items():
        off = np.cumsum([0] + [len(p['V']) for p in ps]); cat = lambda k_: np.concatenate([p[k_] for p in ps]); V = cat('V'); F = np.concatenate([p['F'] + o for p, o in zip(ps, off)]); w = (cat('W') * 255).round().astype(np.uint8); w[:, 0] += (255 - w.sum(1)).astype(np.uint8)
        out.append(dict(mat=m, nv=len(V), ni=F.size, pos=put(V.astype(np.float32)), nor=put(np.c_[(cat('N') * 127).round(), np.zeros(len(V))].astype(np.int8)), uv=put(cat('UV').astype(np.float32)), si=put(cat('I').astype(np.uint8)), sw=put(w), col=put((np.clip(cat('C'), 0, 1) * 255).astype(np.uint8)), idx=put(F.astype(np.uint32).reshape(-1))))
    meta['chars'][c.name] = dict(joints=c.J.round(5).tolist(), parts=out, eye=[float(x) for x in (c.V[grp('helper-l-eye')].mean(0) + c.V[grp('helper-r-eye')].mean(0)) / 2]); print(c.name, 'height %.2f' % c.V[c.body][:, 1].max(), 'tris', sum(p['ni'] for p in out) // 3, {p['mat']: p['ni'] // 3 for p in out})
open(f'{OUT}/chars.bin', 'wb').write(blob); json.dump(meta, open(f'{OUT}/chars.json', 'w'), separators=(',', ':')); print('chars.bin %.2f MB' % (len(blob) / 1e6))

if PREVIEW:
    COL = dict(parka=(.10, .11, .075), greatcoat=(.075, .085, .09), anorak=(.42, .13, .04), trouser=(.07, .075, .055), cord=(.09, .075, .06), fur=(.12, .095, .075), hat=(.09, .10, .07), boot=(.06, .05, .045), rubber=(.02, .02, .02), knit=(.05, .055, .05), strap=(.07, .04, .025), brass=(.4, .28, .1), skin_a=(.5, .3, .22), skin_t=(.5, .3, .22), skin_q=(.55, .34, .26), eye=(.8, .8, .8), hair_q=(.2, .17, .14), badge=(.4, .4, .4))
    for i, c in enumerate(chars):
        for p in c.parts:
            o = ob(p['V'] + [(i - 1) * 1.5, 0, 0], p['F']); o.data.polygons.foreach_set('use_smooth', np.ones(len(p['F']), bool)); o.data.normals_split_custom_set_from_vertices(p['N'].tolist()); M = bpy.data.materials.new(p['mat']); M.use_nodes = True; b = M.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*COL.get(p['mat'], (.1, .1, .1)), 1); b.inputs['Roughness'].default_value = .8; tx = f"{OUT}/models/{p['mat']}.webp"
            if os.path.exists(tx):
                l = o.data.uv_layers.new(); l.data.foreach_set('uv', p['UV'][p['F'].ravel()].astype(np.float32).ravel()); t = M.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(tx); M.node_tree.links.new(t.outputs[0], b.inputs['Base Color'])
                if p['mat'][:4] in ('hair', 'brow'): M.node_tree.links.new(t.outputs[1], b.inputs['Alpha'])
            o.data.materials.append(M); 
    import mathutils
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 12; sc.cycles.use_denoising = True; sc.view_settings.view_transform = 'AgX'; w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.5, .55, .62, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .5; L = bpy.data.lights.new('k', 'AREA'); L.energy = 220; L.size = 1.5; lo = bpy.data.objects.new('k', L); lo.location = (2.5, 3, 3); lo.rotation_euler = (mathutils.Vector((0, 1, 0)) - lo.location).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(lo)
    cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co; sc.render.use_persistent_data = True
    def shot(n, p, t, fov, res): co.location = p; f = (mathutils.Vector(t) - mathutils.Vector(p)).normalized(); r = f.cross(mathutils.Vector((0, 1, 0))).normalized(); u = r.cross(f); m = mathutils.Matrix((r, u, -f)).transposed().to_4x4(); m.translation = p; co.matrix_world = m; cam.angle = math.radians(fov); sc.render.resolution_x, sc.render.resolution_y = res; sc.render.filepath = PREVIEW.replace('.png', f'_{n}.png'); bpy.ops.render.render(write_still=True)
    shot('full', (0, 1.0, 5.2), (0, .92, 0), 50, (1000, 460)); shot('back', (3.0, 1.3, -4.2), (0, .92, 0), 50, (1000, 460)); [shot(f'f{i}', ((i - 1) * 1.5 + .25, 1.66, .95), ((i - 1) * 1.5, 1.6, 0), 28, (330, 360)) for i in range(3)]
