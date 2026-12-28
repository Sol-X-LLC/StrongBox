#!/bin/bash
# Install openEMS v0.37.0 + antmicro gerber2ems + antmicro si-wrapper into a clean kicad/kicad:10.0 container
# (Debian 13, Python 3.13, KiCad 10.0.9).  Proven 2026-12-27 on a 4 vCPU / 8 GiB sandbox: about 5 min build.
# usage: bash install.sh [workdir=~/w] [jobs=4]
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd); W=${1:-$HOME/w}; J=${2:-4}
OPENEMS_TAG=v0.37.0
G2E_SHA=61136c9299acc6f844f48b40b02c4dbb6ff01b14          # github.com/antmicro/gerber2ems
WRAP_SHA=f224b2eb5a28a227315809842e9ee7698973bb98         # github.com/antmicro/kicad-si-simulation-wrapper (si-wrapper 0.9.0)
mkdir -p "$W"; cd "$W"
sudo apt-get update
[ -d openEMS-Project ] || git clone --recursive -b $OPENEMS_TAG --depth 1 --shallow-submodules https://github.com/thliebig/openEMS-Project.git
cd openEMS-Project
sudo DEBIAN_FRONTEND=noninteractive ./scripts/install_deps.sh --auto --python --disable-gui
sudo apt-get install -y python3-pip python3-venv gerbv
# --njobs is REQUIRED: the default is the host core count and the build is OOM-killed inside a small container
./update_openEMS.sh "$HOME/opt/openEMS" --python --disable-GUI --njobs="$J"
# let the venv see KiCad's pcbnew (the script's own '--python-venv-mode site' did not do it)
sed -i 's/include-system-site-packages = false/include-system-site-packages = true/' "$HOME/opt/openEMS/venv/pyvenv.cfg"
source "$HOME/opt/openEMS/venv/bin/activate"
cd "$W"
[ -d gerber2ems ] || git clone https://github.com/antmicro/gerber2ems.git
git -C gerber2ems checkout -q $G2E_SHA
[ -d kicad-si-simulation-wrapper ] || git clone https://github.com/antmicro/kicad-si-simulation-wrapper.git
git -C kicad-si-simulation-wrapper checkout -q $WRAP_SHA
# KiCad 10: pad.GetParent() no longer returns the footprint; needed as soon as a case uses excluded_pads / included_pads
git -C kicad-si-simulation-wrapper apply "$here/../patches/si-wrapper-f224b2e-kicad10-excluded-pads.patch"
pip install ./gerber2ems ./kicad-si-simulation-wrapper scikit-rf matplotlib
python -c "import pcbnew, openEMS, CSXCAD, skrf; print('pcbnew', pcbnew.Version(), '| openEMS python ok')"
si-wrapper --help >/dev/null && gerber2ems --help >/dev/null && echo "INSTALL OK"
