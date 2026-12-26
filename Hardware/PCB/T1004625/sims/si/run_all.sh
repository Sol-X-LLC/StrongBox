. /work/venv/bin/activate
export LD_LIBRARY_PATH=/work/opt/openEMS/lib
python make_jobs.py
python fdtd_msl.py jobs_sweep.json runs 3 > sweep.out 2>&1
python fdtd_msl.py jobs_conv.json runs 3 > conv.out 2>&1
echo DONE > fdtd.done
