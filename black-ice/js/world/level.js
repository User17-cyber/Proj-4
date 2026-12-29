import * as THREE from 'three';
import { geometry, tex } from '../engine/assets.js';
import { U, levelMaterial, emitMaterial, terrainMaterial, actorMaterial, treeMaterial, glassMaterial } from '../engine/materials.js';
import { Physics } from './physics.js';

const UNDER = new Set(['tun', 'pump', 'shed2', 'vault']), INDOOR = new Set(['vest', 'corr', 'bunk', 'locker', 'mess', 'store', 'ops', 'office', 'comms', 'vault']);
export class Level {
  constructor(scene, data, lights) {
    this.scene = scene; this.meta = data.meta; this.buf = data.buf; this.lm = lights; this.phys = new Physics(data.meta, data.buf); this.groups = []; this.doors = []; this.root = new THREE.Group(); scene.add(this.root); this.power = 0;
    this.env = {}; this.probes = data.meta.probes; const P = lights.probes; this.pa = P.base; this.pb = P.mains; this.pgrid = {}; this.probes.forEach((p, i) => (this.pgrid[p[3]] ??= []).push(i));
    const px = new Uint8Array(4 * 6).fill(18), cube = new THREE.WebGLCubeRenderTarget(16); this.stub = cube; void px;
  }
  zoneEnv(z) { const n = z.startsWith('ext') || z === 'hutg' ? 'ext' : z; return this.env[n] ??= { tex: this.defaultEnv, lum: { value: this.zoneLum(n) }, mats: [], zone: n }; }
  zoneLum(n) { const ids = this.pgrid[n] || this.pgrid.ext; let s = 0; for (const i of ids) for (let k = 0; k < 18; k++) s += this.pa[i * 18 + k] + this.pb[i * 18 + k] * this.power; return Math.max(s / ids.length / 18, .002); }
  build(renderer) {
    this.pmrem = new THREE.PMREMGenerator(renderer); const g = new THREE.Scene(); g.background = new THREE.Color(.03, .035, .045); this.defaultEnv = this.pmrem.fromScene(g, 0, .1, 10).texture;
    const M = this.meta, mats = M.mats, cache = {};
    const mat = (name, zone, atlas) => { const k = name + '|' + zone + '|' + atlas; if (cache[k]) return cache[k]; const env = this.zoneEnv(zone), ext = env.zone === 'ext', m = levelMaterial(name, mats[name], this.lm[atlas], ext, env); if (m.isMeshStandardMaterial) env.mats.push(m); return cache[k] = m; };
    for (const g of M.groups) {
      const me = new THREE.Mesh(geometry(this.buf, g), mat(g.mat, g.zone, g.atlas)); me.matrixAutoUpdate = false; me.castShadow = mats[g.mat].flag !== 'emit' && !['prints', 'paper', 'chain', 'prints_metal', 'prints_paint'].includes(g.mat); me.receiveShadow = true; me.userData = { zone: g.zone, atlas: g.atlas }; this.root.add(me); this.groups.push(me);
    }
    this.terrain(); this.trees(); this.glass(); this.buildDoors(); this.phys.buildNav();
  }
  terrain() {
    const T = this.meta.terrain, H = this.phys.H, env = this.zoneEnv('ext'), m = this.tmat = terrainMaterial(this.lm.terrain, env, new THREE.Vector4(T.x0, T.z0, T.x1 - T.x0, T.z0 - T.z1)); env.mats.push(m); const B = 32;
    const nrm = (i, j) => { const h = (a, b) => H[Math.min(Math.max(b, 0), T.ny - 1) * T.nx + Math.min(Math.max(a, 0), T.nx - 1)], x = h(i - 1, j) - h(i + 1, j), z = h(i, j + 1) - h(i, j - 1), l = Math.hypot(x, 2 * T.res, z); return [x / l, 2 * T.res / l, z / l]; };
    for (let bj = 0; bj < T.ny - 1; bj += B) for (let bi = 0; bi < T.nx - 1; bi += B) {
      const w = Math.min(B, T.nx - 1 - bi), h = Math.min(B, T.ny - 1 - bj), pos = [], nor = [], uv = [], ix = [];
      for (let j = 0; j <= h; j++) for (let i = 0; i <= w; i++) { const x = T.x0 + (bi + i) * T.res, z = T.z0 - (bj + j) * T.res; pos.push(x, H[(bj + j) * T.nx + bi + i], z); nor.push(...nrm(bi + i, bj + j)); uv.push(x, z); }
      for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) { const x = T.x0 + (bi + i + .5) * T.res, z = T.z0 - (bj + j + .5) * T.res; if (this.phys.holes.some(q => x > q[0] && x < q[2] && z > q[1] && z < q[3])) continue; const o = j * (w + 1) + i; ix.push(o, o + 1, o + w + 2, o, o + w + 2, o + w + 1); }
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(ix); const me = new THREE.Mesh(g, m); me.matrixAutoUpdate = false; me.receiveShadow = true; me.userData = { zone: 'extT' }; this.root.add(me); this.groups.push(me);
    }
    // far ground so the plateau does not end at the fog
    const r = new THREE.Mesh(new THREE.RingGeometry(1, 600, 48, 6).rotateX(-Math.PI / 2), new THREE.ShaderMaterial({ uniforms: U, vertexShader: 'varying vec3 vWP; void main(){ vWP = (modelMatrix * vec4(position,1.)).xyz; gl_Position = projectionMatrix * viewMatrix * vec4(vWP,1.); }', fragmentShader: `varying vec3 vWP; uniform vec3 uDay; ${FOGG} void main(){ gl_FragColor = vec4(applyFog(vec3(.055,.072,.10) * uDay, vWP, 0.), 1.); }` })); r.position.y = -1.6; this.root.add(r); r.userData = { zone: 'extT' }; this.groups.push(r);
  }
  trees() {
    const P = this.meta.pine.map(g => geometry(this.buf, g)), env = this.zoneEnv('ext'), mb = treeMaterial('bark', env), mn = treeMaterial('needles', env); env.mats.push(mb, mn); this.T = this.meta.trees; const n = this.T.length;
    this.inst = P.map((g, i) => { const m = new THREE.InstancedMesh(g, i % 2 ? mn : mb, n); m.frustumCulled = false; m.count = 0; m.userData = { zone: 'extT' }; m.castShadow = i < 2; this.root.add(m); this.groups.push(m); return m; });
    const o = new THREE.Object3D(); this.treeM = this.T.map(t => { o.position.set(t[0], t[1], t[2]); o.scale.setScalar(t[3]); o.rotation.y = t[4]; o.updateMatrix(); return o.matrix.clone(); }); this.treeT = 0;
  }
  updateTrees(cam, near = 26, far = 120) {
    const c = [0, 0], f = new THREE.Vector3(); cam.getWorldDirection(f); this.T.forEach((t, i) => { const dx = t[0] - cam.position.x, dz = t[2] - cam.position.z, d = Math.hypot(dx, dz); if (d > far || (d > 9 && (dx * f.x + dz * f.z) / d < .25)) return; const l = d < near ? 0 : 1; this.inst[l * 2].setMatrixAt(c[l], this.treeM[i]); this.inst[l * 2 + 1].setMatrixAt(c[l], this.treeM[i]); c[l]++; });
    this.inst.forEach((m, i) => { m.count = c[i >> 1]; m.instanceMatrix.needsUpdate = true; });
  }
  glass() { const env = this.zoneEnv('ops'), m = glassMaterial(env); env.mats.push(m); this.panes = this.meta.glass.map(g => { const q = new THREE.Mesh(new THREE.PlaneGeometry(g.w, g.h), m); q.position.set(...g.p); q.rotation.y = g.yaw; q.renderOrder = 3; q.userData = { zone: g.zone, glass: 1 }; this.root.add(q); this.groups.push(q); return q; }); }
  /** Movable object from a level prototype. */
  prop(name, zone = 'ext', probe) {
    const o = new THREE.Group(), env = this.zoneEnv(zone), pr = probe || this.newProbe(); o.userData = { probe: pr, env, mats: [] };
    for (const g of this.meta.protos[name]) {
      const d = this.meta.mats[g.mat], geo = this.pgeo(name, g); let m;
      if (d.flag === 'emit') m = emitMaterial(d, false); else if (g.mat === 'glassw') m = new THREE.MeshStandardMaterial({ color: 0x8a9a9a, roughness: .25, transparent: true, opacity: .35, envMap: env.tex, side: THREE.DoubleSide, depthWrite: false });
      else m = actorMaterial({ t: d.flag === 'print' ? null : d.t, c: d.flag === 'print' ? [1, 1, 1] : d.c, rough: d.flag === 'print' ? .75 : d.r ?? 1, metal: d.flag === 'print' ? 0 : d.m, map: d.flag === 'print' ? 'tex/prints_c.webp' : null, probe: pr, env });
      if (m.isMeshStandardMaterial) o.userData.mats.push(m); const me = new THREE.Mesh(geo, m); me.castShadow = me.receiveShadow = true; o.add(me);
    }
    return o;
  }
  pgeo(name, g) { this.pg ??= {}; const k = name + g.mat; if (!this.pg[k]) { const q = geometry(this.buf, g); q.setAttribute('ao', new THREE.BufferAttribute(new Float32Array(g.nv).fill(1), 1)); this.pg[k] = q; } return this.pg[k]; }
  newProbe() { return { a: Array.from({ length: 6 }, () => new THREE.Vector3()), b: Array.from({ length: 6 }, () => new THREE.Vector3()) }; }
  /** Blend nearby ambient cubes of the zone into `probe`. */
  sample(probe, x, y, z, zone, k = 1) {
    const ids = this.pgrid[zone] || this.pgrid.ext; let b = [[-1, 1e9], [-1, 1e9], [-1, 1e9]]; for (const i of ids) { const p = this.probes[i], d = (p[0] - x) ** 2 + (p[2] - z) ** 2 + (p[1] - y - 1) ** 2 * .7; if (d < b[2][1]) { b[2] = [i, d]; if (d < b[1][1]) b[2] = b[1], b[1] = [i, d]; if (d < b[0][1]) b[1] = b[0], b[0] = [i, d]; } }
    let W = 0; for (const e of b) { e[2] = e[0] < 0 ? 0 : 1 / (e[1] + .15); W += e[2]; }
    for (let f = 0; f < 6; f++) for (const [dst, src] of [[probe.a[f], this.pa], [probe.b[f], this.pb]]) { let r = 0, g = 0, l = 0; for (const e of b) if (e[2]) { const o = e[0] * 18 + f * 3, w = e[2] / W; r += src[o] * w; g += src[o + 1] * w; l += src[o + 2] * w; } dst.x += (r - dst.x) * k; dst.y += (g - dst.y) * k; dst.z += (l - dst.z) * k; }
  }
  lightAt(x, y, z) { const zn = this.zoneAt(x, y, z), ids = this.pgrid[zn] || this.pgrid.ext; let bi = 0, bd = 1e9; for (const i of ids) { const p = this.probes[i], d = (p[0] - x) ** 2 + (p[2] - z) ** 2; if (d < bd) { bd = d; bi = i; } } let s = 0; for (let k = 0; k < 18; k++) s += this.pa[bi * 18 + k] + this.pb[bi * 18 + k] * this.power; return s / 18; }
  zoneAt(x, y, z) { for (const n in this.meta.zones) { const b = this.meta.zones[n]; if (x >= b[0] && x <= b[3] && z >= b[2] && z <= b[5] && y >= b[1] - .2 && y <= b[4]) return n; } return 'ext'; }
  buildDoors() {
    for (const d of this.meta.doors) {
      const o = this.prop(d.proto, d.zone), hinge = new THREE.Group(); hinge.position.set(...d.p); hinge.rotation.y = d.yaw; hinge.add(o); this.root.add(hinge);
      const b = this.phys.addBox(d.c[0], d.c[1] + 1.05, d.c[2], d.w / 2, 1.05, .07, d.yaw, d.proto.includes('steel') || d.proto === 'door_sec' ? 'metal' : 'wood'); this.sample(o.userData.probe, d.c[0], d.c[1], d.c[2], d.zone); b.locked = !!d.lock;
      const fw = [Math.sin(d.yaw), Math.cos(d.yaw)]; this.doors.push({ ...d, hinge, obj: o, box: b, a: 0, v: 0, target: 0, fw, open: false, metal: b.kind === 'metal' });
    }
  }
  door(id) { return this.doors.find(d => d.id === id); }
  setDoor(d, open, from) { if (d.open === open) return false; d.open = open; const s = from ? Math.sign((from.x - d.c[0]) * d.fw[0] + (from.z - d.c[2]) * d.fw[1]) || 1 : 1; d.target = open ? 1.75 * s : 0; d.box.on = !open; return true; }
  update(dt, cam, zone) {
    for (const d of this.doors) if (Math.abs(d.a - d.target) > .001) { d.v += ((d.target - d.a) * 38 - d.v * 9.5) * dt; d.a += d.v * dt; d.hinge.rotation.y = d.yaw + d.a; }
    if ((this.treeT -= dt) < 0) { this.treeT = .15; this.updateTrees(cam); }
    if (zone !== this.lastZone) { this.lastZone = zone; this.cull(zone, cam); } else if (zone === 'ext' && (this.cullT = (this.cullT || 0) - dt) < 0) { this.cullT = .5; this.cull(zone, cam); }
  }
  cull(zone, cam) {
    const under = zone === 'tun' || zone === 'pump', z = cam.position.z, x = cam.position.x;
    const vis = n => {
      if (n.startsWith('ext')) return under ? false : n !== 'extS' || z > -60 ? (n === 'extN' ? z < 20 || zone !== 'ext' && zone !== 'gen' : n === 'extS' ? z > -14 : true) : false;
      if (UNDER.has(n)) return under || zone === 'vault' || (zone === 'comms' && n === 'vault') || (n === 'shed2' && (zone === 'shed2' || z < -38)) || (zone === 'shed2' && n === 'tun');
      if (n === 'hut') return zone === 'hut' || (zone === 'ext' && z < -72); if (n === 'gen') return zone === 'gen' || (zone === 'ext' && Math.hypot(x + 24, z - 23) < 34);
      return zone === 'ext' ? z > -40 && z < 40 : INDOOR.has(zone);
    };
    for (const g of this.groups) g.visible = vis(g.userData.zone); for (const d of this.doors) d.hinge.visible = vis(d.zone) || (d.exterior && !under);
  }
  /** Reflection probes: one small cube render per zone. Called at load and again when the power state changes. */
  captureZones(renderer, list, hide) {
    const on = this.power > .5 ? 1 : 0;
    const cam = this.ccam ??= new THREE.CubeCamera(.1, 80, this.crt ??= new THREE.WebGLCubeRenderTarget(64, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter }));
    for (const n of list) {
      const e = this.env[n]; if (!e) continue; for (const k in this.env) for (const m of this.env[k].mats) m.envMap = this.defaultEnv; const z = this.meta.zones[n], c = n === 'ext' ? [6, 1.8, 16] : n === 'tun' ? [-2.75, -1.6, -19] : n === 'vault' ? [.5, 1.7, -8] : n === 'comms' ? [7.6, 1.8, -4.6] : n === 'ops' ? [-8.8, 1.8, -3.6] : [(z[0] + z[3]) / 2, n === 'pump' ? -1.4 : 1.7, (z[2] + z[5]) / 2];
      cam.position.set(...c); const p = new THREE.PerspectiveCamera(); p.position.set(...c); this.cull(n, p); hide.forEach(h => (h.visible = false)); cam.update(renderer, this.scene); hide.forEach(h => (h.visible = true));
      const t = this.pmrem.fromCubemap(this.crt.texture); e.sets ??= []; e.sets[on]?.dispose(); e.sets[on] = t; e.tex = t.texture;
    }
    for (const k in this.env) for (const m of this.env[k].mats) m.envMap = this.env[k].tex;
    this.lastZone = null;
  }
  setPower(p) {
    this.power = U.uPow.value = p; for (const n in this.env) this.env[n].lum.value = this.zoneLum(n); const on = p > .5 ? 1 : 0; if (on === this.setOn) return; this.setOn = on; this.ver = (this.ver || 0) + 1;
    for (const n in this.env) { const e = this.env[n]; if (e.sets?.[on]) { e.tex = e.sets[on].texture; for (const m of e.mats) m.envMap = e.tex; } }
  }
  zones() { return Object.keys(this.env); }
}
import { FogGLSL as FOGG } from '../engine/materials.js';
export { INDOOR, UNDER };
