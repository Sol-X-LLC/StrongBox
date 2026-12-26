set -e
export DEBIAN_FRONTEND=noninteractive
apt-get update -q >/dev/null
apt-get install -y -q --no-install-recommends ngspice >/dev/null
pip install -q numpy==2.5.5 2>&1 | grep -v notice || true
ngspice -v | grep -i ngspice- ; python -c 'import numpy;print(numpy.__version__)'
