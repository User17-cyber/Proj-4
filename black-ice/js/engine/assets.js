import * as THREE from 'three';
const base = new URL('../../assets/', import.meta.url).href;
const imgs = new THREE.ImageLoader(), texCache = new Map();
export const progress = { done: 0, total: 1, label: '' };
let missing = 0;
export const warnings = () => missing;

export function tex(path, { srgb = false, repeat = true, aniso = 8, flip = true, linear = true } = {}) {
  const key = path + srgb + repeat; if (texCache.has(key)) return texCache.get(key);
  const t = new THREE.Texture(); t.flipY = flip; t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.wrapS = t.wrapT = repeat ? THREE.RepeatWrapping : THREE.ClampToEdgeWrapping; t.anisotropy = aniso;
  if (!linear) { t.minFilter = THREE.LinearFilter; t.generateMipmaps = false; }
  progress.total++; t.ready = imgs.loadAsync(base + path).then(i => { t.image = i; t.needsUpdate = true; }).catch(() => { missing++; console.warn('missing asset', path); }).finally(() => { progress.done++; });
  texCache.set(key, t); return t;
}
export const allTextures = () => Promise.all([...texCache.values()].map(t => t.ready));
export async function bin(name) {
  progress.total += 2; const [m, b] = await Promise.all([fetch(`${base}${name}.json`).then(r => { if (!r.ok) throw Error(`${name}.json ${r.status}`); return r.json(); }), fetch(`${base}${name}.bin`).then(r => { if (!r.ok) throw Error(`${name}.bin ${r.status}`); return r.arrayBuffer(); })]);
  progress.done += 2; return { meta: m, buf: b };
}
export const json = p => fetch(base + p).then(r => r.json());
export const url = p => base + p;
export function geometry(buf, g) {
  const o = new THREE.BufferGeometry(), at = (n, T, s, off, norm = false) => o.setAttribute(n, new THREE.BufferAttribute(new T(buf, off, g.nv * s), s, norm));
  at('position', Float32Array, 3, g.pos); at('normal', Int8Array, 4, g.nor, true); at('uv', Float32Array, 2, g.uv);
  if (g.uv1 !== undefined) at('lmuv', Uint16Array, 2, g.uv1, true);
  if (g.si !== undefined) { at('skinIndex', Uint8Array, 4, g.si); at('skinWeight', Uint8Array, 4, g.sw, true); at('ao', Uint8Array, 1, g.col, true); }
  const ix = new Uint32Array(buf, g.idx, g.ni); o.setIndex(new THREE.BufferAttribute(g.nv < 65536 ? Uint16Array.from(ix) : ix, 1)); o.computeBoundingSphere(); o.computeBoundingBox(); return o;
}
