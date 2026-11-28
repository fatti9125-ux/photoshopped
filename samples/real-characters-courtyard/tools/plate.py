# clean BG plate: per-pixel median over frames, excluding pixels covered by characters (rembg mask)
import sys, subprocess, numpy as np
from PIL import Image
from rembg import remove, new_session
path,t0,dur,out,step=sys.argv[1],sys.argv[2],sys.argv[3],sys.argv[4],int(sys.argv[5])
W,H=854,480
b=subprocess.run(['ffmpeg','-v','error','-ss',t0,'-t',dur,'-i',path,'-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True).stdout
F=np.frombuffer(b,np.uint8).reshape(-1,H,W,3)[::step]
s=new_session('isnet-anime')
M=[]
for f in F:
    a=np.array(remove(Image.fromarray(f),session=s,only_mask=True)).astype(np.float32)/255
    M.append(a>0.15)
M=np.array(M)
# dilate masks a bit
from PIL import ImageFilter
M=np.array([np.array(Image.fromarray((m*255).astype(np.uint8)).filter(ImageFilter.MaxFilter(9)))>0 for m in M])
Fm=np.where(M[...,None],np.nan,F.astype(np.float32))
plate=np.nanmedian(Fm,axis=0)
hole=np.isnan(plate[...,0])
print('frames',len(F),'hole px',int(hole.sum()))
# fill holes by iterative neighbour averaging
p=np.nan_to_num(plate); known=~hole
for it in range(400):
    if known.all(): break
    acc=np.zeros_like(p); cnt=np.zeros(hole.shape)
    for dy,dx in ((1,0),(-1,0),(0,1),(0,-1)):
        sh=np.roll(np.roll(p,dy,0),dx,1); kn=np.roll(np.roll(known,dy,0),dx,1)
        acc+=sh*kn[...,None]; cnt+=kn
    new=(~known)&(cnt>0)
    p[new]=acc[new]/cnt[new][:,None]; known=known|new
Image.fromarray(p.clip(0,255).astype(np.uint8)).save(out)
Image.fromarray((hole*255).astype(np.uint8)).save(out.replace('.png','_hole.png'))
