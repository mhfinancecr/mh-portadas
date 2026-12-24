"""Lo común de lista.py y muebles.py (sin programas extra). Necesita REPO."""
import hashlib, json, os, re
DISENO_MUE=1  # subirlo para que se vuelvan a hacer todos
def lee(p,d=None):
    try: return json.load(open(os.path.join(REPO,p),encoding='utf8'))
    except (FileNotFoundError,ValueError): return d
def activos(): return [x for x in (lee('propiedades.json') or {}).get('items',[]) if re.fullmatch(r'[a-z0-9-]+',x.get('slug','')) and not x['slug'].endswith('-c')]
def fotos(slug):
    m=re.search(r'var P=(\[.*?\]),i=0',open(os.path.join(REPO,slug,'index.html'),encoding='utf8').read()); return [p for p in json.loads(m.group(1)) if isinstance(p,str)] if m else []
def opcion(slug): o=((lee('muebles.json') or {}).get('items') or {}).get(slug) or {}; return o.get('si',True) is not False,int(o.get('est') or 0)
def clave(ph,est,slug): return hashlib.sha1(json.dumps([DISENO_MUE,ph,est,(((lee('muebles.json') or {}).get('items') or {}).get(slug) or {}).get('no') or []]).encode()).hexdigest()[:12]
def hecho(slug): return lee(slug+'/video/muebles.json') or {}
def estilos():
    "1, 2 o 3 para cada propiedad: el que pidió Mario; si no, el que ya tenía; las nuevas reciben el menos usado, así van rotando"
    A=sorted(activos(),key=lambda x:(str(x.get('actualizado') or ''),x['slug'])); E={}; n={1:0,2:0,3:0}
    for x in A:
        s=x['slug']; p=opcion(s)[1]; h=hecho(s); e=p if p in n else h.get('est') if h.get('est') in n and not h.get('fijo') else 0
        if e: E[s]=e; n[e]+=bool(h.get('clips')) or not h
    for x in A:
        if x['slug'] not in E: e=min(n,key=lambda k:(n[k],k)); E[x['slug']]=e; n[e]+=1
    return E
def pendiente(x,E):
    s=x['slug']; h=hecho(s); si,_=opcion(s)
    if not si: return bool(h)
    ph=fotos(s); return len(ph)>1 and h.get('k')!=clave(ph,E[s],s)
