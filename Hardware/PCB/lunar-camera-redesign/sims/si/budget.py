from math import pi, sqrt, log10
mu0=4e-7*pi; SIG=5.8e7; c=3e8
def trace_dBpm(f,w,eeff,er=4.0,tand=0.021,Z0=50,rough=1.4,ms=True):
    Rs=sqrt(pi*f*mu0/SIG); ac=8.686*Rs/(Z0*w)*rough
    fill=er*(eeff-1)/(eeff*(er-1)) if ms else 1.0
    return ac, 27.3*sqrt(eeff)*tand*f/c*fill
f=2.1e9
ac,ad=trace_dBpm(f,349e-6,3.05); tr=ac+ad
print(f"board trace 370HR L1 at 2.1 GHz: conductor {ac:.1f} + dielectric {ad:.1f} = {tr:.1f} dB/m")
LIMIT=20.0; MARGIN=3.0
coax_room=1.50; coax_hot=coax_room*sqrt(1+0.0039*80)   # RG316 dB/m at 2.1 GHz (catalogue-class value), hot +105 C
L=3.0
def items(Lc,hot=True):
    k=coax_hot if hot else coax_room
    return {"coax RG316":k*Lc,"end connectors 2 x 0.3":0.6,"inline bulkhead connector":0.3,
            "CIB trace 5 cm":0.05*tr,"head trace 3 cm":0.03*tr,"2 PoC networks (ngspice, derated)":0.20,
            "2 AC caps + footprints":0.20,"aging/bend/moisture allowance":0.5}
print(f"\n== FPD-Link III forward channel, 2.1 GHz, {L} m hot ==")
it=items(L)
for k,v in it.items(): print(f"  {k:36s} {v:5.2f} dB")
tot=sum(it.values()); fixed=tot-it["coax RG316"]
print(f"  TOTAL {tot:.2f} dB; limit {LIMIT} dB (954 RX test condition) less {MARGIN} dB margin = {LIMIT-MARGIN} dB -> {'PASS' if tot<=LIMIT-MARGIN else 'FAIL'}; margin to 20 dB = {LIMIT-tot:.1f} dB")
print(f"  max coax length at 17 dB: {(LIMIT-MARGIN-fixed)/coax_hot:.1f} m")
vmin=520*10**(-tot/20); print(f"  RX amplitude from 520 mVpp min TX: {vmin:.0f} mVpp vs 40 mV min -> {'PASS' if vmin>=40 else 'FAIL'}")
bc=25e6; ac,ad=trace_dBpm(bc,349e-6,3.05)
print(f"  back channel 25 MHz: coax {0.17*L:.2f} + PoC 0.41 + conn 0.1 + trace {0.08*(ac+ad):.2f} = {0.17*L+0.41+0.1+0.08*(ac+ad):.2f} dB -> RX {260 if False else 190*10**(-(0.17*L+0.6)/20):.0f} mV from 190 mV min 954 output")
print("\n== CSI-2 (800 Mbps/lane; DG-10653 Table 10-6 at the 1 Gbps column, conservative) ==")
rate=2*1920*1200*12*20/1e9*1.2
print(f"  payload per port {rate:.2f} Gb/s incl 20% overhead vs 4 x 0.8 = 3.2 Gb/s")
a,d=trace_dBpm(0.5e9,226e-6,2.71); Lc,Lm=0.150,0.100
il=(a+d)*(Lc+Lm)+0.4
print(f"  loss {a+d:.1f} dB/m @0.5 GHz; carrier {Lc*1e3:.0f} mm (assumed) + CIB {Lm*1e3:.0f} mm + 2 connectors 0.4 dB = {il:.2f} dB vs 3.1 dB -> {'PASS' if il<=3.1 else 'FAIL'}")
print(f"  length {(Lc+Lm)*1e3:.0f} mm vs 435 mm -> PASS")
for n,td in (("L1 microstrip",5.49),("L3 stripline",6.67)):
    print(f"  {n}: intra-pair CIB share 0.5 of 1 ps = {0.5/td:.3f} mm; clk-data CIB share 20 of 40 ps = {20/td:.1f} mm")
print("  rule: intra-pair <= 0.08 mm, pair-to-clock <= 2.5 mm (= 13.7-16.7 ps); include via/connector delays")
print(f"  layer mixing: 50 mm routed L1 vs L3 differs {50*(6.67-5.49):.0f} ps -> keep a port's clock and data on one layer")
