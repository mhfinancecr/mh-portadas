"""Reconoce si una foto es de piscina o de gimnasio, para que el video cierre con ella (pedido de Mario, 31 dic 2026).
amenidades.onnx = EfficientNet-Lite0 y Lite2 (Google, licencia Apache 2.0) + un ajuste hecho con las fotos ya publicadas en las fichas. Sin servicios pagados: las fotos no salen de GitHub.
Prioridad: piscina; si no hay, gimnasio. Otras amenidades (juegos, canchas, salones, coworking) todavía no las distingue con seguridad: el video cierra como siempre."""
import os, cv2, numpy as np
PISCINA, GIMNASIO = .5, .035
_s = None
def puntos(f):
    "(piscina, gimnasio) de 0 a 1"
    global _s
    if _s is None:
        import onnxruntime as ort
        _s = ort.InferenceSession(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'amenidades.onnx'), providers=['CPUExecutionProvider'])
    im = cv2.imread(f)
    if im is None: return 0, 0
    im = im[..., ::-1]; h, w = im.shape[:2]; m = min(h, w); L = [im] + [im[int((h - m) * t):int((h - m) * t) + m, int((w - m) * t):int((w - m) * t) + m] for t in (0, .5, 1)]
    x = lambda n: ((np.stack([cv2.resize(c, (n, n), interpolation=cv2.INTER_AREA) for c in L]).astype(np.float32) - 127) / 128).transpose(0, 3, 1, 2)
    y = _s.run(None, {'a': x(224), 'b': x(260)})[0]; return round(float(y[0]), 2), round(float(y[1]), 3)
def mejor(fs):
    "Índice de la foto de amenidades para cerrar, o -1. La primera (la portada) no se mueve"
    P = [puntos(f) if i else (0, 0) for i, f in enumerate(fs)]
    for k, tope in ((0, PISCINA), (1, GIMNASIO)):
        i = max(range(len(P)), key=lambda j: P[j][k], default=-1)
        if i > 0 and P[i][k] >= tope: return i
    return -1
