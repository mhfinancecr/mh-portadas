"""Qué hay en la foto: muebles que ya existen, puertas, ventanas, clósets y gabinetes."""
import os, torch, numpy as np, cv2, json
import cuarto as Q
NOM=['door','open doorway','window','sofa','bed','chair','table','television','refrigerator','stove','kitchen counter','kitchen cabinet','wardrobe closet','sink','stairs','curtain','ceiling lamp','air conditioner','pillar','shelf','railing','person','car','toilet','desk','rug']
_m=None
def mira(im):
    global _m
    if _m is None:
        os.environ.setdefault('YOLO_OFFLINE','1'); a=os.getcwd(); os.chdir(Q.MOD)
        try:
            from ultralytics import YOLOE
            _m=YOLOE('yoloe.pt'); _m.set_classes(NOM,torch.load(os.path.join(os.path.dirname(os.path.abspath(__file__)),'ojo_textos.pt')))
        finally: os.chdir(a)
    r=_m.predict(cv2.cvtColor(im,cv2.COLOR_RGB2BGR),imgsz=960,conf=.18,verbose=False,retina_masks=True)[0]; o=[]
    for i,(c,p) in enumerate(zip(r.boxes.cls,r.boxes.conf)): o.append((NOM[int(c)],float(p),r.masks.data[i].numpy()>.5,r.boxes.xyxy[i].numpy()))
    return o
def amueblado(o,im):
    A=im.shape[0]*im.shape[1]; return any((n in('bed','sofa') and p>.5 and m.sum()>.02*A) or (n in('table','chair','desk','television','person') and p>.55 and m.sum()>.012*A) for n,p,m,b in o)
