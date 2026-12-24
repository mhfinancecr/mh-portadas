"""Pone los muebles sobre la foto real y arma la caída, cuadro por cuadro (1080x1920)."""
import numpy as np, cv2, os, math, OpenEXR
import cuarto as Q
lin=lambda u:np.where(u<=.04045,u/12.92,((u+.055)/1.055)**2.4).astype(np.float32); srgb=lambda l:np.where(l<=.0031308,l*12.92,1.055*np.clip(l,1e-6,None)**(1/2.4)-.055)
ALTO=1580  # la foto va arriba; debajo queda el degradado azul con los textos, así no tapan los muebles
ATRAS=['cortinas','cuadros','alfombra']
def exr(p):
    d=OpenEXR.File(p).channels(); k=list(d)[0]; return d[k].pixels.astype(np.float32) if k in('RGBA','RGB') else np.stack([d[c].pixels for c in 'RGBA' if c in d],-1).astype(np.float32)
def recorta(a):
    y,x=np.where(a[...,3]>.003)
    if len(y)<20: return None
    s=(slice(y.min(),y.max()+1),slice(x.min(),x.max()+1)); return a[s].copy(),int(x.min()),int(y.min())
ea=lambda u:(lambda v:v*v*v*(v*(6*v-15)+10))(min(1,max(0,u)))
def abajo(u):
    "completa el cuadro hacia abajo con el piso reflejado y desenfocado"
    h=u.shape[0]; f=1920-h; b=cv2.resize(cv2.GaussianBlur(cv2.resize(u[h-f:][::-1],(108,f//10)),(0,0),4),(1080,f),interpolation=cv2.INTER_CUBIC).astype(np.float32); n=70; o=np.vstack([u,b.clip(0,255).astype(np.uint8)]); k=np.linspace(0,1,n)[:,None,None]; o[h-n:h]=(u[h-n:]*(1-k)+b[:1]*k).astype(np.uint8); return o
class Lluvia:
    def __init__(s,im,C,T,dr,brillo,vacio=1.8):
        "im: foto RGB; C: medidas (a la escala de im0); T: muebles; dr: capas"
        W0,H0=C['W'],C['H']; e=max(ALTO/H0,1160/W0); s.W,s.H=round(W0*e),round(H0*e); W,H=s.W,s.H; s.C=dict(C,f=C['f']*e,W=W,H=H); s.T=T; s.n=[t['n'] for t in T]; s.y0=max(0,(H-1920)//2); s.h=min(H,1920)
        s.F=lin(cv2.resize(im,(W,H),interpolation=cv2.INTER_CUBIC if e>im.shape[1]/W0 else cv2.INTER_AREA).clip(0,255)/255.); z=lambda a,i=cv2.INTER_LINEAR:cv2.resize(a.astype(np.float32),(W,H),interpolation=i)
        d=z(C['d']); piso=z(cv2.GaussianBlur(C['masc'].astype(np.float32),(0,0),1.)); s.piso=piso
        yy,xx=np.mgrid[0:H,0:W].astype(np.float32); r=np.stack([(xx-W/2)/s.C['f'],(yy-H/2)/s.C['f'],np.ones_like(xx)],-1); rz=r@C['B'][2].astype(np.float32); ct=np.clip(-rz/np.linalg.norm(r,axis=-1),0,1); s.FR=(.05+.95*(1-ct)**5)*piso*brillo; del r,rz,ct
        S0=exr(dr+'/s_.exr'); h,w=S0.shape[:2]; f0=cv2.resize(s.F,(w,h),interpolation=cv2.INTER_AREA); nz=np.abs(cv2.resize(C['N'][...,2],(w,h)))<.25; ob=cv2.resize(C['obj'].astype(np.float32),(w,h))<.1; k=nz&ob&(f0.max(-1)>.12)&(f0.max(-1)<.97); g=np.array([np.median(f0[k][:,c]/np.maximum(S0[k][:,c],.02)) for c in range(3)]) if k.sum()>300 else np.ones(3); L=g.mean(); s.gan=np.clip((L**.9)*(g/L)**.6,.25,2.2).astype(np.float32)
        s.O={};s.R={};s.S={}; g0=S0[...,:3].mean(-1)
        for t in T:
            n=t['n']; p=f'{dr}/o_{n}.exr'
            if not os.path.exists(p): continue
            a=cv2.resize(exr(p),(W,H),interpolation=cv2.INTER_CUBIC); np.clip(a,0,None,out=a); a[...,3]=a[...,3].clip(0,1); a[...,:3]*=s.gan; b=a[...,:3]; np.copyto(b,.55+.40*(1-np.exp(-(b-.55)/.40)),where=b>.55)  # los blancos no se queman
            q=Q.pro(s.C,[(t['x']+U*t['w']/2,t['y']+V*t['p']/2,h) for U in(-1,0,1) for V in(-1,0,1) for h in(.1,t['h'])])[1]; tapa=(d<q.min()*.86)&(piso<.3)  # algo de la foto está delante
            if n not in ATRAS and tapa.mean()>.001: a*=(1-cv2.GaussianBlur(tapa.astype(np.float32),(0,0),1.5))[...,None]
            c=recorta(a); 
            if c is None: continue
            s.O[n]=c; p=f'{dr}/r_{n}.exr'
            if os.path.exists(p): b=cv2.GaussianBlur(cv2.resize(cv2.flip(exr(p),0),(W,H)),(0,0),2.4); b[...,:3]*=s.gan; b=recorta(b); s.R.update({n:b} if b else {})
            so=exr(f'{dr}/s_{n}.exr')[...,:3].mean(-1); u=np.where(so>0,(so+.004)/(g0+.004),1).clip(.15,1.2); s.S[n]=z(cv2.GaussianBlur(u.astype(np.float32),(0,0),.8),cv2.INTER_CUBIC)
        # las sombras no caen sobre lo que está delante (barras, muebles de cocina)
        s.n=[n for n in s.n if n in s.O]; s.T=[t for t in T if t['n'] in s.O]; s.Z={t['n']:Q.pro(s.C,(t['x'],t['y'],.3))[1][0] for t in s.T}
        zz=np.array([s.Z[n] for n in s.n]); fr=cv2.GaussianBlur(((d<zz.min()*.7)&(piso<.3)).astype(np.float32),(0,0),2) if len(zz) else 0
        for n in s.S: s.S[n]=1+(s.S[n]-1)*(1-fr)
        s.orden=sorted(s.n,key=lambda n:(n not in ATRAS,ATRAS.index(n) if n in ATRAS else -s.Z[n]))
        lu=max([float(np.percentile(a[...,:3].max(-1)[a[...,3]>.5],97)) for a,_,_ in s.O.values() if (a[...,3]>.5).sum()>50] or [0])  # lo más claro de cada mueble: una refri negra es normal; todo negro es que faltó luz
        if lu<.03: raise RuntimeError('muebles sin luz %.3f'%lu)
        s.tiempos(vacio)
    def centro(s,n): a,x,y=s.O[n]; return x+a.shape[1]/2
    def tiempos(s,v):
        "vacía con paneo → caen mientras la cámara vuelve → pausa"
        W=s.W; s.lib=max(0,W-1080); xs=[s.centro(n) for n in s.n]; m=np.array([s.O[n][0].shape[1]*s.O[n][0].shape[0] for n in s.n],float); cx=[np.clip(x-540,0,s.lib) for x in xs]
        gr=[n for n in s.n if n in('sofa','cama','refri','tv','mesa','estufa')]; gx=[np.clip(s.centro(n)-540,0,s.lib) for n in gr] or cx or [s.lib/2]; pr=gx[0]; s.a=float(np.clip(min(gx)-20,0,s.lib)); s.b=float(np.clip(max(gx)+20,0,s.lib))
        if s.b-s.a<160: c=(s.a+s.b)/2; s.a,s.b=max(0,c-90),min(s.lib,c+90)
        # el paneo vacío recorre todo el cuarto y termina donde caen los primeros muebles
        if abs(pr-s.a)<=abs(pr-s.b): s.ini,s.fin=s.a,s.b
        else: s.ini,s.fin=s.b,s.a
        s.v=v; far=0. if s.ini>s.lib/2 else float(s.lib); s.x0=far if abs(far-s.ini)>250 else (s.lib-far)
        def cu(n): # momento en que la cámara la ve en la vuelta
            u=0 if s.fin==s.ini else (np.clip(s.centro(n)-540,0,s.lib)-s.ini)/(s.fin-s.ini); return float(np.clip(u,0,1))
        pes=lambda n:{'alfombra':0,'cuadros':3}.get(n,1); q=sorted(s.n,key=lambda n:(round(cu(n)*2.2)/2.2,pes(n),-m[s.n.index(n)])); k=len(q); tr=min(3.0,.55+.2*k); s.CAE={}
        for i,n in enumerate(q): s.CAE[n]=v+max(.02,tr*(i/max(1,k-1)) if k>1 else .1)
        s.tr=tr; s.DC=.42; s.dur=v+tr+s.DC+1.55
    def camx(s,t):
        if t<s.v: return s.x0+(s.ini-s.x0)*ea(.06+.94*(t/s.v)) if s.v else s.ini
        return s.ini+(s.fin-s.ini)*ea((t-s.v-.35)/(s.tr+.55))
    def alto(s,n,t):
        u=t-s.CAE[n]
        if u<0: return None
        if u<s.DC: return 3.3*(1-(u/s.DC)**2)
        if n in ATRAS: return 0.
        u-=s.DC
        for d,h in((.16,.075),(.09,.018)):
            if u<d: return h*4*(u/d)*(1-u/d)
            u-=d
        return 0.
    def des(s,n,h):
        t=s.T[s.n.index(n)]; q=Q.pro(s.C,[(t['x'],t['y'],0),(t['x'],t['y'],h)])[0]; return q[1]-q[0]
    def pega(s,I,sp,dx,dy,x0,v=None):
        a,x,y=sp; x=int(round(x+dx-x0)); y=int(round(y+dy-s.y0)); h,w=a.shape[:2]; X0,Y0=max(0,x),max(0,y); X1,Y1=min(1080,x+w),min(s.h,y+h)
        if X1<=X0 or Y1<=Y0: return
        q=a[Y0-y:Y1-y,X0-x:X1-x]; t=I[Y0:Y1,X0:X1]; al=q[...,3:]
        if v is not None: k=s.FR[Y0+s.y0:Y1+s.y0,X0+x0:X1+x0,None]*v; t*=1-al*np.minimum(k*1.35,.38); t+=k*.85*q[...,:3]
        else: t*=1-al; t+=q[...,:3]
    def cuadro(s,t,crudo=False):
        x0=int(round(np.clip(s.camx(t),0,s.lib))); w=(slice(s.y0,s.y0+s.h),slice(x0,x0+1080)); I=s.F[w].copy(); SH=np.ones((s.h,1080),np.float32); al={n:s.alto(n,t) for n in s.n}
        for n in s.n:
            if al[n] is None: continue
            k=max(0,1-al[n]/1.4)**2
            if k>0: SH*=1+(s.S[n][w]-1)*k
        I*=SH[...,None]
        for n in s.orden:
            if n in s.R and al[n] is not None and al[n]<1.5: d=s.des(n,-al[n]); s.pega(I,s.R[n],*d,x0,1-al[n]/1.5)
        for n in s.orden:
            h=al[n]
            if h is None: continue
            sp=s.O[n]
            if n=='alfombra' and h==0:
                a,x,y=sp; q=(SH/np.where(s.S[n][w]>0,s.S[n][w],1)); a=a.copy(); X0,X1,Y0,Y1=max(x,x0),min(x+a.shape[1],x0+1080),max(y,s.y0),min(y+a.shape[0],s.y0+s.h)
                if X1>X0 and Y1>Y0: a[Y0-y:Y1-y,X0-x:X1-x,:3]*=q[Y0-s.y0:Y1-s.y0,X0-x0:X1-x0,None]
                sp=(a,x,y)
            dx,dy=s.des(n,h)
            if h>.12:
                L=int(min(160,abs(dy-s.des(n,s.alto(n,t-.016) or h)[1])))
                if L>2: a=cv2.blur(cv2.copyMakeBorder(sp[0],L,L,0,0,cv2.BORDER_CONSTANT,value=0),(1,L)); sp=(a,sp[1],sp[2]-L-L//2)
            s.pega(I,sp,dx,dy,x0)
        u=(np.clip(srgb(I),0,1)*255+.5).astype(np.uint8); return u if crudo or s.h>=1920 else abajo(u)
    def fija(s):
        "foto completa ya amueblada, para revisar"
        g,s_=s.lib,s.y0; I=[]; 
        for x in range(0,s.W,1080): x=min(x,s.lib); f=s.camx; s.camx=lambda t,x=x:x; I.append((x,s.cuadro(999,True))); s.camx=f
        o=np.zeros((s.h,s.W,3),np.uint8); [o.__setitem__((slice(None),slice(x,x+1080)),i) for x,i in I]; return o
