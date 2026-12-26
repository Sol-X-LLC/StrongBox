#!/usr/bin/env python3
"""Impact kinematics (stdlib). Rigid-body; real structures ring and amplify."""
from math import pi, sqrt
g = 9.80665
def stop_const(v, G): return v*v/(2*G*g)
def stop_hs(v, G):    return pi*v*v/(4*G*g)     # half-sine decel to rest: s=vT/2, a_pk=pi v/(2T)
print("== stopping distance [m] and pulse duration [ms] by peak g")
for v, lbl in ((3.05, "Apollo LM design vertical 10 ft/s"), (6.0, "2x design hard landing"), (15.0, "failed braking"), (44.7, "100 mph")):
    print(f"-- {lbl} ({v} m/s); equivalent lunar free-fall height {v*v/(2*1.62):.1f} m")
    for G in (10, 40, 50, 140, 500, 1000):
        sc, sh = stop_const(v, G), stop_hs(v, G)
        print(f"   {G:5d} g: const {sc:8.4f} m ({v/(G*g)*1e3:7.2f} ms)   half-sine {sh:8.4f} m ({2*sh/v*1e3:7.2f} ms)")
print("== peak g for a given available stroke at 44.7 m/s")
for s in (0.005, 0.02, 0.05, 0.10, 0.30, 0.73, 1.0, 2.55):
    print(f"   s={s*1000:6.0f} mm: const {44.7**2/(2*s*g):8.0f} g   half-sine {pi*44.7**2/(4*s*g):8.0f} g")
m = 4.0
print(f"== 4 kg box: energy at 44.7 m/s {0.5*m*44.7**2/1000:.1f} kJ; force at 40 g {m*40*g/1000:.2f} kN; at 1000 g {m*1000*g/1000:.1f} kN")
print(f"   M4 A286 preload ~4 kN each; 4 bolts friction(0.2) capacity {4*4*0.2:.1f} kN")
# crush material needed
for sig in (0.5e6, 2e6):
    F = m*140*g; A = F/sig
    print(f"   crush pad {sig/1e6} MPa for 140 g: area {A*1e4:.0f} cm2, stroke {stop_const(44.7,140)/0.7*1000:.0f} mm thick (70% crush)")
