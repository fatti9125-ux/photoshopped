# Cut the real characters out of the source clip frames (isnet-anime), one RGBA PNG per frame.
import sys, os, subprocess, numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage
from rembg import remove, new_session
W,H=854,480
src,ss,out,pick,ranges=sys.argv[1],sys.argv[2],sys.argv[3],sys.argv[4],sys.argv[5]
idx=set()
for r in ranges.split(','):
    a,b=map(int,r.split('-')); idx.update(range(a,b+1))
os.makedirs(out,exist_ok=True)
b=subprocess.run(['ffmpeg','-v','error','-ss',ss,'-i',src,'-frames:v',str(max(idx)+1),'-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True).stdout
F=np.frombuffer(b,np.uint8).reshape(-1,H,W,3)
np.save(os.path.join(out,'frames.npy'),F)   # raw frames kept for camera tracking
s=new_session('isnet-anime')
for i in sorted(idx):
    a=np.array(remove(Image.fromarray(F[i]),session=s,only_mask=True)).astype(np.float32)/255
    lab,n=ndimage.label(a>0.4)
    comps=[(ndimage.sum(np.ones_like(a),lab,k),ndimage.center_of_mass(a>0.4,lab,k)[1],k) for k in range(1,n+1)]
    comps=[c for c in comps if c[0]>1500]
    k = max(comps,key=lambda c:c[1])[2] if pick=='rightmost' else max(comps)[2]
    keep=ndimage.binary_dilation(lab==k,iterations=6)
    alpha=np.where(keep,a,0)
    alpha=np.array(Image.fromarray((alpha*255).astype(np.uint8)).filter(ImageFilter.MinFilter(3)))  # trim 1px halo
    rgba=np.dstack([F[i],alpha])
    Image.fromarray(rgba,'RGBA').save(os.path.join(out,f'{i:04d}.png'))
print('done',len(idx))
