#!/usr/bin/env python3
"""Lluvia de muebles: en las propiedades vacías, amuebla de forma virtual la mejor foto de sala, cuarto y cocina, y deja la secuencia de imágenes del video.

Todo se calcula aquí (sin servicios pagados): reconoce el cuarto, mide la perspectiva con la propia foto, acomoda y dibuja muebles propios sobre la FOTO REAL, que no se modifica.
  muebles.py REPO_FICHAS [--local] [--solo SLUG] [--probar CARPETA]   (--probar: solo saca las fotos amuebladas para revisarlas)
Escribe slug/video/muebles.mp4 (solo las imágenes, sin textos ni música) + muebles.json {v,k,t,est,fotos,clips}; video.py lo usa como si fuera un recorrido.
Esto es solo una MUESTRA (slug/video/muestra-N.jpg y muebles.mp4): el video de la página no cambia hasta que Mario la aprueba en MH Portadas.
muebles.json de la raíz (lo escribe MH Portadas): {v:1,items:{slug:{si,est,no,ok}}}. si=true y ok=clave de la muestra → aprobada; si=false → no la quiere; est = estilo (0 = va rotando); no = números de fotos que no se amueblan."""
import cv2, gc, glob, hashlib, json, math, os, re, shutil, subprocess, sys, tempfile, time, numpy as np
AQ=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,AQ)
REPO=os.path.abspath(sys.argv[1]); LOCAL='--local' in sys.argv; SOLO=sys.argv[sys.argv.index('--solo')+1] if '--solo' in sys.argv else ''; SOLO,_,EST=SOLO.partition('@'); PROB=sys.argv[sys.argv.index('--probar')+1] if '--probar' in sys.argv else ''
FPS=30; INI=.2; SEG=3.3; FX=1.1; CL=['sala','cuarto','cocina','amueblado','bano','lavado','exterior','otro']
exec(open(os.path.join(AQ,'comun.py'),encoding='utf8').read())
MED={}; DEN=[]  # DEN: qué tan seguro es que la foto sea bajo techo
_c=None
def clases(fs):
    global _c; DEN.clear()
    import torch, open_clip
    from PIL import Image
    if _c is None:
        import cuarto as Q; m,_,pp=open_clip.create_model_and_transforms('ViT-B-16',pretrained=os.path.join(Q.MOD,'clip.pt'),weights_only=False); m.eval(); _c=(m,pp,np.load(os.path.join(AQ,'textos.npz')),np.load(os.path.join(AQ,'dentro.npz')))
    m,pp,T,D=_c; o=[]
    with torch.no_grad():
        for f in fs: e=m.encode_image(pp(Image.open(f).convert('RGB'))[None])[0].numpy(); e/=np.linalg.norm(e); q=100*T['e']@e; q=np.exp(q-q.max()); q/=q.sum(); o.append({c:float(q[T['c']==i].sum()) for i,c in enumerate(CL)}); q=100*D['e']@e; q=np.exp(q-q.max()); DEN.append(float(q[:int(D['n'])].sum()/q.sum()))
    return o
def escoge(slug,ph,log=print,hab=0,no=()):
    "→ {foto: (tipo, nota)} con la mejor vista de cada ambiente, y la clase de cada foto"
    import escena as E, cuarto as Q, ojo, acomodo as A
    P=clases([os.path.join(REPO,slug,p) for p in ph]); K=[max(p,key=p.get) for p in P]; R={}; med={}
    for i,p in enumerate(P):
        if p['sala']+p['cuarto']+p['cocina']+p['amueblado']<.35 or DEN[i]<.85 or i+1 in no:
            if DEN[i]<.85 and K[i]!='bano': K[i]='exterior'
            continue
        im,a=E.prepara(os.path.join(REPO,slug,ph[i])); d=ojo.mira(a)
        if ojo.amueblado(d,a) and p['sala']+p['cuarto']<.98: K[i]='amueblado'; continue
        if ojo.amueblado(d,a): K[i]='amueblado'; continue
        C=Q.mide(a)
        if not C or C['conf']<.55 or ((C['nz']<-.8)&(C['rw'][...,2]>.05)).mean()<.02: continue  # sin techo a la vista no se amuebla
        s=A.Sitio(a,C,d); med[i]=(a,C,d,s.area if s.ok else 0,float(s.cocinas.mean()) if s.ok else 0)
    muebles=sum(k=='amueblado' for k in K)
    if muebles>=3 or muebles>len(med): log('  ',slug[-4:],'ya está amueblada',muebles); return {},K
    def prueba(i,tipo):
        a,C,d,ar,co=med[i]
        if not ar: return 0
        s=A.Sitio(a,C,d); T=A.acomoda(s,tipo); v=0
        for t in T:
            if t['n'] in('alfombra','cuadros','planta','lampara'): continue
            b=A.caja2(s,t['x'],t['y'],t['w'],t['p'],t['a'],t['h']); v+=max(0,min(b[2],C['W'])-max(b[0],0))*max(0,min(b[3],C['H'])-max(b[1],0))/(C['W']*C['H'])
        return min(v,.75)+.03*len(T) if T else 0
    # Cuartos: Mario toma las fotos en orden (cuarto, baño, otro cuarto…), así que cada tanda seguida es una habitación
    esc=lambda i:i in med and (P[i]['cuarto']>.3 or (K[i]=='sala' and P[i]['cuarto']>.08 and med[i][3]<9.5 and med[i][4]<.02 and P[i]['sala']<.985)); tan=[]
    for i in range(len(ph)):
        if esc(i): K[i]='cuarto'; (tan[-1].append(i) if tan and tan[-1][-1]==i-1 else tan.append([i]))
    if hab: tan=sorted(sorted(tan,key=lambda g:-len(g))[:hab])
    if tan:
        g0=max(range(len(tan)),key=lambda g:max(med[i][3] for i in tan[g])+(.6 if tan[g][-1]+1<len(K) and K[tan[g][-1]+1]=='bano' else 0)); alt=int(re.sub(r'\D','',slug[-4:]) or 0)//2%2; sec=0
        for g,l in enumerate(tan):
            if g==g0: tp=('cuarto','individual')
            else: tp=(('oficina','individual') if (sec+alt)%2 else ('individual','oficina')) if len(tan)<3 else (('individual','oficina') if sec==0 else ('oficina','individual')); sec+=1
            for t in tp:
                q=[(prueba(i,t)-.004*i,i) for i in l]; q=[x for x in q if x[0]>.16]
                if q: n,i=max(q); R[i]=(t,round(float(n),2)); break
    if tan and 'cuarto' not in [v[0] for v in R.values()]: # la principal no dio: la cama grande va en la mejor de las otras
        q=[(prueba(i,'cuarto')-.004*i,i) for g in tan for i in g]; q=[x for x in q if x[0]>.16]
        if q: n,i=max(q); [R.pop(j,None) for g in tan if i in g for j in g]; R[i]=('cuarto',round(float(n),2))
    for tipo,cand,mn in(('sala',[i for i in med if P[i]['sala']>.6 and K[i]=='sala'],.28),('cocina',[i for i in med if i not in R and K[i]!='cuarto' and P[i]['lavado']<.3 and (P[i]['cocina']>.3 or (med[i][4]>.03 and P[i]['cocina']>.02))],.10)):
        if tipo=='cocina' and any(v[0]=='sala' and med[i][4]>.012 for i,v in R.items()): continue  # la sala escogida ya deja ver la cocina: no mostrarla otra vez con otro acomodo
        q=[(prueba(i,tipo)-.004*i,i) for i in cand if i not in R]; q=[x for x in q if x[0]>mn]
        if q: n,i=max(q); R[i]=(tipo,round(float(n),2))
    log('  ',slug[-4:],'fotos',len(ph),'con muebles',muebles,'cuartos',[[int(ph[i].split('-')[-1].split('.')[0]) for i in g] for g in tan],'→',{ph[i].split('-')[-1]:v for i,v in R.items()}); MED.clear(); MED.update({i:med[i][:3] for i in R}); global _c; _c=ojo._m=Q._g=Q._d=None; med.clear(); gc.collect(); return R,K
def orden(R,K,mx=8):
    "un solo punto de vista por ambiente: así el acomodo de los muebles nunca se contradice de una foto a otra"
    ti={'cuarto' if R[i][0] in('individual','oficina') else R[i][0] for i in R}; fuera=lambda i:i not in R and K[i] in ti; b=[i for i in range(min(8,len(K))) if not fuera(i)]; s=sorted(set(b)|set(R)); cu={}
    for i in range(8,len(K)):
        if len(s)>=mx: break
        c=K[i]
        if i in s or fuera(i) or c=='otro': continue
        cu[c]=cu.get(c,sum(K[j]==c for j in s))+1
        if cu[c]<=(1 if c=='bano' else 4): s.append(i)
    ba=[j for j in s if K[j]=='bano']; s=[j for j in s if j not in ba[1:]] if len(s)>5 else s
    while len(s)>mx: s.remove(max(j for j in s if j not in R))
    lug=lambda i:min([i]+[j for j in range(len(K)) if K[j]==K[i]]) if i in R else i
    return sorted(s,key=lambda i:(lug(i),i))
def suave(v): v=max(0,min(1,v)); return v*v*v*(v*(v*6-15)+10)
def letrero(op):
    from PIL import Image,ImageDraw,ImageFont
    from fontTools.ttLib import TTFont
    f=os.path.join(tempfile.gettempdir(),'pj.ttf'); q=TTFont(glob.glob(os.path.join(AQ,'..','video','plus-jakarta-sans-latin-wght-normal.woff2'))[0] if glob.glob(os.path.join(AQ,'..','video','plus*latin-wght*')) else os.path.join(AQ,'pj.woff2')); q.flavor=None; q.save(f); t=ImageFont.truetype(f,30); t.set_variation_by_axes([600]); s='Amueblado virtual · Se '+('vende' if op=='venta' else 'alquila')+' sin muebles'; w=int(t.getlength(s))+52
    i=Image.new('RGBA',(w,60),(0,0,0,0)); d=ImageDraw.Draw(i); d.rounded_rectangle((0,0,w-1,59),30,fill=(29,31,63,215)); d.text((w/2,29),s,font=t,fill='white',anchor='mm'); return np.array(i).astype(np.float32)/255
def fijo(im,i):
    "foto normal, con el mismo movimiento lento del video de siempre"
    h,w=im.shape[:2]; b=max(1080/w,1920/h); im=cv2.resize(im,None,fx=b*1.12,fy=b*1.12,interpolation=cv2.INTER_CUBIC if b*1.12>1 else cv2.INTER_AREA); h,w=im.shape[:2]
    def f(u):
        z=(1.115-.075*u if i%2 else 1.04+.075*u)/1.12; d=1 if i%2 else -1; sx=max(0,w*z-1080); x=(w*z-1080)/2+d*(.13-.26*u)*sx; y=(h*z-1920)/2; return cv2.warpAffine(im,np.array([[z,0,-x],[0,z,-y]],np.float32),(1080,1920),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    return f
def arma(it,ph,est,dest,log=print):
    import escena as E
    slug=it['slug']; R,K=escoge(slug,ph,log,int(it.get('habitaciones') or 0),((lee('muebles.json') or {}).get('items',{}).get(slug) or {}).get('no') or [])
    if not R: return None
    L={}; B={}
    for i in list(R):
        q=E.escena(os.path.join(REPO,slug,ph[i]),R[i][0],est,os.path.join(dest,'c%d'%i),med=MED.pop(i,None))
        if q is None: R.pop(i); continue
        e=q(); B[i]=q; L[i]=e.dur; z=e.fija(); z=cv2.resize(z,(1200,round(1200*z.shape[0]/z.shape[1])),interpolation=cv2.INTER_AREA); et=letrero(it['op']); h,w=et.shape[:2]; y=z.shape[0]-h-24; z[y:y+h,24:24+w]=(z[y:y+h,24:24+w]*(1-et[...,3:])+et[...,:3]*255*et[...,3:]).astype(np.uint8); cv2.imwrite(os.path.join(dest,'fija-%d.jpg'%i),cv2.cvtColor(z,cv2.COLOR_RGB2BGR),[cv2.IMWRITE_JPEG_QUALITY,86])
    if not R: return None
    if PROB: return dict(clips=[[ph[i],R[i][0]] for i in R])
    s=orden(R,K); et=letrero(it['op']); t=INI; S=[]
    for q,i in enumerate(s): d=L[i]+FX/2 if i in L else SEG; S.append((i,t,t+d)); t+=d
    total=t; N=int((total+1.4)*FPS); ff=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r',str(FPS),'-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-preset','medium','-crf','19','-maxrate','5000k','-bufsize','10000k','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',os.path.join(dest,'muebles.mp4')],stdin=subprocess.PIPE); G={}; V={}
    def pinta(q,t):
        i,a,b=S[q]
        if i in L:
            if i not in V: V.clear(); gc.collect(); V[i]=B[i]()
            e=V[i]; u=max(0,t-a-(FX/2 if q else 0)); f=e.cuadro(u); m=suave((u-min(e.CAE.values()))/.4)
            if m>0: y,x=1262,76; h,w=et.shape[:2]; z=f[y:y+h,x:x+w]; al=et[...,3:]*m; f[y:y+h,x:x+w]=(z*(1-al)+et[...,:3]*255*al).astype(np.uint8)
            return f
        if q not in G: G.clear() if len(G)>2 else None; G[q]=fijo(cv2.cvtColor(cv2.imread(os.path.join(REPO,slug,ph[i])),cv2.COLOR_BGR2RGB),q)
        return G[q](max(0,min(1,(t-a+FX)/(b-a+2*FX))))
    for n in range(N):
        t=n/FPS; q=max([0]+[j for j in range(len(S)) if t>=S[j][1]-FX/2]); f=pinta(q,t); k=suave((t-S[q][1]+FX/2)/FX) if q else 1
        if k<1:
            if S[q-1][0] in L and S[q][0] in L: g=ult
            else: g=pinta(q-1,t)
            f=cv2.addWeighted(g,1-k,f,k,0)
        else: ult=f
        ff.stdin.write(f.tobytes())
    ff.stdin.close()
    if ff.wait(): raise RuntimeError('ffmpeg')
    return dict(d=round(N/FPS,2),fotos=[ph[i] for i in s],clips=[[ph[i],R[i][0],i+1] for i in s if i in R])
def git(*a,ok=False): return subprocess.run(['git','-C',REPO,*a],check=not ok,capture_output=True,text=True)
def sube(msg,fn):
    for n in range(6):
        if not LOCAL: git('fetch','-q','origin','main'); git('reset','-q','--hard','origin/main')
        if fn() is False: return False
        if LOCAL: return True
        git('add','-A')
        if not git('status','--porcelain').stdout.strip(): return True
        git('commit','-q','-m',msg)
        if git('push','-q','origin','HEAD:main',ok=True).returncode==0: return True
        time.sleep(3+4*n)
    raise RuntimeError('no se pudo subir')
def b36(n):
    o=''
    while n: n,r=divmod(n,36); o='0123456789abcdefghijklmnopqrstuvwxyz'[r]+o
    return o
def main():
    falla=0; lim=time.time()+float(os.environ.get('MINUTOS','300'))*60
    for it in sorted(activos(),key=lambda x:str(x.get('actualizado') or ''),reverse=True):
        s=it['slug']
        if SOLO and not s.endswith(SOLO): continue
        if time.time()>lim: print('sigue en la próxima vuelta'); break
        try:
            si,pe=opcion(s); v=lee(s+'/video/muebles.json'); q=os.path.join(REPO,s,'video')
            if not si:
                if v:
                    def quita(): [os.path.exists(os.path.join(q,f)) and os.remove(os.path.join(q,f)) for f in os.listdir(q) if f in('muebles.mp4','muebles.json') or f.startswith('muestra-')] if os.path.isdir(q) else None
                    sube('Quitar los muebles del video: '+it['titulo'],quita); print('sin muebles:',s)
                continue
            ph=fotos(s)
            if len(ph)<2: continue
            est=int(EST) if EST else estilos()[s]; k=clave(ph,est,s)
            if v and v.get('k')==k and not PROB: continue
            t0=time.time(); tmp=tempfile.mkdtemp() if not PROB else os.path.join(PROB,s[-4:]); os.makedirs(tmp,exist_ok=True); r=arma(it,ph,est,tmp); m=dict(v=1,k=k,t=b36(int(time.time()*1000)),est=est,fijo=pe in(1,2,3),clips=[]); m.update(r or {})
            print('muebles:' if r else 'no aplica:',s,'estilo',est,m.get('clips'),round(time.time()-t0),'s',flush=True)
            if PROB: continue
            def pone():
                if s not in [x['slug'] for x in activos()] or fotos(s)!=ph or not opcion(s)[0]: return False
                os.makedirs(q,exist_ok=True); f=os.path.join(q,'muebles.mp4')
                [os.remove(os.path.join(q,x)) for x in os.listdir(q) if x.startswith('muestra-')]
                if r:
                    shutil.copy(os.path.join(tmp,'muebles.mp4'),f)
                    for c in m['clips']: shutil.copy(os.path.join(tmp,'fija-%d.jpg'%(c[2]-1)),os.path.join(q,'muestra-%d.jpg'%c[2]))
                elif os.path.exists(f): os.remove(f)
                json.dump(m,open(os.path.join(q,'muebles.json'),'w',encoding='utf8'),ensure_ascii=False,separators=(',',':'))
            sube(('Muestra con muebles: ' if r else 'Sin cuartos vacíos para amueblar: ')+it['titulo']+' ('+s[-4:]+')',pone); shutil.rmtree(tmp,ignore_errors=True)
        except Exception as e: falla+=1; print('FALLA',s,repr(e)[:700],flush=True)
    sys.exit(1 if falla else 0)
if __name__=='__main__': main()
