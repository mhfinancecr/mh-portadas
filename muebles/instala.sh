#!/bin/bash
# Prepara la máquina de GitHub para muebles.py: programas y modelos abiertos (todos se bajan de GitHub y PyPI; quedan guardados en la caché del flujo)
set -e; D="$1"; mkdir -p "$D"; G=https://github.com
sudo apt-get update -qq; sudo apt-get install -y -qq ffmpeg libxrender1 libxi6 libxkbcommon0 libsm6 libgl1 libegl1 libxfixes3 libgomp1 > /dev/null
pip install -q torch==2.8.0 torchvision==0.23.0 --index-url https://download.pytorch.org/whl/cpu
pip install -q bpy==5.3.1 open_clip_torch==4.3.0 ultralytics==8.4.255 onnxruntime==1.29.0 OpenEXR==3.5.5 scipy pillow fonttools brotli "git+$G/cvg/GeoCalib" "git+$G/ultralytics/CLIP.git"
baja(){ [ -s "$D/$1" ] || curl -fsSL --retry 4 -o "$D/$1" "$2"; }
baja depth.onnx $G/fabio-sim/Depth-Anything-ONNX/releases/download/v2.0.0/depth_anything_v2_vits_indoor_dynamic.onnx
baja yoloe.pt $G/ultralytics/assets/releases/download/v8.4.0/yoloe-11m-seg.pt
baja clip.pt $G/mlfoundations/open_clip/releases/download/v0.2-weights/vit_b_16-laion400m_e32-55e67d44.pt
mkdir -p ~/.cache/torch/hub/geocalib; [ -s "$D/pinhole.tar" ] || curl -fsSL --retry 4 -o "$D/pinhole.tar" $G/cvg/GeoCalib/releases/download/v1.0/geocalib-pinhole.tar; cp "$D/pinhole.tar" ~/.cache/torch/hub/geocalib/pinhole.tar
