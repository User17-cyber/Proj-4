"""Draws every printed surface and CRT face in the game. All text, maps and insignia are invented for BLACK ICE.
usage: python prints.py <fontsource dir> <out dir>   -> prints_c.webp, screens.webp, chain.webp, frost.webp, prints.json (UV rects)"""
import sys, math, json, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
F, OUT = sys.argv[1], sys.argv[2]
from fontTools.ttLib import TTFont
import io, functools
@functools.lru_cache(None)
def ttf(n, w):
    f = TTFont(f'{F}/{n}/package/files/{n}-latin-{w}-normal.woff2'); f.flavor = None; b = io.BytesIO(); f.save(b); return b.getvalue()
def font(n, w, s): return ImageFont.truetype(io.BytesIO(ttf(n, w)), s)
DIN = lambda s, w=600: font('barlow-condensed', w, s)
TYPE = lambda s: font('special-elite', 400, s)
HAND = lambda s: font('caveat', 500, s)
MONO = lambda s: font('ibm-plex-mono', 400, s)
rng = np.random.default_rng(5)
N = 2048
A = Image.new('RGB', (N, N), (90, 90, 88)); R = {}
CELLS = []
def cell(name, w, h):
    im = Image.new('RGB', (w, h)); im._pos = name; return im, ImageDraw.Draw(im)
def pack():
    shelves = []   # [y, height, next x]
    for name, im in sorted(CELLS, key=lambda c: (-c[1].height, -c[1].width)):
        w, h = im.size; s = next((s for s in shelves if s[2] + w <= N), None)
        if s is None: s = [sum(t[1] + 4 for t in shelves), h, 0]; shelves.append(s); assert s[0] + h <= N, name
        x, y = s[2], s[0]; s[2] += w + 4; A.paste(im, (x, y)); R[name] = [x / N, 1 - (y + h) / N, (x + w) / N, 1 - y / N]
def done(im, age=.0, fold=False):
    a = np.asarray(im).astype(np.float32); h, w = a.shape[:2]
    n = np.asarray(Image.fromarray((rng.random((max(2, h // 24), max(2, w // 24))) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)).astype(np.float32) / 255
    a *= (1 - age * n)[..., None] * np.array([1, 1 - age * .08, 1 - age * .25]); a += rng.normal(0, 2.2, (h, w, 1))
    if fold:
        for fx in (w // 3, 2 * w // 3): a[:, fx - 1:fx + 1] *= .86; a[:, fx + 1:fx + 2] = a[:, fx + 1:fx + 2] * .9 + 25
        for fy in (h // 2,): a[fy - 1:fy + 1] *= .86
    if im._pos == 'map': a = np.asarray(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).resize((800, 608), Image.LANCZOS)).astype(np.float32)
    CELLS.append((im._pos, Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))))
def ctext(d, xy, t, f, fill): d.text(xy, t, font=f, fill=fill, anchor='mm')
def compact(d, x, y, r, c):   # Aldmere Compact: a signal mast standing in an open ring
    w = max(2, r // 7); d.arc((x - r, y - r, x + r, y + r), -50, 230, fill=c, width=w)
    d.line((x, y + r * .62, x, y - r), fill=c, width=w)
    for k, l in ((-.52, .26), (-.18, .42), (.16, .58)): d.line((x - r * l, y + r * k, x + r * l, y + r * k), fill=c, width=w)
def tarsk(d, x, y, r, c):     # Tarsk Union: a barred chevron
    w = max(2, r // 5); d.line((x - r, y + r * .5, x, y - r * .5), fill=c, width=w); d.line((x, y - r * .5, x + r, y + r * .5), fill=c, width=w)
    d.line((x - r * .8, y + r * .85, x + r * .8, y + r * .85), fill=c, width=w)

# ---- wall map of the Korvu Shelf
im, d = cell('map', 1000, 760)
W, H = im.size; yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); z = np.zeros((H, W), np.float32)
for k in range(5):
    f = 2 ** k; g = rng.random((3 * f + 2, 4 * f + 2)).astype(np.float32)
    z += np.asarray(Image.fromarray(g).resize((W, H), Image.BICUBIC)) / f
z += (xx / W - .5) * .55; q = np.quantile(z, .34); land = z > q
b = np.where(land[..., None], np.array([222, 214, 188]), np.array([176, 196, 200])).astype(np.float32)
lv = (z - q) * 14; c = np.abs(lv - np.round(lv)); gy, gx = np.gradient(lv); line = np.clip(1.4 - c / (np.hypot(gx, gy) + 1e-3), 0, 1) * land
b = b * (1 - .35 * line[..., None]) + np.array([150, 110, 70]) * .35 * line[..., None]
im.paste(Image.fromarray(b.astype(np.uint8))); pos = im._pos; d = ImageDraw.Draw(im)
for i in range(0, W, 100): d.line((i, 0, i, H), fill=(120, 130, 130)); d.text((i + 4, 2), str(20 + i // 100), font=DIN(16, 400), fill=(60, 60, 60))
for i in range(0, H, 100): d.line((0, i, W, i), fill=(120, 130, 130)); d.text((3, i + 4), str(61 + i // 100), font=DIN(16, 400), fill=(60, 60, 60))
pts = [(0, 210), (170, 250), (330, 205), (470, 300), (620, 285), (790, 390), (1000, 360)]
for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
    n = int(math.hypot(x1 - x0, y1 - y0) / 26)
    for i in range(n): t0, t1 = i / n, (i + .6) / n; d.line((x0 + (x1 - x0) * t0, y0 + (y1 - y0) * t0, x0 + (x1 - x0) * t1, y0 + (y1 - y0) * t1), fill=(170, 40, 34), width=6)
d.text((350, 160), 'THE HOLLOW LINE', font=DIN(30), fill=(150, 36, 30)); d.text((620, 90), 'T A R S K   U N I O N', font=DIN(40, 500), fill=(90, 60, 55)); d.text((90, 560), 'A L D M E R E   C O M P A C T', font=DIN(40, 500), fill=(50, 62, 80))
d.text((400, 420), 'K O R V U   S H E L F', font=DIN(48), fill=(60, 60, 54)); d.ellipse((556, 316, 580, 340), outline=(20, 40, 80), width=4); d.text((590, 312), 'HALYARD', font=DIN(28), fill=(20, 40, 80))
for a in range(11):
    r0 = math.radians(-64 + a * 2.6); d.line((568, 328, 568 + math.cos(r0) * 330, 328 + math.sin(r0) * 330), fill=(40, 70, 120), width=1)
d.text((700, 24), '11 TRACKS / BRG 040?', font=HAND(34), fill=(30, 40, 110)); d.rectangle((0, 700, W, H), fill=(226, 220, 200)); d.text((20, 712), 'KORVU SHELF  1:250 000   SHEET 7   SURVEY 1979   RESTRICTED', font=DIN(32), fill=(50, 50, 50)); compact(d, 950, 730, 20, (40, 50, 70))
im._pos = pos; done(im, .22, True)

# ---- posture chart, calendar, notices
im, d = cell('posture', 400, 560); d.rectangle((0, 0, 400, 560), fill=(214, 208, 186)); d.rectangle((0, 0, 400, 74), fill=(52, 62, 66)); ctext(d, (200, 38), 'READINESS POSTURE', DIN(44), (225, 220, 200))
for i, (c, t, s) in enumerate([((78, 110, 84), 'GREEN', 'ROUTINE WATCH'), ((190, 160, 60), 'AMBER', 'DOUBLE THE WATCH'), ((186, 104, 44), 'ORANGE', 'VERIFY  -  THEN VERIFY'), ((160, 42, 34), 'RED', 'ANSWER WITHIN 11 MINUTES')]):
    y = 92 + i * 104; d.rectangle((16, y, 384, y + 92), fill=c); d.text((30, y + 6), t, font=DIN(46), fill=(240, 236, 220)); d.text((30, y + 56), s, font=DIN(26, 500), fill=(240, 236, 220))
d.text((20, 516), 'FORM 11-C   POST AT ALL CONSOLES', font=DIN(22, 500), fill=(60, 60, 60)); done(im, .2)
im, d = cell('calendar', 300, 380); d.rectangle((0, 0, 300, 380), fill=(228, 222, 206)); d.rectangle((0, 0, 300, 90), fill=(120, 44, 36)); ctext(d, (150, 46), 'NOVEMBER 1983', DIN(44), (240, 232, 214))
for i in range(30):
    x, y = 30 + ((i + 2) % 7) * 40, 120 + ((i + 2) // 7) * 48; ctext(d, (x, y), str(i + 1), DIN(28, 500), (50, 50, 50))
    if i < 7: d.line((x - 12, y - 12, x + 12, y + 12), fill=(30, 50, 120), width=3)
    if i == 8: d.ellipse((x - 18, y - 18, x + 18, y + 18), outline=(160, 40, 34), width=3)
done(im, .2)
im, d = cell('drawing', 300, 220); d.rectangle((0, 0, 300, 220), fill=(232, 228, 214))
for _ in range(5):
    j = lambda: float(rng.normal(0, 3))
    d.line((60 + j(), 180 + j(), 60 + j(), 100 + j(), 110 + j(), 60 + j(), 160 + j(), 100 + j(), 160 + j(), 180 + j(), 60 + j(), 180 + j()), fill=(170, 70, 50), width=3)
    d.line((0, 182 + j(), 300, 182 + j()), fill=(70, 120, 160), width=3); d.ellipse((220 + j(), 24 + j(), 262 + j(), 66 + j()), outline=(220, 170, 40), width=4)
    d.line((205 + j(), 180, 205 + j(), 130), fill=(60, 60, 110), width=3); d.ellipse((193 + j(), 104, 217 + j(), 130), outline=(60, 60, 110), width=3)
d.text((60, 186), 'for papa at the radio house', font=HAND(24), fill=(70, 60, 110)); done(im, .15, True)

# ---- signs
def sign(name, t, w=360, h=84, bg=(222, 218, 202), fg=(40, 44, 48), sub=None, size=None):
    im, d = cell(name, w, h); d.rectangle((0, 0, w, h), fill=bg); d.rectangle((5, 5, w - 6, h - 6), outline=fg, width=3)
    ctext(d, (w / 2, h / 2 - (12 if sub else 0) + 1), t, DIN(size or int(h * .56)), fg)
    if sub: ctext(d, (w / 2, h - 22), sub, DIN(int(h * .24), 500), fg)
    done(im, .28)
red, ylw = (150, 40, 32), (206, 164, 44)
sign('s_ops', 'OPERATIONS'); sign('s_comms', 'COMMUNICATIONS', 400, 100, (206, 200, 184), red, 'AUTHORISED PERSONNEL - KEEP SECURED'); sign('s_chief', 'STATION CHIEF'); sign('s_mess', 'MESS')
sign('s_bunk', 'QUARTERS'); sign('s_dry', 'DRYING ROOM'); sign('s_plant', 'STORES'); sign('s_vault', 'CABLE VAULT'); sign('s_exit', 'EXIT', 200, 84, (60, 104, 78), (230, 230, 214)); sign('s_gen', 'GENERATOR', 360, 100, ylw, (30, 30, 28), 'EAR PROTECTION REQUIRED')
sign('s_hv', 'DANGER', 220, 120, ylw, (30, 30, 28), 'HIGH VOLTAGE'); sign('s_nosmoke', 'NO SMOKING', 260, 70, (222, 218, 202), red); sign('s_shut', 'KEEP SHUT', 260, 70, red, (230, 224, 208)); sign('s_relay', 'RELAY HUT 2', 360, 84); sign('s_ice', 'THIN ICE', 360, 120, ylw, (30, 30, 28), 'STAY BETWEEN THE STAKES')
im, d = cell('s_halyard', 760, 200); d.rectangle((0, 0, 760, 200), fill=(58, 68, 74)); compact(d, 100, 100, 62, (214, 210, 194)); d.text((190, 24), 'HALYARD', font=DIN(104), fill=(218, 214, 198)); d.text((194, 134), 'ALDMERE COMPACT  -  METEOROLOGICAL SERVICE', font=DIN(32, 500), fill=(198, 196, 182)); done(im, .35)
im, d = cell('stencil_t', 256, 256); d.rectangle((0, 0, 256, 256), fill=(84, 88, 70)); tarsk(d, 128, 86, 56, (190, 186, 160)); ctext(d, (128, 196), 'T-44 / 7', DIN(56), (190, 186, 160)); done(im, .4)
im, d = cell('stencil_c', 256, 256); d.rectangle((0, 0, 256, 256), fill=(96, 102, 104)); compact(d, 128, 90, 52, (206, 204, 190)); ctext(d, (128, 200), 'HLYD STORES', DIN(48), (206, 204, 190)); done(im, .4)

# ---- instruments
def knob(d, x, y, r, c=(24, 24, 25)):
    d.ellipse((x - r - 2, y - r - 1, x + r + 3, y + r + 4), fill=(18, 18, 18)); d.ellipse((x - r, y - r, x + r, y + r), fill=c); d.ellipse((x - r * .6, y - r * .6, x + r * .6, y + r * .6), fill=tuple(int(v * 1.7) for v in c))
    a = rng.random() * 4 - .5; d.line((x, y, x + math.cos(a) * r, y + math.sin(a) * r), fill=(220, 220, 210), width=2)
def meter(d, x, y, w, h):
    d.rectangle((x - 3, y - 3, x + w + 3, y + h + 3), fill=(20, 20, 20)); d.rectangle((x, y, x + w, y + h), fill=(226, 214, 176)); cx, cy = x + w / 2, y + h * 1.05
    for i in range(11):
        a = math.radians(-140 + i * 10); r0, r1 = h * .78, h * (.92 if i % 5 else .98); d.line((cx + math.cos(a) * r0, cy + math.sin(a) * r0, cx + math.cos(a) * r1, cy + math.sin(a) * r1), fill=(30, 30, 30) if i < 8 else (170, 40, 30), width=2)
    a = math.radians(-140 + rng.random() * 60); d.line((cx, cy, cx + math.cos(a) * h * .86, cy + math.sin(a) * h * .86), fill=(150, 30, 20), width=2)
def panel(name, w, h, kind, base):
    im, d = cell(name, w, h); d.rectangle((0, 0, w, h), fill=base); d.line((0, 0, w, 0), fill=tuple(min(255, int(v * 1.5)) for v in base), width=2); d.line((0, h - 2, w, h - 2), fill=(12, 12, 12), width=3)
    for x in (9, w - 9):
        for y in (12, h - 12): d.ellipse((x - 4, y - 4, x + 4, y + 4), fill=(150, 150, 145)); d.line((x - 3, y, x + 3, y), fill=(40, 40, 40))
    ink = (214, 210, 194); lab = lambda x, y, t, s=13: d.text((x, y), t, font=DIN(s, 500), fill=ink, anchor='mm')
    if kind == 'recv':
        d.rectangle((40, 18, 300, 74), fill=(12, 14, 12)); d.rectangle((46, 24, 294, 68), fill=(206, 186, 120))
        for i in range(41): d.line((52 + i * 5.9, 26, 52 + i * 5.9, 26 + (18 if i % 5 == 0 else 9)), fill=(40, 30, 20), width=1)
        for i in range(9): d.text((52 + i * 29, 46), str(2 + i * 3), font=DIN(16, 500), fill=(40, 30, 20), anchor='mt')
        d.line((60 + rng.random() * 220, 24, 60 + rng.random() * 220, 68), fill=(170, 30, 20), width=2)
        knob(d, 360, 46, 30); lab(360, 90, 'TUNE'); knob(d, 432, 40, 15); lab(432, 66, 'GAIN'); knob(d, 476, 40, 15); lab(476, 66, 'BFO')
        for i in range(8): knob(d, 60 + i * 34, 100, 8, (60, 60, 58)); 
        lab(170, 84, 'HF RECEIVER  R-31', 15)
    if kind == 'meters':
        for i in range(4): meter(d, 34 + i * 116, 16, 92, 60); lab(80 + i * 116, 92, ['PLATE mA', 'GRID V', 'FWD PWR', 'REFL'][i], 15)
        for i in range(8): knob(d, 50 + i * 58, 112, 7, (110, 30, 24) if i % 3 == 0 else (60, 60, 58))
    if kind == 'jacks':
        for r in range(3):
            for i in range(24):
                x, y = 28 + i * 20, 26 + r * 32; d.ellipse((x - 7, y - 7, x + 7, y + 7), fill=(150, 142, 116)); d.ellipse((x - 4, y - 4, x + 4, y + 4), fill=(8, 8, 8))
            d.rectangle((20, 38 + r * 32, 492, 46 + r * 32), fill=(214, 208, 186))
    if kind == 'blank':
        for i in range(22): d.rectangle((40 + i * 20, 26, 50 + i * 20, h - 26), fill=(10, 10, 10))
    if kind == 'switches':
        for i in range(12):
            x = 40 + i * 39; d.ellipse((x - 9, 26, x + 9, 44), fill=(130, 130, 124)); up = rng.random() > .4; d.line((x, 35, x, 24 if up else 48), fill=(230, 230, 224), width=6); lab(x, 66, f'L{i + 1}'); c = [(150, 40, 30), (170, 130, 40), (60, 110, 70)][int(rng.integers(3))]; d.ellipse((x - 6, 82, x + 6, 94), fill=c)
        lab(256, 110, 'LINE CONTROL   HALYARD - SOUTH TRUNK', 16)
    if kind == 'tape':
        d.rectangle((24, 14, w - 24, 38), fill=(16, 16, 16)); lab(w // 2, 26, 'RECORDER / REPRODUCER   MODEL 9   4-TRACK', 16)
        for i, t in enumerate(['REW', 'STOP', 'PLAY', 'FWD', 'REC']): c = (140, 34, 26) if t == 'REC' else (200, 196, 182); d.rectangle((110 + i * 62, 58, 158 + i * 62, 90), fill=c); lab(134 + i * 62, 104, t)
        meter(d, 24, 54, 66, 42); meter(d, w - 92, 54, 66, 42)
    done(im, .16)
g1, g2, g3 = (74, 80, 76), (56, 60, 62), (104, 106, 98)
for n, k, b in [('p_recv', 'recv', g1), ('p_meters', 'meters', g2), ('p_jacks', 'jacks', (34, 35, 36)), ('p_blank', 'blank', g1), ('p_switch', 'switches', g3), ('p_tape', 'tape', g2), ('p_recv2', 'recv', g2), ('p_meters2', 'meters', g1)]: panel(n, 512, 128, k, b)
im, d = cell('keypad', 160, 220); d.rectangle((0, 0, 160, 220), fill=(120, 122, 118)); d.rectangle((14, 12, 146, 40), fill=(20, 22, 20)); d.text((80, 26), 'SIMLOK 4', font=DIN(20), fill=(190, 186, 170), anchor='mm')
for i in range(12): x, y = 36 + (i % 3) * 44, 68 + (i // 3) * 40; d.ellipse((x - 16, y - 16, x + 16, y + 16), fill=(40, 40, 40)); d.ellipse((x - 14, y - 15, x + 13, y + 12), fill=(190, 188, 176)); ctext(d, (x, y - 1), '123456789C0E'[i], DIN(22), (30, 30, 30))
done(im, .3)
im, d = cell('clock', 220, 220); d.rectangle((0, 0, 220, 220), fill=(30, 30, 30)); d.ellipse((4, 4, 216, 216), fill=(228, 224, 208), outline=(30, 30, 30), width=8)
for i in range(60): a = i * math.pi / 30; r = 88 if i % 5 else 80; d.line((110 + math.sin(a) * r, 110 - math.cos(a) * r, 110 + math.sin(a) * 96, 110 - math.cos(a) * 96), fill=(20, 20, 20), width=5 if i % 5 == 0 else 2)
ctext(d, (110, 72), 'ZULU', DIN(18), (120, 30, 24)); done(im, .1)
im, d = cell('reel', 256, 256); d.rectangle((0, 0, 256, 256), fill=(30, 22, 18)); d.ellipse((4, 4, 252, 252), fill=(168, 170, 172))
for k in range(3):
    a = k * 2.0944; x, y = 128 + math.cos(a) * 70, 128 + math.sin(a) * 70; d.ellipse((x - 36, y - 36, x + 36, y + 36), fill=(48, 32, 26))
d.ellipse((98, 98, 158, 158), fill=(196, 198, 200)); d.ellipse((116, 116, 140, 140), fill=(20, 20, 20)); done(im, .1)
im, d = cell('dial', 200, 200); d.rectangle((0, 0, 200, 200), fill=(24, 24, 24)); d.ellipse((14, 14, 186, 186), fill=(30, 30, 30))
for i in range(10): a = math.radians(-60 - i * 30); ctext(d, (100 + math.cos(a) * 62, 100 + math.sin(a) * 62), str((i + 1) % 10), DIN(28), (230, 226, 210))
d.ellipse((66, 66, 134, 134), fill=(210, 204, 186)); ctext(d, (100, 100), 'HLYD', DIN(22), (50, 50, 50)); done(im, .1)
im, d = cell('spines', 512, 200); x = 0
while x < 512:
    w = int(rng.integers(20, 44)); c = [(60, 70, 66), (110, 40, 34), (40, 52, 74), (150, 138, 104), (72, 72, 70), (92, 84, 56)][int(rng.integers(6))]; d.rectangle((x, 0, x + w, 200), fill=c); d.rectangle((x, 0, x + 2, 200), fill=tuple(v // 2 for v in c)); d.rectangle((x + 5, 30, x + w - 4, 96), fill=(212, 206, 186))
    t = Image.new('L', (60, w - 10), 0); ImageDraw.Draw(t).text((3, 0), ['LOG', 'SIG/7', 'MET', '1983', 'KEYS', 'ORD'][int(rng.integers(6))], font=DIN(16), fill=255); im.paste((40, 40, 40), (x + 5, 33), t.rotate(90, expand=True)); d.ellipse((x + w / 2 - 6, 150, x + w / 2 + 6, 162), fill=(20, 20, 20)); x += w
done(im, .2)

# ---- papers
def paper(name, lines, w=260, h=350, stamp=None, bg=(226, 220, 202), hand=None):
    im, d = cell(name, w, h); d.rectangle((0, 0, w, h), fill=bg); y = 22
    for t in lines:
        d.text((18, y), t, font=TYPE(15), fill=(48, 46, 46)); y += 19
    if hand: d.text((24, h - 74), hand, font=HAND(28), fill=(34, 44, 110))
    if stamp:
        s = Image.new('L', (220, 60), 0); sd = ImageDraw.Draw(s); sd.rectangle((3, 3, 216, 56), outline=255, width=4); sd.text((110, 30), stamp, font=DIN(36), fill=255, anchor='mm'); s = s.rotate(12, expand=True); im.paste((158, 40, 32), (w - s.width - 4, h - s.height - 30), s.point(lambda v: int(v * .75)))
    done(im, .16, False)
paper('d_evac', ['OFFICE NINE  /  FLASH', '', 'TO: HALYARD, ALL HANDS', 'EVACUATE BY 2200 HRS.', 'LEAVE EQUIPMENT RUNNING.', 'LEAVE NO ONE BEHIND.', '', 'AUTH:  DELTA 7 7 1'], stamp='EXECUTED')
paper('d_log', ['DUTY LOG  08 NOV', '0104  ELEVEN TRACKS 040', '0106  NO PLUME. NO HEAT', '0109  TRACKS FADE', '0231  Q. SAYS IT IS US', '', 'COMMS DOOR NOW 0 4 1 7'], hand='it is only ice')
paper('d_dir', ['DIRECTIVE 9/83', 'EYES OF CHIEF ONLY', '', 'ANOMALY IS KNOWN.', 'DO NOT CORRECT.', 'OBSERVE THE RESPONSE.', '', '        H. PELL'], stamp='SECRET')
paper('d_union', ['NORTHERN BATTERIES', 'TO: CAPT. TAVIK', '', 'ELEVEN TRACKS SEEN.', 'RECOVER PHYSICIST.', 'IF REPEATED AT 0600', 'WE WILL ANSWER.'], bg=(204, 200, 176), stamp='ORDER')
paper('d_note', ['', '', ''], hand='M.', bg=(230, 226, 212))
for i in range(3): paper(f'd_misc{i}', ['METEOROLOGICAL RETURN', *[f'{int(rng.integers(100, 999))}  {int(rng.integers(-40, 0))}  {int(rng.integers(970, 1040))}  {int(rng.integers(0, 359)):03d}' for _ in range(13)]])
im, d = cell('blanket', 128, 128); d.rectangle((0, 0, 128, 128), fill=(74, 80, 76)); d.rectangle((0, 40, 128, 52), fill=(150, 146, 128)); d.rectangle((0, 60, 128, 64), fill=(150, 146, 128)); done(im, .1)
pack()
A.save(f'{OUT}/prints_c.webp', quality=90, method=6)

# ---- CRT faces (emissive)
S = Image.new('RGB', (1024, 512), (0, 0, 0)); SR = {}
def scr(name, i, fn):
    x, y = (i % 4) * 256, (i // 4) * 256; im = Image.new('RGB', (256, 256), (2, 10, 6)); fn(ImageDraw.Draw(im), im); g = im.filter(ImageFilter.GaussianBlur(4)); a = np.asarray(im).astype(np.float32) + np.asarray(g) * .8
    a[::3] *= .72; vy, vx = np.mgrid[-1:1:256j, -1:1:256j]; a *= np.clip(1.25 - .55 * (vx ** 2 + vy ** 2), 0, 1)[..., None]
    S.paste(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)), (x, y)); SR[name] = [x / 1024, 1 - (y + 256) / 512, (x + 256) / 1024, 1 - y / 512]
G, D = (70, 230, 120), (24, 92, 50); AM = (240, 160, 50)
def radar(d, im, tr=True):
    for r in (40, 80, 118): d.ellipse((128 - r, 128 - r, 128 + r, 128 + r), outline=D, width=2)
    d.line((10, 128, 246, 128), fill=D); d.line((128, 10, 128, 246), fill=D)
    for k in range(26): a = math.radians(-50 - k * 1.6); d.line((128, 128, 128 + 118 * math.cos(a), 128 + 118 * math.sin(a)), fill=tuple(int(v * (1 - k / 26) * .7) for v in G), width=2)
    if tr:
        for k in range(11): x, y = 150 + k * 7.4, 70 - (k % 4) * 7 + k * 2.2; d.ellipse((x - 3, y - 3, x + 3, y + 3), fill=(170, 255, 190)); d.line((x, y, x - 7, y + 9), fill=G, width=1)
scr('c_radar', 0, radar); scr('c_radar2', 1, lambda d, im: radar(d, im, False))
def term(d, im):
    for i, t in enumerate(['HALYARD AUTO-RELAY', 'STATUS   ARMED', 'NEXT TX  0600Z', 'SOURCE   RAW/UNVERIFIED', 'TRACKS   11', '', 'CONFIRM? _']): d.text((18, 24 + i * 28), t, font=MONO(16), fill=G)
def wave(d, im):
    p = [(x, 128 + 60 * math.sin(x * .11) * math.exp(-((x - 128) / 70) ** 2) + float(rng.normal(0, 4))) for x in range(10, 246, 2)]; d.line(p, fill=G, width=2)
    for i in range(1, 8): d.line((i * 32, 10, i * 32, 246), fill=(10, 44, 24)); d.line((10, i * 32, 246, i * 32), fill=(10, 44, 24))
def fall(d, im):
    a = rng.random((256, 256)) * 60; 
    for k in range(11): a[:, 60 + k * 13:63 + k * 13] += 150 * (np.sin(np.linspace(0, 9 + k, 256)) > .2)[:, None]
    im.paste(Image.fromarray(np.stack([a * .95, a * .62, a * .2], -1).clip(0, 255).astype(np.uint8)))
def lamps(d, im):
    for r in range(8):
        for c in range(8): k = int(rng.integers(6)); d.ellipse((14 + c * 30, 14 + r * 30, 30 + c * 30, 30 + r * 30), fill=[(20, 20, 18), (200, 60, 40), AM, (70, 200, 90), (20, 20, 18), AM][k])
def term2(d, im):
    for i in range(9): d.text((14, 16 + i * 25), ' '.join(f'{int(rng.integers(0, 65535)):04X}' for _ in range(5)), font=MONO(15), fill=AM)
def clockd(d, im): d.text((128, 110), '05:49', font=MONO(74), fill=(255, 90, 50), anchor='mm'); d.text((128, 180), 'RELAY AT 06:00', font=MONO(18), fill=(200, 70, 40), anchor='mm')
for i, (n, f) in enumerate([('c_term', term), ('c_wave', wave), ('c_fall', fall), ('c_lamps', lamps), ('c_term2', term2), ('c_clock', clockd)]): scr(n, i + 2, f)
S.save(f'{OUT}/screens.webp', quality=90, method=6)

# ---- chain-link mesh (alpha) and window frost
n = 256; yy, xx = np.mgrid[0:n, 0:n] / n * 4; u, v = (xx + yy) % 1, (xx - yy) % 1; w = np.minimum(np.minimum(u, 1 - u), np.minimum(v, 1 - v)); a = np.clip((.075 - w) / .03, 0, 1); sh = .45 + .3 * np.clip(1 - w / .06, 0, 1)
Image.fromarray((np.dstack([sh, sh, sh * 1.03, a]).clip(0, 1) * 255).astype(np.uint8)).save(f'{OUT}/chain.webp', quality=88)
n = 512; f = np.zeros((n, n), np.float32)
for k in range(1, 7): f += np.asarray(Image.fromarray(rng.random((2 ** k + 1, 2 ** k + 1)).astype(np.float32)).resize((n, n), Image.BICUBIC)) / k
f = (f - f.min()) / np.ptp(f); yy, xx = np.mgrid[-1:1:512j, -1:1:512j]; e = np.maximum(np.abs(xx), np.abs(yy)); f = np.clip(e ** 3 * 1.1 + (f - .5) * .9 + .12, 0, 1); f = np.clip(f * (.8 + .4 * rng.random((n, n))), 0, 1)
Image.fromarray((np.dstack([np.full_like(f, .82), np.full_like(f, .88), np.full_like(f, .93), .08 + f * .85]) * 255).astype(np.uint8)).save(f'{OUT}/frost.webp', quality=86)
json.dump({'prints': R, 'screens': SR}, open(f'{os.path.dirname(os.path.abspath(__file__))}/prints.json', 'w'))
