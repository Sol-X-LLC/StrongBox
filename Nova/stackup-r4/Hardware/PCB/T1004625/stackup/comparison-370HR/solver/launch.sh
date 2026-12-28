#!/bin/bash
cd ~/w/solver
pkill atlc; pkill -f "python3 run_fina[l]" ; pkill -f "python3 atlc_ru[n]"
setsid nohup python3 run_final.py > run_final.log 2>&1 < /dev/null &
setsid nohup python3 atlc_run.py > atlc_run.log 2>&1 < /dev/null &
sleep 1; echo launched
