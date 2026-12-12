"""Teen Bahuon Ki Paanch Din Wali Rasoi -- scene 1 test (0:00-0:57.6, "Pehla din -- khaali tiffin").

Cast (Drive folder, 3/4 poses, outfits kept as drawn; every arm piece cut from the character's own drawing):
  Kiran  = B03 Wine Cardigan, 03_Pointing (standing; pointing arm lowers to her side and comes up when she speaks)
  Meena  = B02 Grey Cardigan, 02_Seated   (forearm + hand lift off the knee when she speaks)
  Rani   = B04 Royal Blue Cardigan, 02_Seated
  Rajesh = M02 (green sweater), Deepak = M01 (maroon), Mohan = M04 (teal = Deepak's "neela sweater")
Speaker turns were aligned to the voiceover by silence-split speech segments + the script's line lengths.
"""
import os, json
SCR = '/tmp/claude-0/-home-user-photoshopped/a44d032e-bbd7-556a-9a3f-06a5c52efb16/scratchpad'
PARTS = os.environ.get('PARTS_TB', SCR + '/tb/parts')
BGS = os.environ.get('STORY_BGS', SCR + '/story/bgs')
AUDIO = os.environ.get('TB_AUDIO', SCR + '/tb/vo.mp3')
T0, T1 = 0.0, 57.6

def H(cid, pose):
    b = json.load(open(f'{PARTS}/{cid}/parts.json'))[pose]['bbox']; return b[3] - b[1]
def S(cid, height, pose): return height / H(cid, pose)

TURNS = {'Rajesh': [(7.10, 12.27), (16.82, 18.75)], 'Kiran': [(13.14, 16.21)], 'Meena': [(19.46, 24.53)],
         'Deepak': [(34.37, 40.88), (46.22, 51.36)], 'Mohan': [(41.57, 45.65)], 'Rani': [(51.98, 57.22)]}
BREATH_PUFFS = True

SIT_H = 1060; STAND_H = 1420; FLOOR = 2010
STOOL = (0.30, 0.60, 0.52)
kiran = dict(id='B03', role='Kiran', pose='stand_neutral', x=760, floor=FLOOR + 20, scale=S('B03', STAND_H, 'stand_neutral'), face='right', z=FLOOR)
rajesh = dict(id='M02', role='Rajesh', pose='sit_floor', x=1780, floor=FLOOR, scale=S('M02', SIT_H, 'sit_floor'), face='left', shadow_w=330, stool=STOOL)
meena = dict(id='B02', role='Meena', pose='sit_floor', x=2290, floor=FLOOR - 30, scale=S('B02', SIT_H * 0.97, 'sit_floor'), face='left', shadow_w=330, stool=STOOL, z=FLOOR - 40)
deepak = dict(id='M01', role='Deepak', pose='sit_floor', x=2760, floor=FLOOR, scale=S('M01', SIT_H, 'sit_floor'), face='right', shadow_w=330, stool=STOOL)
mohan = dict(id='M04', role='Mohan', pose='sit_floor', x=3180, floor=FLOOR - 10, scale=S('M04', SIT_H, 'sit_floor'), face='left', shadow_w=330, stool=STOOL)
rani = dict(id='B04', role='Rani', pose='sit_floor', x=3560, floor=FLOOR + 10, scale=S('B04', SIT_H * 0.97, 'sit_floor'), face='left', shadow_w=330, stool=STOOL)
CAST = [kiran, rajesh, meena, deepak, mohan, rani]

TIFFINS = [dict(kind='tiffin', x=x, y=1192, w=210) for x in (1090, 1290, 1490)]
TAP = dict(kind='tap', x=262, y=1640, w=240, shadow=False, air=(27.3, 27.9), drop=29.4)
BUCKET = dict(kind='bucket', x=338, y=1740, w=250)
SET = [TAP, BUCKET] + TIFFINS
KIT = dict(bg='BG01_Family_Kitchen_Day', actors=CAST, props=SET)

SHOTS = [
    dict(t0=0.0, t1=4.2, bg='BG03_Winter_Mohalla_Lane', cam0=(1920, 1080, 3840), cam1=(1990, 980, 2900), fx=['fog', 'wisps'], wisps=(3330, 1000), dof=False),
    dict(KIT, t0=4.2, t1=7.0, cam0=(1920, 1180, 3840), cam1=(1900, 1200, 3500), fx=['fog']),                 # the kitchen, everyone waiting
    dict(KIT, t0=7.0, t1=12.7, cam0=(1300, 1320, 2000), cam1=(1330, 1310, 1850)),                            # Rajesh: "mera tiffin kahan hai?"
    dict(KIT, t0=12.7, t1=16.6, cam0=(1080, 1260, 1500), cam1=(1100, 1250, 1400)),                           # Kiran points: "saamne rakha hai"
    dict(KIT, t0=16.6, t1=19.2, cam0=(1290, 1120, 760), cam1=(1290, 1110, 690)),                             # the open tiffins -- empty
    dict(KIT, t0=19.2, t1=25.0, cam0=(2120, 1380, 1500), cam1=(2140, 1370, 1400)),                           # Meena
    dict(KIT, t0=25.0, t1=30.4, cam0=(330, 1360, 1050), cam1=(330, 1340, 930)),                              # the tap: air, then one drop
    dict(KIT, t0=30.4, t1=33.9, cam0=(1700, 1300, 2300), cam1=(1720, 1290, 2150)),                           # Rajesh with the empty tiffin
    dict(KIT, t0=33.9, t1=41.3, cam0=(2900, 1370, 1700), cam1=(2860, 1360, 1550)),                           # Deepak: "mera neela sweater..."
    dict(KIT, t0=41.3, t1=46.0, cam0=(3100, 1380, 1450), cam1=(3120, 1370, 1350)),                           # Mohan
    dict(KIT, t0=46.0, t1=51.7, cam0=(2860, 1370, 1500), cam1=(2850, 1360, 1400)),                           # Deepak
    dict(KIT, t0=51.7, t1=57.6, cam0=(3330, 1380, 1550), cam1=(3360, 1370, 1420)),                           # Rani
]
FADES = [(0.0, 0.5, 'in'), (56.9, 57.6, 'out')]
