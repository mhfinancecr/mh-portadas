"""Mide un cuarto a partir de una sola foto: cámara, piso, paredes y espacio libre visto desde arriba (metros)."""
import cv2, json, math, os, sys, numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as T
MOD=os.environ.get('MODELOS',os.path.join(os.path.dirname(os.path.abspath(__file__)),'m'))
_g=_d=None
def geo(im):
    global _g
    import torch
    from geocalib import GeoCalib
    if _g is None: torch.manual_seed(0); _g=GeoCalib()
    r=_g.calibrate(torch.tensor(im).permute(2,0,1).float()/255); return float(r['camera'].f[0][1]),r['gravity'].vec3d[0].detach().numpy().astype(float)
def prof(im):
    global _d
    import onnxruntime as ort
    if _d is None: o=ort.SessionOptions(); o.log_severity_level=3; _d=ort.InferenceSession(os.path.join(MOD,'depth.onnx'),o,providers=['CPUExecutionProvider'])
    h,w=im.shape[:2]; q=770/max(h,w); W,H=[max(14,round(v*q/14)*14) for v in(w,h)]; x=(cv2.resize(im,(W,H),interpolation=cv2.INTER_CUBIC)/255.-[.485,.456,.406])/[.229,.224,.225]
    y=_d.run(None,{_d.get_inputs()[0].name:x.transpose(2,0,1)[None].astype(np.float32)})[0].squeeze(); return cv2.resize(y,(w,h),interpolation=cv2.INTER_LINEAR)
def lineas(im,mn):
    g=cv2.GaussianBlur(cv2.cvtColor(im,cv2.COLOR_RGB2GRAY),(0,0),1); l=cv2.createLineSegmentDetector(cv2.LSD_REFINE_STD).detect(g)[0].reshape(-1,4); n=np.hypot(l[:,2]-l[:,0],l[:,3]-l[:,1]); return l[n>mn],n[n>mn]
def camara(im):
    H,W=im.shape[:2]; f,up=geo(im)  # up en cámara (x der, y abajo, z adelante)
    up=up/np.linalg.norm(up); L,n=lineas(im,.035*W); p=L[:,:2]; q=L[:,2:]; m=(p+q)/2; dr=(q-p)/n[:,None]; c=np.array([W/2,H/2])
    def ejes(up,yaw):
        a=np.cross([0,0,1.],up); a/=np.linalg.norm(a); b=np.cross(up,a); b/=np.linalg.norm(b)  # a: derecha; b: hacia adelante
        if b[2]<0: b=-b
        x=math.cos(yaw)*a+math.sin(yaw)*b; y=-math.sin(yaw)*a+math.cos(yaw)*b; return x,y,up
    def desv(d,f,mm=m,dd=dr):
        v=np.stack([f*d[0]+c[0]*d[2]-mm[:,0]*d[2],f*d[1]+c[1]*d[2]-mm[:,1]*d[2]],1); v/=np.linalg.norm(v,axis=1,keepdims=True)+1e-9; return np.abs(v[:,0]*dd[:,1]-v[:,1]*dd[:,0])
    s0=math.sin(math.radians(1.6)); mej=(0,0,f)
    for ff in(f*.88,f*.94,f,f*1.06,f*1.13):
        zz=desv(up,ff)<s0*1.5
        for a in np.arange(-45,45,.5):
            x,y,_=ejes(up,math.radians(a)); e=np.minimum(desv(x,ff),desv(y,ff)); v=(n*np.exp(-(e/s0)**2)*~zz).sum()*(1-.25*abs(math.log(ff/f)))
            if v>mej[0]: mej=(v,math.radians(a),ff)
    _,yaw,f1=mej; x,y,z=ejes(up,yaw); B=np.stack([x,y,z]); por=mej[0]/n.sum()
    for lim in(3.,1.8,1.1):
        E=np.stack([desv(d,f1) for d in B]); k=E.argmin(0); ok=E.min(0)<math.sin(math.radians(lim))
        def res(v):
            R=T.from_rotvec(v[:3]).as_matrix(); ff=f1*math.exp(v[3]); o=np.concatenate([desv(R@B[i],ff,m[ok&(k==i)],dr[ok&(k==i)])*np.sqrt(n[ok&(k==i)]) for i in range(3)]); return np.concatenate([o,[v[3]*.35]])
        s=least_squares(res,[0,0,0,0],loss='soft_l1',f_scale=.15); R=T.from_rotvec(s.x[:3]).as_matrix(); B=B@R.T; f1*=math.exp(s.x[3])
    E=np.stack([desv(d,f1) for d in B]); ok=E.min(0)<math.sin(math.radians(1.1)); k=E.argmin(0)
    return dict(f=f1,B=B,W=W,H=H,f0=f,conf=float((n*ok).sum()/n.sum()),nl=[int((ok&(k==i)).sum()) for i in range(3)],L=L[ok],K=k[ok])
def mide(im,ver=None):
    C=camara(im); H,W=im.shape[:2]; f=C['f']; B=C['B']; d=prof(im)
    yy,xx=np.mgrid[0:H,0:W].astype(np.float32); ray=np.stack([(xx-W/2)/f,(yy-H/2)/f,np.ones_like(xx)],-1); rw=ray@B.T.astype(np.float32)  # rayo en ejes del cuarto (x,y,z arriba)
    q=max(1,W//640); D=cv2.GaussianBlur(d[::q,::q],(0,0),1.5); P=rw[::q,::q]*D[...,None]
    gx=np.gradient(P,axis=1); gy=np.gradient(P,axis=0); N=np.cross(gx,gy); N/=np.linalg.norm(N,axis=-1,keepdims=True)+1e-9
    if N[-20:,:,2].mean()<0: N=-N
    dn=(N[...,2]>.93)&(rw[::q,::q][...,2]<-.05); alt=-P[...,2]; h,e=np.histogram(alt[dn],bins=np.arange(.3,4,.04)); h=np.convolve(h,[1,2,3,2,1],'same'); 
    if h.max()<200: return None
    hf=e[h.argmax()]+.02; hf=np.median(alt[dn&(abs(alt-hf)<.15)])
    cu=(N[...,2]<-.9)&(rw[::q,::q][...,2]>.08); hc=np.median(P[...,2][cu]) if cu.sum()>1500 else None
    esc=2.45/(hf+hc) if hc and 1.5<hf+hc<4.2 else 1.4/hf; esc=min(max(esc,1.05/hf),1.75/hf); C.update(alto=float(hf*esc),techo=float((hf+hc)*esc) if hc else None,esc=float(esc))
    t=np.where(rw[...,2]<-.02,hf/np.maximum(-rw[...,2],1e-3),1e3); rel=np.abs(np.log(np.maximum(d,.05)/t)); NN=cv2.resize(N.astype(np.float32),(W,H),interpolation=cv2.INTER_LINEAR)[...,2]
    C.update(rw=rw,d=d*esc,t=t*esc,rel=rel,nz=NN,N=cv2.resize(N.astype(np.float32),(W,H)))
    return C
def pro(C,X):
    X=np.atleast_2d(np.array(X,float)); c=(X-[0,0,C['alto']])@C['B']; return np.stack([c[:,0]/c[:,2]*C['f']+C['W']/2,c[:,1]/c[:,2]*C['f']+C['H']/2],1),c[:,2]
def dibuja(im,C,cel=.6):
    o=im.copy(); 
    for k in np.arange(-9,9.1,cel):
        for a,b in(((k,.3),(k,9)),((-9,k),(9,k))):
            pts=[pro(C,(*(np.array(a)*(1-u)+np.array(b)*u),0)) for u in np.linspace(0,1,40)]; pts=[tuple(p[0].astype(int)) if z[0]>.3 else None for p,z in pts]
            for u,v in zip(pts,pts[1:]):
                if u and v and max(map(abs,u+v))<20000: cv2.line(o,tuple(map(int,u)),tuple(map(int,v)),(255,0,0),max(1,C['W']//700))
    return o
if __name__=='__main__':
    H=[]
    for f in sys.argv[1:]:
        im=cv2.cvtColor(cv2.imread(f),cv2.COLOR_BGR2RGB); C=mide(im); n=f.split('/')[-2][-4:]+' '+f.split('-')[-1]
        if C is None: print(n,'sin piso'); continue
        print(n,'f/W %.2f (geo %.2f) conf %.2f lineas %s alto %.2f techo %s esc %.2f'%(C['f']/C['W'],C['f0']/C['W'],C['conf'],C['nl'],C['alto'],C['techo'],C['esc'])); m=(C['rel']<.13)&(C['nz']>.8); o=dibuja(im,C); o[m]=(o[m]*.65+np.array([0,200,80])*.35).astype(np.uint8); H.append(cv2.resize(cv2.cvtColor(o,cv2.COLOR_RGB2BGR),(800,600)))
    H+=[np.zeros_like(H[0])]*(-len(H)%3); cv2.imwrite('cua.jpg',np.vstack([np.hstack(H[i:i+3]) for i in range(0,len(H),3)]))
