// Loads everything and assembles the scene. No game rules here.
import * as THREE from 'three';
import { tex, bin, json, url, allTextures } from '../engine/assets.js';
import { U, initShared } from '../engine/materials.js';
import { Renderer } from '../engine/render.js';
import { Level } from './level.js';
import { Weather } from './weather.js';

const FOG = { ext: [.0135, 1.85], tun: [.012, 3.6], pump: [.012, 3.6], shed2: [.004, 2.9], gen: [.004, 2.6], hut: [.004, 3.0] };
export class World {
  constructor(canvas, quality) { this.scene = new THREE.Scene(); this.scene.fog = new THREE.FogExp2(0x0b1118, .015); this.R = new Renderer(canvas, this.scene, quality); this.cam = this.R.cam; this.time = 0; this.zone = 'ext'; this.powTarget = 0; }
  async load() {
    initShared(); U.uFogE.value.w = FOG.ext[0]; const [lv, ch, lm, pb] = await Promise.all([bin('level'), bin('chars'), json('lm/lm.json'), fetch(url('lm/probes.bin')).then(r => r.arrayBuffer())]); this.chars = ch;
    const f = new Float32Array(pb), h = f.length / 2, L = { probes: { base: f.subarray(0, h), mains: f.subarray(h) } }; for (const a in lm) L[a] = { a: tex(`lm/${a}_base.webp`, { srgb: true, repeat: false, aniso: 2 }), b: tex(`lm/${a}_mains.webp`, { srgb: true, repeat: false, aniso: 2 }), scale: lm[a] };
    for (const a of ['int', 'props', 'ext', 'tun', 'terrain']) L[a] ??= L.int;
    this.level = new Level(this.scene, lv, L); this.level.build(this.R.r); this.weather = new Weather(this.scene, this.level); this.setQuality(this.R.qn); for (const m of ['skin_a', 'skin_t', 'skin_q', 'eye', 'hair_q', 'brow_t', 'brow_q']) tex(`models/${m}.webp`, { srgb: true, repeat: false }); await allTextures();
  }
  setQuality(q) { this.R.setQuality(q); if (this.weather) this.weather.snow.geometry.instanceCount = this.R.q.snow; }
  /** Renders each zone's reflections for the current power state. */
  capture(list = this.level.zones()) { const w = this.weather, r = this.R.r, sh = r.shadowMap.enabled; r.shadowMap.enabled = false; const t = this.R.torch.intensity; this.R.torch.intensity = 0; this.level.captureZones(r, list, [w.snow, w.halo, w.pm, w.cones, ...(this.hidden || [])]); this.R.torch.intensity = t; r.shadowMap.enabled = sh; }
  captureAll() { this.level.setOn = -1; for (const p of [1, 0]) { this.level.setPower(p); this.capture(); } this.level.setOn = -1; this.level.setPower(0); }
  power(p) { this.level.setPower(p); }
  exposure(zone, p) { const base = FOG[zone]?.[1]; if (zone === 'hut') return base; if (base) return base * (zone === 'ext' ? 1 : zone === 'tun' || zone === 'pump' ? 1.6 : 1.35 - .35 * p); return 2.4 + (1 - p) * 2.4; }
  update(dt, torch) {
    this.time += dt; U.uTime.value = this.time; const c = this.cam.position, z = this.level.zoneAt(c.x, c.y - .6, c.z); if (z !== this.zone) this.zone = z; const e = this.exposure(z, U.uPow.value); this.R.exp += (e - this.R.exp) * (1 - Math.exp(-dt * 1.6)); this.R.fx.cold += ((z === 'ext' ? 1 : z === 'tun' || z === 'pump' ? .7 : .25) - this.R.fx.cold) * (1 - Math.exp(-dt * 1.5));
    this.level.update(dt, this.cam, z); this.weather.update(dt, this.cam, z, torch); this.R.lamps.forEach(l => (l.visible = true));
  }
  render() { this.R.render(this.time); }
}
