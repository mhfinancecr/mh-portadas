"""Mejora la nitidez de las fotos de las fichas. Las fotos llegan con 720 a 1200 puntos de alto y el video las estira a unos 1400-1900: sin esto se ven borrosas o pixeladas.
Usa la red Real-ESRGAN «general x4 v3» (Xintao Wang, licencia BSD-3, github.com/xinntao/Real-ESRGAN), convertida a ONNX en nitidez.onnx. Se mezcla con la foto original para no inventar detalles.
La usa video.py una sola vez por foto: la versión nítida reemplaza a la publicada (ficha, corredores y video). La original queda en el aparato de Mario."""
import os, cv2, numpy as np
_s = None
def red():
    global _s
    if _s is None:
        import onnxruntime as ort
        _s = ort.InferenceSession(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'nitidez.onnx'), providers=['CPUExecutionProvider'])
    return _s
def mejora(im, largo=2048):
    "im: BGR. Devuelve la foto con el lado largo en `largo`, nítida y con los mismos colores"
    h, w = im.shape[:2]; e = largo / max(h, w)
    if e <= 1.02: return im
    e = min(e, 4); G = np.zeros((h * 4, w * 4, 3), np.uint8); P, B = 400, 12
    for y in range(0, h, P):
        for x in range(0, w, P):
            a, b = max(0, y - B), max(0, x - B); q = im[a:min(h, y + P + B), b:min(w, x + P + B), ::-1]
            o = red().run(None, {'x': (q.astype(np.float32) / 255).transpose(2, 0, 1)[None]})[0][0].transpose(1, 2, 0)[..., ::-1]; m, n = min(P, h - y), min(P, w - x)
            G[y * 4:(y + m) * 4, x * 4:(x + n) * 4] = (o[(y - a) * 4:(y - a + m) * 4, (x - b) * 4:(x - b + n) * 4].clip(0, 1) * 255 + .5).astype(np.uint8)
    t = (round(w * e), round(h * e)); r = cv2.resize(G, t, interpolation=cv2.INTER_AREA); l = cv2.resize(im, t, interpolation=cv2.INTER_CUBIC)
    k = .55 if h >= 1100 else .75  # cuanto mejor viene la foto, menos se toca
    r = cv2.addWeighted(r, k, l, 1 - k, 0).astype(np.int16); d = lambda a: cv2.resize(cv2.GaussianBlur(cv2.resize(a, (w // 4, h // 4), interpolation=cv2.INTER_AREA), (0, 0), 4), t, interpolation=cv2.INTER_CUBIC)
    return (r + d(im).astype(np.int16) - d(r.astype(np.uint8)).astype(np.int16)).clip(0, 255).astype(np.uint8)  # mismos colores y luz que la original
