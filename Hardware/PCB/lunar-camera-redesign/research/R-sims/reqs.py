#!/usr/bin/env python3
"""Arithmetic behind the [DERIVED] requirements (stdlib). All inputs are assumptions unless noted."""
from math import tan, radians, sqrt, pi, comb

MU, R = 4.9028e12, 1737.4e3          # lunar GM, radius
W, H, BITS = 1920, 1200, 12          # sensor (assumed global shutter mono)
HFOV = 70.0
fpx = (W/2)/tan(radians(HFOV/2))
print(f"focal length = {fpx:.0f} px, IFOV = {1e6/fpx:.0f} urad")
v15 = sqrt(MU/(R+15e3))
print(f"circular speed at 15 km = {v15:.0f} m/s")

# phase: name, altitude m, horizontal speed, vertical speed
phases = [("PDI/TRN", 15000, 1700, 40), ("braking", 2000, 150, 60), ("approach", 500, 30, 25),
          ("HDA", 100, 5, 5), ("terminal", 10, 1.0, 2.0)]
print("\nphase      h[m]   GSD[m]  max_exp[ms](0.5px)  fps for <=30px flow  fps for 80% overlap")
for n, h, vh, vv in phases:
    gsd = h/fpx
    exp = 0.5*gsd/vh
    fps_flow = vh*fpx/h/30
    fps_ovl = vh/(0.2*2*h*tan(radians(HFOV/2)))
    print(f"{n:9s} {h:6d} {gsd:8.3f} {exp*1e3:10.2f} {fps_flow:20.1f} {fps_ovl:20.2f}")
for rate in (5, 10, 20):
    print(f"attitude rate {rate:2d} deg/s -> {radians(rate)*fpx:.0f} px/s, fps for <=30px = {radians(rate)*fpx/30:.1f}, exp for 0.5px = {500*0.5/(radians(rate)*fpx)*2:.2f} ms")

print("\nhazard: 0.30 m rock with 3 px -> max altitude", round(0.30/3*fpx), "m")
B, dd = 1.5, 0.2
for z in (10, 30, 50, 100, 300):
    print(f"stereo depth sigma at {z:4d} m (B={B} m, {dd} px): {z*z*dd/(fpx*B):.3f} m")

print("\nlatency: nav-state error from unmodelled accel a over latency L = 0.5 a L^2 (IMU bridges)")
for L in (0.1, 0.2, 0.5):
    print(f"  L={L}s: stale-position if NOT propagated at 2 m/s = {2*L:.2f} m; at 1700 m/s = {1700*L:.0f} m; accel 3 m/s2 unmodelled = {1.5*L*L:.3f} m")

print("\nsync: allowed timing error dt")
print(f"  0.5 m at {v15:.0f} m/s -> {0.5/v15*1e6:.0f} us")
print(f"  0.1 px at 10 deg/s -> {0.1/fpx/radians(10)*1e6:.0f} us")

print("\ndata (6 cameras)")
for fps in (10, 20):
    raw = 6*W*H*BITS*fps/1e9
    mem = 6*W*H*2*fps/1e6
    print(f"  {fps} Hz: CSI payload {raw:.2f} Gb/s, per camera {raw/6:.2f} Gb/s; DRAM 16-bit {mem:.0f} MB/s; 15 min log {raw/8*900:.0f} GB")

print("\npower per subsystem [W] = (Jetson + 6*cam + capture + storage + misc)/eta")
for name, j in (("15 W mode", 15), ("30 W mode", 30), ("60 W mode", 60)):
    s = j + 6*1.5 + 8 + 4 + 3
    print(f"  {name}: load {s:.0f} W, input {s/0.85:.0f} W, conversion heat in box {s/0.85-s:.0f} W, box dissipation {s/0.85-9:.0f} W")

# ---- redundancy: two strings, per-mission failure probabilities (assumed)
pc, pcam, need = 0.03, 0.005, 4     # computer+capture+power; per camera; cameras needed of 6
def atleast(n, k, p): return sum(comb(n, i)*(1-p)**i*p**(n-i) for i in range(k, n+1))
q_iso = 1-(1-pc)*atleast(6, need, pcam)
P_iso = q_iso**2
# full cross-strap: any surviving computer can use any of 12 cameras (needs `need` of 12), switch failure ps
for ps in (0.0, 0.002, 0.01):
    ok = (1-pc**2)*atleast(12, need, pcam)*(1-ps)
    print(f"\ncross-strap switch p={ps}: P(loss)={1-ok:.5f}   isolated strings P(loss)={P_iso:.5f}")
for beta in (0.02, 0.1):
    print(f"common-cause beta={beta}: adds {beta*q_iso:.5f} (vs independent {P_iso:.5f})")
