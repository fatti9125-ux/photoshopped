"""Part 1 (0:00-2:08): Scene 1 HOOK + Scene 2 FLASHBACK. World coords = 4K background pixels.
Cast: Meera=F01 (never mirrored: braid side locked), Maa=F06, Shanti=F07, Neelam=F03."""
import os, json
SCR = '/tmp/claude-0/-home-user-photoshopped/a44d032e-bbd7-556a-9a3f-06a5c52efb16/scratchpad'
PARTS = os.environ.get('PARTS8K', SCR + '/gs/parts8k')
BGS = os.environ.get('STORY_BGS', SCR + '/story/bgs')
AUDIO = os.environ.get('STORY_AUDIO', '/root/.claude/uploads/a44d032e-bbd7-556a-9a3f-06a5c52efb16/0d0c09cb-Bajra_Khichdi_Full_Voiceover_v2.mp3')
T0, T1 = 0.0, 128.3

def H(cid, pose='stand_neutral'):
    b = json.load(open(f'{PARTS}/{cid}/parts.json'))[pose]['bbox']; return b[3] - b[1]
def S(cid, height, pose='stand_neutral'): return height / H(cid, pose)     # world scale for a target standing height

# speaker turns (seconds in the voiceover), measured from the audio
TURNS = {'Shanti': [(14.40, 23.87)], 'Neelam': [(24.50, 33.90)],
         'Maa': [(68.50, 97.38), (102.16, 115.46)], 'Meera': [(97.89, 101.58)]}

MEERA_S = S('F01', 1480)
shanti = dict(id='F07', role='Shanti', pose='stand_neutral', x=1000, floor=540 + 1650, scale=S('F07', 1650), face='right', clip_y=1112, shadow=False, z=0)
neelam_w = dict(id='F03', role='Neelam', pose='stand_neutral', x=2500, floor=2080, scale=S('F03', 1500), face='left', z=1)
neelam_g = dict(neelam_w, gesture=(28.0, 33.3))
meera_k = dict(id='F01', role='Meera', pose='stand_neutral', x=2550, floor=2050, scale=MEERA_S, face='left')
SIT = 0.74
maa = dict(id='F06', role='Maa', pose='sit_floor', x=1500, floor=1990, scale=SIT * 0.98, face='right', shadow_w=420)
meera_s = dict(id='F01', role='Meera', pose='sit_floor', x=2450, floor=1990, scale=SIT, face='left', shadow_w=420)
steam = [(3170, 1110, 40), (3400, 1110, 40)]
FB = dict(bg='BG05_Maa_Village_Kitchen', actors=[maa, meera_s], fx=['flame'], flame=(3395, 1470, 150), grade='flashback')

SHOTS = [
    dict(t0=0.0, t1=14.25, bg='BG03_Winter_Mohalla_Lane', cam0=(1920, 1080, 3840), cam1=(1560, 940, 2700), fx=['fog'], dof=False),
    dict(t0=14.25, t1=20.0, bg='BG04_Neighbor_Window_Exterior', cam0=(1900, 1150, 3500), cam1=(1850, 1110, 3250), actors=[shanti, neelam_w], fx=['fog']),
    dict(t0=20.0, t1=24.3, bg='BG04_Neighbor_Window_Exterior', cam0=(1030, 800, 1600), cam1=(1020, 780, 1480), actors=[shanti, neelam_w]),
    dict(t0=24.3, t1=34.3, bg='BG04_Neighbor_Window_Exterior', cam0=(2380, 950, 1750), cam1=(2420, 920, 1600), actors=[shanti, neelam_g]),
    dict(t0=34.3, t1=43.0, bg='BG01_Family_Kitchen_Day', cam0=(1920, 1080, 3840), cam1=(2350, 1080, 3000), actors=[meera_k], fx=['steam'], steam=steam),
    dict(t0=43.0, t1=56.0, bg='BG01_Family_Kitchen_Day', cam0=(2520, 960, 1900), cam1=(2560, 880, 1500), actors=[meera_k], fx=['steam'], steam=steam),
    dict(FB, t0=56.0, t1=68.3, cam0=(1920, 1080, 3840), cam1=(2000, 1180, 3300)),
    dict(FB, t0=68.3, t1=80.0, cam0=(1975, 1290, 2400), cam1=(1975, 1260, 2200)),
    dict(FB, t0=80.0, t1=89.6, cam0=(1560, 1130, 1550), cam1=(1550, 1110, 1450)),
    dict(FB, t0=89.6, t1=97.6, cam0=(1975, 1260, 2200), cam1=(1975, 1290, 2400)),
    dict(FB, t0=97.6, t1=101.9, cam0=(2400, 1120, 1500), cam1=(2410, 1110, 1450)),
    dict(FB, t0=101.9, t1=108.0, cam0=(1550, 1110, 1450), cam1=(1540, 1100, 1400)),
    dict(FB, t0=108.0, t1=115.8, cam0=(1975, 1250, 2300), cam1=(1975, 1230, 2100)),
    dict(FB, t0=115.8, t1=128.3, cam0=(2420, 1130, 1600), cam1=(2420, 1100, 1400)),
]
FADES = [(0.0, 0.5, 'in'), (54.9, 55.6, 'out'), (55.6, 56.4, 'out'), (56.4, 57.0, 'in'), (127.6, 128.3, 'out')]
