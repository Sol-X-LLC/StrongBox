#!/bin/bash
# One-shot install of the Antmicro KiCad -> openEMS SI flow, pinned, for a clean kicad/kicad:10.0 container
# (Debian 13, KiCad 10.0.9, Python 3.13).  Run as the default `kicad` user (needs passwordless sudo for apt).
#   bash install.sh [workdir]          default workdir: ~/si-flow
# Result:
#   ~/opt/openEMS            openEMS v0.37.0 + CSXCAD, python venv at ~/opt/openEMS/venv
#   ~/venv-siw/bin/si-wrapper   kicad-si-simulation-wrapper f224b2e + patch 0003 (needs the SYSTEM pcbnew)
#   ~/bin/g2e-stock          gerber2ems 61136c9, unpatched (reference only: drops planes on this stackup)
#   ~/bin/g2e                gerber2ems 61136c9 + patches 0001 0002 0004  (USE THIS ONE)
# Measured on a clean 4 vCPU / 8 GiB kicad/kicad:10.0 sandbox: whole script 3 min 33 s (Dec 27 2026).
set -euo pipefail
HERE=$(dirname "$(readlink -f "$0")")
WORK=${1:-$HOME/si-flow}
JOBS=${JOBS:-4}                      # do NOT use nproc: a container reports the host's CPUs and the build OOMs
OPENEMS_TAG=v0.37.0
G2E_SHA=61136c9299acc6f844f48b40b02c4dbb6ff01b14
SIW_SHA=f224b2eb5a28a227315809842e9ee7698973bb98
mkdir -p "$WORK" ~/bin && cd "$WORK"

sudo apt-get -qq update
sudo DEBIAN_FRONTEND=noninteractive apt-get -qqy install build-essential cmake git libhdf5-dev libvtk9-dev \
  libboost-all-dev libcgal-dev libtinyxml-dev qtbase5-dev libvtk9-qt-dev cython3 python3-pip python3-venv gerbv patch

if [ ! -x ~/opt/openEMS/bin/openEMS ]; then
  [ -d openEMS-Project ] || git clone -q https://github.com/thliebig/openEMS-Project.git
  ( cd openEMS-Project && git checkout -q $OPENEMS_TAG && git submodule update --init --recursive -q \
    && sed -i "s/^NJOBS=.*/NJOBS=$JOBS/" update_openEMS.sh && ./update_openEMS.sh ~/opt/openEMS --python > ../openems_build.log 2>&1 )
fi

[ -d gerber2ems ] || git clone -q https://github.com/antmicro/gerber2ems
git -C gerber2ems checkout -q $G2E_SHA
rm -rf gerber2ems-patched && git clone -q gerber2ems gerber2ems-patched
for p in 0001 0002 0004; do ( cd gerber2ems-patched && patch -p1 < "$HERE"/patches/$p-*.patch ); done
( source ~/opt/openEMS/venv/bin/activate && cd gerber2ems && pip install -q . )     # pulls the pinned python deps
cat > ~/bin/g2e-stock <<E2
#!/bin/bash
source ~/opt/openEMS/venv/bin/activate
exec gerber2ems "\$@"
E2
cat > ~/bin/g2e <<E2
#!/bin/bash
source ~/opt/openEMS/venv/bin/activate
PYTHONPATH=$WORK/gerber2ems-patched/src exec python -m gerber2ems.main "\$@"
E2
chmod +x ~/bin/g2e ~/bin/g2e-stock

[ -d kicad-si-simulation-wrapper ] || git clone -q https://github.com/antmicro/kicad-si-simulation-wrapper
git -C kicad-si-simulation-wrapper checkout -q $SIW_SHA
rm -rf siw-patched && git clone -q kicad-si-simulation-wrapper siw-patched
( cd siw-patched && patch -p1 < "$HERE"/patches/0003-*.patch )
python3 -m venv --system-site-packages ~/venv-siw && ~/venv-siw/bin/pip install -q ./siw-patched

echo "--- versions"
kicad-cli version
# no pipes into grep -m1 / head here: with pipefail the early close turns into exit 141
~/opt/openEMS/bin/openEMS > "$WORK/openems_version.txt" 2>&1 || true
grep -m1 version "$WORK/openems_version.txt"
git -C gerber2ems rev-parse HEAD; git -C kicad-si-simulation-wrapper rev-parse HEAD
~/venv-siw/bin/si-wrapper --help > "$WORK/siw_help.txt" 2>&1 || true
grep -c slice "$WORK/siw_help.txt"
echo "install OK: add ~/bin to PATH"
