"""Part 1 (0:00-2:08) with the REFERENCE-STYLE cast (Drive folder), 3/4 poses only, costume-consistent poses.
Cast: Meera=B01 (01 Standing, 03 Seated), Maa=S03 (02 Seated), Shanti=S04 (03 Palm-up), Neelam=S05 (03 Conversation)."""
import os, json
SCR = '/tmp/claude-0/-home-user-photoshopped/a44d032e-bbd7-556a-9a3f-06a5c52efb16/scratchpad'
PARTS = os.environ.get('PARTS_REF', SCR + '/gs/partsREF')    # reference-style cast, super-resolved
BGS = os.environ.get('STORY_BGS', SCR + '/story/bgs')
AUDIO = os.environ.get('STORY_AUDIO', '/root/.claude/uploads/a44d032e-bbd7-556a-9a3f-06a5c52efb16/0d0c09cb-Bajra_Khichdi_Full_Voiceover_v2.mp3')
T0, T1 = 0.0, 128.3

def H(cid, pose='stand_neutral'):
    b = json.load(open(f'{PARTS}/{cid}/parts.json'))[pose]['bbox']; return b[3] - b[1]
def S(cid, height, pose='stand_neutral'): return height / H(cid, pose)     # world scale for a target standing height

# speaker turns (seconds in the voiceover), measured from the audio
TURNS = {'Shanti': [(14.40, 23.87)], 'Neelam': [(24.50, 33.90)],
         'Maa': [(68.50, 97.38), (102.16, 115.46)], 'Meera': [(97.89, 101.58)]}

MEERA_S = S('B01', 1480)
BREATH_PUFFS = True
shanti = dict(id='S04', role='Shanti', pose='stand_neutral', x=1000, floor=520 + 1600, scale=S('S04', 1600), face='right', clip_y=1112, shadow=False, z=0)
neelam_w = dict(id='S05', role='Neelam', pose='stand_neutral', x=2550, floor=2080, scale=S('S05', 1480), face='left', z=1)
neelam_g = neelam_w
meera_k = dict(id='B01', role='Meera', pose='stand_neutral', x=2550, floor=2050, scale=MEERA_S, face='left')
maa = dict(id='S03', role='Maa', pose='sit_floor', x=1450, floor=1990, scale=S('S03', 1440), face='right', shadow_w=380, stool=(0.40, 0.50, 0.62))
meera_s = dict(id='B01', role='Meera', pose='sit_floor', x=2480, floor=1990, scale=MEERA_S, face='left', shadow_w=380, stool=(0.60, 0.50, 0.62))
steam = [(3170, 1110, 40), (3400, 1110, 40)]
meera_kadhai = dict(meera_k, hold='kadhai', x=2350)
meera_dibbi = dict(meera_s, hold='dibbi')
thali = dict(kind='thali', x=1975, y=2150, w=620, front=True)
FB = dict(bg='BG05_Maa_Village_Kitchen', actors=[maa, meera_s], props=[thali], fx=['flame'], flame=(3395, 1470, 150), grade='flashback')
KIT = dict(bg='BG01_Family_Kitchen_Day', actors=[meera_kadhai], fx=['steam'], steam=steam)
LANE_WISP = (3330, 1000); WIN_WISP = (2350, 1150)

SHOTS = [
    # ---------- Scene 1: hook ----------
    dict(t0=0.0, t1=14.25, bg='BG03_Winter_Mohalla_Lane', cam0=(1920, 1080, 3840), cam1=(1980, 940, 2700), fx=['fog', 'wisps'], wisps=LANE_WISP, dof=False),
    dict(t0=14.25, t1=20.0, bg='BG04_Neighbor_Window_Exterior', cam0=(1900, 1150, 3500), cam1=(1850, 1110, 3250), actors=[shanti, neelam_w], fx=['fog', 'wisps'], wisps=WIN_WISP),
    dict(t0=20.0, t1=24.3, bg='BG04_Neighbor_Window_Exterior', cam0=(1030, 800, 1600), cam1=(1020, 780, 1480), actors=[shanti, neelam_w], fx=['wisps'], wisps=WIN_WISP),
    dict(t0=24.3, t1=34.3, bg='BG04_Neighbor_Window_Exterior', cam0=(2380, 950, 1750), cam1=(2420, 920, 1600), actors=[shanti, neelam_g], fx=['wisps'], wisps=WIN_WISP),
    dict(KIT, t0=34.3, t1=40.0, cam0=(1920, 1080, 3840), cam1=(2250, 1080, 3100)),                       # "Andar rasoi mein khadi thi Meera"
    dict(KIT, t0=40.0, t1=46.6, cam0=(2350, 1330, 1700), cam1=(2350, 1300, 1500)),                       # "Uske haathon mein ek purani kadhai thi..."
    dict(KIT, t0=46.6, t1=52.9, cam0=(2385, 1310, 1000), cam1=(2385, 1300, 880)),                       # close on the kadhai in her hands: "...bajre ki khichdi"
    dict(KIT, t0=52.9, t1=55.6, cam0=(2350, 1050, 1350), cam1=(2350, 1030, 1250)),
    # ---------- Scene 2: flashback ----------
    dict(FB, t0=55.6, t1=61.9, cam0=(1920, 1080, 3840), cam1=(2000, 1180, 3300)),                       # "Meera gaon ki ladki thi..."
    dict(FB, t0=61.9, t1=64.3, cam0=(3300, 1250, 1900), cam1=(3380, 1300, 1600)),                       # "...sirf ek mitti ka chulha"
    dict(FB, t0=64.3, t1=68.4, cam0=(1975, 2000, 1000), cam1=(1975, 2010, 900)),                       # close on the masala thali: "...secret garam masala"
    dict(FB, t0=68.4, t1=75.6, cam0=(1975, 1330, 2500), cam1=(1975, 1300, 2300)),                       # "Meera, sun. Thand mein khana..."
    dict(FB, t0=75.6, t1=89.4, cam0=(3382, 1110, 1250), cam1=(3382, 1095, 1100), fx=['flame', 'flame2'], flame=(3380, 1462, 200), flame2=(3382, 1150, 250),
         props=[dict(kind='tadka', x=3382, y=1150, w=430, shadow=False, steam=True,
                     events={'red': (0.1, 3.9), 'gud': 5.4, 'mirch': 7.0, 'ajwain': 10.4, 'haldi': 11.6})]),   # ghee + adrak on the chulha
    dict(FB, t0=89.4, t1=97.6, cam0=(1560, 1130, 1550), cam1=(1550, 1110, 1450)),                       # "Bas. Ye masala jis khane mein..."
    dict(FB, t0=97.6, t1=101.9, cam0=(2400, 1120, 1500), cam1=(2410, 1110, 1450)),                      # Meera: "itna chhota sa masala?"
    dict(FB, t0=101.9, t1=108.0, cam0=(1550, 1110, 1450), cam1=(1540, 1100, 1400)),                     # Maa: "chhoti cheez hi..."
    dict(FB, t0=108.0, t1=115.8, cam0=(1975, 1290, 2400), cam1=(1975, 1260, 2200)),                     # "kabhi apna secret kisi ko mat batana"
    dict(FB, t0=115.8, t1=121.0, props=[thali, dict(kind='dibbi', x=2280, y=2165, w=230, close=3.4, front=True)],
         cam0=(2280, 2060, 760), cam1=(2280, 2065, 680)),                                                  # masala goes in the dibbi, lid closes                                             # "...ek chhoti si dibbi mein chhupa ke rakha"
    dict(FB, t0=121.0, t1=128.3, actors=[maa, meera_dibbi], cam0=(2400, 1420, 2400), cam1=(2420, 1400, 2200)),   # "sirf wohi ek dibbi li thi"
]
FADES = [(0.0, 0.5, 'in'), (54.9, 55.6, 'out'), (55.6, 56.2, 'in'), (127.6, 128.3, 'out')]
