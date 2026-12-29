export const KEYS = { fwd: ['KeyW', 'ArrowUp'], back: ['KeyS', 'ArrowDown'], left: ['KeyA', 'ArrowLeft'], right: ['KeyD', 'ArrowRight'], sprint: ['ShiftLeft', 'ShiftRight'], crouch: ['KeyC', 'ControlLeft'], use: ['KeyE'], torch: ['KeyF'], reload: ['KeyR'], med: ['KeyH'], w1: ['Digit1'], w2: ['Digit2'], notes: ['Tab', 'KeyJ'], pause: ['Escape', 'KeyP'] };
export class Input {
  constructor(el) {
    this.el = el; this.down = {}; this.hit = {}; this.dx = this.dy = 0; this.fire = this.aim = this.fired = false; this.wheel = 0; this.on = false; this.locked = false; this.sens = 1; this.invert = false; this.drag = false; this.onLock = () => { }; const map = {}; for (const a in KEYS) for (const c of KEYS[a]) map[c] = a;
    addEventListener('keydown', e => { const a = map[e.code]; if (!a) return; if (this.on || a === 'notes') { if (a !== 'pause') e.preventDefault(); } if (!e.repeat) { this.down[a] = true; this.hit[a] = true; this.onKey?.(a, e); } });
    addEventListener('keyup', e => { const a = map[e.code]; if (a) this.down[a] = false; }); addEventListener('blur', () => this.clear());
    addEventListener('mousemove', e => { if (this.on && (this.locked || this.drag)) { const m = 180; this.dx += Math.max(-m, Math.min(m, e.movementX)); this.dy += Math.max(-m, Math.min(m, e.movementY)); } });
    el.addEventListener('mousedown', e => { if (!this.on) return; if (!this.locked && !this.nolock) { this.lock(); return; } if (e.button === 0) this.fire = this.fired = true; if (e.button === 2) { this.aim = true; this.drag = this.nolock; } if (e.button === 0 && this.nolock) this.drag = true; });
    addEventListener('mouseup', e => { if (e.button === 0) this.fire = false; if (e.button === 2) this.aim = false; this.drag = false; }); el.addEventListener('contextmenu', e => e.preventDefault()); addEventListener('wheel', e => { if (this.on) this.wheel += Math.sign(e.deltaY); }, { passive: true });
    document.addEventListener('pointerlockchange', () => { this.locked = document.pointerLockElement === el; if (!this.locked) this.clear(); this.onLock(this.locked); });
    document.addEventListener('pointerlockerror', () => { this.nolock = true; });   // embedded pages may forbid pointer lock: fall back to drag-look
  }
  lock() { this.lockT = performance.now(); if (!this.el.requestPointerLock) { this.nolock = true; return; } try { const p = this.el.requestPointerLock(); p?.catch?.(e => { if (e?.name !== 'SecurityError' && e?.name !== 'NotSupportedError' && e?.name !== 'WrongDocumentError') return; this.nolock = true; }); } catch { this.nolock = true; } }
  unlock() { if (document.pointerLockElement) document.exitPointerLock(); }
  clear() { this.down = {}; this.fire = this.aim = false; this.dx = this.dy = 0; }
  take(a) { const v = this.hit[a]; this.hit[a] = false; return !!v; }
  end() { this.hit = {}; this.dx = this.dy = 0; this.wheel = 0; this.fired = false; }
}
