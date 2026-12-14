import numpy as np
from PIL import Image
R='/tmp/claude-0/-home-user-photoshopped/a44d032e-bbd7-556a-9a3f-06a5c52efb16/scratchpad/fla/r/'
def skin(a):
    r,g,b,al=[a[...,i].astype(int) for i in range(4)]
    return (al>200)&(r>170)&(r-b>40)&(g>110)&(r>g)&(g>b)
def neck(body):
    a=np.array(body); m=a[...,3]>128; top=np.argmax(m.any(1)); 
    sk=skin(a); rows=[np.where(sk[top+k])[0] for k in range(2,30)]
    xs=np.concatenate([r for r in rows if len(r)])
    w=np.median([r.max()-r.min() for r in rows if len(r)])
    return top, xs.mean(), w
def face(f):
    a=np.array(f); sk=skin(a); H,W=sk.shape
    ys,xs=np.where(sk); 
    chin=ys.max(); # lowest skin row
    cx=xs[ys>chin-H*0.05].mean()
    fw=np.percentile(xs,98)-np.percentile(xs,2)
    return chin,cx,fw
def put(body,f,ratio=2.6,drop=0.35,dx=0.0,flip=False):
    if flip: f=f.transpose(Image.FLIP_LEFT_RIGHT)
    top,nx,nw=neck(body); chin,cx,fw=face(f)
    s=ratio*nw/fw; f2=f.resize((max(1,int(f.width*s)),max(1,int(f.height*s))),Image.LANCZOS)
    chin*=s; cx*=s
    pad=f2.height
    can=Image.new('RGBA',(body.width+2*pad,body.height+pad),(0,0,0,0))
    can.alpha_composite(body,(pad,pad))
    x=int(pad+nx-cx+dx*nw); y=int(pad+top+drop*nw-chin)
    can.alpha_composite(f2,(x,y))
    return can.crop(can.getchannel('A').getbbox())
