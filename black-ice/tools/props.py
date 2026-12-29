"""Set dressing for BLACK ICE. Every prop is built around its own origin, standing on z=0, facing -Y."""
import math, random
import numpy as np
from geo import Kit, D, rotx, roty
rnd = random.Random(7)

class Props(Kit):
    lights = None; marks = None; doors = None; glows = None
    # ---------------------------------------------------------------- helpers
    def P(k, x=0, y=0, z=0): return (k.R @ np.array([x, y, z], float) + k.t).tolist()
    def light(k, kind, x, y, z, color, power, group='mains', size=(.1, .1), glow=0, down=(0, 0, -1), angle=70, name=None, halo=None):
        d = k.R @ np.array(down, float); p = k.P(x, y, z); u = (k.R @ np.array([1., 0, 0])).tolist()
        k.lights.append(dict(kind=kind, p=p, d=d.tolist(), u=u, color=color, power=power, group=group, size=size, angle=angle, zone=k.zone))
        if glow: k.glows.append(dict(p=p, color=color, size=glow, group=group, zone=k.zone, name=name, halo=halo))
    def mark(k, id, x=0, y=0, z=0, yaw=0, **kw):
        a = math.degrees(math.atan2(k.R[1, 0], k.R[0, 0])) + yaw; k.marks[id] = dict(p=k.P(x, y, z), yaw=a, zone=k.zone, **kw)
    # ---------------------------------------------------------------- light fittings
    def tube_light(k, x, y, z, yaw=0, power=30, col=(.86, .97, 1.0)):
        with k.at(x, y, z, yaw):
            k.box('steel_beige', 0, 0, -.035, 1.32, .2, .07, .012); k.prism('steel_beige', [(-.1, -.07), (-.06, -.1), (.06, -.1), (.1, -.07)], -.66, .66)
            for s in (-.05, .05): k.cyl('tube', (-.6, s, -.125), (.6, s, -.125), .019, seg=8, b=0, den=.2)
            for e in (-.63, .63): k.box('black', e, 0, -.12, .04, .16, .06, .005)
            k.light('area', 0, 0, -.16, col, power, size=(1.2, .16), glow=.5, name='tube')
    def bulkhead(k, x, y, z, yaw=0, col=(1, .33, .12), power=5, group='base', mat='bulb_red', glow=.6):
        """Caged emergency lamp on a wall; faces -Y."""
        with k.at(x, y, z, yaw):
            k.box('steel_dark', 0, -.03, 0, .15, .06, .24, .012); k.cyl(mat, (0, -.055, 0), (0, -.115, 0), .055, .045, 12, .012, (False, True), den=.4)
            for a in (-.05, 0, .05): k.tube('steel_dark', [(a, -.06, -.09), (a, -.13, -.05), (a, -.13, .05), (a, -.06, .09)], .005, 5, .1)
            k.light('point', 0, -.2, 0, col, power, group, size=(.06, .06), glow=glow, name='em')
    def pendant(k, x, y, z, drop=.7, power=24, col=(1, .72, .42), group='mains'):
        with k.at(x, y, z):
            k.wire('black', (0, 0, 0), (0, 0, -drop + .18), r=.005); k.lathe('steel_green', [(.19, -drop - .02), (.185, -drop), (.09, -drop + .1), (.035, -drop + .14), (.03, -drop + .2), (.001, -drop + .2)], 24); k.lathe('white', [(.03, -drop + .12), (.085, -drop + .095), (.18, -drop - .004)][::-1], 24)
            k.lathe('bulb_warm', [(.001, -drop - .02), (.03, -drop), (.034, -drop + .03), (.015, -drop + .07)], 12, .4); k.light('point', 0, 0, -drop - .05, col, power, group, size=(.05, .05), glow=.35, name='warm')
    def desk_lamp(k, x, y, z, yaw=0, on=True):
        with k.at(x, y, z, yaw):
            k.cyl('steel_dark', (0, 0, 0), (0, 0, .02), .08, seg=18); k.tube('brushed', [(0, 0, .02), (0, .02, .2), (0, -.02, .34), (0, -.12, .4)], .007, 6, .2)
            with k.at(0, -.16, .37, 0, rotx(D(-28))): k.lathe('steel_green', [(.075, -.06), (.055, 0), (.02, .04), (.001, .045)], 16); k.lathe('bulb_warm', [(.001, -.05), (.026, -.035), (.02, 0)], 10, .4)
            if on: k.light('spot', 0, -.17, .33, (1, .7, .4), 14, 'mains', angle=120, glow=.16, name='warm')
    # ---------------------------------------------------------------- furniture
    def desk(k, w=1.5, d=.75, h=.75, drawers=True, col=True, mat='steel_greygreen', top='lino_top'):
        k.box(top, 0, 0, h - .015, w, d, .03, .006); k.box('brushed', 0, 0, h - .04, w + .01, d + .01, .02, .004)
        for s in (-1, 1):
            if drawers or s > 0:
                k.box(mat, s * (w / 2 - .22), .01, (h - .05) / 2 + .03, .42, d - .06, h - .11, .008)
                for i in range(3): z = .17 + i * .215; k.box(mat, s * (w / 2 - .22), -d / 2 + .03, z, .38, .018, .19, .005); k.box('brushed', s * (w / 2 - .22), -d / 2 + .012, z + .03, .1, .02, .012, .003)
            else:
                for q in (-1, 1): k.box(mat, s * (w / 2 - .03), q * (d / 2 - .04), h / 2 - .03, .04, .04, h - .06, .004)
        k.box(mat, 0, d / 2 - .05, h * .62, w - .8, .015, h * .6, .003)
        if col: k.solid(0, 0, h / 2, w, d, h, kind='metal')
    def table(k, w=1.8, d=.8, h=.74, top='wood', leg='brushed'):
        k.box(top, 0, 0, h - .018, w, d, .036, .008); k.box('steel_dark', 0, 0, h - .06, w - .16, d - .16, .05, .004)
        for sx in (-1, 1):
            for sy in (-1, 1): k.cyl(leg, (sx * (w / 2 - .09), sy * (d / 2 - .09), 0), (sx * (w / 2 - .1), sy * (d / 2 - .1), h - .04), .016, seg=10, den=.5)
        k.solid(0, 0, h - .1, w, d, .2, kind='wood')
        k.solid(0, 0, h / 2, w * .5, d * .4, h, see=True, kind='wood')
    def chair(k, arms=False, mat='leather', tipped=False):
        R = rotx(D(-82)) if tipped else None
        with k.at(0, 0, .26 if tipped else 0, 0, R):
            k.box(mat, 0, 0, .46, .44, .43, .06, .022); k.box(mat, 0, .21, .74, .42, .045, .3, .02)
            for s in (-1, 1): k.tube('brushed', [(s * .2, -.2, 0), (s * .2, -.18, .42), (s * .2, .17, .43), (s * .19, .23, .6), (s * .19, .24, .86)], .011, 6, .3); k.tube('brushed', [(s * .2, .24, 0), (s * .2, .16, .43)], .011, 6, .3)
            if arms:
                for s in (-1, 1): k.box('black', s * .25, .02, .66, .05, .3, .03, .012)
        if not tipped: k.solid(0, 0, .3, .4, .4, .6, see=True, kind='metal')
    def bench(k, w=1.8): 
        k.box('wood', 0, 0, .44, w, .3, .04, .008)
        for s in (-1, 1): k.box('steel_dark', s * (w / 2 - .15), 0, .21, .05, .26, .42, .006)
        k.solid(0, 0, .22, w, .3, .44, see=True, kind='wood')
    def filing(k, n=4, open_=None, mat='steel_grey'):
        h = .33 * n + .06; k.box(mat, 0, 0, h / 2, .46, .6, h, .008)
        for i in range(n):
            z = .05 + .33 * i + .16; o = .3 if i == open_ else 0; k.box(mat, 0, -.3 - o / 2 - .01, z, .43, .02 + o, .3, .006); k.box('brushed', 0, -.325 - o, z + .05, .12, .012, .02, .004); k.box('white', 0, -.322 - o, z + .1, .09, .006, .035, .001)
            if o: k.box('paper', 0, -.3 - o / 2, z + .1, .36, o - .05, .12, .004)
        k.solid(0, 0, h / 2, .46, .6, h, kind='metal')
    def shelf(k, w=1, h=1.9, d=.32, n=5, fill='books', mat='steel_grey'):
        for s in (-1, 1): k.box(mat, s * w / 2, 0, h / 2, .03, d, h, .004)
        k.box(mat, 0, d / 2 - .006, h / 2, w, .012, h, .002)
        for i in range(n):
            z = .06 + i * (h - .1) / (n - 1) if n > 1 else .1; k.box(mat, 0, 0, z, w - .03, d, .022, .004)
            if i == n - 1: break
            if fill == 'books' and rnd.random() < .9:
                a = rnd.uniform(-.45, -.3) * w; b = a + rnd.uniform(.5, .85) * w; b = min(b, w * .46); u = k.prints['spines']; f = (b - a) / .9; u0 = u[0] + (u[2] - u[0]) * rnd.uniform(0, 1 - f); k.box('card', (a + b) / 2, .02, z + .15, b - a, .2, .27, .003, faces={'y': ('prints', (u0, u[1], u0 + (u[2] - u[0]) * f, u[3]))})
            if fill == 'boxes':
                x = -w / 2 + .05
                while x < w / 2 - .2: bw = rnd.uniform(.16, .34); bh = rnd.uniform(.14, .27); k.box(rnd.choice(['card', 'steel_green', 'card', 'galv', 'steel_red']), x + bw / 2, rnd.uniform(-.02, .03), z + .012 + bh / 2, bw, d * .75, bh, .005); x += bw + rnd.uniform(.02, .09)
        k.solid(0, 0, h / 2, w, d, h, kind='metal')
    def lockers(k, n=4, mat='steel_greygreen'):
        for i in range(n):
            x = (i - (n - 1) / 2) * .32; k.box(mat, x, 0, .93, .31, .48, 1.82, .008); k.box(mat, x, -.245, .93, .285, .015, 1.74, .006)
            for j in range(4): k.box('black', x, -.254, 1.55 + j * .035, .14, .004, .01, .001)
            k.box('brushed', x + .1, -.262, 1.0, .02, .02, .1, .004); k.box('white', x, -.255, 1.4, .08, .004, .03, .001)
        k.solid(0, 0, .93, n * .32, .5, 1.86, kind='metal')
    def bunk(k, made=(True, True)):
        for sx in (-1, 1):
            for sy in (-1, 1): k.cyl('steel_greygreen', (sx * .44, sy * .98, 0), (sx * .44, sy * .98, 1.75), .021, seg=10, den=.5)
            for z in (.4, .9, 1.3, 1.7): k.cyl('steel_greygreen', (-.44, sx * .98, z), (.44, sx * .98, z), .014, seg=8, den=.4)
        for i, z in enumerate((.42, 1.34)):
            for s in (-1, 1): k.box('steel_greygreen', s * .43, 0, z, .03, 1.94, .04, .004)
            X, Y = np.meshgrid(np.linspace(-.4, .4, 9), np.linspace(-.94, .94, 21)); e = np.clip(np.minimum(.4 - abs(X), .94 - abs(Y)) / .06, 0, 1); Z = z + .02 + .12 * np.sqrt(np.clip(e * (2 - e), 0, 1)); nz = np.random.default_rng(i + int(k.t[0] * 9) % 99).normal(0, .006, X.shape); k.grid('mattress', X, Y, Z + nz)
            if made[i]:
                Y2 = np.minimum(Y, .5); wr = np.random.default_rng(3 + i).normal(0, .012, X.shape); Xb = X * 1.09; Zb = np.where(abs(X) > .37, z - .02, z + .155 + wr); k.grid('blanket', Xb, Y2 - .01, Zb)
            else:
                g = np.random.default_rng(8); wr = np.cumsum(g.normal(0, .02, X.shape), 0) * .3 + .08 * np.exp(-((Y + .3) / .2) ** 2) + g.normal(0, .012, X.shape); k.grid('blanket', X * .9 + .1 * np.sin(Y * 3), Y * .55 - .3, z + .16 + np.abs(wr))
            X, Y = np.meshgrid(np.linspace(-.28, .28, 9), np.linspace(.58, .9, 7)); e = np.clip(1 - np.maximum(abs(X) / .28, abs(Y - .74) / .16) ** 3, 0, 1); k.grid('linen', X, Y, z + .13 + .09 * e)
        k.solid(0, 0, .28, .9, 2, .56, see=True, kind='wood'); k.solid(0, 0, 1.4, .9, 2, .3, see=True, kind='wood')
    def radiator(k, w=1):
        n = int(w / .07)
        for i in range(n): x = (i - (n - 1) / 2) * .07; k.box('steel_beige', x, 0, .4, .05, .11, .6, .02)
        for z in (.18, .62): k.cyl('steel_beige', (-w / 2 - .06, 0, z), (w / 2 + .06, 0, z), .02, seg=8, den=.5)
        k.cyl('galv', (w / 2 + .05, 0, 0), (w / 2 + .05, 0, .2), .013, seg=8, den=.4)
        k.solid(0, 0, .37, w, .14, .74, kind='metal')
    # ---------------------------------------------------------------- electronics
    def crt(k, scr='c_term', w=.42, on='mains'):
        k.box('beige', 0, .04, .19, w, .3, .36, .022); k.prism('beige', [(.18, .05), (.36, .09), (.36, .28), (.18, .34)], -w * .36, w * .36)
        k.box('black', 0, -.112, .2, w - .06, .012, .28, .006); s = 'screens' if on == 'mains' else 'screens_on'
        X, Z = np.meshgrid(np.linspace(-w / 2 + .055, w / 2 - .055, 7), np.linspace(.085, .315, 7)); Y = -.122 - .012 * (1 - (X / (w / 2)) ** 2) * (1 - ((Z - .2) / .14) ** 2); r = k.prints[scr]; U = np.stack([r[0] + (X - X[0, 0]) / np.ptp(X) * (r[2] - r[0]), r[1] + (Z - Z[0, 0]) / np.ptp(Z) * (r[3] - r[1])], -1).reshape(-1, 2); p0 = len(k.parts); k.grid(s, X, Y, Z, chart=1, den=.4); (k.protos[k.proto] if k.proto else k.parts)[-1]['UV'] = U
        for i in range(3): k.cyl('black', (w / 2 - .05 - i * .045, -.11, .03), (w / 2 - .05 - i * .045, -.13, .03), .012, seg=8, den=.3)
    def keyboard(k): 
        k.prism('beige', [(-.09, 0), (.09, 0), (.09, .045), (-.09, .02)], -.21, .21)
        for r in range(4):
            y = -.055 + r * .034
            for c in range(12): k.box('key', -.175 + c * .0305 + r * .004, y, .032 + r * .0062, .024, .026, .014, .004, den=.35)
        k.box('key', 0, -.078, .026, .16, .018, .012, .003, den=.35)
    def phone(k, mat='black'):
        k.prism(mat, [(-.1, 0), (.09, 0), (.08, .085), (.03, .09), (-.09, .03)], -.09, .09)
        with k.at(0, -.03, .062, 0, rotx(D(27))): k.cyl('black', (0, 0, 0), (0, 0, .012), .06, seg=20, caps=(False, False), den=.4); r = k.prints['dial']; k.quad('prints', (-.055, -.055, .013), (.055, -.055, .013), (.055, .055, .013), (-.055, .055, .013), uv='dial')
        k.tube(mat, [(-.1, .05, .115), (-.07, .05, .13), (0, .05, .135), (.07, .05, .13), (.1, .05, .115)], .013, 8, .3)
        for s in (-1, 1): k.cyl(mat, (s * .095, .05, .085), (s * .095, .05, .12), .026, seg=12, den=.4)
        k.tube('black', [(.09, .08, .02), (.14, .1, .01), (.12, .14, .008), (.17, .17, .008), (.15, .22, .008)], .005, 5, .2)
    def rack(k, panels, h=1.95, lamps=True, on='mains'):
        k.box('steel_dark', 0, .06, h / 2, .58, .56, h, .008, skip='y')
        for s in (-1, 1): k.box('steel_dark', s * .27, -.235, h / 2, .04, .035, h, .005)
        k.box('steel_dark', 0, -.235, .06, .5, .03, .12, .004); k.box('steel_dark', 0, -.235, h - .03, .5, .03, .06, .004); z = .13; i = 0
        while z < h - .16:
            p = panels[i % len(panels)]; i += 1; hh = .125
            if p == 'lamps': hh = .25; r = k.prints['c_lamps']; k.box('steel_dark', 0, -.225, z + hh / 2, .5, .03, hh - .006, .004); k.quad('screens' if on == 'mains' else 'screens_on', (-.22, -.2415, z + .02), (.22, -.2415, z + .02), (.22, -.2415, z + hh - .02), (-.22, -.2415, z + hh - .02), uv=(r[0], r[1] + (r[3] - r[1]) * .5, r[2], r[3]), den=.4)
            elif p == 'scope': hh = .25; k.box('steel_grey', 0, -.225, z + hh / 2, .5, .03, hh - .006, .004); k.cyl('black', (-.12, -.24, z + hh / 2), (-.12, -.256, z + hh / 2), .1, seg=20, den=.4); r = k.prints['c_wave']; k.quad('screens' if on == 'mains' else 'screens_on', (-.185, -.258, z + .06), (-.055, -.258, z + .06), (-.055, -.258, z + .19), (-.185, -.258, z + .19), uv='c_wave', den=.4); [k.cyl('black', (.05 + a * .06, -.24, z + .07 + b * .06), (.05 + a * .06, -.262, z + .07 + b * .06), .016, .013, 10, den=.3) for a in range(3) for b in range(3)]
            else:
                k.box('steel_grey', 0, -.225, z + hh / 2, .5, .03, hh - .006, .004, faces={'y': ('prints_metal', p)})
                if 'recv' in p: k.cyl('black', (.1, -.24, z + .08), (.1, -.275, z + .08), .028, .024, 16, den=.35); [k.cyl('black', (.172 + a * .043, -.24, z + .086), (.172 + a * .043, -.262, z + .086), .013, .011, 10, den=.3) for a in range(2)]
                if p == 'p_blank': pass
                else: [k.box('brushed', s * .235, -.25, z + hh / 2, .012, .03, .07, .004, den=.4) for s in (-1, 1)]
            z += hh
        k.solid(0, .02, h / 2, .6, .62, h, kind='metal')
    def reel_deck(k, on='mains'):
        """Studio tape machine on castors: two 27 cm reels on a sloped deck."""
        k.box('steel_grey', 0, .05, .4, .62, .6, .7, .012)
        k.box('steel_grey', 0, -.256, .62, .56, .012, .15, .002, faces={'y': ('prints_metal', 'p_tape')})
        k.box('wood', -.33, .05, .42, .03, .62, .8, .006); k.box('wood', .33, .05, .42, .03, .62, .8, .006)
        k.prism('steel_dark', [(-.25, .75), (.35, .75), (.35, 1.02), (-.25, .8)], -.31, .31)
        k.solid(0, .05, .5, .7, .65, 1.0, kind='metal')
    def console_op(k, scr=('c_radar2', 'c_term'), on='mains'):
        """Two-bay operator console with sloped instrument face."""
        w = 1.5; k.box('steel_greygreen', 0, .1, .35, w, .66, .7, .01); k.box('lino_top', 0, -.22, .735, w + .02, .5, .03, .008)
        k.prism('steel_greygreen', [(.02, .75), (.43, .75), (.43, 1.28), (.2, 1.28), (.02, .92)], -w / 2, w / 2); k.box('steel_dark', 0, .32, 1.295, w + .02, .26, .025, .006)
        a = math.atan2(.36, .18)
        for i, s in enumerate(scr):
            with k.at(-.38 + i * .76, .1, 1.095, 0, rotx(-(math.pi / 2 - a))): k.box('black', 0, -.006, 0, .34, .02, .3, .012); k.quad('screens' if on == 'mains' else 'screens_on', (-.14, -.0175, -.125), (.14, -.0175, -.125), (.14, -.0175, .125), (-.14, -.0175, .125), uv=s, den=.5)
        with k.at(0, .1, 1.095, 0, rotx(-(math.pi / 2 - a))):
            for i in range(4):
                for j in range(3): k.cyl('black' if (i + j) % 3 else 'red', (-.115 + i * .075, -.002, -.09 + j * .08), (-.115 + i * .075, -.02, -.09 + j * .08), .016, .013, 10, den=.3)
        k.box('steel_grey', 0, .008, .835, w - .06, .02, .13, .004, faces={'y': ('prints_metal', 'p_switch')})
        k.solid(0, .1, .37, w, .72, .74, kind='metal'); k.solid(0, .24, 1.0, w, .42, .6, kind='metal')
    def headset(k): 
        k.tube('black', [(-.08, 0, .03), (-.08, .05, .1), (0, .08, .13), (.08, .05, .1), (.08, 0, .03)], .007, 6, .2)
        for s in (-1, 1): k.cyl('black', (s * .065, 0, .03), (s * .1, 0, .03), .036, seg=14, den=.4)
    def teletype(k):
        k.box('steel_beige', 0, 0, .35, .6, .5, .7, .014); k.prism('beige', [(-.27, .7), (.25, .7), (.25, 1.02), (.0, 1.05), (-.1, .84), (-.27, .78)], -.29, .29)
        with k.at(0, -.17, .81): k.keyboard()
        X, T = np.meshgrid(np.linspace(-.15, .15, 5), np.linspace(0, 1, 16)); Y = -.02 + .26 * T + .1 * np.sin(T * 3); Z = 1.0 + .22 * np.sin(T * 2.6) - .3 * T ** 3; k.grid('paper', X, Y, Z, flip=True); k.grid('paper', X, Y + .003, Z)
        k.solid(0, 0, .5, .6, .55, 1.0, kind='metal')
    # ---------------------------------------------------------------- small stuff
    def paper(k, x, y, z, name='d_misc0', yaw=None, w=.21):
        h = w * 1.35
        with k.at(x, y, z + .002 + rnd.random() * .002, rnd.uniform(-25, 25) if yaw is None else yaw): k.quad('prints', (-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0), uv=name)
    def mug(k, x, y, z, mat='white'): 
        with k.at(x, y, z, rnd.uniform(0, 360)): k.lathe(mat, [(.001, 0), (.036, 0), (.04, .01), (.04, .09), (.036, .09), (.035, .02), (.001, .018)], 14, .4); k.tube(mat, [(.038, 0, .075), (.066, 0, .07), (.066, 0, .03), (.038, 0, .022)], .006, 5, .2)
    def plate(k, x, y, z):
        with k.at(x, y, z): k.lathe('white', [(.001, .004), (.07, .004), (.115, .018), (.117, .021), (.07, .009), (.001, .009)], 20, .4)
    def can(k, x, y, z, mat='brushed'): k.cyl(mat, (x, y, z), (x, y, z + .11), .038, seg=14, den=.5, capmat='brushed')
    def sign(k, name, x, y, z, w=.5, yaw=0, ):
        r = k.prints[name]; asp = (r[3] - r[1]) / (r[2] - r[0])
        with k.at(x, y, z, yaw): k.box('steel_dark', 0, -.006, 0, w, .012, w * asp, .003, faces={'y': ('prints', name)})
    def clock(k, x, y, z, yaw=0):
        with k.at(x, y, z, yaw): k.cyl('steel_dark', (0, 0, 0), (0, -.05, 0), .17, seg=28); k.quad('prints', (-.155, -.052, -.155), (.155, -.052, -.155), (.155, -.052, .155), (-.155, -.052, .155), uv='clock')
        with k.at(x, y, z, yaw):
            for a, l, w in ((-175, .085, .012), (-60, .125, .008)):
                with k.at(0, -.055, 0, 0, roty(D(a))): k.box('black', 0, 0, l / 2, w, .003, l, .001, den=.3)
    def extinguisher(k, x, y, yaw=0):
        with k.at(x, y, .75, yaw): k.lathe('red', [(.001, 0), (.07, 0), (.075, .02), (.075, .42), (.05, .49), (.022, .51), (.02, .55), (.001, .55)], 18); k.box('black', 0, -.02, .57, .03, .13, .025, .006); k.tube('black', [(0, .02, .54), (.07, -.02, .5), (.09, -.03, .3), (.085, -.02, .2)], .009, 6, .3); k.box('steel_dark', 0, .08, .3, .1, .02, .3, .003)
    def coat(k, x, y, z, mat='cloth_olive', l=.95):
        """Heavy parka hanging from a hook."""
        with k.at(x, y, z):
            t = np.linspace(0, 1, 18); a = np.linspace(0, 2 * math.pi, 23); T, A = np.meshgrid(t, a, indexing='ij'); g = np.random.default_rng(int(abs(x * 50)) + 3); wv = g.normal(0, 1, 6)
            rx = .06 + .17 * np.clip(T * 5, 0, 1) ** .6 + .05 * T; ry = .05 + .05 * np.clip(T * 4, 0, 1) + .03 * T; f = 1 + .09 * np.sin(A * 5 + wv[0] + T * 2) * T + .06 * np.sin(A * 9 + wv[1]) * T; k.grid(mat, np.cos(A) * rx * f, np.sin(A) * ry * f - .06, -T * l, flip=True)
            for s in (-1, 1): k.tube(mat, [(s * .17, -.06, -.1), (s * .24, -.08, -.28), (s * .245, -.09, -.5), (s * .22, -.1, -.7)], .056, 9); 
            k.cyl('brushed', (0, .02, .02), (0, -.06, .03), .008, seg=6, den=.3)
    def boots(k, x, y, yaw=0):
        with k.at(x, y, 0, yaw):
            for s in (-.08, .08): k.box('rubber', s, -.05, .02, .1, .29, .04, .012, den=.6); k.tube('leather', [(s, .05, .03), (s, .05, .3)], .055, 10, .6); k.box('leather', s, -.08, .075, .092, .2, .08, .035, den=.6)
    def crate(k, w=.9, d=.6, h=.55, mark=None, mat='planks_olive'):
        k.box(mat, 0, 0, h / 2, w - .04, d - .04, h - .02, .004, faces={'y': ('prints_paint', mark)} if mark else None)
        for sx in (-1, 1):
            for z in (.05, h - .05): k.box(mat, sx * (w / 2 - .01), 0, z, .02, d, .09, .004); 
        for sy in (-1, 1):
            for z in (.045, h - .045): k.box(mat, 0, sy * (d / 2 - .008), z, w, .022, .085, .005)
            for sx in (-1, 1): k.box(mat, sx * (w / 2 - .05), sy * (d / 2 - .008), h / 2, .09, .024, h - .18, .005)
        for s in (-1, 1): k.box('steel_dark', s * w * .3, -d / 2 - .014, h * .8, .06, .012, .1, .003)
        k.solid(0, 0, h / 2, w, d, h, kind='wood')
    def barrel(k, mat='steel_blue', lid=True, col=True):
        k.lathe(mat, [(.001, .015), (.27, .015), (.29, .0), (.29, .03), (.28, .04), (.28, .28), (.293, .3), (.28, .32), (.28, .56), (.293, .58), (.28, .6), (.28, .84), (.29, .86), (.29, .885), (.275, .885), *([(.27, .865), (.001, .865)] if lid else [(.265, .84), (.26, .3)])], 26, sharp=False)
        if lid: k.cyl('steel_dark', (.16, 0, .86), (.16, 0, .885), .03, seg=10, den=.4)
        if col: k.solid(0, 0, .44, .5, .5, .88, kind='metal')
    def sandbags(k, n=5, rows=4):
        for r in range(rows):
            for i in range(n - (r % 2)):
                x = (i - (n - 1 - (r % 2)) / 2) * .52; T, A = np.meshgrid(np.linspace(0, 1, 9), np.linspace(0, 2 * math.pi, 13), indexing='ij'); e = np.clip(np.sin(T * math.pi), 0, 1) ** .4; g = rnd.random() * 6
                k.grid('burlap', x + (T - .5) * .56, np.cos(A) * .19 * e * (1 + .05 * np.sin(A * 3 + g)) + rnd.uniform(-.02, .02), .09 + r * .165 + np.sin(A) * .095 * e)
        k.solid(0, 0, rows * .17 / 2, n * .52, .4, rows * .17, kind='soft')
    def gas(k, x, y, mat='steel_grey'): 
        with k.at(x, y): k.lathe(mat, [(.001, 0), (.11, 0), (.115, .02), (.115, 1.1), (.09, 1.22), (.04, 1.28), (.035, 1.36), (.001, 1.36)], 18)
    def valve(k, x, y, z, yaw=0, r=.11):
        with k.at(x, y, z, yaw):
            a = np.linspace(0, 2 * math.pi, 19); k.tube('red', [(math.cos(t) * r, -.12, math.sin(t) * r) for t in a], .011, 6, .4); k.cyl('steel_dark', (0, 0, 0), (0, -.13, 0), .014, seg=8, den=.4)
            for i in range(3): t = i * math.pi / 3; k.cyl('red', (math.cos(t) * r, -.12, math.sin(t) * r), (-math.cos(t) * r, -.12, -math.sin(t) * r), .008, seg=6, den=.3)
    # ---------------------------------------------------------------- outdoors
    def fence(k, x0, x1, h=2.4, solid=True):
        n = max(1, round((x1 - x0) / 2.6)); xs = np.linspace(x0, x1, n + 1)
        for x in xs: k.cyl('galv_dark', (x, 0, -.3), (x, 0, h), .035, seg=8, den=.4); k.cyl('galv_dark', (x, 0, h), (x, -.24, h + .3), .025, seg=6, den=.3)
        k.cyl('galv_dark', (x0, 0, h - .05), (x1, 0, h - .05), .018, seg=6, den=.3)
        for a, b in zip(xs, xs[1:]): k.quad('chain', (a, 0, -.1), (b, 0, -.1), (b, 0, h - .05), (a, 0, h - .05), den=.25)
        for i in range(3): o = (i + 1) / 3; k.wire('galv_dark', (x0, -.24 * o, h + .3 * o), (x1, -.24 * o, h + .3 * o), .02, r=.006, n=max(4, n * 2), seg=3)
        if solid: k.solid((x0 + x1) / 2, 0, h / 2, x1 - x0, .12, h + .6, see=True, kind='metal')
    def light_pole(k, h=6.5, power=420, group='mains', tilt=-38, col=(1, .73, .44)):
        k.cyl('galv_dark', (0, 0, -.4), (0, 0, h), .07, .045, 12, den=.5); k.tube('galv_dark', [(0, 0, h - .1), (0, -.3, h + .12), (0, -.7, h + .16)], .03, 8, .4); k.box('steel_grey', 0, .1, 1.3, .22, .14, .34, .01)
        with k.at(0, -.8, h + .1, 0, rotx(D(-tilt - 38))): k.box('steel_dark', 0, 0, 0, .36, .42, .16, .03); k.box('bulb_sodium', 0, -.02, -.085, .28, .3, .02, .004, den=.5)
        k.light('spot', 0, -.82, h - .05, col, power, group, angle=128, down=(0, -.32, -1), glow=2.6, name='flood', halo=h); k.solid(0, 0, 1.5, .2, .2, 3, kind='metal')
    def wheel(k, x, y, z, r=.5, w=.28, axis=1):
        with k.at(x, y, z, 0, rotx(D(90)) if axis else None):
            k.lathe('tyre', [(r * .56, -w / 2), (r * .9, -w / 2), (r * .99, -w * .36), (r, -w * .2), (r, w * .2), (r * .99, w * .36), (r * .9, w / 2), (r * .56, w / 2)], 28); k.lathe('steel_olive', [(.001, w * .18), (r * .2, w * .2), (r * .22, w * .3), (r * .5, w * .16), (r * .56, w * .5)][::-1], 20); k.lathe('steel_olive', [(r * .56, -w * .5), (r * .5, -w * .16), (.001, -w * .1)][::-1], 20)
            for i in range(26):
                a = i / 26 * 2 * math.pi
                with k.at(0, 0, 0, math.degrees(a)): k.box('tyre', r, 0, (.25 if i % 2 else -.25) * w, .03, .06, w * .48, .006, den=.3)
    def truck(k):
        """Tarsk three-ton cargo truck; nose toward -Y, length about 6.4 m."""
        o = 'steel_olive'
        for s in (-1, 1): k.box('steel_dark', s * .42, .3, .78, .12, 6, .18, .01)
        for y in (-2.05, 1.35, 2.45):
            for s in (-1, 1): k.wheel(s * .95, y, .5)
        k.prism(o, [(-3.05, .8), (-1.75, .8), (-1.75, 1.72), (-2.2, 1.68), (-3.0, 1.5), (-3.08, 1.3)], -.72, .72); k.prism(o, [(-1.75, .7), (-.55, .7), (-.55, 2.45), (-1.45, 2.45), (-1.78, 1.72)], -1.05, 1.05)
        for s in (-1, 1): k.prism(o, [(-2.75, .85), (-1.45, .85), (-1.5, 1.12), (-1.75, 1.2), (-2.4, 1.2), (-2.72, 1.08)], s * .72, s * 1.12) if s > 0 else k.prism(o, [(-2.75, .85), (-1.45, .85), (-1.5, 1.12), (-1.75, 1.2), (-2.4, 1.2), (-2.72, 1.08)], -1.12, -.72)
        k.box(o, 0, -3.12, .72, 2.1, .14, .24, .02); [k.box('black', -.5 + i * .125, -3.045, 1.16, .05, .02, .48, .004) for i in range(9)]
        for s in (-1, 1): k.cyl('brushed', (s * .82, -2.72, 1.1), (s * .82, -2.82, 1.1), .12, .13, 16); k.cyl('lens', (s * .82, -2.825, 1.1), (s * .82, -2.835, 1.1), .11, seg=16); k.box('black', s * 1.062, -1.12, 1.98, .012, .6, .5, .004); k.box('black', s * 1.32, -1.75, 1.95, .16, .03, .28, .01); k.tube('steel_dark', [(s * 1.06, -1.6, 1.7), (s * 1.3, -1.74, 1.85)], .012, 5, .3); k.box('steel_dark', s * 1.065, -.72, 1.55, .02, .12, .03, .005)
        with k.at(0, -1.635, 2.1, 0, rotx(D(-24))): k.box('black', 0, 0, 0, 1.9, .02, .62, .008); k.box(o, 0, -.012, 0, .06, .02, .66, .004)
        k.box('planks', 0, 1.35, 1.02, 2.24, 3.7, .08, .008)
        for s in (-1, 1): k.box(o, s * 1.12, 1.35, 1.35, .05, 3.7, .62, .01); [k.box(o, s * 1.15, -.4 + i * .7, 1.35, .04, .07, .62, .006) for i in range(6)]
        k.box(o, 0, 3.2, 1.35, 2.24, .05, .62, .01)
        T, Y = np.meshgrid(np.linspace(0, 1, 25), np.linspace(-.48, 3.18, 19), indexing='ij'); a = math.pi * T; hw = 1.12; X = -np.sign(np.cos(a)) * np.abs(np.cos(a)) ** .42 * hw; Z = 1.62 + np.abs(np.sin(a)) ** .5 * 1.12; sag = .035 * np.abs(np.sin((Y + .48) / 3.66 * math.pi * 4)) * (np.sin(a) > .5); k.grid('canvas', X, Y, Z - sag, flip=True); k.quad('canvas', (1.1, 3.17, 1.6), (-1.1, 3.17, 1.6), (-1.05, 3.17, 2.68), (1.05, 3.17, 2.68)); k.quad('canvas', (-1.1, -.47, 1.6), (1.1, -.47, 1.6), (1.05, -.47, 2.68), (-1.05, -.47, 2.68))
        with k.at(1.066, -1.1, 1.38, 90): k.quad('prints_paint', (-.2, -.004, -.2), (.2, -.004, -.2), (.2, -.004, .2), (-.2, -.004, .2), uv='stencil_t')
        k.solid(0, -2.3, .85, 2.1, 1.6, 1.7, kind='metal'); k.solid(0, 1.0, 1.4, 2.3, 4.5, 2.8, kind='metal')
    def snowcat(k, mat='steel_orange', logo='stencil_c'):
        """Tracked over-snow carrier; nose toward -Y."""
        for s in (-1, 1):
            L = []; 
            for t in np.linspace(0, 1, 40, endpoint=False):
                p = t * 4
                if p < 1: y, z = -1.35 + 2.7 * p, .06
                elif p < 2: a = -math.pi / 2 + math.pi * (p - 1); y, z = 1.35 + math.cos(a) * .32, .38 + math.sin(a) * .32
                elif p < 3: y, z = 1.35 - 2.7 * (p - 2), .70
                else: a = math.pi / 2 + math.pi * (p - 3); y, z = -1.35 + math.cos(a) * .32, .38 + math.sin(a) * .32
                L.append((y, z))
            for (y, z), (y2, z2) in zip(L, L[1:] + L[:1]):
                a = math.atan2(z2 - z, y2 - y); l = math.hypot(y2 - y, z2 - z)
                with k.at(s * .86, (y + y2) / 2, (z + z2) / 2, 0, rotx(a)): k.box('rubber', 0, 0, 0, .62, l * 1.02, .03, .004, den=.35); k.box('galv_dark', 0, 0, -.03, .66, .045, .045, .006, den=.35)
            for y in (-1.3, -.65, 0, .65, 1.3): k.cyl('tyre', (s * .7, y, .37), (s * 1.02, y, .37), .28, seg=20, den=.5); k.cyl(mat, (s * 1.0, y, .37), (s * 1.04, y, .37), .15, seg=14, den=.5)
        k.box('steel_dark', 0, 0, .62, 1.1, 3.3, .3, .02); k.prism(mat, [(-1.95, .78), (1.75, .78), (1.75, 2.2), (-.72, 2.25), (-1.12, 1.52), (-1.9, 1.4), (-1.98, 1.2)], -.98, .98)
        k.box(mat, 0, .5, 2.25, 1.9, 2.3, .06, .02)
        with k.at(0, -.935, 1.89, 0, rotx(D(-29))): k.box('glass_dark', 0, 0, 0, 1.7, .02, .64, .01); k.box(mat, 0, -.012, 0, .05, .02, .68, .004)
        for s in (-1, 1):
            k.box('glass_dark', s * .985, -.35, 1.82, .014, .62, .48, .006); k.box('glass_dark', s * .985, .75, 1.82, .014, 1.0, .42, .006); k.box('black', s * .99, -.35, 1.45, .012, .12, .03, .004); k.cyl('brushed', (s * .7, -1.95, 1.18), (s * .7, -2.03, 1.18), .11, seg=16); k.cyl('lens', (s * .7, -2.035, 1.18), (s * .7, -2.04, 1.18), .095, seg=16); k.box('steel_dark', s * .987, .05, 1.42, .01, .012, 1.2, .002)
        with k.at(.99, .72, 1.3, 90): k.quad('prints_paint', (-.22, -.004, -.22), (.22, -.004, -.22), (.22, -.004, .22), (-.22, -.004, .22), uv=logo)
        with k.at(-.99, .72, 1.3, -90): k.quad('prints_paint', (-.22, -.004, -.22), (.22, -.004, -.22), (.22, -.004, .22), (-.22, -.004, .22), uv=logo)
        k.box('steel_dark', 0, -2.0, .85, 1.9, .1, .16, .02); k.cyl('steel_dark', (-.7, 1.2, 2.28), (-.7, 1.2, 2.75), .04, seg=10); k.box('black', .5, .2, 2.32, .5, .9, .08, .02); k.solid(0, -.05, 1.15, 2.3, 3.9, 2.3, kind='metal')
    def mast(k, h=38, w=1.5):
        def leg(z): return w / 2 * (1 - .55 * z / h)
        n = int(h / 1.9)
        for sx in (-1, 1):
            for sy in (-1, 1): k.cyl('steel_mast', (sx * w / 2, sy * w / 2, -.2), (sx * leg(h), sy * leg(h), h), .055, .035, 6, den=.12)
        for i in range(n):
            z0, z1 = i * h / n, (i + 1) * h / n; a, b = leg(z0), leg(z1); C0 = [(-a, -a), (a, -a), (a, a), (-a, a)]; C1 = [(-b, -b), (b, -b), (b, b), (-b, b)]
            for j in range(4): p, q = C0[j], C1[(j + 1) % 4]; k.wire('steel_mast', (*p, z0), (*q, z1), r=.018, seg=4); p, q = C0[(j + 1) % 4], C1[j]; k.wire('steel_mast', (*p, z0), (*q, z1), r=.018, seg=4); k.wire('steel_mast', (*C1[j], z1), (*C1[(j + 1) % 4], z1), r=.018, seg=4)
        for i in range(4): a = math.pi / 4 + i * math.pi / 2; [k.wire('galv_dark', (math.cos(a) * .4, math.sin(a) * .4, z), (math.cos(a) * 16, math.sin(a) * 16, -.4), .3, .012, 6, 4) for z in (h * .55, h * .95)]
        k.box('concrete', 0, 0, .1, 2.6, 2.6, .7, .03); k.solid(0, 0, 2, 1.6, 1.6, 4, kind='metal')
    def radome(k, r=5, z=2.6):
        k.cyl('form', (0, 0, -.5), (0, 0, z), r * .62, seg=32, den=.7); k.cyl('galv_dark', (0, 0, z), (0, 0, z + .16), r * .68, seg=32, den=.5)
        t = (1 + 5 ** .5) / 2; V = [np.array(v, float) / np.linalg.norm(v) for v in [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]]; F = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
        for _ in range(2):
            G = []; 
            for a, b, c in F: m = [(V[p] + V[q]) for p, q in ((a, b), (b, c), (c, a))]; i = len(V); V += [v / np.linalg.norm(v) for v in m]; G += [(a, i, i + 2), (i, b, i + 1), (i + 2, i + 1, c), (i, i + 1, i + 2)]
            F = G
        cz = z + r * .78; E = set()
        for f in F:
            P = np.array([V[i] for i in f]) * r + [0, 0, cz]
            if P[:, 2].max() < z: continue
            n = np.cross(P[1] - P[0], P[2] - P[0]); n /= np.linalg.norm(n); u = (P[1] - P[0]) / np.linalg.norm(P[1] - P[0]); v = np.cross(n, u); C = np.stack([(P - P[0]) @ u, (P - P[0]) @ v], 1); C -= C.min(0); k.emit('radome', P, np.tile(n, (3, 1)) * .75 + np.array([V[i] for i in f]) * .25, C / 2, [[0, 1, 2]], [(np.arange(3), *C.max(0))], C, .5)
            for a, b in ((0, 1), (1, 2), (2, 0)):
                e = tuple(np.round((P[a] + P[b]) / 2, 3))
                if e not in E: E.add(e); k.wire('galv_dark', P[a] * 1.0, P[b] * 1.0, r=.022, seg=4, den=.1)
        k.solid(0, 0, 3, r * 1.25, r * 1.25, 8, kind='concrete')
    def snowcap(k, x0, y0, x1, y1, z, t=.16, seed=1, res=.5, lip=.12):
        """Wind-packed snow lying on a flat top, rounded at the edges."""
        nx, ny = max(6, int((x1 - x0) / res)), max(6, int((y1 - y0) / res)); u = np.linspace(0, 1, nx + 1); v = np.linspace(0, 1, ny + 1); u = u - np.sin(u * 2 * math.pi) / (2 * math.pi) * .6; v = v - np.sin(v * 2 * math.pi) / (2 * math.pi) * .6; X, Y = np.meshgrid(x0 + u * (x1 - x0), y0 + v * (y1 - y0)); e = np.minimum(np.minimum(X - x0, x1 - X), np.minimum(Y - y0, y1 - Y)); g = np.random.default_rng(seed); nn = sum(np.sin(X * f + g.random() * 6) * np.cos(Y * f * .8 + g.random() * 6) / f for f in (.7, 1.6, 3.1)); Z = z - .02 + (t * (1 + .5 * nn)) * np.sqrt(np.clip(1 - (1 - np.clip(e / max(lip, t), 0, 1)) ** 2, 0, 1)); k.grid('snow', X, Y, Z, den=.35)
