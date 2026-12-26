"""Shots 64.6 - 184.3 s of the 3-min episode ('Family group chat', VO 1:04 - 3:04).
Every VO clause has a visible action: forwarder's day, the 'forwarded many times' horror, the internet-band panic
(Mummy, Papa), group etiquette court, the thinking-emoji crime, the izzat meter, the 'tehzeeb' class, and the
voice-note philosopher (Bua) with Bunty's 7:43 ordeal.  Called from cz3_sample.shots() with its globals."""
import math
from cz3 import Ry, V
import cz3_sets as Z
import cz3_sets2 as Z2
import cz3_ui as U
import cz3_ui2 as U2
from cz3_char import CAST, build
from cz3_poses import POSES


def shots2(G):
    A, mpose, mheld, held, mlook = G['A'], G['mpose'], G['mheld'], G['held'], G['mlook']
    M_READ, M_TEXT, M_P, M_REF, M_LOFF, B_READ, B_READ_YAW, B_READ_LOOK = (G[k] for k in ('M_READ', 'M_TEXT', 'M_P', 'M_REF', 'M_LOFF', 'B_READ', 'B_READ_YAW', 'B_READ_LOOK'))
    EDGE_X, SIT_ROOT, BSC, ROOM_GY, READ_P, look_from = G['EDGE_X'], G['SIT_ROOT'], G['BSC'], G['ROOM_GY'], G['READ_P'], G['look_from']
    S = []
    mmx, msc = 1975, 330
    mroot = Z.SOFA['seat'] + CAST['mamaji'].hip_h * 0.58 * msc

    def bsit(grip=None, **k):           # Bunty seated on the bed edge, phone in the near (right) hand
        d = dict(POSES['sit'], **k)
        if grip is not None:
            d['armR'] = dict(grip=grip, pole=(0.5, 1.0, -0.2))
        return d

    def gread(cid, yaw, sit=True, dx=-0.24, dz=0.46, dy=0.0, **k):
        """one-hand side grip reading pose for any cast member (body frame, screen to the eyes)."""
        c = CAST[cid]
        y = -(c.hip_h + c.sh_y) * (0.66 if sit else 1.0) + 0.42 + dy
        if sit:
            y = -(c.hip_h * 0.42 + c.sh_y) + 0.30 + dy
        return mheld(at=(dx, y, dz), **k)

    two_text = lambda: mpose(M_TEXT, dict(M_REF, hold=1.0))
    mam_text_keys = lambda t0: [(t0, two_text(), {'yaw': 14, 'head': (0, 22, 0)}), (t0 + 1.2, two_text(), {'yaw': 14, 'head': (4, 26, 3)}, 10, 'io')]

    # ---------------------------------------------------------------- 64.5 'subah phool'
    S.append(dict(t0=64.6, t1=65.66, ui=lambda t: U2.chat(t, [(64.62, 'flower', dict(name='Mamaji'))], 'Sharma Parivaar', '6:00 AM')))
    # 65.7 'dopahar ko ek health tip ki ye khane se 100 saal jiyoge' - Mamaji types it out, smug; the forward pops beside him
    S.append(dict(t0=65.66, t1=69.72, set='living', cam=(1110, 540, 1750),
                  actors=[A('mamaji', mmx, mroot, msc, mam_text_keys(65.66),
                            [(65.66, 'proud', {'look': mlook(14, M_TEXT['at'])}), (67.2, 'smug', {'look': mlook(14, M_TEXT['at'])}),
                             (68.4, 'happy', {'look': 'cam'})], seed=21)],
                  over=lambda t: U.chip(t, 65.75, 300, 130, 'DOPAHAR 1:00 PM', '#8a4b14', '#fbe3c5', 40) + U2.health_card(t, 66.3, 1520, 470)))
    # 69.7 'raat ko ek aisi warning' - Bunty in bed light reads, ...
    S.append(dict(t0=69.72, t1=71.92, set='room_night', night=True, cam=(1990, 770, 1000),
                  actors=[A('bunty', EDGE_X, SIT_ROOT, BSC, [(69.72, bsit(B_READ), {'yaw': B_READ_YAW, 'head': (0, 22, 0)})],
                            [(69.72, 'sleepy', {'look': B_READ_LOOK}), (70.9, 'suspicious', {'look': B_READ_LOOK})], seed=22, glow=69.72)]))
    S.append(dict(t0=71.92, t1=74.21, ui=lambda t: U2.chat(t, [(64.0, 'flower', dict(name='Mamaji')),
                                                               (72.0, 'warn', dict(name='Mamaji', lines=['Ye message 10 logon', 'ko bhejo, warna', 'phone BAND ho jayega!!'], label='Forwarded many times'))],
                                                           'Sharma Parivaar', '11:48 PM', shake=((math.sin(t * 70) * 7, 0) if 72.0 < t < 72.5 else (0, 0)))))
    S.append(dict(t0=74.21, t1=76.14, set='room_night', night=True, cam=(1990, 770, 1000),
                  actors=[A('bunty', EDGE_X, SIT_ROOT, BSC, [(74.21, bsit(B_READ), {'yaw': B_READ_YAW, 'head': (0, 22, 0)}),
                                                             (74.3, bsit(B_READ, lean=-8), {'yaw': B_READ_YAW, 'head': (0, 8, 0)}, 3)],
                            [(74.21, 'realize', {'look': B_READ_LOOK}), (74.35, 'panic', {'look': B_READ_LOOK})], seed=23, glow=74.21,
                            shake=(74.3, 76.2, 0.016))]))
    # 76.1 'aur sabse khatarnak baat...' - macro push onto the tiny label; 81.7 'Forwarded many times' slams in
    S.append(dict(t0=76.14, t1=84.0, ui=lambda t: U2.forwarded_zoom(t, 76.2, 81.73)))
    # 84.3 'itni jagah ghoom chuka hai ki khud nahi pata sach hai ya jhooth'
    S.append(dict(t0=84.0, t1=89.9, ui=lambda t: U2.journey(t, 84.1)))
    # 90.1 'ek din forwarder ne bheja ki kal se internet band'
    S.append(dict(t0=89.9, t1=92.3, set='living', cam=(1150, 560, 1650),
                  actors=[A('mamaji', mmx, mroot, msc, mam_text_keys(89.9),
                            [(89.9, 'determined', {'look': mlook(14, M_TEXT['at'])}), (91.2, 'smug', {'look': mlook(14, M_TEXT['at'])})], seed=24)]))
    S.append(dict(t0=92.3, t1=94.62, ui=lambda t: U2.chat(t, [(64.0, 'flower', dict(name='Mamaji')),
                                                              (92.35, 'warn', dict(name='Mamaji', lines=['KAL SE INTERNET', 'BAND HO RAHA HAI!!!', 'Sabko forward karo'], label='Forwarded many times'))],
                                                          'Sharma Parivaar', '9:15 PM', shake=((math.sin(t * 70) * 8, 0) if 92.35 < t < 92.9 else (0, 0)))))
    # 94.6 'poora group...' - the whole family jolts at once (Mummy, Papa, Bua), each phone in the actual hand
    def fam(cid, x, y, sc, yaw, free_up, seed, sit=False):
        c = CAST[cid]
        g = gread(cid, 0, sit=sit, dy=(0.0 if not sit else 0.0))
        calm = dict(POSES['sit' if sit else 'neutral'], armR=dict(grip=g, pole=(0.5, 1.0, -0.2)))
        jolt = dict(POSES['sit' if sit else 'neutral'], armR=dict(grip=g, pole=(0.5, 1.0, -0.2)),
                    armL=dict(w=(0.40, -0.05, 0.50), pole=(0.6, 1.0, -0.2), palm=(0.0, 0.0, 1.0), hand='open'), lean=-10)
        return A(cid, x, y, sc, [(94.62, calm, {'yaw': yaw, 'head': (0, 18, 0)}), (94.62 + free_up, jolt, {'yaw': yaw, 'head': (0, -4, 0)}, 3)],
                 [(94.62, 'calm', {'look': (0.0, 0.8)}), (94.62 + free_up, 'panic', {'look': 'cam'})], seed=seed)
    broot = Z.SOFA['seat'] + CAST['bua'].hip_h * 0.58 * 320
    S.append(dict(t0=94.62, t1=96.3, set='living', cam=(300, 250, 3300),
                  actors=[fam('bua', 1950, broot, 320, 10, 0.20, 31, sit=True), fam('mummy', 900, 1930, 330, 25, 0.32, 32), fam('papa', 3050, 1930, 330, -25, 0.44, 33)],
                  over=lambda t: U.siren_tint(t, 94.8, 5.0, 0.10)))
    # 96.3 'Mummy ne khana banana rok diya' - rear-3/4 at the stove: hand ON the knob, gas off, head whips round
    kx, ky = Z2.KNOB
    msc_ = 360; mx_, my_ = kx - 0.95 * msc_, 1880
    knob_w = ((kx - mx_) / msc_, (ky - my_) / msc_, -0.10)
    mum_g = gread('mummy', 0, sit=False, dx=0.28, dz=0.42)
    mum_base = dict(POSES['neutral'], armR=dict(grip=mum_g, pole=(0.5, 1.0, -0.2)),
                    armL=dict(wt=knob_w, pole=(0.3, 1.0, 0.2), palm=(0.0, 0.0, 1.0), hand='pinch', fdir=(0.3, -1.0, -0.2)))
    S.append(dict(t0=96.3, t1=98.45, set='kitchen', cam=(1250, 560, 2000),
                  bg_world=lambda t: Z2.pot_svg(t, t < 96.85),
                  actors=[A('mummy', mx_, my_, msc_, [(96.3, mum_base, {'yaw': 35, 'head': (20, 10, 0)}), (96.75, mum_base, {'yaw': 35, 'head': (30, 14, 0)}, 3),
                                                      (97.05, mum_base, {'yaw': 25, 'head': (-15, -4, 0)}, 5)],
                            [(96.3, 'calm', {'look': (1.0, 0.3)}), (97.05, 'panic', {'look': 'cam'})], seed=34)]))
    # 98.6 'Papa ne radio dhoondhna shuru kar diya' - crouched over the old trunk, both hands INSIDE it, junk flying out
    tr = Z2.TRUNK
    pxp, pyp, psc = 880, 1640, 330
    dig = lambda a: dict(POSES['crouch'], armL=dict(wt=(-0.25 + a, (tr['top'] + 120 - pyp) / psc, 0.35), pole=(0.3, 0.4, -1.0), palm=(0.0, 1.0, 0.0), hand='open'),
                         armR=dict(wt=(0.25 + a, (tr['top'] + 100 - pyp) / psc, 0.35), pole=(0.3, 0.4, -1.0), palm=(0.0, 1.0, 0.0), hand='open'))
    pk = [(98.45, dig(0.0), {'yaw': 0, 'head': (0, 18, 0)})]
    for k in range(7):
        pk.append((98.6 + k * 0.32, dig(0.12 if k % 2 else -0.12), {'yaw': 0, 'head': (10 if k % 2 else -10, 16, 0)}, 4, 'io'))
    S.append(dict(t0=98.45, t1=100.9, set='living', cam=(0, 620, 2100),
                  bg_world=lambda t: Z2.trunk_back_svg(),
                  actors=[A('papa', pxp, pyp, psc, pk, [(98.45, 'panic', {'look': (0.0, 0.9)}), (99.6, 'frustrated')], seed=35)],
                  fg=lambda t: Z2.trunk_front_svg() + Z2.junk_svg(t, 98.65)))
    # 100.9 'aur main...'  102.1 'bas ye soch raha tha ki internet band ho gaya to ye message aaya kaise?'
    think = dict(POSES['sit'], armR=dict(w=(-0.10, 0.05, 0.50), pole=(0.6, 1.0, -0.2), palm=(-0.2, 0.0, -1.0), hand='relax', fdir=(0.0, -1.0, 0.1)),
                 armL=dict(w=(-0.30, 0.55, 0.40), pole=(0.8, 0.6, -0.3), palm=(0.0, -1.0, 0.0), hand='flat'))
    bhead = (EDGE_X, SIT_ROOT - 1.75 * BSC)
    S.append(dict(t0=100.9, t1=107.8, set='room_day', cam=(1700, 640, 1900),
                  actors=[A('bunty', EDGE_X, SIT_ROOT, BSC, [(100.9, 'sit', {'yaw': -10}), (102.06, think, {'yaw': -15, 'head': (-6, -10, 6)}, 8, 'io'),
                                                             (105.7, think, {'yaw': -15, 'head': (-12, -6, 12)}, 10, 'io')],
                            [(100.9, 'deadpan', {'look': 'cam'}), (102.06, 'confused', {'look': (-0.5, -0.6)}), (105.7, 'suspicious', {'look': (-0.6, -0.5)})], seed=36)],
                  over=lambda t: U2.thought(t, 102.9, 1450, 270, 1020, 330, U2.wifi_off(t))))
    # 108.0 'lekin group mein ye sawal poochna mana hai' - family court: he raises a hand to ask; gavel-fist, sign drops
    mx, my, msc3 = 2450, 1390, 400
    bx, by = 820, 1700
    m_head = (mx - 0.25 * msc3, my - 2.95 * msc3); b_head = (bx + 0.1 * BSC, by - 2.0 * BSC)
    S.append(dict(t0=107.8, t1=111.1, set='court', cam=(330, 60, 3300), fg=lambda t: Z.judge_bench_svg() + Z.dock_svg() + sign_drop(t, 109.0),
                  actors=[A('mamaji', mx, my, msc3,
                            [(107.8, 'neutral', {'yaw': -55}), (108.55, dict(POSES['neutral'], armR=dict(w=(0.50, -0.62, 0.05), pole=(0.3, 1.0, -0.3), palm=(0.0, 0.0, 1.0), hand='fist'), lean=-4), {'yaw': -55}, 6),
                             (108.95, dict(POSES['neutral'], armR=dict(wt=((mx - 150 - mx) / msc3, (Z.JUDGE['top'] - 18 - my) / msc3, 0.55), pole=(0.6, 1.0, -0.2),
                                                                        palm=(-0.2, 1.0, 0.2), hand='fist'), lean=14), {'yaw': -55}, 4)],
                            [(107.8, 'suspicious', {'look': look_from('mamaji', mx, my, msc3, *b_head)}), (108.55, 'yell', {'look': look_from('mamaji', mx, my, msc3, *b_head)}),
                             (109.6, 'furious', {'look': look_from('mamaji', mx, my, msc3, *b_head)})], seed=37),
                          A('bunty', bx, by, BSC,
                            [(107.8, 'neutral', {'yaw': 20}), (108.0, dict(POSES['neutral'], armR=dict(w=(0.62, -0.68, -0.05), pole=(0.3, 1.0, -0.3), palm=(0.0, 0.0, 1.0), hand='open', fdir=(-0.3, -1.0, 0.0))), {'yaw': 5, 'head': (12, -10, 0)}, 6), (109.05, 'fear', {'yaw': 40}, 3), (109.9, 'clasp', {'yaw': 45}, 8)],
                            [(107.8, 'happy', {'look': look_from('bunty', bx, by, BSC, *m_head)}), (109.05, 'panic', {'look': look_from('bunty', bx, by, BSC, *m_head)}),
                             (109.9, 'sheepish', {'look': look_from('bunty', bx, by, BSC, *m_head)})], seed=38)]))
    # 111.2 'group mein sirf do cheezein allowed: forward karna, ya phool ke jawab mein phool'
    chain = [(111.2, 'flower', dict(name='Mamaji')), (111.9, 'flower', dict(name='Mummy', col='#8e44ad')), (112.6, 'flower', dict(name='Bua', col='#2471a3')),
             (113.6, 'text', dict(name='Papa', col='#1e8449', lines=['Chand pe chai ki', 'dukaan khul gayi!!'], label='Forwarded')),
             (114.7, 'flower', dict(name='Mamaji'))]
    S.append(dict(t0=111.1, t1=117.0, ui=lambda t: U2.chat(t, chain, 'Sharma Parivaar', '48 members') + allowed_chips(t)))
    # 117.3 'maine ek baar jawab mein sirf thinking emoji bheja tha' - OTS: his thumb really on the screen
    tap0 = dict(B_READ, curl='phone', a=35.0, kv=-0.11, screen=('chat', '#efe7da'))
    S.append(dict(t0=117.0, t1=119.05, set='room_day', cam=(1880, 700, 1500),
                  actors=[A('bunty', EDGE_X, SIT_ROOT, BSC, [(117.0, bsit(dict(tap0, tap=None)), {'yaw': B_READ_YAW, 'head': (0, 22, 0)}),
                                                             (117.6, bsit(dict(tap0, tap=(0.25, 0.10))), {'yaw': B_READ_YAW, 'head': (0, 22, 0)}, 4, 'io'),
                                                             (118.3, bsit(dict(tap0, tap=None)), {'yaw': B_READ_YAW, 'head': (0, 18, 0)}, 4, 'io'),
                                                             (118.6, bsit(dict(tap0, tap=(0.30, 0.55))), {'yaw': B_READ_YAW, 'head': (0, 18, 0)}, 3, 'io')],
                            [(117.0, 'suspicious', {'look': B_READ_LOOK}), (117.9, 'smug', {'look': B_READ_LOOK}), (118.6, 'proud', {'look': 'cam'})], seed=39, glow=117.0)]))
    S.append(dict(t0=119.05, t1=121.09, ui=lambda t: U2.chat(t, chain + [(119.15, 'emoji', dict(mine=True, w=240)), (120.25, 'text', dict(name='Mamaji', lines=['???'], w=220)),
                                                                          (120.6, 'text', dict(name='Bua', col='#2471a3', lines=['Ye kya hai beta??'], w=380))],
                                                          'Sharma Parivaar', '48 members', shake=((math.sin(t * 60) * 6, 0) if 120.25 < t < 120.6 else (0, 0)))))
    # 121.1 'us din ke baad se meri izzat group mein aadhi reh gayi hai'
    host_x = 1650
    S.append(dict(t0=121.09, t1=125.0, set='room_day', cam=(850, 800, 1800),
                  actors=[A('bunty', host_x, ROOM_GY, BSC, [(121.09, 'neutral', {'yaw': 15}), (122.6, 'sad', {'yaw': 10}, 10, 'io')],
                            [(121.09, 'calm', {'look': (0.0, -1.0)}), (122.6, 'sad'), (123.8, 'sad', {'look': 'cam'})], seed=40)],
                  over=lambda t: U2.izzat_meter(t, 121.2, int((host_x - 850) * 1920 / 1800), 150, 122.4)))
    # 125.1 'Beta, phool ka jawab phool se dete hain' - Mamaji says it to him face to face (lip-sync on Mamaji)
    mx2, mroot2 = 1700, mroot
    bx2, by2 = 2950, 1880
    S.append(dict(t0=125.0, t1=128.7, set='living', cam=(1050, 520, 2500),
                  actors=[A('mamaji', mx2, mroot2, msc, [(125.0, 'sit', {'yaw': 40}), (125.3, dict(POSES['sit'], armL=POSES['point_up']['armL']), {'yaw': 40, 'head': (8, -6, 0)}, 6),
                                                       (126.6, dict(POSES['sit'], armL=POSES['point_up']['armL']), {'yaw': 40, 'head': (14, 0, -5)}, 6, 'io')],
                            [(125.0, 'annoyed', {'look': look_from('mamaji', mx2, mroot2, msc, bx2, by2 - 2.0 * BSC)}),
                             (126.0, 'skeptical', {'look': look_from('mamaji', mx2, mroot2, msc, bx2, by2 - 2.0 * BSC)})], talk=True, seed=41),
                          A('bunty', bx2, by2, BSC, [(125.0, 'clasp', {'yaw': -45})],
                            [(125.0, 'sheepish', {'look': look_from('bunty', bx2, by2, BSC, mx2, mroot2 - 1.9 * msc)}),
                             (126.8, 'embarrassed', {'look': look_from('bunty', bx2, by2, BSC, mx2, mroot2 - 1.9 * msc)})], seed=42)]))
    # 128.8 'us din mujhe samjhaya: ye group chat nahi, ye ek TEHZEEB hai' - blackboard class
    board = [(129.0, 'TEHZEEB 101', '#ffe14d', 70), (130.6, 'Phool  =  Phool', '#ffffff', 64), (132.3, 'Sawal  =  BAND', '#ff8c7a', 64)]
    mx3, my3 = 2250, 1900
    bx3, by3 = 1250, 1880
    S.append(dict(t0=128.7, t1=133.9, set='living', cam=(700, 400, 3100),
                  bg_world=lambda t: Z2.board_svg(t, board) + Z2.stool_svg(bx3, by3, 0.40 * BSC),
                  actors=[A('mamaji', mx3, my3, 340, [(128.7, 'neutral', {'yaw': 35}), (129.0, 'point_out', {'yaw': 40, 'head': (-30, 0, 0)}, 7),
                                                      (130.6, 'point_out', {'yaw': 40, 'head': (-20, -4, 0)}, 6), (132.3, 'point_up', {'yaw': -20}, 7)],
                            [(128.7, 'determined', {'look': (1.0, 0.0)}), (130.6, 'proud', {'look': (1.0, -0.2)}), (132.3, 'furious', {'look': (-1.0, 0.2)})], seed=43),
                          A('bunty', bx3, by3, BSC, [(128.7, 'sit', {'yaw': 30})],
                            [(128.7, 'confused', {'look': (1.0, -0.3)}), (131.0, 'bored', {'look': (1.0, -0.3)}), (132.4, 'panic', {'look': (1.0, -0.4)})], seed=44)]))
    # 133.9 'aur main is tehzeeb mein ANPADH hoon'
    S.append(dict(t0=133.9, t1=136.69, set='living', cam=(800, 1020, 1250),
                  bg_world=lambda t: Z2.board_svg(t, board) + Z2.stool_svg(bx3, by3, 0.40 * BSC),
                  actors=[A('bunty', bx3, by3, BSC, [(133.9, 'sit', {'yaw': 15, 'head': (0, 10, 0)}), (134.5, dict(POSES['sit'], lean=10), {'yaw': 10, 'head': (0, 24, 6)}, 8, 'io')],
                            [(133.9, 'sheepish', {'look': 'cam'}), (134.5, 'sad')], seed=45)],
                  over=lambda t: U.title_stamp(t, 134.6, 'ANPADH', 1300, 220, '#e74c3c')))
    # 136.7 'phir aata hai: VOICE NOTE PHILOSOPHER'
    bsc = 330
    broot2 = Z2.CHAIR['seat'] + CAST['bua'].hip_h * 0.58 * bsc
    bux = 1900
    bread = gread('bua', 0, sit=True)
    S.append(dict(t0=136.69, t1=139.21, set='bua', cam=(900, 450, 2200), fg=lambda t: '',
                  actors=[A('bua', bux, broot2, bsc, [(136.69, dict(POSES['sit'], armR=dict(grip=bread, pole=(0.5, 1.0, -0.2))), {'yaw': 15, 'head': (0, 18, 0)}),
                                                      (137.5, dict(POSES['sit'], armR=dict(grip=bread, pole=(0.5, 1.0, -0.2))), {'yaw': 15, 'head': (6, -6, 4)}, 8, 'io')],
                            [(136.69, 'calm', {'look': (0.0, 0.8)}), (137.5, 'proud', {'look': 'cam'})], seed=46)],
                  over=lambda t: U.title_stamp(t, 137.0, 'THE VOICE NOTE PHILOSOPHER', 960, 140, '#b07cc6', 52)))
    # 139.2 'jo do lafz type nahi kar sakta' - thumb pokes, typo, backspace, frustration
    btap = dict(bread, tap=(0.30, 0.05), curl='phone', a=35.0, kv=-0.11, screen=('chat', '#efe7da'))
    S.append(dict(t0=139.21, t1=142.69, set='bua', cam=(1300, 640, 1250),
                  actors=[A('bua', bux, broot2, bsc, [(139.21, dict(POSES['sit'], armR=dict(grip=btap, pole=(0.5, 1.0, -0.2))), {'yaw': 15, 'head': (0, 26, 0)}),
                                                      (141.0, dict(POSES['sit'], armR=dict(grip=btap, pole=(0.5, 1.0, -0.2)), lean=8), {'yaw': 15, 'head': (0, 30, 6)}, 6, 'io')],
                            [(139.21, 'suspicious', {'look': (0.0, 0.9)}), (140.4, 'annoyed', {'look': (0.0, 0.9)}), (141.3, 'frustrated')], seed=47)],
                  over=lambda t: typing_chip(t, 139.4)))
    # 142.7 'lekin saat minute bol sakta hai' - phone under the chin, mouth going, stopwatch whirling
    talkg = mheld(at=(-0.05, -(CAST['bua'].hip_h * 0.42 + CAST['bua'].sh_y) + 0.12, 0.55), s=(0.0, -0.75, 0.66), up=(0.0, 0.0, -1.0), aim=0.0, a=25.0)
    S.append(dict(t0=142.69, t1=145.03, set='bua', cam=(1250, 560, 1400),
                  actors=[A('bua', bux, broot2, bsc, [(142.69, dict(POSES['sit'], armR=dict(grip=talkg, pole=(0.5, 1.0, -0.2)),
                                                                     armL=dict(w=(0.36, 0.40, 0.50), pole=(0.4, 1.0, -0.3), palm=(0.1, -1.0, 0.3), hand='palmup')), {'yaw': 20, 'head': (0, 8, 0)})],
                            [(142.69, 'happy', {'look': (-0.2, 0.6)}), (143.8, 'laughing')], seed=48, chatter=(142.7, 145.0))],
                  over=lambda t: U2.stopwatch(t, 142.9, 1600, 330, 120, 10.0)))
    # 145.0 'ek din group mein ek voice note aaya - 7 minute 43 second'
    S.append(dict(t0=145.03, t1=149.98, ui=lambda t: U2.chat(t, [(64.0, 'flower', dict(name='Mamaji')), (64.0, 'flower', dict(name='Mummy', col='#8e44ad')),
                                                                 (145.15, 'voice', dict(name='Bua', prog=lambda t: 0.0, dur='7:43'))], 'Sharma Parivaar', '48 members')
                  + big_time(t, 147.2)))
    # 150.0 'maine socha itni lambi baat hai to zaroor kuch bada hoga'  154.2 'shayad khushkhabri'  157.4 'shayad koi raaz'
    S.append(dict(t0=149.98, t1=160.51, set='room_day', cam=(1880, 700, 1500),
                  actors=[A('bunty', EDGE_X, SIT_ROOT, BSC, [(149.98, bsit(held(-25, READ_P)), {'yaw': -25, 'head': (0, 22, 0)}),
                                                             (151.0, bsit(held(-25, READ_P), lean=8), {'yaw': -25, 'head': (0, 18, 0)}, 8, 'io'),
                                                             (154.23, bsit(held(-15, READ_P), lean=-4), {'yaw': -15, 'head': (-10, -12, 8)}, 10, 'io'),
                                                             (157.39, bsit(held(-15, READ_P), lean=-4), {'yaw': -15, 'head': (10, -12, -8)}, 10, 'io')],
                            [(149.98, 'realize', {'look': tuple(Ry(-25) @ V(*READ_P))}), (151.2, 'happy', {'look': tuple(Ry(-25) @ V(*READ_P))}),
                             (154.23, 'dreamy'), (157.39, 'suspicious', {'look': (0.5, -0.6)})], seed=49, glow=149.98)],
                  over=lambda t: U2.thought(t, 154.4, 330, 300, 680, 330, U2.laddoo_box(t), t1=157.2) + U2.thought(t, 157.5, 1600, 300, 1150, 330, U2.secret_chest(t), t1=160.4)))
    # 160.5 'maine headphones lagaye' - both hands take the headphones from round his neck up onto his ears
    bun_ph = phones_keys(G, 160.51)
    S.append(dict(t0=160.51, t1=162.97, set='room_day', cam=(1880, 700, 1500),
                  actors=[A('bunty', EDGE_X, SIT_ROOT, BSC, bun_ph[0], bun_ph[1], seed=50, phones=bun_ph[2])]))
    # 163.0 'agle 2 minute padosi ki baat' - Bua at the window pointing at the neighbour's balcony, voice note going
    win_g = mheld(at=(-0.05, -(CAST['bua'].hip_h + CAST['bua'].sh_y) + 0.30, 0.55), s=(0.0, -0.75, 0.66), up=(0.0, 0.0, -1.0), aim=0.0, a=25.0)
    S.append(dict(t0=162.97, t1=165.6, set='bua', cam=(1600, 480, 2000),
                  actors=[A('bua', 2620, 1900, 320, [(162.97, dict(POSES['point_out'], armR=dict(grip=win_g, pole=(0.5, 1.0, -0.2))), {'yaw': 50, 'head': (-25, 0, 0)}),
                                                     (164.2, dict(POSES['point_out'], armR=dict(grip=win_g, pole=(0.5, 1.0, -0.2))), {'yaw': 50, 'head': (-10, -4, 0)}, 8, 'io')],
                            [(162.97, 'suspicious', {'look': (1.0, -0.3)}), (164.2, 'laughing')], seed=51, chatter=(163.0, 165.5))],
                  over=lambda t: U2.progress_strip(t, 162.97, 165.6, 30, 150)))
    # 165.9 'phir ek minute sirf khaansi aur hello hello awaaz aa rahi hai?'
    cough = dict(POSES['sit'], armL=dict(w=(-0.20, -0.05, 0.50), pole=(0.6, 1.0, -0.2), palm=(-0.2, 0.0, -1.0), hand='fist', fdir=(0.3, -1.0, 0.2)),
                 armR=dict(grip=talkg, pole=(0.5, 1.0, -0.2)), lean=14)
    hello = dict(POSES['sit'], armR=dict(grip=dict(bread, tap=(0.30, 0.05), curl='phone', a=35.0, kv=-0.11), pole=(0.5, 1.0, -0.2)))
    S.append(dict(t0=165.6, t1=169.6, set='bua', cam=(1250, 560, 1400),
                  actors=[A('bua', bux, broot2, bsc, [(165.6, cough, {'yaw': 20, 'head': (0, 20, 0)}), (166.0, dict(cough, lean=4), {'yaw': 20, 'head': (0, -6, 0)}, 3, 'io'),
                                                      (166.4, cough, {'yaw': 20, 'head': (0, 24, 0)}, 3, 'io'), (166.8, dict(cough, lean=4), {'yaw': 20, 'head': (0, -6, 0)}, 3, 'io'),
                                                      (167.6, hello, {'yaw': 15, 'head': (0, 24, 0)}, 6, 'io')],
                            [(165.6, 'frustrated', {'mouth': 'o'}), (167.6, 'confused', {'look': (0.0, 0.9)})], seed=52, chatter=(167.7, 169.5))],
                  over=lambda t: U2.progress_strip(t, 165.6, 169.6, 150, 215) + (U2.cough_puffs(t, 165.7, 1100, 700) if t < 167.5 else '') +
                  U2.hello_chip(t, 167.7, 1400, 300, 'Hello? Hello?') + U2.hello_chip(t, 168.5, 1350, 430, 'Awaaz aa rahi hai?')))
    # 169.7 '...main gaya, aur aakhir mein saatve minute pe asal baat aayi' - bored, asleep, clock racing, jolt awake at 7:00
    S.append(dict(t0=169.6, t1=173.9, set='room_day', cam=(1880, 700, 1500),
                  actors=[A('bunty', EDGE_X, SIT_ROOT, BSC, [(169.6, 'sit', {'yaw': -10, 'head': (0, 6, 0)}), (171.0, dict(POSES['sit'], lean=12), {'yaw': -10, 'head': (0, 30, 12)}, 20, 'io'),
                                                             (172.9, 'sit', {'yaw': -10, 'head': (0, -4, 0)}, 3)],
                            [(169.6, 'bored'), (170.6, 'sleepy'), (171.4, 'sleepy', {'eyes': 'closed', 'mouth': 'small'}), (172.9, 'realize', {'look': 'cam'})],
                            seed=53, phones=lambda t: 1.0)],
                  over=lambda t: U2.progress_strip(t, 169.6, 172.9, 215, 420) + U2.stopwatch(t, 169.7, 1650, 330, 110, 30.0) +
                  (U.zzz(t, 1150, 330, 1.4) if 171.4 < t < 172.9 else '')))
    # 174.3 'bas yahi kehna tha ki kal khana hamare ghar hai' - Bua says it (her line, lip-sync)
    S.append(dict(t0=173.9, t1=178.7, set='bua', cam=(1350, 560, 1250),
                  actors=[A('bua', bux, broot2, bsc, [(173.9, dict(POSES['sit'], armR=dict(grip=talkg, pole=(0.5, 1.0, -0.2)), armL=POSES['talk_palm']['armL']), {'yaw': 18, 'head': (0, 4, 3)}),
                                                      (176.6, dict(POSES['sit'], armR=dict(grip=talkg, pole=(0.5, 1.0, -0.2)), armL=POSES['talk_palm']['armL']), {'yaw': 18, 'head': (6, -4, -3)}, 8, 'io')],
                            [(173.9, 'happy', {'look': (-0.3, 0.5)}), (176.6, 'proud')], talk=True, seed=54)],
                  over=lambda t: U2.progress_strip(t, 173.9, 178.7, 420, 463)))
    # 179.0 'saat minute taintalees second... ek khaane ki daawat ke liye' - deadpan to camera, then the explosion
    S.append(dict(t0=178.7, t1=184.3, set='room_day', cam=(1880, 700, 1500),
                  actors=[A('bunty', EDGE_X, SIT_ROOT, BSC, [(178.7, 'sit', {'yaw': -5}), (181.5, dict(POSES['sit'], armL=POSES['anger']['armL'], lean=10), {'yaw': -5, 'head': (0, -8, 0)}, 3)],
                            [(178.7, 'deadpan', {'look': 'cam'}), (180.0, 'annoyed', {'look': 'cam'}), (181.5, 'yell', {'look': 'cam'}), (183.25, 'frustrated')],
                            talk=True, seed=55, phones=lambda t: 1.0)],
                  over=lambda t: U.chip(t, 179.0, 1500, 220, '7:43  =  1 DAAWAT', '#ffffff', '#c0392b', 46)))
    return S


def phones_keys(G, t0):
    """Bunty lifts the headphones from round his neck to his ears: the hands hold the cups the whole way."""
    from cz3_char import headphone_cups
    EDGE_X, SIT_ROOT, BSC = G['EDGE_X'], G['SIT_ROOT'], G['BSC']
    base = dict(POSES['sit'])
    keys, faces = [(t0, 'sit', {'yaw': -10})], [(t0, 'happy'), (t0 + 0.55, 'dreamy'), (t0 + 1.2, 'laughing')]
    lift = (t0 + 0.25, t0 + 0.75)

    def kfn(t):
        u = min(1.0, max(0.0, (t - lift[0]) / (lift[1] - lift[0])))
        return u * u * (3 - 2 * u)
    for k_, tk in ((0.0, t0 + 0.2), (0.5, t0 + 0.5), (1.0, t0 + 0.75), (1.0, t0 + 1.9)):
        _, inf = build('bunty', 0, 0, 1.0, dict(base, yaw=-10), {}, uid='hp')
        cups = headphone_cups(CAST['bunty'], inf['head'], inf['Rh'], k_)
        arms = {}
        for side, nm in ((1, 'armL'), (-1, 'armR')):
            cp = cups[0] if (CAST['bunty'].ears[0][0][0] > 0) == (side > 0) else cups[1]
            arms[nm] = dict(wt=(float(cp[0]), float(cp[1]), float(cp[2]) + 0.04), pole=(0.8, 0.6, -0.2), palm=(-1.0, 0.0, 0.0), hand='flat', fdir=(0.0, -1.0, 0.2))
        if tk >= t0 + 1.9:
            keys.append((tk, 'sit', {'yaw': -10}, 8, 'io'))
        else:
            keys.append((tk, dict(base, **arms), {'yaw': -10, 'head': (0, 0, 0)}, 5, 'io'))
    return keys, faces, kfn


def sign_drop(t, t0):
    from cz3 import f, INK
    if t < t0:
        return ''
    u = min(1.0, (t - t0) / 0.25)
    y = -400 + (680 + 400) * (1 - (1 - u) ** 3) + (12 * math.sin((t - t0) * 30) * math.exp(-(t - t0) * 6) if u >= 1 else 0)
    x0 = 1080
    s = f'<path d="M{x0 + 120},{f(y - 400)} L{x0 + 120},{f(y)} M{x0 + 880},{f(y - 400)} L{x0 + 880},{f(y)}" stroke="#6e4a2e" stroke-width="14"/>'
    s += f'<rect x="{x0}" y="{f(y)}" width="1000" height="250" rx="20" fill="#f6e7c1" stroke="{INK}" stroke-width="10"/>'
    s += f'<text x="{x0 + 500}" y="{f(y + 108)}" font-family="DejaVu Sans" font-weight="bold" font-size="80" fill="#b0201a" text-anchor="middle">SAWAL POOCHNA</text>'
    s += f'<text x="{x0 + 500}" y="{f(y + 210)}" font-family="DejaVu Sans" font-weight="bold" font-size="80" fill="#b0201a" text-anchor="middle">MANA HAI</text>'
    return s


def allowed_chips(t):
    from cz3 import f, INK
    out = ''
    for k, (ta, label) in enumerate(((111.3, 'SIRF 2 CHEEZEIN ALLOWED'), (113.6, '1. FORWARD'), (114.65, '2. PHOOL ka jawab PHOOL'))):
        sc = U.pop(t, ta, 0.22)
        if sc <= 0:
            continue
        y = 260 + k * 170
        out += f'<g transform="translate(330,{y}) scale({f(sc)})">' + U.rr(-300, -60, 600, 120, 24, '#fffbe8' if k else '#2f7f7c', INK, 6)
        if k:
            out += f'<path d="M-260,0 L-230,30 L-180,-30" fill="none" stroke="#2e9e5b" stroke-width="16" stroke-linecap="round" stroke-linejoin="round"/>'
        out += U.txt(-150 if k else 0, 12, label, (26 if k == 2 else 32) if k else 30, '#333' if k else '#fff', 'bold', 'start' if k else 'middle') + '</g>'
    return out


def typing_chip(t, t0):
    """what Bua manages to type: letters appear one by one, a typo, backspace, again."""
    seq = 'hlo bta kya hl' 
    tt = t - t0
    if tt < 0:
        return ''
    n = int(tt / 0.22)
    if n <= len(seq):
        s = seq[:n]
    else:
        back = n - len(seq)
        s = seq[:max(0, len(seq) - back * 2)]
    cur = '|' if int(t * 3) % 2 == 0 else ''
    return f'<g transform="translate(1480,250)">' + U.rr(-330, -60, 660, 120, 30, '#ffffff', '#222', 6) + U.txt(-300, 18, s + cur, 46, '#333', 'normal') + '</g>'


def big_time(t, t0):
    from cz3 import f, INK
    sc = U.pop(t, t0, 0.2)
    if sc <= 0:
        return ''
    k = 1 + 0.5 * max(0, 1 - (t - t0) / 0.15)
    return f'<g transform="translate(1560,560) rotate(-6) scale({f(sc * k)})">' + U.rr(-230, -110, 460, 220, 30, '#c0392b', INK, 8) + \
        U.txt(0, 50, '7:43', 140, '#ffffff', 'bold', 'middle') + '</g>'
