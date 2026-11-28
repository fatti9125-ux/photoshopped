# Estimate src = s*ref + b (uniform zoom + shift) between two frames, ignoring character pixels.
import numpy as np
from scipy import ndimage, signal
def gray(rgb): return rgb[...,:3].astype(np.float32).mean(-1)
def grad(g): return np.hypot(ndimage.sobel(g,0),ndimage.sobel(g,1))
def estimate(src, src_mask, ref, ref_mask, s_lo, s_hi, red=0.25, steps=None):
    """src/ref: HxWx3 uint8; masks: True where character (ignored). Returns s,bx,by in full-res pixels."""
    gs=ndimage.zoom(gray(src),red,order=1); gr=ndimage.zoom(gray(ref),red,order=1)
    ms=ndimage.zoom(src_mask.astype(np.float32),red,order=1)>0.05
    mr=ndimage.zoom(ref_mask.astype(np.float32),red,order=1)>0.05
    Gs=grad(gs); Gs[ms]=0; Gs-=Gs[~ms].mean(); Gs[ms]=0
    best=None
    def trial(s):
        R=ndimage.zoom(gr,s,order=1); Rm=ndimage.zoom(mr.astype(np.float32),s,order=0)>0.5
        GR=grad(R); GR[Rm]=0; GR-=GR[~Rm].mean(); GR[Rm]=0
        cc=signal.fftconvolve(Gs,GR[::-1,::-1],mode='full')
        py,px=np.unravel_index(np.argmax(cc),cc.shape)
        bx,by=px-(GR.shape[1]-1),py-(GR.shape[0]-1)
        # masked SAD at this alignment
        H,W=gs.shape; yy,xx=np.mgrid[0:H,0:W]
        rx=(xx-bx); ry=(yy-by); ok=(rx>=0)&(ry>=0)&(rx<R.shape[1])&(ry<R.shape[0])&~ms
        rxc=np.clip(rx,0,R.shape[1]-1); ryc=np.clip(ry,0,R.shape[0]-1)
        ok&=~Rm[ryc,rxc]
        if ok.sum()<500: return (1e9,s,bx,by)
        err=np.abs(gs[ok]-R[ryc,rxc][ok]).mean()
        return (err,s,bx,by)
    cands=np.linspace(s_lo,s_hi,steps or max(3,int((s_hi-s_lo)/0.01)+1))
    res=[trial(s) for s in cands]; best=min(res)
    d=(cands[1]-cands[0]) if len(cands)>1 else 0.01
    for s in np.linspace(best[1]-d,best[1]+d,9): res.append(trial(s))
    best=min(res)
    err,s,bx,by=best
    return dict(s=float(s),bx=float(bx/red),by=float(by/red),err=float(err))
