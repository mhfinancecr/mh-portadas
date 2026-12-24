"""Decide dónde va cada mueble, visto desde arriba. Unidades en metros, ejes del cuarto; la cámara está en (0,0)."""
import cv2, math, numpy as np, sys, json, os
import cuarto as Q, ojo
CEL=.04; L0=9.
def planta(im,C):
    n=int(2*L0/CEL); g=(np.arange(n)+.5)*CEL-L0; X,Y=np.meshgrid(g,g); p,z=Q.pro(C,np.stack([X.ravel(),Y.ravel(),0*X.ravel()],1)); W,H=C['W'],C['H']
    ok=(z>.35)&(p[:,0]>=2)&(p[:,0]<W-2)&(p[:,1]>=2)&(p[:,1]<H-2)&(np.hypot(X.ravel(),Y.ravel())<8.5)
    m=((C['rel']<.15)&(C['nz']>.72)).astype(np.uint8); q=max(3,W//300)|1; m=cv2.morphologyEx(cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((q,q))),cv2.MORPH_OPEN,np.ones((q,q)))
    u=np.zeros(n*n,np.uint8); i=np.where(ok)[0]; pi=p[i].astype(int); u[i]=np.where(m[pi[:,1],pi[:,0]]>0,2,1)  # 0 no se ve, 1 ocupado, 2 piso libre
    u=u.reshape(n,n); lib=(u==2).astype(np.uint8); lib=cv2.morphologyEx(lib,cv2.MORPH_CLOSE,np.ones((3,3)))
    # separar otros cuartos: un paso de puerta mide menos de 1,05 m
    vis=cv2.copyMakeBorder((u!=1).astype(np.uint8),1,1,1,1,cv2.BORDER_CONSTANT,value=1)[1:-1,1:-1]; k=int(.98/CEL)|1; er=cv2.erode(cv2.morphologyEx(vis&((u!=0)|cv2.dilate(lib,np.ones((25,25)))),cv2.MORPH_CLOSE,np.ones((3,3))),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(k,k)))
    c,lab,st,_=cv2.connectedComponentsWithStats(er&lib); 
    if c<2: return None
    j=max(range(1,c),key=lambda j:st[j][4]*1.); zona=cv2.dilate((lab==j).astype(np.uint8),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(k+4,k+4))); lib=lib&zona
    return dict(u=u,lib=lib,g=g,n=n,masc=m)
def ix(v): return np.clip(((np.asarray(v)+L0)/CEL).astype(int),0,int(2*L0/CEL)-1)
class Sitio:
    def __init__(s,im,C,det=()):
        s.im,s.C=im,C; s.P=planta(im,C); s.ok=s.P is not None
        if not s.ok: return
        s.lib=s.P['lib'].astype(bool); s.occ=np.zeros_like(s.lib); s.area=s.lib.sum()*CEL**2; s.puestos=[]
        lab=cv2.cvtColor(im,cv2.COLOR_RGB2LAB).astype(np.float32); s.lab=cv2.GaussianBlur(lab,(0,0),C['W']/500); v=(np.abs(C['N'][...,2])<.25)&(C['rel']>.25); s.pared=np.median(s.lab[v][::37],0) if v.sum()>5000 else np.array([220,128,128.]); 
        L=s.lab[v][::37]; a=L[L[:,0]>np.percentile(L[:,0],45)]; s.pared=np.median(a,0) if len(a) else s.pared
        H,W=im.shape[:2]; s.obj=np.zeros((H,W),bool); s.cocinas=np.zeros((H,W),bool); cl=[]
        for n,p,m,b in det:
            if n in('ceiling lamp','rug','air conditioner'): continue
            if m.sum()>.45*H*W: continue
            s.obj|=m
            if n in('kitchen counter','kitchen cabinet','sink') or (n=='shelf' and b[3]-b[1]<.4*H): s.cocinas|=m
            if n in('door','open doorway') or (n in('shelf','wardrobe closet','refrigerator') and (b[3]-b[1])>1.5*(b[2]-b[0]) and b[1]<H*.45): # hojas de puerta: dejar libre el paso
                ys,xs=np.where(m); y1=np.percentile(ys,99); 
                if y1<H-4: q=xs[ys>y1-.03*H]; cl+=[(v,y1) for v in np.linspace(q.min(),q.max(),4)] if len(q) else []
        s.obj=cv2.dilate(s.obj.astype(np.uint8),np.ones((5,5)))>0; s.cocinas=cv2.dilate(s.cocinas.astype(np.uint8),np.ones((9,9)))>0
        # paso de puertas: donde el piso sigue hacia otro cuarto, y al pie de cada puerta
        o=((s.P['u']==2)&~s.lib).astype(np.uint8); o=cv2.morphologyEx(o,cv2.MORPH_OPEN,np.ones((5,5))); s.pasa=cv2.dilate(o,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*int(.62/CEL)+1,)*2)); X=[]
        for x,y in cl:
            r=np.array([(x-W/2)/C['f'],(y-H/2)/C['f'],1])@C['B'].T
            if r[2]<-.03: k=C['alto']/-r[2]; X.append((r[0]*k,r[1]*k)); cv2.circle(s.pasa,(int(ix(r[0]*k)),int(ix(r[1]*k))),int(.72/CEL),1,-1) if math.hypot(r[0]*k,r[1]*k)<8 else 0
        s.pasa=s.pasa>0
    def liso(s,p,d,z0,z1):
        "qué tanto parece pared lisa la franja vertical sobre el punto p (0..1); d = hacia la pared"
        zs=np.arange(z0,z1+.01,.12); q,z=Q.pro(s.C,[(p[0]+d[0]*.03,p[1]+d[1]*.03,h) for h in zs]); W,H=s.C['W'],s.C['H']; k=(z>.3)&(q[:,0]>1)&(q[:,0]<W-2)&(q[:,1]>1)&(q[:,1]<H-2)
        if k.sum()<max(2,.35*len(zs)): return None
        q=q[k].astype(int); c=s.lab[q[:,1],q[:,0]]; e=np.hypot((c[:,1]-s.pared[1]),(c[:,2]-s.pared[2]))*1.6; dl=c[:,0]-s.pared[0]; g=np.abs(s.C['d'][q[:,1],q[:,0]]/z[k]-1)<.17; return float(np.mean((e<36)&(dl>-95)&g&~s.obj[q[:,1],q[:,0]]))
    def cab(s,cx,cy,w,p,a,tol=.03,fondo=.08,occ=True,paso=True):
        "¿cabe un rectángulo w (ancho) x p (fondo) centrado en cx,cy, con el frente hacia el ángulo a?"
        fx,fy=math.cos(a),math.sin(a); lx,ly=-fy,fx; U,V=np.meshgrid(np.arange(-w/2+CEL/2,w/2,CEL),np.arange(-p/2+fondo,p/2,CEL)); X=cx+U*lx+V*fx; Y=cy+U*ly+V*fy; i,j=ix(Y),ix(X); l=s.lib[i,j]
        if l.mean()<1-tol: return False
        if paso and s.pasa[i,j].mean()>.06: return False
        return not(occ and s.occ[i,j].any())
    def marca(s,cx,cy,w,p,a,m=0.):
        fx,fy=math.cos(a),math.sin(a); c=[(cx+U*-fy+V*fx,cy+U*fx+V*fy) for U,V in((-w/2-m,-p/2-m),(w/2+m,-p/2-m),(w/2+m,p/2+m),(-w/2-m,p/2+m))]; t=s.occ.astype(np.uint8); cv2.fillPoly(t,[np.array([[ix(x),ix(y)] for x,y in c],np.int32)],1); s.occ=t.astype(bool)
    def muros(s,w,p,alto=1.,paso=.08,tol=.03):
        "lugares contra una pared: (cx,cy,ángulo del frente, liso bajo, liso alto)"
        o=[]
        for a in(0,math.pi/2,math.pi,-math.pi/2):
            fx,fy=round(math.cos(a)),round(math.sin(a)); l=s.lib
            for t in np.arange(-6,6,paso):  # t: posición a lo largo de la pared
                r=np.arange(-7,7,CEL); X=t*abs(fy)+r*fx if fx else np.full_like(r,t); Y=t+0*r if fx else r*fy; b=l[ix(Y),ix(X)]; k=np.where(b[1:]&~b[:-1])[0]
                for q in k:
                    r0=r[q+1]; cx,cy=(r0*fx+fx*p/2,t) if fx else (t,r0*fy+fy*p/2)
                    if not s.cab(cx,cy,w,p,a,tol=tol): continue
                    lx,ly=-fy,fx; bx,by=cx-fx*p/2,cy-fy*p/2; us=np.linspace(-w/2+.04,w/2-.04,max(4,int(w/.16))); e=[(bx+u*lx-.10*fx,by+u*ly-.10*fy) for u in us]; st=s.P['u'][ix([v[1] for v in e]),ix([v[0] for v in e])]
                    if (st==1).mean()<.85: continue
                    lo=[s.liso((bx+u*lx,by+u*ly),(-fx,-fy),.16,min(alto,.85)) for u in us]; hi=[s.liso((bx+u*lx,by+u*ly),(-fx,-fy),.95,1.9) for u in us]; f=lambda z:min([v for v in z if v is not None] or [.5]); g=lambda z:float(np.mean([.35 if v is None else v for v in z]))
                    o.append((cx,cy,a,(f(lo)+g(lo))/2,(f(hi)+g(hi))/2))
        return o
    def vista(s,cx,cy,w,p,a,h):
        "fracción visible dentro de la foto y tamaño en pantalla"
        fx,fy=math.cos(a),math.sin(a); pt=[(cx+U*-fy+V*fx,cy+U*fx+V*fy,z) for U in(-w/2,0,w/2) for V in(-p/2,p/2) for z in(0,h)]; q,z=Q.pro(s.C,pt); W,H=s.C['W'],s.C['H']
        if (z<.45).any(): return 0,0
        k=(q[:,0]>0)&(q[:,0]<W)&(q[:,1]>0)&(q[:,1]<H); t=(np.clip(q[:,0],0,W).max()-np.clip(q[:,0],0,W).min())*(np.clip(q[:,1],0,H).max()-np.clip(q[:,1],0,H).min())/(W*H); return k.mean(),t
    def tapa(s,cx,cy,w,p,a,h):
        "¿hay algo de la foto (por ejemplo una barra) delante del mueble?"
        fx,fy=math.cos(a),math.sin(a); pt=[(cx+U*-fy+V*fx,cy+U*fx+V*fy,zz) for U in np.linspace(-w/2,w/2,7) for V in(-p/2,p/2) for zz in np.linspace(.05,h,5)]; q,z=Q.pro(s.C,pt); W,H=s.C['W'],s.C['H']; k=(z>.3)&(q[:,0]>1)&(q[:,0]<W-2)&(q[:,1]>1)&(q[:,1]<H-2); q=q[k].astype(int)
        return float((s.C['d'][q[:,1],q[:,0]]<z[k]*.80).mean()) if len(q) else 1.
    def pon(s,n,cx,cy,w,p,a,h,m=0.,**k): s.puestos.append(dict(n=n,x=round(float(cx),3),y=round(float(cy),3),a=round(float(a),4),w=w,p=p,h=h,**k)); s.marca(cx,cy,w,p,a,m)
    def paso(s,cx,cy,w,p,a,l=.55):
        "que quede paso: el espacio libre restante sigue siendo grande y conectado"
        return True
def frente(c): return -(c[0]*math.cos(c[2])+c[1]*math.sin(c[2]))/max(.01,math.hypot(c[0],c[1]))  # 1 = de frente a la cámara
def mejor(L,f):
    L=[(f(c),c) for c in L]; L=[x for x in L if x[0] is not None]; return max(L,key=lambda x:x[0])[1] if L else None
def alfr(c,d,l=0): fx,fy=math.cos(c[2]),math.sin(c[2]); return c[0]+fx*d-fy*l,c[1]+fy*d+fx*l
def sala(s):
    for w in(2.2,1.9,1.55):
        p=.92
        def nota(c):
            v,t=s.vista(c[0],c[1],w,p,c[2],.8); r=math.hypot(c[0],c[1])
            if v<.7 or r<1.5 or c[3]<.8 or s.tapa(c[0],c[1],w,p,c[2],.6)>.3: return None
            x,y=alfr(c,1.35); 
            if not s.cab(x,y,min(w,1.6),1.6,c[2],tol=.10): return None
            return 1.2*c[3]+.6*c[4]+1.0*min(t,.16)/.16+.55*frente(c)+.5*v-.10*abs(r-3.6)+(.5 if s.cab(*alfr(c,1.35),w,1.7,c[2],tol=.03) else 0)
        c=mejor(s.muros(w,p,.8),nota)
        if c: break
    if not c: return False
    s.pon('sofa',c[0],c[1],w,p,c[2],.8); F=c
    x,y=alfr(c,1.45); aw=min(w+.4,2.5); 
    if s.cab(x,y,aw,1.6,c[2],tol=.12,occ=False): s.puestos.append(dict(n='alfombra',x=x,y=y,a=c[2],w=aw,p=1.7,h=.02))
    x,y=alfr(c,1.28); s.pon('centro',x,y,.85,.85,c[2],.42,.05)
    # TV enfrente
    for wt in(1.8,1.4):
        def nt(k):
            if abs(math.cos(k[2]-c[2])+1)>.01 or k[3]<.8 or k[4]<.8: return None
            dx,dy=k[0]-c[0],k[1]-c[1]; al=abs(-dx*math.sin(c[2])+dy*math.cos(c[2])); di=dx*math.cos(c[2])+dy*math.sin(c[2])
            if di<2.1 or al>.9 or math.hypot(k[0],k[1])<1.3 or s.vista(k[0],k[1],wt,.4,k[2],1.6)[0]<.5: return None
            return -al-.1*di
        t=mejor(s.muros(wt,.40,1.),nt)
        if t: s.pon('tv',t[0],t[1],wt,.40,t[2],1.75,.03); break
    # sillón a un lado
    for l in sorted((1,-1),key=lambda l:-math.hypot(*alfr(c,1.35,l*1.55))):
        for d,o in((1.35,1.55),(1.2,1.45),(1.5,1.7)):
            x,y=alfr(c,d,l*o); a=c[2]-l*(math.pi/2+.35) if 1 else 0; a=math.atan2(alfr(c,1.1)[1]-y,alfr(c,1.1)[0]-x)
            v,t=s.vista(x,y,.85,.85,a,.8)
            if v>.75 and math.hypot(x,y)>2.3 and s.cab(x,y,1.0,1.0,a,tol=.02): s.pon('sillon',x,y,.86,.84,a,.8,.05); l=0; break
        if l==0: break
    lado(s,F,w,'lampara',.36,1.6); comedor(s); extras(s); cuadros(s,F,w); return True
def lado(s,c,w,n,t,h):
    for l in(1,-1):
        x,y=alfr(c,-.18,l*(w/2+t/2+.08))
        if s.cab(x,y,t,t,c[2],tol=.12) and s.vista(x,y,t,t,c[2],h)[0]>.8 and math.hypot(x,y)>1.6: s.pon(n,x,y,t,t,c[2],h); return True
def comedor(s):
    al=[e for e in s.puestos if e['n']=='alfombra']; sobre=lambda x,y,w,p,a:any(abs((x-e['x'])*math.cos(e['a'])+(y-e['y'])*math.sin(e['a']))<e['p']/2+p/2+.2 and abs(-(x-e['x'])*math.sin(e['a'])+(y-e['y'])*math.cos(e['a']))<e['w']/2+p/2+.2 for e in al)
    for w,p,n in((1.5,.88,4),(1.2,.8,4),(.9,.9,2)):
        L=[]; W2,P2=w+.25,p+1.25
        for x in np.arange(-6,6,.12):
            for y in np.arange(-6,6,.12):
                r=math.hypot(x,y)
                if r<2.5 or not s.lib[ix(y),ix(x)]: continue
                for a in(0,math.pi/2):
                    if s.cab(x,y,W2,P2,a,tol=.0,fondo=0) and s.vista(x,y,W2,P2,a,.8)[0]>.9 and s.tapa(x,y,w,p,a,.7)<.1: L.append((x,y,a,r))
        def nota(c):
            q,z=Q.pro(s.C,[(c[0],c[1],.4)]); b=min([math.hypot(c[0]-e['x'],c[1]-e['y']) for e in s.puestos] or [3]); return -1.1*sobre(c[0],c[1],w,p,c[2])-1.6*solapa(s,c[0],c[1],w,p,c[2],.8,('sofa','tv'))-abs(c[3]-3.4)*.5+.5*min(b,2.6)-.4*abs(q[0][0]/s.C['W']-.5)
        c=mejor(L,nota)
        if c:
            s.pon('mesa',c[0],c[1],w,p,c[2],.76); k=0; ls=(-.22*w,.22*w) if n==4 else (0,)
            for l in ls:
                for sd in(1,-1): x,y=alfr(c,sd*(p/2+.16),l); k+=1; s.pon('silla%d'%k,x,y,.5,.5,c[2]+(math.pi if sd>0 else 0)+[.06,-.08,.05,-.04][k-1],.82)
            return True
def caja2(s,x,y,w,p,a,h):
    fx,fy=math.cos(a),math.sin(a); q,z=Q.pro(s.C,[(x+U*-fy+V*fx,y+U*fx+V*fy,k) for U in(-w/2,w/2) for V in(-p/2,p/2) for k in(0,h)]); return *q.min(0),*q.max(0)
def solapa(s,x,y,w,p,a,h,ns):
    A=caja2(s,x,y,w,p,a,h); o=0
    for e in s.puestos:
        if e['n'] in ns: B=caja2(s,e['x'],e['y'],e['w'],e['p'],e['a'],e['h']); i=max(0,min(A[2],B[2])-max(A[0],B[0]))*max(0,min(A[3],B[3])-max(A[1],B[1])); o=max(o,i/max(1,(B[2]-B[0])*(B[3]-B[1])))
    return o
def extras(s):
    L=s.muros(.45,.45,1.); f=lambda c:None if c[3]<.75 or s.vista(c[0],c[1],.45,.45,c[2],1.4)[0]<.95 or math.hypot(c[0],c[1])<1.8 or s.tapa(c[0],c[1],.45,.45,c[2],1.2)>.1 else sum(not s.cab(*alfr(c,0,l*.38),.2,.3,c[2],tol=.3) for l in(1,-1))*1.+.3*c[4]-.05*math.hypot(c[0],c[1])
    c=mejor(L,f); 
    if c: s.pon('planta',c[0],c[1],.45,.45,c[2],1.4)
def cuadros(s,c,w):
    x,y=alfr(c,-c_p(s,c)/2); us=np.linspace(-.6,.6,7); fx,fy=math.cos(c[2]),math.sin(c[2]); v=[s.liso((x-fy*u,y+fx*u),(-fx,-fy),1.15,1.85) for u in us]
    q,_=Q.pro(s.C,[(x-fy*u,y+fx*u,h) for u in np.linspace(-.6,.6,9) for h in np.linspace(1.1,1.9,9)]); q=q.astype(int); q=q[(q[:,0]>0)&(q[:,0]<s.C['W'])&(q[:,1]>0)&(q[:,1]<s.C['H'])]
    if len(q)>60 and s.lab[q[:,1],q[:,0],0].std()<13 and all(k is not None and k>.9 for k in v) and s.vista(x+fx*.02,y+fy*.02,1.3,.03,c[2],1.85)[0]>.95: s.puestos.append(dict(n='cuadros',x=x,y=y,a=c[2],w=1.2,p=.03,h=1.9,z=1.5))
def c_p(s,c): return [e for e in s.puestos if abs(e['x']-c[0])<.002 and abs(e['y']-c[1])<.002][0]['p']
def dormitorio(s,tam=((1.93,2.08),(1.62,2.08),(1.52,2.02),(1.40,1.95)),tele=True):
    for w,p in tam:
        def nota(c):
            v,t=s.vista(c[0],c[1],w,p,c[2],.6); r=math.hypot(c[0],c[1])
            if v<.55 or c[3]<.85 or s.tapa(c[0],c[1],w,p,c[2],.5)>.2: return None
            if r<1.55+.35: return None
            la=[s.cab(*alfr(c,-p/2+.3,l*(w/2+.28)),.5,.5,c[2],tol=.12) for l in(1,-1)]; pa=[s.cab(*alfr(c,.1,l*(w/2+.28)),.5,p*.7,c[2],tol=.12) for l in(1,-1)]
            if not any(pa) and w>1.1: return None
            return -1.6*max(0,.5-t*3)+1.2*c[3]+.9*c[4]+.8*v+.5*sum(la)+.4*sum(pa)+.35*frente(c)-.08*abs(r-3)
        c=mejor(s.muros(w,p,1.),nota)
        if c: break
    if not c: return False
    s.pon('cama',c[0],c[1],w,p,c[2],1.05); k=0
    for l in(1,-1):
        x,y=alfr(c,-p/2+.24,l*(w/2+.30))
        if s.cab(x,y,.46,.42,c[2],tol=.10) and s.vista(x,y,.46,.42,c[2],1.)[0]>.6: k+=1; s.pon('mesita%d'%k,x,y,.46,.42,c[2],1.)
    x,y=alfr(c,.45); 
    if s.cab(x,y,w+.7,1.3,c[2],tol=.25,occ=False): s.puestos.append(dict(n='alfombra',x=x,y=y,a=c[2],w=w+.9,p=1.5,h=.02))
    cuadros(s,c,w)
    if tele: # tele frente a la cama
        for wt in(1.4,1.1):
            t=mejor(s.muros(wt,.40,1.),lambda k:None if abs(math.cos(k[2]-c[2])+1)>.01 or k[3]<.8 or k[4]<.8 or abs(-(k[0]-c[0])*math.sin(c[2])+(k[1]-c[1])*math.cos(c[2]))>.7 or math.hypot(k[0],k[1])<1.3 or s.vista(k[0],k[1],wt,.4,k[2],1.6)[0]<.5 else k[3])
            if t: s.pon('tv',t[0],t[1],wt,.40,t[2],1.75,.03); break
    else: escritorio(s,((1.0,),))
    extras(s); return True
def oficina(s):
    if not escritorio(s,((1.4,),(1.2,),(1.0,))): return False
    e=s.puestos[0]; c=(e['x'],e['y'],e['a']); cuadros(s,c,e['w'])
    for w in(.9,.7):
        def nt(k):
            v,t=s.vista(k[0],k[1],w,.32,k[2],1.8)
            if v<.75 or k[3]<.85 or k[4]<.8 or math.hypot(k[0],k[1])<1.7 or s.tapa(k[0],k[1],w,.32,k[2],1.5)>.1: return None
            return k[3]+.4*frente(k)-.25*abs(math.hypot(k[0]-c[0],k[1]-c[1])-1.6)
        k=mejor(s.muros(w,.32,1.),nt)
        if k: s.pon('librero',k[0],k[1],w,.32,k[2],1.8); break
    x,y=alfr(c,.95)
    if s.cab(x,y,1.8,1.2,c[2],tol=.2,occ=False): s.puestos.append(dict(n='alfombra',x=x,y=y,a=c[2],w=2.0,p=1.4,h=.02))
    L=[]
    for x in np.arange(-5,5,.15):
        for y in np.arange(-5,5,.15):
            if math.hypot(x,y)>2.1 and s.lib[ix(y),ix(x)]:
                a=math.atan2(c[1]-y,c[0]-x); 
                if s.cab(x,y,1.,1.,a,tol=0) and s.vista(x,y,.86,.84,a,.8)[0]>.9 and math.hypot(x-c[0],y-c[1])>1.5: L.append((x,y,a))
    k=mejor(L,lambda k:-sum(s.cab(k[0]+q*.75,k[1]+z*.75,.2,.2,0,tol=.5) for q,z in((1,0),(-1,0),(0,1),(0,-1)))-.6*solapa(s,k[0],k[1],.86,.84,k[2],.8,('escritorio',)))
    if k: s.pon('sillon',k[0],k[1],.86,.84,math.atan2(-k[1],-k[0])*.5+k[2]*.5 if abs(math.atan2(-k[1],-k[0])-k[2])<2 else k[2],.8)
    extras(s); return True
def escritorio(s,ws=((1.2,),(1.0,))):
    for (w,) in ws:
        def nota(k):
            if k[3]<.85 or s.vista(k[0],k[1],w,.55,k[2],.75)[0]<.8 or math.hypot(k[0],k[1])<1.8 or not s.cab(*alfr(k,.62),.6,.6,k[2],tol=.02) or s.tapa(k[0],k[1],w,.55,k[2],.7)>.1: return None
            return k[3]+.4*k[4]+.3*frente(k)
        k=mejor(s.muros(w,.55,.8),nota)
        if k: s.pon('escritorio',k[0],k[1],w,.55,k[2],.76); x,y=alfr(k,.52,.08); s.pon('sillae',x,y,.55,.55,k[2]+math.pi+.2,.85); return True
def cocina(s,refri=True):
    hecho=False
    for n,w,p,h in(('refri',.74,.72,1.78),('estufa',.60,.62,.92)):
        def nota(k):
            r=math.hypot(k[0],k[1]); v,t=s.vista(k[0],k[1],w,p,k[2],h*.8)
            if v<.72 or r<1.25 or k[3]<(.85 if n=='refri' else .6) or (n=='refri' and k[4]<.85) or s.tapa(k[0],k[1],w,p,k[2],h*.7)>.25: return None
            ve=0
            for l in(1,-1): # ¿hay un mueble de cocina pegado al lado?
                x,y=alfr(k,-p/2+.25,l*(w/2+.14)); u=s.P['u'][ix(y),ix(x)]
                if u==1: ve+=1
            if n=='estufa' and not ve: return None
            return ve*1.2+.5*frente(k)-.15*r
        k=mejor(s.muros(w,p,h,.04,.10),nota)
        if k: s.pon(n,k[0],k[1],w,p,k[2],h); hecho=True
    return hecho
def acomoda(s,tipo):
    if not s.ok: return []
    if tipo=='cuarto': r=dormitorio(s)
    elif tipo=='individual': r=dormitorio(s,((1.02,1.98),),False)
    elif tipo=='oficina': r=oficina(s)
    elif tipo=='cocina': r=cocina(s)
    else: r=sala(s)
    return s.puestos if r else []
def pinta(im,s,T):
    o=im.copy(); col=dict(sofa=(230,60,60),cama=(230,60,60),tv=(60,60,230),centro=(240,160,0),sillon=(200,0,200),mesa=(0,150,150),planta=(0,160,0),refri=(0,120,255),estufa=(255,120,0))
    for e in T:
        fx,fy=math.cos(e['a']),math.sin(e['a']); b=[(e['x']+U*-fy+V*fx,e['y']+U*fx+V*fy) for U,V in((-e['w']/2,-e['p']/2),(e['w']/2,-e['p']/2),(e['w']/2,e['p']/2),(-e['w']/2,e['p']/2))]; q,z=Q.pro(s.C,[(*v,h) for h in(e.get('z',0),e['h']) for v in b]); 
        if (z<.2).any(): continue
        c=col.get(e['n'],(120,120,120)); q=q.astype(int); g=max(2,s.C['W']//500)
        for i in range(4):
            for a,b2 in((i,(i+1)%4),(i+4,(i+1)%4+4),(i,i+4)): cv2.line(o,tuple(map(int,q[a])),tuple(map(int,q[b2])),c,g*(2 if a==2 and b2==3 else 1))
        cv2.putText(o,e['n'],tuple(map(int,q[4:].mean(0))),0,s.C['W']/1400,c,g)
    return o
def arriba(s,T,t=600):
    u=s.P['u']; o=np.zeros((*u.shape,3),np.uint8); o[u==1]=(90,90,90); o[u==2]=(200,200,160); o[s.lib]=(160,230,160); o[s.lib&s.pasa]=(240,200,120); 
    for e in T:
        fx,fy=math.cos(e['a']),math.sin(e['a']); b=np.array([[ix(e['x']+U*-fy+V*fx),ix(e['y']+U*fx+V*fy)] for U,V in((-e['w']/2,-e['p']/2),(e['w']/2,-e['p']/2),(e['w']/2,e['p']/2),(-e['w']/2,e['p']/2))],np.int32); cv2.polylines(o,[b],True,(220,30,30),2)
    c=len(u)//2; cv2.circle(o,(c,c),5,(0,0,255),-1); k=int(6.5/CEL); return cv2.resize(o[c-k:c+k,c-k:c+k][::-1],(t,t))
if __name__=='__main__':
    import time,subprocess
    H=[]
    for a in sys.argv[1:]:
        f,tp=a.rsplit('@',1); t=time.time(); im=cv2.cvtColor(cv2.imread(f),cv2.COLOR_BGR2RGB); k=min(1,1280/im.shape[1]); im=cv2.resize(im,None,fx=k,fy=k,interpolation=cv2.INTER_AREA); C=Q.mide(im); D=ojo.mira(im); n=f.split('/')[-2][-4:]+' '+f.split('-')[-1]
        if not C: print(n,'nada'); continue
        s=Sitio(im,C,D); T=acomoda(s,tp); print(n,tp,'area %.1f'%(s.area if s.ok else 0),[e['n'] for e in T],round(time.time()-t,1),flush=True)
        o=cv2.resize(pinta(im,s,T),(800,600)); b=arriba(s,T,230) if s.ok else None
        if b is not None: o[:230,570:]=b
        H.append(cv2.cvtColor(o,cv2.COLOR_RGB2BGR))
    H+=[np.zeros_like(H[0])]*(-len(H)%3); cv2.imwrite('aco.jpg',np.vstack([np.hstack(H[i:i+3]) for i in range(0,len(H),3)]))
