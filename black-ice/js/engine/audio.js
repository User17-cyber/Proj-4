// Web Audio: spatial one-shots, crossfaded beds, voice queue with ducking, layered score.
import { url, json } from './assets.js';
const VAR = { step_snow: 5, step_concrete: 5, step_wood: 5, step_soft: 5, step_metal: 4, pistol: 3, carbine: 3, casing: 2 };
export class Audio {
  constructor() { this.buf = {}; this.vol = { master: .9, music: .7, voice: 1, sfx: 1 }; this.loops = {}; this.occ = () => 0; this.voiceQ = []; this.now = null; this.time = 0; this.pos = { x: 0, y: 0, z: 0 }; }
  async load(onP) { this.meta = await json('audio/audio.json'); this.raw = {}; const names = new Set([...LIST, ...Object.keys(this.meta.loops), ...Object.keys(this.meta.voice).map(v => 'v_' + v)]); for (const [k, n] of Object.entries(VAR)) for (let i = 0; i < n; i++) names.add(k + i); this.total = names.size; let d = 0; await Promise.all([...names].map(async n => { try { const r = await fetch(url(`audio/${n}.mp3`)); if (r.ok) this.raw[n] = await r.arrayBuffer(); else console.warn('missing sound', n); } catch { console.warn('missing sound', n); } onP?.(++d / this.total); })); }
  /** Must follow a user gesture. */
  async start() {
    if (this.ctx) return this.ctx.resume(); const C = this.ctx = new (window.AudioContext || window.webkitAudioContext)(); const g = (v, to) => { const n = C.createGain(); n.gain.value = v; n.connect(to); return n; };
    this.comp = C.createDynamicsCompressor(); this.comp.threshold.value = -14; this.comp.ratio.value = 5; this.comp.connect(C.destination); this.master = g(1, this.comp); this.sfx = g(1, this.master); this.duck = g(1, this.master); this.bed = g(1, this.duck); this.music = g(1, this.duck); this.voice = g(1, this.master); this.setVol();
    const n = C.sampleRate * 1.4 | 0, ir = C.createBuffer(2, n, C.sampleRate); for (let c = 0; c < 2; c++) { const d = ir.getChannelData(c); let lp = 0; for (let i = 0; i < n; i++) { lp += ((Math.random() * 2 - 1) - lp) * .35; d[i] = lp * Math.exp(-i / n * 6); } } this.rev = C.createConvolver(); this.rev.buffer = ir; this.revG = g(.0, this.sfx); this.rev.connect(this.revG); this.wet = g(1, this.rev);
    C.resume(); await Promise.all(Object.entries(this.raw).map(async ([k, b]) => { try { this.buf[k] = await C.decodeAudioData(b.slice(0)); } catch { console.warn('cannot decode', k); } })); this.ready = true; for (const [k, v] of Object.entries(this.want || {})) this.loop(k, ...v);
  }
  setVol() { if (!this.ctx) return; const v = this.vol, t = this.ctx.currentTime; this.master.gain.setTargetAtTime(v.master, t, .05); this.music.gain.setTargetAtTime(v.music * .85, t, .05); this.voice.gain.setTargetAtTime(v.voice * 1.5, t, .05); this.sfx.gain.setTargetAtTime(v.sfx, t, .05); this.bed.gain.setTargetAtTime(v.sfx, t, .05); }
  pick(n) { return VAR[n] ? n + (Math.random() * VAR[n] | 0) : n; }
  /** pos omitted = in the head. */
  play(name, { pos, vol = 1, rate = 1, jitter = .05, ref = 2.2, roll = 1.15, out, wet = .5, delay = 0 } = {}) {
    if (!this.ready) return null; const b = this.buf[this.pick(name)]; if (!b) return null; const C = this.ctx, s = C.createBufferSource(); s.buffer = b; s.playbackRate.value = rate * (1 + (Math.random() - .5) * 2 * jitter); const g = C.createGain(); g.gain.value = vol; s.connect(g); let o = g;
    if (pos) { const dx = pos.x - this.pos.x, dy = (pos.y ?? 1) - this.pos.y, dz = pos.z - this.pos.z, d = Math.hypot(dx, dy, dz); if (d > 90) return null; const p = this.panner(pos, ref, roll), k = this.occ(pos); if (k > .02 || d > 22) { const f = C.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = Math.min(16000, 9000 * Math.exp(-k * 2.3)) * Math.exp(-Math.max(0, d - 22) * .02); g.connect(f); o = f; g.gain.value *= 1 - .45 * k; } o.connect(p); o = p; }
    o.connect(out || this.sfx); if (wet) { const w = C.createGain(); w.gain.value = wet; o.connect(w); w.connect(this.wet); } s.start(C.currentTime + delay); return { src: s, gain: g };
  }
  panner(p, ref, roll) { const n = this.ctx.createPanner(); n.panningModel = 'HRTF'; n.distanceModel = 'inverse'; n.refDistance = ref; n.rolloffFactor = roll; n.maxDistance = 120; this.place(n, p); return n; }
  place(n, p) { if (n.positionX) { n.positionX.value = p.x; n.positionY.value = p.y ?? 1; n.positionZ.value = p.z; } else n.setPosition(p.x, p.y ?? 1, p.z); }
  listener(p, f, zoneWet) { this.pos = { x: p.x, y: p.y, z: p.z }; if (!this.ctx) return; const L = this.ctx.listener; if (L.positionX) { L.positionX.value = p.x; L.positionY.value = p.y; L.positionZ.value = p.z; L.forwardX.value = f.x; L.forwardY.value = f.y; L.forwardZ.value = f.z; L.upY.value = 1; } else { L.setPosition(p.x, p.y, p.z); L.setOrientation(f.x, f.y, f.z, 0, 1, 0); } this.revG?.gain.setTargetAtTime(zoneWet, this.ctx.currentTime, .3); }
  /** Continuous sound: set a target volume; pos makes it spatial. id lets one file play in several places. */
  loop(id, vol, { file = id, pos, ref = 2, roll = 1.3, rate = 1, fade = .7, music } = {}) {
    (this.want ??= {})[id] = [vol, { file, pos, ref, roll, rate, fade, music }]; if (!this.ready) return; let l = this.loops[id];
    if (!l) { if (vol <= 0) return; const b = this.buf[file]; if (!b) return; const C = this.ctx, s = C.createBufferSource(); s.buffer = b; s.loop = true; const L = this.meta.loops[file]; if (L) { s.loopStart = .11; s.loopEnd = Math.min(.11 + L, b.duration); } const g = C.createGain(); g.gain.value = 0; s.connect(g); let p = null; if (pos) { p = this.panner(pos, ref, roll); g.connect(p); p.connect(this.bed); } else g.connect(music ? this.music : this.bed); s.start(0, .11 + Math.random() * (music ? 0 : (L || 1) * .8)); l = this.loops[id] = { s, g, p }; }
    l.s.playbackRate.setTargetAtTime(rate, this.ctx.currentTime, .3); l.g.gain.setTargetAtTime(vol, this.ctx.currentTime, fade); if (pos && l.p) this.place(l.p, pos);
  }
  /** Score: name -> level. Everything not named fades out. */
  score(mix, fade = 1.6) { const k = JSON.stringify(mix); if (k === this.sk) return; this.sk = k; for (const m of ['m_cold', 'm_tension', 'm_combat', 'm_clock']) this.loop(m, mix[m] || 0, { music: true, fade }); }
  sting(n, v = .6) { this.play(n, { vol: v, jitter: 0, out: this.music, wet: 0 }); }
  /** Plays one line. Returns its length in seconds whether or not audio is available, so timing never depends on sound. */
  say(id, pos, via) { const d = this.meta?.voice[id] ?? 2.5; if (this.ready && this.buf['v_' + id]) { this.stopVoice(pos && via === 'room'); const room = via === 'room' && pos, h = this.play('v_' + id, { pos: room ? pos : null, vol: room ? 1.7 : via === 'pa' ? .9 : 1, jitter: 0, ref: 3.2, roll: .9, out: this.voice, wet: room ? .35 : via === 'pa' ? .5 : 0 }); if (!room) this.now = h; const t = this.ctx.currentTime; this.duck.gain.cancelScheduledValues(t); this.duck.gain.setTargetAtTime(.5, t, .12); this.duck.gain.setTargetAtTime(1, t + d, .5); } return d; }
  stopVoice(keep) { if (!keep && this.now) { try { this.now.src.stop(); } catch { /* already ended */ } this.now = null; } }
  pause(p) { if (this.ctx) p ? this.ctx.suspend() : this.ctx.resume(); }
}
const LIST = ['tick', 'shot_far', 'reload_a', 'reload_b', 'reload_c', 'dry', 'door_open', 'door_close', 'door_metal', 'creak', 'breaker', 'lights', 'flicker', 'boom', 'spark', 'thud', 'metal_hit', 'paper', 'cloth', 'cloth2', 'switch', 'heart', 'breath', 'glass', 'alarm', 'key', 'denied', 'granted', 'pick', 'dressing', 'wood_hit', 'start', 'click', 'hit', 'snow_hit', 'tape_start', 'chime', 'eleven', 'm_dawn', 'm_night', 'sting', 'alert'];
