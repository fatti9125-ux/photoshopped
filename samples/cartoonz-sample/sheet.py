import sys, io, cairosvg
from PIL import Image
from cz_char import character_svg, CAST
S='/tmp/claude-0/-home-user-photoshopped/a44d032e-bbd7-556a-9a3f-06a5c52efb16/scratchpad/cz'
import os; os.makedirs(S, exist_ok=True)
faces=[dict(), dict(mouth='a', brows=(0.4,-0.3,0)), dict(eyes='wide', mouth='o', brows=(1,0,0), gaze=(0,0)),
       dict(eyes='angry', mouth='clench', brows=(-0.2,1.2,0)), dict(eyes='half', mouth='smirk', brows=(0,0,1.2), gaze=(-0.6,0)),
       dict(eyes='sad', mouth='frown', brows=(0.3,-1.2,0), sweat=True), dict(eyes='happy', mouth='laugh', brows=(0.6,0,0)), dict(eyes='closed', mouth='e')]
ids=['rajesh','deepak','mohan','kiran','meena','rani']
W,H=8*330, len(ids)*470+1500
parts=[]
for r,cid in enumerate(ids):
    pass
for r,cid in enumerate(ids):
    for k,fc in enumerate(faces):
        parts.append(character_svg(cid, 165+k*330, 300+r*470, pose=dict(arms=[(100,95,'open'),(80,85,'open')]), face=fc, uid=f'{r}_{k}', scale=0.5))
# full bodies
pos=[(200,'rajesh',dict(arms=[(110,60,'palm'),(70,-20,'point')])),(600,'deepak',dict(arms=[(60,120,'fist'),(120,60,'fist')])),(1000,'mohan',dict(arms=[(95,95,'open'),(85,85,'open')])),
     (1450,'kiran',dict(arms=[(100,95,'open'),(20,-10,'point')])),(1900,'meena',dict(arms=[(110,40,'palm'),(70,140,'palm')])),(2350,'rani',dict(arms=[(100,100,'open'),(80,80,'open')]))]
for x,cid,p in pos:
    parts.append(character_svg(cid, x, len(ids)*470+330, pose=p, face=dict(), uid=f'b{cid}', scale=0.45))
svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}"><rect width="100%" height="100%" fill="#efe6cf"/>'+''.join(parts)+'</svg>'
Image.open(io.BytesIO(cairosvg.svg2png(bytestring=svg.encode()))).convert('RGB').save(f'{S}/sheet.jpg', quality=88)
