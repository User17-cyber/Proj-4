// Footprints, bullet marks, muzzle flash and tracers.
import * as THREE from 'three';
import { U } from '../engine/materials.js';
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
class Decals {
  constructor(scene, n, draw, size) { const c = document.createElement('canvas'); c.width = c.height = 128; draw(c.getContext('2d')); const t = new THREE.CanvasTexture(c); this.n = n; this.i = 0; this.m = new THREE.InstancedMesh(new THREE.PlaneGeometry(size, size), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -3, polygonOffsetUnits: -3, blending: THREE.MultiplyBlending, premultipliedAlpha: true, uniforms: { t: { value: t } }, vertexShader: 'varying vec2 v; varying float d; void main(){ v = uv; vec4 p = viewMatrix * modelMatrix * instanceMatrix * vec4(position, 1.); d = -p.z; gl_Position = projectionMatrix * p; }', fragmentShader: 'uniform sampler2D t; varying vec2 v; varying float d; void main(){ float a = texture2D(t, v).r; a = mix(a, 1., smoothstep(12., 26., d)); gl_FragColor = vec4(vec3(a), 1.); }' }), n); this.m.count = 0; this.m.frustumCulled = false; this.m.renderOrder = 2; scene.add(this.m); this.o = new THREE.Object3D(); }
  put(p, nrm, spin, sx = 1) { const o = this.o; o.position.copy(p).addScaledVector(nrm, .006); o.quaternion.setFromUnitVectors(V(0, 0, 1), nrm); o.rotateZ(spin); o.scale.set(sx, 1, 1); o.updateMatrix(); this.m.setMatrixAt(this.i, o.matrix); this.i = (this.i + 1) % this.n; this.m.count = Math.min(this.n, this.m.count + 1); this.m.instanceMatrix.needsUpdate = true; }
  clear() { this.i = 0; this.m.count = 0; }
}
export class Effects {
  constructor(g) {
    this.g = g; const s = g.world.scene; const blot = (x, a, b, rx, ry, k) => { x.save(); x.translate(a, b); x.scale(rx, ry); const q = x.createRadialGradient(0, 0, .35, 0, 0, 1); q.addColorStop(0, `rgba(0,0,0,${k})`); q.addColorStop(1, 'rgba(0,0,0,0)'); x.fillStyle = q; x.beginPath(); x.arc(0, 0, 1, 0, 7); x.fill(); x.restore(); };
    this.feet = new Decals(s, 240, x => { x.fillStyle = '#fff'; x.fillRect(0, 0, 128, 128); blot(x, 64, 42, 21, 32, .55); blot(x, 64, 94, 17, 20, .55); x.fillStyle = 'rgba(0,0,0,.10)'; for (let i = 0; i < 6; i++) x.fillRect(48, 20 + i * 8, 32, 3); }, .38);
    this.holes = new Decals(s, 80, x => { x.fillStyle = '#fff'; x.fillRect(0, 0, 128, 128); blot(x, 64, 64, 40, 40, .4); blot(x, 64, 64, 13, 13, 1); x.fillStyle = '#000'; x.beginPath(); x.arc(64, 64, 6, 0, 7); x.fill(); }, .10);
    const g2 = new THREE.BufferGeometry(); g2.setAttribute('position', new THREE.BufferAttribute(new Float32Array(16 * 6), 3)); this.tr = new THREE.LineSegments(g2, new THREE.LineBasicMaterial({ color: new THREE.Color(5, 3.2, 1.4), transparent: true, opacity: .5, blending: THREE.AdditiveBlending, depthWrite: false, fog: false })); this.tr.frustumCulled = false; s.add(this.tr); this.tl = Array.from({ length: 16 }, () => ({ t: 1, l: 0 })); this.ti = 0; this.flash = 0;
  }
  add(p, yaw, side, kind, k = 1) { if (kind !== 'snow') return; const T = this.g.phys, y = T.terrain(p.x, p.z); if (y === null) return; const s = side ? .1 : -.1, x = p.x + Math.cos(yaw) * s, z = p.z - Math.sin(yaw) * s, n = V((T.terrain(x - .3, z) ?? y) - (T.terrain(x + .3, z) ?? y), .6, (T.terrain(x, z - .3) ?? y) - (T.terrain(x, z + .3) ?? y)).normalize(); this.feet.put(V(x, (T.terrain(x, z) ?? y) + .004, z), n, k === 2 ? yaw + Math.PI : yaw); }
  muzzle(p) { const g = this.g, W = g.world.weather, z = g.world.R; z.muzzle.position.copy(p); this.flash = 1; for (let i = 0; i < 3; i++) W.emit(p.x, p.y, p.z, 0, 0, 0, .05 + Math.random() * .08, .05, .05, 7, 4.4, 1.7, 0, 0, 0); W.emit(p.x, p.y, p.z, 0, .4, 0, .04, .35, .55, .10, .10, .10, .22, 2, -.3); }
  tracer(a, b) { const d = b.clone().sub(a), l = d.length(); if (l < 4) return; const t = this.tl[this.ti]; this.ti = (this.ti + 1) % 16; Object.assign(t, { a: a.clone(), d: d.divideScalar(l), l, t: 0 }); }
  /** One bullet. by = 'player' or the soldier who fired. */
  shot(o, d, dmg, by, miss) {
    const g = this.g, A = g.audio, P = g.player, w = g.phys.ray(o.x, o.y, o.z, d.x, d.y, d.z, 120), end = w.t, at = t => V(o.x + d.x * t, o.y + d.y * t, o.z + d.z * t);
    if (by === 'player') { const h = g.enemies.hitTest(o, d, end); this.tracer(P.muzzlePos(), at(h ? h.t : end)); if (h) { P.hits++; g.ui.mark(); A.play('hit', { vol: .5 }); const p = at(h.t); for (let i = 0; i < 5; i++) { const L = g.world.level.lightAt(p.x, p.y, p.z); g.world.weather.emit(p.x, p.y, p.z, (Math.random() - .5) * 1.2, Math.random(), (Math.random() - .5) * 1.2, .03, .22, .45, L * .7, L * .72, L * .75, .35, 3, 1); } h.e.hurt(dmg * Math.max(.6, 1 - h.t * .008), h.part, d); return; } }
    else { const c = P.head(); c.y -= .3; const dx = c.x - o.x, dy = c.y - o.y, dz = c.z - o.z, al = dx * d.x + dy * d.y + dz * d.z, off = Math.sqrt(Math.max(0, dx * dx + dy * dy + dz * dz - al * al)); this.tracer(o, at(Math.min(end, al > 0 && !miss && end > al ? al : end))); if (!miss && end > al - .35 && off < .75) { P.damage(dmg, by.p); return; } if (end > al && off < 2.5) A.play('tick', { pos: at(al), vol: .7, rate: 1.7 }); }
    if (!w.hit) return; const p = at(end), k = w.hit.kind, n = V(w.nx, w.ny, w.nz), kind = k === 'snow' || k === 'soft' || k === 'ext' && !w.hit.hx ? 'snow' : k === 'metal' ? 'metal' : 'wall'; g.world.weather.burst(p, n, kind); A.play(kind === 'snow' ? 'snow_hit' : kind === 'metal' ? 'metal_hit' : k === 'wood' ? 'wood_hit' : k === 'glass' ? 'glass' : 'wood_hit', { pos: p, vol: .8 }); if (kind !== 'snow' && n.lengthSq() > .5) this.holes.put(p, n, Math.random() * 6);
  }
  update(dt) {
    this.flash *= Math.exp(-28 * dt); this.g.world.R.muzzle.intensity = this.flash * 22; const a = this.tr.geometry.attributes.position; this.tl.forEach((t, i) => { if (!t.l) return; t.t += dt * 190; const s = Math.min(t.t, t.l), e = Math.min(t.t + 5, t.l); if (t.t > t.l) { t.l = 0; a.setXYZ(i * 2, 0, -99, 0); a.setXYZ(i * 2 + 1, 0, -99, 0); return; } a.setXYZ(i * 2, t.a.x + t.d.x * s, t.a.y + t.d.y * s, t.a.z + t.d.z * s); a.setXYZ(i * 2 + 1, t.a.x + t.d.x * e, t.a.y + t.d.y * e, t.a.z + t.d.z * e); }); a.needsUpdate = true;
    const z = this.g.world.zone; this.feet.m.visible = z !== 'tun' && z !== 'pump';
  }
  clear() { this.feet.clear(); this.holes.clear(); }
}
