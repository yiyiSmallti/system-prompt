#!/bin/bash
# 云端 Linux 一次装好：Git LFS（不下载大文件）、软件渲染要的库、Python 环境 ~/people-env。用法：bash art/characters/setup.sh
set -e
SUDO=$([ "$(id -u)" = 0 ] || echo sudo)
$SUDO apt-get update -qq
$SUDO apt-get install -y -qq git-lfs libegl1 libegl-mesa0 libgl1-mesa-dri libxkbcommon0 libxi6 libxxf86vm1 libxfixes3 libxrender1 libsm6 libice6 fonts-noto-cjk > /dev/null
git lfs install --skip-smudge > /dev/null
PY=$(command -v python3.13 || true)
if [ -z "$PY" ]; then
  command -v uv > /dev/null || pip install -q uv
  uv python install 3.13
  PY=$(uv python find 3.13)
fi
[ -d ~/people-env ] || "$PY" -m venv ~/people-env
~/people-env/bin/pip install -q "bpy==5.2.3" numpy scipy pillow scikit-image
~/people-env/bin/python -c "import bpy, scipy, skimage; print('好了：Blender', bpy.app.version_string)"
