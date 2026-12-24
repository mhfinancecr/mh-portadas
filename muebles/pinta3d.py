"""Dibuja cada mueble por aparte (color, reflejo y sombra) con la cámara de la foto. Uso: python pinta3d.py escena.json carpeta"""
import os,sys; AQ=os.path.dirname(os.path.abspath(__file__)); exec(open(os.path.join(AQ,'muebles3d.py'),encoding='utf8').read()); import time
from bpy_extras.object_utils import world_to_camera_view as wc
A=json.load(open(sys.argv[1])); SAL=os.path.abspath(sys.argv[2]); os.makedirs(SAL,exist_ok=True); t0=time.time(); estilo(A['estilo']); TE=A['techo'] or 2.45; ANC=A.get('ancho',1700); SOM=A.get('sombra',640)
for e in A['puestos']: pieza(e)
TODO=[e['n'] for e in A['puestos']]; SALA=[]
def plano(v,m):
    o=malla('sala',v,[(0,1,2,3)]); o.data.materials.append(m); SALA.append(o); return o
PARED=mat('pared','#e2dfd8',.95); PISO=mat('piso',A.get('piso','#b9b1a4'),1); TECHO=mat('techo','#c9c5bc',.95)
for m in(PARED,PISO,TECHO): m.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=0
x0,x1,y0,y1=A['caja']; plano([(x0,y0,0),(x1,y0,0),(x1,y1,0),(x0,y1,0)],PISO); plano([(x0,y0,TE),(x1,y0,TE),(x1,y1,TE),(x0,y1,TE)],TECHO)
for a,b in(((x0,y1),(x1,y1)),((x0,y0),(x0,y1)),((x1,y0),(x1,y1)),((x0,y0),(x1,y0))): plano([(*a,0),(*b,0),(*b,TE),(*a,TE)],PARED)
for e in A['puestos']: # la pared real que queda detrás del mueble
    if e['n'] in('sofa','tv','cama','refri','estufa','lavadora','escritorio','librero','cuadros','planta'):
        fx,fy=math.cos(e['a']),math.sin(e['a']); d=e['p']/2+.012; q=e['w']/2+.7; c=(e['x']-fx*d,e['y']-fy*d); plano([(c[0]-fy*-q,c[1]+fx*-q,0),(c[0]-fy*q,c[1]+fx*q,0),(c[0]-fy*q,c[1]+fx*q,TE),(c[0]-fy*-q,c[1]+fx*-q,TE)],PARED)
for l in A['luces']:
    if l['t']=='foco': q=D.lights.new('f','POINT'); q.shadow_soft_size=.09
    else: q=D.lights.new('f','AREA'); q.shape='RECTANGLE'; q.size=l['w']; q.size_y=l['h']
    q.energy=l['e']; q.color=l.get('c',(1,.955,.89)); o=D.objects.new('f',q); o.location=l['p']; o.visible_camera=False; o.visible_glossy=l['t']!='foco'
    if l['t']!='foco': o.rotation_euler=Vector(l['d']).to_track_quat('-Z','Y').to_euler()
    sc.collection.objects.link(o)
w=D.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[1].default_value=0
B=np.array(A['B']); C=(0,0,A['alto'])
def camara(espejo=False):
    c=D.cameras.new('c'); c.sensor_width=36; c.sensor_fit='HORIZONTAL'; c.lens=A['f']/A['W']*36; c.clip_start=.02; o=D.objects.new('cam',c); sc.collection.objects.link(o); r,ab,ad=(Vector(B[:,i]) for i in range(3)); loc=Vector(C)
    if espejo: S=lambda v:Vector((v.x,v.y,-v.z)); r,ad,loc=S(r),S(ad),S(loc); ab=-S(ab)
    m=Matrix((r,-ab,-ad)).transposed().to_4x4(); m.translation=loc; o.matrix_world=m; return o
CAM,ESP=camara(),camara(True)
def ver(cam=(),luz=(),sala=False):
    for n in TODO:
        for o in P[n]: o.hide_render=n not in luz and n not in cam; o.visible_camera=n in cam
    for o in SALA: o.visible_camera=sala
def saca(f,cam,ancho,sp):
    sc.camera=cam; sc.render.resolution_x=ancho; sc.render.resolution_y=round(ancho*A['H']/A['W']); cy.samples=sp; I=sc.render.image_settings; I.file_format='OPEN_EXR'; I.color_mode='RGBA'; I.color_depth='16'; sc.render.filepath=os.path.join(SAL,f); bpy.ops.render.render(write_still=True)
def borde(pts,cam,m=.012):
    q=[wc(sc,cam,Vector(p)) for p in pts]; q=[v for v in q if v.z>.05]; sc.render.use_border=True; sc.render.use_crop_to_border=False; g=lambda v:max(0,min(1,v)); sc.render.border_min_x=g(min(v.x for v in q)-m); sc.render.border_max_x=g(max(v.x for v in q)+m); sc.render.border_min_y=g(min(v.y for v in q)-m); sc.render.border_max_y=g(max(v.y for v in q)+m); return sc.render.border_max_x-sc.render.border_min_x>.01 and sc.render.border_max_y-sc.render.border_min_y>.01
def puntos(n):
    X.view_layer.update(); dg=X.evaluated_depsgraph_get(); return [e.matrix_world@Vector(b) for o in P[n] for e in(o.evaluated_get(dg),) for b in e.bound_box]
sc.render.resolution_x=A['W']; sc.render.resolution_y=A['H']
for e in A['puestos']:
    n=e['n']; ver([n],[n] if n=='alfombra' else TODO)
    if borde(puntos(n),CAM): saca(f'o_{n}.exr',CAM,ANC,40)
    if A.get('brillo',0)>.05 and n not in('alfombra','cuadros') and borde(puntos(n),ESP): saca(f'r_{n}.exr',ESP,ANC//2,20)
sc.render.use_border=False; ver((),(),True); saca('s_.exr',CAM,SOM,48)
vl=X.view_layer; print('MUEBLES',round(time.time()-t0),flush=True)
for e in A['puestos']:
    n=e['n']; ver((),[n],True); fx,fy=math.cos(e['a']),math.sin(e['a']); m=.75; W2,P2=e['w']/2+m,e['p']/2+m; borde([(e['x']+U*-fy+V*fx,e['y']+U*fx+V*fy,z) for U in(-W2,0,W2) for V in(-P2,0,P2) for z in(0,min(TE,e['h']+.5))],CAM); saca(f's_{n}.exr',CAM,SOM,48)
print('SOMBRAS',round(time.time()-t0),flush=True)
