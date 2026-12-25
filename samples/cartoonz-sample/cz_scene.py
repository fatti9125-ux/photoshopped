"""~52 s Cartoonz-style sample on the user's own Teen Bahuon scene-1 VO (0-51.7 s).
Original characters (cz_char.py) and sets (cz_set.py).  24 fps, 1920x1080.
Run:  python3 cz_scene.py <scratch_dir> [first last]   -> frames in <scratch>/frames, then mux.sh"""
import io, os, sys, math, json, hashlib, wave
import numpy as np, cairosvg
from PIL import Image
from multiprocessing import Pool
from cz_char import character_svg, CAST, f, line, shape, cr_path, INK
from cz_set import kitchen_svg, exterior_svg, render_plate, table_svg, contact_shadow, tiffin_svg

FPS = 24; OW, OH = 1920, 1080
S = sys.argv[1] if len(sys.argv) > 1 else '.'
DUR = 51.7; NF = int(DUR * FPS)

TURNS = [('N', 0.00, 6.43), ('rajesh', 7.13, 12.24), ('kiran', 13.14, 16.17), ('rajesh', 16.82, 18.72), ('meena', 19.47, 24.49),
         ('N', 25.09, 33.69), ('deepak', 34.39, 40.85), ('mohan', 41.59, 45.61), ('deepak', 46.25, 51.32)]

# ---------------------------------------------------------------- audio energy (dB per frame)
def energy():
    w = wave.open(os.path.join(S, 'cz_vo.wav')); sr = w.getframerate(); n = w.getnframes()
    a = np.frombuffer(w.readframes(n), dtype=np.int16).astype(np.float32) / 32768.0
    if w.getnchannels() == 2: a = a.reshape(-1, 2).mean(1)
    hop = sr // FPS; out = []
    for i in range(NF):
        seg = a[i * hop: i * hop + hop]
        out.append(20 * math.log10(max(1e-5, float(np.sqrt((seg ** 2).mean())) if len(seg) else 1e-5)))
    return np.array(out)


E = None


def speaker_at(t):
    for who, a, b in TURNS:
        if a <= t < b and who != 'N':
            return who
    return None


MOUTHS = {1: ['small', 'e', 'u', 'small'], 2: ['e', 'a', 'o', 'fv', 'e', 'a'], 3: ['a', 'o', 'a', 'clench', 'e', 'a']}


def lipsync(who, i):
    """mouth on twos from the VO level, only inside this character's turns."""
    i2 = i - (i % 2)
    t = i2 / FPS
    if speaker_at(t) != who:
        return None
    db = max(E[i2], E[min(NF - 1, i2 + 1)])
    lvl = 0 if db < -38 else 1 if db < -30 else 2 if db < -22 else 3
    if lvl == 0:
        return 'mbp' if (i2 // 2) % 3 == 0 else 'rest'
    seq = MOUTHS[lvl]
    return seq[(i2 // 2 * 7 + lvl) % len(seq)]


def talk_tilt(who, i):
    """head accents: new tilt target at each loud onset (min 18 f apart), 3-frame snap."""
    vals = [2.5, -1.5, 1.8, -2.4, 0.8]
    tgt = 0.0; last = -99; k = 0; prev_t = 0.0; ch = -99
    for j in range(max(0, i - 200), i + 1):
        if speaker_at(j / FPS) == who and E[j] > -24 and E[j - 1] <= -24 and j - last >= 18:
            prev_t = tgt; tgt = vals[k % len(vals)]; k += 1; last = j; ch = j
    if i - ch < 3:
        return prev_t + (tgt - prev_t) * (i - ch + 1) / 3
    return tgt


def blink(cid, i):
    # recompute deterministically: list of blink starts
    rng = np.random.RandomState(abs(hash(cid)) % 1000 + 7)
    t = int(rng.uniform(10, 50))
    while t <= i:
        d = i - t
        if d < 4:
            return ['half', 'closed', 'closed', 'half'][d]
        t += int(rng.uniform(2.2, 4.4) * FPS)
    return None


# stable hashing for blink seeds
def hash(s):
    return int(hashlib.md5(s.encode()).hexdigest()[:8], 16)


def ease(x):
    x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)


def lerp(a, b, x):
    return a + (b - a) * x


# ---------------------------------------------------------------- world layout
POS = {   # x, ny (top of torso), facing
    'rajesh': (1400, 1090, -1), 'deepak': (1990, 1090, 1), 'mohan': (2600, 1071, -1),
    'kiran': (560, 910, 1), 'meena': (3180, 910, -1), 'rani': (3620, 975, -1)}
MEN = ['rajesh', 'deepak', 'mohan']; WOMEN = ['rani', 'meena', 'kiran']
REST_MAN = [(95, 20, 'flat'), (85, 160, 'flat')]
REST_WOMAN = [(98, 92, 'open'), (82, 88, 'open')]
HUG = [(80, -10, 'fist'), (100, 190, 'fist')]


def arm_tween(a, b, x):
    return [(lerp(p[0], q[0], x), lerp(p[1], q[1], x), q[2] if x > 0.5 else p[2]) for p, q in zip(a, b)]


def gesture(rest, up, t, t_on, t_off, snap=0.2):
    """arm up between t_on..t_off with ~5-frame eased snap in/out."""
    if t < t_on or t > t_off + snap:
        return rest
    if t < t_on + snap:
        return arm_tween(rest, up, ease((t - t_on) / snap))
    if t > t_off:
        return arm_tween(up, rest, ease((t - t_off) / snap))
    return up


# ---------------------------------------------------------------- shots
def cam_rect(cx, top, w):
    return (cx - w / 2, top, w)


SHOTS = [
    # (start, end, name, cam_from, cam_to)
    (0.00, 4.20, 'ext', (0, 0, 3840), (240, 120, 3500)),
    (4.20, 7.00, 'wide', (0, 0, 3840), (110, 60, 3640)),
    (7.00, 12.70, 'rajesh', cam_rect(1460, 620, 1500), cam_rect(1450, 640, 1420)),
    (12.70, 16.60, 'kiran', cam_rect(800, 470, 1560), cam_rect(800, 470, 1560)),
    (16.60, 17.50, 'tiffin', cam_rect(1440, 1225, 640), cam_rect(1440, 1235, 600)),
    (17.50, 19.30, 'rajesh_close', cam_rect(1420, 600, 1300), cam_rect(1420, 650, 1060)),
    (19.30, 25.00, 'meena', cam_rect(3060, 470, 1560), cam_rect(3070, 480, 1500)),
    (25.00, 29.90, 'tap', cam_rect(500, 860, 620), cam_rect(510, 875, 560)),
    (29.90, 33.90, 'group', cam_rect(1920, 60, 3700), cam_rect(1920, 100, 3560)),
    (33.90, 41.30, 'deepak', cam_rect(2000, 620, 1500), cam_rect(2000, 640, 1420)),
    (41.30, 46.00, 'mohan', cam_rect(2590, 590, 1500), cam_rect(2590, 600, 1440)),
    (46.00, 51.70, 'two', cam_rect(2300, 520, 2050), cam_rect(2300, 540, 1960)),
]


def shot_at(t):
    for sh in SHOTS:
        if sh[0] <= t < sh[1]:
            return sh
    return SHOTS[-1]


def cam_at(sh, t):
    if sh[2] == 'rajesh_close':     # punch-in over 6 frames, then hold
        x = ease((t - sh[0]) / 0.25)
    else:
        x = ease((t - sh[0]) / (sh[1] - sh[0]))
    return tuple(lerp(a, b, x) for a, b in zip(sh[3], sh[4]))


# ---------------------------------------------------------------- per-frame character state
def char_state(cid, i, sh):
    t = i / FPS
    x, ny, facing = POS[cid]
    spk = speaker_at(t)
    pose = {'arms': REST_MAN if cid in MEN else REST_WOMAN}
    face = {'eyes': 'open', 'brows': (0, 0, 0), 'mouth': 'rest'}
    # default gaze: at the speaker, else forward
    if spk and spk != cid:
        sx = POS[spk][0]
        face['gaze'] = ((1 if sx > x else -1) * facing * 0.85, 0.05)
    else:
        face['gaze'] = (0.45, 0.0)
    name = sh[2]
    dx = 0.0
    # ---------------- acting by character / time
    if cid == 'rajesh':
        face.update(brows=(0.0, 0.9, 0), eyes='open')
        if 7.0 <= t < 12.7:
            pose['arms'] = gesture(REST_MAN, [(95, 20, 'flat'), (60, -40, 'palm')], t, 9.85, 12.2)
        if t >= 16.6:
            face.update(eyes='wide', brows=(1.0, 0.0, 0.0), mouth='frown')
            pose['arms'] = gesture(REST_MAN, [(95, 20, 'flat'), (60, -40, 'palm')], t, 16.45, 19.0)
            if t >= 19.3:
                face.update(eyes='open', brows=(0.2, 0.8, 0.0))
        if 29.9 <= t < 33.9:
            face.update(eyes='half', brows=(0, 0, 0), mouth='frown', gaze=(0.8, 0.1))
    if cid == 'kiran':
        face.update(eyes='half', brows=(0.1, 0, 0.9), mouth='smirk')
        if 12.7 <= t < 16.6:
            pose['arms'] = gesture(REST_WOMAN, [(98, 92, 'open'), (25, 12, 'point')], t, 13.55, 16.1)
            face['gaze'] = (0.7, 0.05)
        if 29.9 <= t < 33.9:
            face.update(eyes='half', brows=(0, 0, 0), mouth='rest', gaze=(-0.85, 0.15))
    if cid == 'meena':
        face.update(eyes='sad', brows=(0.3, -1.0, 0), mouth='frown')
        if 19.3 <= t < 25.0:
            pose['arms'] = gesture(REST_WOMAN, [(98, 92, 'open'), (55, -55, 'palm')], t, 20.0, 24.3)
        if 29.9 <= t < 33.9:
            face.update(eyes='half', brows=(0, 0, 0), mouth='rest', gaze=(0.85, 0.15))
    if cid == 'rani':
        face.update(eyes='open', brows=(0.4, -0.4, 0), mouth='small')
        if 29.9 <= t < 33.9:
            face.update(eyes='half', mouth='rest', gaze=(0.85, 0.15))
    if cid == 'deepak':
        face.update(eyes='sad', brows=(0.4, -1.1, 0), mouth='clench' if (i // 3) % 2 else 'rest')
        pose['arms'] = HUG
        dx = (3 if (i // 2) % 2 else -3)                 # shiver
        if 29.9 <= t < 33.9:
            face.update(eyes='half', gaze=(-0.8, 0.1))
        if t >= 46.0:
            face.update(eyes='angry', brows=(-0.2, 1.2, 0))
            pose['arms'] = gesture(HUG, [(80, -10, 'fist'), (-4, -6, 'point')], t, 46.6, 51.2)
            if t > 46.6: dx = 0
    if cid == 'mohan':
        face.update(eyes='half', brows=(0.3, -0.8, 0), mouth='smirk', sweat=True, gaze=(-0.85, 0.2))
        if 29.9 <= t < 33.9:
            face.update(gaze=(0.85, 0.1), sweat=False)
        if 46.0 <= t:
            face['gaze'] = (-0.85, 0.25)
            if t >= 49.2:
                face.update(eyes='wide', brows=(1.0, -0.4, 0), mouth='small', gaze=(0.6, 0.0))
    # ---------------- talking: lip-sync, head accents
    m = lipsync(cid, i)
    if m:
        face['mouth'] = m
        pose['tilt'] = talk_tilt(cid, i)
    b = blink(cid, i)
    if b:
        face['eyes'] = b if face['eyes'] not in ('closed', 'happy') else face['eyes']
    return dict(x=x + dx, ny=ny, facing=facing, pose=pose, face=face)


def fx_svg(i, sh):
    t = i / FPS; out = ''
    name = sh[2]
    if name == 'ext':      # drifting fog bands
        for k, (y, w, sp) in enumerate([(1500, 1700, 60), (1650, 2100, 45), (1250, 1500, 80), (1820, 2400, 35)]):
            cx = (-600 + k * 1300 + sp * t * 6) % 5200 - 700
            out += f'<ellipse cx="{f(cx)}" cy="{y}" rx="{w}" ry="{w*0.12}" fill="#ffffff" opacity="0.35"/>'
    if name == 'tap':
        sx, sy = 567, 990           # spout tip
        if 27.3 <= t < 27.95:       # air sputter: puffs + motion ticks on twos
            k = int((t - 27.3) * FPS) // 2
            for j in range(3):
                r = 7 + ((k + j) % 3) * 5
                out += f'<circle cx="{f(sx - 14 + ((k * 7 + j * 11) % 30))}" cy="{f(sy + 12 + j * 16 + (k % 2) * 6)}" r="{r}" fill="#ffffff" stroke="{INK}" stroke-width="2.5" opacity="0.9"/>'
            for j, a in enumerate((-40, 0, 40)):
                ra = math.radians(a + 90)
                out += line(f'M{f(sx + 30*math.cos(ra) + 40)},{f(sy - 10 + 30*math.sin(ra) - 40)} l{f(14*math.cos(ra))},{f(14*math.sin(ra))}', 3)
        if 28.3 <= t < 29.4:        # drop swells at the spout
            g = ease((t - 28.3) / 1.1)
            r = 2 + 6 * g
            out += shape(f'M{sx},{sy} Q{f(sx + r)},{f(sy + r*1.6)} {sx},{f(sy + r*2.2)} Q{f(sx - r)},{f(sy + r*1.6)} {sx},{sy} Z', '#bfe6f5', 2.5)
        if 29.4 <= t < 29.6:        # falls
            y = sy + 18 + (t - 29.4) / 0.2 * 105
            out += shape(f'M{sx},{f(y)} Q{sx + 8},{f(y + 13)} {sx},{f(y + 18)} Q{sx - 8},{f(y + 13)} {sx},{f(y)} Z', '#bfe6f5', 2.5)
        if 29.6 <= t < 29.9:        # tiny splash
            k = (t - 29.6) / 0.3
            for a in (-60, -20, 20, 60):
                ra = math.radians(a - 90)
                out += line(f'M{f(sx + 10*math.cos(ra))},{f(1112 + 10*math.sin(ra))} l{f((8 + 10*k)*math.cos(ra))},{f((8 + 10*k)*math.sin(ra))}', 2.5, '#5aa6c8')
    if name in ('deepak',) and speaker_at(t) != 'deepak' or (name == 'deepak' and (i // 2) % 2):
        x, ny, _ = POS['deepak']; h = CAST['deepak'].h
        for sgn in (-1, 1):
            for j in range(2):
                cx = x + sgn * (0.78 + j * 0.10) * h; cy = ny - 0.35 * h + j * 0.18 * h
                out += line(f'M{f(cx)},{f(cy - 30)} q{f(sgn*14)},20 0,40 q{f(-sgn*14)},20 0,40', 4)
    return out


def tiffins(t):
    st = 'open' if t >= 16.7 else 'closed'
    lift = 0 if t >= 16.86 else (16.86 - t) * 200 if t >= 16.7 else 0
    return [dict(x=1440, y=1530, s=1.0, state=st, lid_lift=lift), dict(x=2000, y=1530, s=1.0), dict(x=2560, y=1530, s=1.0)]


def scene_svg(i):
    t = i / FPS; sh = shot_at(t); cam = cam_at(sh, t)
    x0, y0, cw = cam; ch = cw * OH / OW
    parts = []
    if sh[2] not in ('ext', 'tap'):
        st = {c: char_state(c, i, sh) for c in CAST}
        fronts = []
        for c in MEN:
            s_ = st[c]
            full = character_svg(c, s_['x'], s_['ny'], s_['pose'], s_['face'], s_['facing'], uid=f'{c}{i}')
            # split: whole character behind the table, near arm again in front (it rests on the top)
            parts.append(full)
        parts.append(table_svg(tiffins(t)))
        for c in MEN:     # near arm + hand redrawn over the table top
            s_ = st[c]
            p2 = dict(s_['pose']); p2['only_near'] = True
            fronts.append(near_arm_svg(c, s_, i))
        parts += fronts
        for c in WOMEN:
            s_ = st[c]
            parts.append(contact_shadow(s_['x'], 1905, 230))
            parts.append(character_svg(c, s_['x'], s_['ny'], s_['pose'], s_['face'], s_['facing'], uid=f'{c}{i}'))
    parts.append(fx_svg(i, sh))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{OW}" height="{OH}" viewBox="{f(x0)} {f(y0)} {f(cw)} {f(ch)}">' + ''.join(parts) + '</svg>'), sh, cam


def near_arm_svg(cid, s_, i):
    from cz_char import body_svg, CAST as C
    c = C[cid]
    _, front = body_svg(c, 0.0, 0.0, s_['pose'], f'na{cid}{i}')
    return f'<g transform="translate({f(s_["x"])},{f(s_["ny"])}) scale({s_["facing"]},1)">{front}</g>'


# ---------------------------------------------------------------- render
PLATES = {}


def plate_for(sh):
    key = sh[2]
    if key not in PLATES:
        cam = sh[3] if sh[3][2] >= sh[4][2] else sh[4]
        fn = exterior_svg if key == 'ext' else kitchen_svg
        PLATES[key] = (cam, render_plate(fn, cam, int(OW * 1.1), int(OH * 1.1)))
    return PLATES[key]


def render(i):
    out = os.path.join(S, 'frames', f'{i:05d}.jpg')
    if os.path.exists(out):
        return
    svg, sh, cam = scene_svg(i)
    pcam, plate = plate_for(sh)
    sx = plate.width / pcam[2]
    box = ((cam[0] - pcam[0]) * sx, (cam[1] - pcam[1]) * sx, (cam[0] - pcam[0] + cam[2]) * sx, (cam[1] - pcam[1] + cam[2] * OH / OW) * sx)
    bg = plate.resize((OW, OH), Image.LANCZOS, box=box).convert('RGBA')
    fg = Image.open(io.BytesIO(cairosvg.svg2png(bytestring=svg.encode()))).convert('RGBA')
    bg.alpha_composite(fg)
    im = bg.convert('RGB')
    t = i / FPS
    if sh[2] == 'tap' and 27.3 <= t < 27.95:      # camera shake on twos during the sputter
        k = (i // 2) % 4
        dx, dy = [(6, -4), (-5, 3), (4, 5), (-6, -3)][k]
        im = im.transform(im.size, Image.AFFINE, (1, 0, dx, 0, 1, dy), resample=Image.BILINEAR, fillcolor=(0, 0, 0))
        im = im.resize((OW + 16, OH + 9)).crop((8, 4, OW + 8, OH + 4))
    im.save(out, quality=94)


def init():
    global E
    E = energy()


if __name__ == '__main__':
    os.makedirs(os.path.join(S, 'frames'), exist_ok=True)
    a = int(sys.argv[2]) if len(sys.argv) > 2 else 0
    b = int(sys.argv[3]) if len(sys.argv) > 3 else NF
    frames = list(range(a, b))
    if len(sys.argv) > 4:
        frames = [int(v) for v in sys.argv[4].split(',')]
    with Pool(4, initializer=init) as p:
        for k, _ in enumerate(p.imap_unordered(render, frames, chunksize=4)):
            if k % 100 == 0:
                print(k, flush=True)
