#!/bin/bash
# Cold build: openEMS v0.37.0 from source on debian:trixie (recipe from 0a57edd lane). Run as root in Daytona.
set -ex
t0=$(date +%s)
export DEBIAN_FRONTEND=noninteractive
apt-get update -q
apt-get install -y -q --no-install-recommends build-essential cmake git curl ca-certificates libhdf5-dev libvtk9-dev libboost-all-dev libcgal-dev libtinyxml-dev python3-dev python3-pip python3-venv python3-numpy python3-matplotlib cython3 python3-h5py python3-setuptools libfparser-dev pkg-config
echo "T apt $(( $(date +%s)-t0 ))"
mkdir -p /work/src; cd /work/src
git clone -q --depth 1 --branch v0.37.0 --recurse-submodules --shallow-submodules https://github.com/thliebig/openEMS-Project.git
cd openEMS-Project; git log -1 --format='%H %d'; git submodule status
sed -i 's/^NJOBS=\$(python3 .*$/NJOBS=4/' update_openEMS.sh
python3 -m venv --system-site-packages /work/venv
. /work/venv/bin/activate
export CMAKE_BUILD_PARALLEL_LEVEL=4
./update_openEMS.sh /work/opt/openEMS --python --disable-GUI
LD_LIBRARY_PATH=/work/opt/openEMS/lib python -c 'import openEMS,CSXCAD,numpy;print("import ok",numpy.__version__)'
tar -C /work -czf /work/openems-0.37.0.tgz venv opt
echo "T total $(( $(date +%s)-t0 ))"
echo BUILD_DONE
