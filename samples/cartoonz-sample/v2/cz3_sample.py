"""1-minute approval sample on the user's own VO (0-64 s of 'Family group chat').
usage: python3 cz3_sample.py <vo48.wav> <outdir> [--frames a:b] [--only shotidx] [--still t1,t2,...]
Cast (2 only, per the approval gate): BUNTY (narrator) and MAMAJI (the forwarder)."""
import io, os, sys, math, json, subprocess
import numpy as np, cairosvg
from PIL import Image
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cz3_sets as Z
import cz3_ui as U
import cz3_char as CH
from cz3_char import build, CAST
from cz3_poses import POSES, arm
from cz3_anim import Track, FaceTrack, LipSync, FPS
from cz3 import f

VO = sys.argv[1]
OUT = sys.argv[2]
OW, OH = 1920, 1080
DUR = 64.6
LS = LipSync(VO)

# ------------------------------------------------------------------ extra poses for this script
PH_L = dict(armL=arm((-0.12, 0.28, 0.60), pole=(0.5, 1.0, -0.3), palm=(0.15, 0.25, -1.0), hand='grip', prop='phone', fdir=(0.15, -1.0, -0.2)))
POSES['sit_phone'] = dict(POSES['sit'], **PH_L, head=(0, 18, 0))
POSES['sit_phone_show'] = dict(POSES['sit'], armL=arm((0.05, 0.22, 0.80), pole=(0.4, 1.0, -0.3), palm=(0.0, 0.1, 1.0), hand='grip', prop='phone', fdir=(0.05, -1.0, 0.1)))
POSES['sit_groggy'] = dict(POSES['sit'], lean=10, head=(0, 14, 6),
                           armR=arm((-0.10, 0.42, 0.45), pole=(0.3, 0.8, -0.6), palm=(0.0, -0.3, -1.0), hand='relax'))
POSES['sit_tap'] = dict(POSES['sit_phone'], armR=arm((-0.30, 0.34, 0.62), pole=(0.6, 1.0, -0.3), palm=(0.0, 0.0, -1.0), hand='point', fdir=(0.4, -0.2, 0.2)))
POSES['judge_fist_up'] = dict(armR=arm((0.20, -0.30, 0.45), pole=(0.6, 1.0, -0.2), palm=(-0.4, 0.0, 0.8), hand='fist'), lean=-6, head=(0, -4, 0))
POSES['judge_point'] = dict(armR=arm((0.10, 0.10, 0.98), pole=(0.6, 1.0, -0.3), palm=(-0.3, 0.3, 0.6), hand='point'), lean=10, head=(0, 4, 0))
POSES['lie'] = dict(armL=arm((0.20, 0.85, 0.05)), armR=arm((0.20, 0.85, 0.05)))

ROOM_GY = 1950       # host stand ground line
BSC = 380            # Bunty scale (world px / unit) in the room
EDGE_X, EDGE_Y = 2560, 1420   # Bunty sits on the bed's front edge here
SIT_ROOT = EDGE_Y + CAST['bunty'].hip_h * 0.58 * BSC
PHONE_TABLE = (2272, 1322)
GRAB_T = 34.35


def look_from(cid, ax, ay, sc, wx, wy, z=0.3):
    """3D look-at point (in the actor's own unit space) for a world-pixel target."""
    return ((wx - ax) / sc, (wy - ay) / sc, z)


def bunty_wt_to_table(lean_drop=0.0):
    return ((PHONE_TABLE[0] - EDGE_X) / BSC, (PHONE_TABLE[1] - 10 - SIT_ROOT) / BSC, 0.25)


# ------------------------------------------------------------------ shots
def A(cid, x, y, sc, keys, faces, talk=False, rot=None, seed=1, **kw):
    d = dict(cid=cid, x=x, y=y, sc=sc, track=Track(cid, keys), face=FaceTrack(faces, seed), talk=talk, rot=rot)
    d.update(kw)
    return d


def shots():
    S = []
    # --- host corner (Bunty's room, day). Narrator talks to camera, real pose changes on the beats.
    host = lambda keys, faces: A('bunty', 1650, ROOM_GY, BSC, keys, faces, talk=True, seed=3)
    S.append(dict(t0=0.0, t1=4.45, set='room_day', cam=(700, 905, 1950),
                  actors=[host([(0.0, 'neutral', {'yaw': 22}), (0.30, 'talk_palm', {'yaw': 22}, 8), (2.35, 'fold_arms', {'yaw': 14}, 8)],
                               [(0.0, 'happy'), (2.35, 'skeptical', {'look': 'cam'})])]))
    S.append(dict(t0=4.45, t1=9.25, set='room_day', cam=(960, 850, 1500),
                  actors=[host([(4.45, 'fold_arms', {'yaw': -12}), (4.62, 'point_out', {'yaw': -18, 'head': (-20, 0, 0)}, 7),
                                (6.55, 'talk_two', {'yaw': -10}, 8), (7.95, 'pinch', {'yaw': -14}, 7)],
                               [(4.45, 'happy', {'look': (1.0, -0.1)}), (6.55, 'calm'), (7.95, 'skeptical')])]))
    S.append(dict(t0=9.25, t1=13.3, set='room_day', cam=(700, 905, 1950),
                  actors=[host([(9.25, 'pinch', {'yaw': 18}), (9.42, 'chest_self', {'yaw': 18}, 7), (10.95, 'fear', {'yaw': 10}, 5),
                                (12.4, 'clasp', {'yaw': 12}, 9)],
                               [(9.25, 'embarrassed'), (10.95, 'terrified', {'mouth': 'o'}), (12.4, 'embarrassed', {'sweat': True})])]))
    # --- phone insert: 'left the group'
    S.append(dict(t0=13.3, t1=16.2, ui=lambda t: U.chat_left_group(t, 13.3)))
    # --- family-court cutaway: two characters facing each other, eye lines locked
    mx, my, msc = 2450, 1390, 400
    bx, by = 820, 1700
    m_head = (mx - 0.25 * msc, my - 2.95 * msc); b_head = (bx + 0.1 * BSC, by - 2.0 * BSC)
    S.append(dict(t0=16.2, t1=19.35, set='court', cam=(330, 60, 3300), fg=lambda t: Z.judge_bench_svg() + Z.dock_svg(),
                  actors=[A('mamaji', mx, my, msc,
                            [(16.2, 'neutral', {'yaw': -55}), (16.35, 'judge_fist_up', {'yaw': -55}, 6),
                             (16.85, dict(POSES['neutral'], armR=dict(wt=((mx - 150 - mx) / msc, (Z.JUDGE['top'] - 18 - my) / msc, 0.55), pole=(0.6, 1.0, -0.2),
                                                                       palm=(-0.2, 1.0, 0.2), hand='fist'), lean=14), {'yaw': -55}, 4),
                             (17.55, 'judge_point', {'yaw': -55}, 7)],
                            [(16.2, 'furious', {'look': look_from('mamaji', mx, my, msc, *b_head)}),
                             (17.55, 'skeptical', {'look': look_from('mamaji', mx, my, msc, *b_head)})], seed=5),
                          A('bunty', bx, by, BSC,
                            [(16.2, 'clasp', {'yaw': 48}), (17.08, 'fear', {'yaw': 40}, 4), (18.3, 'clasp', {'yaw': 45}, 10)],
                            [(16.2, 'embarrassed', {'look': look_from('bunty', bx, by, BSC, *m_head)}),
                             (17.08, 'terrified', {'look': look_from('bunty', bx, by, BSC, *m_head)}),
                             (18.3, 'embarrassed', {'sweat': True, 'look': look_from('bunty', bx, by, BSC, *m_head)})], seed=8)]))
    # --- 5:47 am, Bunty asleep
    lie = lambda faces, keys=None, **kw: A('bunty', 3200, 1228, 300, keys or [(0, 'lie')], faces, rot=-84, seed=2, **kw)
    S.append(dict(t0=19.35, t1=23.0, set='room_night', night=True, cam=(1700, 760, 2140),
                  actors=[lie([(0, 'sleepy', {'eyes': 'closed', 'mouth': 'small'})])], fg=lambda t: Z.blanket_svg(True, 1.7),
                  over_world=lambda t: U.zzz(t, 2600, 1150, 1.3) + phone_on_table(t)))
    S.append(dict(t0=23.0, t1=25.55, set='room_night', night=True, cam=(1925, 1105, 560), over_world=lambda t: phone_on_table(t)))
    S.append(dict(t0=25.55, t1=31.6, set='room_night', night=True, cam=(1980, 830, 1560),
                  actors=[lie([(25.55, 'sleepy', {'eyes': 'closed', 'mouth': 'small'}), (28.3, 'surprise', {'eyes': 'wide'}), (29.4, 'terrified', {'mouth': 'scream'}),
                               (30.4, 'surprise', {'eyes': 'wide', 'mouth': 'o', 'look': (-1.0, 0.3)})], jolt=28.3)],
                  fg=lambda t: Z.blanket_svg(True, 1.7),
                  over_world=lambda t: (U.zzz(t, 2600, 1150, 1.3) if t < 28.2 else '') + phone_on_table(t)))
    # --- sits up on the bed edge, shaky reach, grab (hand contact), phone to face
    sit_keys = [(31.6, 'sit_groggy', {'yaw': -25}), (32.45, 'sit', {'yaw': -40, 'head': (-25, 12, 0)}, 8),
                (33.2, dict(POSES['sit'], armL=dict(wt=bunty_wt_to_table(), pole=(0.4, 0.6, -0.6), palm=(0.0, 1.0, 0.1), hand='open'), lean=24),
                 {'yaw': -62, 'head': (-10, 18, 0)}, 14, 'io'),
                (GRAB_T, dict(POSES['sit'], armL=dict(wt=bunty_wt_to_table(), pole=(0.4, 0.6, -0.6), palm=(0.0, 1.0, 0.1), hand='grip', prop='phone',
                                                      fdir=(-0.6, 0.2, 0.6)), lean=24), {'yaw': -62, 'head': (-10, 18, 0)}, 1),
                (34.75, 'sit_phone', {'yaw': -30}, 11, 'io')]
    S.append(dict(t0=31.6, t1=37.0, set='room_night', night=True, cam=(1880, 760, 1600), fg=lambda t: '',
                  actors=[A('bunty', EDGE_X, SIT_ROOT, BSC, sit_keys,
                            [(31.6, 'sleepy'), (32.45, 'surprise', {'look': (-1.0, 0.4)}), (33.2, 'terrified', {'mouth': 'clench', 'look': (-1.0, 0.8)}),
                             (35.4, 'confused', {'eyes': 'squint', 'look': (0.0, 0.5)})], seed=4, shake=(33.2, 36.6, 0.018), glow=34.6)],
                  over_world=lambda t: phone_on_table(t)))
    S.append(dict(t0=37.0, t1=40.35, ui=lambda t: U.chat_flower(t, 37.0, None)))
    S.append(dict(t0=40.35, t1=42.35, set='room_night', night=True, cam=(2120, 640, 1050),
                  actors=[A('bunty', EDGE_X, SIT_ROOT, BSC, [(40.35, 'sit_phone', {'yaw': -30}), (41.2, 'sit_phone', {'yaw': -30, 'head': (0, 22, -7)}, 10, 'io')],
                            [(40.35, 'confused', {'eyes': 'squint', 'look': (0.0, 0.5)}), (41.2, 'skeptical', {'look': (0.0, 0.6)})], seed=6, glow=0.0)]))
    S.append(dict(t0=42.35, t1=47.1, ui=lambda t: U.chat_flower(t, 37.0, 43.62)))
    # --- deadpan to camera: he says the punchline himself (lip-sync on)
    S.append(dict(t0=47.1, t1=53.35, set='room_night', night=True, cam=(1980, 760, 1250),
                  actors=[A('bunty', EDGE_X, SIT_ROOT, BSC,
                            [(47.1, 'sit_phone', {'yaw': -30}), (47.35, 'sit_phone', {'yaw': -12, 'head': (12, 0, 0)}, 8),
                             (50.35, 'sit_phone_show', {'yaw': -8, 'head': (6, -4, 3)}, 8), (52.3, 'sit_phone_show', {'yaw': -8, 'head': (6, 6, -6)}, 9, 'io')],
                            [(47.1, 'deadpan', {'look': (0.0, 0.5)}), (47.4, 'deadpan', {'look': 'cam'}), (50.35, 'skeptical', {'look': 'cam'}),
                             (52.3, 'deadpan', {'look': 'cam'})], talk=True, seed=7, glow=0.0, screen='#ff8fc4')]))
    # --- the forwarder
    mmx, msc2 = 1975, 330
    mroot = Z.SOFA['seat'] + CAST['mamaji'].hip_h * 0.58 * msc2
    S.append(dict(t0=53.35, t1=57.6, set='living', cam=(1110, 540, 1750),
                  actors=[A('mamaji', mmx, mroot, msc2, [(53.35, 'sit_phone', {'yaw': 18}), (55.0, 'sit_tap', {'yaw': 18}, 6)],
                            [(53.35, 'smug', {'look': (0.0, 0.7)}), (55.0, 'happy', {'look': (0.0, 0.7)})], seed=9, glow=0.0)],
                  over=lambda t: U.title_stamp(t, 54.25, 'THE FORWARDER')))
    S.append(dict(t0=57.6, t1=DUR, set='living', cam=(1150, 560, 1650),
                  actors=[A('mamaji', mmx, mroot, msc2,
                            [(57.6, 'sit_phone', {'yaw': 18}), (58.0, 'sit_phone', {'yaw': 18, 'head': (0, 24, 0)}, 6),
                             (60.55, 'sit_tap', {'yaw': 18}, 4), (62.35, 'sit_tap', {'yaw': 10, 'head': (8, -6, 4)}, 8)],
                            [(57.6, 'surprise', {'look': (0.0, 0.7)}), (58.6, 'happy', {'look': (0.0, 0.7)}), (60.55, 'smug', {'look': (0.0, 0.7)}),
                             (62.35, 'smug', {'look': 'cam', 'brows': (0.6, 0.0, 1.2)})], seed=10, glow=0.0, pings=57.8, burst=60.6)]))
    return S


def phone_on_table(t):
    if t >= GRAB_T:
        return ''
    x, y = PHONE_TABLE
    buzz = 27.5 <= t < GRAB_T
    jx = math.sin(t * 95) * 5 if buzz else 0
    jy = math.cos(t * 77) * 2 if buzz else 0
    scr = '#bfe9ff' if buzz else '#20242e'
    s = f'<g transform="translate({f(jx)},{f(jy)})"><path d="M{x - 50},{y + 6} L{x - 30},{y - 12} L{x + 52},{y - 12} L{x + 36},{y + 6} Z" fill="#20242e" stroke="#120e16" stroke-width="5"/>'
    s += f'<path d="M{x - 40},{y + 2} L{x - 27},{y - 8} L{x + 42},{y - 8} L{x + 30},{y + 2} Z" fill="{scr}"/></g>'
    if buzz:
        s += f'<ellipse cx="{x}" cy="{y - 30}" rx="140" ry="90" fill="#bfe9ff" opacity="{f(0.16 + 0.08 * math.sin(t * 20))}"/>'
        s += U.buzz_lines(x, y - 10, t, 1.3)
    return s


SHOTS = shots()


def shot_at(t):
    for k, s in enumerate(SHOTS):
        if s['t0'] <= t < s['t1']:
            return k, s
    return len(SHOTS) - 1, SHOTS[-1]


PLATES = {}


def plate(k, s):
    if k not in PLATES:
        svg = {'room_day': Z.room_svg(False), 'room_night': Z.room_svg(True), 'court': Z.court_svg(), 'living': Z.living_svg()}[s['set']]
        PLATES[k] = np.asarray(Z.render_plate(svg, s['cam'], OW, OH)).astype(np.float32)
    return PLATES[k]


def wrap(svg_body, cam):
    x0, y0, cw = cam; ch = cw * OH / OW
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{OW}" height="{OH}" viewBox="{f(x0)} {f(y0)} {f(cw)} {f(ch)}">{U.DEFS}{svg_body}</svg>'


def rgba(svg):
    return np.asarray(Image.open(io.BytesIO(cairosvg.svg2png(bytestring=svg.encode()))).convert('RGBA')).astype(np.float32)


def actor_svg(a, t, k):
    pose = dict(a['track'].at(t))
    F = a['face'].at(t)
    if a.get('shake') and a['shake'][0] <= t < a['shake'][1]:
        amp = a['shake'][2]
        for nm in ('armL',):
            d = dict(pose[nm])
            key = 'wt' if 'wt' in d else 'w'
            d[key] = (d[key][0] + amp * math.sin(t * 71), d[key][1] + amp * math.sin(t * 53 + 1), d[key][2])
            pose[nm] = d
    if a['talk']:
        e = LS.energy(t)
        if e > 0.07:
            v = LS.mouth(t)
            if F.get('mouth') in ('scream', 'laugh') and v in ('a', 'o', 'e'):
                v = F['mouth']
            F['mouth'] = v
            hy, hp, hr = pose['head']
            pose['head'] = (hy, hp + LS.nod(t), hr)
        else:
            F['mouth'] = F.get('mouth', 'rest') if F.get('mouth') not in ('a', 'e', 'o') else 'rest'
    # breathing: 0.5 deg lean, 3.6 s period (no bobbing)
    pose['lean'] = pose.get('lean', 0) + 0.5 * math.sin(t * 2 * math.pi / 3.6 + a['x'])
    CH.PHONE_SCREEN['col'] = a.get('screen', '#bfe3f2')
    uid = f'a{k}{a["cid"]}'
    if a['rot'] is not None:
        rot = a['rot']; dx = dy = 0.0
        if a.get('jolt') is not None and t >= a['jolt']:
            u = t - a['jolt']
            rot += 9 * math.exp(-u / 0.35) * math.cos(u * 18)
            dy = -40 * math.exp(-u / 0.25) * abs(math.sin(u * 14))
        rot += 0.7 * math.sin(t * 2 * math.pi / 3.2)
        body, info = build(a['cid'], 0, 0, a['sc'], pose, F, uid=uid)
        return f'<g transform="translate({f(a["x"])},{f(a["y"] + dy)}) rotate({f(rot)})">{body}</g>', info
    return build(a['cid'], a['x'], a['y'], a['sc'], pose, F, uid=uid)


def frame(i):
    t = i / FPS
    k, s = shot_at(t)
    if 'ui' in s:
        svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{OW}" height="{OH}">{U.DEFS}{s["ui"](t)}</svg>'
        im = rgba(svg)[..., :3]
    else:
        bg = plate(k, s).copy()
        body = ''
        glows = []
        for a in s.get('actors', []):
            sv, info = actor_svg(a, t, k)
            body += sv
            if a.get('glow') is not None and t >= a['glow'] and a['rot'] is None:
                wx, wy = info['ctx'].sp(info['wrist'][1])
                glows.append((wx, wy))
            if a.get('pings') is not None:
                wx, wy = info['ctx'].sp(info['wrist'][1])
                s['_phone'] = (wx, wy)
        if 'fg' in s:
            body += s['fg'](t)
        if 'over_world' in s:
            body += s['over_world'](t)
        lay = rgba(wrap(body, s['cam']))
        al = lay[..., 3:4] / 255.0
        col = lay[..., :3]
        if s.get('night'):
            col = col * np.array([0.60, 0.66, 0.92], np.float32)
        im = bg * (1 - al) + col * al
        if glows:
            x0, y0, cw = s['cam']; sx = OW / cw
            Y, X = np.mgrid[0:OH, 0:OW].astype(np.float32)
            for wx, wy in glows:
                px, py = (wx - x0) * sx, (wy - y0) * sx
                r = 170 * sx
                g = np.exp(-((X - px) ** 2 + (Y - py) ** 2) / (2 * r * r))[..., None]
                im = im + g * np.array([70, 95, 120], np.float32) * (0.55 if s.get('night') else 0.25)
        ov = ''
        if 'over' in s:
            ov += s['over'](t)
        for a in s.get('actors', []):
            if a.get('pings') is not None and '_phone' in s:
                x0, y0, cw = s['cam']; sx = OW / cw
                px, py = (s['_phone'][0] - x0) * sx, (s['_phone'][1] - y0) * sx
                ov += U.ping_bubbles(t, a['pings'], px, py, ['BREAKING!!', 'SACH YA JHOOTH?', 'Sabko bhejo', 'Chand pe chai!', '100% SACH'], 0.5)
                if t >= a['burst']:
                    ov += U.fwd_burst(t, a['burst'], px, py, n=5, life=0.8, every=0.4)
        if ov:
            o = rgba(f'<svg xmlns="http://www.w3.org/2000/svg" width="{OW}" height="{OH}">{U.DEFS}{ov}</svg>')
            oa = o[..., 3:4] / 255.0
            im = im * (1 - oa) + o[..., :3] * oa
    # 2-frame dip on hard scene changes (day->night, court) and fade out
    if t > DUR - 0.5:
        im = im * max(0.0, (DUR - t) / 0.5)
    return np.clip(im, 0, 255).astype(np.uint8)


def save(i):
    p = os.path.join(OUT, 'frames', f'{i:05d}.png')
    if not os.path.exists(p):
        Image.fromarray(frame(i)).save(p, compress_level=1)
    return i


if __name__ == '__main__':
    os.makedirs(os.path.join(OUT, 'frames'), exist_ok=True)
    args = sys.argv[3:]
    if args and args[0] == '--still':
        for ts in args[1].split(','):
            Image.fromarray(frame(int(round(float(ts) * FPS)))).save(os.path.join(OUT, f'still_{float(ts):05.2f}.jpg'), quality=90)
        sys.exit()
    n = int(DUR * FPS)
    a, b = 0, n
    if args and args[0] == '--frames':
        a, b = map(int, args[1].split(':'))
    # order frames by shot so each worker reuses its cached plate
    with Pool(4) as pool:
        for k, _ in enumerate(pool.imap(save, range(a, b), chunksize=12)):
            if k % 120 == 0:
                print('frame', a + k, flush=True)
    print('done')
