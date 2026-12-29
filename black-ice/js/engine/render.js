// Frame: scene + ambient occlusion (N8AO) -> bloom chain -> exposure, film curve, grade.
import * as THREE from 'three';
import { FullScreenQuad } from 'three/examples/jsm/postprocessing/Pass.js';
import { N8AOPass } from 'n8ao';

export const QUALITY = {
  low: { scale: .75, msaa: 0, ao: false, shadow: 0, snow: 5000, bloom: 3, near: 14, far: 80 },
  medium: { scale: 1, msaa: 2, ao: 'Low', half: true, shadow: 1024, snow: 9000, bloom: 5, near: 20, far: 100 },
  high: { scale: 1, msaa: 4, ao: 'Medium', half: true, shadow: 2048, snow: 14000, bloom: 6, near: 28, far: 120 },
  ultra: { scale: 1.25, msaa: 4, ao: 'High', half: false, shadow: 2048, snow: 14000, bloom: 6, near: 40, far: 140 },
};
const VS = 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0., 1.); }';
const pass = (fs, u) => new FullScreenQuad(new THREE.ShaderMaterial({ vertexShader: VS, fragmentShader: 'varying vec2 vUv;' + fs, uniforms: u, depthTest: false, depthWrite: false }));

export class Renderer {
  constructor(canvas, scene, q = 'high') {
    const r = this.r = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance', stencil: false }); r.toneMapping = THREE.NoToneMapping; r.outputColorSpace = THREE.LinearSRGBColorSpace; r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFShadowMap; r.info.autoReset = false;
    this.scene = scene; this.cam = new THREE.PerspectiveCamera(74, 1, .045, 420); this.exp = 1.6; this.fx = { hurt: 0, black: 1, dead: 0, dawn: 0, cold: 1, ads: 0, flash: 0 };
    // player's torch: the one shadow-casting light
    const t = this.torch = new THREE.SpotLight(0xffe6c0, 0, 36, .60, .8, 1.6); t.shadow.bias = -.0004; t.shadow.normalBias = .02; t.shadow.camera.near = .12; t.map = this.cookie(); scene.add(t, t.target); this.muzzle = new THREE.PointLight(0xffb060, 0, 16, 1.6); scene.add(this.muzzle);
    this.lamps = [0, 1].map(() => { const l = new THREE.SpotLight(0xfff0d0, 0, 26, .36, .8, 1.7); l.map = null; scene.add(l, l.target); return l; });
    this.bright = pass('uniform sampler2D t; uniform vec2 px; uniform float uE; void main(){ vec3 c = vec3(0.); for (int i = 0; i < 4; i++) { vec2 o = vec2(i < 2 ? -1. : 1., (i == 0 || i == 2) ? -1. : 1.) * px; vec3 s = min(texture2D(t, vUv + o).rgb, 40.); c += s; } c *= .25 * uE; float l = max(c.r, max(c.g, c.b)); gl_FragColor = vec4(c * smoothstep(.8, 2.6, l) / uE, 1.); }', { t: { value: null }, px: { value: new THREE.Vector2() }, uE: { value: 1 } });
    this.down = pass('uniform sampler2D t; uniform vec2 px; void main(){ vec3 c = texture2D(t, vUv).rgb * 4.; for (int i = 0; i < 4; i++) c += texture2D(t, vUv + vec2(i < 2 ? -1. : 1., (i == 0 || i == 2) ? -1. : 1.) * px).rgb; gl_FragColor = vec4(c / 8., 1.); }', { t: { value: null }, px: { value: new THREE.Vector2() } });
    this.up = pass('uniform sampler2D t, b; uniform vec2 px; void main(){ vec3 c = vec3(0.); for (int i = -1; i <= 1; i++) for (int j = -1; j <= 1; j++) c += texture2D(t, vUv + vec2(float(i), float(j)) * px).rgb * (i == 0 ? 2. : 1.) * (j == 0 ? 2. : 1.); gl_FragColor = vec4(c / 16. * .85 + texture2D(b, vUv).rgb, 1.); }', { t: { value: null }, b: { value: null }, px: { value: new THREE.Vector2() } });
    this.grade = pass(/* glsl */`uniform sampler2D t, b; uniform float uE, uT, uHurt, uBlack, uDead, uCold, uBloom, uFlash, uGrain, uGamma, uAds; uniform vec2 uR;
      vec3 agx(vec3 v){ mat3 m = mat3(.842479062253094, .0423282422610123, .0423756549057051, .0784335999999992, .878468636469772, .0784336, .0792237451477643, .0791661274605434, .879142973793104); v = m * v; v = clamp(log2(max(v, 1e-8)), -11.6, 3.6); v = (v + 11.6) / 15.2; vec3 x2 = v * v, x4 = x2 * x2; return 15.5 * x4 * x2 - 40.14 * x4 * v + 31.96 * x4 - 6.868 * x2 * v + .4298 * x2 + .1191 * v - .00232; }
      vec3 agxEnd(vec3 v){ mat3 m = mat3(1.19687900512017, -.0528968517574562, -.0529716355144438, -.0980208811401368, 1.15190312990417, -.0980434501171241, -.0990297440797205, -.0989611768448433, 1.15107367264116); return pow(clamp(m * v, 0., 1.), vec3(2.2)); }
      float h(vec2 p){ vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
      void main(){ vec2 c = vUv - .5; float r2 = dot(c * vec2(uR.x / uR.y * .75, 1.), c * vec2(uR.x / uR.y * .75, 1.)); vec2 ca = c * r2 * (.0035 + .012 * uHurt); vec3 col = vec3(texture2D(t, vUv + ca).r, texture2D(t, vUv).g, texture2D(t, vUv - ca).b);
        if (uDead > .01) { vec3 s = vec3(0.); for (int i = 0; i < 8; i++) { float a = float(i) * .785; s += texture2D(t, vUv + vec2(cos(a), sin(a)) * .006 * uDead).rgb; } col = mix(col, s / 8., uDead); }
        col += texture2D(b, vUv).rgb * uBloom; col *= uE * (1. + uFlash); col *= mix(1., .55, smoothstep(.08, .62, r2 * (1. + uAds * .5)));
        float hu = uHurt * smoothstep(.05, .5, r2); col = mix(col, vec3(dot(col, vec3(.3, .5, .2))) * vec3(1.1, .35, .28) * .5, hu * .85);
        vec3 a = agx(col); float l = dot(a, vec3(.2126, .7152, .0722)); a = pow(max(a, 0.), vec3(1.10)); a = l + (a - l) * mix(1.16, .45, uDead); a *= mix(vec3(1.03, 1.0, .965), vec3(.965, 1., 1.035), uCold);
        a = agxEnd(a); float g = h(vUv * uR + fract(uT) * 71.) + h(vUv * uR + fract(uT * 1.3) * 131.) - 1.; vec3 o = pow(a, vec3(1. / (2.2 * uGamma))); o += g * uGrain * (.35 + .65 * (1. - l)); gl_FragColor = vec4(o * (1. - uBlack), 1.); }`,
      { t: { value: null }, b: { value: null }, uE: { value: 1 }, uT: { value: 0 }, uHurt: { value: 0 }, uBlack: { value: 0 }, uDead: { value: 0 }, uCold: { value: 1 }, uBloom: { value: .16 }, uFlash: { value: 0 }, uGrain: { value: .028 }, uGamma: { value: 1 }, uAds: { value: 0 }, uR: { value: new THREE.Vector2(1, 1) } });
    this.gamma = 1; this.setQuality(q);
  }
  cookie() { const c = document.createElement('canvas'); c.width = c.height = 256; const x = c.getContext('2d'); const g = x.createRadialGradient(128, 128, 0, 128, 128, 128); g.addColorStop(0, '#fff'); g.addColorStop(.16, '#f6f0e6'); g.addColorStop(.27, '#aaa59a'); g.addColorStop(.33, '#aea89c'); g.addColorStop(.46, '#807b72'); g.addColorStop(.85, '#4b4843'); g.addColorStop(1, '#000'); x.fillStyle = g; x.fillRect(0, 0, 256, 256); x.globalAlpha = .05; x.strokeStyle = '#000'; for (let i = 0; i < 7; i++) { x.beginPath(); x.arc(128 + i, 128 - i * .6, 22 + i * 11, 0, 7); x.stroke(); } const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t; }
  setQuality(q) {
    this.qn = q; const Q = this.q = QUALITY[q] || QUALITY.high; this.torch.castShadow = !!Q.shadow; if (Q.shadow) { this.torch.shadow.mapSize.set(Q.shadow, Q.shadow); this.torch.shadow.map?.dispose(); this.torch.shadow.map = null; }
    this.ao?.dispose?.(); this.ao = null; this.main?.dispose(); this.main = null;
    if (Q.ao) { const a = this.ao = new N8AOPass(this.scene, this.cam, 4, 4); a.autoDetectTransparency = false; a.configuration.transparencyAware = false; a.configuration.halfRes = !!Q.half; a.setQualityMode(Q.ao); Object.assign(a.configuration, { aoRadius: .85, distanceFalloff: .6, intensity: 2.6, gammaCorrection: false }); a.configuration.color = new THREE.Color(0, 0, 0); a.beautyRenderTarget.samples = Q.msaa; }
    this.w = 0; this.resize();
  }
  resize() {
    const w = innerWidth, h = innerHeight, d = Math.min(devicePixelRatio || 1, 1.5) * this.q.scale * (this.resScale || 1), W = Math.max(2, Math.round(w * d)), H = Math.max(2, Math.round(h * d)); if (W === this.w && H === this.h) return; this.w = W; this.h = H;
    this.r.setPixelRatio(1); this.r.setSize(W, H, false); this.cam.aspect = W / H; this.cam.updateProjectionMatrix(); const o = { type: THREE.HalfFloatType, depthBuffer: false };
    this.main?.dispose(); this.main = new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType, samples: this.ao ? 0 : this.q.msaa, depthBuffer: !this.ao }); this.ao?.setSize(W, H); this.mips?.forEach(m => { m.d.dispose(); m.u.dispose(); }); this.mips = []; for (let i = 0, a = W, b = H; i < this.q.bloom; i++) { a = Math.max(2, a >> 1); b = Math.max(2, b >> 1); this.mips.push({ d: new THREE.WebGLRenderTarget(a, b, o), u: new THREE.WebGLRenderTarget(a, b, o), a, b }); }
    this.grade.material.uniforms.uR.value.set(W, H);
  }
  run(q, target, u) { const m = q.material.uniforms; for (const k in u) m[k].value = u[k]; this.r.setRenderTarget(target); q.render(this.r); }
  render(time) {
    const r = this.r; r.info.reset(); if (this.ao) { this.ao.renderToScreen = false; this.ao.render(r, this.main, null, 0, false); } else { r.setRenderTarget(this.main); r.render(this.scene, this.cam); }
    const M = this.mips; this.bright.material.uniforms.px.value.set(.5 / M[0].a, .5 / M[0].b); this.run(this.bright, M[0].d, { t: this.main.texture, uE: this.exp }); for (let i = 1; i < M.length; i++) { this.down.material.uniforms.px.value.set(.5 / M[i].a, .5 / M[i].b); this.run(this.down, M[i].d, { t: M[i - 1].d.texture }); }
    let src = M[M.length - 1].d; for (let i = M.length - 2; i >= 0; i--) { this.up.material.uniforms.px.value.set(1 / M[i + 1].a, 1 / M[i + 1].b); this.run(this.up, M[i].u, { t: src.texture, b: M[i].d.texture }); src = M[i].u; }
    const f = this.fx; this.run(this.grade, null, { t: this.main.texture, b: src.texture, uE: this.exp, uT: time, uHurt: f.hurt, uBlack: f.black, uDead: f.dead, uCold: f.cold, uFlash: f.flash, uGamma: this.gamma, uAds: f.ads });
  }
}
