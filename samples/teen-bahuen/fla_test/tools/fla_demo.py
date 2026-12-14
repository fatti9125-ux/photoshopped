import sys, io, os, subprocess
sys.path.insert(0,'/tmp/claude-0/-home-user-photoshopped/a44d032e-bbd7-556a-9a3f-06a5c52efb16/scratchpad/tools')
import numpy as np, cairosvg
from PIL import Image, ImageDraw, ImageFont
import xflrender as X
from facefit import face, neck
S='/tmp/claude-0/-home-user-photoshopped/a44d032e-bbd7-556a-9a3f-06a5c52efb16/scratchpad/'
FL=S+'fla/'; DC=S+'drivechars/'; OUT=S+'fla/demo/'
F=X.Doc(FL+'Faces'); B=X.Doc(FL+'Body1'); B.extend=True
def svgpng(D,sym,f,box,sc):
    s=D.svg(sym,f,box); return Image.open(io.BytesIO(cairosvg.svg2png(bytestring=s.encode(),scale=sc,unsafe=True))).convert('RGBA')
def frames(D,sym,n,sc):
    lo=svgpng(D,sym,0,(-4000,-4000,8000,8000),0.05); b=lo.getchannel('A').getbbox()
    x0,y0,x1,y1=[v/0.05-4000 for v in b]; m=0.12*(x1-x0)
    box=(x0-m,y0-m,(x1-x0)+2*m,(y1-y0)+2*m)
    fr=[svgpng(D,sym,i,box,sc) for i in range(n)]
    bb=None
    for im in fr:
        q=im.getchannel('A').getbbox(); bb=q if bb is None else (min(bb[0],q[0]),min(bb[1],q[1]),max(bb[2],q[2]),max(bb[3],q[3]))
    return [im.crop(bb) for im in fr]
def cache(key,fn):
    p=OUT+key+'.npz'
    if os.path.exists(p):
        z=np.load(p); return [Image.fromarray(a) for a in z['a']]
    fr=fn(); np.savez_compressed(p,a=np.stack([np.array(i) for i in fr])); return fr
FACES={k:cache('f_'+k.replace(' ','_'),lambda k=k,n=n,sc=sc:frames(F,'Duplicate Items Folder/'+k,n,sc)) for k,n,sc in
       [('Symbol 1 copy 3',30,0.7),('Symbol 23',30,0.3),('Symbol 21',33,0.25),('Symbol 1 copy',8,1.0),('Symbol 19',28,0.2)]}
for k,v in FACES.items(): print(k,len(v),v[0].size)
BODY={k:cache('b_'+k.replace(' ','_'),lambda k=k:frames(B,k,11,1.0)) for k in ['Symbol 23','Symbol 11']}
def place_face(can,fr,anchor,fw,dy=0.12,sc=1.0,flip=False):
    if flip: fr=fr.transpose(Image.FLIP_LEFT_RIGHT)
    return fr
# --- anchors computed on frame 0
def face_anchor(fr0):
    chin,cx,w=face(fr0); return chin,cx,w
def comp_drive(t, d, anc, fk, sc, H=820, dy=0.12, flip=False):
    cy,cx,fw=anc
    im=Image.open(DC+d).convert('RGBA'); a=np.array(im).astype(np.int16); a[:cy-4,:,3]=0
    band=slice(cy-4,cy+int(0.35*fw)); rgb=a[band,:,:3]; lum=rgb.mean(2); sat=rgb.max(2)-rgb.min(2)
    far=np.abs(np.arange(a.shape[1])[None,:]-cx)>0.22*fw
    a[band,:,3]=np.where((lum<75)&(sat<45)&far,0,a[band,:,3]); body=Image.fromarray(a.astype(np.uint8))
    fr=FACES[fk]; f0=fr[0]; chin,fcx,ffw=face(f0); s=sc*fw/ffw
    f=fr[t%len(fr)]
    if flip: f=f.transpose(Image.FLIP_LEFT_RIGHT); fcx=f.width-fcx
    f=f.resize((int(f.width*s),int(f.height*s)),Image.LANCZOS)
    pad=f.height; can=Image.new('RGBA',(im.width+2*pad,im.height+pad),(0,0,0,0)); can.alpha_composite(body,(pad,pad))
    can.alpha_composite(f,(int(pad+cx-fcx*s),int(pad+cy-chin*s+dy*fw)))
    return can
def comp_body1(t, bk, fk, ratio=2.6, drop=0.35, flip=False):
    fr=BODY[bk]; b=fr[(t//3)%len(fr)]   # hand loop held 3 frames per drawing (Animate default: 1 frame each; see note)
    top,nx,nw=neck(fr[0]); ff=FACES[fk]; chin,fcx,ffw=face(ff[0]); f=ff[t%len(ff)]
    if flip: f=f.transpose(Image.FLIP_LEFT_RIGHT); fcx=f.width-fcx
    s=ratio*nw/ffw; f=f.resize((int(f.width*s),int(f.height*s)),Image.LANCZOS)
    pad=f.height; can=Image.new('RGBA',(b.width+2*pad,b.height+pad),(0,0,0,0)); can.alpha_composite(b,(pad,pad))
    can.alpha_composite(f,(int(pad+nx-fcx*s),int(pad+top+drop*nw-chin*s)))
    return can
PANELS=[('Body1 body + Faces.fla face', lambda t: comp_body1(t,'Symbol 23','Symbol 1 copy 3',flip=True)),
        ('Body1 body + Faces.fla face', lambda t: comp_body1(t,'Symbol 11','Symbol 23',drop=0.95,flip=True)),
        ('Drive dress (B02) + Faces.fla face', lambda t: comp_drive(t,'B02 Bahu 02 Grey Cardigan/01_Silent_Straight.png',(300,450,190),'Symbol 1 copy 3',1.05)),
        ('Drive dress (S02) + Faces.fla face', lambda t: comp_drive(t,'S02 Sasur Glasses/03_Walking_With_Chai.png',(335,525,195),'Symbol 21',1.0))]
# fixed crop per panel from union over first frames
crops=[]
for name,fn in PANELS:
    bb=None
    for t in range(0,33,4):
        q=fn(t).getchannel('A').getbbox(); bb=q if bb is None else (min(bb[0],q[0]),min(bb[1],q[1]),max(bb[2],q[2]),max(bb[3],q[3]))
    crops.append(bb)
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',26) if os.path.exists('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf') else ImageFont.load_default()
N=int(sys.argv[1]) if len(sys.argv)>1 else 180
p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s','1920x1080','-r','30','-i','-','-c:v','libx264','-pix_fmt','yuv420p','-crf','18',OUT+'fla_faces_test.mp4'],stdin=subprocess.PIPE)
for t in range(N):
    fr=Image.new('RGB',(1920,1080),(236,232,224)); d=ImageDraw.Draw(fr)
    for i,((name,fn),bb) in enumerate(zip(PANELS,crops)):
        im=fn(t).crop(bb); H=940; im=im.resize((int(im.width*H/im.height),H),Image.LANCZOS)
        if im.width>460: im=im.resize((460,int(im.height*460/im.width)),Image.LANCZOS)
        x=i*480+(480-im.width)//2; fr.paste(im,(x,1060-im.height),im)
        d.text((i*480+14,14),name,fill=(40,40,40),font=ImageFont.truetype(font.path,20) if hasattr(font,'path') else font)
    if t==0: fr.save(OUT+'frame0.jpg',quality=90)
    if t==45: fr.save(OUT+'frame45.jpg',quality=90)
    p.stdin.write(fr.tobytes())
p.stdin.close(); p.wait(); print('done')
