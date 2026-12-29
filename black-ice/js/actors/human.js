// Procedural full-body animation on the shared skeleton. Rest pose has every bone rotation at identity, so a pose is
// just "which way does each limb point": feet are planted by a distance-driven gait, arms are solved to whatever is held.
import * as THREE from 'three';
import { geometry } from '../engine/assets.js';
import { actorMaterial } from '../engine/materials.js';
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), Q = () => new THREE.Quaternion(), rad = Math.PI / 180;
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), ss = (a, b, x) => { x = clamp((x - a) / (b - a)); return x * x * (3 - 2 * x); }, lerp = (a, b, t) => a + (b - a) * t;
const LOOK = {   // material table per garment; c is a linear tint over the scanned cloth
  parka: { t: 'cloth', c: [.105, .118, .078], quilt: 6, snow: .8 }, greatcoat: { t: 'weave', c: [.24, .27, .30], snow: .7, nscale: .7 }, anorak: { t: 'cloth', c: [.46, .135, .04], snow: .3 }, trouser: { t: 'cloth', c: [.085, .09, .068], snow: .2 }, cord: { t: 'weave', c: [.36, .29, .23] },
  fur: { t: 'weave', c: [.30, .235, .18], fur: true, snow: .7, rough: 1.2 }, hat: { t: 'cloth', c: [.10, .11, .078], snow: .8 }, boot: { t: 'weave', c: [.20, .17, .15] }, bootleather: { t: 'rubber', c: [1.0, .75, .55], rough: .6 }, rubber: { t: 'rubber', c: [.9, .9, .9] }, glove: { t: 'cloth', c: [.07, .07, .06] }, gloveblack: { t: 'rubber', c: [.9, .85, .8], rough: .7 }, gloveknit: { t: 'weave', c: [.35, .33, .36] }, gloveplayer: { t: 'rubber', c: [2.6, 1.75, 1.05], rough: .8 }, parkaplayer: { t: 'cloth', c: [.058, .070, .088], quilt: 0, nscale: 1.2 },
  knit: { t: 'weave', c: [.16, .17, .165] }, strap: { t: 'rubber', c: [2.4, 1.3, .75], rough: .7 }, brass: { t: 'brush', c: [.7, .52, .24] }, badge: { t: 'brush', c: [.8, .82, .85] }, wire: { t: 'brush', c: [.9, .85, .7] }, canvas_g: { t: 'weave', c: [.36, .38, .22] }, metal_g: { t: 'enamel', c: [.17, .19, .13] },
  skin_a: { map: 'models/skin_a.webp', skin: true, rough: .58, c: [.95, .93, .93] }, skin_t: { map: 'models/skin_t.webp', skin: true, rough: .56, c: [.95, .9, .9] }, skin_q: { map: 'models/skin_q.webp', skin: true, rough: .56, c: [.98, .95, .95] }, eye: { map: 'models/eye.webp', rough: .12, c: [.9, .9, .9] }, hair_q: { map: 'models/hair_q.webp', hair: true, rough: .62 }, brow_t: { map: 'models/brow_t.webp', hair: true, rough: .9 }, brow_q: { map: 'models/brow_q.webp', hair: true, rough: .9 },
};
const cache = {};
function parts(data, name) { return cache[name] ??= data.meta.chars[name].parts.map(p => ({ mat: p.mat, geo: geometry(data.buf, p) })); }
const basis = (f, n) => { const z = f.clone().normalize(), x = n.clone().addScaledVector(z, -n.dot(z)).normalize(), y = z.clone().cross(x); return new THREE.Matrix4().makeBasis(x, y, z); };
const qb = (f0, n0, f, n) => Q().setFromRotationMatrix(basis(f, n).multiply(basis(f0, n0).transpose()));
const E = (x, y, z, o = 'YXZ') => Q().setFromEuler(new THREE.Euler(x, y, z, o));

export class Rig {
  constructor(data, name, level, { zone = 'ext', swap = {}, only, probe } = {}) {
    const meta = data.meta, C = meta.chars[name]; this.names = meta.bones.map(b => b[0]); this.par = meta.bones.map(b => b[1]); this.J = {}; this.names.forEach((n, i) => (this.J[n] = V(...C.joints[i]))); this.eye = V(...C.eye);
    this.root = new THREE.Group(); this.body = new THREE.Group(); this.root.add(this.body); this.bones = this.names.map(n => { const b = new THREE.Bone(); b.name = n; return b; }); this.B = {}; this.R = {}; this.P = {}; this.names.forEach((n, i) => { const p = this.par[i]; this.B[n] = this.bones[i]; this.R[n] = Q(); this.P[n] = V(); this.bones[i].position.copy(this.J[n]); if (p >= 0) { this.bones[i].position.sub(this.J[this.names[p]]); this.bones[p].add(this.bones[i]); } else this.body.add(this.bones[i]); });
    this.root.updateMatrixWorld(true); this.skel = new THREE.Skeleton(this.bones); this.probe = probe || level.newProbe(); this.level = level; this.mats = []; this.meshes = []; this.setZone(zone);
    for (const p of parts(data, name)) {
      const key = swap[p.mat] ?? p.mat; if (key === null) continue; let geo = p.geo; if (only) { geo = filter(p.geo, new Set(only.map(n => this.names.indexOf(n)))); if (!geo) continue; }
      const m = actorMaterial({ ...(LOOK[key] || { t: 'cloth' }), probe: this.probe, env: this.env, eye: p.mat === 'eye' }), me = new THREE.SkinnedMesh(geo, m); me.bind(this.skel, new THREE.Matrix4()); me.castShadow = me.receiveShadow = true; me.frustumCulled = false; this.mats.push(m); this.meshes.push(me); this.body.add(me);
    }
    const H = this.H = {}; for (const s of 'LR') { const w = this.J['ha' + s], f0 = this.J['f31' + s].clone().sub(w).normalize(), i = this.J['f21' + s], p = this.J['f51' + s]; let n0 = i.clone().sub(p).cross(f0).normalize(); const d1 = this.J['f32' + s].clone().sub(this.J['f31' + s]).normalize(), d2 = this.J['f33' + s].clone().sub(this.J['f32' + s]).normalize(); if (d2.sub(d1).dot(n0) < 0) n0.negate(); H[s] = { f0, n0, ax: f0.clone().cross(n0).normalize(), th: this.J['f12' + s].clone().sub(this.J['f11' + s]).normalize() }; }
    this.len = {}; for (const s of 'LR') this.len[s] = { ua: this.J['la' + s].distanceTo(this.J['ua' + s]), la: this.J['ha' + s].distanceTo(this.J['la' + s]), th: this.J['sh' + s].distanceTo(this.J['th' + s]), sh: this.J['ft' + s].distanceTo(this.J['sh' + s]) };
  }
  setZone(z) { if (z === this.zone && this.ver === this.level.ver) return; this.zone = z; this.ver = this.level.ver; this.env = this.level.zoneEnv(z); const e = z === 'ext' ? 0 : 1; for (const m of this.mats) { m.envMap = this.env.tex; m.userData.u.uZL = this.env.lum; m.userData.u.uIn.value = e; } this.relink = true; }
  /** Bone rotation in character space. */
  set(n, q) { const i = this.names.indexOf(n), p = this.par[i], pn = this.names[p]; this.R[n].copy(q); this.B[n].quaternion.copy(p >= 0 ? this.R[pn].clone().invert().multiply(q) : q); if (p >= 0) this.P[n].copy(this.J[n]).sub(this.J[pn]).applyQuaternion(this.R[pn]).add(this.P[pn]); else this.P[n].copy(this.B[n].position); }
  follow(n) { const p = this.names[this.par[this.names.indexOf(n)]]; this.set(n, this.R[p]); }
  limb(a, b, c, target, pole, rest) {   // two-bone IK: joints a, b ending at c
    const A = this.P[a], l1 = this.J[a].distanceTo(this.J[b]), l2 = this.J[b].distanceTo(this.J[c]), d = target.clone().sub(A); let L = d.length(); const mx = (l1 + l2) * .998, mn = Math.abs(l1 - l2) * 1.05 + .02; if (L > mx) { d.multiplyScalar(mx / L); L = mx; } if (L < mn) { d.multiplyScalar(mn / Math.max(L, 1e-4)); L = mn; }
    const dir = d.clone().divideScalar(L), p = pole.clone().addScaledVector(dir, -pole.dot(dir)).normalize(), k = (l1 * l1 - l2 * l2 + L * L) / (2 * L), h = Math.sqrt(Math.max(l1 * l1 - k * k, 0)), knee = dir.clone().multiplyScalar(k).addScaledVector(p, h), end = d;
    const r1 = this.J[b].clone().sub(this.J[a]).normalize(), r2 = this.J[c].clone().sub(this.J[b]).normalize(); this.set(a, qb(r1, rest, knee, p)); this.P[b].copy(A).add(knee); this.set(b, qb(r2, rest, end.clone().sub(knee), p)); this.P[c].copy(A).add(end);
  }
  arm(s, wrist, f, n, pole, curl) {
    this.limb('ua' + s, 'la' + s, 'ha' + s, wrist, pole, V(0, 0, -1)); const h = this.H[s], q = qb(h.f0, h.n0, f, n); const fq = this.R['la' + s].clone(), sw = Q().setFromUnitVectors(h.f0.clone().applyQuaternion(fq), h.f0.clone().applyQuaternion(q)), tw = sw.invert().multiply(q); this.set('la' + s, fq.clone().slerp(tw, .45).multiply(this.fix(s, fq, fq.clone().slerp(tw, .45)))); this.set('ha' + s, q); this.fingers(s, curl);
  }
  fix(s, a, b) { const r = this.J['ha' + s].clone().sub(this.J['la' + s]).normalize(), x = r.clone().applyQuaternion(a), y = r.clone().applyQuaternion(b), w = Q().setFromUnitVectors(y, x); return b.clone().invert().multiply(w).multiply(b); }   // twist only: keep the forearm pointing where IK put it
  fingers(s, c) { if (this.lite) return; const h = this.H[s]; for (let f = 1; f <= 5; f++) for (let j = 1; j <= 3; j++) { const a = c[f - 1][j - 1] * rad, b = this.B[`f${f}${j}${s}`]; if (f > 1) b.quaternion.setFromAxisAngle(h.ax, a); else b.quaternion.setFromAxisAngle(j === 1 ? h.f0 : h.th.clone().cross(h.n0).normalize(), (j === 1 ? (s === 'R' ? 1 : -1) : 1) * a); } }
  leg(s, ank, footQ, pole, toe = 0) { this.limb('th' + s, 'sh' + s, 'ft' + s, ank, pole, V(0, 0, 1)); this.set('ft' + s, footQ); this.B['to' + s].quaternion.setFromAxisAngle(V(1, 0, 0), toe); }
  dispose() { this.skel.dispose(); this.mats.forEach(m => m.dispose()); this.root.removeFromParent(); }
}
function filter(g, keep) {   // arms only, for the first-person view
  const si = g.attributes.skinIndex, sw = g.attributes.skinWeight, ok = i => { let b = 0, w = -1; for (let k = 0; k < 4; k++) { const v = sw.getComponent(i, k); if (v > w) { w = v; b = si.getComponent(i, k); } } return keep.has(b); }, ix = g.index.array, out = []; for (let i = 0; i < ix.length; i += 3) if (ok(ix[i]) && ok(ix[i + 1]) && ok(ix[i + 2])) out.push(ix[i], ix[i + 1], ix[i + 2]); if (!out.length) return null; const n = new THREE.BufferGeometry(); for (const k in g.attributes) n.setAttribute(k, g.attributes[k]); n.setIndex(out); return n;
}

const all = (a, b, c, t = [14, 18, 14]) => [t, [a, b, c], [a, b, c], [a, b, c], [a, b, c]];
export const CURL = { relax: [[10, 12, 10], [18, 24, 12], [22, 28, 14], [26, 30, 16], [30, 34, 18]], grip: [[4, 20, 26], [30, 42, 22], [66, 84, 42], [70, 86, 44], [74, 88, 44]], support: [[2, 14, 16], [48, 62, 30], [52, 66, 32], [56, 68, 34], [60, 70, 34]], fore: [[-25, 10, 8], [44, 48, 26], [48, 52, 28], [50, 54, 28], [52, 56, 30]], open: all(5, 6, 4, [0, 4, 4]), fist: all(76, 88, 46, [26, 30, 30]), hold: [[18, 34, 38], [50, 60, 34], [54, 64, 36], [58, 66, 36], [62, 68, 38]] };
/** Hand sockets in weapon space (barrel -Z, up +Y). w: wrist, f: finger direction, n: palm normal, p: elbow pole. */
export const HOLD = {
  carbine: { R: { w: V(.022, -.040, .082), f: V(-.12, -.34, -.93), n: V(-.97, .05, .12), p: V(.62, -.78, .12), c: CURL.grip }, L: { w: V(-.052, -.052, -.232), f: V(.58, .16, -.80), n: V(.38, .92, .05), p: V(-.42, -.88, .1), c: CURL.fore } },
  pistol: { R: { w: V(.018, -.030, .078), f: V(-.10, -.30, -.95), n: V(-.985, .02, .10), p: V(.55, -.80, .2), c: [[25, 10, 10], [60, 80, 40], ...CURL.grip.slice(2)] }, L: { w: V(-.066, -.078, .040), f: V(.60, .02, -.80), n: V(.80, .10, .58), p: V(-.50, -.82, .2), c: [[70, 10, 10], ...CURL.support.slice(1)] } },
};

/** A walking, aiming, falling person. */
export class Human extends Rig {
  constructor(data, name, level, o = {}) { super(data, name, level, o); this.t = Math.random() * 9; this.ph = Math.random() * 6; this.p = { speed: 0, mx: 0, mz: 1, crouch: 0, aim: 0, pitch: 0, lean: 0, hands: 'free', look: 0, lookP: 0, fall: 0, side: 1, alert: 0 }; this.c = { ...this.p }; this.fy = { L: 0, R: 0 }; this.gun = null; this.recoil = 0; this.flinch = 0; this.w = { free: 1 }; }
  hold(obj, kind) { this.gun = obj; this.gk = kind; this.gunRoot = new THREE.Group(); this.gunRoot.add(obj); this.body.add(this.gunRoot); }
  update(dt, ground) {
    const p = this.p, c = this.c, e = (k, r) => (c[k] += (p[k] - c[k]) * (1 - Math.exp(-r * dt))); e('speed', 7); e('mx', 8); e('mz', 8); e('crouch', 7); e('aim', 8); e('pitch', 10); e('look', 6); e('lookP', 6); e('lean', 5); e('alert', 4); this.t += dt; c.fall = p.fall; for (const k of ['free', 'warm', 'hands', 'carry', 'ready', 'point', 'console', 'radio']) { const t = p.hands === k ? 1 : 0; this.w[k] = (this.w[k] || 0) + (t - (this.w[k] || 0)) * (1 - Math.exp(-6 * dt)); }
    this.recoil *= Math.exp(-16 * dt); this.flinch *= Math.exp(-6 * dt); const J = this.J, sp = c.speed, run = ss(2, 4.2, sp), a = ss(0, .55, sp), stride = lerp(lerp(.95, 1.45, clamp(sp / 1.7)), 2.5, run), duty = lerp(.62, .44, run); this.ph += dt * sp / stride * 6.2832; const ph = this.ph, S2 = Math.sin(ph * 2 + .6), S1 = Math.sin(ph), br = Math.sin(this.t * (1.5 + run)) * .5, F = c.fall, idle = (1 - a) * (1 - F), sway = Math.sin(this.t * .55) * .02 * idle;
    // pelvis
    const cr = c.crouch, base = J.hips.y; let py = base - .022 - cr * .30 - run * .035 + (S2 * .016 * (1 + run)) * a - Math.abs(this.flinch) * .06; const gx = this.root.position.x, gz = this.root.position.z, cy = Math.cos(this.root.rotation.y), sy = Math.sin(this.root.rotation.y);
    const foot = s => { const sd = s === 'L' ? 1 : -1, u = ((ph / 6.2832 + (s === 'L' ? 0 : .5)) % 1 + 1) % 1, st = stride * duty; let z, y = 0, pt = 0; if (u < duty) { const k = u / duty; z = lerp(st / 2, -st / 2, k); pt = k < .14 ? lerp(-.28, 0, k / .14) : k > .66 ? ss(.66, 1, k) * .72 : 0; } else { const k = (u - duty) / (1 - duty), m = k * k * (3 - 2 * k); z = lerp(-st / 2, st / 2, m); y = Math.sin(k * Math.PI) * lerp(.075, .20, run); pt = lerp(.72, -.28, ss(0, .8, k)); }
      z *= a; y *= a; pt *= a; const wd = lerp(.105, .07, a) + cr * .05, x = sd * (wd + (s === 'L' ? .0 : 0)) + c.mx * z, zz = c.mz * z + (s === 'L' ? .05 : -.07) * (1 - a) * (1 + cr * 2.2); return { x, z: zz, y, pt, sd }; };
    const L = foot('L'), R = foot('R'); let low = 0; for (const [s, f] of [['L', L], ['R', R]]) { let g = 0; if (ground && F < .05) { const wx = gx + f.x * cy + f.z * sy, wz = gz - f.x * sy + f.z * cy; g = clamp(ground(wx, wz) - this.root.position.y, -.35, .35); } this.fy[s] += (g - this.fy[s]) * (1 - Math.exp(-14 * dt)); low = Math.min(low, this.fy[s]); } py += low;
    const lean = c.lean + run * .20 + cr * .34 + c.aim * .07 * (1 - cr) + .02, yawP = S1 * .10 * a * c.mz, bx = c.mx, H = V((S1 * -.018) * a + sway, py, cr * -.05); this.B.hips.position.copy(H); this.P.hips.copy(H);
    const hq = E(lean * .35 + this.flinch * .1, yawP + (c.aim + this.w.ready * .6) * -.22, S1 * -.035 * a - bx * .06); this.set('hips', hq); const tw = (c.aim + this.w.ready * .6); this.set('spine', E(lean * .7 + br * .008, -yawP * .4 + tw * -.30, S1 * .02 * a + this.flinch * .10)); this.set('chest', E(lean * .92 + br * .014 - c.pitch * .35 * c.aim, -yawP * 1.1 + tw * -.42, this.flinch * .16));
    this.set('neck', E(lean * .45 - c.pitch * .3 + c.lookP * .4, c.look * .45 - tw * .1, 0)); this.set('head', E(.02 - c.pitch * .55 * c.aim + c.lookP + .10 * c.aim, c.look + Math.sin(this.t * .31) * .08 * idle * (1 - c.aim), c.aim * .10));
    for (const s of 'LR') { const sd = s === 'L' ? 1 : -1, up = this.w.warm * .1 + this.w.hands * .35; this.set('cla' + s, this.R.chest.clone().multiply(E(0, 0, sd * (.02 + up + br * .012)))); this.P['ua' + s].copy(J['ua' + s]).sub(J['cla' + s]).applyQuaternion(this.R['cla' + s]).add(this.P['cla' + s]); }
    // hands: blend wrist targets of every active stance
    const ch = this.P.chest, T = {}, add = (s, w, pos, f, n, pole, cu) => { if (w < .01) return; const q = T[s] ??= { w: 0, p: V(), f: V(), n: V(), o: V(), c: null, cw: 0 }; q.w += w; q.p.addScaledVector(pos, w); q.f.addScaledVector(f, w); q.n.addScaledVector(n, w); q.o.addScaledVector(pole, w); if (w > q.cw) { q.cw = w; q.c = cu; } };
    const C2 = (x, y, z) => V(x, y, z).applyQuaternion(this.R.chest).add(ch), W = this.w, gw = this.gun ? clamp(W.carry + W.ready + c.aim) : 0, fw = clamp(1 - gw - W.warm - W.hands - W.point - W.console - W.radio);
    for (const s of 'LR') { const sd = s === 'L' ? 1 : -1, sw = (s === 'L' ? -1 : 1) * Math.sin(ph) * a * lerp(.17, .34, run), sh = this.P['ua' + s], reach = (this.len[s].ua + this.len[s].la) * lerp(.965, .80, run);
      const dn = V(sd * .17, -1, sw * 1.6 + .10 + run * .25).normalize(); add(s, fw, sh.clone().addScaledVector(dn, reach).add(V(0, run * .1, 0)), V(sd * .06, -1, .22 + sw).normalize(), V(-sd, -.05, .2), V(sd * .35, 0, -1), CURL.relax);
      add(s, W.warm, C2(sd * .12, -.10 + Math.sin(this.t * 1.7 + sd) * .008, .40), V(-sd * .25, .45, .85), V(0, -.45, .9), V(sd * .6, -.8, -.1), CURL.open);
      add(s, W.hands, C2(sd * .30, .22, .24), V(sd * .08, 1, .08), V(0, 0, 1), V(sd * .8, -.6, 0), CURL.open);
      add(s, W.console, C2(sd * .16, -.16 + Math.sin(this.t * 5 + sd * 2) * .008, .42), V(-sd * .1, -.12, 1), V(0, -1, -.1), V(sd * .6, -.8, -.1), CURL.relax);
      if (s === 'R') { add(s, W.point, C2(-.20, .10, .52), V(.05, .05, 1), V(.8, -.5, 0), V(-.5, -.8, 0), CURL.relax); add(s, W.radio, C2(-.10, .215, .19), V(.55, .75, .25), V(.45, .1, -.85), V(-.6, -.8, 0), CURL.hold); } else { add(s, W.point + W.radio, sh.clone().addScaledVector(V(.17, -1, .1).normalize(), reach), V(.06, -1, .2), V(-1, 0, .2), V(.3, 0, -1), CURL.relax); } }
    if (this.gun) {
      const g = this.gunRoot, wa = c.aim, wr = W.ready * (1 - wa), wc = Math.max(0, 1 - wa - wr), lag = Math.sin(ph * 2) * .008 * a; const pos = V(), dir = V(), up = V();
      const eyeH = this.P.head.clone().add(V(-.035, .095, .09).applyQuaternion(this.R.head)), aimD = V(0, Math.sin(c.pitch), Math.cos(c.pitch)); pos.addScaledVector(eyeH.addScaledVector(aimD, .20).add(V(-.015, -.075, 0)), wa).addScaledVector(C2(-.12, -.10 + lag, .23), wr).addScaledVector(C2(-.135, -.155 + lag, .20), wc);
      dir.addScaledVector(aimD, wa).addScaledVector(V(.42, -.52, .74).applyQuaternion(this.R.chest), wr).addScaledVector(V(.86, -.40, .30).applyQuaternion(this.R.chest), wc).normalize(); up.set(0, 1, 0).addScaledVector(V(0, .3, 1), wc * .5); pos.addScaledVector(dir, -this.recoil * .045); dir.y += this.recoil * .05; dir.normalize();
      const x = dir.clone().cross(up).normalize(), y = x.clone().cross(dir), q = Q().setFromRotationMatrix(new THREE.Matrix4().makeBasis(x, y, dir.clone().negate())); if (F > .02) { const k = ss(0, .6, F); pos.lerp(V(-.35, .35, .35), k); q.slerp(E(.2, .8, 1.4), k); } g.position.copy(pos); g.quaternion.copy(q); g.visible = true;
      const h = HOLD[this.gk]; for (const s of 'LR') { const k = h[s], w = gw * (1 - ss(0, .35, F)); add(s, w, k.w.clone().applyQuaternion(q).add(pos), k.f.clone().applyQuaternion(q), k.n.clone().applyQuaternion(q), V(-k.p.x, k.p.y, -k.p.z), k.c); }
    }
    for (const s of 'LR') { const q = T[s]; if (!q) continue; q.p.divideScalar(q.w); if (F > 0) { const k = ss(.05, .75, F), sd = s === 'L' ? 1 : -1; q.p.lerp(this.P['ua' + s].clone().add(V(sd * .30, s === 'L' ? .16 : -.34, .10 - .16)), k); q.f.lerp(V(sd * .7, s === 'L' ? .5 : -.7, .05).multiplyScalar(q.w), k); q.n.lerp(V(0, 0, p.side > 0 ? -1 : 1).multiplyScalar(q.w), k); q.o.lerp(V(sd, -.3, 0).multiplyScalar(q.w), k); if (k > .5) q.c = CURL.relax; } this.arm(s, q.p, q.f, q.n, q.o, q.c); }
    // legs
    for (const [s, f] of [['L', L], ['R', R]]) { const pt = f.pt, up = Math.max(0, pt), an = J['ft' + s].y; let ank = V(f.x, an + f.y + this.fy[s] + Math.sin(up) * .135, f.z + (1 - Math.cos(up)) * .13 + Math.sin(-Math.min(0, pt)) * .02), fq = E(pt, f.sd * (.13 + cr * .15), 0), pole = V(f.sd * (.16 + cr * .25), 0, 1), toe = -up * .75; if (F > 0) { const k = ss(0, .5, F); ank = ank.lerp(V(f.sd * .16 + (s === 'L' ? .06 : 0), an + (s === 'L' ? .16 : .02), (p.side > 0 ? .10 : -.12) * (s === 'L' ? 1 : .2)), k); fq = fq.slerp(E(.75, f.sd * .4, 0), k); toe = lerp(toe, -.1, k); } this.leg(s, ank, fq, pole, toe); }
    // collapse: knees give, then the whole body tips over the feet
    if (F > 0) { const k1 = ss(0, .55, F), k2 = Math.pow(ss(.18, 1, F), 1.35), drop = Math.sin(clamp(k1) * Math.PI * .5) * .34 * (1 - k2 * .75); this.body.rotation.set(-p.side * k2 * 1.50, 0, k2 * .12 * (this.t0 ??= Math.random() - .5)); this.body.position.set(0, -drop * (1 - k2) + k2 * .13, p.side * k2 * .35); this.B.hips.position.y -= 0; } else { this.body.rotation.set(0, 0, 0); this.body.position.set(0, 0, 0); }
  }
  headPos(out = V()) { return this.B.head.getWorldPosition(out).add(V(0, .08, 0)); }
}
