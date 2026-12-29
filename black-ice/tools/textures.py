"""Packs scanned CC0 material sets into the game's texture set.

usage: python textures.py <src> <out>
  <src> holds the unpacked npm packages listed in CREDITS.md
Each game material becomes  NAME_c.webp (colour), NAME_n.webp (GL normal), NAME_r.webp (R=AO G=rough B=metal).
"""
import sys, os
import numpy as np
from PIL import Image, ImageFilter
from concurrent.futures import ProcessPoolExecutor
SRC, OUT = sys.argv[1], sys.argv[2]
M = f'{SRC}/com.mavrodiev.asset-library/package/Textures'
W = f'{SRC}/aframe-enviropacks/package/asset'

def L(p, size=None, mode='RGB'):
    im = Image.open(p).convert(mode)
    if size and im.size != (size, size): im = im.resize((size, size), Image.LANCZOS)
    return np.asarray(im).astype(np.float32) / 255

def acg(n):
    b = f'{M}/ambientCG/{n}/{n}'
    ao = f'{b}_1K-JPG_AmbientOcclusion.jpg'
    return dict(c=f'{b}_1K-JPG_Color.jpg', n=f'{b}_1K-JPG_NormalGL.jpg', ms=f'{b}_MetallicSmoothness.png', ao=ao if os.path.exists(ao) else None)
def ph(n):
    b = f'{M}/PolyHaven/{n}/{n}'
    ms, ao = f'{b}_MetallicSmoothness.png', f'{b}_ao_1k.jpg'
    return dict(c=f'{b}_diff_1k.jpg', n=f'{b}_nor_gl_1k.jpg', ms=ms if os.path.exists(ms) else f'{b}_mask_1k.png', ao=ao if os.path.exists(ao) else None)
def w2(n, ao=None, metal=None):
    b = f'{W}/{n}_2K-JPG/{n}_2K'
    return dict(c=f'{b}_Color.jpg', n=f'{b}_Normal.jpg', r=f'{b}_Roughness.jpg', ao=ao, m=metal)
def w2p(n, nr='nor'):
    b = f'{W}/{n}_2k_jpg/{n}'
    return dict(c=f'{b}_diff_2k.jpg', n=f'{b}_{nr}_2k.jpg', r=f'{b}_rough_2k.jpg', ao=f'{b}_ao_2k.jpg')

# name: (source, size, saturation, rgb tint, brightness, roughness (mul, add))
SETS = {
 'snow':      (w2('Snow003'),               1024, .35, (.97, .985, 1), .93, (.8, .12)),
 'snowpack':  (ph('snow_02'),               1024, .2,  (.95, .98, 1), 1.12, (.8, .1)),
 'slush':     (ph('rocky_trail'),           1024, .3,  (.8, .84, .9), .85, (.75, 0)),
 'concrete':  (acg('Concrete034'),          1024, .4,  (.88, .9, .88), .78, (1, 0)),
 'form':      (acg('Concrete008'),          1024, .5,  (.95, .97, .98), .82, (1, 0)),
 'dark':      (acg('Concrete028'),          1024, .5,  (1, 1, 1), 1, (1, 0)),
 'plaster':   (ph('plaster_grey_04'),       1024, .55, (1, 1, .97), 1.05, (1, 0)),
 'paint':     (acg('PaintedPlaster004'),    1024, 0,   (1, 1, 1), 1.35, (1, 0)),
 'lino':      (ph('old_linoleum_flooring_01'),1024,.45,(.82, .86, .8), .72, (.8, 0)),
 'slab':      (ph('large_floor_tiles_02'),  1024, .4,  (1.05, 1.03, .98), 1.05, (.7, 0)),
 'ceiling':   (acg('OfficeCeiling001'),     1024, .3,  (.93, .92, .87), .82, (1, 0)),
 'brush':     (acg('Metal009'),             512, .3,  (1, 1, 1), 1, (1.05, .05)),
 'galv':      (acg('Metal041A'),            1024, 0,   (1, 1, 1), 1.1, (1, 0)),
 'plate':     (acg('DiamondPlate001'),      1024, .4,  (.9, .9, .9), .9, (1, .05)),
 'plastic':   (acg('Plastic010'),           512, 0,   (1, 1, 1), 1.35, (1, .08)),
 'rubber':    (acg('Rubber004'),            512, .3,  (1, 1, 1), 1, (1, 0)),
 'cloth':     (acg('Fabric031'),            512, 0,   (1, 1, 1), 1.5, (1, 0)),
 'weave':     (w2('Fabric026'),             512, 0,   (1, 1, 1), 1.6, (1, 0)),
 'wood':      (w2('Wood027'),               1024, .6,  (1, 1, 1), 1.5, (.9, 0)),
 'planks':    (dict(w2('WoodFloor041'), ao=f'{W}/WoodFloor041_2K-JPG/WoodFloor041_2K_AmbientOcclusion.jpg'), 1024, .4, (.95, .97, 1), .8, (1, 0)),
 'siding':    (w2p('brown_planks_04'),      1024, .3,  (.92, .96, 1), .8, (1, 0)),
 'rock':      (w2p('rock_05'),              1024, .25, (.85, .9, 1), .72, (1, 0)),
}

def save(name, a, q):
    Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(f'{OUT}/{name}.webp', quality=q, method=6)

def rust_mask(n, seed=3):
    g = L(f'{M}/Surface/T_Detail_Grime.png', n, 'L'); t = L(f'{M}/Surface/T_Noise_Tileable.png', n, 'L')
    m = (g - g.min()) / np.ptp(g) * .55 + (t - t.min()) / np.ptp(t) * .65
    return m

def one(item):
    name, (s, n, sat, tint, bri, (rm, ra)) = item
    c = L(s['c'], n); g = (c * (.3, .59, .11)).sum(-1, keepdims=True)
    c = (g + (c - g) * sat) * np.array(tint) * bri
    nor = L(s['n'], n)
    if 'ms' in s:
        ms = np.asarray(Image.open(s['ms']).convert('RGBA').resize((n, n), Image.LANCZOS)).astype(np.float32) / 255
        metal, rough = ms[..., 0], 1 - ms[..., 3]
    else:
        rough = L(s['r'], n, 'L'); metal = np.zeros_like(rough)
    if name in ('brush', 'galv'): metal = np.ones_like(rough)
    ao = L(s['ao'], n, 'L') if s.get('ao') else np.ones_like(rough)
    orm = np.stack([ao, np.clip(rough * rm + ra, .04, 1), metal], -1)
    save(name + '_c', c, 84); save(name + '_n', nor, 88); save(name + '_r', orm, 80)
    avg = (np.clip(c, 0, 1) ** 2.2).mean((0, 1))
    out = [(name, avg)]
    if name == 'galv':
        # Enamelled steel: neutral paint over the same scan, chipped to rust where the grime scan is heaviest.
        m = rust_mask(n); hi = np.quantile(m, .965); e = np.clip((m - hi) / .03, 0, 1)[..., None]
        rim = np.clip((m - hi + .03) / .03, 0, 1)[..., None]
        paint = (.72 + (c - c.mean()) * .8) * (1 - .22 * (rust_mask(n)[..., None]))
        rust = np.array([.30, .17, .10]) * (.6 + .8 * L(f'{M}/Surface/T_Noise_Tileable.png', n, 'L')[..., None])
        pc = paint * (1 - rim * .35); pc = pc * (1 - e) + rust * e
        gy, gx = np.gradient(e[..., 0]); nn = nor.copy(); nn[..., 0] += gx * 1.2; nn[..., 1] -= gy * 1.2
        pr = np.stack([ao, .42 + .1 * (rough - rough.mean()) + .45 * e[..., 0] + .12 * m, np.zeros_like(m)], -1)
        save('enamel_c', pc, 84); save('enamel_n', .5 + (nn - .5) * .6, 88); save('enamel_r', pr, 80)
        out.append(('enamel', (np.clip(pc, 0, 1) ** 2.2).mean((0, 1))))
    return out

def extras():
    P = f'{SRC}/com.mavrodiev.asset-library/package'
    im = Image.open(f'{P}/Plants/Pine/T_Pine-Needles_Color.png').convert('RGBA').resize((1024, 1024), Image.LANCZOS)
    a = np.asarray(im).astype(np.float32) / 255; g = a[..., :3].mean(-1, keepdims=True)
    a[..., :3] = (g + (a[..., :3] - g) * .45) * (.62, .72, .74)
    Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).save(f'{OUT}/needles_c.webp', quality=85, method=6)
    for k, f, s in [('needles_n', 'Plants/Pine/T_Pine-Needles_Normal.jpg', (512, 512)), ('bark_n', 'Plants/Pine/T_Pine-Bark_Normal.jpg', (512, 1024))]:
        Image.open(f'{P}/{f}').convert('RGB').resize(s, Image.LANCZOS).save(f'{OUT}/{k}.webp', quality=85)
    b = L(f'{P}/Plants/Pine/T_Pine-Bark_Color.jpg'); g = b.mean(-1, keepdims=True); save('bark_c', (g + (b - g) * .4) * .75, 82)
    for i, r in enumerate(['Rock-Formation-Mossy', 'Rock-Mossy-01', 'Rock-Mossy-02']):
        c = L(f'{P}/Rocks/Mossy/T_{r}_Color.jpg', 512); g = c.mean(-1, keepdims=True)
        save(f'rock{i}_c', (g + (c - g) * .12) * (.85, .9, 1) * .8, 82); save(f'rock{i}_n', L(f'{P}/Rocks/Mossy/T_{r}_Normal.jpg', 512), 85)
    t = L(f'{M}/Surface/T_Noise_Tileable.png', 512, 'L'); gr = L(f'{M}/Surface/T_Detail_Grime.png', 512, 'L')
    lk = np.asarray(Image.open(f'{P}/Decals/Textures/T_Decal_Leak.png').convert('RGBA').resize((512, 512))).astype(np.float32)[..., 3] / 255
    nz = lambda x: (x - x.min()) / (np.ptp(x) + 1e-6)
    save('noise', np.stack([nz(t), nz(gr), nz(lk)], -1), 90)
    # Black ice: dark lake ice with healed cracks and trapped bubbles (procedural).
    n = 1024; rng = np.random.default_rng(9); pts = rng.random((46, 2)); yy, xx = np.mgrid[0:n, 0:n] / n
    warp = nz(L(f'{M}/Surface/T_Noise_Tileable.png', n, 'L')) - .5
    d = np.full((2, n, n), 9.)
    for p in pts:
        dx = np.abs(xx + warp * .06 - p[0]); dx = np.minimum(dx, 1 - dx); dy = np.abs(yy - warp * .06 - p[1]); dy = np.minimum(dy, 1 - dy)
        e = np.hypot(dx, dy); d[1] = np.where(e < d[0], d[0], np.minimum(d[1], e)); d[0] = np.minimum(d[0], e)
    crack = np.exp(-(d[1] - d[0]) * 260) + .35 * np.exp(-(d[1] - d[0]) * 45); bub = (rng.random((n, n)) > .9994).astype(np.float32)
    bub = np.asarray(Image.fromarray((bub * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2))).astype(np.float32) / 255 * 6
    base = np.stack([.035 + .02 * warp, .055 + .03 * warp, .075 + .035 * warp], -1)
    k = np.clip(crack * .55 + bub * .5, 0, 1)[..., None]
    save('ice_c', base * (1 - k) + np.array([.55, .66, .74]) * k, 86)
    gy, gx = np.gradient(crack); save('ice_n', np.stack([.5 - gx * .8, .5 - gy * .8, np.ones_like(gx)], -1), 88)
    save('ice_r', np.stack([np.ones_like(crack), np.clip(.07 + .3 * k[..., 0] + .12 * (warp + .5), 0, 1), np.zeros_like(crack)], -1), 82)

if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True); avgs = {}
    with ProcessPoolExecutor(4) as ex:
        x = ex.submit(extras)
        for r in ex.map(one, SETS.items()):
            for k, a in r: avgs[k] = [round(float(v), 4) for v in a]
        x.result()
    import json; json.dump(avgs, open(f'{os.path.dirname(os.path.abspath(__file__))}/albedo.json', 'w'), indent=1)
    print(avgs)
