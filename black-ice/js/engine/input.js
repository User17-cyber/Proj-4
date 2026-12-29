/** Default controls: up to two keys or mouse buttons per action. Esc always pauses and cannot be reassigned, because browsers use it to release the mouse. */
export const KEYS = { fwd: ['KeyW', 'ArrowUp'], back: ['KeyS', 'ArrowDown'], left: ['KeyA', 'ArrowLeft'], right: ['KeyD', 'ArrowRight'], sprint: ['ShiftLeft', 'ShiftRight'], crouch: ['KeyC'], use: ['KeyE'], torch: ['KeyF'], fire: ['Mouse0'], aim: ['Mouse2'], reload: ['KeyR'], w1: ['Digit1'], w2: ['Digit2'], med: ['KeyH'], notes: ['Tab', 'KeyJ'], pause: ['KeyP'] };
const NAMES = { Mouse0: 'Left mouse', Mouse1: 'Middle mouse', Mouse2: 'Right mouse', Mouse3: 'Mouse back', Mouse4: 'Mouse forward', ArrowUp: 'Up', ArrowDown: 'Down', ArrowLeft: 'Left', ArrowRight: 'Right', ShiftLeft: 'Shift', ShiftRight: 'Right Shift', ControlLeft: 'Ctrl', ControlRight: 'Right Ctrl', AltLeft: 'Alt', AltRight: 'Right Alt', Escape: 'Esc', Backquote: '`', Minus: '-', Equal: '=', BracketLeft: '[', BracketRight: ']', Backslash: '\\', Semicolon: ';', Quote: "'", Comma: ',', Period: '.', Slash: '/', CapsLock: 'Caps Lock' };
let layout = null; navigator.keyboard?.getLayoutMap?.().then(m => { layout = m; }).catch(() => { });   // real letters on non-QWERTY keyboards, where the browser tells us
export const keyName = c => { if (!c) return 'Not set'; if (NAMES[c] && !layout?.get(c)) return NAMES[c]; const l = layout?.get(c); if (l) return l.toUpperCase(); return c.replace(/^(Key|Digit)/, '').replace(/^Numpad/, 'Num ').replace(/^Mouse(\d+)$/, (_, n) => 'Mouse ' + (+n + 1)); };
export class Input {
  constructor(el) {
    this.el = el; this.down = {}; this.hit = {}; this.dx = this.dy = 0; this.fire = this.aim = this.fired = false; this.wheel = 0; this.on = false; this.locked = false; this.sens = 1; this.invert = false; this.drag = false; this.onLock = () => { }; this.bind(null);
    addEventListener('keydown', e => {
      const a = this.map[e.code], btn = /^(Space|Enter|NumpadEnter)$/.test(e.code) && !this.on; if (btn && e.repeat) e.preventDefault(); if (!a) return;
      if (btn && e.target.closest?.('button, input, select')) return;   // on menus these keys press the focused control
      if (a !== 'pause' && (this.on || a === 'notes' && this.frozen?.()) || this.on && e.code !== 'Escape') e.preventDefault(); if (!e.repeat) this.press(a, e);
    });
    addEventListener('keyup', e => this.release(this.map[e.code])); addEventListener('blur', () => this.clear());
    addEventListener('mousemove', e => { if (this.on && (this.locked || this.drag)) { const m = 180; this.dx += Math.max(-m, Math.min(m, e.movementX)); this.dy += Math.max(-m, Math.min(m, e.movementY)); } });
    el.addEventListener('mousedown', e => { if (!this.on) return; if (e.button) e.preventDefault(); if (!this.locked && !this.nolock) { this.lock(); return; } this.drag = this.nolock; const a = this.map['Mouse' + e.button]; if (a) this.press(a, e); });
    addEventListener('mouseup', e => { if (this.on && e.button > 2) e.preventDefault(); this.release(this.map['Mouse' + e.button]); this.drag = false; }); el.addEventListener('contextmenu', e => e.preventDefault()); addEventListener('wheel', e => { if (this.on) this.wheel += Math.sign(e.deltaY); }, { passive: true });
    document.addEventListener('pointerlockchange', () => { this.locked = document.pointerLockElement === el; if (!this.locked) this.clear(); this.onLock(this.locked); });
    document.addEventListener('pointerlockerror', () => { this.nolock = true; });   // embedded pages may forbid pointer lock: fall back to drag-look
  }
  /** Takes saved controls, ignoring anything malformed; actions missing from the save keep their defaults. */
  bind(saved) {
    this.keys = {}; this.map = {}; for (const a in KEYS) { const v = Array.isArray(saved?.[a]) ? saved[a] : KEYS[a]; this.keys[a] = [0, 1].map(i => typeof v[i] === 'string' && v[i] !== 'Escape' ? v[i] : null); }
    for (const a in this.keys) for (const c of this.keys[a]) if (c) this.map[c] ??= a; this.map.Escape = 'pause'; this.clear();
  }
  /** Assigns a code (or null) to one slot. A code does one thing, so it leaves whatever held it; returns that action if it changed hands. */
  assign(action, slot, code) {
    let from = null; if (code) for (const a in this.keys) this.keys[a] = this.keys[a].map((c, i) => { if (c !== code || a === action && i === slot) return c; if (a !== action) from = a; return null; });
    this.keys[action][slot] = code; this.bind(this.keys); return from;
  }
  name(a) { return keyName(this.keys[a].find(Boolean)); }
  press(a, e) { this.down[a] = this.hit[a] = true; if (this.on && a === 'fire') this.fire = this.fired = true; if (this.on && a === 'aim') this.aim = true; this.onKey?.(a, e); }
  release(a) { if (!a) return; this.down[a] = false; if (a === 'fire') this.fire = false; if (a === 'aim') this.aim = false; }
  lock() { this.lockT = performance.now(); if (!this.el.requestPointerLock) { this.nolock = true; return; } try { const p = this.el.requestPointerLock(); p?.catch?.(e => { if (e?.name !== 'SecurityError' && e?.name !== 'NotSupportedError' && e?.name !== 'WrongDocumentError') return; this.nolock = true; }); } catch { this.nolock = true; } }
  unlock() { if (document.pointerLockElement) document.exitPointerLock(); }
  clear() { this.down = {}; this.fire = this.aim = false; this.dx = this.dy = 0; }
  take(a) { const v = this.hit[a]; this.hit[a] = false; return !!v; }
  end() { this.hit = {}; this.dx = this.dy = 0; this.wheel = 0; this.fired = false; }
}
