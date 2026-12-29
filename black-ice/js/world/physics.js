// Collision against yaw-rotated boxes, floors and the terrain; ray casts; grid navigation.
const CELL = 4, NAVR = .5;
export class Physics {
  constructor(meta, buf) {
    this.boxes = meta.colliders.map((c, i) => ({ x: c[0], y: c[1], z: c[2], hx: c[3], hy: c[4], hz: c[5], c: Math.cos(c[6]), s: Math.sin(c[6]), see: !!c[7], kind: c[8], on: true, id: i }));
    const T = this.T = meta.terrain; this.H = new Float32Array(buf, T.h, T.nx * T.ny); this.holes = T.holes.map(h => [h[0], -h[3], h[2], -h[1]]);   // to x0,z0,x1,z1 with z growing south
    this.floors = meta.floors.map(f => ({ x0: f[0], x1: f[2], zs: -f[1], zn: -f[3], a: f[4], b: f[5], kind: f[6] }));
    this.grid = new Map(); this.dyn = []; for (const b of this.boxes) this.insert(b); this.stamp = 0; this.fgrid = new Map(); for (const f of this.floors) for (let i = Math.floor(f.x0 / CELL); i <= Math.floor(f.x1 / CELL); i++) for (let j = Math.floor(f.zn / CELL); j <= Math.floor(f.zs / CELL); j++) this.push(this.fgrid, i, j, f);
  }
  push(g, i, j, v) { const k = i * 1000 + j; let a = g.get(k); if (!a) g.set(k, a = []); a.push(v); }
  insert(b) { const rx = Math.abs(b.c) * b.hx + Math.abs(b.s) * b.hz, rz = Math.abs(b.s) * b.hx + Math.abs(b.c) * b.hz; b.rx = rx; b.rz = rz; for (let i = Math.floor((b.x - rx) / CELL); i <= Math.floor((b.x + rx) / CELL); i++) for (let j = Math.floor((b.z - rz) / CELL); j <= Math.floor((b.z + rz) / CELL); j++) this.push(this.grid, i, j, b); }
  addBox(x, y, z, hx, hy, hz, yaw, kind, see = false) { const b = { x, y, z, hx, hy, hz, c: Math.cos(yaw), s: Math.sin(yaw), see, kind, on: true, dyn: true, id: 1e5 + this.dyn.length }; this.dyn.push(b); this.insert(b); return b; }
  terrain(x, z) {   // null inside a building footprint
    const T = this.T; for (const h of this.holes) if (x > h[0] && x < h[2] && z > h[1] && z < h[3]) return null;
    const u = Math.min(Math.max((x - T.x0) / T.res, 0), T.nx - 1.001), v = Math.min(Math.max((T.z0 - z) / T.res, 0), T.ny - 1.001), i = u | 0, j = v | 0, a = u - i, b = v - j, H = this.H, o = j * T.nx + i;
    return a > b ? H[o] + (H[o + 1] - H[o]) * a + (H[o + T.nx + 1] - H[o + 1]) * b : H[o] + (H[o + T.nx + 1] - H[o + T.nx]) * a + (H[o + T.nx] - H[o]) * b;
  }
  /** Highest walkable surface not above `top`. Returns height and sets this.surface. */
  ground(x, z, top = 1e3, steps = true) {
    let g = this.terrain(x, z), k = 'snow'; if (g === null || g > top) g = -1e3;
    for (const f of this.fgrid.get(Math.floor(x / CELL) * 1000 + Math.floor(z / CELL)) || []) if (x >= f.x0 && x <= f.x1 && z <= f.zs && z >= f.zn) { const h = f.a + (f.b - f.a) * (f.zs - z) / (f.zs - f.zn); if (h <= top && h > g) { g = h; k = f.kind; } }
    if (steps) for (const b of this.near(x, z)) if (b.on && !b.see) { const h = b.y + b.hy; if (h <= top && h > g && this.inside(b, x, z, 0)) { g = h; k = b.kind; } }
    this.surface = k; return g;
  }
  near(x, z) { return this.grid.get(Math.floor(x / CELL) * 1000 + Math.floor(z / CELL)) || []; }
  inside(b, x, z, r) { const dx = x - b.x, dz = z - b.z, u = dx * b.c - dz * b.s, v = dx * b.s + dz * b.c; return Math.abs(u) < b.hx + r && Math.abs(v) < b.hz + r; }
  /** Pushes a standing cylinder out of everything it touches. p = {x,y,z}, feet at p.y. */
  resolve(p, r, h, step = .45) {
    let hit = false; const lo = p.y + step, hi = p.y + h;
    for (let it = 0; it < 4; it++) {
      let moved = false; const st = ++this.stamp;
      for (let i = Math.floor((p.x - r) / CELL); i <= Math.floor((p.x + r) / CELL); i++) for (let j = Math.floor((p.z - r) / CELL); j <= Math.floor((p.z + r) / CELL); j++) for (const b of this.grid.get(i * 1000 + j) || []) {
        if (!b.on || b.st === st) continue; b.st = st; if (b.y + b.hy < lo || b.y - b.hy > hi) continue;
        const dx = p.x - b.x, dz = p.z - b.z; if (Math.abs(dx) > b.rx + r || Math.abs(dz) > b.rz + r) continue;
        const u = dx * b.c - dz * b.s, v = dx * b.s + dz * b.c, cu = Math.max(-b.hx, Math.min(b.hx, u)), cv = Math.max(-b.hz, Math.min(b.hz, v)); let nu = u - cu, nv = v - cv, d = Math.hypot(nu, nv);
        if (d >= r) continue; let push;
        if (d < 1e-5) { const pu = b.hx - Math.abs(u), pv = b.hz - Math.abs(v); if (pu < pv) { nu = Math.sign(u) || 1; nv = 0; push = pu + r; } else { nu = 0; nv = Math.sign(v) || 1; push = pv + r; } } else { nu /= d; nv /= d; push = r - d; }
        p.x += (nu * b.c + nv * b.s) * push; p.z += (-nu * b.s + nv * b.c) * push; moved = hit = true;
      }
      if (!moved) break;
    }
    return hit;
  }
  /** Ray cast. sight=true passes through chain-link, glass and thin furniture. */
  ray(ox, oy, oz, dx, dy, dz, max, sight = false) {
    let best = max, hb = null, nx = 0, ny = 0, nz = 0; const st = ++this.stamp;
    let i = Math.floor(ox / CELL), j = Math.floor(oz / CELL); const si = dx > 0 ? 1 : -1, sj = dz > 0 ? 1 : -1, tdx = Math.abs(CELL / (dx || 1e-9)), tdz = Math.abs(CELL / (dz || 1e-9)); let tx = ((dx > 0 ? i + 1 : i) * CELL - ox) / (dx || 1e-9), tz = ((dz > 0 ? j + 1 : j) * CELL - oz) / (dz || 1e-9), t = 0;
    for (let n = 0; n < 90 && t < best; n++) {
      for (const b of this.grid.get(i * 1000 + j) || []) {
        if (!b.on || b.st === st || (sight && b.see)) continue; b.st = st;
        const px = ox - b.x, pz = oz - b.z, u = px * b.c - pz * b.s, v = px * b.s + pz * b.c, w = oy - b.y, du = dx * b.c - dz * b.s, dv = dx * b.s + dz * b.c;
        let a = -1e9, z = 1e9, ax = 0, ok = true; for (const [p, d, h, q] of [[u, du, b.hx, 0], [w, dy, b.hy, 1], [v, dv, b.hz, 2]]) { if (Math.abs(d) < 1e-9) { if (Math.abs(p) > h) { ok = false; break; } continue; } let t0 = (-h - p) / d, t1 = (h - p) / d; if (t0 > t1) [t0, t1] = [t1, t0]; if (t0 > a) { a = t0; ax = q; } if (t1 < z) z = t1; if (a > z) { ok = false; break; } }
        if (!ok || a < 0 || a >= best) continue; best = a; hb = b; const sg = -Math.sign([du, dy, dv][ax]); nx = ax === 0 ? sg * b.c : ax === 2 ? sg * b.s : 0; ny = ax === 1 ? sg : 0; nz = ax === 0 ? -sg * b.s : ax === 2 ? sg * b.c : 0;
      }
      if (tx < tz) { t = tx; tx += tdx; i += si; } else { t = tz; tz += tdz; j += sj; }
    }
    // terrain and floors by marching
    if (dy < .3) { let py = oy, pt = 0; const stp = .7; for (let s = stp; s < best + stp; s += stp) { const q = Math.min(s, best), x = ox + dx * q, y = oy + dy * q, z = oz + dz * q, g = this.ground(x, z, y + .6 + Math.max(0, -dy) * stp, false); if (y < g) { let a = pt, b = q; for (let k = 0; k < 7; k++) { const m = (a + b) / 2, h = this.ground(ox + dx * m, oz + dz * m, oy + dy * m + 1, false); if (oy + dy * m < h) b = m; else a = m; } if (b < best) { best = b; hb = { kind: this.surface, ground: true }; nx = 0; ny = 1; nz = 0; } break; } pt = q; py = y; if (q === best) break; } }
    return { t: best, hit: hb, nx, ny, nz };
  }
  sees(a, b) { const dx = b.x - a.x, dy = b.y - a.y, dz = b.z - a.z, d = Math.hypot(dx, dy, dz); return d < .3 || !this.ray(a.x, a.y, a.z, dx / d, dy / d, dz / d, d - .15, true).hit; }

  // ---------------------------------------------------------------- navigation
  buildNav() {
    const mk = (x0, z0, x1, z1, y0) => { const w = Math.round((x1 - x0) / NAVR), h = Math.round((z1 - z0) / NAVR); return { x0, z0, w, h, y0, ok: new Uint8Array(w * h), y: new Float32Array(w * h), g: new Float32Array(w * h), from: new Int32Array(w * h), mark: new Uint32Array(w * h), run: 0 }; };
    this.nav = [mk(-45, -122, 45, 115, 50), mk(-7, -52, 9, -6, -.95)];
    for (const n of this.nav) for (let j = 0; j < n.h; j++) for (let i = 0; i < n.w; i++) {
      const x = n.x0 + (i + .5) * NAVR, z = n.z0 + (j + .5) * NAVR, o = j * n.w + i; const y = this.ground(x, z, n.y0, false); n.y[o] = y; if (y < -20) continue;
      if (n.y0 > 0 && x > -4 && x < -1.5 && z < -6.3 && z > -11 && y < .1) continue;   // open stairwell
      let ok = 1; for (let di = -1; di <= 1 && ok; di++) for (let dj = -1; dj <= 1 && ok; dj++) for (const b of this.near(x + di * .3, z + dj * .3)) if (!b.dyn && b.y + b.hy > y + .42 && b.y - b.hy < y + 1.7 && this.inside(b, x, z, .235)) { ok = 0; break; }
      n.ok[o] = ok;
    }
    for (const n of this.nav) for (let j = 1; j < n.h - 1; j++) for (let i = 1; i < n.w - 1; i++) { const o = j * n.w + i; if (n.ok[o] && (Math.abs(n.y[o] - n.y[o + 1]) > .55 && n.ok[o + 1] || Math.abs(n.y[o] - n.y[o + n.w]) > .55 && n.ok[o + n.w])) n.ok[o] = 2; }
  }
  layer(y) { return y < -1 && y > -4 ? this.nav[1] : this.nav[0]; }
  cell(n, x, z) { const i = Math.floor((x - n.x0) / NAVR), j = Math.floor((z - n.z0) / NAVR); return i < 0 || j < 0 || i >= n.w || j >= n.h ? -1 : j * n.w + i; }
  free(n, x, z) { const c = this.cell(n, x, z); return c >= 0 && n.ok[c] === 1 && !this.lockedAt(x, z); }
  lockedAt(x, z) { for (const b of this.dyn) if (b.on && b.locked && this.inside(b, x, z, .3)) return true; return false; }
  nearest(n, x, z) { if (this.free(n, x, z)) return this.cell(n, x, z); for (let r = 1; r < 9; r++) for (let k = 0; k < r * 8; k++) { const a = k / (r * 8) * 6.283, c = this.cell(n, x + Math.cos(a) * r * .4, z + Math.sin(a) * r * .4); if (c >= 0 && n.ok[c] === 1) return c; } return -1; }
  path(a, b, limit = 16000) {
    const n = this.layer(a.y), s = this.nearest(n, a.x, a.z), e = this.nearest(n, b.x, b.z); if (s < 0 || e < 0) return null; if (s === e) return [{ x: b.x, z: b.z }];
    const run = ++n.run, W = n.w, ex = e % W, ey = (e / W) | 0, heap = [], F = []; const H = c => { const dx = Math.abs(c % W - ex), dy = Math.abs(((c / W) | 0) - ey); return (dx + dy) + (.414 - 1) * Math.min(dx, dy); };
    const push = (c, f) => { let i = heap.length; heap.push(c); F.push(f); while (i) { const p = (i - 1) >> 1; if (F[p] <= F[i]) break;[F[p], F[i]] = [F[i], F[p]];[heap[p], heap[i]] = [heap[i], heap[p]]; i = p; } };
    const pop = () => { const r = heap[0], c = heap.pop(), f = F.pop(); if (heap.length) { heap[0] = c; F[0] = f; let i = 0; for (; ;) { let l = i * 2 + 1; if (l >= heap.length) break; if (l + 1 < heap.length && F[l + 1] < F[l]) l++; if (F[i] <= F[l]) break;[F[l], F[i]] = [F[i], F[l]];[heap[l], heap[i]] = [heap[i], heap[l]]; i = l; } } return r; };
    n.g[s] = 0; n.mark[s] = run; n.from[s] = -1; push(s, H(s)); let cnt = 0, found = false; const locks = this.dyn.filter(q => q.on && q.locked);
    while (heap.length && cnt++ < limit) {
      const c = pop(); if (c === e) { found = true; break; } const cx = c % W, cy = (c / W) | 0, g = n.g[c];
      for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) {
        if (!dx && !dy) continue; const x = cx + dx, y = cy + dy; if (x < 0 || y < 0 || x >= W || y >= n.h) continue; const o = y * W + x; if (n.ok[o] !== 1 || Math.abs(n.y[o] - n.y[c]) > .55) continue;
        if (dx && dy && (n.ok[cy * W + x] !== 1 || n.ok[y * W + cx] !== 1)) continue; if (locks.length) { const wx = n.x0 + (x + .5) * NAVR, wz = n.z0 + (y + .5) * NAVR; if (locks.some(q => this.inside(q, wx, wz, .3))) continue; }
        const ng = g + (dx && dy ? 1.414 : 1); if (n.mark[o] === run && n.g[o] <= ng) continue; n.mark[o] = run; n.g[o] = ng; n.from[o] = c; push(o, ng + H(o));
      }
    }
    if (!found) return null; const cells = []; for (let c = e; c >= 0; c = n.from[c]) cells.push({ x: n.x0 + (c % W + .5) * NAVR, z: n.z0 + (((c / W) | 0) + .5) * NAVR }); cells.reverse();
    const out = []; let i = 0; while (i < cells.length - 1) { let j = Math.min(cells.length - 1, i + 24); while (j > i + 1 && !this.straight(n, cells[i], cells[j])) j--; out.push(cells[j]); i = j; } return out;
  }
  straight(n, a, b) { const d = Math.hypot(b.x - a.x, b.z - a.z), k = Math.ceil(d / .22); let y = null; for (let i = 0; i <= k; i++) { const c = this.cell(n, a.x + (b.x - a.x) * i / k, a.z + (b.z - a.z) * i / k); if (c < 0 || n.ok[c] !== 1 || (y !== null && Math.abs(n.y[c] - y) > .5)) return false; y = n.y[c]; } return true; }
}
