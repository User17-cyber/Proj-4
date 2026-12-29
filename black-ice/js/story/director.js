// The night, in order: stages, conversations, pickups, checkpoints, the choice and its three endings.
import * as THREE from 'three';
import { LINES, DOCS, OBJECTIVES, CHOICES, ENDINGS, FAILS, HINTS } from './script.js';
import { GROUPS } from './encounters.js';
import { Actor } from '../actors/enemies.js';
import { U } from '../engine/materials.js';
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), D = Math.PI / 180, clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), ss = x => { x = clamp(x); return x * x * (3 - 2 * x); };
const MERCY = 3, NIGHT = 330, STAGES = ['approach', 'gate', 'door', 'power', 'inside', 'log', 'comms', 'tape', 'quen', 'tunnel', 'hut', 'choice'];

export class Director {
  constructor(g) { this.g = g; this.co = []; this.docs = []; this.flags = {}; this.stage = null; this.time = null; this.talkT = 0; this.items = []; this.pow = 0; this.setup(); }
  // ---- queries used by everyone else
  playing() { return this.g.state === 'play' && !this.over && !this.truce && !this.intro; }
  control() { return this.g.state === 'play' && !this.cine && !this.over && !this.intro; }
  clock() { if (this.time === null || this.cine) return null; const s = Math.max(0, Math.ceil(this.time)), t = 21600 - s, p = n => String(n).padStart(2, '0'); return [`${p(t / 3600 | 0)}:${p((t / 60 | 0) % 60)}:${p(t % 60)}`, s <= 120]; }
  // ---- coroutines: yield seconds, or a function that returns true when done
  run(f) { const c = { it: f.call(this), w: 0 }; this.co.push(c); return c; }
  /** Runs coroutines. A numeric yield waits that many seconds; leftover time carries over so long fades last the same at any frame rate. */
  tick(dt) {
    for (const c of [...this.co]) {
      if (typeof c.w === 'function') { if (!c.w()) continue; c.w = 0; } else if ((c.w -= dt) > 0) continue;
      while (this.co.includes(c)) { const r = c.it.next(); if (r.done) { this.co = this.co.filter(q => q !== c); break; } if (typeof r.value === 'function') { c.w = r.value; break; } if (!r.value) { c.w = 0; break; } if ((c.w += r.value) > 0) break; }
    }
  }
  mouth(id) { const s = LINES[id][0], a = s === 'quen' ? this.quen : s === 'tavik' ? this.tavik : null; if (LINES[id][2] !== 'room') return null; if (a) return a.h.headPos(); const e = this.g.enemies.list.find(q => q.voice === s && !q.down && (!this.chat || this.chat.includes(q.id))); return e ? e.h.headPos() : null; }
  *say(ids, gap = .35) { for (const id of [].concat(ids)) { yield () => this.talkT <= 0; const d = this.g.audio.say(id, this.mouth(id), LINES[id][2]); this.talkT = d + gap; this.g.ui.sub(id, d + .25); const a = LINES[id][0] === 'quen' ? this.quen : LINES[id][0] === 'tavik' ? this.tavik : null; if (a) a.h.talk = d; yield d; } yield gap; }
  tell(...ids) { this.run(function* () { yield* this.say(ids); }); }
  once(k, f) { if (this.flags[k]) return false; this.flags[k] = true; f?.call(this); return true; }
  hint(k, d = 6) { this.once('h_' + k, () => this.g.ui.toast(HINTS[k].replace(/\{(\w+)\}/g, (_, a) => this.g.input.name(a)), d)); }
  goal(k, quiet) { this.objId = k; this.objective = OBJECTIVES[k]; this.g.ui.objective(this.objective, quiet); if (!quiet) this.g.audio.play('chime', { vol: .16, wet: 0, jitter: 0 }); }
  go(stage, goal = stage) { this.stage = stage; if (goal) this.goal(goal); }
  at(s) { return STAGES.indexOf(this.stage) >= STAGES.indexOf(s); }
  // ---- pickups and things to use
  setup() {
    const g = this.g, L = g.world.level, M = L.meta.marks; this.M = M; const add = (id, p, label, on, o = {}) => { const i = { id, p: V(...p), label, on, r: 1.9, ...o }; this.items.push(i); return i; };
    const prop = (n, m, dy = 0) => { const q = M[m], o = L.prop(n, q.zone); o.position.set(q.p[0], q.p[1] + dy, q.p[2]); o.rotation.y = q.yaw; L.sample(o.userData.probe, ...q.p, q.zone); L.root.add(o); return o; };
    for (const m of ['kit1', 'kit2', 'kit3']) { const o = prop('kit', m); add(m, M[m].p, 'Take the field dressing', () => { this.take(m); g.player.meds = Math.min(4, g.player.meds + 1); g.audio.play('pick', { vol: .5 }); g.ui.hudDirty = true; this.hint('med'); }, { obj: o }); }
    for (const m of ['ammo0', 'ammo1', 'ammo2']) { const o = prop('ammo', m); add(m, M[m].p, 'Take the ammunition', () => { this.take(m); g.player.give('pistol', 16); if (g.player.own.carbine) g.player.give('carbine', 30); g.audio.play('pick', { vol: .5 }); }, { obj: o }); }
    for (const [m, d] of [['doc_evac', 'evac'], ['doc_log', 'log'], ['doc_dir', 'directive'], ['doc_union', 'union'], ['doc_note', 'note'], ['doc_q', 'quen']]) add(m, M[m].p, 'Read: ' + DOCS[d].title.toLowerCase(), () => this.read(d), { doc: d, r: 2.1 });
    this.lever = prop('lever', 'breaker'); add('breaker', M.breaker.p, 'Throw the main breaker', () => this.power(), { hold: 1.1, if: () => !this.flags.power });
    this.reels = [-.15, .15].map(x => { const o = prop('reel', 'deck', .02); o.position.x += x; return o; }); add('deck', M.deck.p, 'Play the recording', () => this.tape(), { if: () => this.stage === 'tape' && !this.flags.tape, r: 2.2 });
    const ch = (k, m, h) => add('ch' + k, M[m].p, CHOICES[k].label, () => this.end(k), { hold: 1.6, r: 2.0, choice: k, if: () => this.stage === 'choice' && this.flags.open && !this.over, no: h }); ch('A', 'tx'); ch('B', 'stove'); ch('C', 'mic', () => this.g.enemies.kills > MERCY ? CHOICES.C.lockForce : !this.docs.includes('union') ? CHOICES.C.lockProof : null);
  }
  take(id) { this.flags['took_' + id] = true; const i = this.items.find(q => q.id === id); if (i.obj) i.obj.visible = false; }
  read(d) { const g = this.g; g.audio.play('paper', { vol: .6 }); g.ui.doc(d); g.freeze('doc'); if (!this.docs.includes(d)) { this.docs.push(d); this.after = () => { if (DOCS[d].line.length) this.tell(...DOCS[d].line); if (d === 'log') { this.flags.code = true; if (this.stage === 'log') this.go('comms'); } }; } }
  closed() { const f = this.after; this.after = null; f?.(); }
  /** Everything the player could act on this instant. */
  usable() {
    const g = this.g, P = g.player, out = []; for (const i of this.items) if (!this.flags['took_' + i.id] && (!i.if || i.if())) out.push({ p: i.p, label: i.label, hold: i.hold, r: i.r, no: i.no?.(), on: i.on, id: i.id, mark: true });
    for (const d of g.world.level.doors) { const p = V(d.c[0], d.c[1] + 1.05, d.c[2]); let no = null, label = d.open ? 'Close' : 'Open', on = () => g.openDoor(d, P.p); if (d.open) { p.set(d.p[0] + Math.cos(d.yaw + d.target) * d.w * .6, p.y, d.p[2] - Math.sin(d.yaw + d.target) * d.w * .6); } if (d.box.locked) { if (d.lock === 'power') no = 'No power to the maglock'; else if (d.lock === 'code') { label = 'Use the keypad'; no = this.flags.power ? null : 'The keypad is dead'; on = () => { g.ui.pad('0417', () => { d.box.locked = false; g.openDoor(d, P.p); this.once('commsOpen', () => { this.go('tape'); this.save('tape'); }); }); g.freeze('pad'); if (!this.flags.code) g.ui.toast('Someone will have written the code down.', 4); }; } else no = 'Locked from the other side'; } out.push({ p, label, on, no, r: 1.75, id: 'door_' + d.id, door: d }); }
    for (const e of g.enemies.list) { if (e.down) { if (!e.looted) out.push({ p: V(e.p.x, e.p.y + .3, e.p.z), label: P.own.carbine ? 'Take rounds' : 'Take the carbine', r: 1.9, id: 'loot', on: () => { e.looted = true; if (!P.own.carbine) { P.own.carbine = true; P.ammo.carbine = 30; P.give('carbine', 15); P.select('carbine'); this.hint('swap'); } else P.give('carbine', 20); P.give('pistol', 4); g.audio.play('pick', { vol: .6 }); } }); continue; } if (e.state === 'combat') continue; const dx = P.p.x - e.p.x, dz = P.p.z - e.p.z, d = Math.hypot(dx, dz); if (d < 1.65 && Math.abs(P.p.y - e.p.y) < .8 && (dx * Math.sin(e.yaw) + dz * Math.cos(e.yaw)) / d < -.15) out.push({ p: V(e.p.x, e.p.y + 1.35, e.p.z), label: 'Put to sleep', hold: .85, r: 1.7, id: 'sleep', first: true, on: () => { e.fall(null, true); g.audio.play('cloth2', { vol: .9 }); g.audio.play('breath', { vol: .4 }); } }); }
    return out;
  }
  // ---- world state
  spawn(k) { if (this.groups.includes(k)) return; this.groups.push(k); for (const o of GROUPS[k]) this.g.enemies.spawn(o); }
  drop(...ks) { const E = this.g.enemies; for (const k of ks) { this.groups = this.groups.filter(q => q !== k); const ids = GROUPS[k].map(o => o.id); E.list = E.list.filter(e => { if (!ids.includes(e.id)) return true; e.dispose(); E.token.delete(e); return false; }); } }
  power(instant) {
    const g = this.g; this.flags.power = true; this.lever.rotation.x = -1.3; const d = g.world.level.door('main'); d.box.locked = false; if (instant) { this.pow = 1; g.world.power(1); return; }
    this.spawn('inside'); g.audio.play('breaker', { vol: .9 }); g.audio.play('start', { vol: .8, delay: .5 });
    this.run(function* () { yield 1.4; for (const [p, t] of [[.5, .07], [.05, .16], [.8, .06], [.2, .22], [1, .1], [.55, .08]]) { this.pow = p; g.world.power(p); g.audio.play('flicker', { vol: .35 }); yield t; } this.pow = 1; g.world.power(1); g.audio.play('lights', { vol: .7 }); g.audio.play('boom', { vol: .35 }); yield 1.2; const y = g.enemies.list.filter(e => !e.down && e.id[0] === 'y'); this.go('inside'); this.save('power'); if (y[0]) { this.chat = null; yield* this.say('pw2'); y[0].suspect({ x: -20, y: 0, z: 23 }, .7); y[1]?.suspect({ x: -17, y: 0, z: 14 }, .6); } yield* this.say('pw1'); });
  }
  tape() {
    const g = this.g; this.flags.tape = true; this.goal('tape', true); g.audio.play('tape_start', { vol: .7 }); this.spin = 1; this.run(function* () {
      yield 1.6; yield* this.say(['tp1', 'tp2', 'tp3']); this.spin = 0; this.go('quen'); const v = g.world.level.door('vault'); v.box.locked = false; yield .6; this.meet(); g.openDoor(v, { x: 1, z: -9 }); this.quen.h.p.hands = 'hands'; this.quen.go(5.4, -8.6, 1.0, () => { }); yield 1.2; yield* this.say('q1'); this.quen.h.p.hands = 'free'; yield* this.say(['q2', 'q3', 'q4', 'q5']); this.flags.hasTape = true; this.time = NIGHT; g.audio.play('tape_start', { vol: .3 }); this.quen.looking = null; this.leave();
      this.go('tunnel'); this.save('tunnel'); yield* this.say('pa1'); this.spawn('sweep'); g.openDoor(g.world.level.door('main'), { x: 0, z: 9 }); this.hint('time'); yield* this.say('pe1');
    });
  }
  meet() { this.quen = new Actor(this.g, 'quennell', { id: 'quen', x: 1.6, z: -9, y: .2, yaw: 90 }); this.quen.looking = this.g.player; this.cast.push(this.quen); }
  leave() { const q = this.quen, w = [[3.6, -9], [2, -9], [0, -8], [-.6, -5.95], [-2.75, -5.95], [-2.75, -7], [-2.75, -11.8], [-2.75, -27]]; q.path = w.map(([x, z]) => ({ x, z })); q.pace = 2.1; q.then = () => { this.uncast(q); this.quen = null; }; }
  uncast(a) { a.dispose(); this.cast = this.cast.filter(q => q !== a); }
  hutCast() { if (this.quen) this.uncast(this.quen); this.quen = new Actor(this.g, 'quennell', { id: 'quen', x: 6.6, z: -112.7, y: .3, yaw: 200 }); this.quen.h.p.hands = 'console'; this.cast.push(this.quen); }
  // ---- checkpoints
  save(name) { const g = this.g; this.cp = { name, stage: this.stage, obj: this.objId, flags: { ...this.flags }, docs: [...this.docs], groups: [...this.groups], time: this.time, player: g.player.save(), enemies: g.enemies.save(), played: this.played, open: g.world.level.doors.filter(d => d.open).map(d => d.id), alarms: g.enemies.alarms, fails: this.fails }; g.store('save', this.cp); if (name !== 'start') g.ui.toast('Checkpoint', 1.6); }
  reset() {
    const g = this.g, E = g.enemies, L = g.world.level; this.co = []; this.talkT = 0; g.audio.stopVoice(); this.cast?.forEach(a => a.dispose()); this.cast = []; this.quen = this.tavik = null; E.clear(); E.kills = E.slept = E.alarms = 0; this.groups = []; this.flags = {}; this.docs = []; this.time = null; this.cine = null; this.over = false; this.truce = false; this.intro = false; this.hud = false; this.after = null; this.chat = null; this.spin = 0; this.played = 0; this.fails = 0; this.pow = 0; U.uDay.value.set(1, 1, 1); U.uGlow.value.set(0, 0, 0, 0); g.world.power(0); this.lever.rotation.x = 0; for (const i of this.items) if (i.obj) i.obj.visible = true; for (const d of L.doors) { d.open = false; d.target = d.a = d.v = 0; d.hinge.rotation.y = d.yaw; d.box.on = true; d.box.locked = !!d.lock; } g.fx.clear(); g.ui.reset(); const f = g.R.fx; f.hurt = f.dead = f.flash = 0; f.black = 0;
  }
  start() { const g = this.g, s = this.M.start; this.reset(); g.player.load({ p: [s.p[0], 0, s.p[2]], yaw: .05, hp: 100, meds: 1, own: { pistol: true, carbine: false }, ammo: { pistol: 8, carbine: 0 }, res: { pistol: 24, carbine: 0 }, cur: 'pistol', torch: false, shots: 0, hits: 0 }); this.spawn('gate'); this.spawn('yard'); this.go('approach', null); this.goal('approach', true); this.save('start'); this.prologue(); }
  prologue() { const g = this.g; this.intro = true; g.R.fx.black = 1; this.run(function* () { yield 1.2; yield* this.say(['in1', 'in2']); this.beginPlay(); yield* this.say(['in3', 'in4', 'in5']); }); }
  beginPlay() { if (!this.intro) return; this.intro = false; const g = this.g; this.run(function* () { for (let t = 0; t < 1; t += .02) { g.R.fx.black = 1 - ss(t); yield .04; } g.R.fx.black = 0; this.goal('approach'); yield 1.5; this.hint('move'); yield 9; this.hint('sprint'); }); }
  skip() { if (!this.intro) return; this.co = []; this.talkT = 0; this.g.audio.stopVoice(); this.g.ui.reset(); this.beginPlay(); }
  load(s) {
    const g = this.g, E = g.enemies, L = g.world.level; this.reset(); Object.assign(this, { cp: s, flags: { ...s.flags }, docs: [...s.docs], time: s.time === null ? null : Math.max(s.time, 210), played: s.played, fails: s.fails || 0 }); g.player.load(s.player); for (const k of s.groups) this.spawn(k); E.kills = s.enemies.kills; E.slept = s.enemies.slept; E.alarms = s.alarms || 0; for (const [id, sl, x, y, z, yaw, loot] of s.enemies.dead) { const e = E.list.find(q => q.id === id); if (e) { e.down = true; e.asleep = sl; e.p.set(x, y, z); e.yaw = yaw; e.fallT = 5; e.looted = loot; e.found = true; e.lamp = false; } }
    if (s.flags.power) this.power(true); for (const i of this.items) if (i.obj && s.flags['took_' + i.id]) i.obj.visible = false; if (s.flags.commsOpen) L.door('comms').box.locked = false; if (s.flags.hasTape) L.door('vault').box.locked = false; for (const id of s.open) { const d = L.door(id); L.setDoor(d, true); d.a = d.target; d.hinge.rotation.y = d.yaw + d.a; } this.go(s.stage, null); this.goal(s.obj); if (s.name === 'tunnel') this.spawn('sweep'); if (this.at('hut')) this.hutCast(); g.R.fx.black = 1; this.run(function* () { for (let t = 0; t < 1; t += .05) { g.R.fx.black = 1 - t; yield .03; } g.R.fx.black = 0; }); if (s.name === 'start') this.goal('approach');
  }
  fail(why) { if (this.over || this.truce) return; this.over = true; this.fails++; if (this.cp) { this.cp.fails = this.fails; this.g.store('save', this.cp); } const g = this.g; this.run(function* () { for (let t = 0; t < 1; t += .02) { g.R.fx.dead = t; yield .04; } g.failed(FAILS[why]); }); }
  // ---- stage logic
  update(dt) {
    const g = this.g, P = g.player, p = P.p, L = g.world.level, S0 = this.stage; this.talkT = Math.max(0, this.talkT - dt); this.tick(dt); if (this.spin) this.reels.forEach(r => (r.rotation.y -= dt * 2.6)); for (const a of this.cast) { if (a.looking && !a.path) { a.face(a.looking.p.x, a.looking.p.z); } a.h.talk = Math.max(0, (a.h.talk || 0) - dt); const tk = a.h.talk > 0 ? 1 : 0; a.h.p.lookP = tk * Math.sin(g.world.time * 5.1) * .035 + .02; a.move(dt); a.draw(dt); } if (!this.playing() && !this.truce) return; this.played += dt; P.armed = !this.truce && !(this.quen && S0 === 'quen'); const z = L.zoneAt(p.x, p.y, p.z), E = g.enemies, S = this.stage, near = (m, r) => Math.hypot(this.M[m].p[0] - p.x, this.M[m].p[2] - p.z) < r;
    if (S === 'approach') { if (near('cat1', 9)) this.once('ap1', () => this.tell('ap1')); if (p.z < 71) { this.go('gate'); this.save('gate'); } }
    if (S === 'gate' || S === 'approach') { if (p.z < 67) this.once('sp1', () => { this.tell('sp1'); this.run(function* () { yield 7; this.hint('gate', 7); }); }); const a = E.list.filter(e => ['g1', 'g2'].includes(e.id)); if (Math.hypot(p.x - 2.6, p.z - 45.2) < 21 && a.length === 2 && a.every(e => !e.down && e.calm)) this.once('gt', () => { this.run(function* () { for (const l of ['gt1', 'gt2', 'gt3', 'gt4']) { yield () => this.talkT <= 0; if (!a.every(e => !e.down && e.calm)) { this.chat = null; return; } this.chat = ['g1', 'g2']; yield* this.say(l, .5); } this.chat = null; }); }); if (p.z < 40.5 && Math.abs(p.x) < 34) { this.go('door'); this.save('compound'); } }
    if (E.combat) this.hint('gun'); if ((z === 'gen' || z === 'tun' || z === 'corr') && !P.torch && L.lightAt(p.x, p.y, p.z) < .03) this.hint('torch');
    if (S === 'door' && !this.flags.power && Math.hypot(p.x, p.z - 7) < 3.6) this.once('ml1', () => { this.tell('ml1'); this.go('power'); }); if ((S === 'door' || S === 'power') && z === 'gen') { if (S === 'door') this.go('power'); }
    if (S === 'inside' && (z === 'vest' || z === 'corr')) { this.go('log'); this.save('inside'); } if (this.at('log') && !this.at('tunnel') && ['mess', 'bunk', 'ops'].includes(z)) this.once('dr1', () => this.tell('dr1')); if (S === 'log' && this.flags.code) this.go('comms');
    if (S === 'inside' || this.at('log')) if (z === 'corr') { const e = E.list.find(q => q.id === 'i2' && !q.down && q.state === 'patrol'); if (e && Math.abs(p.x - 6) < 4) this.once('idle', () => { this.chat = ['i2']; this.run(function* () { yield* this.say('idle2'); this.chat = null; }); }); }
    if (S === 'tunnel') { if (z === 'tun' && p.y < -1.5) this.once('tn', () => { this.drop('gate', 'yard', 'inside', 'sweep'); this.spawn('tunnel'); this.tell('tn1'); this.save('service'); }); if (z === 'shed2' && p.y > -1) this.once('fieldUp', () => { this.spawn('field'); this.hutCast(); }); if (p.z < -59.2) { this.drop('tunnel'); this.go('hut'); this.save('field'); this.run(function* () { yield 1.2; yield* this.say('hf1'); }); } }
    if (S === 'hut' && z === 'hut') this.enterHut();
    if (this.time !== null && !this.truce) { this.time -= dt; if (this.time < 240) this.once('tm1', () => this.tell('tm1')); if (this.time < 120) this.once('tm2', () => this.tell('tm2')); if (this.time < 60 && Math.floor(this.time) !== this.lastTick) { this.lastTick = Math.floor(this.time); g.audio.play('tick', { vol: .3, wet: 0, jitter: 0 }); } if (this.time <= 0) this.fail('time'); }
  }
  enterHut() {
    const g = this.g, E = g.enemies; this.save('hut'); /* saved while still at 'hut', so loading replays this scene */ this.truce = true; this.go('choice', null); for (const e of E.list) if (!e.down) { e.set('patrol'); e.sus = 0; e.route = null; e.stop(); } E.token.clear(); this.flags.hutIn = true; this.time = Math.max(this.time ?? 90, 75); this.run(function* () {
      this.quen.h.p.hands = 'free'; this.quen.looking = g.player; yield .8; yield* this.say(['h1', 'h2']); this.tavik = new Actor(g, 'tavik', { id: 'tavik', x: 4.8, z: -106.8, y: .4, yaw: 180 }); this.cast.push(this.tavik); const d = g.world.level.door('hut'); if (!d.open) g.openDoor(d, { x: 4.8, z: -107 }); g.audio.play('creak', { pos: { x: 4.8, y: 1, z: -109.5 }, vol: .6 }); this.tavik.path = [{ x: 4.8, z: -108.6 }, { x: 4.85, z: -110.55 }]; this.tavik.pace = 1.2; this.tavik.looking = g.player; const m = E.kills <= MERCY; yield 2.4; yield* this.say(m ? ['tvK1', 'tvK2'] : ['tvB1', 'tvB2']); yield* this.say(['ch1', 'ch2']); this.flags.open = true; this.goal('choice');
    });
  }
  // ---- endings
  shot(a, b, t, fov = 48) { this.cam = { a, b, t, T: 0, fov }; }
  camera(dt) { const c = this.cam, o = this.g.world.cam; if (!c) return; c.T += dt; const k = ss(c.T / c.t) * .85 + clamp(c.T / c.t) * .15, l = i => c.a[i] + (c.b[i] - c.a[i]) * k, s = this.g.world.time; o.position.set(l(0), l(1), l(2)); o.rotation.set((l(4) + Math.sin(s * .7) * .12) * D, (l(3) + Math.sin(s * .53) * .15) * D, 0, 'YXZ'); if (o.fov !== c.fov) { o.fov = c.fov; o.updateProjectionMatrix(); } }
  *fade(to, t = .8) { const f = this.g.R.fx, a = f.black; for (let i = 1; i <= 16; i++) { f.black = a + (to - a) * i / 16; yield t / 16; } }
  dawn(k) { U.uDay.value.set(1 + 2.1 * k, 1 + 1.65 * k, 1 + 1.35 * k); U.uGlow.value.set(.55 * k, .27 * k, .11 * k, 0); }
  end(k) {
    const g = this.g, E = ENDINGS[k]; this.over = true; this.ending = k; g.player.torch = false; g.store('save', null); const prev = g.load('endings') || []; if (!prev.includes(k)) g.store('endings', [...prev, k]); g.audio.play(k === 'B' ? 'paper' : 'switch', { vol: .7 }); g.input.unlock();
    this.run(function* () {
      const f = g.R.fx, q = this.quen, t = this.tavik, put = (a, x, z, yaw) => { a.stop(); a.p.set(x, .1, z); a.yaw = a.want = yaw * D; a.looking = null; }; yield* this.fade(1, .7); this.cine = true; g.ui.show('end'); g.R.torch.intensity = 0; yield .3; g.audio.sting(k === 'B' ? 'm_night' : 'm_dawn', .8);
      const wide = [[-7, 1.7, -96, -50, 5], [-4, 2.6, -99, -58, 6]];
      if (k === 'A') { put(q, 7.0, -112.95, 180); q.h.p.hands = 'console'; put(t, 4.6, -110.9, 150); this.shot([5.5, 1.62, -111.6, -40, -6], [5.8, 1.6, -112.2, -47, -5], 15, 42); yield* this.fade(0); yield* this.say('eA1'); yield* this.say(['eA2', 'eA3']); }
      if (k === 'B') { put(q, 5.4, -112.3, -80); q.h.p.hands = 'free'; put(t, 4.8, -110.6, 120); t.h.root.visible = false; this.shot([6.2, 1.35, -110.9, 62, -14], [5.6, 1.2, -111.2, 70, -12], 14, 44); yield* this.fade(0); yield* this.say(['eB1', 'eB2', 'eB3']); }
      if (k === 'C') { put(t, 7.55, -112.95, 186); t.h.p.hands = 'console'; put(q, 5.7, -112.6, 110); q.looking = null; this.shot([5.7, 1.6, -111.4, -52, -4], [6.2, 1.62, -112.0, -62, -3], 17, 40); yield* this.fade(0); yield* this.say(['eC1', 'eC2', 'eC3', 'eC4']); }
      yield* this.fade(1, 1.1); this.dawnT = E.tone === 'dawn' ? 1 : 0; this.dawn(this.dawnT);
      const shots = k === 'B' ? [[[-7.4, 1.55, -9.2, -140, -4], [-7.0, 1.5, -8.4, -132, -5]], [[-13.8, 1.9, -8.4, -75, -6], [-12.4, 1.8, -7.8, -72, -6]], wide, [[1, 1.6, 40, 6, 6], [1, 2.4, 34, 0, 8]]] : [wide, [[15, 2.2, -99, 42, 4], [13, 2.6, -101, 38, 5]], [[1, 1.8, 42, 8, 6], [0, 3.4, 32, 0, 7]], [[2.4, 2.2, 96, 4, 6], [2.4, 4.6, 90, 2, 5]]];
      for (const c of [...this.cast]) this.uncast(c); this.quen = this.tavik = null; if (this.groups.includes('field')) this.drop('field'); for (let i = 0; i < E.cards.length; i++) { this.shot(...shots[i], 13, 50); yield .1; yield* this.fade(0, 1.2); g.ui.card(E.cards[i]); yield 8.2; g.ui.card(''); yield .6; yield* this.fade(1, .9); }
      const s = this.played, m = `${s / 60 | 0} min ${String(s % 60 | 0).padStart(2, '0')} s`, n = (g.load('endings') || []).length; f.black = 1; this.shot(...wide, 60, 50); g.ended(E.title, { A: 'You told everyone.', B: 'You told no one.', C: 'You told them together.' }[k], [['Time', m], ['Soldiers killed', g.enemies.kills], ['Put to sleep', g.enemies.slept], ['Times discovered', g.enemies.alarms], ['Evidence found', `${this.docs.length} of 6`], ['Restarts', this.fails], ['Endings seen', `${n} of 3`]]); f.black = .35;
    });
  }
}
