"""Builds the BLACK ICE mission space.

usage: python level.py <src> <out>     writes <out>/level.bin, <out>/level.json, terrain maps and a bake file for bake.py
Axes here: X east, Y north, Z up. The game uses (x, z, -y). All sizes are metres.
"""
import sys, os, json, math, random, pickle
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from geo import D, rotx, roty, rotz, pack
from props import Props, rnd
SRC, OUT = sys.argv[1], sys.argv[2]; HERE = os.path.dirname(os.path.abspath(__file__))
PR = json.load(open(f'{HERE}/prints.json')); PRN = {**PR['prints'], **PR['screens']}
ALB = json.load(open(f'{HERE}/albedo.json'))
en = lambda *c, **k: dict(t='enamel', c=c, s=1.3, **k)
MATS = {   # t: texture set, c: linear tint, s: metres per tile, r: roughness scale, m: force metalness, flags for the runtime
 'plaster': dict(t='plaster', c=(1.15, 1.18, 1.05), s=2.6), 'dado': dict(t='paint', c=(.17, .25, .21), s=2.2, r=.62), 'dado_blue': dict(t='paint', c=(.17, .22, .27), s=2.2, r=.62), 'white_wall': dict(t='paint', c=(.72, .72, .62), s=2.2, r=.8),
 'ceiling': dict(t='ceiling', c=(1, 1, 1), s=3.6), 'slab': dict(t='slab', c=(.8, .82, .8), s=1.8, r=.75), 'lino': dict(t='lino', c=(1, 1, 1), s=1.6, r=.8), 'form': dict(t='form', c=(1, 1, 1), s=3.6), 'form_in': dict(t='form', c=(.95, .95, .9), s=3.6), 'concrete': dict(t='concrete', c=(1, 1, 1), s=2.4), 'dark': dict(t='dark', c=(1, 1, 1), s=2.6), 'floor_wet': dict(t='dark', c=(.7, .72, .74), s=2.4, r=.42),
 'steel_grey': en(.36, .39, .39), 'steel_greygreen': en(.30, .37, .33), 'steel_beige': en(.78, .75, .62, r=.9), 'steel_green': en(.15, .22, .16), 'steel_dark': en(.09, .095, .10), 'steel_red': en(.36, .07, .05), 'steel_blue': en(.10, .15, .21), 'steel_olive': en(.19, .20, .115), 'steel_orange': en(.55, .17, .045), 'steel_mast': en(.42, .12, .08), 'red': en(.42, .045, .03, r=.7), 'door': en(.30, .33, .31), 'yellow': en(.68, .46, .06),
 'galv': dict(t='galv', c=(.75, .76, .77), s=1.4), 'galv_dark': dict(t='galv', c=(.36, .38, .4), s=1.4), 'brushed': dict(t='brush', c=(1, 1, 1), s=.5), 'plate': dict(t='plate', c=(1, 1, 1), s=1),
 'black': dict(t='plastic', c=(.03, .03, .032), s=.4), 'beige': dict(t='plastic', c=(.70, .64, .48), s=.4), 'white': dict(t='plastic', c=(.95, .94, .88), s=.4, r=.5), 'key': dict(t='plastic', c=(.18, .18, .17), s=.4), 'rubber': dict(t='rubber', c=(1.3, 1.3, 1.3), s=.6), 'tyre': dict(t='rubber', c=(1.2, 1.2, 1.2), s=.6), 'leather': dict(t='rubber', c=(3.4, 2.1, 1.35), s=.7, r=.6),
 'wood': dict(t='wood', c=(1.6, 1.7, 1.7), s=1.1), 'planks': dict(t='planks', c=(2, 2, 2), s=1.8), 'planks_olive': dict(t='planks', c=(2.6, 2.9, 1.7), s=1.3), 'siding': dict(t='siding', c=(1.1, 1.15, 1.2), s=1.7), 'lino_top': dict(t='rubber', c=(3.6, 4.6, 4.0), s=.9, r=.7),
 'cloth_olive': dict(t='cloth', c=(.13, .15, .09), s=.5), 'cloth_blue': dict(t='cloth', c=(.07, .1, .15), s=.5), 'canvas': dict(t='weave', c=(.52, .55, .32), s=.5), 'burlap': dict(t='weave', c=(1.1, .9, .56), s=.35), 'mattress': dict(t='weave', c=(2.2, 2.1, 1.7), s=.3), 'linen': dict(t='cloth', c=(1.4, 1.38, 1.25), s=.5), 'blanket': dict(t='weave', c=(.62, .66, .6), s=.45), 'sleeping': dict(t='cloth', c=(.42, .17, .06), s=.5),
 'paper': dict(t='plastic', c=(.95, .92, .8), s=1, r=1.3), 'card': dict(t='concrete', c=(1.5, 1.05, .62), s=1), 'snow': dict(t='snow', c=(1, 1, 1), s=2.6), 'ice': dict(t='ice', c=(1, 1, 1), s=7), 'glass_dark': dict(t='plastic', c=(.02, .025, .03), s=1, r=.15), 'lens': dict(t='plastic', c=(.9, .9, .85), s=1, r=.2), 'radome': dict(t='plastic', c=(.62, .65, .68), s=2, r=1.1),
 'prints': dict(t='prints', c=(1, 1, 1), s=1, flag='print'), 'prints_metal': dict(t='prints', c=(1, 1, 1), s=1, flag='print', r=.55), 'prints_paint': dict(t='prints', c=(1, 1, 1), s=1, flag='print'),
 'screens': dict(t='screens', c=(1, 1, 1), s=1, flag='screen', power='mains'), 'screens_on': dict(t='screens', c=(1, 1, 1), s=1, flag='screen', power='base'),
 'tube': dict(flag='emit', c=(.86, .97, 1), e=9, power='mains'), 'bulb_warm': dict(flag='emit', c=(1, .66, .34), e=16, power='mains'), 'bulb_red': dict(flag='emit', c=(1, .26, .09), e=5, power='base'), 'bulb_sodium': dict(flag='emit', c=(1, .7, .4), e=22, power='mains'), 'bulb_lantern': dict(flag='emit', c=(1, .55, .22), e=11, power='base'), 'embers': dict(flag='emit', c=(1, .26, .04), e=6, power='base'),
 'chain': dict(t='chain', c=(.7, .72, .75), s=1.0, flag='chain'), 'rock0': dict(t='rock0', c=(1, 1, 1), s=1), 'rock1': dict(t='rock1', c=(1, 1, 1), s=1), 'rock2': dict(t='rock2', c=(1, 1, 1), s=1),
}
k = Props(MATS, PRN); k.lights, k.marks, k.doors, k.glows, k.props = [], {}, [], [], []
WARM, COLD = (1, .70, .40), (.84, .96, 1.0)

# ============================================================ terrain
def vnoise(x, y, seed):
    xi, yi = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64); fx, fy = x - xi, y - yi; fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    def h(a, b): n = (a * 374761393 + b * 668265263 + seed * 982451653) & 0xffffffff; n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff; return ((n ^ (n >> 16)) & 0xffff) / 65535
    return (h(xi, yi) * (1 - fx) + h(xi + 1, yi) * fx) * (1 - fy) + (h(xi, yi + 1) * (1 - fx) + h(xi + 1, yi + 1) * fx) * fy
def fbm(x, y, s, o=4): return sum(vnoise(x * 2 ** i, y * 2 ** i, s + i) / 2 ** i for i in range(o)) / (2 - 2 ** (1 - o))
def seg_dist(x, y, pts):
    d = np.full(np.shape(x), 1e9)
    for (ax, ay), (bx, by) in zip(pts, pts[1:]): dx, dy = bx - ax, by - ay; t = np.clip(((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy), 0, 1); d = np.minimum(d, np.hypot(x - ax - t * dx, y - ay - t * dy))
    return d
def rect_dist(x, y, x0, y0, x1, y1): return np.hypot(np.maximum(np.maximum(x0 - x, x - x1), 0), np.maximum(np.maximum(y0 - y, y - y1), 0))
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
ROAD = [(0, -124), (1, -112), (-3, -96), (-7, -82), (-4, -66), (1, -52), (0, -42), (0, -28), (0, -7)]
YARD = [[(0, -26), (-12, -24), (-19, -23)], [(0, -26), (12, -25), (20, -25)], [(-13, -22), (-22, -10), (-22, 4)], [(20, -25), (24, -8), (24, 6)]]
TRACK = [(6, 58), (3, 68), (-5, 78), (-3, 90), (4, 100), (6, 109)]
PATH_W = [(-3, -72), (-14, -62), (-24, -52), (-29.7, -44), (-30, -38), (-26, -30)]
FLATS = [(-17, -7, 17, 13), (-29, -27, -19, -19), (-37, -20, -29, -8), (19, -31, 33, -19), (3.6, -45.6, 8, -40.6), (4, 48, 8, 58.6), (2, 108.6, 10, 115.4), (-35, -1, -25, 9), (24, -1, 30, 5)]
def height(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float); big = (fbm(x / 26, y / 26, 3) - .5) * 3.2; drift = (fbm(x / 7 + 2, y / 11, 11) - .5) * 1.1; fine = (fbm(x / 1.7, y / 2.4, 23, 3) - .5) * .12
    rd = seg_dist(x, y, ROAD); yd = np.minimum.reduce([seg_dist(x, y, p) for p in YARD]); td = seg_dist(x, y, TRACK); pw = seg_dist(x, y, PATH_W)
    inside = sm(4, -4, np.maximum(np.abs(x) - 44, np.maximum(-40 - y, y - 24)))   # compound: mostly level
    field = sm(24, 34, y) * sm(122, 112, y)
    h = big * (1 - .85 * inside) + drift * (1 - .55 * inside) + 1.1 * sm(10, 30, rd) * sm(-40, -50, y) + field * drift * .8 + fine
    h += .75 * np.exp(-((rd - 4.6) / 1.1) ** 2) * sm(-42, -48, y) * (.7 + .6 * vnoise(x / 3, y / 3, 5)) + .5 * np.exp(-((rd - 5) / 1) ** 2) * sm(-10, -14, y) * inside * vnoise(x / 4, y / 4, 6) * sm(2.5, 5, yd)
    flat = np.maximum(sm(4.4, 2.2, rd), np.maximum(sm(4.2, 1.8, yd) * .9, sm(3.4, 1, td) * .75)); flat = np.maximum(flat, sm(3, .8, pw) * .5); h = h * (1 - flat) + (-.03 + fine * .6) * flat
    ruts = np.exp(-((rd - 1.0) / .22) ** 2) * sm(-6, -9, y); h -= .07 * ruts * (1 - .5 * vnoise(x / 2, y / 2, 8))
    for (a, b, c, d) in FLATS: f = sm(3.5, .3, rect_dist(x, y, a, b, c, d)); h = h * (1 - f)
    for (a, b, c, d) in ((-16.2, -6.2, 16.2, 12.2), (-28, -26, -20, -20)):   # snow banked against walls
        r = rect_dist(x, y, a, b, c, d); door = np.minimum(np.hypot(x, y + 7), np.hypot(x + 19, y + 23)); h += .5 * np.exp(-r / .8) * sm(2, 4, door) * (.35 + .9 * vnoise(x / 2.4, y / 2.4, 31)) * (r > 0)
    lake = sm(117, 124, y + 2 * (vnoise(x / 6, y * 0, 4) - .5)); h = h * (1 - lake) - 1.0 * lake + .25 * sm(38, 52, np.abs(x)) * lake * 4
    h += 4.5 * sm(32, 52, np.abs(x)) * (sm(-44, -52, y) + sm(27, 36, y) * sm(121, 108, y)) + 5 * sm(-117, -128, y)
    return h
ground = lambda x, y: float(height(np.array([x]), np.array([y]))[0])
HOLES = [(-15.7, -5.7, 15.7, 11.7), (-27.8, -25.8, -20.2, -20.2), (4.7, 49.5, 7.3, 57.8), (3.2, 109.7, 8.8, 114.3)]
TX0, TY0, TX1, TY1 = -52, -120, 52, 136

# ============================================================ building pieces
FL, CE = .15, 2.95     # finished floor and ceiling of the main building
def doorway(axis, x, y, w=1.0, h=2.1, z=FL, th=.15, mat='steel_dark'):
    """Pressed steel frame round an opening. axis 'x': wall runs along X."""
    with k.at(x, y, z, 0 if axis == 'x' else 90):
        for s in (-1, 1): k.box(mat, s * (w / 2 + .02), 0, h / 2, .09, th + .05, h, .008)
        k.box(mat, 0, 0, h + .025, w + .13, th + .05, .09, .008); k.box('brushed', 0, 0, .006, w, th + .04, .014, .003)
def door(id, axis, x, y, proto, w=1.0, z=FL, flip=False, **kw):
    a = (0 if axis == 'x' else 90) + (180 if flip else 0); c = math.cos(D(a)); s = math.sin(D(a)); k.doors.append(dict(id=id, p=[x - c * w / 2, y - s * w / 2, z], c=[x, y, z], yaw=a, w=w, proto=proto, zone=k.zone, **kw))
def room(name, x0, y0, x1, y1, floor='slab', ceil='ceiling', holes=(), z0=FL, z1=CE, kind='concrete'):
    with k.ctx(zone=name, atlas='int'):
        cuts = sorted({x0, x1, *[v for h in holes for v in (h[0], h[2])]}); cy = sorted({y0, y1, *[v for h in holes for v in (h[1], h[3])]})
        for a, b in zip(cuts, cuts[1:]):
            for c, d in zip(cy, cy[1:]):
                if any(h[0] <= (a + b) / 2 <= h[2] and h[1] <= (c + d) / 2 <= h[3] for h in holes): continue
                k.quad(floor, (a, c, z0), (b, c, z0), (b, d, z0), (a, d, z0)); k.floor(a, c, b, d, z0, kind=kind)
        k.quad(ceil, (x0, y1, z1), (x1, y1, z1), (x1, y0, z1), (x0, y0, z1))
    ZONES[name] = [x0, y0, z0 - .4, x1, y1, z1 + .3]
ZONES = {}
WALL = ('dado', 'plaster'); BAND = [1.27]
Z = lambda n: (n, 'int')
def skirting(x0, y0, x1, y1, gaps=()):
    pass

# ============================================================ MAIN BUILDING
def main_building():
    X0, X1, Y0, Y1 = -16, 16, -6, 12; EXT = ('ext', 'ext'); kw = dict(z0=-.35, z1=3.0, th=.35, bands=BAND)
    W = lambda p0, p1, ops, room_: k.wall(p0, p1, ops=ops, left=WALL, right=('form', 'form'), lz=Z(room_), rz=EXT, ends=False, trim='steel_grey', **kw)
    win = lambda c, w=1.5: (c, w, 1.15, 2.15)
    # south
    W((-16.175, -6), (-9, -6), [win(3.6)], 'bunk'); W((-9, -6), (-2, -6), [], 'locker'); W((-2, -6), (2, -6), [(2, 1.1, -.35, FL + 2.12)], 'vest'); W((2, -6), (10, -6), [win(2.4), win(5.6)], 'mess'); W((10, -6), (16.175, -6), [], 'store')
    # east, north, west
    W((16, -6), (16, -2), [], 'store'); W((16, -2), (16, .4), [], 'corr'); W((16, .4), (16, 12), [], 'comms')
    W((16.175, 12), (3, 12), [], 'comms'); W((3, 12), (-4, 12), [], 'vault'); W((-4, 12), (-16.175, 12), [win(3.2, 1.8), win(8.8, 1.8)], 'ops')
    W((-16, 12), (-16, .4), [win(3), win(8.4)], 'ops'); W((-16, .4), (-16, -2), [], 'corr'); W((-16, -2), (-16, -6), [], 'bunk')
    I = lambda p0, p1, ops, l, r, a=WALL, b=WALL: k.wall(p0, p1, FL - .05, CE, .15, ops, a, b, BAND, ends=False, lz=Z(l), rz=Z(r), trim='steel_dark')
    dr = lambda c, w=1.0: (c, w, FL, FL + 2.1)
    I((-15.83, -2), (-9, -2), [dr(3.33)], 'corr', 'bunk'); I((-9, -2), (-2, -2), [dr(4)], 'corr', 'locker'); I((-2, -2), (2, -2), [dr(2, 1.2)], 'corr', 'vest'); I((2, -2), (10, -2), [dr(4)], 'corr', 'mess'); I((10, -2), (15.83, -2), [dr(3)], 'corr', 'store')
    I((-15.83, .4), (-4, .4), [dr(1.83), dr(9.83)], 'ops', 'corr'); I((-4, .4), (3, .4), [dr(3.5)], 'office', 'corr'); I((3, .4), (15.83, .4), [dr(6.5)], 'comms', 'corr')
    I((-9, -5.83), (-9, -2), [], 'bunk', 'locker'); I((-2, -5.83), (-2, -2), [], 'locker', 'vest'); I((2, -5.83), (2, -2), [], 'vest', 'mess'); I((10, -5.83), (10, -2), [], 'mess', 'store')
    I((-4, .4), (-4, 5.4), [dr(2.6)], 'ops', 'office'); I((-4, 5.4), (-4, 11.83), [], 'ops', 'vault', WALL, ('form_in', 'form_in')); I((3, .4), (3, 5.4), [], 'office', 'comms'); I((3, 5.4), (3, 11.83), [dr(3.6)], 'vault', 'comms', ('form_in', 'form_in')); I((-4, 5.4), (3, 5.4), [], 'vault', 'office', ('form_in', 'form_in'))
    room('vest', -2, -6, 2, -2, 'plate', kind='metal'); room('corr', -16, -2, 16, .4); room('bunk', -16, -6, -9, -2, 'lino', kind='wood'); room('locker', -9, -6, -2, -2); room('mess', 2, -6, 10, -2, 'lino', kind='wood'); room('store', 10, -6, 16, -2, 'concrete', 'concrete')
    room('ops', -16, .4, -4, 12, 'lino', kind='wood'); room('office', -4, .4, 3, 5.4, 'planks', kind='wood'); room('comms', 3, .4, 16, 12, 'slab'); room('vault', -4, 5.4, 3, 12, 'concrete', 'concrete', holes=[(-3.85, 6.5, -1.65, 10.8)])
    # floor slab edge, roof, parapet
    with k.ctx(zone='ext', atlas='ext'):
        k.quad('dark', (X0 - .17, Y0 - .17, 3.0), (X1 + .17, Y0 - .17, 3.0), (X1 + .17, Y1 + .17, 3.0), (X0 - .17, Y1 + .17, 3.0), den=.25)
        for (a, b, c, d) in ((-16.4, -6.4, 16.4, -6.05), (-16.4, 12.05, 16.4, 12.4), (-16.4, -6.05, -16.05, 12.05), (16.05, -6.05, 16.4, 12.05)): k.box('dark', (a + c) / 2, (b + d) / 2, 3.2, c - a, d - b, .5, .02); k.box('galv_dark', (a + c) / 2, (b + d) / 2, 3.47, c - a + .08, d - b + .08, .05, .008)
        k.snowcap(-16.05, -6.05, 16.05, 12.05, 3.05, .3, 4, 1.0, .5)
        for (a, b, c, d) in ((-16.42, -6.42, 16.42, -6.03), (-16.42, 12.03, 16.42, 12.42)): k.snowcap(a, b, c, d, 3.5, .1, 5, .5, .1)
        # south face: canopy, sign, lamps, services
        k.box('dark', 0, -6.95, 2.62, 3.0, 1.6, .16, .02); k.snowcap(-1.5, -7.75, 1.5, -6.18, 2.7, .16, 9, .35); [k.tube('galv_dark', [(s * 1.35, -7.6, 2.55), (s * 1.35, -6.2, 1.9)], .03, 8) for s in (-1, 1)]
        k.box('concrete', 0, -6.85, .03, 2.6, 1.4, .24, .02); k.floor(-1.3, -7.55, 1.3, -6.0, .15); k.sign('s_halyard', -5.4, -6.19, 2.35, 3.2); k.box('yellow', 0, -7.545, .155, 2.6, .05, .012, .002)
        with k.at(0, -6.2, 2.5): k.box('steel_dark', 0, -.25, 0, .3, .2, .1, .02); k.box('bulb_sodium', 0, -.25, -.055, .22, .14, .02, .004); k.light('spot', 0, -.3, -.1, WARM, 110, angle=140, down=(0, -.35, -1), glow=1.1, name='warm')
        k.cyl('galv_dark', (-1.1, -6.24, .1), (-1.1, -6.24, 3.1), .03, seg=8); k.box('steel_grey', 1.0, -6.26, 1.45, .3, .16, .42, .012); k.sign('s_shut', 1.0, -6.35, 1.85, .42)
        for x, l in ((-12.6, 2.0), (-7.4, 1.2), (12.2, 1.4), (14.6, .8)): k.box('steel_grey', x, -6.24, .85, .5, .14, l * .5, .012)
        k.pipe('galv_dark', [(11.2, -6.28, -.1), (11.2, -6.28, 2.3), (13.6, -6.28, 2.3), (13.6, -6.28, 3.6)], .06); k.lathe
        with k.at(13.6, -5.2, 3.2): k.box('steel_grey', 0, 0, .55, 1.8, 1.3, 1.1, .02); [k.box('black', 0, -.66, .2 + i * .14, 1.4, .02, .06, .004) for i in range(6)]; k.snowcap(-.9, -.65, .9, .65, 1.1, .14, 12, .3)
        for x, y in ((-10, 6), (-4, 1)):   # roof vents
            with k.at(x, y, 3.1): k.cyl('galv_dark', (0, 0, 0), (0, 0, .9), .2, seg=16); k.lathe('galv_dark', [(.34, .95), (.3, 1.05), (.001, 1.2)], 18)
        with k.at(7, 7, 3.1): dish(2.0, 35)
        with k.at(-12, 9, 3.1): dish(1.3, 60)
        for i in range(5): x = -14 + i * 7; k.cyl('steel_mast', (x, 12.1, 3), (x, 12.1, 6.6), .025, seg=6); 
        for i in range(4): x = -14 + i * 7; k.wire('black', (x, 12.1, 6.5), (x + 7, 12.1, 6.5), .3, .008)
        for i, y in enumerate(np.arange(.5, 3.2, .3)): k.cyl('galv_dark', (16.38, 2 - .22, y), (16.38, 2 + .22, y), .014, seg=6, den=.3)
        for s in (-.22, .22): k.cyl('galv_dark', (16.38, 2 + s, .3), (16.38, 2 + s, 4.2), .02, seg=6, den=.3)
    # doors
    k.zone = 'vest'; doorway('x', 0, -6, 1.1, 2.12, th=.35); door('main', 'x', 0, -6, 'door_steel', 1.1, lock='power', exterior=True)
    for id, x, z_, w in (('bunk', -12.5, 'corr', 1), ('locker', -5, 'corr', 1), ('vest', 0, 'corr', 1.2), ('mess', 6, 'corr', 1), ('store', 13, 'corr', 1)): k.zone = z_; doorway('x', x, -2, w); (door(id, 'x', x, -2, 'door_int', w) if id != 'vest' else door(id, 'x', x, -2, 'door_wide', w))
    for id, x, p in (('ops1', -14, 'door_int'), ('ops2', -6, 'door_int'), ('office', -.5, 'door_int')): k.zone = 'corr'; doorway('x', x, .4); door(id, 'x', x, .4, p, flip=True)
    doorway('x', 9.5, .4, mat='steel_red'); door('comms', 'x', 9.5, .4, 'door_sec', flip=True, lock='code')
    k.zone = 'ops'; doorway('y', -4, 3); door('opsoffice', 'y', -4, 3, 'door_int'); k.zone = 'comms'; doorway('y', 3, 9); door('vault', 'y', 3, 9, 'door_steel_s', lock='tape')

def dish(r, tilt, col=True):
    k.cyl('steel_grey', (0, 0, 0), (0, 0, r * .75), .07, seg=12)
    with k.at(0, 0, r * .85, 150, rotx(D(tilt))):
        n = np.linspace(.02, 1, 9); k.lathe('steel_beige', [(a * r / 2 * 1.0, a * a * r * .16) for a in n], 28); k.lathe('steel_beige', [(a * r / 2, a * a * r * .16 - .012) for a in n[::-1]], 28)
        for i in range(3): a = i * 2.094; k.wire('galv_dark', (math.cos(a) * r * .46, math.sin(a) * r * .46, r * .15), (0, 0, r * .45), r=.012)
        k.cyl('steel_dark', (0, 0, r * .4), (0, 0, r * .5), .05, seg=10)

def window(x, y, yaw, w=1.5, z=1.15, h=1.0, blinds=False):
    """Steel casement; the panes are separate transparent quads handled by the game."""
    with k.at(x, y, 0, yaw):
        for s in (-1, 1): k.box('steel_grey', s * (w / 2 - .02), 0, z + h / 2, .045, .07, h, .006)
        for q in (z + .02, z + h - .02): k.box('steel_grey', 0, 0, q, w, .07, .045, .006)
        k.box('steel_grey', 0, 0, z + h / 2, .035, .05, h, .005); k.box('steel_grey', 0, 0, z + h * .68, w, .05, .03, .005); k.box('concrete', 0, -.2, z - .03, w + .16, .16, .06, .01)
        k.props.append(dict(kind='glass', p=k.P(0, 0, z + h / 2), yaw=yaw, w=w, h=h, zone=k.zone)); k.solid(0, 0, z + h / 2, w, .1, h, see=True, kind='glass')
        if blinds:
            for i in range(13): 
                with k.at(0, .13, z + h - .05 - i * .045, 0, rotx(D(24))): k.box('steel_beige', 0, 0, 0, w - .06, .04, .003, .0005, den=.5)

def corridor():
    k.zone = 'corr'; k.atlas = 'props'
    for x in (-13, -8.3, -2.2, 3.4, 8, 12.6): k.tube_light(x, -.8, CE, 0, 30)
    for x, y, yw in ((-9.2, .32, 0), (2.0, .32, 0), (14.6, -1.92, 180)): k.bulkhead(x, y, 2.35, yw)
    k.box('galv', 0, .1, 2.72, 31.5, .32, .02, .003); [k.box('galv', 0, .1 + s * .16, 2.75, 31.5, .012, .08, .002) for s in (-1, 1)]
    for i in range(5): k.wire(['black', 'steel_dark', 'black', 'galv_dark', 'red'][i], (-15.7, -.0 + i * .05, 2.755), (15.7, -.0 + i * .05, 2.755), 0, .014, seg=6)
    for x in range(-14, 16, 4): k.cyl('galv', (x, .1, 2.72), (x, .1, CE), .008, seg=6, den=.3)
    k.pipe('steel_beige', [(-15.8, -1.78, 2.6), (15.8, -1.78, 2.6)], .045); k.pipe('steel_red', [(-15.8, -1.8, 2.45), (12, -1.8, 2.45), (12, -1.8, 2.95)], .028); [k.box('steel_dark', x, -1.8, 2.53, .03, .13, .26, .004) for x in range(-15, 16, 3)]
    k.sign('s_ops', -14, .31, 2.42, .62); k.sign('s_ops', -6, .31, 2.42, .62); k.sign('s_chief', -.5, .31, 2.42, .62); k.sign('s_comms', 9.5, .31, 2.42, .8); k.sign('s_nosmoke', 11.3, .315, 1.75, .4)
    for n, x in (('s_bunk', -12.5), ('s_dry', -5), ('s_mess', 6), ('s_plant', 13)): k.sign(n, x, -1.91, 2.4, .62, 180)
    k.sign('s_exit', 0, -1.91, 2.42, .42, 180); k.box('steel_dark', 10.35, .29, 1.42, .2, .05, .28, .008, faces={'y': ('prints_metal', 'keypad')}); k.clock(1.7, .325, 2.25)
    k.box('wood', -10.5, .3, 1.62, 1.5, .03, .95, .006); k.box('card', -10.5, .282, 1.62, 1.4, .012, .85, .002); 
    for n, dx, dz, w in (('posture', -.42, .0, .5), ('calendar', .14, .16, .32), ('d_misc1', .5, .2, .2), ('d_misc0', .48, -.18, .2), ('drawing', .12, -.24, .26)): r = PRN[n]; h = w * (r[3] - r[1]) / (r[2] - r[0]); k.quad('prints', (-10.5 + dx - w / 2, .274, 1.62 + dz - h / 2), (-10.5 + dx + w / 2, .274, 1.62 + dz - h / 2), (-10.5 + dx + w / 2, .274, 1.62 + dz + h / 2), (-10.5 + dx - w / 2, .274, 1.62 + dz + h / 2), uv=n)
    for x in (-3.0, 14.7): k.extinguisher(x, .2)
    with k.at(-8.2, -1.8, FL, 180): k.radiator(1.1)
    with k.at(9.6, -1.8, FL, 180): k.radiator(1.1)
    with k.at(4.6, .12, FL): k.filing(3)
    k.phone  # wall phone by the chief's door
    with k.at(1.15, .32, 1.45, 0, rotx(D(90))): k.phone()
    for i, (x, y) in enumerate(((-7.2, -.6), (-6.4, -1.1), (3.1, -.4), (7.7, -1.2), (-1.4, -.2))): k.paper(x, y, FL, f'd_misc{i % 3}')
    with k.at(12.0, .05, FL, -8): k.crate(.7, .4, .4, 'stencil_c')

def vestibule():
    k.zone = 'vest'; k.tube_light(0, -4, CE, 90, 26); k.bulkhead(-1.92, -3.2, 2.2, 90)
    k.box('rubber', 0, -5.1, FL + .012, 1.5, .9, .024, .006)
    with k.at(1.6, -3.6, FL, 90): k.bench(1.7)
    for i in range(5): k.cyl('brushed', (-1.93, -5.2 + i * .35, 1.75), (-1.8, -5.2 + i * .35, 1.79), .009, seg=6, den=.3)
    k.coat(-1.86, -4.85, 1.75, 'cloth_blue'); k.coat(-1.86, -4.15, 1.75, 'cloth_olive', 1.0)
    for i in range(3): 
        with k.at(-1.7, -5.3 + i * .42, FL, 90): k.boots(0, 0, rnd.uniform(-8, 8))
    with k.at(1.82, -5.3, FL): k.box('steel_grey', 0, 0, .5, .24, .4, 1.0, .01); k.solid(0, 0, .5, .24, .4, 1, kind='metal')
    k.mark('doc_union_v', 0, 0, 0)

def locker_room():
    k.zone = 'locker'
    k.tube_light(-6.8, -4, CE, 0, 26); k.tube_light(-3.6, -4, CE, 0, 26)
    with k.at(-7.7, -5.55, FL, 180): k.lockers(5)
    with k.at(-5.5, -4.1, FL): k.bench(2.2)
    with k.at(-2.3, -4.2, FL, -90): k.radiator(1.4)
    for i in range(6): k.cyl('brushed', (-5.1 + i * .42, -5.83, 1.8), (-5.1 + i * .42, -5.7, 1.84), .009, seg=6, den=.3)
    for i, m in enumerate(('cloth_olive', 'cloth_blue', 'cloth_olive', 'cloth_blue')): k.coat(-5.1 + i * .5, -5.74, 1.8, m, .9 + .1 * (i % 2))
    for i in range(4): k.boots(-5.0 + i * .42, -5.45, 180 + rnd.uniform(-10, 10)) if False else None
    for i in range(4):
        with k.at(-5.0 + i * .45, -5.4, FL, 180 + rnd.uniform(-10, 10)): k.boots(0, 0)
    for i in range(3): k.box('wood', -8.75 + i * .1, -2.35 + .02 * i, 1.1, .08, .02, 1.9, .006); k.cyl('brushed', (-8.45 + i * .06, -2.2, FL), (-8.4 + i * .06, -2.12, 1.45), .009, seg=6, den=.3)
    k.mug(-5.0, -4.05, FL + .46); k.mark('kit1', -6.2, -4.1, FL + .46)

def bunk_room():
    k.zone = 'bunk'; window(-12.575, -6, 0); k.pendant(-14, -4, CE, .55, 26); k.pendant(-10.8, -4, CE, .55, 26); k.bulkhead(-10.2, -2.08, 2.35, 0, power=3)
    for x, m in ((-15.4, (1, 0)), (-13.2 - .85, (1, 1))): 
        with k.at(x, -4.7, FL): k.bunk(m)
    with k.at(-11.0, -4.78, FL): k.bunk((0, 1))
    with k.at(-9.4, -3.6, FL, -90): k.lockers(3)
    with k.at(-12.5, -5.45, FL): k.box('steel_green', 0, 0, .18, .8, .4, .36, .01); k.box('brushed', 0, -.21, .25, .08, .015, .05, .003); k.solid(0, 0, .18, .8, .4, .36, kind='metal')
    with k.at(-15.55, -2.6, FL, 90): k.box('wood', 0, 0, .25, .5, .42, .5, .008); k.desk_lamp(0, .08, .5); k.solid(0, 0, .25, .5, .42, .5, kind='wood')
    k.quad('prints', (-15.82, -4.95, 1.0), (-15.82, -5.25, 1.0), (-15.82, -5.25, 1.22), (-15.82, -4.95, 1.22), uv='drawing') if False else None
    with k.at(-15.815, -4.6, 1.35, 90): k.quad('prints', (-.17, 0, -.125), (.17, 0, -.125), (.17, 0, .125), (-.17, 0, .125), uv='drawing')
    k.paper(-12.5, -5.45, FL + .36, 'd_note', 12); k.mark('doc_note', -12.5, -5.45, FL + .42)

def mess():
    k.zone = 'mess'; window(4.4, -6, 0); window(7.6, -6, 0); k.pendant(4.4, -4.3, CE, .8, 26); k.pendant(7.4, -4.3, CE, .8, 26); k.bulkhead(9.92, -4.2, 2.3, -90, power=3)
    for x in (4.4, 7.4):
        with k.at(x, -4.4, FL): k.table(1.8, .8)
        for s in (-1, 1):
            for dx in (-.45, .45):
                if (x, s, dx) == (7.4, -1, .45):
                    with k.at(x + dx + .3, -4.4 + s * 1.0, FL, 130): k.chair(tipped=True)
                    continue
                with k.at(x + dx, -4.4 + s * (.62 + rnd.uniform(0, .12)), FL, (180 if s > 0 else 0) + 180 + rnd.uniform(-12, 12)): k.chair()
    z = FL + .74
    for x, y in ((3.9, -4.6), (4.8, -4.25), (7.0, -4.55), (4.75, -4.65)): k.plate(x, y, z); k.box('brushed', x + .17, y, z + .004, .014, .18, .004, .001, den=.3); k.mug(x + .2, y + .17, z)
    # the Tarsk team's radio and papers on the second table
    with k.at(7.75, -4.35, z, 8): k.box('steel_olive', 0, 0, .13, .42, .26, .26, .014); k.box('steel_dark', 0, -.13, .14, .36, .01, .2, .004); [k.cyl('black', (-.12 + i * .08, -.135, .18), (-.12 + i * .08, -.16, .18), .018, .015, 10, den=.3) for i in range(4)]; k.cyl('steel_dark', (.17, .08, .26), (.17, .08, 1.0), .006, seg=6); k.tube('black', [(-.18, -.14, .08), (-.25, -.2, .02), (-.3, -.1, .015), (-.36, -.16, .015)], .005, 5, .2)
    k.paper(7.05, -4.2, z, 'map', 6, .5); k.paper(7.2, -4.62, z + .003, 'd_union', -8); k.mark('doc_union', 7.2, -4.62, z + .06); k.mug(7.42, -4.1, z, 'steel_green')
    with k.at(5.4, -2.36, FL): pass
    with k.at(8.6, -2.42, FL, 180):   # galley
        k.box('steel_beige', 0, 0, .44, 2.2, .6, .86, .01); k.box('brushed', 0, 0, .885, 2.24, .64, .035, .006); k.solid(0, 0, .45, 2.2, .6, .9, kind='metal'); [k.box('brushed', -.8 + i * .55, -.31, .7, .16, .015, .015, .003) for i in range(4)]; [k.box('steel_beige', -.82 + i * .55, -.302, .42, .51, .012, .74, .006) for i in range(4)]
        k.box('steel_dark', .6, 0, .91, .6, .5, .02, .006); [k.cyl('black', (.45 + i * .3, 0, .92), (.45 + i * .3, 0, .93), .1, seg=18, den=.5) for i in range(2)]; k.lathe
        with k.at(.45, 0, .93): k.lathe('steel_blue', [(.001, 0), (.1, 0), (.105, .02), (.075, .2), (.06, .23), (.001, .24)], 18); k.tube('steel_blue', [(.09, 0, .06), (.15, 0, .16), (.17, 0, .19)], .014, 8, .3)
        k.shelf(2.0, .01, .01, 1) if False else None
        for z_ in (1.5, 1.85): k.box('steel_beige', 0, .2, z_, 2.0, .25, .025, .005); [k.can(-.85 + i * .1, .2, z_ + .012, rnd.choice(['brushed', 'steel_red', 'brushed', 'yellow'])) for i in range(rnd.randint(9, 17))]
    with k.at(2.55, -2.6, FL, 90): k.box('white', 0, 0, .8, .62, .62, 1.6, .05); k.box('brushed', .25, -.33, 1.1, .02, .03, .2, .005); k.solid(0, 0, .8, .62, .62, 1.6, kind='metal')
    k.clock(2.08, -4, 2.2, 90); k.sign('posture', 9.92, -3.0, 1.7, .5, -90); k.mark('kit2', 9.2, -2.45, FL + .95)

def store():
    k.zone = 'store'; k.tube_light(13, -4.2, CE, 0, 24)
    for x in (11.0, 12.4):
        with k.at(x, -5.62, FL, 180): k.shelf(1.2, 2.1, .4, 5, 'boxes')
    with k.at(15.4, -3.8, FL, -90): k.lathe('steel_beige', [(.001, 0), (.42, 0), (.42, 1.7), (.3, 1.85), (.001, 1.88)], 28); k.solid(0, 0, .9, .8, .8, 1.8, kind='metal'); k.valve(0, -.42, .5); k.pipe('galv', [(0, 0, 1.88), (0, 0, 2.5), (1.2, 0, 2.5)], .05)
    with k.at(14.2, -5.5, FL, 0): k.barrel('steel_blue')
    with k.at(10.6, -2.8, FL, 90): k.crate(.9, .6, .5, 'stencil_c')
    with k.at(10.6, -2.8, FL + .5, 98): k.crate(.6, .45, .35)
    k.mark('ammo1', 10.6, -3.5, FL); k.gas(15.6, -2.4); k.gas(15.3, -2.35, 'steel_red')

def ops():
    k.zone = 'ops'
    for y, xs in ((9.0, (-13, -10, -7)), (3.6, (-13, -10, -7))):
        for x in xs: k.tube_light(x, y, CE, 90, 34)
    window(-7.0 - .175 + .175, 12, 180, 1.8, blinds=True); window(-12.6 - .2, 12, 180, 1.8, blinds=True); window(-16, 9, -90); window(-16, 3.6, -90)
    k.bulkhead(-10, 11.75, 2.45, 0, power=5); k.bulkhead(-4.1, 7.6, 2.4, -90, power=5)
    for i, (x, s) in enumerate(((-13.4, ('c_radar2', 'c_term2')), (-11.5, ('c_fall', 'c_wave')), (-9.6, ('c_radar', 'c_term')))):
        with k.at(x, 9.7, FL): k.console_op(s)
        with k.at(x + rnd.uniform(-.2, .2), 8.75, FL, 180 + rnd.uniform(-40, 40)): k.chair(True)
    k.headset; 
    with k.at(-11.2, 9.42, FL + .75, 20): k.headset(0) if False else k.headset()
    for x, y, a in ((-13.6, 5.9, 0), (-10.2, 5.9, 0)):
        with k.at(x, y, FL, a):
            k.desk(1.6, .8); z = .75
            with k.at(-.4, .1, z, 12): k.crt('c_term2' if x < -12 else 'c_wave')
            with k.at(-.35, -.25, z, 8): k.keyboard()
            with k.at(.45, .12, z, -14): k.phone()
            k.paper(.2, -.18, z, 'd_misc2'); k.paper(.42, -.22, z, 'd_misc1'); k.mug(.05, .2, z)
        with k.at(x + .1, y - .85, FL, 170): k.chair()
    # plotting table with the marked chart
    with k.at(-7.0, 6.1, FL):
        k.box('steel_greygreen', 0, 0, .45, 1.9, 1.2, .8, .012); k.box('wood', 0, 0, .87, 2.1, 1.4, .05, .01); k.solid(0, 0, .45, 2.1, 1.4, .9, kind='wood'); r = PRN['map']; k.quad('prints', (-.82, -.62, .897), (.82, -.62, .897), (.82, .62, .897), (-.82, .62, .897), uv='map'); k.desk_lamp(-.9, .5, .895, 150)
        k.paper(.85, -.42, .895, 'd_log', -10, .24); k.mark('doc_log', .85, -.42, .96); k.box('brushed', .2, .1, .905, .3, .02, .01, .002); k.mug(-.7, -.5, .895); [k.cyl('red', (.02 + i * .035, .1 + i * .012, .9), (.02 + i * .035, .1 + i * .012, .92), .008, seg=8, den=.3) for i in range(11)]
    k.box('wood', -10.4, .53, 1.75, 2.9, .04, 1.7, .008); r = PRN['map']; k.quad('prints', (-9.02, .552, .97), (-11.78, .552, .97), (-11.78, .552, 2.53), (-9.02, .552, 2.53), uv='map') if False else k.quad('prints', (-9.05, .553, .95), (-11.75, .553, .95), (-11.75, .553, 2.55), (-9.05, .553, 2.55), uv='map')
    for y, o in ((1.0, 1), (1.5, None), (2.0, 2)): 
        with k.at(-15.5, y, FL, 90): k.filing(4, o)
    for y in (6.0, 7.1): 
        with k.at(-15.6, y + .2, FL, 90): k.shelf(1.0, 2.0, .32, 5)
    with k.at(-4.45, 9.4, FL, -90): k.teletype()
    with k.at(-4.45, 10.6, FL, -90): k.rack(['lamps', 'p_switch', 'p_jacks', 'p_jacks', 'p_blank', 'p_recv'])
    with k.at(-4.45, 11.25, FL, -90): k.rack(['p_blank', 'scope', 'p_meters', 'p_recv2', 'p_blank'])
    with k.at(-15.3, 11.3, FL, 0): k.radiator(.9)
    k.clock(-10, 11.81, 2.35 - .25) ; k.sign('posture', -4.09, 5.2, 1.65, .55, -90)
    for i in range(9): k.paper(rnd.uniform(-14, -6), rnd.uniform(1.4, 8.4), FL, f'd_misc{i % 3}')
    with k.at(-8.3, 4.6, FL, 140): k.chair(tipped=True)
    for x in (-10, ): k.box('white_wall', x, 7.6, 1.55, .34, .34, 2.8, .015); k.solid(x, 7.6, 1.5, .34, .34, 3, kind='wall')

def office():
    k.zone = 'office'; k.pendant(-.4, 3.0, CE, .7, 30); k.bulkhead(2.92, 1.5, 2.3, -90, power=3)
    with k.at(.6, 3.7, FL, 180):
        k.desk(1.7, .85, mat='wood', top='wood'); z = .75; k.desk_lamp(.6, .2, z, 30)
        with k.at(-.55, .15, z, -20): k.phone('black')
        k.paper(.0, -.1, z, 'd_dir', 6, .24); k.mark('doc_dir', 0, -.1, z + .06); k.paper(-.25, -.2, z, 'd_misc1'); k.mug(.3, .2, z); k.box('leather', 0, -.1, z + .001, .7, .5, .004, .001) if False else None
    with k.at(.6, 4.6, FL, 0): k.chair(True)
    with k.at(1.1, 2.6, FL, 150): k.chair()
    with k.at(2.7, 3.2, FL, -90): k.shelf(1.2, 2.1, .34, 5, mat='wood')
    with k.at(2.7, 4.5, FL, -90): k.shelf(1.0, 2.1, .34, 5, mat='wood')
    with k.at(-3.55, 4.9, FL, 90): k.box('steel_dark', 0, 0, .5, .7, .6, 1.0, .02); k.box('steel_grey', 0, -.31, .5, .6, .03, .88, .012); k.cyl('brushed', (.1, -.325, .55), (.1, -.36, .55), .05, seg=18, den=.5); k.valve(-.12, -.32, .55, 0, .06) ; k.solid(0, 0, .5, .7, .6, 1, kind='metal')
    with k.at(-3.5, 1.2, FL, 90): k.box('leather', 0, .05, .25, 1.6, .7, .34, .06); k.box('leather', 0, .34, .6, 1.6, .18, .6, .07); [k.box('leather', s * .78, .02, .42, .18, .74, .5, .07) for s in (-1, 1)]; k.solid(0, .05, .4, 1.7, .8, .8, see=True, kind='soft')
    k.quad('prints', (.75, 5.31, 1.35), (-.35, 5.31, 1.35), (-.35, 5.31, 2.19), (.75, 5.31, 2.19), uv='map') if False else k.quad('prints', (-.95, 5.313, 1.3), (.25, 5.313, 1.3), (.25, 5.313, 2.2), (-.95, 5.313, 2.2), uv='map'); k.box('wood', -.35, 5.318, 1.75, 1.3, .006, 1.0, .002)
    k.sign('calendar', 2.0, 5.315, 1.6, .34); k.clock(-3.91, 2.0 - .2, 2.3, 90)

def comms():
    k.zone = 'comms'
    for y in (2.6, 6.2, 9.8):
        for x in (6, 9.5, 13): k.tube_light(x, y, CE, 0, 26, COLD)
    k.bulkhead(9.5, 11.75, 2.45, 0); k.bulkhead(15.75, 4, 2.4, -90)
    sets = [['p_recv', 'p_recv2', 'p_jacks', 'lamps', 'p_blank', 'p_meters'], ['p_meters', 'p_blank', 'scope', 'p_switch', 'p_recv'], ['p_jacks', 'p_jacks', 'p_jacks', 'p_switch', 'p_blank', 'lamps'], ['p_meters2', 'p_recv2', 'lamps', 'p_blank', 'p_recv']]
    for r, (y, x0) in enumerate(((3.1, 11.2), (6.7, 11.2))):
        for i in range(6):
            with k.at(x0 + i * .62, y, FL): k.rack(sets[(i + r) % 4])
            with k.at(x0 + i * .62, y + .72, FL, 180): k.rack(sets[(i * 3 + r + 1) % 4])
    for i in range(7):
        with k.at(5.4 + i * .62, 11.55, FL): k.rack(sets[(i * 2 + 1) % 4], on='mains')
    for y in (4.2, 5.2):   # dead main transmitter
        with k.at(3.5, y, FL, 90): k.box('steel_greygreen', 0, .02, 1.0, .96, .7, 2.0, .014); k.box('steel_grey', 0, -.34, 1.5, .8, .02, .3, .004, faces={'y': ('prints_metal', 'p_meters')}); [k.box('black', -.25 + i * .1, -.335, .5, .05, .01, .6, .002) for i in range(6)]; k.valve(.25, -.33, 1.1, 0, .08); k.solid(0, .02, 1, .96, .7, 2, kind='metal')
    k.sign('s_hv', 3.88, 4.7, 1.75, .3, 90); k.mark('dead_tx', 4.0, 4.7, 1.3, 90)
    # main console: recorder, relay terminal, countdown
    with k.at(7.4, 7.7, FL):
        with k.at(-.85, 0, 0): k.console_op(('c_radar', 'c_term'))
        with k.at(.66, 0, 0): k.console_op(('c_fall', 'c_clock'))
        with k.at(1.95, .12, 0): k.reel_deck(); k.mark('deck', 0, .04, .92)
        with k.at(-.7, -.95, 0, 200): k.chair(True)
        with k.at(.8, -1.0, 0, 160): k.chair(True)
        with k.at(.1, -.22, .75, 30): k.headset()
        k.paper(-1.2, -.25, .75, 'd_misc0'); k.mug(-.35, -.3, .75)
    with k.at(6.6, 1.2, FL): k.table(1.6, .7); [k.box('card', -.5 + i * .3, .05, .74 + .05, .27, .27, .03 * (3 + i % 3), .004) for i in range(4)]; k.paper(.6, -.15, .74, 'd_misc2')
    k.clock(12.4, 11.81, 2.4 - .1); k.sign('posture', 15.81, 1.6, 1.65, .55, -90)
    k.box('galv', 9.5, 5.0, 2.62, 12.6, .4, .02, .003); [k.wire('black', (3.3, 4.86 + i * .055, 2.65), (15.7, 4.86 + i * .055, 2.65), 0, .02, seg=6) for i in range(6)]
    for x in (12.4, 14.2): k.tube('black', [(x, 5.0, 2.62), (x, 4.6, 2.5), (x, 4.0, 2.3), (x, 3.7, 2.1)], .03, 8, .4); k.tube('black', [(x + .3, 5.0, 2.62), (x + .3, 5.8, 2.45), (x + .3, 6.5, 2.2), (x + .3, 6.7, 2.1)], .03, 8, .4)
    for i in range(4): k.paper(rnd.uniform(5, 10), rnd.uniform(1.5, 6.5), FL, f'd_misc{i % 3}')
    k.mark('doc_t_radio', 0, 0, 0)

def vault():
    k.zone = 'vault'; k.bulkhead(-3.9, 6.0, 2.3, 90, power=4); k.bulkhead(1.0, 11.75, 2.3, 0, power=4); k.pendant(1.0, 8.6, CE, .5, 14)
    for x in (-.9, .2, 1.3):
        with k.at(x, 11.5, FL): k.box('galv_dark', 0, .1, 1.1, .9, .08, 2.1, .006); [k.wire(rnd.choice(['black', 'galv_dark', 'steel_red', 'black']), (-.4 + i * .09, .03, FL), (-.4 + i * .09 + rnd.uniform(-.02, .02), .03, 2.7), 0, .017, seg=6) for i in range(9)]; [k.box('steel_dark', 0, .02, .5 + j * .5, .88, .03, .05, .004) for j in range(4)]
    with k.at(1.9, 6.0, FL, 180):   # battery bank
        for i in range(4): k.box('black', -.6 + i * .4, 0, .2, .34, .3, .36, .012); [k.cyl('brushed', (-.6 + i * .4 + s * .1, 0, .38), (-.6 + i * .4 + s * .1, 0, .41), .02, seg=8, den=.3) for s in (-1, 1)]
        k.solid(0, 0, .2, 1.7, .32, .4, kind='metal')
    # Quennell's den: bedroll, tins, oil lamp, notebooks
    with k.at(.1, 6.25, FL): 
        X, Y = np.meshgrid(np.linspace(-1.0, 1.0, 25), np.linspace(-.36, .36, 11)); g = np.random.default_rng(2); Z_ = .13 * np.sqrt(np.clip(1 - (Y / .37) ** 2, 0, 1)) * np.clip((1.02 - abs(X)) / .1, 0, 1) ** .5 * (1 + .12 * np.sin(X * 13)) + g.normal(0, .006, X.shape); k.grid('sleeping', X, Y, Z_ + .01); k.box('linen', -.78, 0, .17, .34, .5, .1, .04)
    for i, (x, y) in enumerate(((1.55, 7.0), (1.68, 7.09), (1.5, 7.12), (1.6, 7.22), (1.74, 7.2))): k.can(x, y, FL, 'yellow' if i % 2 else 'brushed')
    with k.at(1.2, 7.05, FL): lantern(); 
    k.paper(.95, 6.9, FL, 'd_misc1'); k.box('steel_blue', .8, 7.1, FL + .012, .2, .27, .024, .004); k.mug(1.35, 7.25, FL)
    # stair guard and stairs down
    for y in (6.5, 7.9, 9.3, 10.8): k.cyl('yellow', (-1.6, y, FL), (-1.6, y, FL + 1.05), .022, seg=8, den=.5)
    for z in (.55, 1.05): k.cyl('yellow', (-1.6, 6.5, FL + z), (-1.6, 10.8, FL + z), .02, seg=8, den=.5)
    k.solid(-1.6, 8.65, FL + .55, .08, 4.4, 1.1, see=True, kind='metal'); k.cyl('yellow', (-3.85, 10.82, FL + 1.05), (-1.6, 10.82, FL + 1.05), .02, seg=8); k.solid(-2.7, 10.85, FL + .55, 2.3, .08, 1.1, see=True, kind='metal')
    stairs(-3.85, -1.65, 6.5, 11.4, FL, -3.0, 'tun'); k.sign('s_vault', -.5, 5.485, 2.2, .6, 180)
    k.mark('doc_q', .8, 7.1, FL + .05)

def lantern(power=7):
    k.cyl('steel_green', (0, 0, 0), (0, 0, .05), .075, seg=16); k.cyl('steel_green', (0, 0, .05), (0, 0, .08), .05, seg=14); k.cyl('bulb_lantern', (0, 0, .1), (0, 0, .17), .022, .008, 10, 0, den=.3); k.lathe('steel_green', [(.055, .22), (.05, .25), (.02, .28), (.001, .285)], 14)
    for i in range(4): a = i * math.pi / 2; k.cyl('steel_dark', (math.cos(a) * .055, math.sin(a) * .055, .06), (math.cos(a) * .055, math.sin(a) * .055, .23), .004, seg=5, den=.3)
    k.tube('steel_dark', [(-.055, 0, .22), (-.05, 0, .33), (0, 0, .37), (.05, 0, .33), (.055, 0, .22)], .004, 5, .3); k.light('point', 0, 0, .16, (1, .52, .2), power, 'base', size=(.03, .03), glow=.5, name='flame')

def stairs(x0, x1, y0, y1, za, zb, zone, up=False):
    """Concrete flight between (y0, za) and (y1, zb) plus side walls."""
    n = 18
    with k.ctx(zone=zone, atlas='tun'):
        for i in range(n):
            a, b = i / n, (i + 1) / n; ya, yb = y0 + (y1 - y0) * a, y0 + (y1 - y0) * b; z = za + (zb - za) * (b if zb < za else b)
            zz0 = za + (zb - za) * a
            if zb < za: k.quad('concrete', (x0, ya, z), (x1, ya, z), (x1, yb, z), (x0, yb, z)); k.quad('concrete', (x1, ya, z), (x0, ya, z), (x0, ya, zz0), (x1, ya, zz0)); k.box('yellow', (x0 + x1) / 2, ya + .03, z + .001, x1 - x0, .05, .008, .001) if False else None
            else: k.quad('concrete', (x0, ya, z), (x1, ya, z), (x1, yb, z), (x0, yb, z)); k.quad('concrete', (x0, ya, zz0), (x1, ya, zz0), (x1, ya, z), (x0, ya, z))
        k.floor(x0, y0, x1, y1, za, zb)
    k.zone = 'vault' if zone == 'tun' and zb < za else k.zone

# ============================================================ TUNNEL
def tunnel():
    F, C = -3.0, -.72; T = ('tun', 'tun')
    with k.ctx(zone='tun', atlas='tun'):
        def lining(p0, p1, z0, z1, ops=(), zn='tun'): k.wall(p0, p1, z0, z1, .3, ops, ('dark', 'form_in'), (None, None), [z0 + .5], ends=False, lz=(zn, 'tun'), rz=(zn, 'tun'), trim='concrete')
        # stairwell under the vault (walls sit just outside the clear width)
        lining((-1.5, 6.5), (-1.5, 28), F, C); lining((-4.0, 28), (-4.0, 6.35), F, C); lining((-4.0, 6.35), (-1.5, 6.35), F, .1)
        for x in (-3.85, -1.65):  # stairwell sides between tunnel ceiling and vault floor
            s = 1 if x < -2 else -1; a, b = (6.5, 10.8); q = [(x, b, C), (x, a, C), (x, a, FL), (x, b, FL)]; k.quad('form_in', *(q if s > 0 else [q[1], q[0], q[3], q[2]]))
        k.quad('form_in', (-3.85, 10.8, C), (-1.65, 10.8, C), (-1.65, 10.8, FL), (-3.85, 10.8, FL)) if False else k.quad('form_in', (-1.65, 10.8, C), (-1.65, 10.8, FL), (-3.85, 10.8, FL), (-3.85, 10.8, C)) 
        fl = lambda x0, y0, x1, y1, c=C, m='floor_wet': (k.quad(m, (x0, y0, F), (x1, y0, F), (x1, y1, F), (x0, y1, F)), k.floor(x0, y0, x1, y1, F), k.quad('form_in', (x0, y1, c), (x1, y1, c), (x1, y0, c), (x0, y0, c)))
        fl(-3.85, 11.4, -1.65, 28.15); k.quad('form_in', (-3.85, 11.4, C), (-1.65, 11.4, C), (-1.65, 10.8, C), (-3.85, 10.8, C))
        ZONES['tun'] = [-4.1, 5.9, -3.4, 8.2, 58.4, -.2]
        for y in (15.5, 22.5): k.box('form_in', -2.75, y, C - .08, 2.2, .3, .16, .01)
        for i, y in enumerate((13.0, 19.0, 25.5)): k.bulkhead(-1.72, y, -1.25, -90, (1, .55, .24), 7, mat='bulb_lantern')
        k.pipe('steel_beige', [(-3.7, 7.5, -1.0), (-3.7, 27.9, -1.0), (-3.7, 29.5, -1.0)], .09, seg=12); k.pipe('steel_red', [(-3.72, 11.5, -1.3), (-3.72, 29, -1.3)], .045); k.pipe('galv', [(-3.74, 11.5, -1.45), (-3.74, 29, -1.45)], .03); [k.box('steel_dark', -3.76, y, -1.2, .12, .05, .7, .006) for y in np.arange(12, 28, 2.5)]
        for i in range(5): k.wire('black', (-1.72, 11.6, -.95 - i * .06), (-1.72, 28, -.95 - i * .06), .0, .018, seg=6)
        # pump room
        P0, P1, PC = (-6, 28.3), (8.2, 35), -.15; Zp = ('pump', 'tun'); W = lambda a, b, ops=(): k.wall(a, b, F, PC, .3, ops, ('dark', 'form_in'), (None, None), [F + .5], ends=False, lz=Zp, rz=Zp, trim='concrete')
        W((-6, 28.15), (8.2, 28.15), [(3.25, 2.2, F, C)]); W((8.2, 28.15), (8.2, 35)); W((8.2, 35), (-6, 35), [(2.2, 2.2, F, C)]); W((-6, 35), (-6, 28.15))
    with k.ctx(zone='pump', atlas='tun'):
        k.quad('floor_wet', (-6, 28.15, F), (8.2, 28.15, F), (8.2, 35, F), (-6, 35, F)); k.floor(-6, 28, 8.2, 35.2, F); k.quad('form_in', (-6, 35, PC), (8.2, 35, PC), (8.2, 28.15, PC), (-6, 28.15, PC)); ZONES['pump'] = [-6, 28.15, -3.4, 8.2, 35, 0]
        for x in (-1.2, 3.4):
            with k.at(x, 31.6, F): k.box('concrete', 0, 0, .15, 1.4, 2.4, .3, .02); k.cyl('steel_greygreen', (0, -.9, .8), (0, .3, .8), .36, seg=24); k.cyl('steel_grey', (0, .3, .8), (0, .5, .8), .2, seg=18); k.lathe; k.cyl('steel_greygreen', (0, .5, .75), (0, .95, .75), .45, seg=24); k.pipe('steel_beige', [(0, .72, 1.1), (0, .72, 2.4), (0, 3.2, 2.4)], .12, seg=12); k.valve(0, .55, 1.7, 0, .16); [k.box('steel_greygreen', 0, -.8 + i * .16, 1.17, .5, .05, .04, .008) for i in range(6)]; k.solid(0, 0, .65, 1.4, 2.4, 1.3, kind='metal')
        for x in (-4.4, 6.6): k.box('concrete', x, 31.6, -1.55, .5, .5, 2.9, .02); k.solid(x, 31.6, -1.55, .5, .5, 2.9, kind='wall')
        with k.at(-5.4, 34.2, F): k.barrel('steel_blue')
        with k.at(-5.35, 33.5, F): k.barrel('steel_red')
        with k.at(-5.2, 29.4, F, 80): k.crate(.9, .6, .55, 'stencil_c')
        with k.at(7.6, 29.2, F, -90): k.lockers(2) if False else k.shelf(1.4, 1.9, .4, 4, 'boxes')
        k.bulkhead(-5.82, 31.5, -.9, 90, (1, .55, .24), 11, mat='bulb_lantern'); k.bulkhead(8.02, 32.5, -.9, -90, (1, .55, .24), 11, mat='bulb_lantern'); k.bulkhead(1.2, 34.82, -.8, 0, (1, .55, .24), 11, mat='bulb_lantern')
        k.pipe('steel_beige', [(-5.8, 28.6, -.6), (8.0, 28.6, -.6)], .1, seg=12); k.sign('s_hv', 1.2, 34.83, -1.6, .34); k.mark('ammo2', -5.2, 30.2, F)
    with k.ctx(zone='tun', atlas='tun'):
        lining((7.25, 35), (7.25, 50), F, C); lining((4.75, 50), (4.75, 35), F, C); fl(4.9, 35.0, 7.1, 50)
        for y in (38, 44.5, 49.3): k.bulkhead(7.06, y, -1.25, -90, (1, .55, .24), 7, mat='bulb_lantern')
        k.pipe('steel_beige', [(5.05, 34.5, -1.0), (5.05, 50, -1.0)], .09, seg=12); [k.wire('black', (7.05, 35.3, -.95 - i * .06), (7.05, 50, -.95 - i * .06), 0, .018, seg=6) for i in range(5)]
        # flight up into the hatch shed
        stairs(4.9, 7.1, 50, 54.8, F, .1, 'tun'); k.quad('concrete', (4.9, 54.8, .1), (7.1, 54.8, .1), (7.1, 57.85, .1), (4.9, 57.85, .1)); k.floor(4.9, 54.8, 7.1, 58.8, .1)
        k.wall((7.25, 50), (7.25, 58), F, 2.5, .3, (), ('form_in', 'form_in'), (None, None), [0], ends=False, lz=('shed2', 'tun')); k.wall((4.75, 58), (4.75, 50), F, 2.5, .3, (), ('form_in', 'form_in'), (None, None), [0], ends=False, lz=('shed2', 'tun')); k.wall((4.75, 50), (7.25, 50), C, 2.5, .3, (), ('form_in',), (None,), ends=False, lz=('shed2', 'tun')); k.wall((7.25, 58), (4.75, 58), -.1, 2.5, .2, [(1.25, 1.0, .1, 2.2)], ('form_in',), (None,), ends=False, lz=('shed2', 'tun'), trim='steel_dark')
        k.quad('form_in', (4.9, 57.9, 2.5), (7.1, 57.9, 2.5), (7.1, 50.1, 2.5), (4.9, 50.1, 2.5)); ZONES['shed2'] = [4.7, 50.4, -2.2, 7.3, 58, 2.7]; k.bulkhead(4.92, 56.4, 1.9, 90, (1, .33, .12), 5)
    with k.ctx(zone='ext', atlas='ext'):   # shed shell
        for a, b, o in (((4.6, 50), (4.6, 58.1), ()), ((7.4, 58.1), (7.4, 50), ()), ((7.4, 49.85), (4.6, 49.85), ()), ((4.6, 58.1), (7.4, 58.1), [(1.4, 1.0, .1, 2.2)])): k.wall(a, b, -.6, 2.7, .04, o, ('siding',), (None,), ends=False, col=False)
        k.box('dark', 6, 54, 2.76, 3.2, 8.7, .14, .02); k.snowcap(4.4, 49.65, 7.6, 58.35, 2.83, .26, 21, .4)
    k.zone = 'shed2'; doorway('x', 6, 58.05, 1.0, 2.1, .1, .25); door('hatch', 'x', 6, 58.05, 'door_steel_s', 1.0, .1, exterior=True, lock='')

# ============================================================ OUTBUILDINGS
def generator():
    x0, y0, x1, y1 = -28, -26, -20, -20
    with k.ctx(zone='gen', atlas='int'):
        E = ('ext', 'ext'); kw = dict(z0=-.3, z1=3.0, th=.25, bands=BAND, ends=False, lz=('gen', 'int'), rz=E); a = ('dado_blue', 'white_wall'); b = ('form', 'form')
        k.wall((x0 - .12, y0), (x1 + .12, y0), ops=(), left=a, right=b, **kw); k.wall((x1, y0), (x1, y1), ops=[(3, 1.0, .1, 2.2)], left=a, right=b, trim='steel_dark', **kw); k.wall((x1 + .12, y1), (x0 - .12, y1), ops=[(4, 1.4, 1.5, 2.3)], left=a, right=b, trim='steel_dark', **kw); k.wall((x0, y1), (x0, y0), ops=(), left=a, right=b, **kw)
        k.quad('concrete', (x0, y0, .1), (x1, y0, .1), (x1, y1, .1), (x0, y1, .1)); k.floor(x0, y0, x1 + .3, y1, .1); k.quad('concrete', (x0, y1, 3), (x1, y1, 3), (x1, y0, 3), (x0, y0, 3)); ZONES['gen'] = [x0, y0, -.3, x1, y1, 3.2]
    k.zone = 'gen'; k.atlas = 'props'
    with k.at(-24.6, -23, .1, 90):   # diesel set
        k.box('concrete', 0, 0, .12, 1.5, 3.6, .24, .02); k.box('steel_green', 0, 0, .34, .8, 3.3, .2, .02); k.box('steel_green', 0, -.4, .85, .66, 1.5, .85, .04); [k.box('steel_green', 0, -1.0 + i * .24, 1.34, .3, .19, .13, .02) for i in range(6)]; [k.pipe('steel_dark', [(.33, -1.0 + i * .24, 1.1), (.46, -1.0 + i * .24, 1.1), (.46, -1.0 + i * .24, 1.3)], .028, .04) for i in range(6)]; k.cyl('steel_dark', (.46, -1.1, 1.34), (.46, .3, 1.34), .06, seg=12); k.pipe('steel_dark', [(.46, .3, 1.34), (.46, .7, 1.34), (.46, .7, 2.7), (.46, 3.0, 2.7)], .075, seg=12)
        k.cyl('steel_grey', (0, .45, .85), (0, 1.5, .85), .42, seg=26); k.cyl('steel_dark', (0, 1.5, .85), (0, 1.58, .85), .3, seg=22); k.box('steel_green', 0, -1.45, .95, .95, .2, 1.1, .02); [k.box('black', 0, -1.56, .5 + i * .07, .8, .02, .03, .003) for i in range(13)]; k.cyl('yellow', (-.36, -.5, .7), (-.36, .1, .7), .09, seg=14); k.solid(0, 0, .75, 1.3, 3.5, 1.5, kind='metal')
    with k.at(-20.45, -21.0, .1, -90) if False else k.at(-24, -20.32, .1, 0):
        k.box('steel_grey', 1.9, 0, 1.0, 1.5, .34, 1.9, .012); k.box('steel_grey', 1.9, -.18, 1.55, 1.3, .02, .325, .004, faces={'y': ('prints_metal', 'p_meters')}); k.box('steel_grey', 1.9, -.18, .55, 1.3, .02, .325, .004, faces={'y': ('prints_metal', 'p_switch')}); k.box('black', 1.9, -.19, 1.06, .34, .04, .42, .01); k.solid(1.9, 0, 1, 1.5, .34, 2, kind='metal'); k.mark('breaker', 1.9, -.22, 1.06); k.sign('s_hv', 3.0, .18, 1.6, .34)
    window(-24, -20, 180, 1.4, 1.5, .8); k.tube_light(-24, -23, 3, 0, 40); k.bulkhead(-27.85, -23, 2.2, 90); k.sign('s_gen', -19.86, -21.8, 1.75, .8, 90)
    for i in range(3):
        with k.at(-27.4, -25.4 + i * .62, .1): k.barrel(['steel_red', 'steel_blue', 'steel_red'][i])
    with k.at(-22.0, -25.5, .1, 180): k.shelf(1.4, 2.0, .4, 5, 'boxes')
    k.pipe('steel_red', [(-27.85, -21, .5), (-26, -21, .5), (-26, -21.6, .5), (-25.4, -22.6, .5)], .03); k.mark('kit3', -22.3, -24.9, .1)
    with k.ctx(zone='ext', atlas='ext'):
        k.box('dark', -24, -23, 3.1, 8.7, 6.7, .16, .02); k.snowcap(-28.3, -26.3, -19.7, -19.7, 3.16, .28, 31, .6); k.pipe('steel_dark', [(-27.9, -23.46, 2.8), (-28.4, -23.46, 2.8), (-28.4, -23.46, 4.4)], .08, seg=12); k.lathe
        with k.at(-19.75, -23, 2.5, 90): k.box('steel_dark', 0, -.2, 0, .3, .2, .1, .02); k.box('bulb_sodium', 0, -.2, -.055, .22, .14, .02, .004); k.light('spot', 0, -.25, -.1, WARM, 90, angle=140, down=(0, -.4, -1), glow=1.0, name='warm')
        k.box('concrete', -19.4, -23, .0, 1.0, 1.5, .2, .02); k.floor(-19.95, -23.75, -18.9, -22.25, .1)
        for y in (-18, -12):   # day tanks
            with k.at(-33, y, 0): k.cyl('steel_grey', (-2.2, 0, 1.5), (2.2, 0, 1.5), 1.05, seg=30, b=.08, den=.6); [k.prism('concrete', [(-.9, -.4), (.9, -.4), (.75, .75), (-.75, .75)], sx * 1.4 - .15, sx * 1.4 + .15) for sx in (-1, 1)]; k.snowcap(-2.1, -.62, 2.1, .62, 2.42, .2, int(abs(y)), .3); k.cyl('steel_dark', (.8, 0, 2.5), (.8, 0, 2.9), .22, seg=14); k.solid(0, 0, 1.3, 4.4, 2.1, 2.6, kind='metal')
        k.pipe('steel_red', [(-33, -13.2, .5), (-33, -13.8, .3), (-29.5, -13.8, .3), (-29.5, -21, .3), (-28.1, -21, .3)], .04)
    k.zone = 'gen'; doorway('y', -20, -23, 1.0, 2.1, .1, .25); door('gen', 'y', -20, -23, 'door_steel_s', 1.0, .1, exterior=True, flip=True)

def compound():
    k.zone = k.atlas = 'ext'
    for a, b in ((-46, -31.2), (-28.4, -3.6), (3.6, 46)):
        with k.at(0, -42, 0): k.fence(a, b)
    with k.at(-29.8, -42.3, -.1, 12): k.quad('chain', (-1.3, 0, .1), (1.2, -.5, .05), (1.1, -1.0, .9), (-1.2, -.7, 1.0), den=.3)
    for x, s in ((-46, 1), (46, -1)):
        with k.at(x, -8, 0, 90): k.fence(-34, 34)
    with k.at(0, 26, 0, 180): k.fence(-46, 46)
    k.solid(0, 26, 3, 92, .4, 8, see=True); [k.solid(s * 46, -8, 3, .4, 68, 8, see=True) for s in (-1, 1)]
    # gate: posts, boom, guard hut, sandbags, brazier
    for s in (-1, 1): k.box('concrete', s * 3.75, -42, 1.2, .4, .4, 2.8, .02); k.solid(s * 3.75, -42, 1.2, .4, .4, 2.8, kind='concrete')
    with k.at(-3.3, -42.3, 1.0, 0, roty(D(-52))): k.cyl('red', (0, 0, 0), (5.6, 0, 0), .05, .035, 10); [k.cyl('white', (.6 + i * 1.1, 0, 0), (1.15 + i * 1.1, 0, 0), .052, seg=10, b=0) for i in range(5)]; k.box('concrete', -.55, 0, 0, .5, .3, .4, .02)
    k.box('steel_grey', -3.3, -42.3, .5, .25, .25, 1.1, .01)
    with k.at(5.7, -43.1, 0):
        for (a, b, ops) in (((-1.2, -1.2), (1.2, -1.2), [(1.2, 1.2, 1.1, 2.0)]), ((1.2, -1.2), (1.2, 1.2), []), ((1.2, 1.2), (-1.2, 1.2), []), ((-1.2, 1.2), (-1.2, -1.2), [(1.2, .9, .1, 2.1)])): k.wall(a, b, -.2, 2.4, .1, ops, ('planks',), ('siding',), trim='wood', lz=('hutg', 'ext'))
        k.quad('planks', (-1.2, -1.2, .1), (1.2, -1.2, .1), (1.2, 1.2, .1), (-1.2, 1.2, .1)); k.floors.append([4.5, -44.3, 6.9, -41.9, .1, .1, 'wood']); k.box('dark', 0, 0, 2.45, 2.8, 2.8, .1, .01); k.snowcap(-1.4, -1.4, 1.4, 1.4, 2.5, .2, 41, .35)
        with k.at(.6, .5, .1, 180): k.desk(1.0, .5, .72, False, True, 'wood', 'wood'); 
        with k.at(.75, .55, .82): lantern(8)
        k.mark('ammo0', .35, .45, .84)
    with k.at(-6.4, -43.0, ground(-6.4, -43) - .05, 0): k.sandbags(5, 4)
    with k.at(8.6, -44.6, ground(8.6, -44.6) - .05, 20): k.sandbags(4, 3)
    with k.at(2.6, -45.2, ground(2.6, -45.2)): k.barrel('steel_dark', False); k.quad('embers', (-.2, -.2, .8), (.2, -.2, .8), (.2, .2, .8), (-.2, .2, .8)); [k.box('wood', rnd.uniform(-.1, .1), rnd.uniform(-.1, .1), .84, .05, .5, .05, .01) for _ in range(4)]; k.light('point', 0, 0, 1.15, (1, .42, .12), 60, 'base', size=(.18, .18), glow=1.4, name='fire'); k.mark('fire', 0, 0, .85)
    for x, y, w in ((8, -13.5, 200), (-14.5, -17, 150), (17, -35, 160), (-9, -35, 20), (21, 7, 120)):
        with k.at(x, y, ground(x, y), w): k.light_pole()
    with k.at(8.6, -23.5, ground(8.6, -23.5), 74): k.truck()
    with k.at(27, 2, 0): k.mast()
    with k.at(-30, 4, 0): k.radome()
    # open vehicle shed
    with k.at(26, -25, 0):
        for x in (-5, -1.7, 1.7, 5):
            for y in (-4.4, 4.4): k.box('steel_grey', x, y, 1.7, .18, .18, 3.6, .01); k.solid(x, y, 1.7, .2, .2, 3.6, kind='metal')
        with k.ctx(den=.6):
            for i in range(28): 
                x = -5.4 + i * .4; k.box('galv_dark', x, 0, 3.55 + .04 * (i % 2), .4, 9.6, .03, .01); k.box('galv_dark', x, -4.55 - .03 * (i % 2), 1.7, .4, .03, 3.6, .01)
            for i in range(23): y = -4.4 + i * .4; k.box('galv_dark', 5.2 + .03 * (i % 2), y, 1.7, .03, .4, 3.6, .01)
        k.solid(0, -4.55, 1.7, 11, .2, 3.6, kind='metal'); k.solid(5.2, 0, 1.7, .2, 9, 3.6, kind='metal'); k.snowcap(-5.6, -4.8, 5.6, 4.8, 3.62, .28, 51, .7)
        with k.at(-1.6, -.4, 0, 180): k.snowcat()
        with k.at(3.6, -3.4, 0): k.crate(1.2, .8, .8, 'stencil_c')
        with k.at(3.7, -3.3, .8, 12): k.crate(.8, .5, .45)
        for i in range(3): 
            with k.at(4.4, -1.2 + i * .65, 0): k.barrel('steel_blue' if i % 2 else 'steel_red')
        k.bulkhead(0, -4.4, 2.6, 180, power=6)
    # yard cover
    for x, y, a, s in ((-6.2, -17.5, 14, 1), (-7.4, -16.7, -8, .8), (4.6, -31, 30, 1), (-14.6, -29.4, 5, 1), (-13.3, -29.7, 20, .8), (14.6, -12.4, 0, 1), (11.0, -9.6, 85, 1), (-20, -9, 40, 1), (19, -6, 10, 1)):
        z = ground(x, y) - .05
        with k.at(x, y, z, a): k.crate(1.4 * s, 1.0 * s, 1.0 * s, 'stencil_t' if y < -28 or x > 10 else 'stencil_c'); k.snowcap(-.7 * s, -.5 * s, .7 * s, .5 * s, 1.0 * s, .12, int(x * 7) % 50 + 1, .2)
    for x, y in ((-4.9, -18.6), (13.6, -13.5), (14.2, -14.0), (-21, -10.4), (-16.8, -4.6), (-17.2, -3.9)):
        with k.at(x, y, ground(x, y) - .03): k.barrel(rnd.choice(['steel_blue', 'steel_red', 'steel_grey']))
    with k.at(-24, -8.5, ground(-24, -8.5), 60): k.cyl('planks', (-.4, 0, .75), (-.32, 0, .75), .75, seg=28); k.cyl('planks', (.32, 0, .75), (.4, 0, .75), .75, seg=28); k.cyl('black', (-.32, 0, .75), (.32, 0, .75), .52, seg=24); k.solid(0, 0, .75, .9, 1.4, 1.5, kind='wood')
    for x, y, a in ((-11, -11.5, 0), (3.6, -13.2, 90)):
        with k.at(x, y, ground(x, y) - .05, a): k.sandbags(5, 5)

def approach():
    k.zone = k.atlas = 'ext'
    with k.at(-9.6, -80, ground(-9.6, -80) - .22, 158, rotx(D(4)) @ roty(D(-6))): k.snowcat(); 
    k.solid(-9.6, -80, 1.2, 2.4, 4, 2.6, yaw=158, kind='metal'); k.snowcap(-10.3, -80.6, -8.9, -79.0, ground(-9.6, -80) + 2.0, .16, 61, .2)
    k.mark('cat1', -8.0, -79.2, 1.1); z = ground(-7.2, -78.2)
    with k.at(-7.0, -78.0, z, 25): k.crate(.8, .5, .42, 'stencil_c'); k.paper(0, 0, .42, 'd_evac', 10, .24)
    k.mark('doc_evac', -7.0, -78.0, z + .5)
    with k.at(4.8, -70, ground(4.8, -70), -12): k.cyl('galv_dark', (-.7, 0, -.3), (-.7, 0, 2.0), .03, seg=8); k.cyl('galv_dark', (.7, 0, -.3), (.7, 0, 2.0), .03, seg=8); k.sign('s_halyard', 0, -.035, 1.7, 1.7); k.snowcap(-.85, -.08, .85, .08, 1.93, .07, 3, .1, .05)
    for i, y in enumerate(range(-112, -46, 11)):     # line of poles along the road
        x = 8.2 + math.sin(y * .06) * 1.2; z = ground(x, y); k.cyl('planks', (x, y, z - .5), (x, y, z + 7), .13, .1, 10); k.box('planks', x, y, z + 6.5, 1.5, .1, .1, .01); PO.append((x, y, z + 6.62)); k.solid(x, y, z + 2, .28, .28, 5, kind='wood')
    for (a, b) in zip(PO, PO[1:]):
        for dx in (-.65, .65): k.wire('black', (a[0] + dx, a[1], a[2]), (b[0] + dx, b[1], b[2]), .35, .012, 9)
    for s in (-1, 1): k.solid(s * 34, -84, 4, 1, 86, 16, see=True)
    k.solid(0, -118, 4, 70, 1, 16, see=True)
    k.mark('start', 1.2, -110, ground(1.2, -110), 4)
PO = []

def field():
    k.zone = k.atlas = 'ext'
    for s in (-1, 1): k.solid(s * 34, 82, 4, 1, 112, 16, see=True)
    k.solid(0, 27.4, 5.6, 92, 1, 12, see=True); k.solid(0, 131, 4, 70, 1, 12, see=True)
    P = [(x, y) for y in (64, 76, 88, 100) for x in (-20, 20)]
    for x, y in P:
        z = ground(x, y)
        with k.at(x, y, z): 
            k.cyl('planks', (0, 0, -.6), (0, 0, 9), .16, .11, 12); k.solid(0, 0, 2, .34, .34, 5, kind='wood')
            for i in range(3): k.cyl('galv_dark', (0, -2.4 + i * .5, 8.6 - i * .02), (0, 2.4 - i * .5, 8.6 - i * .02), .03, seg=6); 
            for a in range(3): t = a * 2.094 + .5; k.wire('galv_dark', (0, 0, 8.2), (math.cos(t) * 5, math.sin(t) * 5, -.3), .15, .011, 5)
            k.box('steel_grey', 0, -.22, 1.4, .3, .18, .4, .012)
    for y in (64, 76, 88, 100): za, zb = ground(-20, y), ground(20, y); [k.wire('black', (-20, y + d, za + 8.6), (20, y + d, zb + 8.6), .9, .01, 12) for d in (-1.8, 0, 1.8)]
    # cable stakes, every third one with a red lamp
    n = 0
    for (ax, ay), (bx, by) in zip(TRACK, TRACK[1:]):
        L = math.hypot(bx - ax, by - ay); m = int(L / 3.4)
        for i in range(m):
            t = (i + .5) / m; x, y = ax + (bx - ax) * t - 1.7, ay + (by - ay) * t; z = ground(x, y); k.cyl('yellow', (x, y, z - .4), (x + .03, y, z + 1.15), .022, seg=8); k.box('yellow', x, y, z + 1.0, .1, .012, .16, .003)
            ST.append((x, y, z + .8)); n += 1
            if n % 4 == 0: k.cyl('bulb_red', (x + .03, y, z + 1.16), (x + .03, y, z + 1.27), .045, .03, 10); k.light('point', x + .03, y, z + 1.35, (1, .16, .07), 9, 'base', size=(.05, .05), glow=.9, name='stake')
    for a, b in zip(ST, ST[1:]): k.wire('black', a, b, .12, .012, 5)
    for x, y, a in ((-8.5, 70, 20), (9.5, 72, 100), (-13, 84, 60), (3.6, 84, 10), (11.5, 90, 40), (-9.5, 95, 0), (-2.6, 103.5, 30)):
        with k.at(x, y, ground(x, y) - .05, a): (k.sandbags(4, 4) if (int(x) % 3 == 0) else (k.crate(1.5, 1.1, 1.05, 'stencil_c'), k.snowcap(-.75, -.55, .75, .55, 1.05, .14, 7, .25)))
    for y in (124.5, 126): k.cyl('planks', (13.5, y, -1.6), (13.5, y, .5), .1, seg=10); k.cyl('planks', (15.7, y, -1.6), (15.7, y, .5), .1, seg=10)
    for i in range(16): k.box('planks', 14.6, 119.2 + i * .5, -.1 - .02 * (i % 3), 2.5, .42, .07, .008)
    with k.at(1.2, 119.5, ground(1.2, 119.5), 180): k.cyl('galv_dark', (0, 0, -.4), (0, 0, 1.6), .03, seg=8); k.sign('s_ice', 0, -.035, 1.45, .8)
    k.mark('shed_out', 6, 60, .1)
ST = []

def hut():
    cx, cy = 6, 112
    with k.ctx(zone='hut', atlas='tun'):
        E = ('ext', 'ext'); W = lambda a, b, ops=(): k.wall(a, b, -.2, 2.6, .16, ops, ('planks',), ('siding',), ends=False, lz=('hut', 'tun'), rz=E, trim='wood')
        W((2.9, 109.5), (9.1, 109.5), [(1.9, 1.0, .1, 2.2)]); W((9, 109.5), (9, 114.5), [(2.6, 1.2, 1.0, 1.9)]); W((9.1, 114.5), (2.9, 114.5), [(2.2, 1.4, 1.0, 1.9)]); W((3, 114.5), (3, 109.5))
        k.quad('planks', (3, 109.5, .1), (9, 109.5, .1), (9, 114.5, .1), (3, 114.5, .1)); k.floor(3, 109.2, 9, 114.5, .1, kind='wood'); k.quad('siding', (3, 114.5, 2.6), (9, 114.5, 2.6), (9, 109.5, 2.6), (3, 109.5, 2.6)); ZONES['hut'] = [3, 109.5, -.2, 9, 114.5, 2.8]
        for x in (4.5, 6, 7.5): k.box('planks', x, 112, 2.5, .14, 5, .16, .01)
        with k.at(3.65, 111.6, .1, 90):   # stove
            k.lathe('steel_dark', [(.001, .14), (.27, .14), (.3, .2), (.31, .5), (.27, .85), (.29, .88), (.001, .9)], 24); [k.cyl('steel_dark', (math.cos(a) * .2, math.sin(a) * .2, 0), (math.cos(a) * .16, math.sin(a) * .16, .16), .02, seg=6) for a in (.8, 2.4, 3.9, 5.5)]; k.cyl('steel_dark', (0, .08, .88), (0, .08, 2.5), .075, seg=14); k.box('steel_dark', 0, -.3, .42, .28, .04, .24, .02); [k.box('embers', 0, -.322, .36 + i * .05, .18, .004, .014, .001) for i in range(4)]
            k.light('point', 0, -.42, .42, (1, .38, .12), 34, 'base', size=(.12, .12), glow=.7, name='fire'); k.solid(0, 0, .5, .6, .6, 1, kind='metal'); k.mark('stove', 0, -.32, .6); k.box('concrete', 0, 0, .02, 1.1, 1.1, .05, .01)
            k.cyl('steel_blue', (0, -.05, .9), (0, -.05, 1.05), .085, .07, 16)
        with k.at(7.2, 114.05, .1, 0):   # backup transmitter bench
            k.table(2.2, .8, .78); z = .78
            with k.at(-.55, .05, z): k.box('steel_greygreen', 0, .02, .33, .62, .5, .66, .014); k.box('steel_grey', 0, -.236, .5, .56, .012, .14, .002, faces={'y': ('prints_metal', 'p_recv')}); k.box('steel_grey', 0, -.236, .34, .56, .012, .14, .002, faces={'y': ('prints_metal', 'p_meters')}); k.box('steel_grey', 0, -.236, .18, .56, .012, .14, .002, faces={'y': ('prints_metal', 'p_switch')}); k.cyl('black', (.11, -.24, .52), (.11, -.275, .52), .03, seg=14)
            with k.at(.2, .05, z): k.box('steel_grey', 0, .02, .24, .6, .5, .48, .014); k.box('steel_grey', 0, -.236, .36, .54, .012, .135, .002, faces={'y': ('prints_metal', 'p_tape')}); k.cyl('brushed', (-.13, -.235, .16), (-.13, -.26, .16), .09, seg=24); k.cyl('brushed', (.13, -.235, .16), (.13, -.26, .16), .09, seg=24)
            k.tube('black', [(.7, -.1, z + .02), (.72, -.1, z + .2), (.7, -.14, z + .28)], .009, 6); k.cyl('steel_dark', (.7, -.2, z + .3), (.7, -.12, z + .28), .03, seg=12); k.mark('tx', -.2, -.3, z + .35); k.mark('mic', .7, -.2, z + .3)
            with k.at(.88, .12, z): lantern(30)
        with k.at(7.0, 113.2, .1, 190): k.chair()
        with k.at(8.45, 110.6, .1, 0): k.box('planks', 0, .2, .4, .9, 2, .08, .01); k.box('sleeping', 0, .2, .5, .84, 1.9, .12, .05); k.solid(0, .2, .28, .9, 2, .56, see=True, kind='wood')
        with k.at(3.4, 114.0, .1, 0): k.crate(.6, .5, .5, 'stencil_c')
        for i in range(9): k.cyl('bark_log', (3.3, 110.0 + (i % 3) * .2 + .1 * (i // 3 % 2), .2 + (i // 3) * .17), (3.95, 110.0 + (i % 3) * .2 + .1 * (i // 3 % 2), .2 + (i // 3) * .17), .09, seg=9)
        k.coat(3.12, 113.0, 1.75, 'cloth_blue') if False else None
        k.zone = 'hut'; window(6.9, 114.5, 180, 1.4, 1.0, .9); window(9, 112.1, 90, 1.2, 1.0, .9)
    with k.ctx(zone='ext', atlas='ext'):
        k.prism('dark', [(109.0, 2.62), (115.0, 2.62), (112, 3.75)], 2.6, 9.4, ends=True, endmat='siding')
        for s, y0, y1 in ((1, 109.0, 112.0), (-1, 112.0, 115.0)):
            X, Y = np.meshgrid(np.linspace(2.55, 9.45, 15), np.linspace(y0 - (.06 if s > 0 else 0), y1 + (.06 if s < 0 else 0), 9)); e = np.clip(np.minimum(X - 2.55, 9.45 - X) / .2, 0, 1); f = (Y - y0) / 3 if s > 0 else (y1 - Y) / 3; k.grid('snow', X, Y, 2.64 + f * 1.13 + .2 * np.sqrt(np.clip(e, 0, 1)) * np.clip(f * 8 + .15, 0, 1) ** .5 + .03 * np.sin(X * 2.2), den=.4)
        k.sign('s_relay', 6.2, 109.4, 1.9, .9); k.cyl('steel_dark', (3.6, 111.6, 3.0), (3.6, 111.6, 4.6), .08, seg=12); k.mark('chimney', 3.6, 111.6, 4.7)
        with k.at(2.0, 114.8, 0): k.cyl('steel_mast', (0, 0, -.4), (0, 0, 12), .06, .035, 10); [k.wire('galv_dark', (0, 0, 10), (math.cos(a) * 5, math.sin(a) * 5, -.4), .1, .01, 4) for a in (1.6, 3.2, 4.7)]; k.solid(0, 0, 2, .2, .2, 5, kind='metal')
        with k.at(13.2, 111.4, ground(13.2, 111.4) - .08, 200): k.snowcat()
        k.box('concrete', 4.8, 109.0, 0, 1.4, .9, .2, .02); k.floor(4.1, 108.5, 5.5, 109.5, .1); k.mark('cat2', 12.0, 109.8, 1.2)
    k.zone = 'hut'; doorway('x', 4.8, 109.5, 1.0, 2.1, .1, .2, 'wood'); door('hut', 'x', 4.8, 109.5, 'door_hut', 1.0, .1, exterior=True)
MATS['bark_log'] = dict(t='bark', c=(1, 1, 1), s=.6)

# ============================================================ movable pieces
def protos():
    k.zone = 'proto'
    def leaf(w, h, mat, t=.045): k.box(mat, w / 2, 0, h / 2, w - .012, t, h - .012, .005)
    def handle(w, m='brushed', z=1.0):
        for s in (-1, 1): k.cyl(m, (w - .08, 0, z), (w - .08, s * .06, z), .012, seg=8); k.cyl(m, (w - .08, s * .055, z), (w - .2, s * .055, z), .011, seg=8); k.box(m, w - .08, s * .024, z - .02, .05, .006, .18, .002)
    for n, w in (('door_int', 1.0), ('door_wide', 1.2)):
        with k.prototype(n):
            m = 'door'; h = 2.085; k.box(m, w / 2, 0, .56, w - .012, .042, 1.1, .005); k.box(m, w / 2, 0, h - .1, w - .012, .042, .19, .005); [k.box(m, x, 0, 1.55, .3 if w < 1.1 else .4, .042, .9, .005) for x in (.155 if w < 1.1 else .205, w - .155 if w < 1.1 else w - .205)]; k.box('steel_dark', w / 2, 0, 1.55, w * .42, .012, .9, .001) if False else None; k.quad('glassw', (w / 2 - .22, 0, 1.1), (w / 2 + .22, 0, 1.1), (w / 2 + .22, 0, 2.0), (w / 2 - .22, 0, 2.0), two=False); handle(w); k.box('brushed', w / 2, -.024, .16, w - .1, .004, .24, .001); k.box('brushed', w / 2, .024, .16, w - .1, .004, .24, .001)
    for n, w, h in (('door_steel', 1.1, 2.1), ('door_steel_s', 1.0, 2.085)):
        with k.prototype(n):
            leaf(w, h, 'door', .06); [k.box('door', w / 2, s * .034, z, w - .2, .014, .82, .006) for s in (-1, 1) for z in (.55, 1.53)]; handle(w); [k.box('steel_dark', .02, s * .035, z, .06, .02, .16, .004) for s in (-1, 1) for z in (.3, 1.05, 1.8)]; k.box('rubber', w / 2, 0, .01, w - .02, .07, .02, .004)
    with k.prototype('door_sec'):
        leaf(1.0, 2.085, 'steel_red', .07); [k.box('steel_red', .5, s * .04, 1.05, .8, .012, 1.8, .008) for s in (-1, 1)]; [k.cyl('brushed', (x, s * .045, z), (x, s * .054, z), .013, seg=8) for s in (-1, 1) for x in (.13, .87) for z in (.2, .6, 1.05, 1.5, 1.9)]; handle(1.0); k.box('black', .5, 0, 1.62, .22, .1, .14, .006)
    with k.prototype('door_hut'):
        [k.box('planks', .1 + i * .199, 0, 1.04, .195, .04, 2.07, .006) for i in range(5)]; [k.box('planks', .5, s * .03, z, .94, .03, .13, .006) for s in (-1, 1) for z in (.3, 1.75)]; handle(1.0, 'steel_dark')
    with k.prototype('reel'):
        k.cyl('tapebrown', (0, 0, 0), (0, 0, .012), .095, seg=28, b=0)
        for z, f in ((-.003, 0), (.015, 1)): k.quad('prints', *[(sx * .135, sy * .135, z) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))], uv='reel') if f else None
        a = np.linspace(0, 2 * math.pi, 29); k.tube('brushed', [(math.cos(t) * .134, math.sin(t) * .134, .015) for t in a], .0025, 5); k.cyl('brushed', (0, 0, -.004), (0, 0, -.001), .135, seg=28, b=0); k.cyl('steel_dark', (0, 0, .01), (0, 0, .035), .02, seg=12)
    with k.prototype('tapebox'): k.box('card', 0, 0, .02, .28, .28, .035, .004); k.quad('prints', (-.09, -.12, .0385), (.09, -.12, .0385), (.09, .12, .0385), (-.09, .12, .0385), uv='d_note')
    with k.prototype('kit'): k.box('steel_olive', 0, 0, .06, .26, .18, .12, .012); k.box('white', 0, 0, .1215, .12, .12, .003, .001); k.box('red', 0, 0, .1235, .09, .028, .002, .0005); k.box('red', 0, 0, .1235, .028, .09, .002, .0005); k.tube('black', [(-.05, 0, .12), (-.04, 0, .15), (.04, 0, .15), (.05, 0, .12)], .007, 6)
    with k.prototype('ammo'): k.box('steel_olive', 0, 0, .08, .24, .14, .16, .008); k.box('steel_olive', 0, 0, .166, .25, .15, .02, .006); k.tube('steel_dark', [(-.06, 0, .176), (-.05, 0, .21), (.05, 0, .21), (.06, 0, .176)], .006, 6); k.box('steel_dark', .125, 0, .13, .012, .06, .08, .003); k.quad('prints_paint', (-.06, -.0712, .03), (.06, -.0712, .03), (.06, -.0712, .14), (-.06, -.0712, .14), uv='stencil_t')
    with k.prototype('lever'): k.box('red', 0, -.05, .09, .05, .05, .26, .012); k.cyl('steel_dark', (-.09, -.03, 0), (.09, -.03, 0), .022, seg=12)
    with k.prototype('crate'): k.crate(1.2, .8, .8, 'stencil_t')
MATS['glassw'] = dict(t='plastic', c=(.5, .56, .56), s=1, flag='glass'); MATS['tapebrown'] = dict(t='plastic', c=(.09, .05, .035), s=.3, r=.6)


def weapons():
    """Fictional arms. Barrel along +Y, origin at the web of the firing hand."""
    k.zone = 'proto'; G, W, B = 'gun', 'gunwood', 'grip'
    with k.prototype('pistol'):   # Merrow 9, service pistol
        k.prism(G, [(-.012, -.006), (.128, -.006), (.128, .012), (-.012, .012)], -.0125, .0125); k.prism(G, [(.02, -.034), (.026, -.040), (.066, -.040), (.074, -.030), (.074, -.006), (.066, -.006), (.066, -.028), (.060, -.034), (.030, -.034), (.026, -.030), (.026, -.006), (.02, -.006)], -.005, .005)
        k.prism(G, [(-.014, .012), (-.026, .004), (-.024, -.002), (.02, -.006), (.012, -.050), (.006, -.104), (-.034, -.100), (-.020, -.04), (-.016, -.006)], -.0125, .0125)
        for s in (-1, 1):
            k.prism(B, [(-.017, -.006), (.014, -.012), (.007, -.050), (.001, -.096), (-.031, -.093), (-.018, -.04)], s * .0125 - .0025, s * .0125 + .0045 * s if s > 0 else s * .0125 + .0025); [k.box(G, s * .0165, -.006 - i * .0042, -.03 - i * .011, .002, .026, .0016, .0004) for i in range(6)]; k.cyl('brushed', (s * .014, -.010, -.05), (s * .0178, -.010, -.05), .0035, seg=10, b=.0004)
        with k.at(0, .046, -.010, 0, rotx(D(14))): k.box(G, 0, 0, -.012, .006, .006, .024, .0015)
        k.box(G, -.0145, .058, .004, .004, .022, .006, .001); k.box(G, .0145, -.004, .006, .004, .012, .007, .001)
    with k.prototype('pistol_slide'):
        k.prism(G, [(-.03, .012), (.150, .012), (.150, .030), (.146, .036), (-.026, .036), (-.03, .030)], -.0128, .0128); k.cyl('steel_dark', (0, .150, .024), (0, .1535, .024), .0072, .0066, 16, .0008); k.cyl('black', (0, .1536, .024), (0, .1538, .024), .0046, seg=14, b=0)
        [k.box('steel_dark', s * .0128, -.022 + i * .0046, .023, .0014, .0018, .018, .0003) for s in (-1, 1) for i in range(7)]; k.box('black', .0129, .072, .028, .0014, .032, .010, .0004); k.box(G, 0, .142, .039, .003, .008, .007, .001); [k.box(G, s * .0042, -.022, .0395, .0046, .006, .008, .001) for s in (-1, 1)]; k.box('bone', 0, .1378, .0405, .0022, .0006, .003, .0002)
    with k.prototype('pistol_mag'): k.prism('steel_dark', [(.004, -.016), (-.02, -.012), (-.030, -.098), (-.002, -.102)], -.009, .009); k.prism(G, [(-.002, -.102), (-.034, -.097), (-.036, -.104), (.003, -.110)], -.0125, .0125)
    with k.prototype('carbine'):   # Tarsk KV-4 carbine
        k.prism(G, [(-.05, -.012), (.20, -.012), (.20, .034), (.18, .044), (-.05, .044), (-.066, .030), (-.066, -.004)], -.017, .017); k.prism(G, [(.012, -.012), (.02, -.050), (.078, -.050), (.086, -.012), (.080, -.012), (.073, -.044), (.026, -.044), (.019, -.012)], -.005, .005)
        k.prism(W, [(-.012, -.012), (.014, -.016), (.004, -.060), (-.010, -.112), (-.046, -.104), (-.030, -.05), (-.034, -.012)], -.016, .016)
        k.prism(W, [(-.066, .030), (-.066, -.004), (-.14, -.030), (-.335, -.092), (-.345, .010), (-.20, .024)], -.018, .018); k.prism('rubber', [(-.335, -.094), (-.352, -.092), (-.360, .012), (-.345, .012)], -.0185, .0185); k.box('steel_dark', -.019, -.25, -.012, .003, .02, .014, .001)
        k.prism(W, [(.20, -.010), (.40, -.004), (.40, .030), (.20, .034)], -.020, .020); [k.box('black', s * .0202, .235 + i * .035, .016, .001, .022, .007, .0004) for s in (-1, 1) for i in range(5)]; k.box(G, 0, .405, .013, .036, .012, .040, .003)
        k.cyl(G, (0, .20, .014), (0, .60, .014), .0085, seg=16); k.cyl(G, (0, .20, .040), (0, .43, .040), .0075, seg=14); k.box(G, 0, .43, .028, .022, .022, .044, .004); k.cyl(G, (0, .59, .014), (0, .655, .014), .0125, .0115, 16); [k.box('black', s * .0118, .606 + i * .014, .014, .002, .007, .008, .0005) for s in (-1, 1) for i in range(3)]; k.cyl('black', (0, .6551, .014), (0, .6553, .014), .006, seg=12, b=0)
        k.box(G, 0, .565, .040, .010, .014, .05, .002); k.cyl(G, (0, .565, .06), (0, .565, .078), .0016, seg=6); [k.box(G, s * .010, .565, .070, .0024, .010, .022, .0008) for s in (-1, 1)]; k.box(G, 0, .19, .052, .016, .05, .012, .002); [k.box(G, s * .0055, .168, .060, .004, .006, .010, .0008) for s in (-1, 1)]
        k.box('steel_dark', .0175, .03, .008, .003, .055, .010, .001); k.box('black', .0172, .09, .026, .0016, .075, .013, .0005); k.tube('strapmat', [(-.021, -.25, -.018), (-.028, -.12, -.10), (-.026, .1, -.13), (-.024, .3, -.07), (-.021, .40, .008)], .006, 6)
    with k.prototype('carbine_bolt'): k.cyl('brushed', (.017, .10, .026), (.040, .10, .026), .0045, seg=10); k.cyl('brushed', (.036, .10, .026), (.043, .10, .026), .007, seg=12)
    with k.prototype('carbine_mag'):
        P = [(.10 + .0, -.01), (.10 + .012, -.06), (.10 + .034, -.11), (.10 + .064, -.155), (.10 + .124, -.137), (.10 + .092, -.095), (.10 + .072, -.05), (.10 + .064, -.01)]; k.prism('steel_dark', P, -.0115, .0115); [k.tube('steel_dark', [(s * .0118, .10 + a, b) for a, b in ((.03, -.02), (.041, -.06), (.062, -.105), (.09, -.142))], .002, 5) for s in (-1, 1)]
    with k.prototype('torch'): k.cyl('steel_dark', (0, -.11, 0), (0, .05, 0), .015, seg=20); k.cyl('steel_dark', (0, .05, 0), (0, .08, 0), .016, .025, 24); k.cyl('steel_dark', (0, .08, 0), (0, .10, 0), .025, seg=24, caps=(True, False)); k.cyl('bulb_torch', (0, .094, 0), (0, .097, 0), .022, seg=22, b=0); [k.cyl('rubber', (0, -.09 + i * .014, 0), (0, -.083 + i * .014, 0), .0165, seg=18, b=.001) for i in range(8)]; k.box('red', 0, .02, .016, .008, .02, .006, .002)
    with k.prototype('dressing'): k.box('linen', 0, 0, .02, .11, .07, .036, .01); k.box('red', 0, 0, .0385, .03, .03, .001, .0003)
    with k.prototype('handset'): k.box('steel_olive', 0, 0, .09, .07, .045, .19, .008); k.cyl('black', (.02, .0, .18), (.02, .0, .42), .005, .003, 8); [k.box('black', 0, -.0232, .05 + i * .009, .045, .002, .004, .0008) for i in range(6)]; k.cyl('black', (-.018, 0, .185), (-.018, 0, .203), .009, seg=12)
MATS['gun'] = dict(t='enamel', c=(.055, .058, .065), s=.35, r=.62, m=.75); MATS['gunwood'] = dict(t='wood', c=(1.35, .95, .62), s=.4, r=.62); MATS['grip'] = dict(t='rubber', c=(1.1, .72, .5), s=.12, r=.8); MATS['bone'] = dict(t='plastic', c=(.9, .88, .75), s=.2); MATS['strapmat'] = dict(t='weave', c=(.35, .33, .2), s=.12); MATS['bulb_torch'] = dict(flag='emit', c=(1, .86, .64), e=6, power='base')

# ============================================================ assemble
k.atlas = 'props'
main_building(); k.atlas = 'props'
for f in (corridor, vestibule, locker_room, bunk_room, mess, store, ops, office, comms, vault): f()
tunnel(); generator(); compound(); approach(); field(); hut(); protos(); weapons()

# rocks (photoscanned meshes) and trees
import bpy
def fbx(path, want):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=path); out = []
    for o in bpy.context.scene.objects:
        if o.type != 'MESH' or not o.name.endswith(want): continue
        m = o.data; m.calc_loop_triangles(); M = np.array(o.matrix_world); n = len(m.vertices); v = np.empty(n * 3); m.vertices.foreach_get('co', v); v = v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; nt = len(m.loop_triangles); li = np.empty(nt * 3, int); m.loop_triangles.foreach_get('loops', li); vi = np.empty(nt * 3, int); m.loop_triangles.foreach_get('vertices', vi); mi = np.empty(nt, int); m.loop_triangles.foreach_get('material_index', mi); uv = np.empty(len(m.loops) * 2); m.uv_layers[0].data.foreach_get('uv', uv); nn = np.empty(len(m.loops) * 3); m.corner_normals.foreach_get('vector', nn); N = nn.reshape(-1, 3) @ np.linalg.inv(M[:3, :3]); N /= np.linalg.norm(N, axis=1, keepdims=True)
        for mt in range(max(1, len(m.materials))):
            s = np.repeat(mi == mt, 3); key = np.c_[vi[s], np.round(uv.reshape(-1, 2)[li[s]], 5), np.round(N[li[s]], 3)]; u, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); out.append((v[vi[s][first]], N[li[s][first]], uv.reshape(-1, 2)[li[s][first]], inv.reshape(-1, 3)))
    return out
A = f'{SRC}/com.mavrodiev.asset-library/package'
rocks = [fbx(f'{A}/Rocks/Mossy/{n}.fbx', 'LOD0')[0] for n in ('Rock-Formation-Mossy', 'Rock-Mossy-01', 'Rock-Mossy-02')]
k.zone = k.atlas = 'ext'; ROCKS = [(-13, -88, 0, 2.6, 20), (13, -98, 0, 3.0, 100), (-15, -58, 1, 2.8, 40), (-22, -60, 0, 2.2, 200), (12, -60, 2, 2.4, 0), (-33, -48, 0, 2.6, 60), (-36, -34, 1, 2.0, 0), (-6, 66, 0, 1.7, 30), (11, 66, 0, 2.4, 160), (-14, 74, 0, 2.6, 80), (13, 80, 1, 2.3, 0), (-9, 87, 2, 2.6, 50), (9, 96, 0, 2.6, 220), (-12, 101, 0, 2.1, 10), (15, 104, 2, 2.6, 0), (-4, 116, 0, 2.2, 0), (17, 117, 0, 2.0, 90), (-24, 70, 0, 3.4, 10), (26, 92, 0, 3.6, 130)]
for x, y, i, s, a in ROCKS:
    V, N, U, F = rocks[i]; V = V - [*V[:, :2].mean(0), V[:, 2].min()]
    with k.at(x, y, ground(x, y) - .12 * s, a): k.mesh(f'rock{i}', V * s, N, U, F, .8); e = np.ptp(V, axis=0) * s; k.solid(0, 0, e[2] * .42, e[0] * .8, e[1] * .8, e[2] * .84, kind='rock')
tree = fbx(f'{A}/Plants/Pine/Pine-Medium.fbx', 'LOD1') + fbx(f'{A}/Plants/Pine/Pine-Medium.fbx', 'LOD2')
trees = []; g = np.random.default_rng(12); tries = 0
while len(trees) < 330 and tries < 9000:
    tries += 1; x, y = g.uniform(-52, 52), g.uniform(-126, 132); pts = np.array([[x, y]])
    if -46 < x < 46 and -45 < y < 29: continue
    if y > 50 and abs(x) < 23: continue
    if y < -40 and (seg_dist(x, y, ROAD) < 7.5 or seg_dist(x, y, PATH_W) < 2.6 or math.hypot(x - 8, y + 80) < 2): continue
    if y > 121 and abs(x) < 40: continue
    if any((x - t[0]) ** 2 + (y - t[1]) ** 2 < (2.5 if abs(x) > 32 else 3.2) ** 2 for t in trees): continue
    s = g.uniform(.75, 1.35); trees.append((x, y, ground(x, y) - .15, s, g.uniform(0, 360))); 
    if abs(x) < 35: k.solid(x, y, ground(x, y) + 1.6, .36 * s, .36 * s, 4, kind='wood')
print('trees', len(trees), 'parts', len(k.parts), 'colliders', len(k.colliders))

# ============================================================ terrain export
RES = .5; nx, ny = int((TX1 - TX0) / RES) + 1, int((TY1 - TY0) / RES) + 1
gx, gy = np.meshgrid(TX0 + np.arange(nx) * RES, TY0 + np.arange(ny) * RES); H = height(gx, gy)
sw, sh = 1024, 2048; px, py = np.meshgrid(TX0 + (np.arange(sw) + .5) / sw * (TX1 - TX0), TY1 - (np.arange(sh) + .5) / sh * (TY1 - TY0))
rd = seg_dist(px, py, ROAD); yd = np.minimum.reduce([seg_dist(px, py, p) for p in YARD]); td = np.minimum(seg_dist(px, py, TRACK), seg_dist(px, py, PATH_W) + .5); n1, n2 = fbm(px / 2.2, py / 2.2, 41), fbm(px / .5, py / .5, 47, 3)
packed = np.clip(np.maximum.reduce([sm(4.2, 2.0, rd + (n1 - .5) * 3), sm(3.6, 1.2, yd + (n1 - .5) * 3) * .85, sm(1.6, .3, td + (n1 - .5) * 1.6) * .7]), 0, 1)
slush = np.clip(sm(.75, .15, np.abs(rd - 1.0) + (n2 - .5) * .9) * sm(-4, -9, py) * .9 + sm(.55, .85, n1) * sm(2.5, .8, np.minimum(rd, yd)) * .8 + sm(2.2, .2, np.hypot(px - 2.6, py + 45.2) + (n2 - .5)) * .8 + sm(2.4, .6, np.hypot(px, py + 7.2) + (n1 - .5) * 2) * .7, 0, 1)
steps = np.zeros((sh, sw), np.float32); im = Image.new('L', (sw, sh)); dr = ImageDraw.Draw(im); sx, sy = sw / (TX1 - TX0), sh / (TY1 - TY0)
def prints_along(pts, off, seed, step=.72):
    r = random.Random(seed); s = 1
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        L = math.hypot(bx - ax, by - ay); ux, uy = (bx - ax) / L, (by - ay) / L; t = 0
        while t < L: s = -s; x, y = ax + ux * t - uy * (off + s * .13) + r.uniform(-.05, .05), ay + uy * t + ux * (off + s * .13); u, v = (x - TX0) * sx, (TY1 - y) * sy; dr.line((u - ux * 1.4, v + uy * 1.2, u + ux * 1.4, v - uy * 1.2), fill=255, width=2); t += step
for i, (p, o) in enumerate(((TRACK, .4), (TRACK, -.5), (PATH_W, .2), ([(3, -44), (12, -30), (13, -12), (5, -9), (0, -8)], 0), ([(-3, -30), (-16, -26), (-18.5, -23)], .3), ([(-30, -38), (-20, -31), (-17, -24)], 0), ([(6, 60), (12, 74), (2, 92), (-8, 84), (0, 70)], 0), ([(2, -46), (-6, -45), (-9, -44)], 0))): prints_along(p, o, i)
steps = np.asarray(im.filter(ImageFilter.GaussianBlur(.6))).astype(np.float32) / 255
Image.fromarray((np.dstack([packed, slush, steps]) * 255).clip(0, 255).astype(np.uint8)).save(f'{OUT}/tex/splat.webp', quality=92, method=6)

# ============================================================ lightmap packing and export
ATL = {'int': (2048, 60), 'props': (2048, 60), 'ext': (2048, 40), 'tun': (2048, 60)}
bake = {'atlases': {}, 'lights': k.lights, 'albedo': ALB, 'mats': MATS}; bin_ = bytearray(); groups = []
def oct8(n): return np.c_[(np.clip(n, -1, 1) * 127).round().astype(np.int8), np.zeros(len(n), np.int8)]
G2J = lambda a: np.stack([a[:, 0], a[:, 2], -a[:, 1]], 1)
def put(arr):
    while len(bin_) % 4: bin_.append(0)
    o = len(bin_); bin_.extend(arr.tobytes()); return o
def export(parts, uv1s, keyf):
    buckets = {}
    for i, p in enumerate(parts): buckets.setdefault(keyf(p), []).append(i)
    out = []
    for key, ids in buckets.items():
        V = np.concatenate([parts[i]['V'] for i in ids]); N = np.concatenate([parts[i]['N'] for i in ids]); U = np.concatenate([parts[i]['UV'] for i in ids]); off = np.cumsum([0] + [len(parts[i]['V']) for i in ids]); F = np.concatenate([parts[i]['F'] + o for i, o in zip(ids, off)]).astype(np.uint32)
        d = dict(mat=key[0], zone=key[1], atlas=key[2], nv=len(V), ni=F.size, pos=put(G2J(V).astype(np.float32)), nor=put(oct8(G2J(N))), uv=put(U.astype(np.float32)), idx=put(F.reshape(-1)))
        if uv1s is not None: d['uv1'] = put((np.concatenate([uv1s[i] for i in ids]).clip(0, 1) * 65535).round().astype(np.uint16))
        out.append(d)
    return out
total = 0
for a, (size, den) in ATL.items():
    ps = [p for p in k.parts if p['atlas'] == a]; uv1, d, used = pack(ps, size, den); print(f'atlas {a}: {len(ps)} parts, {sum(len(p["F"]) for p in ps)} tris, {d:.1f} px/m, fill {used:.2f}')
    def sector(p):
        if a != 'ext': return p['zone']
        c = p['V'].mean(0); return p['zone'] if p['zone'] != 'ext' else 'ext' + ('S' if c[1] < -46 else 'N' if c[1] > 40 else ('W' if c[0] < -17.5 else 'E' if c[0] > 17.5 else 'C'))
    for p in ps: p['zone2'] = sector(p)
    groups += export(ps, uv1, lambda p: (p['mat'], p['zone2'], a)); total += sum(len(p['F']) for p in ps)
    keep = [i for i, p in enumerate(ps)]; off = np.cumsum([0] + [len(ps[i]['V']) for i in keep]); bake['atlases'][a] = dict(size=size, V=np.concatenate([p['V'] for p in ps]), N=np.concatenate([p['N'] for p in ps]), UV1=np.concatenate(uv1), F=np.concatenate([p['F'] + o for p, o in zip(ps, off)]), M=np.concatenate([np.full(len(p['F']), list(MATS).index(p['mat'])) for p in ps]))
proto = {n: export(ps, None, lambda p: (p['mat'], 'proto', '')) for n, ps in k.protos.items()}
def small(parts, names): return [dict(mat=n, nv=len(V), ni=F.size, pos=put(G2J(V).astype(np.float32)), nor=put(oct8(G2J(N))), uv=put(U.astype(np.float32)), idx=put(F.astype(np.uint32).reshape(-1))) for (V, N, U, F), n in zip(parts, names)]
pine = small(tree, ['bark', 'needles', 'bark', 'needles']); hmap = put(H.astype(np.float32)); print('level tris', total)

# light probes: ambient cubes on a grid through every space the characters use
probes = []
for n, (x0, y0, z0, x1, y1, z1) in ZONES.items():
    if n in ('tun', 'shed2'): continue
    mx, my = max(1, round((x1 - x0) / 2.4)), max(1, round((y1 - y0) / 2.2)); fz = {'pump': -3, 'gen': .1, 'hut': .1}.get(n, FL)
    probes += [(x0 + (i + .5) / mx * (x1 - x0), y0 + (j + .5) / my * (y1 - y0), fz + 1.15, n) for i in range(mx) for j in range(my)]
probes += [(-2.75, y, -1.85, 'tun') for y in np.arange(12, 28, 2)] + [(6, y, -1.85, 'tun') for y in np.arange(36, 51, 2)] + [(-2.75, 8, -.2, 'tun'), (-2.75, 10, -1.3, 'tun'), (6, 53, .1, 'shed2'), (6, 56, 1.2, 'shed2')]
for x in np.arange(-44, 45, 5.5):
    for y in np.arange(-114, 126, 6):
        if abs(x) > 33 and (y < -44 or y > 28): continue
        if any(a - .5 < x < c + .5 and b - .5 < y < d + .5 for a, b, c, d in HOLES) or (27 < y < 56): continue
        probes.append((float(x), float(y), ground(x, y) + 1.2, 'ext'))
probes += [(x, y, 1.2, 'ext') for x, y in ((0, -7.4), (-18.8, -23), (3.4, -46), (1.2, -44), (6, 59.5), (4.8, 108.2), (21, -25), (24, -25), (5.7, -43.1))]
bake['doors'] = [(*d['c'], d['w'], D(d['yaw'])) for d in k.doors]; bake['probes'] = [p[:3] for p in probes]; bake['terrain'] = dict(x0=TX0, y0=TY0, x1=TX1, y1=TY1, res=RES, H=H, holes=HOLES); bake['trees'] = trees; bake['tree'] = tree[2:]; pickle.dump(bake, open(f'{HERE}/bake.pkl', 'wb'))

J = lambda p: [round(float(p[0]), 4), round(float(p[2]), 4), round(-float(p[1]), 4)]
meta = dict(mats={n: {a: (list(b) if isinstance(b, tuple) else b) for a, b in m.items() if a != 's'} for n, m in MATS.items()}, prints=PRN, groups=groups, protos=proto, pine=pine,
  trees=[[*J(t[:3]), round(t[3], 3), round(D(t[4]), 3)] for t in trees], terrain=dict(x0=TX0, z0=-TY0, x1=TX1, z1=-TY1, res=RES, nx=nx, ny=ny, h=hmap, holes=HOLES),
  colliders=[[*J(c['c']), round(c['h'][0], 3), round(c['h'][2], 3), round(c['h'][1], 3), round(c['a'], 4), int(c['see']), c['kind']] for c in k.colliders], floors=[[round(float(v), 3) for v in f[:6]] + [f[6]] for f in k.floors],
  zones={n: [z[0], z[2], -z[4], z[3], z[5], -z[1]] for n, z in ZONES.items()}, doors=[{**d, 'p': J(d['p']), 'c': J(d['c']), 'yaw': D(d['yaw'])} for d in k.doors], marks={n: {**m, 'p': J(m['p']), 'yaw': D(m['yaw'])} for n, m in k.marks.items()},
  glass=[{**g_, 'p': J(g_['p']), 'yaw': D(g_['yaw'])} for g_ in k.props], glows=[{**g_, 'p': J(g_['p']), 'size': g_['size']} for g_ in k.glows], probes=[[*J(p[:3]), p[3]] for p in probes])
json.dump(meta, open(f'{OUT}/level.json', 'w'), separators=(',', ':')); open(f'{OUT}/level.bin', 'wb').write(bin_)
print('level.bin %.1f MB, level.json %.2f MB, probes %d, groups %d, lights %d' % (len(bin_) / 1e6, os.path.getsize(f'{OUT}/level.json') / 1e6, len(probes), len(groups), len(k.lights)))
