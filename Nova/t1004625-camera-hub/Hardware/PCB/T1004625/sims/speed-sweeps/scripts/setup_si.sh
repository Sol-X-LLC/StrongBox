set -e
export DEBIAN_FRONTEND=noninteractive
apt-get update -q >/dev/null
apt-get install -y -q --no-install-recommends python3 python3-venv python3-numpy python3-h5py python3-matplotlib $(cat /work/runtime-pkgs.txt) >/dev/null
tar -C /work -xzf /work/openems.tgz
LD_LIBRARY_PATH=/work/opt/openEMS/lib /work/venv/bin/python -c 'import openEMS,CSXCAD,numpy;print("openEMS import ok numpy",numpy.__version__)'
