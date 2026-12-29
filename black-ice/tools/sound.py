"""Audio pack: CC0 recordings trimmed and levelled, voice lines treated for radio/tape/PA, and an original synthesised score.
usage: python sound.py <pkg dir> <voice f32 dir> <out dir> [sfx|voice|score ...]"""
import sys, os, json, subprocess, math, glob, re
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve, resample_poly
P, VO, OUT = sys.argv[1:4]; what = sys.argv[4:] or ['sfx', 'voice', 'score']; SR = 32000; os.makedirs(OUT, exist_ok=True); rng = np.random.default_rng(3); META = f'{OUT}/audio.json'
files = {os.path.basename(f): f for d in ('com.mavrodiev.asset-library', 'game-sound-effects', '_fastmotion_sfx', 'media-cut-workbench-sounds-sfx') for f in glob.glob(f'{P}/{d}/package/**/*.*', recursive=True) if f.split('.')[-1] in ('ogg', 'mp3', 'wav', 'flac')}
def load(n, ch=1): r = subprocess.run(['ffmpeg', '-v', 'error', '-i', files[n], '-f', 'f32le', '-ac', str(ch), '-ar', str(SR), '-'], capture_output=True, check=True).stdout; a = np.frombuffer(r, np.float32).copy(); return a.reshape(-1, ch).T if ch > 1 else a
def save(n, a, kbps=64, sr=SR):
    a = np.atleast_2d(a).astype(np.float32); pk = np.abs(a).max(); a = a / pk * .97 if pk > .97 else a; subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ac', str(len(a)), '-ar', str(sr), '-i', '-', '-c:a', 'libmp3lame', '-b:a', f'{kbps}k', f'{OUT}/{n}.mp3'], input=a.T.tobytes(), check=True)
def bp(a, lo=None, hi=None, o=2, sr=SR):
    if lo: a = sosfilt(butter(o, lo, 'hp', fs=sr, output='sos'), a)
    if hi: a = sosfilt(butter(o, hi, 'lp', fs=sr, output='sos'), a)
    return a
def rms(a): return float(np.sqrt((a ** 2).mean()))
def trim(a, th=.01): m = np.abs(a) > th * np.abs(a).max(); i = np.argmax(m); j = len(a) - np.argmax(m[::-1]); return a[max(0, i - 60):j]
def fade(a, i=.002, o=.03): n, m = min(int(i * SR), len(a) // 2), min(int(o * SR), len(a) // 2); a = a.copy(); a[:n] *= np.linspace(0, 1, n); a[-m:] *= np.linspace(1, 0, m); return a
def norm(a, r=None, pk=None): return a * (r / max(rms(a), 1e-6)) if r else a * (pk / max(np.abs(a).max(), 1e-6))
loops = {}
def loop(n, a, r=.08, x=1.2, kbps=72, sr=SR):
    """Crossfade the end into the start, then store with 0.1 s of periodic run-in and run-out so codec padding never clicks."""
    a = np.atleast_2d(a); k = int(x * sr); L = a.shape[1] - k; t = np.linspace(0, math.pi / 2, k); b = a[:, :L].copy(); b[:, :k] = a[:, :k] * np.sin(t) + a[:, L:L + k] * np.cos(t); b *= r / max(rms(b), 1e-6); e = int(.1 * sr); save(n, np.concatenate([b[:, -e:], b, b[:, :e * 2]], 1), kbps, sr); loops[n] = L / sr
def verb(a, t=.6, wet=.25, lo=300, hi=4500): n = int(t * SR); ir = rng.normal(size=n) * np.exp(-np.linspace(0, 6.5, n)); ir = bp(ir, lo, hi); ir /= np.sqrt((ir ** 2).sum()); w = fftconvolve(a, ir); return np.pad(a, (0, len(w) - len(a))) + w * wet

if 'sfx' in what:
    loop('wind', load('Bed-Wind.ogg', 2)[:, :SR * 34], .09, 3, 96); loop('gust', load('Wind-Gust-Corridor.ogg'), .09, 2); loop('room', load('Bed-Room-Tone.ogg')[:SR * 24], .05, 2, 56); loop('buzz', load('Bed-Room-Tone-Electrical-Buzz.ogg')[:SR * 14], .05, 2, 56); loop('vent', load('Mid-Ventilation-Hum.ogg')[:SR * 18], .07, 2); loop('neon', load('Detail-Neon-Hum.ogg')[:SR * 8], .06, 1, 56); loop('fire', load('Detail-Fire-Crackles.ogg'), .09, 1.5); loop('drip', load('Detail-Drip.ogg'), .05, 1, 56); loop('tube', load('Detail-Tube-Buzz.ogg'), .05, .8, 48)
    g = load('generator-1.mp3') if 'generator-1.mp3' in files else load('engineCircular_002.mp3'); g = bp(g, 35, 5200); loop('generator', np.tile(g[int(.15 * SR):-int(.15 * SR)], 3)[:SR * 8] if len(g) < SR * 8 else g[:SR * 10], .13, .5); 
    c = load('Detail-Clock-Ticking.ogg'); save('tick', fade(norm(trim(c)[:int(.4 * SR)], pk=.6)))
    n = rng.normal(size=SR * 8); st = bp(n, 900, 3400) * .5 + bp(rng.normal(size=SR * 8) * (rng.random(SR * 8) > .9994) * 30, 600, 3000); loop('static', st, .06, .6, 56)
    tone = sum(np.sin(2 * math.pi * f * np.arange(SR * 6) / SR + p) * a for f, a, p in ((50, 1, 0), (100, .7, 1), (150, .25, 2), (400, .05, .3))) + bp(rng.normal(size=SR * 6), 1500, 5000) * .12; loop('rack', tone, .06, .5, 56)
    shell = {'step_snow': ('footstep_snow_00', 5, .5), 'step_concrete': ('footstep_concrete_00', 5, .45), 'step_wood': ('footstep_wood_00', 5, .45), 'step_soft': ('footstep_carpet_00', 5, .4)}
    for k, (b, m, pk) in shell.items(): [save(f'{k}{i}', fade(norm(trim(load(f'{b}{i}.mp3')), pk=pk))) for i in range(m)]
    for i in range(4): a = trim(load(f'footstep_concrete_00{i}.mp3')); m = trim(load(f'impactMetal_light_00{i}.mp3')) if f'impactMetal_light_00{i}.mp3' in files else a; L = max(len(a), len(m)); save(f'step_metal{i}', fade(norm(np.pad(a, (0, L - len(a))) + bp(np.pad(m, (0, L - len(m))), None, 2600) * .35, pk=.42)))
    # gunshots: recorded crack, synthesised body and an outdoor or indoor tail
    def shot(src, body, dur, tail, wet, bright):
        a = trim(load(src))[:int(.5 * SR)]; n = int(dur * SR); t = np.arange(n) / SR; o = np.zeros(n); o[:min(n, len(a))] += norm(a, pk=1)[:n]; o += np.sin(2 * math.pi * (body * t + 40 * (1 - np.exp(-t * 26)) / 26)) * np.exp(-t * 21) * .9; o += bp(rng.normal(size=n), 700, bright) * np.exp(-t * 48) * 1.2; o = np.tanh(o * 2.1); return fade(norm(verb(o, tail, wet, 150, 2400), pk=.95), .0005, .2)
    G = sorted(f for f in files if re.match(r'gunshot-\d\.mp3', f)); 
    for i in range(3): save(f'pistol{i}', shot(G[i % len(G)], 74 + i * 3, .55, 1.3, .30, 9000), 80); save(f'carbine{i}', shot(G[(i + 1) % len(G)], 58 + i * 3, .7, 1.7, .42, 7000), 80)
    far = shot(G[0], 52, .6, 1.9, .9, 3000); save('shot_far', fade(norm(bp(far, 60, 1500), pk=.7), .001, .3))
    one = {'reload_a': ('reload-1.mp3', .6), 'reload_b': ('reload-2.mp3', .6), 'reload_c': ('reload-3.mp3', .6), 'casing0': ('casing-1.mp3', .3), 'casing1': ('casing-2.mp3', .3), 'dry': ('metalClick.mp3', .5), 'door_open': ('doorOpen_1.mp3', .6), 'door_close': ('doorClose_4.mp3', .6), 'door_metal': ('Door-Metal-Slam.ogg', .7), 'creak': ('Door-Creak-Short.ogg', .45), 'breaker': ('Switch-Breaker-Heavy.ogg', .9), 'lights': ('Light-On-Hall-Heavy.ogg', .8), 'flicker': ('Light-Tube-Flicker-On.ogg', .5), 'boom': ('Boom-Low-Distant.ogg', .7), 'spark': ('Spark-Zap-Short.ogg', .5), 'thud': ('Thud-Heavy-Dirt.ogg', .7), 'metal_hit': ('Metal-Hit.ogg', .6), 'paper': ('bookFlip2.mp3', .5), 'cloth': ('cloth2.mp3', .45), 'cloth2': ('cloth4.mp3', .45), 'switch': ('Switch-Breaker-Household.ogg', .6), 'heart': ('heartbeat-1.mp3', .7), 'breath': ('breath-1.mp3', .35), 'glass': ('Glass-Break-Bottle.ogg', .6), 'alarm': ('alarm-1.mp3', .4), 'key': ('click_002.mp3', .5), 'denied': ('digital-denied.flac', .4), 'granted': ('confirmation_002.mp3', .35), 'pick': ('beltHandle1.mp3', .55), 'dressing': ('cloth3.mp3', .6), 'wood_hit': ('Wood-Crack.ogg', .5), 'start': ('car_start-1.mp3', .7)}
    miss = [v[0] for v in one.values() if v[0] not in files]
    if miss: print('missing', miss, [f for f in files if any(q[:5].lower() in f.lower() for q in miss)][:30])
    for k, (f, pk) in one.items():
        if f in files: a = trim(load(f)); save(k, fade(norm(a[:int(3.5 * SR)], pk=pk), .001, .04))
    t = np.arange(int(.22 * SR)) / SR; save('click', fade(bp(norm(rng.normal(size=len(t)) * np.exp(-t * 90) + np.sin(2 * math.pi * 1650 * t) * np.exp(-t * 60) * .3, pk=.4), 500, 3300)))    # radio key-up
    save('hit', fade(norm(bp(rng.normal(size=6400), 200, 1600) * np.exp(-np.arange(6400) / SR * 26) + np.sin(2 * math.pi * 88 * np.arange(6400) / SR) * np.exp(-np.arange(6400) / SR * 22), pk=.6)))
    sn = rng.normal(size=9600); save('snow_hit', fade(norm(bp(sn, 500, 5200) * np.exp(-np.arange(9600) / SR * 24), pk=.4)))
    w = np.arange(int(1.3 * SR)) / SR; save('tape_start', fade(norm(np.sin(2 * math.pi * np.cumsum(120 + 260 * np.clip(w * 2, 0, 1)) / SR) * .12 * np.exp(-w * 2) + bp(rng.normal(size=len(w)), 800, 5000) * .05 + np.r_[np.zeros(200), rng.normal(size=500) * np.linspace(1, 0, 500), np.zeros(len(w) - 700)] * .6, pk=.6)))
    q = np.arange(int(1.6 * SR)) / SR; save('chime', fade(verb(sum(np.where(q > d, np.sin(2 * math.pi * f * (q - d)) * np.exp(-np.clip(q - d, 0, 9) * 4), 0) * .3 for f, d in ((523, 0), (392, .38))), .7, .4), .002, .1))
    # Quiet relay chatter: paired tones on each of eleven beats, the station's own signature
    m = np.zeros(SR * 6); 
    for i in range(11): s = int((.25 + i * .42) * SR); e = np.arange(int(.09 * SR)) / SR; m[s:s + len(e)] += np.sin(2 * math.pi * (880 if i % 3 else 1174) * e) * np.hanning(len(e)) * .5
    save('eleven', bp(m, 500, 3000), 56)

if 'voice' in what:
    src = open(os.path.dirname(os.path.abspath(__file__)) + '/../js/story/script.js').read(); L = dict((a, (b, c)) for a, b, c in re.findall(r"^\s*(\w+): \['(\w+)', '.*?', '(\w+)'\]", src, re.M)); L.update({a: (b, c) for a, b, c in re.findall(r"(\w+): \['(\w+)', '[^']*', '(\w+)'\]", src)}); dur = {}; V = 24000
    for id, (who, via) in L.items():
        f = f'{VO}/{id}.f32'
        if not os.path.exists(f): print('no voice for', id); continue
        a = np.fromfile(f, np.float32); a = resample_poly(a, 4, 3); a = trim(a, .012); a = bp(a, 70); a = norm(a, .1); a = np.tanh(a * 1.6) / 1.6
        if via == 'radio':
            a = bp(bp(a, 420, 2900, 3), 420, 2900, 2); a = np.tanh(norm(a, .16) * 2.6) * .5; env = np.interp(np.arange(len(a)), np.arange(0, len(a), 800), 1 + .25 * rng.normal(size=len(range(0, len(a), 800)))); n = bp(rng.normal(size=len(a) + 9600), 700, 3200) * .02; a = np.r_[np.zeros(4800), a * np.clip(env, .7, 1.2), np.zeros(4800)] + n; k = bp(rng.normal(size=1500) * np.exp(-np.arange(1500) / 260), 500, 3000) * .35; a[900:2400] += k; a[-2600:-1100] += k * .8; a = norm(a, .1)
        elif via == 'pa': a = bp(a, 380, 3600, 2); a = np.tanh(norm(a, .2) * 2.2) * .6; d = np.zeros(len(a) + SR); d[:len(a)] += a; [d.__setitem__(slice(s, s + len(a)), d[s:s + len(a)] + a * g) for s, g in ((int(.11 * SR), .45), (int(.24 * SR), .3), (int(.41 * SR), .16))]; a = norm(verb(d, 1.2, .35, 300, 2600), .11)
        elif via == 'tape': i = np.arange(len(a)); wow = 26 * np.sin(2 * math.pi * .7 * i / SR) + 5 * np.sin(2 * math.pi * 6.3 * i / SR); a = np.interp(i + wow, i, a); a = bp(a, 130, 5200); a = np.tanh(a * 3) / 2.4 + bp(rng.normal(size=len(a)), 1500, 7000) * .0045 + np.sin(2 * math.pi * 50 * i / SR) * .003; a = norm(a, .1)
        elif via == 'near': a = norm(bp(a, 90, 9000), .085)
        else: a = norm(a, .1)
        a = fade(a, .004, .05); save('v_' + id, a, 56); dur[id] = round(len(a) / SR, 2)
    j = json.load(open(META)) if os.path.exists(META) else {}; j['voice'] = dur; json.dump(j, open(META, 'w'), separators=(',', ':')); print('voices', len(dur), 'of', len(L), '%.0f s' % sum(dur.values()))

if 'score' in what:
    H = lambda m: 440 * 2 ** ((m - 69) / 12); R = 32000
    def bus(sec): return np.zeros((2, int(sec * R)))
    def put(b, a, t, g=1., pan=0.): i = int(t * R); n = min(a.shape[-1], b.shape[1] - i); th = (pan + 1) * math.pi / 4; b[0, i:i + n] += a[:n] * g * math.cos(th) * 1.4; b[1, i:i + n] += a[:n] * g * math.sin(th) * 1.4
    def string(f, d, br=900, a=1.5, r=2.0, v=.0018):   # detuned bowed ensemble
        n = int(d * R); t = np.arange(n) / R; o = np.zeros(n)
        for k in range(5): df = f * (1 + rng.normal() * .0028); ph = 2 * math.pi * np.cumsum(df * (1 + v * np.sin(2 * math.pi * (4.4 + k * .23) * t + k))) / R + rng.uniform(0, 6); o += sum(np.sin(ph * h) / h ** 1.25 for h in range(1, max(2, min(16, int(4200 / f)))))
        o = bp(o, 30, br) + bp(rng.normal(size=n), f * 1.8, f * 5) * .04; e = np.clip(t / a, 0, 1) * np.clip((d - t) / r, 0, 1); return o * np.sin(e * math.pi / 2) / 5
    def bell(f, d=5, b=1): t = np.arange(int(d * R)) / R; return sum(np.sin(2 * math.pi * f * h * t) * np.exp(-t * (1.1 + h * .9 * b)) * a for h, a in ((1, 1), (2.01, .45), (3.02, .22), (4.98, .09)))
    def piano(f, d=5): t = np.arange(int(d * R)) / R; return sum(np.sin(2 * math.pi * f * h * (1 + .0004 * h * h) * t + h) * np.exp(-t * (.75 + h * .55)) / h ** 1.35 for h in range(1, 9)) * (1 - np.exp(-t * 400))
    def thump(f=46, d=.9): t = np.arange(int(d * R)) / R; return np.sin(2 * math.pi * (f * t + 1.2 * (1 - np.exp(-t * 28)))) * np.exp(-t * 6)
    def wash(b, t=2.8, wet=.5):
        out = []
        for c in b: n = int(t * R); ir = rng.normal(size=n) * np.exp(-np.linspace(0, 6.5, n)); ir = bp(ir, 160, 3800); ir /= np.sqrt((ir ** 2).sum()); out.append(np.concatenate([c]) + fftconvolve(c, ir)[:len(c)] * wet)
        return np.array(out)
    # cold: D minor with a held second, eleven-note bell figure far away
    b = bus(52)
    for i, ch in enumerate(((38, 45, 53, 64), (38, 46, 53, 62), (36, 43, 52, 62), (38, 45, 50, 64))): [put(b, string(H(m), 15.5, 700 + 60 * i, 4, 5), i * 12, .30 / (1 + .15 * j), (-.6, .5, -.2, .6)[j]) for j, m in enumerate(ch)]
    for i, m in enumerate((74, 77, 74, 81, 76, 74, 69, 72, 74, 77, 76)): put(b, bell(H(m), 6, .8), 5 + i * 3.7, .045, math.sin(i * 2.1) * .7)
    loop('m_cold', wash(b), .075, 4, 96, R)
    # tension: low pulse, col-legno ticks, rising semitone
    b = bus(34)
    for i in range(32): put(b, thump(44 if i % 4 else 41), i * 1.0 + .02, .55 if i % 2 == 0 else .3); (i % 4 == 2) and put(b, bp(rng.normal(size=2600) * np.exp(-np.arange(2600) / 300), 900, 4000), i * 1.0 + .5, .10, .5)
    for i, ch in enumerate(((38, 45, 51), (38, 45, 52), (38, 46, 53), (37, 45, 52))): [put(b, string(H(m), 9.5, 620, 2.5, 3), i * 8, .24, (-.5, .1, .5)[j]) for j, m in enumerate(ch)]
    loop('m_tension', wash(b, 2, .4), .08, 2, 96, R)
    # combat: 7/8 ostinato
    b = bus(29.4 + 1.5); st = .21
    for i in range(int(29.4 / st) + 6):
        k = i % 14; m = [38, 38, 41, 38, 45, 38, 44, 38, 38, 41, 38, 46, 45, 41][k]; n = int(.2 * R); t = np.arange(n) / R; put(b, bp(sum(np.sin(2 * math.pi * H(m) * h * t) / h for h in range(1, 14)), 50, 1500) * np.exp(-t * 11), i * st, .28, -.25 if i % 2 else .25)
        if k in (0, 4, 7, 11): put(b, thump(50, .5), i * st, .75)
        if k in (3, 10): put(b, bp(rng.normal(size=7000) * np.exp(-np.arange(7000) / 1100), 400, 2600), i * st, .22, .3)
    for i in range(4): put(b, string(H(50 + (0, 1, 3, 1)[i]), 8, 1300, 1.5, 2), i * 7.35, .16, -.4); put(b, string(H(57 + (0, 1, 1, 0)[i]), 8, 1300, 1.5, 2), i * 7.35, .13, .4)
    loop('m_combat', wash(b, 1.2, .25), .1, 1.47, 96, R)
    # countdown: clock beat under a slow climbing line
    b = bus(50)
    for i in range(48): put(b, bp(rng.normal(size=1500) * np.exp(-np.arange(1500) / 120), 1500, 6000), i, .09, .35 if i % 2 else -.35); (i % 2 == 0) and put(b, thump(42), i, .5)
    for i, ch in enumerate(((38, 45, 57), (39, 46, 58), (41, 48, 60), (40, 45, 61), (38, 46, 62), (37, 45, 64))): [put(b, string(H(m), 10, 800 + i * 90, 2, 3), i * 8, .22, (-.5, .4, .1)[j]) for j, m in enumerate(ch)]
    loop('m_clock', wash(b, 2.2, .4), .085, 2, 96, R)
    def ending(name, chords, tune, br, kb=96):
        b = bus(74)
        for i, ch in enumerate(chords): [put(b, string(H(m), 11, br, 3, 4), i * 8, .23, (-.6, .4, -.1, .6)[j % 4]) for j, m in enumerate(ch)]
        for t, m, g in tune: put(b, piano(H(m), 6), t, .16 * g, .1 * math.sin(t)); 
        b = wash(b, 3.4, .55); n = int(6 * R); b[:, -n:] *= np.linspace(1, 0, n); save(name, b * .085 / rms(b), kb, R)
    ending('m_dawn', ((38, 45, 57, 66), (43, 50, 59, 66), (40, 47, 55, 64), (45, 52, 57, 61), (38, 45, 57, 66), (47, 54, 59, 62), (43, 50, 59, 69), (38, 45, 54, 66)), [(4 + i * 2.67, m, 1 if i % 3 == 0 else .75) for i, m in enumerate((78, 81, 74, 79, 78, 74, 76, 79, 71, 73, 76, 69, 78, 81, 85, 83, 81, 74, 79, 78, 74, 78, 74, 69))], 1500)
    ending('m_night', ((38, 45, 53, 57), (34, 46, 53, 62), (43, 46, 50, 58), (45, 52, 55, 61), (38, 45, 53, 57), (41, 48, 53, 60), (34, 46, 53, 58), (38, 45, 50, 57)), [(4 + i * 3.6, m, .8) for i, m in enumerate((74, 77, 76, 69, 74, 72, 70, 69, 74, 77, 81, 76, 74, 69, 65, 62))], 800)
    s = bus(5); put(s, thump(38, 3), .02, 1); put(s, string(H(37), 5, 500, .4, 3), 0, .5, -.3); put(s, string(H(44), 5, 900, .8, 3), 0, .3, .4); save('sting', wash(s, 2.4, .6) * .7, 80, R); s = bus(4); [put(s, string(H(m), 4, 1500, .05, 2.5), 0, .3, p) for m, p in ((50, -.5), (51, .5), (62, 0))]; put(s, thump(48, 1.5), 0, 1); save('alert', wash(s, 1.8, .4) * .55, 80, R)
if loops: j = json.load(open(META)) if os.path.exists(META) else {}; j.setdefault('loops', {}).update({k: round(v, 4) for k, v in loops.items()}); json.dump(j, open(META, 'w'), separators=(',', ':'))
print('files', len(glob.glob(f'{OUT}/*.mp3')), '%.1f MB' % (sum(map(os.path.getsize, glob.glob(f'{OUT}/*.mp3'))) / 1e6))
