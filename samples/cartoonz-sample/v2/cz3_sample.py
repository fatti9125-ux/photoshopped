"""3-minute episode on the user's own VO (0-3:04 of 'Family group chat'); 0-64.6 s = the approved sample, rest in cz3_ep2.
usage: python3 cz3_sample.py <vo48.wav> <outdir> [--frames a:b] [--only shotidx] [--still t1,t2,...]
Cast: BUNTY (narrator), MAMAJI (the forwarder), PAPA, MUMMY, BUA (the voice-note philosopher)."""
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
from cz3 import f, Ry, V
import cz3_grip as GR
import cz3_sets2 as Z2
import cz3_ep2

VO = sys.argv[1]
OUT = sys.argv[2]
OW, OH = 1920, 1080
DUR = 184.3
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
# hands on the cell bars: wrists placed exactly on the bars either side of his face (bars at x = 677 / 1003 when he stands at 840)
BAR_X = [350 + k * 163.33 for k in range(7)]
POSES['grip_bars'] = dict(armL=dict(wt=((1003 - 840) / 380, -1.10, 0.30), pole=(0.8, 0.6, -0.2), palm=(0.0, 0.0, 1.0), hand='fist', fdir=(0.0, -1.0, 0.0)),
                          armR=dict(wt=((677 - 840) / 380, -1.06, 0.30), pole=(0.8, 0.6, -0.2), palm=(0.0, 0.0, 1.0), hand='fist', fdir=(0.0, -1.0, 0.0)),
                          lean=4, head=(0, 6, 0))


def bar_grip_fg(t, infos):
    """V3 contact: the curled fingers wrap the FRONT of the bar (drawn over it); palm and thumb stay behind the bar."""
    out = ''
    for info in infos:
        ctx = info['ctx']
        for side in (1, -1):
            px, py = ctx.sp(info['wrist'][side] + V(0, -0.13, 0.0))
            bx = min(BAR_X, key=lambda x: abs(x - px))
            if abs(bx - px) > 45:
                continue
            for k in range(4):
                y = py - 38 + k * 19
                out += f'<rect x="{f(bx - 37)}" y="{f(y)}" width="74" height="22" rx="11" fill="#d8956a" stroke="#120e16" stroke-width="5"/>'
            out += f'<path d="M{f(bx - 30)},{f(py + 42)} Q{f(bx)},{f(py + 50)} {f(bx + 30)},{f(py + 42)}" fill="none" stroke="#120e16" stroke-width="4"/>'
    return out


def mirror(p):
    q = dict(p)
    for a, b in (('armL', 'armR'), ('legL', 'legR')):
        q[a], q[b] = p.get(b, {}), p.get(a, {})
    return q


def cycle(t0, t1, pose, over, period):
    """alternate a pose and its mirror every half period (run / walk contacts)."""
    keys, t, k = [], t0, 0
    P = POSES[pose]
    while t < t1:
        keys.append((t, P if k % 2 == 0 else mirror(P), over, max(2, int(period * 12)), 'io'))
        t += period / 2; k += 1
    return keys


def siren_lamp(t, x, y):
    on = int(t * 8) % 2 == 0
    s = f'<rect x="{x - 60}" y="{y + 40}" width="120" height="36" rx="8" fill="#3a3a44" stroke="#120e16" stroke-width="6"/>'
    s += f'<path d="M{x - 50},{y + 42} Q{x - 50},{y - 50} {x},{y - 50} Q{x + 50},{y - 50} {x + 50},{y + 42} Z" fill="{"#ff3b3b" if on else "#8a1c1c"}" stroke="#120e16" stroke-width="6"/>'
    if on:
        for a in (-1, 1):
            s += f'<path d="M{x},{y} L{x + a * 700},{y - 260} L{x + a * 700},{y + 260} Z" fill="#ff5a5a" opacity="0.18"/>'
    return s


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


# ------------------------------------------------------------------ V3 prop contact: the phone is one object, owned by the table or by a hand
TBL_X1 = (Z.TABLE['x1'] - EDGE_X) / BSC
TBL_TOP = (Z.TABLE['top'] - SIT_ROOT) / BSC
PH_H = GR.PHONE['h'] * CAST['bunty'].hand
LIT, DARK = ('glow', '#bfe9ff'), ('glow', '#20242e')
TABLE_G = dict(at=(TBL_X1 + 0.03 - PH_H / 2, TBL_TOP - 0.013, 0.22), s=(0.0, -1.0, 0.36), up=(0.0, 0.0, -1.0), aim=0.0, a=12.0, yk=0.0,
               kv=-0.11, curl='phone', open='relax', edge='bottom', side_dir=(1.0, 0.0, 0.0), screen=LIT)
TABLE_LOOK = TABLE_G['at']


def tg(**k):
    d = dict(TABLE_G); d.update(k); return d


def held(yaw, at, s=(0.0, 0.0, -1.0), up=(1.0, 0.0, 0.0), **k):
    """a hand-held phone posed in body space, stored in root space so keys blend straight from the table pose."""
    R = Ry(yaw)
    d = dict(at=tuple(R @ V(*at)), s=tuple(R @ V(*s)), up=tuple(R @ V(*up)), aim=0.35, a=12.0, yk=0.0, kv=-0.02, curl='wrap', open='relax',
             edge='bottom', side_dir=(0.0, 1.0, 0.0), screen=LIT)
    d.update(k); return d


def mheld(**k):     # Mamaji: side-edge grip in body space
    d = dict(frame='body', s=(0.0, 0.0, -1.0), up=(0.0, -1.0, 0.0), aim=0.35, a=25.0, yk=-0.22, kv=0.0, curl='wrap', open='relax', edge='side', screen=LIT)
    d.update(k); return d


def rest_off(cid, pose, nm, grip):
    """offset that parks the hand at its resting spot while the grip controller already tracks the prop (hold = 0)."""
    side = 1 if nm == 'armL' else -1
    _, i0 = build(cid, 0, 0, 1.0, pose, {})
    _, i1 = build(cid, 0, 0, 1.0, dict(pose, **{nm: dict(grip=dict(grip, hold=1.0))}), {})
    return tuple(float(x) for x in (i0['wrist'][side] - i1['wrist'][side]))


READ_P = (-0.22, -0.86, 0.46)
B_READ_YAW = -30
B_READ = held(B_READ_YAW, READ_P)
B_READ_LOOK = tuple(Ry(B_READ_YAW) @ V(*READ_P))
SIT_REST = dict(POSES['sit_groggy'], yaw=-25)
B_OFF = rest_off('bunty', SIT_REST, 'armR', tg())
M_P = (-0.32, -1.16, 0.62)
M_READ = mheld(at=M_P)
M_TEXT = mheld(at=(-0.08, -1.12, 0.62))
M_SHOW = mheld(at=(-0.46, -1.30, 0.66), s=(0.05, 0.10, 1.0), up=(1.0, 0.0, 0.0), aim=0.0, a=12.0, yk=0.0, kv=-0.02, edge='bottom', side_dir=(0.0, 1.0, 0.0),
               screen=('forward', '#efe7da'))
M_REF = dict(ref=True, a=25.0, yk=-0.22, kv=0.0, curl='wrap', open='relax')
M_LOFF = rest_off('mamaji', dict(POSES['sit'], yaw=18, armR=dict(grip=M_TEXT, pole=(0.5, 1.0, -0.2))), 'armL', M_REF)


def mlook(yaw, at):
    return tuple(Ry(yaw) @ V(*at))


def mpose(armR, armL=None, **k):
    d = dict(POSES['sit'], armR=dict(grip=armR, pole=(0.5, 1.0, -0.2)), **k)
    if armL is not None:
        d['armL'] = dict(grip=armL, pole=(0.5, 1.0, -0.2))
    return d


def table_phone(t):
    """the same phone object while it lies on the bedside table (identical size / transform as the grip)."""
    from cz3 import Ctx
    ctx = Ctx(EDGE_X, SIT_ROOT, BSC)
    g = TABLE_G
    P = V(*g['at'])
    u, v, sn = GR.phone_frame(P, V(*g['s']), V(*g['up']), V(*g['side_dir']))
    ua, wa = GR.phone_axes(u, v, g)
    buzz = 27.5 <= t < GRAB_T
    jx = math.sin(t * 95) * 4 if buzz else 0
    jy = math.cos(t * 77) * 1.5 if buzz else 0
    return f'<g transform="translate({f(jx)},{f(jy)})">' + GR.phone_svg(ctx, CAST['bunty'], P, ua, wa, sn, LIT if buzz else DARK) + '</g>'


# ------------------------------------------------------------------ shots
def A(cid, x, y, sc, keys, faces, talk=False, rot=None, seed=1, **kw):
    d = dict(cid=cid, x=x, y=y, sc=sc, track=Track(cid, keys), face=FaceTrack(faces, seed), talk=talk, rot=rot)
    d.update(kw)
    return d


def shots():
    S = []
    # --- host corner (Bunty's room, day). Narrator talks to camera, real pose changes on the beats.
    host = lambda keys, faces: A('bunty', 1650, ROOM_GY, BSC, keys, faces, talk=True, seed=3)
    # "Family group chat..."  host intro
    S.append(dict(t0=0.0, t1=2.3, set='room_day', cam=(700, 905, 1950),
                  actors=[host([(0.0, 'neutral', {'yaw': 22}), (0.25, 'talk_palm', {'yaw': 22}, 8)], [(0.0, 'happy')])]))
    # "...ek aisi jail hai" -> visual: Bunty locked inside a phone-shaped cell
    S.append(dict(t0=2.3, t1=4.45, set='jail', cam=(90, 190, 2300), fg=lambda t: Z.cell_front_svg(False), fg_i=bar_grip_fg,
                  actors=[A('bunty', 840, 1720, BSC, [(2.3, 'grip_bars', {'yaw': 0}), (3.3, 'grip_bars', {'yaw': 0, 'head': (0, 14, -6)}, 14, 'io')],
                            [(2.3, 'sobbing', {'eyes': 'sad', 'look': 'cam'}), (3.3, 'sobbing')], seed=11)],
                  over=lambda t: U.chip(t, 2.6, 1560, 200, 'Parivaar Jail', '#ffffff', '#2f7f7c', 44)))
    # "jahan se bhaagna mumkin hai" -> he slips out of the bent bar and runs for the EXIT
    run_keys = [(4.45, 'crouch', {'yaw': 80})] + cycle(4.85, 7.35, 'run', {'yaw': 82}, 0.26) + \
               [(7.35, 'hands_hips', {'yaw': 30}, 5), (7.55, 'smug', {'yaw': -30, 'head': (-20, 0, 0)}, 6)]
    S.append(dict(t0=4.45, t1=7.95, set='jail', cam=(0, 0, 3840), fg=lambda t: Z.cell_front_svg(True),
                  actors=[A('bunty', 1300, 1830, BSC, run_keys,
                            [(4.45, 'smug', {'look': (1.0, 0.0)}), (4.85, 'happy', {'look': (1.0, 0.0)}), (7.55, 'smug', {'look': 'cam'})], seed=12,
                            xfn=lambda t: 0 if t < 4.85 else min(1820.0, (t - 4.85) / 2.5 * 1820.0))]))
    # "lekin..." host beat
    S.append(dict(t0=7.95, t1=9.25, set='room_day', cam=(960, 850, 1500),
                  actors=[host([(7.95, 'pinch', {'yaw': -14})], [(7.95, 'skeptical')])]))
    # "bhaagne ki khabar poori family ko ek second mein" -> siren at the EXIT, notifications pop around him
    S.append(dict(t0=9.25, t1=11.2, set='jail', cam=(2150, 700, 2000),
                  actors=[A('bunty', 3120, 1830, BSC, [(9.25, 'smug', {'yaw': -30}), (9.45, 'fear', {'yaw': -15}, 4)],
                            [(9.25, 'smug', {'look': 'cam'}), (9.45, 'terrified', {'mouth': 'scream'})], seed=13)],
                  over_world=lambda t: siren_lamp(t, 3220, 560),
                  over=lambda t: U.siren_tint(t, 9.45) + U.chip(t, 9.6, 420, 260, 'Bunty left the group') + U.chip(t, 9.95, 1450, 420, 'Bunty left the group') +
                  U.chip(t, 10.3, 560, 640, 'Bunty left the group') + U.chip(t, 10.6, 1380, 860, 'Bunty left the group')))
    mmx0, msc0 = 1975, 330
    mroot0 = Z.SOFA['seat'] + CAST['mamaji'].hip_h * 0.58 * msc0
    S.append(dict(t0=11.2, t1=13.3, set='living', cam=(1110, 540, 1750),
                  actors=[A('mamaji', mmx0, mroot0, msc0, [(11.2, mpose(M_READ), {'yaw': 18}), (11.6, mpose(M_READ), {'yaw': 18, 'lean': -14, 'head': (0, -10, 0)}, 4),
                                                           (12.3, mpose(M_READ), {'yaw': 18, 'lean': 8, 'head': (0, 26, 0)}, 7)],
                            [(11.2, 'calm', {'look': mlook(18, M_P)}), (11.6, 'surprise', {'look': mlook(18, M_P)}), (12.3, 'furious', {'look': mlook(18, M_P)})], seed=14, glow=0.0)],
                  over=lambda t: U.chip(t, 11.45, 1240, 360, 'Bunty left the group')))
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
                  over_world=lambda t: (U.zzz(t, 2600, 1150, 1.3) if t < 28.2 else '') + phone_on_table(t),
                  over=lambda t: (U.siren_tint(t, 29.0, 5.0, 0.16) + U.chip(t, 29.2, 1500, 160, 'EMERGENCY?!', '#ffffff', '#d62c2c', 44)) if t >= 29.0 else ''))
    # --- sits up on the bed edge, shaky reach, grab (hand contact), phone to face
    rest = dict(grip=tg(hold=0.0, off=B_OFF), pole=(0.4, 0.6, -0.6))
    sit_keys = [(31.6, dict(POSES['sit_groggy'], armR=rest), {'yaw': -25}),
                (32.45, dict(POSES['sit'], armR=rest), {'yaw': -40, 'head': (-25, 12, 0)}, 8),
                # reach: eyes already on the phone, shoulder leans, open hand travels to the reachable (bottom) edge
                (33.2, dict(POSES['sit'], armR=dict(grip=tg(hold=0.0, off=(0.15, 0.0, 0.06)), pole=(0.4, 0.6, -0.6)), lean=16),
                 {'yaw': -60, 'head': (-12, 12, 0)}, 14, 'io'),
                (33.85, dict(POSES['sit'], armR=dict(grip=tg(hold=0.0, off=(0.03, -0.02, 0.01)), pole=(0.4, 0.6, -0.6)), lean=18),
                 {'yaw': -62, 'head': (-12, 14, 0)}, 6, 'io'),
                # finger contact + grip closure on the table BEFORE any lift
                (34.0, dict(POSES['sit'], armR=dict(grip=tg(hold=1.0), pole=(0.4, 0.6, -0.6)), lean=18), {'yaw': -62, 'head': (-12, 14, 0)}, 3, 'io'),
                (GRAB_T, dict(POSES['sit'], armR=dict(grip=tg(hold=1.0), pole=(0.4, 0.6, -0.6)), lean=18), {'yaw': -62, 'head': (-12, 14, 0)}, 1),
                # lift + rotate: the hand carries the phone along an arc into the one-hand reading hold (screen to his eyes)
                (34.4, dict(POSES['sit'], armR=dict(grip=B_READ, pole=(0.5, 1.0, -0.2))), {'yaw': B_READ_YAW, 'head': (0, 22, 0)}, 14, 'io')]
    S.append(dict(t0=31.6, t1=37.0, set='room_night', night=True, cam=(1880, 760, 1600), fg=lambda t: '',
                  actors=[A('bunty', EDGE_X, SIT_ROOT, BSC, sit_keys,
                            [(31.6, 'sleepy'), (32.45, 'surprise', {'look': TABLE_LOOK}), (33.2, 'terrified', {'mouth': 'clench', 'look': TABLE_LOOK}),
                             (34.6, 'terrified', {'mouth': 'clench', 'look': B_READ_LOOK}), (35.4, 'confused', {'eyes': 'squint', 'look': B_READ_LOOK})],
                            seed=4, shake=(GRAB_T, 36.6, 0.012), glow=34.9)],
                  over_world=lambda t: phone_on_table(t, actor_has_it=True)))
    S.append(dict(t0=37.0, t1=40.35, ui=lambda t: U.chat_flower(t, 37.0, None)))
    S.append(dict(t0=40.35, t1=42.35, set='room_night', night=True, cam=(1990, 770, 1000),
                  actors=[A('bunty', EDGE_X, SIT_ROOT, BSC, [(40.35, dict(POSES['sit'], armR=dict(grip=B_READ, pole=(0.5, 1.0, -0.2))), {'yaw': B_READ_YAW, 'head': (0, 22, 0)}),
                                                             (41.2, dict(POSES['sit'], armR=dict(grip=B_READ, pole=(0.5, 1.0, -0.2))), {'yaw': B_READ_YAW, 'head': (0, 24, -7)}, 10, 'io')],
                            [(40.35, 'confused', {'eyes': 'squint', 'look': B_READ_LOOK}), (41.2, 'skeptical', {'look': B_READ_LOOK})], seed=6, glow=0.0)]))
    S.append(dict(t0=42.35, t1=47.1, ui=lambda t: U.chat_flower(t, 37.0, 43.62)))
    S.append(dict(t0=47.1, t1=49.55, set='room_night', night=True, cam=(180, 240, 1450),
                  over_world=lambda t: U.sun_window(t, 47.2), over=lambda t: U.news_banner(t, 47.6)))
    # --- deadpan to camera: he says the punchline himself (lip-sync on)
    S.append(dict(t0=49.55, t1=53.35, set='room_night', night=True, cam=(1980, 760, 1250),
                  actors=[A('bunty', EDGE_X, SIT_ROOT, BSC,
                            [(49.55, dict(POSES['sit'], armR=dict(grip=held(-12, READ_P), pole=(0.5, 1.0, -0.2))), {'yaw': -12, 'head': (0, 20, 0)}),
                             (50.35, dict(POSES['sit'], armR=dict(grip=held(-8, (-0.34, -0.92, 0.50), s=(0.05, 0.10, 1.0), up=(1.0, 0.0, 0.0), aim=0.0,
                                                                            screen=('flower', '#ff8fc4')), pole=(0.5, 1.0, -0.2))), {'yaw': -8, 'head': (6, -4, 3)}, 10, 'io'),
                             (52.3, dict(POSES['sit'], armR=dict(grip=held(-8, (-0.34, -0.92, 0.50), s=(0.05, 0.10, 1.0), up=(1.0, 0.0, 0.0), aim=0.0,
                                                                           screen=('flower', '#ff8fc4')), pole=(0.5, 1.0, -0.2))), {'yaw': -8, 'head': (6, 6, -6)}, 9, 'io')],
                            [(49.55, 'annoyed', {'look': tuple(Ry(-12) @ V(*READ_P))}), (50.2, 'smug', {'look': 'cam'}), (50.9, 'suspicious', {'look': 'cam'}),
                             (51.75, 'frustrated'), (52.5, 'deadpan', {'look': 'cam'})],
                            talk=True, seed=7, glow=None)]))
    # --- the forwarder
    mmx, msc2 = 1975, 330
    mroot = Z.SOFA['seat'] + CAST['mamaji'].hip_h * 0.58 * msc2
    S.append(dict(t0=53.35, t1=57.6, set='living', cam=(1110, 540, 1750),
                  actors=[A('mamaji', mmx, mroot, msc2, [(53.35, mpose(M_READ, dict(M_REF, hold=0.0, off=M_LOFF)), {'yaw': 18}),
                                                         (54.6, mpose(M_TEXT, dict(M_REF, hold=0.0, off=M_LOFF)), {'yaw': 14, 'head': (0, 22, 0)}, 8, 'io'),
                                                         (55.0, mpose(M_TEXT, dict(M_REF, hold=1.0)), {'yaw': 14, 'head': (0, 24, 0)}, 7, 'io')],
                            [(53.35, 'smug', {'look': mlook(18, M_P)}), (54.6, 'happy', {'look': mlook(14, M_TEXT['at'])})], seed=9, glow=0.0)],
                  over=lambda t: U.title_stamp(t, 54.25, 'THE FORWARDER')))
    S.append(dict(t0=57.6, t1=60.5, set='living', cam=(1150, 560, 1650),
                  actors=[A('mamaji', mmx, mroot, msc2,
                            [(57.6, mpose(M_READ), {'yaw': 18, 'head': (0, 10, 0)}), (58.0, mpose(M_READ), {'yaw': 18, 'head': (0, 24, 0)}, 6)],
                            [(57.6, 'surprise', {'look': mlook(18, M_P)}), (58.6, 'happy', {'look': mlook(18, M_P)})], seed=10, glow=0.0, pings=57.85, src=(330, 330))],
                  over=lambda t: U.globe(t, 330, 330, 190, 57.65)))
    S.append(dict(t0=60.5, t1=62.6, ui=lambda t: U.chat_forward(t, 60.5)))
    S.append(dict(t0=62.6, t1=64.6, set='living', cam=(1150, 560, 1650),
                  actors=[A('mamaji', mmx, mroot, msc2,
                            [(62.6, mpose(M_SHOW), {'yaw': 10, 'lean': 2}), (62.9, mpose(M_SHOW), {'yaw': 10, 'lean': 4, 'head': (6, -4, 4)}, 8)],
                            [(62.6, 'smug', {'look': 'cam'}), (62.9, 'smug', {'look': 'cam', 'brows': (0.6, 0.0, 1.2)})], seed=10, glow=None, burst=62.7)]))
    S += cz3_ep2.shots2(globals())
    return S


def phone_on_table(t, actor_has_it=False):
    if t >= GRAB_T:
        return ''
    x, y = PHONE_TABLE
    buzz = 27.5 <= t < min(GRAB_T, 33.85)
    out = '' if actor_has_it else table_phone(t)
    if buzz:
        out += f'<ellipse cx="{x}" cy="{y - 30}" rx="140" ry="90" fill="#bfe9ff" opacity="{f(0.12 + 0.06 * math.sin(t * 20))}"/>'
        out += U.buzz_lines(x, y - 10, t, 1.3)
    return out


SHOTS = shots()


def shot_at(t):
    for k, s in enumerate(SHOTS):
        if s['t0'] <= t < s['t1']:
            return k, s
    return len(SHOTS) - 1, SHOTS[-1]


PLATES = {}


def plate(k, s):
    if k not in PLATES:
        svg = {'room_day': Z.room_svg, 'room_night': lambda: Z.room_svg(True), 'court': Z.court_svg, 'living': Z.living_svg, 'jail': Z.jail_svg,
               'kitchen': Z2.kitchen_svg, 'bua': Z2.bua_svg}[s['set']]()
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
        for nm in ('armL', 'armR'):
            d = dict(pose[nm])
            g = d.get('grip')
            if g and not g.get('ref') and g.get('hold', 1.0) >= 0.999:
                g = dict(g); at = g['at']
                g['at'] = (at[0] + amp * math.sin(t * 71), at[1] + amp * math.sin(t * 53 + 1), at[2])
                d['grip'] = g
                pose[nm] = d
    if a.get('phones') is not None:
        F['phones'] = a['phones'](t)
    ch = a.get('chatter')
    if ch and ch[0] <= t < ch[1]:          # talking on her own (not the narrator's words): steady chatter visemes
        seq = ['a', 'e', 'small', 'o', 'a', 'mbp', 'e', 'a', 'u', 'small']
        F['mouth'] = seq[int(t * 9) % len(seq)] if F.get('mouth') not in ('laugh',) or int(t * 4) % 2 else 'laugh'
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
    if a.get('xfn'):
        a = dict(a, x=a['x'] + a['xfn'](t))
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
        body = s['bg_world'](t) if 'bg_world' in s else ''
        glows = []
        infos = []
        for a in s.get('actors', []):
            sv, info = actor_svg(a, t, k)
            infos.append(info)
            body += sv
            if a.get('glow') is not None and t >= a['glow'] and a['rot'] is None and info.get('phone') is not None:
                ps = info['phone_s']
                if ps is not None and ps[2] < 0.2:        # screen faces the actor: light his face side, not the camera
                    glows.append(info['phone'])
            if (a.get('pings') is not None or a.get('burst') is not None) and info.get('phone') is not None:
                s['_phone'] = info['phone']
        if 'fg' in s:
            body += s['fg'](t)
        if 'fg_i' in s:
            body += s['fg_i'](t, infos)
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
                r = 95 * sx
                g = np.exp(-((X - px) ** 2 + (Y - py + 40 * sx) ** 2) / (2 * r * r))[..., None]
                im = im + g * np.array([70, 95, 120], np.float32) * (0.40 if s.get('night') else 0.18)
        ov = ''
        if 'over' in s:
            ov += s['over'](t)
        for a in s.get('actors', []):
            if '_phone' in s and (a.get('pings') is not None or a.get('burst') is not None):
                x0, y0, cw = s['cam']; sx = OW / cw
                px, py = (s['_phone'][0] - x0) * sx, (s['_phone'][1] - y0) * sx
                if a.get('pings') is not None:
                    ov += U.ping_from(t, a['pings'], *a['src'], px, py, ['BREAKING!!', 'SACH YA JHOOTH?', 'Sabko bhejo', 'Chand pe chai!', 'Aliens aa gaye'], 0.5)
                if a.get('burst') is not None and t >= a['burst']:
                    ov += U.fwd_burst(t, a['burst'], px + 70 * sx, py - 40 * sx, n=5, life=0.8, every=0.4)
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
