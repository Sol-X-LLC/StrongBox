set -e
export DEBIAN_FRONTEND=noninteractive
apt-get update -q >/dev/null
apt-get install -y -q --no-install-recommends calculix-ccx >/dev/null
pip install -q numpy==2.5.5 scipy==1.18.1 pyamg==5.4.1
ccx -v | grep -i version; python -c 'import numpy,scipy,pyamg;print(numpy.__version__,scipy.__version__,pyamg.__version__)'
