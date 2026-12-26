"""Bare-board FEA (no components) for comparison with the corner-supported plate hand formula."""
import json, os
from fea import *
os.makedirs("work",exist_ok=True); os.chdir("work"); out=[]
for W,H,h in ((60,45,1.0),(120,90,1.5)):
    for bc in ("point","washer"):
        r=run("b",W,H,h,bc=bc,comps=[],plugs=False)
        out.append(dict(W=W,bc=bc,f1_Hz=r["freq_Hz"][0],defl40g_mm=r["g40_z"]["max_defl_mm"])); print(out[-1])
json.dump(out,open("../bare_results.json","w"),indent=1)
