set -e
bash /work/setup_si.sh
apt-get install -y -q --no-install-recommends ngspice >/dev/null
python3 -m venv /work/thv
/work/thv/bin/pip install -q numpy==2.5.5 scipy==1.18.1 pyamg==5.4.1 2>&1 | grep -v notice || true
ngspice -v | grep -i ngspice- ; /work/thv/bin/python -c 'import numpy,scipy,pyamg;print(numpy.__version__,scipy.__version__,pyamg.__version__)'
