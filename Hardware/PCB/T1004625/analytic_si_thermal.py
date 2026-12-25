#!/usr/bin/env python3
"""Analytic estimates ONLY - not openEMS/OpenFOAM. Microstrip diff impedance (IPC-2141 approx) + hub thermal."""
import math
# RO4003C design Dk 3.55, h=0.203mm L1 over GND, w=0.15mm, s=0.15mm, t=0.035
er,h,w,s,t=3.55,0.203,0.15,0.15,0.035
we=w+(t/math.pi)*math.log(4*math.e/math.sqrt((t/h)**2+(1/(math.pi*(w/t+1.1)))**2)) if False else w
# Hammerstad-Jensen single-ended microstrip
u=w/h
eeff=(er+1)/2+(er-1)/2*(1+12/u)**-0.5
if u<=1: z0=60/math.sqrt(eeff)*math.log(8/u+u/4)
else: z0=120*math.pi/(math.sqrt(eeff)*(u+1.393+0.667*math.log(u+1.444)))
zdiff=2*z0*(1-0.48*math.exp(-0.96*s/h))
print(f"microstrip w={w} s={s} h={h} Dk={er}: eeff={eeff:.3f} Z0={z0:.1f} Zdiff~{zdiff:.1f} ohm (target 90+-10% USB3)")
for w2,s2 in [(0.18,0.13),(0.20,0.12),(0.22,0.10),(0.25,0.10),(0.28,0.27),(0.28,0.10)]  # last two: as-routed gap 0.27; 0.10 hypothetical only:
    u=w2/h; ee=(er+1)/2+(er-1)/2*(1+12/u)**-0.5
    z=120*math.pi/(math.sqrt(ee)*(u+1.393+0.667*math.log(u+1.444))) if u>1 else 60/math.sqrt(ee)*math.log(8/u+u/4)
    print(f"  w={w2} s={s2}: Zdiff~{2*z*(1-0.48*math.exp(-0.96*s2/h)):.1f}")
# thermal hub: P=0.72W typ, thetaJA 35, thetaJC 12, TJmax125, Tamb rating85
for tamb in [25,60,85,105,125]:
    print(f"Tamb={tamb}C TJ(no heatsink,0.72W)={tamb+0.72*35:.0f}C TJ(ideal case at Tamb)={tamb+0.72*12:.0f}C rating_ok={tamb<=85}")
# power
cam=0.96; hub=0.72
print(f"load 6cam+2hub={6*cam+2*hub:.2f}W rails; at 5V 85% eff={ (6*cam+2*hub)/0.85/5:.2f}A; 1.4x derate req={(6*cam+2*hub)/0.85/5*1.4:.2f}A vs 7A spec")
# impact: 100mph=44.7m/s, 40G decel distance v^2/(2a)
v=100*0.44704; a=40*9.81
print(f"100mph={v:.1f}m/s stop at 40G distance={v*v/(2*a):.2f}m time={v/a*1000:.0f}ms; KE per kg={0.5*v*v:.0f} J/kg")
