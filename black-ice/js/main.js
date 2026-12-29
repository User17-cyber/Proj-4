import * as THREE from 'three';
import { World } from './world/world.js';
import { Effects } from './world/effects.js';
import { Input } from './engine/input.js';
import { Audio } from './engine/audio.js';
import { progress, warnings } from './engine/assets.js';
import { U } from './engine/materials.js';
import { Player, GUNS } from './actors/player.js';
import { Enemies, Actor } from './actors/enemies.js';
import { Director } from './story/director.js';
import { LINES } from './story/script.js';
import { UI } from './ui/ui.js';

const DIFF = { story: { dmg: .55, sight: .8, react: 1.35, acc: .7, shooters: 1 }, standard: { dmg: 1, sight: 1, react: 1, acc: 1, shooters: 2 }, hard: { dmg: 1.45, sight: 1.2, react: .8, acc: 1.25, shooters: 3 } };
const DEF = { diff: 'standard', quality: 'high', sens: 1, invert: false, fov: 74, gamma: 1, bob: .8, master: .9, music: .7, voice: 1, subs: true };

class Game {
  constructor() { this.state = 'load'; this.lines = LINES; this.guns = GUNS; this.settings = { ...DEF, ...(this.load('settings') || {}) }; this.canvas = document.getElementById('view'); this.audio = new Audio(); this.input = new Input(this.canvas); this.input.bind(this.settings.keys); this.input.frozen = () => this.frozen; this.ui = new UI(document.getElementById('ui'), this); this.diff = DIFF[this.settings.diff]; this.hold = 0; this.focus = null; }
  store(k, v) { try { v === null ? localStorage.removeItem('blackice.' + k) : localStorage.setItem('blackice.' + k, JSON.stringify(v)); } catch { /* private mode: progress lasts for this visit */ } (this.mem ??= {})[k] = v; }
  load(k) { try { return JSON.parse(localStorage.getItem('blackice.' + k)) ?? this.mem?.[k] ?? null; } catch { return this.mem?.[k] ?? null; } }
  hasSave() { return !!this.load('save'); }
  async boot() {
    const t = setInterval(() => this.ui.loading(progress.done / Math.max(progress.total, 170) * .9), 100); this.world = new World(this.canvas, this.settings.quality); this.R = this.world.R; await Promise.all([this.world.load(), this.audio.load()]); this.phys = this.world.level.phys; this.fx = this.prints = new Effects(this); this.enemies = new Enemies(this); this.player = new Player(this); this.world.hidden = [this.player.vm]; this.director = new Director(this); this.applySettings();
    this.audio.occ = p => { if (!this.phys) return 0; const c = this.world.cam.position, dx = p.x - c.x, dy = (p.y ?? 1) + .3 - c.y, dz = p.z - c.z, d = Math.hypot(dx, dy, dz); return d > 1 && this.phys.ray(c.x, c.y, c.z, dx / d, dy / d, dz / d, d - .4, true).hit ? 1 : 0; };
    this.ui.loading(.93, 'Preparing light'); await new Promise(r => setTimeout(r, 30)); this.world.captureAll(); this.warm(); this.input.onLock = l => { if (!l && this.state === 'play' && !this.frozen && !this.director.cine && !this.input.nolock && performance.now() - this.input.lockT > 500) this.pause(); }; this.input.onKey = (a, e) => this.key(a, e); clearInterval(t); this.ui.loading(1); this.title(); if (warnings()) this.ui.toast('Some files did not load. The game may look or sound incomplete.', 6);
    document.getElementById('load').classList.remove('on'); addEventListener('resize', () => this.R.resize()); document.addEventListener('visibilitychange', () => { if (document.hidden && this.state === 'play') this.pause(); }); this.last = performance.now(); if (!this.manual) requestAnimationFrame(q => this.frame(q));
  }
  applySettings(k) { const s = this.settings; this.store('settings', s); this.diff = DIFF[s.diff]; this.input.sens = s.sens; this.input.invert = s.invert; if (this.R) this.R.gamma = s.gamma; Object.assign(this.audio.vol, { master: s.master, music: s.music, voice: s.voice }); this.audio.setVol(); if (k === 'quality') this.world.setQuality(s.quality); if (!s.subs) this.ui.el.subs.innerHTML = ''; }
  /** Compile every shader and upload every texture up front, so nobody's first appearance causes a hitch. */
  warm() {
    const w = this.world, L = w.level, keep = ['soldier', 'tavik', 'quennell'].map((n, i) => { const a = new Actor(this, n, { id: 'warm' + i, x: 1 + i, z: 100 }); a.draw(.016); return a; }), P = this.player; P.vm.visible = true; const guns = Object.values(P.guns).map(g => g.o); guns.forEach(o => (o.visible = true)); P.lamp.visible = true; const v = L.groups.map(g => g.visible); L.groups.forEach(g => (g.visible = true));
    w.cam.position.set(2, 1.6, 104); w.cam.rotation.set(0, 0, 0); this.R.torch.intensity = 1; keep.forEach(a => (a.h.root.visible = true)); this.R.render(0); L.groups.forEach((g, i) => (g.visible = v[i])); keep.forEach(a => (a.h.root.visible = false)); P.lamp.visible = false; this.keep = keep;
  }
  // ---- states
  title() { this.state = 'title'; this.audio.pause(false); this.director.reset(); this.director.spawn('gate'); this.enemies.list.forEach(e => (e.h.root.visible = true)); this.player.vm.visible = false; this.director.cine = true; this.director.shot([-3.6, 1.35, 53.5, -38, 5], [-2.2, 1.5, 51.5, -34, 5], 60, 46); this.ui.show('title'); this.input.on = false; this.input.unlock(); }
  async menu(a) {
    if (a === 'new' || a === 'continue') { this.audio.start(); const s = this.load('save'); this.ui.show(null); if (a === 'continue' && s) this.director.load(s); else this.director.start(); this.play(); }
    else if (a === 'resume') { this.ui.show(null); this.play(); } else if (a === 'retry') { this.ui.show(null); this.director.cp ? this.director.load(this.director.cp) : this.director.start(); this.play(); } else if (a === 'quit') { this.audio.stopVoice(); this.title(); }
  }
  play() { this.state = 'play'; this.frozen = null; this.input.on = true; this.input.clear(); this.input.hit = {}; if (!this.input.nolock) this.input.lock(); this.canvas.focus({ preventScroll: true }); this.audio.pause(false); this.last = performance.now(); }
  pause() { if (this.state !== 'play' || this.director.cine) return; this.state = 'pause'; this.input.on = false; this.input.unlock(); this.audio.pause(true); this.ui.show('pause'); }
  /** World stops while a paper, the notes or the keypad is open. */
  freeze(w) { this.frozen = w; this.input.on = false; this.input.clear(); this.input.unlock(); }
  closed(w) { if (this.state === 'play' && this.frozen) { const f = this.frozen; this.play(); if (f === 'doc') this.director.closed(); } void w; }
  failed(t) { this.state = 'fail'; this.input.on = false; this.input.unlock(); this.ui.q('#fail p').textContent = t; this.ui.show('fail'); }
  ended(t, x, r) { this.state = 'end'; this.input.on = false; this.ui.stats(t, x, r); }
  key(a, e) { const pg = this.ui.page; if (pg === 'pad' && /^(Digit|Numpad|Enter|Backspace)/.test(e.code)) return; if (this.state === 'play' && !this.frozen) { if (a === 'pause') return this.pause(); if (a === 'notes' && this.director.control()) { this.freeze('notes'); this.ui.show('notes'); return; } if (this.director.intro && (a === 'use' || a === 'fwd')) this.director.skip(); } else if (this.frozen && (a === 'pause' || a === 'notes' && pg !== 'pad' || a === 'use' && pg === 'doc')) { this.input.hit = {}; if (this.ui.ret) this.ui.act('back'); else { const w = pg; this.ui.show(null); this.closed(w); } } else if (a === 'pause' && this.state === 'pause') { if (pg === 'pause') this.menu('resume'); else this.ui.act('back'); } }
  // ---- helpers shared by the actors
  people() { return [...this.enemies.list, ...(this.director.cast || [])]; }
  actorsPush(p, r) { for (const e of this.people()) { if (e.down || Math.abs(e.p.y - p.y) > 1.2) continue; const dx = p.x - e.p.x, dz = p.z - e.p.z, d = Math.hypot(dx, dz); if (d < r + .26 && d > .001) { p.x = e.p.x + dx / d * (r + .26); p.z = e.p.z + dz / d * (r + .26); this.phys.resolve(p, r, 1.7); } } }
  masking() { return this.world.zone === 'ext' ? .72 : 1; }
  openDoor(d, from) { if (d.box.locked) return; const o = !d.open; if (!this.world.level.setDoor(d, o, from)) return; const pos = { x: d.c[0], y: d.c[1] + 1, z: d.c[2] }; this.audio.play(d.metal ? 'door_metal' : o ? 'door_open' : 'door_close', { pos, vol: .7 }); if (from === this.player.p) this.enemies.hear({ x: pos.x, y: d.c[1], z: pos.z }, this.player.crouch ? 3 : 7); }
  shot(...a) { this.fx.shot(...a); } muzzle(p) { this.fx.muzzle(p); }
  bark(id, pos) { this.audio.play('v_' + id, { pos, vol: 1.5, jitter: 0, ref: 3.5, roll: .9, out: this.audio.voice, wet: .5 }); const c = this.player.p; if (Math.hypot(pos.x - c.x, pos.z - c.z) < 30 && this.ui.subT <= 0) this.ui.sub(id, this.audio.meta.voice[id] + .3); }
  look(dt) {   // what the crosshair is on
    const P = this.player, D = this.director, I = this.input; this.near = null; if (!D.control()) { this.focus = null; this.hold = 0; return; } const h = P.head(), d = P.dir(), c = this.world.cam; let best = null, bs = .80, nd = 5.5, nq = null;
    for (const i of D.usable()) { const x = i.p.x - h.x, y = i.p.y - h.y, z = i.p.z - h.z, l = Math.hypot(x, y, z) || .01, flat = Math.hypot(x, z), dot = (x * d.x + y * d.y + z * d.z) / l; if (Math.abs(i.p.y - P.p.y) > 2.4) continue; if (i.mark && l < nd && dot > .55 && this.phys.sees(h, V(i.p.x - x / l * .25, i.p.y + .12, i.p.z - z / l * .25))) { nd = l; nq = i; } if (flat > i.r) continue; const s = dot + (flat < .8 ? .15 : 0) - l * .03 + (i.first ? .15 : 0) + (i.mark ? .06 : 0); if (s < bs) continue; if (!i.door && !i.first && !this.phys.sees(h, V(h.x + x * .8, h.y + y * .8 + .06, h.z + z * .8))) continue; bs = s; best = i; }
    if (nq && nq !== best && (!best || best.id !== nq.id)) { const v = nq.p.clone().project(c); if (v.z < 1) this.near = [(v.x + 1) / 2, (1 - v.y) / 2]; } if (best?.id !== this.focus?.id || best?.p.distanceTo(this.focus.p) > .6) { this.hold = 0; this.used = false; } this.focus = best; if (!best || best.no || P.dead) { this.hold = 0; if (best?.no && I.take('use')) this.audio.play('denied', { vol: .25 }); return; }
    if (best.hold) { if (I.down.use && !this.used) { this.hold += dt / best.hold; if (this.hold >= 1) { this.hold = 0; this.used = true; best.on(); } } else { this.hold = 0; if (!I.down.use) this.used = false; } } else if (I.take('use')) best.on();
  }
  ambience() {
    const A = this.audio, z = this.world.zone, p = U.uPow.value, ext = z === 'ext', un = z === 'tun' || z === 'pump', M = this.director.M, k = [ext, un, z, p > .5, this.enemies.level, this.state, this.director.time < 120 && this.director.time !== null, !!this.director.cine, this.director.truce].join(); if (k === this.ak) return; this.ak = k; const inn = !ext && !un;
    A.loop('wind', ext ? .55 : un ? .05 : .16); A.loop('gust', ext ? .5 : inn ? .12 : 0); A.loop('room', ext ? 0 : .35); A.loop('buzz', inn && p > .5 ? .10 : 0); A.loop('vent', inn && p > .5 ? .16 : 0); A.loop('drip', un ? .4 : 0); A.loop('fire', ext ? 1.0 : 0, { pos: { x: M.fire.p[0], y: 1, z: M.fire.p[2] }, ref: 2 }); A.loop('stove', z === 'hut' ? .8 : 0, { file: 'fire', pos: { x: 3.97, y: .7, z: -111.6 }, ref: 1.2 }); A.loop('generator', p > .5 && !un ? 1.3 : 0, { pos: { x: -24, y: 1, z: 23 }, ref: 3 }); A.loop('static', z === 'comms' || z === 'hut' ? .35 : 0, { pos: z === 'hut' ? { x: 7, y: 1.2, z: -113.8 } : { x: 12, y: 1.3, z: -6 } }); A.loop('rack', (z === 'comms' || z === 'ops') && p > .5 ? .5 : 0, { pos: { x: z === 'comms' ? 13.5 : -12, y: 1.2, z: -8 } }); A.loop('tube', z === 'corr' && p > .5 ? .12 : 0);
    const l = this.enemies.level, D = this.director; if (this.state === 'title') A.score({ m_cold: .55 }); else if (this.state === 'end' || D.over || D.cine) A.score({}, 2.5); else if (D.truce) A.score({ m_cold: .4 }); else A.score(l === 3 ? { m_combat: .7 } : D.time !== null && D.time < 120 ? { m_clock: .6, m_tension: l ? .4 : .2 } : l ? { m_tension: .55, m_cold: .12 } : { m_cold: ext ? .42 : .26, m_tension: inn && D.at('inside') ? .15 : 0 }, l === 3 ? .35 : 1.8);
  }
  update(dt) {
    const P = this.player, D = this.director, W = this.world; const lk = this.input; if (this.state === 'play' && lk.on && !lk.locked && !lk.nolock && D.control() && (this.unl = (this.unl || 0) + dt) > 1.5) { this.unl = -6; this.ui.toast('Click to look around', 4); } else if (lk.locked) this.unl = 0; if (this.state === 'pause' || this.state === 'fail' || this.frozen) { this.ui.update(0); return; } if (this.state !== 'title') { if (!D.cine && !D.intro) P.update(dt, this.input); else P.vm.visible = false; } if (D.intro) P.camera(dt); D.update(dt); if (D.cine) { D.camera(dt); W.R.torch.intensity = 0; P.beam = { on: false }; } this.enemies.update(dt); if (this.state === 'play' && P.noiseOut && D.playing()) this.enemies.hear(P.p, P.noiseOut); this.look(dt); this.fx.update(dt); W.update(dt, P.beam || { on: false }); const f = W.cam.getWorldDirection(new THREE.Vector3()); this.audio.listener(W.cam.position, f, W.zone === 'ext' ? .05 : W.zone === 'tun' || W.zone === 'pump' ? .8 : .28); this.ambience(); this.ui.update(dt); this.input.end();
  }
  frame(t) { requestAnimationFrame(q => this.frame(q)); const dt = Math.min(.05, Math.max(.001, (t - this.last) / 1000)); this.adapt((t - this.last) / 1000); this.last = t; this.update(dt); this.R.render(this.world.time); }
  adapt(dt) { // drop render resolution when frames run long, recover when there is headroom
    if (dt > .25 || document.hidden) return; this.ft = (this.ft ?? .016) * .96 + dt * .04; if ((this.ac = (this.ac || 0) + dt) < 2.5) return; this.ac = 0; const s = this.R.resScale || 1; if (this.ft > .024 && s > .55) this.R.resScale = Math.max(.55, s - .12); else if (this.ft < .0125 && s < 1) this.R.resScale = Math.min(1, s + .08); else return; this.R.w = 0; this.R.resize();
  }
}
const V = (x, y, z) => new THREE.Vector3(x, y, z);
const g = new Game(); window.__BI = g; g.THREE = THREE; g.manual = new URLSearchParams(location.search).has('manual');   // ?manual: automated tests step the game themselves
try { await g.boot(); window.__ready = true; } catch (e) { console.error(e.stack); g.ui.q('#load p').textContent = /WebGL/i.test(e.message) ? 'This browser could not start WebGL 2. Try a current Chrome, Edge, Firefox or Safari with hardware acceleration on.' : location.protocol === 'file:' ? 'Open the game through a local server: node serve.js' : 'Something failed to load: ' + e.message; window.__ready = 'fail'; }
