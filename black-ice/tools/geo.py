"""Small geometry kit for the BLACK ICE level build (numpy only, Z up, metres).

Every primitive emits vertices with explicit normals, a tiling UV (metres / tile size) and *charts*: rectangles
in metres that are later packed into a lightmap atlas on exact texel centres. Chamfers take the lightmap texel of the
face they touch, so they never bleed.
"""
import math, contextlib
import numpy as np

def rotz(a): c, s = math.cos(a), math.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.]])
def rotx(a): c, s = math.cos(a), math.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c.real]])
def roty(a): c, s = math.cos(a), math.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
D = math.radians

class Kit:
    def __init__(k, mats, prints):
        k.mats, k.prints = mats, prints
        k.R, k.t = np.eye(3), np.zeros(3)
        k.zone, k.atlas = 'ext', 'ext'
        k.parts = []; k.colliders = []; k.floors = []; k.den = 1.0
        k.proto = None; k.protos = {}
    @contextlib.contextmanager
    def at(k, x=0, y=0, z=0, yaw=0, R=None):
        o = k.R, k.t; m = rotz(D(yaw)) if R is None else rotz(D(yaw)) @ R
        k.t = k.t + k.R @ np.array([x, y, z], float); k.R = k.R @ m
        try: yield
        finally: k.R, k.t = o
    @contextlib.contextmanager
    def ctx(k, **kw):
        o = {a: getattr(k, a) for a in kw}
        for a, v in kw.items(): setattr(k, a, v)
        try: yield
        finally:
            for a, v in o.items(): setattr(k, a, v)
    @contextlib.contextmanager
    def prototype(k, name):
        """Collects parts into a named movable object (doors, props the game moves) instead of the static level."""
        o = k.R, k.t, k.proto; k.R, k.t, k.proto = np.eye(3), np.zeros(3), name; k.protos.setdefault(name, [])
        try: yield
        finally: k.R, k.t, k.proto = o

    # -- emit: quads/polys grouped into charts
    def emit(k, mat, V, N, UV, F, charts, cuv, den=1.0):
        """V,N,UV,cuv per vertex; F triangles; charts: list of (vertex index array, w, h) with cuv in metres inside [0..w]x[0..h]."""
        V = np.asarray(V, float) @ k.R.T + k.t; N = fix_poles(N, F) @ k.R.T
        p = dict(mat=mat, V=V, N=N, UV=np.asarray(UV, float), F=np.asarray(F, int), charts=charts, cuv=np.asarray(cuv, float), zone=k.zone, atlas=k.atlas, den=den * k.den)
        (k.protos[k.proto] if k.proto else k.parts).append(p)
    def scale(k, mat): return k.mats[mat].get('s', 1.0)

    def quad(k, mat, a, b, c, d, uv=None, den=1.0, two=False):
        """Planar quad a,b,c,d counter-clockwise. uv = atlas rect name (prints/screens) or None for metric tiling."""
        P = np.array([a, b, c, d], float); n = np.cross(P[1] - P[0], P[3] - P[0]); n /= np.linalg.norm(n)
        w, h = np.linalg.norm(P[1] - P[0]), np.linalg.norm(P[3] - P[0]); loc = np.array([[0, 0], [w, 0], [w, h], [0, h]])
        if uv is not None:
            r = k.prints[uv] if isinstance(uv, str) else uv; U = np.array([[r[0], r[1]], [r[2], r[1]], [r[2], r[3]], [r[0], r[3]]])
        else: U = k.wuv(P, np.tile(n, (4, 1))) / k.scale(mat)
        k.emit(mat, P, np.tile(n, (4, 1)), U, [[0, 1, 2], [0, 2, 3]], [(np.arange(4), w, h)], loc, den)
        if two: k.quad(mat, b, a, d, c, uv, den)
    @staticmethod
    def wuv(P, N):
        """Box projection in local metres so neighbouring parts line up."""
        P = np.asarray(P, float); N = np.abs(np.asarray(N)); ax = N.argmax(1); U = np.empty((len(P), 2))
        U[:] = P[:, :2]; m = ax == 0; U[m] = P[m][:, [1, 2]]; m = ax == 1; U[m] = P[m][:, [0, 2]]; return U

    def box(k, mat, cx, cy, cz, sx, sy, sz, b=.006, skip='', faces=None, den=1.0, col=False, uvrot=False):
        """Chamfered box. skip: faces to drop, from 'xXyYzZ' (lower case = negative side). faces: {side: material or (mat, print)}."""
        h = np.array([sx, sy, sz]) / 2; b = min(b, h.min() * .45); c = np.array([cx, cy, cz], float); s = k.scale(mat)
        V, N, U, C, F, ch = [], [], [], [], [], []; idx = {}
        for ax in range(3):
            for sg in (-1, 1):
                key = 'xyz'[ax] if sg < 0 else 'XYZ'[ax]
                u, v = [(1, 2), (0, 2), (0, 1)][ax]; n = np.zeros(3); n[ax] = sg; flip = (sg > 0) == (ax == 1); q = []
                for du, dv in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    p = np.zeros(3); p[ax] = sg * h[ax]; p[u] = du * (h[u] - b); p[v] = dv * (h[v] - b); q.append(p)
                q = np.array(q); w, hh = 2 * (h[u] - b), 2 * (h[v] - b); loc = np.array([[0, 0], [w, 0], [w, hh], [0, hh]])
                idx[(ax, sg)] = (q + c, n, loc, w, hh)
                if key in skip: continue
                if faces and key in faces:
                    fm = faces[key]; m, pr = fm if isinstance(fm, tuple) else (fm, None); qq = q + c
                    if flip: qq = qq[[1, 0, 3, 2]]
                    k.quad(m, *qq, uv=pr, den=den); continue
                i = len(V) and sum(map(len, V)); tri = [[0, 2, 1], [0, 3, 2]] if flip else [[0, 1, 2], [0, 2, 3]]
                uvv = k.wuv(q + c, np.tile(n, (4, 1))); uvv = uvv[:, ::-1] if uvrot else uvv
                V.append(q + c); N.append(np.tile(n, (4, 1))); U.append(uvv / s); C.append(loc); F += [[i + a for a in t] for t in tri]
                ch.append((np.arange(i, i + 4), w, hh)); idx[(ax, sg)] += (i,)
        if b > 1e-4:
            # Chamfer strips borrow lightmap coordinates from one neighbour (zero area in the atlas).
            tot = sum(map(len, V))
            def strip(fa, fb, ea, eb):
                nonlocal tot
                A, B = idx[fa], idx[fb]
                if len(A) < 6 and len(B) < 6: return
                src, es, oth, eo = (A, ea, B, eb) if len(A) == 6 else (B, eb, A, ea)
                P = np.array([src[0][es[0]], src[0][es[1]], oth[0][eo[1]], oth[0][eo[0]]]); Nn = np.array([src[1], src[1], oth[1], oth[1]])
                g = np.cross(P[1] - P[0], P[3] - P[0]); t = [[0, 1, 2], [0, 2, 3]] if g @ (src[1] + oth[1]) > 0 else [[0, 2, 1], [0, 3, 2]]
                L = np.array([src[2][es[0]], src[2][es[1]], src[2][es[1]], src[2][es[0]]]); uu = k.wuv(P, np.tile(src[1], (4, 1)))
                V.append(P); N.append(Nn); U.append(uu / s); C.append(L); F.extend([[tot + a for a in q] for q in t]); link.append((src[5], np.arange(tot, tot + 4))); tot += 4
            link = []; e = lambda ax, sg, wh, side: None
            # corner order in each face: (-,-),(+,-),(+,+),(-,+) over (u,v)
            edge = {('u', -1): (0, 3), ('u', 1): (1, 2), ('v', -1): (0, 1), ('v', 1): (3, 2)}
            for sx_ in (-1, 1):
                for sy_ in (-1, 1): strip((0, sx_), (1, sy_), edge['u', sy_], edge['u', sx_])
                for sz_ in (-1, 1): strip((0, sx_), (2, sz_), edge['v', sz_], edge['u', sx_])
            for sy_ in (-1, 1):
                for sz_ in (-1, 1): strip((1, sy_), (2, sz_), edge['v', sz_], edge['v', sy_])
            for base, ids in link:
                for j, (vi, w, hh) in enumerate(ch):
                    if vi[0] == base: ch[j] = (np.concatenate([vi, ids]), w, hh); break
        if V: k.emit(mat, np.concatenate(V), np.concatenate(N), np.concatenate(U), F, ch, np.concatenate(C), den)
        if col: k.solid(cx, cy, cz, sx, sy, sz)

    def cyl(k, mat, p0, p1, r0, r1=None, seg=16, b=None, caps=(True, True), den=1.0, col=False, capmat=None):
        r1 = r0 if r1 is None else r1; p0, p1 = np.array(p0, float), np.array(p1, float); ax = p1 - p0; L = np.linalg.norm(ax); ax /= L
        t = np.array([1., 0, 0]) if abs(ax[0]) < .9 else np.array([0, 1., 0]); u = np.cross(ax, t); u /= np.linalg.norm(u); v = np.cross(ax, u)
        b = min(.004, r0 * .2) if b is None else b; s = k.scale(mat); a = np.linspace(0, 2 * math.pi, seg + 1); ring = np.outer(np.cos(a), u) + np.outer(np.sin(a), v)
        slope = (r0 - r1) / L; nn = ring + ax * slope; nn /= np.linalg.norm(nn, axis=1, keepdims=True); circ = 2 * math.pi * max(r0, r1)
        V = np.concatenate([p0 + ax * b + ring * r0, p1 - ax * b + ring * r1]); N = np.concatenate([nn, nn]); al = a / (2 * math.pi) * circ
        cu = np.concatenate([np.stack([al, np.zeros_like(al)], 1), np.stack([al, np.full_like(al, L)], 1)]); n = seg + 1
        F = [f for i in range(seg) for f in ([i, i + 1, n + i + 1], [i, n + i + 1, n + i])]; ch = [(np.arange(2 * n), circ, L)]; U = cu / s
        k.emit(mat, V, N, U, F, ch, cu, den)
        for e, (p, r, sg) in enumerate(((p0, r0, -1), (p1, r1, 1))):
            if not caps[e] or r < 1e-3: continue
            rr = r - b; m = capmat or mat; P = p + ring[:-1] * rr; loc = np.stack([np.cos(a[:-1]), np.sin(a[:-1])], 1) * rr + rr; nn2 = np.tile(ax * sg, (seg, 1))
            tri = [[0, i, i + 1] if sg > 0 else [0, i + 1, i] for i in range(1, seg - 1)]
            VV, NN, UU, CC, FF = [P], [nn2], [loc / s], [loc], list(tri)
            if b > 1e-4:
                VV += [P, p - ax * sg * b + ring[:-1] * r]; NN += [nn2, nn[:-1]]; UU += [loc / s, loc / s]; CC += [loc, loc]
                for i in range(seg):
                    j = (i + 1) % seg; q = [seg + i, seg + j, 2 * seg + j, 2 * seg + i]; q = q if sg < 0 else q[::-1]; FF += [[q[0], q[1], q[2]], [q[0], q[2], q[3]]]
            # lathe faces must face outwards
            VV = np.concatenate(VV); FF = np.array(FF); g = np.cross(VV[FF[:, 1]] - VV[FF[:, 0]], VV[FF[:, 2]] - VV[FF[:, 0]]); cn = np.concatenate(NN)[FF].mean(1); fl = (g * cn).sum(1) < 0; FF[fl] = FF[fl][:, ::-1]
            k.emit(m, VV, np.concatenate(NN), np.concatenate(UU), FF, [(np.arange(len(VV)), 2 * rr, 2 * rr)], np.concatenate(CC), den)
        if col: k.solid(*((p0 + p1) / 2), *(np.abs(p1 - p0) + 2 * r0 * (1 - np.abs(ax)) * .9))

    def lathe(k, mat, prof, seg=20, den=1.0, sharp=False):
        """Revolve (r,z) points about local Z, bottom to top."""
        prof = np.array(prof, float); s = k.scale(mat); a = np.linspace(0, 2 * math.pi, seg + 1); segs = np.diff(prof, axis=0); ln = np.linalg.norm(segs, axis=1); sn = np.stack([segs[:, 1], -segs[:, 0]], 1) / np.maximum(ln, 1e-9)[:, None]
        pn = np.zeros_like(prof); pn[:-1] += sn; pn[1:] += sn; pn /= np.maximum(np.linalg.norm(pn, axis=1), 1e-9)[:, None]; cum = np.r_[0, np.cumsum(ln)]; circ = 2 * math.pi * max(prof[:, 0].max(), 1e-3); n = seg + 1; m = len(prof)
        V = np.array([[r * math.cos(t), r * math.sin(t), z] for r, z in prof for t in a]); N = np.array([[q[0] * math.cos(t), q[0] * math.sin(t), q[1]] for q in pn for t in a]); cu = np.array([[t / (2 * math.pi) * circ, c] for c in cum for t in a])
        F = [f for j in range(m - 1) for i in range(seg) for f in ([j * n + i, j * n + i + 1, (j + 1) * n + i + 1], [j * n + i, (j + 1) * n + i + 1, (j + 1) * n + i])]
        if sharp:   # split rings for hard edges
            V2, N2, C2, F2 = [], [], [], []
            for j in range(m - 1):
                o = len(V2) * n; nr = np.array([[sn[j][0] * math.cos(t), sn[j][0] * math.sin(t), sn[j][1]] for t in a])
                for q in (j, j + 1): V2.append(V[q * n:(q + 1) * n]); N2.append(nr); C2.append(cu[q * n:(q + 1) * n])
                F2 += [f for i in range(seg) for f in ([o + i, o + i + 1, o + n + i + 1], [o + i, o + n + i + 1, o + n + i])]
            V, N, cu, F = np.concatenate(V2), np.concatenate(N2), np.concatenate(C2), F2
        k.emit(mat, V, N, cu / s, F, [(np.arange(len(V)), circ, cum[-1])], cu, den)

    def tube(k, mat, pts, r, seg=8, den=.6, smooth=True):
        """Round pipe or cable through points."""
        P = np.array(pts, float); T = np.gradient(P, axis=0) if len(P) > 2 else np.tile(P[1] - P[0], (2, 1)); T /= np.linalg.norm(T, axis=1, keepdims=True); t = np.array([0, 0, 1.]) if abs(T[0][2]) < .9 else np.array([1., 0, 0]); V, N, C = [], [], []; a = np.linspace(0, 2 * math.pi, seg + 1); cum = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; circ = 2 * math.pi * r
        u = np.cross(T[0], t); u /= np.linalg.norm(u)
        for p, d, c in zip(P, T, cum):
            u = u - d * (u @ d); u /= np.linalg.norm(u); v = np.cross(d, u); ring = np.outer(np.cos(a), u) + np.outer(np.sin(a), v); V.append(p + ring * r); N.append(ring); C.append(np.stack([a / (2 * math.pi) * circ, np.full_like(a, c)], 1))
        n = seg + 1; F = [f for j in range(len(P) - 1) for i in range(seg) for f in ([j * n + i, j * n + i + 1, (j + 1) * n + i + 1], [j * n + i, (j + 1) * n + i + 1, (j + 1) * n + i])]
        C = np.concatenate(C); k.emit(mat, np.concatenate(V), np.concatenate(N), C / k.scale(mat), F, [(np.arange(len(C)), circ, cum[-1])], C, den)

    def pipe(k, mat, pts, r, bend=None, seg=8, den=.6):
        """Pipe with rounded elbows."""
        P = [np.array(p, float) for p in pts]; bend = bend or r * 2.2; out = [P[0]]
        for i in range(1, len(P) - 1):
            a, b, c = P[i - 1], P[i], P[i + 1]; d0 = (a - b) / np.linalg.norm(a - b); d1 = (c - b) / np.linalg.norm(c - b)
            for t in np.linspace(0, 1, 5): out.append((1 - t) ** 2 * (b + d0 * bend) + 2 * t * (1 - t) * b + t * t * (b + d1 * bend))
        out.append(P[-1]); k.tube(mat, out, r, seg, den)

    def wire(k, mat, a, b, sag=.0, r=.008, n=8, seg=4, den=.12):
        a, b = np.array(a, float), np.array(b, float); k.tube(mat, [a + (b - a) * t - np.array([0, 0, sag * 4 * t * (1 - t)]) for t in np.linspace(0, 1, n if sag else 2)], r, seg, den)

    def prism(k, mat, prof, x0, x1, den=1.0, ends=True, endmat=None):
        """Extrude a (y,z) polygon (counter-clockwise seen from +X) from x0 to x1."""
        P = np.array(prof, float); n = len(P)
        if sum(P[i][0] * P[i - 1][1] - P[i - 1][0] * P[i][1] for i in range(n)) > 0: P = P[::-1]
        for i in range(n):
            a, b = P[i], P[(i + 1) % n]; k.quad(mat, (x1, *a), (x0, *a), (x0, *b), (x1, *b), den=den)
        if ends:
            tri = ear(P); mn = P.min(0); w, h = np.ptp(P, axis=0); s = k.scale(endmat or mat)
            for x, sg in ((x0, -1), (x1, 1)):
                V = np.c_[np.full(n, x), P]; k.emit(endmat or mat, V, np.tile([sg, 0, 0], (n, 1)), P / s, [t if sg > 0 else t[::-1] for t in tri], [(np.arange(n), w, h)], P - mn, den)

    def grid(k, mat, X, Y, Z, den=1.0, flip=False, chart=None):
        """Smooth height grid (arrays of shape [m,n])."""
        m, n = X.shape; P = np.stack([X, Y, Z], -1); du = np.gradient(P, axis=1); dv = np.gradient(P, axis=0); N = np.cross(du, dv); N /= np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-9)
        if flip: N = -N
        U = k.wuv(P.reshape(-1, 3), N.reshape(-1, 3)) if chart is None else None; gu, gv = np.meshgrid(np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[m // 2], axis=0), axis=1))], np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[:, n // 2], axis=0), axis=1))]); C = np.stack([gu, gv], -1).reshape(-1, 2)
        F = [f for j in range(m - 1) for i in range(n - 1) for f in ([j * n + i, j * n + i + 1, (j + 1) * n + i + 1], [j * n + i, (j + 1) * n + i + 1, (j + 1) * n + i])]
        if flip: F = [f[::-1] for f in F]
        k.emit(mat, P.reshape(-1, 3), N.reshape(-1, 3), (C if U is None else U) / k.scale(mat), F, [(np.arange(m * n), *C.max(0))], C, den)

    def mesh(k, mat, V, N, UV, F, den=1.0):
        """Existing mesh whose UVs do not overlap: reuse them as the lightmap chart."""
        V = np.asarray(V); w = float(np.linalg.norm(np.ptp(V, axis=0))) * 1.3; UV = np.asarray(UV); lo, hi = UV.min(0), UV.max(0); C = (UV - lo) / (hi - lo) * w
        k.emit(mat, V, N, UV, F, [(np.arange(len(V)), w, w)], C, den)

    def solid(k, cx, cy, cz, sx, sy, sz, yaw=0, see=False, kind='', thin=False):
        """Collision box. see=True lets sight (and gunfire) through, e.g. chain-link."""
        if k.proto: return
        c = k.R @ np.array([cx, cy, cz], float) + k.t; a = math.atan2(k.R[1, 0], k.R[0, 0]) + D(yaw); k.colliders.append(dict(c=c, h=np.array([sx, sy, sz]) / 2, a=a, see=see, kind=kind or k.zone))
    def floor(k, x0, y0, x1, y1, z0, z1=None, kind='concrete'):
        """Walkable plane; z1 makes it a ramp rising along +Y."""
        k.floors.append([x0 + k.t[0], y0 + k.t[1], x1 + k.t[0], y1 + k.t[1], z0 + k.t[2], (z0 if z1 is None else z1) + k.t[2], kind])

    def wall(k, p0, p1, z0, z1, th, ops=(), left=('plaster',), right=None, bands=None, ends=True, den=1.0, col=True, trim=None, lz=None, rz=None):
        """Wall from p0 to p1. ops: (distance along, width, sill, head). left/right: material lists bottom->top split at `bands`."""
        right = right or left; p0, p1 = np.array(p0, float), np.array(p1, float); L = np.linalg.norm(p1 - p0); yaw = math.degrees(math.atan2(p1[1] - p0[1], p1[0] - p0[0])); ops = sorted(ops)
        with k.at(p0[0], p0[1], 0, yaw):
            xs = [0.]; spans = []
            for (c, w, s, h) in ops: spans += [(xs[-1], c - w / 2, z0, z1), (c - w / 2, c + w / 2, z0, s), (c - w / 2, c + w / 2, h, z1)]; xs.append(c + w / 2)
            spans.append((xs[-1], L, z0, z1))
            for a, b, lo, hi in spans:
                if b - a < 1e-3 or hi - lo < 1e-3: continue
                for side, mats in ((1, left), (-1, right)):
                    cuts = [z0, *(bands or []), z1]
                    for m, c0, c1 in zip(mats, cuts, cuts[1:]) if len(mats) > 1 else [(mats[0], z0, z1)]:
                        q0, q1 = max(lo, c0), min(hi, c1)
                        if q1 - q0 < 1e-3 or m is None: continue
                        y = side * th / 2
                        z = (lz if side > 0 else rz) or (k.zone, k.atlas)
                        with k.ctx(zone=z[0], atlas=z[1]):
                            if side > 0: k.quad(m, (b, y, q0), (a, y, q0), (a, y, q1), (b, y, q1), den=den)
                            else: k.quad(m, (a, y, q0), (b, y, q0), (b, y, q1), (a, y, q1), den=den)
                if col: k.solid((a + b) / 2, 0, (lo + hi) / 2, b - a, th, hi - lo, kind='wall')
            jm = trim or left[-1]; t = th / 2
            for (c, w, s, h) in ops:
                a, b = c - w / 2, c + w / 2
                k.quad(jm, (a, -t, s), (a, t, s), (a, t, h), (a, -t, h), den=den); k.quad(jm, (b, t, s), (b, -t, s), (b, -t, h), (b, t, h), den=den); k.quad(jm, (a, t, h), (b, t, h), (b, -t, h), (a, -t, h), den=den)
                if s > z0 + .01: k.quad(jm, (a, -t, s), (b, -t, s), (b, t, s), (a, t, s), den=den)
            if ends:
                k.quad(left[-1], (0, t, z0), (0, -t, z0), (0, -t, z1), (0, t, z1), den=den); k.quad(left[-1], (L, -t, z0), (L, t, z0), (L, t, z1), (L, -t, z1), den=den)

def fix_poles(N, F):
    """Collapsed rings leave zero-length normals; borrow the average of the neighbouring vertices."""
    N = np.array(N, float); bad = np.linalg.norm(N, axis=1) < .5
    if bad.any():
        A = np.zeros_like(N); F = np.asarray(F, int); s = N[F].sum(1)
        for c in range(3): np.add.at(A, F[:, c], s)
        l = np.linalg.norm(A, axis=1, keepdims=True); N[bad] = np.where(l > 1e-6, A / np.maximum(l, 1e-6), [0, 0, 1])[bad]
        if (np.linalg.norm(N, axis=1) < .5).any(): N[np.linalg.norm(N, axis=1) < .5] = [0, 0, 1]
    return N
def ear(P):
    """Ear-clipping triangulation of a simple polygon; triangles come out counter-clockwise."""
    P = np.asarray(P, float); cr = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]); idx = list(range(len(P))); out = []
    if sum(P[i][0] * P[i - 1][1] - P[i - 1][0] * P[i][1] for i in range(len(P))) > 0: idx.reverse()
    while len(idx) > 3:
        best = None
        for j in range(len(idx)):
            a, b, c = idx[j - 1], idx[j], idx[(j + 1) % len(idx)]; s = cr(P[a], P[b], P[c])
            if s <= 1e-14: continue
            if any(cr(P[a], P[b], P[q]) >= -1e-14 and cr(P[b], P[c], P[q]) >= -1e-14 and cr(P[c], P[a], P[q]) >= -1e-14 for q in idx if q not in (a, b, c)): continue
            best = j; break
        if best is None: best = max(range(len(idx)), key=lambda j: cr(P[idx[j - 1]], P[idx[j]], P[idx[(j + 1) % len(idx)]]))
        a, b, c = idx[best - 1], idx[best], idx[(best + 1) % len(idx)]; out.append([a, b, c]); idx.pop(best)
    return out + [idx]

def pack(parts, size, density, h=None):
    """Shelf-pack every chart of `parts` into a size x h atlas; returns per-part uv1 and the density used."""
    H = h or size; items = [(pi, ci, w * p['den'], hh * p['den']) for pi, p in enumerate(parts) for ci, (vi, w, hh) in enumerate(p['charts'])]
    def attempt(den):
        dims = []
        for pi, ci, w, hh in items:
            a, b = max(2, math.ceil(w * den) + 1), max(2, math.ceil(hh * den) + 1); rot = b > a
            if rot: a, b = b, a
            dims.append((min(a, size - 4), b, rot))
        order = sorted(range(len(items)), key=lambda i: (-dims[i][1], -dims[i][0])); shelves = []; pos = [None] * len(items); top = 0
        for i in order:
            a, b, _ = dims[i]
            for s in reversed(shelves[-40:]):
                if s[2] + a + 2 <= size and b <= s[1]: break
            else:
                if top + b + 2 > H: return None
                s = [top, b, 0]; shelves.append(s); top += b + 2
            pos[i] = (s[2] + 1, s[0] + 1); s[2] += a + 2
        return dims, pos, top
    lo, hi = 1., density; best = attempt(density); d = density
    if best is None:
        for _ in range(9):
            m = (lo + hi) / 2; r = attempt(m)
            if r: lo, best, d = m, r, m
            else: hi = m
    dims, pos, top = best; out = [np.zeros((len(p['V']), 2)) for p in parts]
    for i, (pi, ci, w, hh) in enumerate(items):
        p = parts[pi]; vi = p['charts'][ci][0]; c = p['cuv'][vi] * p['den']; a, b, rot = dims[i]; q = c / np.maximum([w, hh], 1e-6)
        if rot: q = q[:, ::-1]
        out[pi][vi] = (np.array(pos[i]) + .5 + q * [a - 1, b - 1]) / [size, H]
    return out, d, top / H
