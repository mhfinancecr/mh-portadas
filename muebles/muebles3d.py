"""Muebles 3D propios de MH Finance (hechos por código, sin modelos ni licencias de terceros) en 3 estilos. Lo usa pinta3d.py con Blender (bpy)."""
import bpy, json, math, sys, os, numpy as np, random
from mathutils import Matrix, Vector
D=bpy.data; X=bpy.context
bpy.ops.wm.read_factory_settings(use_empty=True); sc=X.scene; sc.render.engine='CYCLES'; cy=sc.cycles; cy.device='CPU'; cy.use_denoising=True; cy.denoiser='OPENIMAGEDENOISE'; cy.max_bounces=6; cy.diffuse_bounces=4; cy.glossy_bounces=3; cy.caustics_reflective=False; cy.caustics_refractive=False; cy.sample_clamp_indirect=4
sc.render.threads_mode='AUTO'; sc.render.film_transparent=True; sc.view_settings.view_transform='Standard'; sc.render.use_persistent_data=True
def rgb(h): h=h.lstrip('#'); f=lambda c:(c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4); return tuple(f(int(h[i:i+2],16)/255) for i in(0,2,4))+(1,)
def mat(n,col,rough=.6,metal=0,bump=0,esc=200,var=0,sheen=0,trans=0,emi=None,coat=0,tipo='noise',col2=None,estira=(1,1,1)):
    m=D.materials.new(n); m.use_nodes=True; t=m.node_tree; b=t.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=rgb(col); b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal; b.inputs['Sheen Weight'].default_value=sheen; b.inputs['Transmission Weight'].default_value=trans; b.inputs['Coat Weight'].default_value=coat
    if emi: b.inputs['Emission Color'].default_value=rgb(emi[0]); b.inputs['Emission Strength'].default_value=emi[1]
    L=t.links.new; N=t.nodes.new
    if bump or var or col2:
        co=N('ShaderNodeTexCoord'); mp=N('ShaderNodeMapping'); mp.inputs['Scale'].default_value=estira; L(co.outputs['Object'],mp.inputs['Vector'])
    if bump:
        z=N('ShaderNodeTexNoise'); z.inputs['Scale'].default_value=esc; z.inputs['Detail'].default_value=3; L(mp.outputs[0],z.inputs['Vector']); bp=N('ShaderNodeBump'); bp.inputs['Strength'].default_value=bump; bp.inputs['Distance'].default_value=.004; L(z.outputs[0],bp.inputs['Height']); L(bp.outputs[0],b.inputs['Normal'])
    if var or col2:
        z=N('ShaderNodeTexNoise'); z.inputs['Scale'].default_value=6 if col2 else 9; z.inputs['Detail'].default_value=8; z.inputs['Distortion'].default_value=1.2 if tipo=='madera' else 0; L(mp.outputs[0],z.inputs['Vector']); r=N('ShaderNodeValToRGB'); r.color_ramp.elements[0].position=.32; r.color_ramp.elements[1].position=.7
        c=rgb(col); e=rgb(col2) if col2 else tuple(v*(1-var) for v in c[:3])+(1,); r.color_ramp.elements[0].color=e; r.color_ramp.elements[1].color=c; L(z.outputs[0],r.inputs[0]); L(r.outputs[0],b.inputs['Base Color'])
    return m
P={}; GR=[None]
def pon(o,m,suave=True):
    if m: o.data.materials.append(m)
    if suave: o.data.polygons.foreach_set('use_smooth',[True]*len(o.data.polygons))
    P.setdefault(GR[0],[]).append(o); return o
def malla(n,v,f):
    me=D.meshes.new(n); me.from_pydata(v,[],f); me.update(); o=D.objects.new(n,me); sc.collection.objects.link(o); return o
def caja(s,c,m,b=.006,seg=3,rot=0):
    x,y,z=(k/2 for k in s); o=malla('c',[(a,d,e) for a in(-x,x) for d in(-y,y) for e in(-z,z)],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]); o.location=c; o.rotation_euler=(0,0,rot)
    if b: w=o.modifiers.new('b','BEVEL'); w.width=b; w.segments=seg; w.harden_normals=False
    o=pon(o,m); w=o.modifiers.new('n','WEIGHTED_NORMAL'); return o
def cil(r,h,c,m,r2=None,n=40,eje=None):
    r2=r if r2 is None else r2; v=[];f=[]
    for z,q in((-h/2,r),(h/2,r2)): v+=[(q*math.cos(2*math.pi*i/n),q*math.sin(2*math.pi*i/n),z) for i in range(n)]
    f=[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]+[tuple(range(n))[::-1],tuple(range(n,2*n))]; o=malla('cil',v,f); o.location=c
    if eje is not None: o.rotation_mode='QUATERNION'; o.rotation_quaternion=Vector((0,0,1)).rotation_difference(Vector(eje))
    w=o.modifiers.new('b','BEVEL'); w.width=min(.003,r*.3); w.segments=2; w.limit_method='ANGLE'; pon(o,m); o.modifiers.new('n','WEIGHTED_NORMAL'); return o
def barra(p,q,r,m,r2=None): p,q=Vector(p),Vector(q); return cil(r,(q-p).length,(p+q)/2,m,r2,24,(q-p).normalized())
def cojin(s,c,m,e1=.38,e2=.22,rot=(0,0,0),nu=72,nv=40,arr=.006,sem=0):
    "superelipsoide: almohadón relleno, con arrugas suaves"
    pw=lambda v,e:math.copysign(abs(v)**e,v); rnd=random.Random(sem); ph=[rnd.uniform(0,6.28) for _ in range(6)]; V=[];F=[]
    for j in range(nv+1):
        b=-math.pi/2+math.pi*j/nv
        for i in range(nu):
            a=2*math.pi*i/nu; x=pw(math.cos(b),e1)*pw(math.cos(a),e2); y=pw(math.cos(b),e1)*pw(math.sin(a),e2); z=pw(math.sin(b),e1*1.5)
            k=arr*(math.sin(7*x+ph[0]+3*y)+math.sin(9*y+ph[1]-4*x)+.6*math.sin(17*x+ph[2])*math.sin(13*y+ph[3])); z2=z*s[2]/2*(1+.10*(1-x*x)*(1-y*y))+k*(1 if z>0 else -.4)
            V.append((x*s[0]/2,y*s[1]/2,z2))
    for j in range(nv):
        for i in range(nu): F.append((j*nu+i,j*nu+(i+1)%nu,(j+1)*nu+(i+1)%nu,(j+1)*nu+i))
    o=malla('coj',V,F); o.location=c; o.rotation_euler=rot; pon(o,m); w=o.modifiers.new('s','SUBSURF'); w.levels=w.render_levels=1; return o
def grupo(n): GR[0]=n; P.setdefault(n,[])
def mueve(n,loc,rot=0):
    M=Matrix.Translation(loc)@Matrix.Rotation(rot,4,'Z'); X.view_layer.update()
    for o in P[n]: o.matrix_world=M@o.matrix_world

# ================= Estilos: 1 Nórdico claro · 2 Moderno oscuro · 3 Clásico cálido
def estilo(n):
    g=globals()
    def m(k,*a,**q): g[k]=mat(k,*a,**q)
    mad={1:('#b98a5a','#8e6239'),2:('#5d4030','#3a271d'),3:('#8a5a36','#5f3a20')}[n]; T=[(1.2,12,12),(12,1.2,12),(12,12,1.2)]
    for k,t in zip(('MX','MY','MZ'),T): m(k,mad[0],.42,bump=.12,esc=60,col2=mad[1],tipo='madera',estira=t)
    m('NEGRO','#17181a',.38,metal=.6); m('PANT','#050608',.08,coat=.6); m('BLANCO','#ece9e3',.35); m('PAG','#efe9dc',.9); m('PAPEL','#f3efe7',.9); m('BARRO',{1:'#e4ddd0',2:'#2b2c2e',3:'#c98f62'}[n],.7,bump=.2,esc=40); m('TIERRA','#2b1f17',1,bump=1,esc=60); m('HOJA','#5c8f4e',.38,var=.40,coat=.15); m('TALLO','#5b4a35',.8); m('LIB1','#1d1f3f',.6); m('LIB2','#b3132e',.6); m('LINO','#f1e6d0',.9,emi=('#ffe6c4',.62)); m('LATON','#b08d4f',.28,metal=1.); m('ACERO','#c3c6c8',.30,metal=.9); m('VERDE','#8fa03a',.5,bump=.2,esc=90); m('MARMOL','#e9e6e1',.18,col2='#bdb8b1',coat=.4); m('SABANA','#f2efe9',.9,bump=.3,esc=300,sheen=.2); m('GOMA','#26272a',.6)
    q=dict(bump=.55,esc=420,sheen=.25)
    m('TELA',{1:'#b9b4aa',2:'#4b4d52',3:'#d9c9ae'}[n],.95,var=.10,**q); m('TELA2',{1:'#2f4a5e',2:'#9a5b34',3:'#55694f'}[n],.95 if n!=2 else .45,var=.12,**(q if n!=2 else dict(bump=.25,esc=160))); m('COJ',{1:'#a8482f',2:'#c9a24b',3:'#7f3b2c'}[n],.95,var=.12,**q); m('COJ2',{1:'#e9e3d6',2:'#d6d4d0',3:'#f0e6d4'}[n],.95,var=.08,**q); m('MANTA',{1:'#4f6d80',2:'#2e3036',3:'#8b9a76'}[n],.95,var=.12,**q); m('CABEC',{1:'#b9b4aa',2:'#3a3c40',3:'#cdb894'}[n],.95,var=.08,**q)
    m('LANA',{1:'#d9d2c4',2:'#a9a7a3',3:'#cdb793'}[n],1,bump=1,esc=260,var=.14,sheen=.2); m('LANA2',{1:'#8d8577',2:'#3b3c40',3:'#8f3f2d'}[n],1,bump=1,esc=260,var=.12); m('SILLA',{1:'#e9e3d6',2:'#2a2b2e',3:'#c9b38c'}[n],.7,var=.06,bump=.3,esc=300); m('ELEC',{1:'#c3c6c8',2:'#1d1e20',3:'#eceae4'}[n],{1:.32,2:.28,3:.30}[n],metal={1:.85,2:.4,3:0}[n]); g['PATA']={1:MZ,2:NEGRO,3:MZ}[n]; g['LAMP']={1:NEGRO,2:NEGRO,3:LATON}[n]; g['TOPE']={1:MX,2:MARMOL,3:MX}[n]; g['EST']=n

def g0(): GR[0]=N0[0]
N0=['']
def patas(xs,ys,z,r=.022,ab=.03,m=None):
    for sx in(-1,1):
        for sy in(-1,1): barra((sx*xs,sy*ys,z),(sx*(xs+ab),sy*(ys+ab),0),r,m or PATA,r*.62)
def sofa(w,p,pl=3,individual=False):
    b={1:.17,2:.13,3:.22}[EST]; hs={1:.80,2:.72,3:.84}[EST]; tela=TELA2 if individual else TELA; ba={1:.17,2:.09,3:.10}[EST]
    caja((w-.04,p-.08,.20),(0,0,ba+.10),tela,.03,5)
    for sx in(-1,1): caja((b,p,{1:.46,2:.40,3:.50}[EST]),(sx*(w/2-b/2),0,ba+{1:.23,2:.20,3:.25}[EST]),tela,{1:.055,2:.03,3:.10}[EST],10)
    caja((w-.02,.2,hs-ba-.03),(0,p/2-.10,ba+(hs-ba)/2),tela,{1:.06,2:.035,3:.09}[EST],8); q=(w-2*b)/pl
    for i in range(pl):
        x=-w/2+b+q*(i+.5); cojin((q+.005,p-.20,.20),(x,-.10,ba+.275),tela,.30,.14,sem=i+EST); cojin((q-.01,.44,.21),(x,p/2-.27,ba+.53-(.05 if EST==2 else 0)),tela,.42,.20,(math.radians(76),0,0),sem=i+7+EST)
    if EST==2: 
        for sx in(-1,1): caja((.05,p-.1,.09),(sx*(w/2-.10),0,.045),NEGRO,.004)
    else: patas(w/2-.12,p/2-.12,ba+.02)
    L=[(0,COJ2,.1,35)] if individual else [(-.32*w,COJ,.25,31),(-.32*w+.3,COJ2,-.12,32),(.33*w,TELA2,-.3,33)]
    for x,m,r,k in L: cojin((.44,.44,.16),(x,-.02,ba+.55),m,.55,.30,(math.radians(66),0,r),sem=k,arr=.005)
def alfombra(w,p):
    nx,ny=90,64; rr=random.Random(4); V=[((i/nx-.5)*w,(j/ny-.5)*p,.012+.003*rr.random()) for j in range(ny+1) for i in range(nx+1)]; o=malla('alf',V,[(j*(nx+1)+i,j*(nx+1)+i+1,(j+1)*(nx+1)+i+1,(j+1)*(nx+1)+i) for j in range(ny) for i in range(nx)]); pon(o,LANA); caja((w,p,.012),(0,0,.006),LANA,.004,2)
    if EST==1:
        for y in(-p/2+.15,-p/2+.21,p/2-.21,p/2-.15): caja((w-.08,.022,.004),(0,y,.0155),LANA2,0)
    elif EST==2:
        for k in range(-2,3): caja((.02,p-.02,.004),(k*w/5.2,0,.0155),LANA2,0)
        for k in range(-1,2): caja((w-.02,.02,.004),(0,k*p/3.4,.0155),LANA2,0)
    else:
        for d in(.10,.24):
            for s in(-1,1): caja((w-2*d,.035,.004),(0,s*(p/2-d),.0155),LANA2,0); caja((.035,p-2*d,.004),(s*(w/2-d),0,.0155),LANA2,0)
def ramo(x,y,z):
    cil(.05,.17,(x,y,z+.085),BARRO,.032,40)
    for k in range(9): a=k*2.4; r=.05+.012*k; barra((x,y,z+.14),(x+r*math.cos(a),y+r*math.sin(a),z+.34+.02*(k%3)),.0018,TALLO); cojin((.034,.034,.05),(x+r*math.cos(a),y+r*math.sin(a),z+.35+.02*(k%3)),COJ2,1,1,arr=0,nu=16,nv=10)
def libros(x,y,z,r=0): caja((.25,.18,.03),(x,y,z+.015),LIB1,.003,2,r); caja((.22,.16,.025),(x,y,z+.043),PAG,.003,2,r-.08)
def centro(w,p):
    if EST==1:
        cil(.42,.035,(0,0,.40),MX,n=96); 
        for k in range(3): a=k*2.094+.4; barra((.24*math.cos(a),.24*math.sin(a),.385),(.34*math.cos(a),.34*math.sin(a),0),.018,MZ,.012)
        h=.418
    elif EST==2:
        caja((.95,.60,.03),(0,0,.36),MARMOL,.006); h=.375
        for sx in(-1,1):
            for sy in(-1,1): caja((.025,.025,.345),(sx*.45,sy*.275,.1725),NEGRO,.003)
        for sy in(-1,1): caja((.9,.02,.02),(0,sy*.275,.02),NEGRO,.003)
    else: cil(.40,.05,(0,0,.375),MX,n=96); cil(.33,.33,(0,0,.185),MZ,.30,64); h=.40
    libros(-.13,.08,h,.3); ramo(.14,-.08,h)
def tv(w,p):
    h={1:.30,2:.34,3:.40}[EST]; ba={1:.18,2:.06,3:.12}[EST]; caja((w,p,h),(0,0,ba+h/2),MX,.006); n=3; q=(w-.08)/n
    for i in range(n): x=-w/2+.04+q*(i+.5); caja((q-.012,.012,h-.04),(x,-p/2-.003,ba+h/2),MX if (i!=1 or EST!=1) else BLANCO,.004); caja((.09,.012,.008),(x,-p/2-.013,ba+h-.055),LAMP,.002)
    if EST==2: caja((w-.2,p-.1,.06),(0,0,.03),NEGRO,.002)
    else: patas(w/2-.13,p/2-.07,ba+.01,.017)
    y=p/2; tw=min(1.24,w-.3); th=tw*.577; caja((tw,.035,th),(0,y-.045,1.36),NEGRO,.006); caja((tw-.018,.004,th-.023),(0,y-.064,1.363),PANT,0); t=ba+h; cil(.06,.20,(w/2-.2,0,t+.10),BARRO,.035); libros(-w/2+.25,0,t,.1); cil(.045,.10,(-w/2+.25,0,t+.11),NEGRO,.05)
def pantalla(z,r1,r2,h,x=0,y=0):
    n=64; V=[(x+r*math.cos(2*math.pi*i/n),y+r*math.sin(2*math.pi*i/n),k) for k,r in((z,r1),(z+h,r2)) for i in range(n)]; o=malla('pant',V,[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]); pon(o,LINO); w=o.modifiers.new('s','SOLIDIFY'); w.thickness=.003
def lampara(w,p):
    if EST==2: cil(.14,.02,(0,0,.01),NEGRO,n=64); barra((0,0,.02),(0,0,1.45),.009,NEGRO); barra((0,0,1.45),(0,-.16,1.52),.008,NEGRO); pantalla(1.36,.12,.07,.15,0,-.16)
    elif EST==1: cil(.14,.02,(0,0,.01),NEGRO,n=64); barra((0,0,.02),(0,0,1.36),.010,NEGRO); pantalla(1.26,.20,.155,.30)
    else:
        for k in range(3): a=k*2.094; barra((.02*math.cos(a),.02*math.sin(a),1.22),(.20*math.cos(a),.20*math.sin(a),0),.013,LATON,.010)
        pantalla(1.20,.19,.19,.30)
def hoja(b,dirv,l,an,caida):
    d=Vector(dirv).normalized(); lat=d.cross(Vector((0,0,1))).normalized(); V=[];nn=12
    for i in range(nn+1):
        t=i/nn; w=an*math.sin(math.pi*t**.75)**.8*(1-.15*t); c=Vector(b)+d*l*t+Vector((0,0,-caida*l*t*t)); up=lat.cross(d).normalized()
        for s in(-1,-.5,0,.5,1): V.append(tuple(c+lat*w*s+up*(abs(s)*w*.35+.006*math.sin(9*t+s*3))))
    o=malla('hoja',V,[(i*5+j,i*5+j+1,(i+1)*5+j+1,(i+1)*5+j) for i in range(nn) for j in range(4)]); pon(o,HOJA); w=o.modifiers.new('s','SUBSURF'); w.levels=w.render_levels=1
def planta(w,p):
    z=.72; rr=random.Random(12+EST); cil(.11,.26,(0,0,.13),BARRO,.14,64); cil(.125,.01,(0,0,.252),TIERRA)
    if EST==2: # lengua de suegra
        for k in range(15):
            a=k*2.4; r=.018*math.sqrt(k)*1.3; hoja((r*math.cos(a),r*math.sin(a),.25),(.16*math.cos(a),.16*math.sin(a),1),rr.uniform(.45,.85),.032,0)
        return
    for s in range(3):
        a0=s*2.1; bx,by=.04*math.cos(a0),.04*math.sin(a0); top=(bx+.10*math.cos(a0),by+.10*math.sin(a0),[1.10,.92,.80][s]); barra((bx,by,.24),top,.009,TALLO,.005); N=[13,10,9][s]
        for k in range(N): t=.30+.70*k/(N-1); q=Vector((bx,by,.24)).lerp(Vector(top),t); a=a0+k*2.4; el=.35+.75*t; hoja(q,(math.cos(a)*math.cos(el),math.sin(a)*math.cos(el),math.sin(el)),rr.uniform(.20,.27)*(1.05-.25*t),rr.uniform(.045,.062),rr.uniform(.35,.7))
def mesa(w,p):
    if EST==2: caja((w,p,.03),(0,0,.735),MARMOL,.006); [caja((.05,p-.12,.70),(s*(w/2-.22),0,.36),NEGRO,.004) for s in(-1,1)]
    elif EST==3: caja((w,p,.045),(0,0,.73),MX,.018,5); caja((w-.18,p-.18,.08),(0,0,.67),MX,.004); [caja((.075,.075,.70),(sx*(w/2-.10),sy*(p/2-.10),.35),MZ,.010) for sx in(-1,1) for sy in(-1,1)]
    else: caja((w,p,.035),(0,0,.735),MX,.010,4); patas(w/2-.13,p/2-.11,.72,.028,.06)
    cil(.13,.055,(.05,0,.782),BARRO,.17,64)
    for k in range(4): cojin((.075,.075,.075),(.05+.05*math.cos(k*1.57),.05*math.sin(k*1.57),.825),VERDE,1,1,arr=0,nu=24,nv=16)
def silla(w,p):
    cojin((.46,.45,.06),(0,0,.455),SILLA,.5,.30,arr=.001)
    if EST==3:
        for sx in(-1,1): barra((sx*.19,.20,0),(sx*.18,.27,.90),.016,MZ,.013)
        for z in(.58,.70,.84): caja((.36,.02,.055),(0,.215+.06*(z-.45)/.45,z),MX,.006)
        for sx in(-1,1): barra((sx*.19,-.18,.43),(sx*.20,-.20,0),.016,MZ,.012)
        return
    nu,nv=24,12; V=[]
    for j in range(nv+1):
        t=j/nv
        for i in range(nu+1): a=(i/nu-.5)*2.1; r=.245+.02*t; V.append((r*math.sin(a),.02+r*math.cos(a)*.92+.05*t,.60+.24*t-.06*abs(a)**2*t))
    o=malla('resp',V,[(j*(nu+1)+i,j*(nu+1)+i+1,(j+1)*(nu+1)+i+1,(j+1)*(nu+1)+i) for j in range(nv) for i in range(nu)]); pon(o,SILLA); q=o.modifiers.new('s','SOLIDIFY'); q.thickness=.032; q.offset=0; q=o.modifiers.new('b','BEVEL'); q.width=.012; q.segments=4; q.limit_method='ANGLE'
    for sx in(-1,1): barra((sx*.17,.19,.44),(sx*.17,.235,.64),.010,NEGRO)
    for sx in(-1,1):
        for sy in(-1,1): barra((sx*.17,sy*.16,.44),(sx*.21,sy*.20,0),.012,MZ if EST==1 else NEGRO,.009)
def cuadros(w,p):
    F={1:[[('#b3132e',.10,.12,.10),('#1d1f3f',-.05,-.08,.13),('#c79a63',.02,.02,.07)],[('#1d1f3f',.03,.10,.11),('#c79a63',-.06,-.06,.12),('#8a9a80',.08,-.10,.07)]],2:[[('#17181a',0,.02,.15),('#c9a24b',.06,-.08,.07)],[('#c9a24b',-.03,.08,.10),('#17181a',.04,-.07,.12)]],3:[[('#8b9a76',-.04,.05,.13),('#c98f62',.07,-.08,.09)],[('#7f3b2c',.02,.06,.11),('#d9b98a',-.05,-.08,.11)]]}[EST]
    for i,x in enumerate((-.32,.32)):
        caja((.50,.025,.70),(x,.0,1.5),{1:MZ,2:NEGRO,3:LATON}[EST],.003,2); caja((.46,.004,.66),(x,-.0145,1.5),PAPEL,0)
        for k,(c,a,b,q) in enumerate(F[i]): cil(q,.002,(x+a,-.0175-.0012*k,1.5+b*1.3),mat('f%d%d'%(i,k),c,.95),n=64,eje=(0,-1,0))
def cama(w,p):
    b=.30 if EST!=2 else .24; y0=-p/2+.03; caja((w,p-.10,.14),(0,-.04,b-.07),MX if EST!=3 else CABEC,.012,4); patas(w/2-.10,p/2-.16,b-.12,.026,0)
    H={1:.98,2:.86,3:1.12}[EST]
    if EST==1: caja((w+.04,.05,H-.35),(0,p/2-.03,.35+(H-.35)/2),MX,.012,4)
    elif EST==2:
        for s in(-1,1): caja((w/2-.01,.09,H-.28),(s*w/4,p/2-.05,.28+(H-.28)/2),CABEC,.03,6)
    else:
        n=5; q=(w+.06)/n
        for i in range(n): caja((q-.004,.10,H-.30),(-(w+.06)/2+q*(i+.5),p/2-.055,.30+(H-.30)/2),CABEC,.035,7)
    cojin((w-.03,p-.24,.25),(0,.02,b+.13),SABANA,.16,.07,arr=.002)
    # edredón que cae a los lados
    nx,ny=60,50; L=p*.66; V=[]; rr=random.Random(5)
    for j in range(ny+1):
        for i in range(nx+1):
            u=(i/nx-.5)*2; v=j/ny; W2=w/2+.015; s=u*(W2+.26); x=max(-W2,min(W2,s)); ex=max(0,abs(s)-W2+.03); z=b+.292-ex*1.0+.010*math.sin(6*u+3*v)*math.cos(5*v)+.006*math.sin(17*u+9*v); y=-p/2+.05+v*L; 
            if v<.10: z-=(.10-v)*2.6; y=-p/2+.02+v*L*.6
            V.append((x+math.copysign(min(.02,ex*.1),s),y+.012*math.sin(9*u),max(b+.03+.012*math.sin(11*u+7*v),z)))
    o=malla('edr',V,[(j*(nx+1)+i,j*(nx+1)+i+1,(j+1)*(nx+1)+i+1,(j+1)*(nx+1)+i) for j in range(ny) for i in range(nx)]); pon(o,COJ2 if EST!=2 else SABANA); q=o.modifiers.new('s','SOLIDIFY'); q.thickness=.03; q=o.modifiers.new('u','SUBSURF'); q.levels=q.render_levels=1
    caja((w+.05,.55,.03),(0,-p/2+.55,b+.314),MANTA,.012,4); [caja((.02,.55,.20),(s*(w/2+.035),-p/2+.55,b+.20),MANTA,.008,3) for s in(-1,1)]
    n=2 if w>1.2 else 1; q=(w-.12)/n
    for i in range(n):
        x=(i-(n-1)/2)*q; cojin((min(.72,q-.03),.44,.17),(x,p/2-.30,b+.40),SABANA,.5,.28,(math.radians(48),0,0),sem=i+3); cojin((min(.62,q-.1),.40,.15),(x,p/2-.47,b+.38),MANTA if EST!=3 else COJ2,.5,.28,(math.radians(52),0,0),sem=i+9)
    cojin((.50,.30,.14),(0,p/2-.63,b+.36),COJ,.55,.30,(math.radians(56),0,0),sem=21)
def mesita(w,p):
    if EST==2: caja((w,p,.34),(0,0,.27),MX,.004); caja((w-.03,.012,.15),(0,-p/2-.003,.355),MX,.003); caja((w-.03,.012,.15),(0,-p/2-.003,.19),MX,.003); caja((w-.1,p-.1,.10),(0,0,.05),NEGRO,.002); h=.44
    else: caja((w,p,.22),(0,0,.41),MX,.008); caja((w-.04,.012,.17),(0,-p/2-.003,.41),MX if EST==3 else BLANCO,.004); caja((.08,.012,.008),(0,-p/2-.012,.45),LAMP,.002); patas(w/2-.06,p/2-.06,.31,.014,.02); h=.52
    cil(.06,.02,(0,.03,h+.01),BARRO); cil(.045,.17,(0,.03,h+.10),BARRO,.02,48); pantalla(h+.20,.125,.095,.18,0,.03); libros(-.02,-.13,h,.1) if w>.4 else 0
def escritorio(w,p):
    caja((w,p,.03),(0,0,.735),MX,.006)
    if EST==1: patas(w/2-.08,p/2-.07,.72,.02,.02)
    else: [caja((.025,.025,.72),(sx*(w/2-.04),sy*(p/2-.04),.36),NEGRO if EST==2 else MZ,.003) for sx in(-1,1) for sy in(-1,1)]; caja((.38,p-.08,.12),(w/2-.24,0,.66),MX,.004)
    z=.75; caja((.32,.22,.012),(-.05,-.04,z+.006),ACERO,.004); o=caja((.32,.008,.21),(-.05,.105,z+.11),ACERO,.004); o.rotation_euler=(math.radians(-14),0,0); o=caja((.30,.002,.19),(-.05,.0995,z+.113),PANT,0); o.rotation_euler=(math.radians(-14),0,0)
    cil(.06,.015,(w/2-.16,.12,z+.008),LAMP); barra((w/2-.16,.12,z),(w/2-.20,.14,z+.34),.006,LAMP); barra((w/2-.20,.14,z+.34),(w/2-.30,.02,z+.42),.006,LAMP); cil(.055,.10,(w/2-.31,.01,z+.39),LAMP,.03,40); cil(.04,.10,(-w/2+.14,.10,z+.05),BARRO,.04); libros(-w/2+.17,-.10,z,.05)
def sillae(w,p):
    cojin((.48,.46,.09),(0,0,.47),TELA2,.4,.25,arr=.002); cojin((.44,.50,.08),(0,.235,.76),TELA2,.45,.28,(math.radians(82),0,0),arr=.002); barra((0,.20,.45),(0,.26,.62),.014,NEGRO); cil(.022,.34,(0,0,.27),NEGRO)
    for k in range(5): a=k*1.2566+.3; barra((0,0,.11),(.27*math.cos(a),.27*math.sin(a),.065),.018,NEGRO,.012); cojin((.05,.05,.05),(.27*math.cos(a),.27*math.sin(a),.026),GOMA,1,1,arr=0,nu=16,nv=10)
def librero(w,p):
    h=1.8; F=NEGRO if EST==2 else MZ
    if EST==2: [caja((.025,.025,h),(sx*(w/2-.013),sy*(p/2-.013),h/2),F,.003) for sx in(-1,1) for sy in(-1,1)]
    else: [caja((.025,p,h),(sx*(w/2-.0125),0,h/2),F,.003) for sx in(-1,1)]; caja((w-.04,.008,h-.1),(0,p/2-.01,h/2),MZ if EST==3 else BLANCO,0)
    rr=random.Random(3+EST); C=[LIB1,LIB2,PAG,TELA2,COJ,BARRO]; n=5
    for i in range(n+1):
        z=.06+i*(h-.08)/n; caja((w-.03,p-.01,.022),(0,0,z),MX,.003)
        if i==n: break
        x=-w/2+.05
        if i%2: x+=w*.3; cil(.05,.16,(-w/2+.17,0,z+.09),BARRO,.035,40)
        fin=w/2-.06 if i%3 else w*.12
        while x<fin: q=rr.uniform(.018,.04); hh=rr.uniform(.17,.24); caja((q,.17,hh),(x+q/2,-.02,z+.012+hh/2),rr.choice(C),.002,2); x+=q+.002
        if not i%3: caja((w*.26,.20,.14),(w/2-.05-w*.13,-.01,z+.082),COJ2,.01)
def refri(w,p):
    h=1.76; caja((w,p-.07,h-.04),(0,.035,h/2+.02),ELEC if EST!=1 else mat('lat','#8d9092',.45,metal=.5),.012,4); f=-p/2+.03; J=mat('junta','#101113',.8); caja((w-.03,.02,h-.08),(0,f+.045,h/2+.02),J,0)
    if EST==2:
        for s in(-1,1): caja((w/2-.004,.06,1.04),(s*w/4,f,1.22),ELEC,.010,4); barra((s*.035,f-.055,.86),(s*.035,f-.055,1.55),.010,ACERO)
        caja((w-.002,.06,.62),(0,f,.375),ELEC,.010,4); barra((-w/2+.10,f-.055,.62),(w/2-.10,f-.055,.62),.010,ACERO)
    else:
        z=1.22 if EST==1 else .62; caja((w-.002,.06,h-z-.03),(0,f,z+(h-z)/2),ELEC,.012,4); caja((w-.002,.06,z-.09),(0,f,.07+(z-.09)/2),ELEC,.012,4); X0=-w/2+.06; barra((X0,f-.055,z+.05),(X0,f-.055,min(h-.10,z+.42)),.011,ACERO); barra((X0,f-.055,z-.05),(X0,f-.055,max(.2,z-.50)),.011,ACERO)
    caja((w-.06,.03,.05),(0,f+.06,.03),GOMA,.002)
def estufa(w,p):
    h=.90; caja((w,p-.05,h-.06),(0,.02,h/2+.02),ELEC,.006); f=-p/2+.02; caja((w-.01,.045,.50),(0,f,.47),ELEC,.008); caja((w-.16,.004,.28),(0,f-.025,.47),PANT,.0); barra((-w/2+.08,f-.06,.685),(w/2-.08,f-.06,.685),.010,ACERO); caja((w-.01,.045,.12),(0,f,.80),ELEC,.006); caja((w-.01,.045,.11),(0,f,.13),ELEC,.006); caja((w,p-.03,.02),(0,.01,h),PANT,.004)
    for i in range(5): cil(.019,.025,(-w/2+.10+i*(w-.20)/4,f-.034,.80),NEGRO,eje=(0,-1,0))
    for sx in(-1,1):
        for sy in(-1,1): cil(.05,.012,(sx*.14,sy*.13,h+.016),NEGRO); [caja((.22,.012,.012),(sx*.14,sy*.13,h+.032),GOMA,.002,2,r) for r in(0,math.pi/2)]
    caja((w,.03,.10),(0,p/2-.02,h+.05),ELEC,.004)
def lavadora(w,p):
    M=ELEC if EST!=1 else mat('lav','#e9eaea',.3); h=.88; caja((w,p-.04,h),(0,.02,h/2+.01),M,.014,4); f=-p/2+.005; cil(.20,.03,(0,f,.43),ACERO,n=72,eje=(0,-1,0)); cil(.155,.034,(0,f-.004,.43),PANT,n=72,eje=(0,-1,0)); caja((w-.04,.01,.10),(0,f+.008,.80),NEGRO if EST==2 else M,.003); cil(.03,.03,(.05,f-.008,.80),ACERO,eje=(0,-1,0)); caja((.14,.004,.045),(.19,f,.80),PANT,0); caja((w,p-.04,.02),(0,.02,h+.012),M,.004)
HACE=dict(sofa=lambda w,p:sofa(w,p,3 if w>1.8 else 2),sillon=lambda w,p:sofa(w,p,1,True),alfombra=alfombra,centro=centro,tv=tv,lampara=lampara,planta=planta,mesa=mesa,silla=silla,cuadros=cuadros,cama=cama,mesita=mesita,escritorio=escritorio,sillae=sillae,refri=refri,estufa=estufa,lavadora=lavadora,librero=librero)
def pieza(e):
    "crea el mueble y lo deja en su lugar; e = {n,x,y,a,w,p}"
    n=e['n']; grupo(n); HACE[n if n in HACE else n.rstrip('0123456789')](e['w'],e['p']); X.view_layer.update(); mueve(n,(e['x'],e['y'],0),e['a']+math.pi/2)
