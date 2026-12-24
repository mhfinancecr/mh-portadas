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

DISENO = 1
AQUI = os.path.dirname(os.path.abspath(__file__)); APP = os.path.dirname(AQUI)
REPO = os.path.abspath(sys.argv[1]); LOCAL = '--local' in sys.argv; SOLO = sys.argv[sys.argv.index('--solo') + 1] if '--solo' in sys.argv else ''
SITIO = 'https://www.mhfinancecr.com/'

def lee(p, d=None):
    try: return json.load(open(os.path.join(REPO, p), encoding='utf8'))
    except FileNotFoundError: return d
def git(*a, ok=False): return subprocess.run(['git', '-C', REPO, *a], check=not ok, capture_output=True, text=True)
def activos(): return [x for x in lee('propiedades.json', {}).get('items', []) if re.fullmatch(r'[a-z0-9-]+', x.get('slug', '')) and not x['slug'].endswith('-c')]
def ficha(slug): return os.path.join(REPO, slug, 'index.html')
def fotos(slug):
    m = re.search(r'var P=(\[.*?\]),i=0', open(ficha(slug), encoding='utf8').read()); return [p for p in json.loads(m.group(1)) if isinstance(p, str)][:8] if m else []
def clave(it, ph):
    c = ['op', 'tipo', 'titulo', 'zona', 'precioTexto', 'periodo', 'habitaciones', 'banos', 'parqueos', 'construccion', 'lote']
    return hashlib.sha1(json.dumps([DISENO, [it.get(k) for k in c], ph], ensure_ascii=False).encode()).hexdigest()[:12]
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

ARMA = r"""async([cod,it,P,seg])=>{ for(const w of [500,600,700,800]) await document.fonts.load(w+' 40px "Plus Jakarta Sans"','Aa₡$'); const LG=window.LGG||(window.LGG=await new Promise(r=>MHTrends.makeLogos(r)));
 window.V=await (new Function('MHWEB','state','num','D0','P',cod+`;VD.seg=${seg};return (async()=>{ const I=MHWEB.I, mil=v=>v>=10000?String(Math.round(v/1000)/10).replace('.',',')+' ha':String(Math.round(v)).replace(/\\B(?=(\\d{3})+(?!\\d))/g,'.')+' m²', sp=[];
 [['habitaciones',I.bed],['banos',I.bath],['parqueos',I.car]].forEach(a=>{ if(D0[a[0]]) sp.push([a[1],String(D0[a[0]]),'']); }); if(D0.construccion) sp.push([I.cons,mil(D0.construccion),'']); if(D0.lote) sp.push([I.lote,mil(D0.lote),'']);
 const D={op:D0.op,etq:(D0.tipo?D0.tipo+' en ':'En ')+(D0.op==='venta'?'venta':'alquiler'),zona:MHWEB.coZ(D0),nombre:D0.titulo,precio:D0.precioTexto,mes:D0.periodo==='mes'&&/\\d/.test(D0.precioTexto||''),sp};
 const F=[]; for(const u of P){ const im=new Image(); im.src='/f/'+D0.slug+'/'+u; await im.decode(); const q=Math.min(1,2600/Math.max(im.width,im.height)), c=document.createElement('canvas'); c.width=Math.round(im.width*q); c.height=Math.round(im.height*q); c.getContext('2d').drawImage(im,0,0,c.width,c.height); F.push(c); }
 const pan=vdPanel(D), fin=vdFin(D,F), c=document.createElement('canvas'); c.width=1080; c.height=1920; const x=c.getContext('2d'); return {og:()=>MHWEB.ogCanvas(F[0],D0,state.logoWhite,true).toDataURL('image/jpeg',.84).split(',')[1],total:vdTotal(F.length),cuadro:(t,q)=>{ vdCuadro(x,F,D,pan,fin,t); return c.toDataURL('image/jpeg',q||.93).split(',')[1]; }}; })()`))(MHWEB,{logoWhite:LG.white},()=>'',it,P); return V.total; }"""
# La misma mezcla de vdSonido, fuera de línea
SONIDO = r"""async([k,vel,tf,T,clic,fin])=>{ const ac=new OfflineAudioContext(2,Math.ceil(T*44100),44100), de=async u=>ac.decodeAudioData(await (await fetch('/a/'+u)).arrayBuffer()), [m,n,b,c,w]=await Promise.all(['pista-'+k+'.mp3','final-'+k+'.mp3','timbre.mp3','clic.wav','mensaje.mp3'].map(de));
 const gm=ac.createGain(), go=ac.createGain(); gm.connect(ac.destination); go.connect(ac.destination); const toca=(x,v,s,t)=>{ const q=ac.createBufferSource(), g=ac.createGain(); q.buffer=x; g.gain.value=v; q.connect(g); g.connect(s); q.start(t); };
 const q=60/vel, a0=.03, E=a0+Math.round((tf+fin)/q)*q; toca(m,1,gm,a0); gm.gain.setValueAtTime(.9,0); gm.gain.setValueAtTime(.9,E-.012); gm.gain.linearRampToValueAtTime(0,E+.12); go.gain.setValueAtTime(1,0); go.gain.setValueAtTime(1,T-2.2); go.gain.linearRampToValueAtTime(0,T-.1);
 toca(n,1,go,E); toca(b,.42,ac.destination,tf+.95); toca(w,.5,ac.destination,tf+4.95); toca(c,.8,ac.destination,tf+clic);
 const r=await ac.startRendering(), L=r.getChannelData(0), R=r.getChannelData(1), o=new Int16Array(L.length*2), z=v=>Math.max(-1,Math.min(1,v))*32767; for(let i=0;i<L.length;i++){ o[2*i]=z(L[i]); o[2*i+1]=z(R[i]); } let s=''; const u=new Uint8Array(o.buffer); for(let i=0;i<u.length;i+=32768) s+=String.fromCharCode(...u.subarray(i,i+32768)); return btoa(s); }"""

def hace(pg, it, ph, dest):
    k = int(re.sub(r'\D', '', it['slug'][-4:]) or 0) % 3 + 1; bar = 240000 / VEL[k]; n = len(ph)
    tf = max(1, round((200 + n * 3300 + FIN) / bar)) * bar - FIN  # las fotos se ajustan para que la música termine en un compás completo
    T = pg.evaluate(ARMA, [DIB, it, ph, (tf - 200) / n]); N = int(T / 1000 * 30)
    raw = os.path.join(dest, 's.raw'); open(raw, 'wb').write(base64.b64decode(pg.evaluate(SONIDO, [k, VEL[k], tf / 1000, T / 1000, CLIC / 1000, FIN / 1000])))
    ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', '30', '-c:v', 'mjpeg', '-i', '-', '-f', 's16le', '-ar', '44100', '-ac', '2', '-i', raw, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'medium', '-crf', '25', '-maxrate', '3500k', '-bufsize', '7000k', '-pix_fmt', 'yuv420p', '-g', '60', '-c:a', 'aac', '-b:a', '128k', '-movflags', '+faststart', os.path.join(dest, 'video.mp4')], stdin=subprocess.PIPE)
    for a in range(0, N, 10):
        for d in pg.evaluate("([a,b])=>{const o=[];for(let i=a;i<b;i++)o.push(V.cuadro(i*1000/30));return o}", [a, min(N, a + 10)]): ff.stdin.write(base64.b64decode(d))
    ff.stdin.close()
    if ff.wait(): raise RuntimeError('ffmpeg')
    open(os.path.join(dest, 'portada.jpg'), 'wb').write(base64.b64decode(pg.evaluate('V.cuadro(2600,.8)'))); open(os.path.join(dest, 'og.jpg'), 'wb').write(base64.b64decode(pg.evaluate('V.og()'))); os.remove(raw)
    return round(T / 1000, 1)

def pone(pg, it, v):
    f = ficha(it['slug']); h = open(f, encoding='utf8').read()
    if 'name="mh-estado"' in h: return False
    url = SITIO + it['slug'] + '/'; o = pg.evaluate('([h,v])=>MHWEB.ponVideo(h,v)', [h, dict(t=v['t'], d=v['d'], titulo=it.get('titulo') or '', url=url, og=url + 'video/og.jpg?v=' + v['t'])])
    if '<!--mhv-->' not in o: raise RuntimeError('la ficha no tiene dónde poner el video')
    open(f, 'w', encoding='utf8').write(o); return True
def puesto(slug, v): return ('video/video.mp4?v=' + v['t'] + '"') in open(ficha(slug), encoding='utf8').read()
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

def main():
    with sync_playwright() as p:
        b = p.chromium.launch(); pg = b.new_page()
        def ruta(r):
            u = r.request.url.split('?')[0].split('mh.test', 1)[1]; base, x = (REPO, u[3:]) if u.startswith('/f/') else (APP, u[3:]) if u.startswith('/a/') else ('', '')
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
                ph = fotos(s); v = lee('videos.json', {'items': {}})['items'].get(s)
                if not ph: print('sin fotos:', s); continue
                k = clave(it, ph)
                if v and v['k'] == k:
                    if puesto(s, v): continue
                    def otra():
                        a = next((x for x in activos() if x['slug'] == s), None); w = lee('videos.json')['items'].get(s); return False if not a or not w or puesto(s, w) else pone(pg, a, w)
                    if sube('Volver a poner el video: ' + it['titulo'], otra): cambios = True; print('puesto otra vez:', s, flush=True)
                    continue
                t0 = time.time(); tmp = tempfile.mkdtemp(); d = hace(pg, it, ph, tmp); t = format36(int(time.time() * 1000))
                def nuevo():
                    a = next((x for x in activos() if x['slug'] == s), None)
                    if not a or clave(a, fotos(s)) != k: return False  # cambió o se cerró mientras se hacía
                    w = {'k': k, 't': t, 'd': d, 'p': precio(a)}
                    if pone(pg, a, w) is False: return False
                    q = os.path.join(REPO, s, 'video'); os.makedirs(q, exist_ok=True)
                    for f in ('video.mp4', 'portada.jpg', 'og.jpg'): shutil.copy(os.path.join(tmp, f), q)
                    V = lee('videos.json', {'v': 1, 'items': {}}); V['items'][s] = w; guarda(V)
                ok = sube('Video: ' + it['titulo'] + ' (' + s[-4:] + ')', nuevo); print('hecho:' if ok else 'cambió mientras tanto:', s, d, 's', os.path.getsize(os.path.join(tmp, 'video.mp4')) // 1024, 'KB en', round(time.time() - t0), 's', flush=True); shutil.rmtree(tmp)
                if ok: hechos += 1; cambios = True; publica()
            except Exception as e: fallas += 1; print('FALLA', s, repr(e)[:400], flush=True)
        if cambios: publica(True)
        print('listo:', hechos, 'videos,', fallas, 'fallas'); sys.exit(1 if fallas else 0)
def format36(n):
    o = ''
    while n: n, r = divmod(n, 36); o = '0123456789abcdefghijklmnopqrstuvwxyz'[r] + o
    return o
if __name__ == '__main__': main()
