"""Denoise the baked lightmaps, pad chart borders, and store them as 8-bit sRGB WebP plus a scale per layer.
usage: python encode.py <bake dir> <assets dir> [atlas ...]"""
import sys, os, json, numpy as np, pyoidn
from PIL import Image
from scipy import ndimage as nd
B, A = sys.argv[1:3]; only = sys.argv[3:] or ['int', 'props', 'ext', 'tun', 'terrain']; os.makedirs(f'{A}/lm', exist_ok=True)
path = f'{A}/lm/lm.json'; meta = json.load(open(path)) if os.path.exists(path) else {}
for a in only:
    sc = []
    for l in ('base', 'mains'):
        f = f'{B}/{a}_{l}.npy'
        if not os.path.exists(f): print('missing', f); sc.append(1); continue
        im = np.load(f).astype(np.float32); c = np.maximum(np.nan_to_num(im[..., :3]), 0); ok = im[..., 3] > .5
        # fill gaps first so the filter never sees black gutters
        idx = nd.distance_transform_edt(~ok, return_distances=False, return_indices=True); c = c[tuple(idx)]
        d = np.asarray(pyoidn.denoise(np.ascontiguousarray(c), hdr=True, filter_type='RTLightmap')); d = np.maximum(d, 0)[tuple(idx)]
        s = float(np.percentile(d[ok].max(-1), 99.999 if a == 'terrain' else 99.97)); s = min(max(s, 1e-3), 2.5); x = np.clip(d / s, 0, 1); x = np.where(x <= .0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - .055)
        x = x * 255 + np.random.default_rng(1).uniform(-.5, .5, x.shape); Image.fromarray(np.clip(x + .5, 0, 255).astype(np.uint8)[::-1]).save(f'{A}/lm/{a}_{l}.webp', quality=90, method=5); sc.append(s); print(a, l, 'scale %.3f' % s, 'median %.4f' % np.median(d[ok]), os.path.getsize(f'{A}/lm/{a}_{l}.webp') // 1024, 'KB')
    meta[a] = sc
np.concatenate([np.load(f'{B}/probes_{l}.npy').astype(np.float32).ravel() for l in ('base', 'mains')]).tofile(f'{A}/lm/probes.bin')
json.dump(meta, open(path, 'w'))
