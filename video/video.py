#!/usr/bin/env python3
"""Video vertical de cada ficha, hecho solo (lo corre .github/workflows/videos.yml de mh-fichas).

Usa el MISMO código de la app (index.html de este repositorio): si cambia el diseño del video en la app, cambia aquí también.
Solo toca datos que ya son públicos: propiedades.json, las fotos de cada ficha y los sonidos de este repositorio.

  video.py REPO_FICHAS            hace los que faltan y los sube uno por uno
  video.py REPO_FICHAS --local    igual, pero sin subir (para probar)
  video.py REPO_FICHAS --solo SLUG   solo esa ficha
DISENO: subirlo para que se vuelvan a hacer TODOS los videos (por ejemplo, si cambia el diseño)."""
import base64, hashlib, json, os, posixpath, re, shutil, subprocess, sys, tempfile, time
from playwright.sync_api import sync_playwright

DISENO = 4        # el de la página (video.mp4). Mario lo aprobó: no cambiarlo sin que lo pida
DISENO_REDES = 6  # el de historias y estados (redes.mp4)
# Instagram y WhatsApp vuelven a comprimir todo: el de redes sale con más calidad para que aguante, pero por debajo de 16 MB en 37 s. Color bt709, el que esperan esas apps
CAL_REDES = ['-vf', 'scale=in_color_matrix=bt601:in_range=pc:out_color_matrix=bt709:out_range=tv,format=yuv420p', '-preset', 'slow', '-crf', '19', '-maxrate', '3300k', '-bufsize', '6600k', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709']
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI); APP = os.path.dirname(AQUI)
REPO = os.path.abspath(sys.argv[1]); LOCAL = '--local' in sys.argv; SOLO = sys.argv[sys.argv.index('--solo') + 1] if '--solo' in sys.argv else ''
SITIO = 'https://www.mhfinancecr.com/'

def lee(p, d=None):
    try: return json.load(open(os.path.join(REPO, p), encoding='utf8'))
    except FileNotFoundError: return d
def git(*a, ok=False): return subprocess.run(['git', '-C', REPO, *a], check=not ok, capture_output=True, text=True)
def activos(): return [x for x in lee('propiedades.json', {}).get('items', []) if re.fullmatch(r'[a-z0-9-]+', x.get('slug', '')) and not x['slug'].endswith('-c')]
def ficha(slug): return os.path.join(REPO, slug, 'index.html')
_am = {}
def cierre(slug, L):
    """Foto de amenidades con la que cierra el video ('' = ninguna). Lo escogido queda en videos.json (am = [huella de la lista, foto]) para que no cambie solo."""
    h = hashlib.sha1(json.dumps(L).encode()).hexdigest()[:12]; g = ((lee('videos.json', {}).get('items') or {}).get(slug) or {}).get('am')
    if isinstance(g, list) and len(g) == 2 and g[0] == h and (g[1] in L[1:] or not g[1]): return g[1]
    if (slug, h) not in _am:
        try: import amenidad; i = amenidad.mejor([os.path.normpath(os.path.join(REPO, slug, p)) for p in L]); _am[slug, h] = L[i] if i > 0 else ''
        except Exception as e: print('aviso: amenidades', slug, repr(e)[:200], flush=True); _am[slug, h] = ''  # el video sale como siempre
    return _am[slug, h]
def lista(slug):
    m = re.search(r'var P=(\[.*?\]),i=0', open(ficha(slug), encoding='utf8').read()); return [p for p in json.loads(m.group(1)) if isinstance(p, str)] if m else []
def fotos(slug):
    """Las 8 primeras; si hay una de amenidades (piscina o gimnasio), va de última. Con recorrido propio las fotos no se usan."""
    L = lista(slug); c = cierre(slug, L) if len(L) > 1 and not recorrido(slug) else ''; return [p for p in L if p != c][:7] + [c] if c else L[:8]
def recorrido(slug):
    """Recorrido que Mario subió desde la app: slug/video/recorrido.{mp4,webm} + recorrido.json. Sin él, el video se hace con las fotos."""
    r = lee(slug + '/video/recorrido.json')
    if not isinstance(r, dict) or r.get('ext') not in ('mp4', 'webm') or not re.fullmatch(r'[a-z0-9]{6,12}', str(r.get('t', ''))): return None
    f = os.path.join(REPO, slug, 'video', 'recorrido.' + r['ext']); return dict(t=r['t'], voz=bool(r.get('voz')), m=str(r.get('m', 'a')), f=f) if os.path.isfile(f) else None
def clave(it, ph, rc=None, red=False):
    if rc: ph = ['recorrido', rc['t'], rc['voz'], rc['m']]
    c = ['op', 'tipo', 'titulo', 'zona', 'precioTexto', 'periodo', 'habitaciones', 'banos', 'parqueos', 'construccion', 'lote']
    v = [(it.get('nombre') or it.get(k)) if k == 'titulo' else it.get(k) for k in c]
    tb = it.get('tambien') or {}
    if tb.get('precioTexto'): v.append(['tambien', tb.get('op'), tb.get('precioTexto')])  # venta y alquiler (27 dic 2026): solo cambia la huella de esas propiedades; las demás no se rehacen
    return hashlib.sha1(json.dumps([['redes', DISENO_REDES] if red else DISENO, v, ph], ensure_ascii=False).encode()).hexdigest()[:12]
def precio(it): return (it.get('precioTexto') or '') + '|' + it['op']

HTML = open(os.path.join(APP, 'index.html'), encoding='utf8').read()
WEB = next(x for x in re.findall(r'<script>(.*?)</script>', HTML, re.S) if 'function bpForm(' in x and 'ponVideo:ponVideo' in x)
LOGO = '\n'.join(next(x for x in re.findall(r'<script>(.*?)</script>', HTML, re.S) if 'function ' + n in x) for n in ('logoDataURL', 'makeLogos'))
def corte(a, b):
    i = HTML.index(a); return HTML[i:HTML.index(b, i)]
DIB = corte('  // ---- Dibujo común: mismos colores', '  // ---- Arte de «Vendida»') + corte('  // Tiempos (ms). Arranca', '  // ---- Sonido: música de fondo')
VEL = {int(a): int(b) for a, b in re.findall(r'(\d):(\d+)', re.search(r'VM_R=\{([^}]*)\}', HTML).group(1))}
CLIC, FIN, NOTA = int(re.search(r'VD_CLIC=(\d+)', HTML).group(1)), int(re.search(r'VM_FIN=(\d+)', HTML).group(1)), 1
PAG = '<!doctype html><meta charset="utf-8"><style>@font-face{font-family:"Plus Jakarta Sans";font-weight:200 800;src:url(/a/video/plus-jakarta-sans-latin-ext-wght-normal.woff2);unicode-range:U+0100-02BA,U+20A0-20C0}@font-face{font-family:"Plus Jakarta Sans";font-weight:200 800;src:url(/a/video/plus-jakarta-sans-latin-wght-normal.woff2)}</style><body>'

ARMA = r"""async([cod,it,P,seg,tour,red])=>{ for(const w of [500,600,700,800]) await document.fonts.load(w+' 40px "Plus Jakarta Sans"','Aa₡$'); const LG=window.LGG||(window.LGG=await new Promise(r=>MHTrends.makeLogos(r)));
 window.V=await (new Function('MHWEB','state','num','D0','P','tour','red',cod+`;VD.seg=${seg};return (async()=>{ const I=MHWEB.I, mil=v=>v>=10000?String(Math.round(v/1000)/10).replace('.',',')+' ha':String(Math.round(v)).replace(/\\B(?=(\\d{3})+(?!\\d))/g,'.')+' m²', sp=[];
 [['habitaciones',I.bed],['banos',I.bath],['parqueos',I.car]].forEach(a=>{ if(D0[a[0]]) sp.push([a[1],String(D0[a[0]]),'']); }); if(D0.construccion) sp.push([I.cons,mil(D0.construccion),'']); if(D0.lote) sp.push([I.lote,mil(D0.lote),'']);
 const D={red,op:D0.op,etq:(D0.tipo?D0.tipo+' en ':'En ')+(D0.op==='venta'?'venta':'alquiler'),zona:MHWEB.coZ(D0),nombre:D0.nombre||D0.titulo,precio:D0.precioTexto,mes:D0.periodo==='mes'&&/\\d/.test(D0.precioTexto||''),tamb:(D0.tambien&&D0.tambien.precioTexto)?'También en '+(D0.tambien.op==='venta'?'venta':'alquiler')+' · '+D0.tambien.precioTexto+(D0.tambien.periodo==='mes'?' / mes':''):'',sp};
 const F=[]; for(const u of P){ const im=new Image(); im.src='/f/'+D0.slug+'/'+u; await im.decode(); const q=Math.min(1,4200/Math.max(im.width,im.height)), c=document.createElement('canvas'); c.width=Math.round(im.width*q); c.height=Math.round(im.height*q); c.getContext('2d').drawImage(im,0,0,c.width,c.height); F.push(c); }
 let pon=null; if(tour){ const v=document.createElement('canvas'); v.width=v.videoWidth=1080; v.height=v.videoHeight=1920; let ult=-1; pon=async i=>{ i=Math.max(1,Math.min(tour.n,i)); if(i===ult) return; ult=i; const b=await createImageBitmap(await (await fetch('/r/'+String(i).padStart(5,'0')+'.jpg')).blob()); v.getContext('2d').drawImage(b,0,0,1080,1920); b.close(); }; await pon(1); F.splice(0,F.length,v); D.v=v; D.tf=tour.tf; }
 const pan=vdPanel(D), fin=vdFin(D,F), c=document.createElement('canvas'); c.width=1080; c.height=1920; const x=c.getContext('2d'); return {total:tour?tour.tf+VD.fin:vdTotal(F.length),cuadro:async (t,q)=>{ if(pon) await pon(Math.floor(t*.03)+1); vdCuadro(x,F,D,pan,fin,t); return c.toDataURL('image/jpeg',q||.93).split(',')[1]; }}; })()`))(MHWEB,{logoWhite:LG.white},()=>'',it,P,tour,red); return V.total; }"""
# La misma mezcla de vdSonido, fuera de línea
SONIDO = r"""async([k,vel,tf,T,clic,fin,voz])=>{ const ac=new OfflineAudioContext(2,Math.ceil(T*44100),44100), de=async u=>ac.decodeAudioData(await (await fetch('/a/'+u)).arrayBuffer()), [m,n,b,c,w]=await Promise.all([k?'pista-'+k+'.mp3':'fondo.mp3',k?'final-'+k+'.mp3':'fondo.mp3','timbre.mp3','clic.wav','mensaje.mp3'].map(de));
 const gm=ac.createGain(), go=ac.createGain(); gm.connect(ac.destination); go.connect(ac.destination); const toca=(x,v,s,t)=>{ const q=ac.createBufferSource(), g=ac.createGain(); q.buffer=x; g.gain.value=v; q.connect(g); g.connect(s); q.start(t); };
 const V=voz?.3:.9, G=voz&&k?.6:k?1:.62; let E=tf-2.6; if(k){ const q=60/vel, a0=.03; E=a0+Math.round((tf+fin)/q)*q; toca(m,1,gm,a0); gm.gain.setValueAtTime(V,0); gm.gain.setValueAtTime(V,E-.012); gm.gain.linearRampToValueAtTime(0,E+.12); } go.gain.setValueAtTime(G,0); go.gain.setValueAtTime(G,T-2.2); go.gain.linearRampToValueAtTime(0,T-.1);
 if(voz){ const vz=await ac.decodeAudioData(await (await fetch('/r/voz.wav')).arrayBuffer()), g=ac.createGain(), q=ac.createBufferSource(); q.buffer=vz; q.connect(g); g.connect(ac.destination); g.gain.setValueAtTime(0,0); g.gain.linearRampToValueAtTime(1,.9); g.gain.setValueAtTime(1,tf-.3); g.gain.linearRampToValueAtTime(0,tf+1.1); q.start(0); }
 toca(n,1,go,E); toca(b,.42,ac.destination,tf+.95); toca(w,.5,ac.destination,tf+4.95); toca(c,.8,ac.destination,tf+clic);
 const r=await ac.startRendering(), L=r.getChannelData(0), R=r.getChannelData(1), o=new Int16Array(L.length*2), z=v=>Math.max(-1,Math.min(1,v))*32767; for(let i=0;i<L.length;i++){ o[2*i]=z(L[i]); o[2*i+1]=z(R[i]); } let s=''; const u=new Uint8Array(o.buffer); for(let i=0;i<u.length;i+=32768) s+=String.fromCharCode(...u.subarray(i,i+32768)); return btoa(s); }"""

# ---- Fotos nítidas (pedido de Mario, 24 dic 2026): las fotos publicadas se cambian por una versión más grande y nítida, con el mismo nombre; la usan la ficha, la de corredores y el video
LARGO, PESO = 2048, 950000
def huella(f): return hashlib.sha1(open(f, 'rb').read()).hexdigest()[:12]
def todas(slug):
    o = []
    for s in (slug, slug + '-c'):
        f = os.path.join(REPO, s, 'index.html')
        if not os.path.isfile(f): continue
        m = re.search(r'var P=(\[.*?\]),i=0', open(f, encoding='utf8').read())
        for p in json.loads(m.group(1)) if m else []:
            q = os.path.relpath(os.path.normpath(os.path.join(REPO, s, p)), REPO) if isinstance(p, str) else ''
            if q and not q.startswith('..') and re.search(r'\.(jpe?g|webp)$', q) and os.path.isfile(os.path.join(REPO, q)) and q not in o: o.append(q)
    return o
def mejora_fotos(it):
    """Una sola vez por foto: nitidas.json (raíz de mh-fichas) guarda la huella de las ya mejoradas. La foto original de Mario sigue en su aparato."""
    import nitidez, cv2
    H = lee('nitidas.json', {'v': 1, 'fotos': {}})['fotos']; L = [q for q in todas(it['slug']) if H.get(q) != huella(os.path.join(REPO, q))]
    if not L: return False
    t0 = time.time(); N = {}
    for q in L:
        f = os.path.join(REPO, q); a = huella(f); im = cv2.imread(f)
        if im is None: continue
        z = nitidez.mejora(im, LARGO); w = q.endswith('.webp')
        if z is im: N[q] = (a, open(f, 'rb').read()); continue  # ya venía grande
        for c in (84, 79, 74, 68, 60):
            b = cv2.imencode('.webp' if w else '.jpg', z, [cv2.IMWRITE_WEBP_QUALITY, c] if w else [cv2.IMWRITE_JPEG_QUALITY, c, cv2.IMWRITE_JPEG_PROGRESSIVE, 1, cv2.IMWRITE_JPEG_OPTIMIZE, 1])[1].tobytes()
            if len(b) <= PESO: break
        N[q] = (a, b)
    def cambia():
        J = lee('nitidas.json', {'v': 1, 'fotos': {}}); n = 0
        for q, (a, b) in N.items():
            f = os.path.join(REPO, q)
            if os.path.isfile(f) and huella(f) == a: open(f, 'wb').write(b); J['fotos'][q] = hashlib.sha1(b).hexdigest()[:12]; n += 1
        J['fotos'] = {q: h for q, h in sorted(J['fotos'].items()) if os.path.isfile(os.path.join(REPO, q))}
        json.dump(J, open(os.path.join(REPO, 'nitidas.json'), 'w', encoding='utf8'), separators=(',', ':')); return n > 0
    ok = sube('Fotos más nítidas: ' + it['titulo'] + ' (' + it['slug'][-4:] + ')', cambia); print('fotos:', it['slug'], len(N), 'en', round(time.time() - t0), 's', flush=True); return ok
RD = [None]  # carpeta con los cuadros del recorrido que se está armando
def hace(pg, it, ph, dest, rc=None, red=False):
    k = int(re.sub(r'\D', '', it['slug'][-4:]) or 0) % 3 + 1; off = FIN; tour = None; voz = False
    if rc:
        if rc['m'] in ('0', '1', '2', '3'): k = int(rc['m'])
        RD[0] = d = os.path.join(dest, 'r'); os.makedirs(d)
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-t', '95', '-i', rc['f'], '-an', '-vf', 'fps=30,scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920', '-q:v', '3', os.path.join(d, '%05d.jpg')], check=True)
        n = len(os.listdir(d))
        if n < 60: raise RuntimeError('recorrido vacío o dañado')
        if rc['voz']: voz = subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-t', '95', '-i', rc['f'], '-vn', '-ar', '44100', '-ac', '2', os.path.join(d, 'voz.wav')]).returncode == 0
        # igual que vmTour: el final se corre un poco para que la música termine en un compás completo
        tf = n / 30 * 1000 - 1300
        if k:
            bar = 240000 / VEL[k]; E = max(1, int((tf + 900) // bar)) * bar
            if E >= tf - 300 or E + 300 < 2700: off = E - tf
            else: tf, off = E + 300, -300
        tour = {'n': n, 'tf': tf}; T = pg.evaluate(ARMA, [DIB, it, [], 3300, tour, red])
    else:
        bar = 240000 / VEL[k]; n = len(ph)
        tf = max(1, round((200 + n * 3300 + FIN) / bar)) * bar - FIN  # las fotos se ajustan para que la música termine en un compás completo
        T = pg.evaluate(ARMA, [DIB, it, ph, (tf - 200) / n, None, red])
    N = int(T / 1000 * 30)
    raw = os.path.join(dest, 's.raw'); open(raw, 'wb').write(base64.b64decode(pg.evaluate(SONIDO, [k, VEL.get(k, 0), tf / 1000, T / 1000, CLIC / 1000, off / 1000, voz])))
    tope = min(3300, int(15.6e6 * 8 / (T / 1000) / 1000) - 135); cal = [('%dk' % tope) if v == '3300k' else ('%dk' % (2 * tope)) if v == '6600k' else v for v in CAL_REDES]  # menos de 16 MB aunque dure más
    ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', '30', '-c:v', 'mjpeg', '-i', '-', '-f', 's16le', '-ar', '44100', '-ac', '2', '-i', raw, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', *(cal if red else ['-preset', 'slow', '-crf', '22', '-maxrate', '4500k', '-bufsize', '9000k']), '-pix_fmt', 'yuv420p', '-g', '60', '-c:a', 'aac', '-b:a', '128k', '-movflags', '+faststart', os.path.join(dest, 'redes.mp4' if red else 'video.mp4')], stdin=subprocess.PIPE)
    for a in range(0, N, 10):
        for d in pg.evaluate("async([a,b,q])=>{const o=[];for(let i=a;i<b;i++)o.push(await V.cuadro(i*1000/30,q));return o}", [a, min(N, a + 10), .98 if red else .97]): ff.stdin.write(base64.b64decode(d))
    ff.stdin.close()
    if ff.wait(): raise RuntimeError('ffmpeg')
    if not red: open(os.path.join(dest, 'portada.jpg'), 'wb').write(base64.b64decode(pg.evaluate('V.cuadro(2600,.8)')))
    os.remove(raw)
    return round(T / 1000, 1)

def pone(pg, it, v, solo_ver=False):
    f = ficha(it['slug']); h = open(f, encoding='utf8').read()
    if 'name="mh-estado"' in h: return False
    url = SITIO + it['slug'] + '/'; o = pg.evaluate('([h,v])=>MHWEB.ponVideo(h,v)', [h, dict(t=v['t'], d=v['d'], titulo=it.get('titulo') or '', url=url)])
    if '<!--mhv-->' not in o: raise RuntimeError('la ficha no tiene dónde poner el video')
    if solo_ver: return o == h
    open(f, 'w', encoding='utf8').write(o); return True
def guarda(V):
    V['items'] = dict(sorted(V['items'].items())); json.dump({'v': 1, 'items': V['items']}, open(os.path.join(REPO, 'videos.json'), 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))
def al_dia():
    if not LOCAL: git('fetch', '-q', 'origin', 'main'); git('reset', '-q', '--hard', 'origin/main')

def sube(msg, fn):
    """fn() hace los cambios sobre lo último de main; si alguien publicó mientras tanto, se vuelve a hacer."""
    for n in range(6):
        al_dia()
        if fn() is False: return False
        if LOCAL: return True
        git('add', '-A')
        if not git('status', '--porcelain').stdout.strip(): return True
        git('commit', '-q', '-m', msg)
        if git('push', '-q', 'origin', 'HEAD:main', ok=True).returncode == 0: return True
        time.sleep(3 + 4 * n)
    raise RuntimeError('no se pudo subir')

_pub = 0
def publica(fuerza=False):
    """Lo que sube el armador automático no hace que GitHub Pages se actualice solo: hay que pedirlo (sin pasarse de unas 10 veces por hora)."""
    global _pub
    if LOCAL or not os.environ.get('GITHUB_REPOSITORY') or (not fuerza and time.time() - _pub < 480): return
    _pub = time.time(); r = subprocess.run(['gh', 'api', '-X', 'POST', 'repos/%s/pages/builds' % os.environ['GITHUB_REPOSITORY']], capture_output=True, text=True); print('  página:', 'en camino' if r.returncode == 0 else r.stderr.strip()[:200], flush=True)

# ---- Videos para historias, fuera de la página (GitHub Pages tiene un límite de 1 GB). Viven en la rama «redes» del mismo repositorio, sin historial:
# archivo <slug>.<sello>.mp4; videos.json lo anota en `rb`. La app lo baja de raw.githubusercontent.com. Solo se sube el video nuevo: los demás se conservan por su huella.
RAMA = 'redes'
def api(m, ruta, datos=None, falta=False):
    c = ['gh', 'api', '-X', m, 'repos/%s/%s' % (os.environ['GITHUB_REPOSITORY'], ruta)] + (['--input', '-'] if datos is not None else [])
    for n in range(4):
        r = subprocess.run(c, input=json.dumps(datos) if datos is not None else None, capture_output=True, text=True)
        if r.returncode == 0: return json.loads(r.stdout or '{}')
        if falta and 'HTTP 404' in r.stderr: return None
        time.sleep(5 + 10 * n)
    raise RuntimeError('GitHub: ' + r.stderr.strip()[:200])
SIN_RAMA = not os.environ.get('GITHUB_REPOSITORY')  # pruebas en una computadora
def rama():
    if not api('GET', 'git/matching-refs/heads/' + RAMA): return {}
    t = api('GET', 'git/trees/%s?recursive=1' % RAMA)
    return {x['path']: x['sha'] for x in t['tree'] if x['type'] == 'blob'}
def rama_pone(T, msg):
    if not T: return  # nunca dejar la rama vacía
    t = api('POST', 'git/trees', {'tree': [{'path': p, 'mode': '100644', 'type': 'blob', 'sha': h} for p, h in sorted(T.items())]})
    c = api('POST', 'git/commits', {'message': msg, 'tree': t['sha'], 'parents': []})
    if api('GET', 'git/matching-refs/heads/' + RAMA): api('PATCH', 'git/refs/heads/' + RAMA, {'sha': c['sha'], 'force': True})
    else: api('POST', 'git/refs', {'ref': 'refs/heads/' + RAMA, 'sha': c['sha']})
def rama_sube(slug, t, archivo):
    n = '%s.%s.mp4' % (slug, t)
    if SIN_RAMA: return n
    h = api('POST', 'git/blobs', {'content': base64.b64encode(open(archivo, 'rb').read()).decode(), 'encoding': 'base64'})['sha']
    T = rama(); T[n] = h; rama_pone(T, 'Videos para historias'); return n  # el anterior se borra después, en rama_limpia
def rama_limpia():
    """Borra de la rama lo que videos.json ya no usa (propiedades cerradas y versiones viejas)."""
    if SIN_RAMA: return
    U = {s: v.get('rb') for s, v in lee('videos.json', {'items': {}})['items'].items()}; T = rama(); hace1h = time.time() - 3600
    def queda(p):
        a = U.get(p.rsplit('.', 2)[0]); return a == p or (a and int(a.rsplit('.', 2)[1], 36) / 1000 > hace1h)  # el anterior aguanta una hora: la app puede tener la lista vieja
    Q = {p: h for p, h in T.items() if queda(p)}
    if Q and len(Q) != len(T): rama_pone(Q, 'Videos para historias'); print('historias viejas quitadas:', len(T) - len(Q), flush=True)

def main():
    with sync_playwright() as p:
        b = p.chromium.launch(); pg = b.new_page()
        def ruta(r):
            u = r.request.url.split('?')[0].split('mh.test', 1)[1]; base, x = (REPO, u[3:]) if u.startswith('/f/') else (APP, u[3:]) if u.startswith('/a/') else (RD[0], u[3:]) if u.startswith('/r/') and RD[0] else ('', '')
            q = os.path.normpath(os.path.join(base, x)) if base else ''
            if u == '/': r.fulfill(body=PAG, content_type='text/html; charset=utf-8')
            elif q.startswith(base + os.sep) and os.path.isfile(q): r.fulfill(path=q)
            else: r.abort()
        pg.route('**/*', ruta); pg.goto('https://mh.test/'); pg.add_script_tag(content=LOGO); pg.add_script_tag(content=WEB)
        al_dia(); hechos = fallas = 0; cambios = False
        def limpia():
            V = lee('videos.json', {'v': 1, 'items': {}}); A = {x['slug'] for x in activos()}; fuera = [s for s in V['items'] if s not in A]
            if not A or not fuera: return False
            for s in fuera: V['items'].pop(s); shutil.rmtree(os.path.join(REPO, s, 'video'), ignore_errors=True); print('quitado:', s)
            guarda(V)
        if sube('Quitar videos de propiedades que ya no están disponibles', limpia): cambios = True
        for it in sorted(activos(), key=lambda x: str(x.get('actualizado') or ''), reverse=True):
            s = it['slug']
            if SOLO and s != SOLO: continue
            try:
                if mejora_fotos(it): cambios = True; publica()
            except Exception as e: fallas += 1; print('FALLA fotos', s, repr(e)[:400], flush=True)  # el video sale con las fotos como están
            try:
                ph = fotos(s); rc = recorrido(s); v = lee('videos.json', {'items': {}})['items'].get(s)
                if not ph and not rc: print('sin fotos:', s); continue
                k = clave(it, ph, rc)
                if v and v['k'] == k:
                    if pone(pg, it, v, True): continue
                    def otra():
                        a = next((x for x in activos() if x['slug'] == s), None); w = lee('videos.json')['items'].get(s); return False if not a or not w or pone(pg, a, w, True) else pone(pg, a, w)
                    if sube('Volver a poner el video: ' + it['titulo'], otra): cambios = True; print('puesto otra vez:', s, flush=True)
                    continue
                t0 = time.time(); tmp = tempfile.mkdtemp(); d = hace(pg, it, ph, tmp, rc); t = format36(int(time.time() * 1000))
                def nuevo():
                    a = next((x for x in activos() if x['slug'] == s), None)
                    if not a or clave(a, fotos(s), recorrido(s)) != k: return False  # cambió o se cerró mientras se hacía
                    w = {'k': k, 't': t, 'd': d, 'p': precio(a)}
                    if rc: w['r'] = rc['t']
                    else: L = lista(s); w['am'] = [hashlib.sha1(json.dumps(L).encode()).hexdigest()[:12], cierre(s, L)]
                    if pone(pg, a, w) is False: return False
                    w.update({x: y for x, y in (lee('videos.json', {'items': {}})['items'].get(s) or {}).items() if x in ('rk', 'rt', 'rb')})  # el de historias sigue disponible mientras se rehace
                    q = os.path.join(REPO, s, 'video'); os.makedirs(q, exist_ok=True)
                    for f in ('video.mp4', 'portada.jpg'): shutil.copy(os.path.join(tmp, f), q)
                    V = lee('videos.json', {'v': 1, 'items': {}}); V['items'][s] = w; guarda(V)
                ok = sube('Video: ' + it['titulo'] + ' (' + s[-4:] + ')', nuevo); print(('hecho (recorrido):' if rc else 'hecho:') if ok else 'cambió mientras tanto:', s, d, 's', os.path.getsize(os.path.join(tmp, 'video.mp4')) // 1024, 'KB en', round(time.time() - t0), 's', flush=True); shutil.rmtree(tmp)
                if ok: hechos += 1; cambios = True; publica()
            except Exception as e: fallas += 1; print('FALLA', s, repr(e)[:400], flush=True)
        # Los que todavía están dentro de la página pasan a la rama «redes», sin volver a hacerlos
        for s, v in sorted(lee('videos.json', {'items': {}})['items'].items()):
            q = os.path.join(REPO, s, 'video', 'redes.mp4')
            if v.get('rb') or not v.get('rt') or not os.path.isfile(q): continue
            try:
                n = rama_sube(s, v['rt'], q)
                def pasa():
                    V = lee('videos.json', {'v': 1, 'items': {}}); w = V['items'].get(s)
                    if not w or w.get('rt') != v['rt']: return False
                    w['rb'] = n; guarda(V); os.remove(q)
                if sube('Video para historias fuera de la página: ' + s[-4:], pasa): cambios = True; print('pasado a la rama:', s, flush=True)
            except Exception as e: fallas += 1; print('FALLA rama', s, repr(e)[:400], flush=True)
        # Segunda vuelta: el de historias y estados (rama «redes» + rk, rt y rb en videos.json). No toca la ficha
        for it in sorted(activos(), key=lambda x: str(x.get('actualizado') or ''), reverse=True):
            s = it['slug']
            if SOLO and s != SOLO: continue
            try:
                ph = fotos(s); rc = recorrido(s); v = lee('videos.json', {'items': {}})['items'].get(s); k = clave(it, ph, rc, True)
                if not v or (not ph and not rc) or v.get('rk') == k: continue
                t0 = time.time(); tmp = tempfile.mkdtemp(); hace(pg, it, ph, tmp, rc, True); t = format36(int(time.time() * 1000)); n = rama_sube(s, t, os.path.join(tmp, 'redes.mp4'))
                def redes():
                    a = next((x for x in activos() if x['slug'] == s), None); V = lee('videos.json', {'v': 1, 'items': {}})
                    if not a or s not in V['items'] or clave(a, fotos(s), recorrido(s), True) != k: return False
                    V['items'][s].update(rk=k, rt=t, rb=n); guarda(V); q = os.path.join(REPO, s, 'video', 'redes.mp4'); os.path.isfile(q) and os.remove(q)
                ok = sube('Video para redes: ' + it['titulo'] + ' (' + s[-4:] + ')', redes); print('redes:' if ok else 'cambió mientras tanto:', s, os.path.getsize(os.path.join(tmp, 'redes.mp4')) // 1024, 'KB en', round(time.time() - t0), 's', flush=True); shutil.rmtree(tmp)
                if ok: hechos += 1; cambios = True; publica()
            except Exception as e: fallas += 1; print('FALLA redes', s, repr(e)[:400], flush=True)
        try: rama_limpia()
        except Exception as e: print('aviso: no se limpió la rama', repr(e)[:200], flush=True)  # se vuelve a intentar la próxima vez
        if cambios: publica(True)
        print('listo:', hechos, 'videos,', fallas, 'fallas'); sys.exit(1 if fallas else 0)
def format36(n):
    o = ''
    while n: n, r = divmod(n, 36); o = '0123456789abcdefghijklmnopqrstuvwxyz'[r] + o
    return o
if __name__ == '__main__': main()
