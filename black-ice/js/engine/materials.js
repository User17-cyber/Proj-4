// Surface shading. Everything static takes its diffuse light from two baked layers: `base` (sky, battery lamps, fires)
// and `mains` (fluorescents, tungsten, floodlights), the second multiplied by a live power level. Anything that moves
// takes the same two layers from baked ambient cubes. Real-time lights are only the ones that need to move.
import * as THREE from 'three';
import { tex } from './assets.js';

export const U = {   // shared by reference with every material
  uTime: { value: 0 }, uPow: { value: 0 }, uDay: { value: new THREE.Vector3(1, 1, 1) }, uFogE: { value: new THREE.Vector4(.05, .07, .10, .017) }, uFogI: { value: new THREE.Vector4(.02, .018, .016, .004) },
  uSkyA: { value: new THREE.Vector3(.052, .071, .103) }, uSkyB: { value: new THREE.Vector3(.066, .080, .104) }, uGlow: { value: new THREE.Vector4(0, 0, 0, 0) }, uNoise: { value: null }, uFrost: { value: null }, uWet: { value: 1 }, uSnowTex: { value: null }, uSnowNor: { value: null },
};
const SKY = /* glsl */`
uniform vec3 uSkyA, uSkyB; uniform vec4 uGlow;
vec3 skyCol(vec3 d){ float u = clamp(d.y, -.2, 1.); vec3 c = mix(uSkyB, uSkyA, smoothstep(-.05, .55, u)); float e = max(dot(normalize(vec3(d.x, 0., d.z) + 1e-4), normalize(vec3(.75, 0., -.66))), 0.); return c * (.86 + .22 * e) + uGlow.rgb * pow(e, 3.) * (1. - smoothstep(-.05, .75, u)); }`;
const FOG_PARS = /* glsl */`
uniform vec4 uFogE, uFogI; uniform float uTime; ${SKY}
vec3 applyFog(vec3 col, vec3 wp, float inside){
  vec3 v = wp - cameraPosition; float d = length(v); vec3 dir = v / max(d, 1e-3);
  if (inside > .5) { float f = 1. - exp(-d * uFogI.w); return mix(col, uFogI.rgb, f); }
  float h = clamp(1.35 - max(wp.y, cameraPosition.y) * .045, .25, 1.35); float drift = .85 + .3 * sin(wp.x * .06 + uTime * .5) * sin(wp.z * .05 - uTime * .37);
  float f = 1. - exp(-pow(d * uFogE.w * h * drift, 1.12)); return mix(col, skyCol(dir), f);
}`;
export const SkyGLSL = SKY, FogGLSL = FOG_PARS;

const VARY = `varying vec3 vWP; varying vec3 vWN;`;
const LMGLSL = /* glsl */`
uniform sampler2D uLA, uLB; uniform vec2 uLS; uniform float uPow; uniform vec3 uDay; uniform float uZL; varying vec2 vLm;
vec3 bakedLight(){ return texture2D(uLA, vLm).rgb * uLS.x * DAYMUL + texture2D(uLB, vLm).rgb * uLS.y * uPow; }`;
const MAPS = body => /* glsl */`
#if defined( RE_IndirectDiffuse )
  ${body}
  irradiance += baked * PI;
#endif
#if defined( USE_ENVMAP ) && defined( RE_IndirectSpecular )
  float occl = clamp(dot(baked, vec3(.3333)) / max(uZL, 1e-4), 0., 1.);
  radiance += getIBLRadiance( geometryViewDir, geometryNormal, material.roughness ) * mix(.12, 1., occl);
#endif`;

function patch(m, key, { vs = '', vsMain = '', fs = '', map = '', rough = '', normal = '', maps, inside, uniforms }) {
  m.fog = false; m.toneMapped = false;
  m.onBeforeCompile = s => {
    Object.assign(s.uniforms, uniforms, U);
    s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\n${VARY}\n${vs}`)
      .replace('#include <project_vertex>', /* glsl */`#include <project_vertex>
        { vec4 wp4 = vec4(transformed, 1.); vec3 on = normalize(objectNormal);
          #ifdef USE_INSTANCING
            wp4 = instanceMatrix * wp4; on = mat3(instanceMatrix) * on;
          #endif
          vWP = (modelMatrix * wp4).xyz; vWN = normalize(mat3(modelMatrix) * on); } ${vsMain}`);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\n${VARY}\nuniform sampler2D uNoise;\n${FOG_PARS}\n${fs}`)
      .replace('#include <map_fragment>', `#include <map_fragment>\n${map}`).replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>\n${rough}`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>\n${normal}\nif (!(dot(normal, normal) > .25)) normal = vec3(0., 0., 1.);`).replace('#include <lights_fragment_maps>', maps || '#include <lights_fragment_maps>')
      .replace('#include <fog_fragment>', `gl_FragColor.rgb = applyFog(min(gl_FragColor.rgb, vec3(24.)), vWP, ${inside ? '1.' : '0.'});`);
  };
  m.customProgramCacheKey = () => key; return m;
}

const S = new Set(['snow', 'rock0', 'rock1', 'rock2']);
const texSet = {};
function maps(t) { return texSet[t] ??= { map: tex(`tex/${t}_c.webp`, { srgb: true }), normalMap: tex(`tex/${t}_n.webp`), roughnessMap: NO_R.has(t) ? null : tex(`tex/${t}_r.webp`) }; }
const NO_R = new Set(['bark', 'needles', 'rock0', 'rock1', 'rock2']);
const flat = {};
export const atlasTex = () => ({ prints: tex('tex/prints_c.webp', { srgb: true, aniso: 16 }), screens: tex('tex/screens.webp', { srgb: true, aniso: 4 }), chain: tex('tex/chain.webp', { srgb: true, aniso: 16 }) });

/** Material for static level geometry. zone = {env, lum} */
export function levelMaterial(name, d, lm, ext, env) {
  const at = atlasTex(), print = d.flag === 'print', screen = d.flag === 'screen', chain = d.flag === 'chain', rock = name.startsWith('rock');
  if (d.flag === 'emit') return emitMaterial(d, ext);
  const p = { color: new THREE.Color(...(print || screen ? [1, 1, 1] : d.c)), envMap: env.tex, roughness: d.r ?? 1, metalness: 1 };
  if (print) Object.assign(p, { map: at.prints, roughness: .78 * (d.r ?? 1), metalness: 0 });
  else if (screen) Object.assign(p, { map: at.screens, roughness: .16, metalness: 0 });
  else if (chain) Object.assign(p, { map: at.chain, alphaTest: .5, side: THREE.DoubleSide, roughness: .6, metalness: .8 });
  else { const s = maps(d.t); Object.assign(p, { map: s.map, normalMap: s.normalMap, normalScale: new THREE.Vector2(.9, .9) }); if (s.roughnessMap) Object.assign(p, { roughnessMap: s.roughnessMap, metalnessMap: s.roughnessMap }); else Object.assign(p, { roughness: .92, metalness: 0 }); if (d.m !== undefined) p.metalness = d.m; }
  const m = new THREE.MeshStandardMaterial(p), snowy = ext && !S.has(name) && !chain && !print, wet = name === 'floor_wet', flagsnow = name === 'snow';
  const uniforms = { uLA: { value: lm.a }, uLB: { value: lm.b }, uLS: { value: new THREE.Vector2(...lm.scale) }, uZL: env.lum, uSnowTex: U.uSnowTex };
  const scr = screen ? (d.power === 'base' ? '1.' : 'smoothstep(.5, 1., uPow)') : null;
  return patch(m, `lv|${ext}|${snowy}|${print}|${scr}|${chain}|${wet}|${flagsnow}|${rock}`, {
    uniforms, inside: !ext, vs: 'attribute vec2 lmuv; varying vec2 vLm;', vsMain: 'vLm = lmuv;', fs: LMGLSL.replace('DAYMUL', ext ? 'uDay' : 'mix(vec3(1.), uDay, .35)') + 'uniform sampler2D uSnowTex; float gSnow = 0.;',
    map: (print || screen || chain ? '' : /* glsl */`
      { vec3 a = abs(vWN); vec2 q = a.y > .6 ? vWP.xz : (a.x > a.z ? vWP.zy : vWP.xy); vec4 n = texture2D(uNoise, q * .13), n2 = texture2D(uNoise, q * .47 + .31);
        diffuseColor.rgb *= mix(.80, 1.16, n.r) * mix(.92, 1.06, n2.r);
        ${ext ? '' : `float foot = exp(-max(vWP.y - ${wet ? '-3.0' : '.15'}, 0.) * 7.) * (1. - a.y); diffuseColor.rgb *= 1. - .45 * foot * (.4 + n2.g); diffuseColor.rgb = mix(diffuseColor.rgb, diffuseColor.rgb * vec3(.62, .52, .40), smoothstep(.55, .9, n.b * (1. - a.y)) * .55);`}
        ${ext && !flagsnow && !rock ? 'diffuseColor.rgb = mix(diffuseColor.rgb, diffuseColor.rgb * vec3(.55, .46, .38), smoothstep(.5, .85, n.b) * .5 * (1. - a.y));' : ''} }`) +
      (snowy || rock ? /* glsl */`
      { bool roofed = vWP.x > 20.6 && vWP.x < 31.4 && vWP.z > 20.4 && vWP.z < 29.8; float n = texture2D(uNoise, vWP.xz * .8 + vWP.y * .3).r, n2 = texture2D(uNoise, (vWP.xz + vWP.yy) * .21).r;
        gSnow = roofed ? 0. : smoothstep(.62, .86, vWN.y + (n - .5) * .5 + (n2 - .5) * .35) + .55 * smoothstep(.62, .95, n * .7 + n2 * .5 - abs(vWN.y) * .2) * max(vWN.x * .5 - vWN.z * .3 + .25, 0.); gSnow = clamp(gSnow, 0., 1.);
        diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.80, .85, .90) * (.86 + .2 * n), gSnow); }` : ''),
    rough: (wet ? 'roughnessFactor = mix(roughnessFactor, .07, smoothstep(.46, .66, texture2D(uNoise, vWP.xz * .11).r));' : '') + (snowy || rock ? 'roughnessFactor = mix(roughnessFactor, .82, gSnow);' : '') + (name === 'slab' || name === 'lino' ? 'roughnessFactor *= mix(.62, 1.15, texture2D(uNoise, vWP.xz * .17).r);' : ''),
    normal: (wet ? '{ float p = smoothstep(.46, .66, texture2D(uNoise, vWP.xz * .11).r); normal = normalize(mix(normal, normalize(vNormal), p * .95)); }' : '') + (snowy || rock ? 'normal = normalize(mix(normal, normalize(vNormal), gSnow * .7));' : ''),
    maps: MAPS('vec3 baked = bakedLight();' + (scr ? ` { vec2 suv = fract(vMapUv * vec2(4., 2.)); float scan = .88 + .12 * sin(vMapUv.y * 1500. + uTime * 7.); totalEmissiveRadiance += diffuseColor.rgb * ${scr} * 2.6 * scan * (.96 + .04 * sin(uTime * 93.)); material.diffuseColor *= .12; material.diffuseContribution *= .12; }` : '')),
  });
}
export function emitMaterial(d, ext) {
  const base = d.power === 'base', m = new THREE.ShaderMaterial({ uniforms: { ...U, uC: { value: new THREE.Vector3(...d.c).multiplyScalar(d.e) }, uOff: { value: new THREE.Vector3(...d.c).multiplyScalar(.03) } },
    vertexShader: `varying vec3 vWP; varying vec3 vN2; void main(){ vec4 w = modelMatrix * vec4(position, 1.); vWP = w.xyz; vN2 = normalize(normalMatrix * normal); gl_Position = projectionMatrix * viewMatrix * w; }`,
    fragmentShader: `varying vec3 vWP; varying vec3 vN2; uniform vec3 uC, uOff; uniform float uPow; ${FOG_PARS} void main(){ float p = ${base ? '(.94 + .06 * sin(uTime * 9. + vWP.x * 7.))' : 'uPow'}; vec3 c = mix(uOff, uC * (.55 + .45 * abs(vN2.z)), p); gl_FragColor = vec4(applyFog(c, vWP, ${ext ? '0.' : '1.'}), 1.); }` });
  return m;
}

/** Terrain: three scanned surfaces blended by a splat map, plus old tracks. */
export function terrainMaterial(lm, env, rect) {
  const s = maps('snow'), p = maps('snowpack'), l = maps('slush'), m = new THREE.MeshStandardMaterial({ map: s.map, normalMap: s.normalMap, roughness: 1, metalness: 0, envMap: env.tex });
  return patch(m, 'terrain', { inside: false, vs: 'varying vec2 vLm; uniform vec4 uRect;', vsMain: 'vLm = vec2((vWP.x - uRect.x) / uRect.z, (uRect.y - vWP.z) / uRect.w);',
    uniforms: { uLA: { value: lm.a }, uLB: { value: lm.b }, uLS: { value: new THREE.Vector2(...lm.scale) }, uZL: env.lum, uRect: { value: rect }, uSplat: { value: tex('tex/splat.webp', { repeat: false }) }, uP: { value: p.map }, uPn: { value: p.normalMap }, uL: { value: l.map }, uLn: { value: l.normalMap }, uLr: { value: l.roughnessMap } },
    fs: LMGLSL.replace('DAYMUL', 'uDay') + 'uniform sampler2D uSplat, uP, uPn, uL, uLn, uLr; vec3 gW; float gFoot;',
    map: /* glsl */`
      vec2 wuv = vWP.xz; vec3 sp = texture2D(uSplat, vLm).rgb; float n1 = texture2D(uNoise, wuv * .31).r, n0 = texture2D(uNoise, wuv * .043).r;
      vec3 cs = texture2D(map, wuv / 2.6).rgb, cp = texture2D(uP, wuv / 2.2).rgb, cl = texture2D(uL, wuv / 2.0, 1.2).rgb;
      cs = mix(cs, texture2D(map, wuv.yx / 7.3 + .37).rgb, .45); float a = smoothstep(.25, .75, sp.r + (n1 - .5) * .6), b = smoothstep(.30, .95, sp.g + (n1 - .5) * .7) * .82; gW = vec3((1. - a) * (1. - b), a * (1. - b), b); gFoot = sp.b * (1. - b);
      cs = mix(vec3(dot(cs, vec3(.333))), cs, .6) * vec3(1.02, 1.05, 1.1); diffuseColor.rgb = clamp(cs * gW.x + cp * gW.y * 1.05 + cl * gW.z, 0., .93) * mix(.86, 1.08, n0) * (1. - .34 * smoothstep(.2, .8, gFoot));`,
    rough: 'roughnessFactor = gW.x * .86 + gW.y * .72 + gW.z * max(texture2D(uLr, vWP.xz / 2.0).g, .42);',
    normal: /* glsl */`{ vec2 w = vWP.xz; vec3 a = texture2D(normalMap, w / 2.6).xyz * 2. - 1., b = texture2D(uPn, w / 2.2).xyz * 2. - 1., c = texture2D(uLn, w / 2.0).xyz * 2. - 1.; vec2 t = a.xy * gW.x * .8 + b.xy * gW.y + c.xy * gW.z * 1.2;
      float e = .0009; float fx = texture2D(uSplat, vLm + vec2(e, 0.)).b - texture2D(uSplat, vLm - vec2(e, 0.)).b, fz = texture2D(uSplat, vLm - vec2(0., e * .5)).b - texture2D(uSplat, vLm + vec2(0., e * .5)).b; t += vec2(fx, fz) * 1.1;
      vec3 wn = normalize(vWN + vec3(t.x, 0., -t.y)); normal = normalize((viewMatrix * vec4(wn, 0.)).xyz); }`,
    maps: MAPS(/* glsl */`vec3 baked = bakedLight();
      { float g = texture2D(uNoise, vWP.xz * 9.).r * texture2D(uNoise, vWP.xz * 13.7 + geometryViewDir.xy * .6).r; float sp2 = smoothstep(.52, .60, g) * gW.x * (1. - smoothstep(3., 22., length(vViewPosition))); totalEmissiveRadiance += baked * sp2 * 2.2; }`) });
}

/** Moving things: baked ambient cubes for diffuse, zone reflections for specular. probe = {a:Float32Array(18), b:Float32Array(18)} */
const PROBE = /* glsl */`uniform vec3 uPA[6], uPB[6]; uniform float uPow, uZL; uniform vec3 uDay;
vec3 cube(vec3 c[6], vec3 n){ vec3 q = n * n; return q.x * (n.x > 0. ? c[0] : c[1]) + q.y * (n.y > 0. ? c[4] : c[5]) + q.z * (n.z > 0. ? c[3] : c[2]); }`;
export function actorMaterial({ t, c = [1, 1, 1], rough = 1, metal, map, scale = 1, probe, env, skin = false, hair = false, eye = false, quilt = 0, snow = 0, fur = false, side, nscale = 1, emissive }) {
  const s = t ? maps(t) : {}, p = { color: new THREE.Color(...c), envMap: env.tex, roughness: rough, metalness: metal ?? (t ? 1 : 0) };
  if (map) { p.map = tex(map, { srgb: true, repeat: false }); if (skin) p.normalMap = null; } else if (t) Object.assign(p, { map: s.map, normalMap: s.normalMap, roughnessMap: s.roughnessMap, metalnessMap: s.roughnessMap, normalScale: new THREE.Vector2(nscale, nscale) });
  if (hair) Object.assign(p, { alphaTest: .42, side: THREE.DoubleSide }); if (side) p.side = side;
  const m = new THREE.MeshStandardMaterial(p), u = m.userData.u = { uPA: { value: probe.a }, uPB: { value: probe.b }, uZL: env.lum, uIn: { value: 0 }, uDust: { value: snow } };
  patch(m, `ac|${quilt}|${skin}|${hair}|${eye}|${fur}|${!!snow}`, { uniforms: u, inside: false, vs: skin || !m.userData ? '' : 'attribute float ao; varying float vAo;', vsMain: skin ? '' : 'vAo = AOATTR;', fs: PROBE + 'uniform float uIn, uDust; ' + (skin ? '' : 'varying float vAo;'),
    map: (quilt ? `{ float q = abs(fract(vMapUv.x * ${quilt.toFixed(1)}) - .5) * 2.; diffuseColor.rgb *= 1. - .42 * smoothstep(.80, 1., q); diffuseColor.rgb *= .82 + .3 * texture2D(uNoise, vMapUv * .35).r; }` : '') + (fur ? '{ vec4 n = texture2D(uNoise, vMapUv * vec2(1.6, .7)); diffuseColor.rgb *= .45 + 1.1 * n.r; }' : '') + (skin ? '' : 'diffuseColor.rgb *= vAo;') + (snow ? '{ float n = texture2D(uNoise, vMapUv * .9).r; float d = smoothstep(.45, 1., vWN.y + (n - .5) * .9) * uDust; diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.72, .77, .82), d * .85); }' : ''),
    normal: quilt ? `{ float x = fract(vMapUv.x * ${quilt.toFixed(1)}) - .5; float k = sign(x) * smoothstep(.22, .5, abs(x)); vec3 tx = normalize(dFdx(vWP) * dFdy(vMapUv.y) - dFdy(vWP) * dFdx(vMapUv.y)); normal = normalize(normal + (viewMatrix * vec4(tx, 0.)).xyz * k * .55); }` : '',
    maps: MAPS('vec3 wn = inverseTransformDirection(geometryNormal, viewMatrix); vec3 baked = cube(uPA, wn) * uDay + cube(uPB, wn) * uPow;' + (skin ? 'baked += (cube(uPA, -wn) + cube(uPB, -wn) * uPow) * vec3(.16, .05, .03);' : '') + (emissive ? `totalEmissiveRadiance += vec3(${emissive.map(x => x.toFixed(2)).join(',')});` : '')) });
  const o = m.onBeforeCompile; m.onBeforeCompile = (sh, r) => { o(sh, r); sh.vertexShader = sh.vertexShader.replace('AOATTR', 'ao'); sh.fragmentShader = sh.fragmentShader.replace('vec3(24.)), vWP, 0.)', 'vec3(24.)), vWP, uIn)'); };
  return m;
}
/** Trees: open sky light, own shade towards the trunk, snow on the tops. */
export function treeMaterial(kind, env) {
  const s = maps(kind), n = kind === 'needles', m = new THREE.MeshStandardMaterial({ map: s.map, normalMap: s.normalMap, roughness: .95, metalness: 0, envMap: env.tex, ...(n ? { alphaTest: .4, side: THREE.DoubleSide } : {}) });
  return patch(m, 'tree' + kind, { inside: false, uniforms: { uZL: env.lum }, vs: 'varying vec3 vLo; uniform float uTime;', vsMain: 'vLo = position;', fs: 'varying vec3 vLo; uniform vec3 uDay; uniform float uZL; float gS;',
    map: `{ float a = texture2D(uNoise, vWP.xz * .6 + vWP.y * .4).r; gS = smoothstep(.30, .72, vWN.y * .55 + a * .62 + ${n ? '.02' : '-.1'}); diffuseColor.rgb = mix(diffuseColor.rgb * ${n ? 'vec3(.62, .72, .66)' : 'vec3(.7)'}, vec3(.78, .83, .88), gS * ${n ? '.86' : '.5'}); }`,
    maps: MAPS('vec3 wn = inverseTransformDirection(geometryNormal, viewMatrix); float inner = smoothstep(0., 1.3, length(vLo.xz)) * .6 + .4; vec3 baked = mix(uSkyB, uSkyA * 1.25, wn.y * .5 + .5) * (.5 + .5 * (wn.y * .5 + .5)) * inner * 1.0;').replace('uZL', 'uZL') });
}
export function glassMaterial(env) {
  const m = new THREE.MeshStandardMaterial({ color: 0x9fb2b8, roughness: .1, metalness: 0, envMap: env.tex, transparent: true, depthWrite: false, side: THREE.DoubleSide, map: tex('tex/frost.webp', { srgb: false, repeat: false }) });
  return patch(m, 'glass', { inside: true, uniforms: { uZL: env.lum }, fs: 'uniform vec3 uDay; uniform float uPow, uZL;', map: `{ float f = texture2D(map, vMapUv).r; float e = min(min(vMapUv.x, 1. - vMapUv.x), min(vMapUv.y, 1. - vMapUv.y)); float k = smoothstep(.05, .75, f + (1. - smoothstep(0., .34, e)) * .75 - .25); diffuseColor = vec4(vec3(.70, .77, .82), .10 + .72 * k); }`,
    maps: MAPS('vec3 baked = uSkyA * .8 * uDay + vec3(.05, .042, .03) * uPow;') });
}
export function initShared() { U.uNoise.value = tex('tex/noise.webp'); U.uSnowTex.value = maps('snow').map; }
export { maps as textureSet };
