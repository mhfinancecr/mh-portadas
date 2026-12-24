"""De una foto a los muebles: mira, mide, acomoda, dibuja. escena(foto, tipo, estilo, carpeta) -> Lluvia o None"""
import cv2, json, math, os, subprocess, sys, numpy as np
import cuarto as Q, ojo, acomodo as A, cae
def brillo(im,C):
    "qué tan espejo es el piso: compara el piso con lo que debería reflejar"
    s=C['sitio']; lib=s.lib; b=[]; g=s.P['g']; Y=cv2.cvtColor(im,cv2.COLOR_RGB2GRAY).astype(np.float32)/255; Y=cae.lin(cv2.GaussianBlur(Y,(0,0),C['W']/260)); e=cv2.dilate(lib.astype(np.uint8),np.ones((3,3)))-lib; e=e.astype(bool)&(s.P['u']==1); j,i=np.where(e); k=np.random.default_rng(0).permutation(len(i))[:900]; W,H=C['W'],C['H']; a=[]
    for x,y in zip(g[i[k]],g[j[k]]):
        for h in(.25,.5,.8,1.1,1.5,1.9):
            (p,q),z=Q.pro(C,[(x,y,h),(x,y,-h)]); 
            if z.min()<.3 or not(0<=p[0]<W-1 and 0<=p[1]<H-1 and 0<=q[0]<W-1 and 0<=q[1]<H-1): continue
            p,q=p.astype(int),q.astype(int)
            if C['masc'][q[1],q[0]] and not C['masc'][p[1],p[0]] and abs(C['d'][p[1],p[0]]/z[0]-1)<.25: a.append((Y[p[1],p[0]],Y[q[1],q[0]],z[0]))
    if len(a)<200: return .3
    a=np.array(a); r=np.corrcoef(a[:,0],a[:,1])[0,1]; m=np.polyfit(a[:,0],a[:,1],1)[0]; return float(np.clip((r-.12)/.45,0,1)*np.clip(m/.22,.25,1.15))
def luces(im,C,det):
    W,H=C['W'],C['H']; B=C['B']; te=(C['techo'] or 2.45)-.14; L=[]
    for n,p,m,b in det:
        if n!='ceiling lamp': continue
        x,y=(b[0]+b[2])/2,(b[1]+b[3])/2; z=im[int(b[1]):int(b[3])+1,int(b[0]):int(b[2])+1]
        if z.size==0 or np.percentile(z.min(-1),92)<225: continue
        r=B@np.array([(x-W/2)/C['f'],(y-H/2)/C['f'],1])
        if r[2]<.05: continue
        k=(te-C['alto'])/r[2]; q=(r[0]*k,r[1]*k)
        if math.hypot(*q)<9 and all(math.hypot(q[0]-l['p'][0],q[1]-l['p'][1])>.7 for l in L): L.append(dict(t='foco',p=[*map(float,q),float(te)]))
    x0,x1,y0,y1=C['caja']; ar=(x1-x0)*(y1-y0); E=2.1*ar+22; v=[]
    # ventanas con luz de día
    g=im.min(-1)>222; g&=(np.abs(C['N'][...,2])<.35)|C['obj']; g&=~C['masc'].astype(bool); g[:int(H*.12)]=False; c,lab,st,ce=cv2.connectedComponentsWithStats(cv2.morphologyEx(g.astype(np.uint8),cv2.MORPH_OPEN,np.ones((7,7))))
    for i in range(1,c):
        if st[i][4]<.012*W*H: continue
        r=B@np.array([(ce[i][0]-W/2)/C['f'],(ce[i][1]-H/2)/C['f'],1]); d=np.median(C['d'][lab==i]); p=r*d+np.array([0,0,C['alto']]); d2=-p.copy(); d2[2]=-.4; d2/=np.linalg.norm(d2); p=p+d2*.25; v.append(dict(t='ventana',p=[*map(float,p)],d=[*map(float,d2)],w=1.4,h=1.3,c=(.93,.97,1.)))
    v=v[:3]; pf=1. if not v else .45
    if L: [l.update(e=E*pf/len(L)) for l in L]
    else: L=[dict(t='techo',p=[(x0+x1)/2,(y0+y1)/2,te],d=[0,0,-1],w=max(1.2,(x1-x0)*.7),h=max(1.2,(y1-y0)*.7),e=E*pf*1.1,c=(1,.98,.95))]
    [l.update(e=E*.75/len(v)) for l in v]; return L+v
def prepara(foto):
    im=cv2.cvtColor(cv2.imread(foto),cv2.COLOR_BGR2RGB); k=min(1,1280/max(im.shape[:2])); a=cv2.resize(im,None,fx=k,fy=k,interpolation=cv2.INTER_AREA); return im,a
def escena(foto,tipo,est,dr,ancho=1700,med=None):
    im,a=prepara(foto)
    if med: a,C,det=med
    else:
        C=Q.mide(a)
        if not C or C['conf']<.55: return None
        det=ojo.mira(a)
        if ojo.amueblado(det,a): return None
    s=A.Sitio(a,C,det)
    if not s.ok: return None
    T=A.acomoda(s,tipo)
    if not T: return None
    C['techo']=min(max(C['techo'] or 2.45,2.3),3.4); C['masc']=s.P['masc']; C['obj']=s.obj; C['sitio']=s; j,i=np.where(s.lib); g=s.P['g']; C['caja']=[float(g[i].min()-.05),float(g[i].max()+.05),float(min(g[j].min(),-1.2)),float(g[j].max()+.05)]
    for t in T: r=max(t['w'],t['p'])/2+.35; c=C['caja']; C['caja']=[min(c[0],t['x']-r),max(c[1],t['x']+r),min(c[2],t['y']-r),max(c[3],t['y']+r)]
    b=brillo(a,C)
    pi=np.median(a[s.P['masc']>0],0); d=dict(f=C['f'],B=C['B'].tolist(),alto=C['alto'],W=C['W'],H=C['H'],techo=C['techo'],estilo=est,puestos=T,luces=luces(a,C,det),caja=C['caja'],brillo=b,piso='#%02x%02x%02x'%tuple(int(v) for v in pi),ancho=ancho)
    os.makedirs(dr,exist_ok=True); json.dump(d,open(dr+'/escena.json','w'))
    r=subprocess.run([sys.executable,os.path.join(os.path.dirname(os.path.abspath(__file__)),'pinta3d.py'),dr+'/escena.json',dr],capture_output=True,text=True)
    if 'SOMBRAS' not in r.stdout: raise RuntimeError('pinta3d: '+(r.stderr or r.stdout)[-600:])
    print('   ',[t['n'] for t in T],'brillo %.2f'%b,'luces',[l['t'] for l in d['luces']],[x for x in r.stdout.split('\n') if x[:3] in('MUE','SOM')],flush=True); C={k:C[k] for k in('f','B','W','H','alto','d','N','masc','obj')}; return lambda:cae.Lluvia(im,C,T,dr,b)
if __name__=='__main__':
    for i,a in enumerate(sys.argv[1:]):
        f,tp,e=a.split('@'); L=escena(f,tp,int(e),'esc/%d'%i)
        if L is None: print(f,'NADA'); continue
        L=L(); o=L.fija(); n=f.split('/')[-2][-4:]+'_'+f.split('-')[-1].split('.')[0].replace('/','') if '-' in f else 'foto'; cv2.imwrite('esc/%s.jpg'%n,cv2.cvtColor(cv2.resize(o,(1280,int(1280*1920/L.W)),interpolation=cv2.INTER_AREA),cv2.COLOR_RGB2BGR)); print(n,'dur %.1f'%L.dur,'gan',L.gan.round(2),flush=True)
