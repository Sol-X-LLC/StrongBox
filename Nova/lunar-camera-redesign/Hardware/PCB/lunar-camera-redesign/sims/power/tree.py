V=12.0
rows=[] 
def r(name,val,rating,lim,unit):
    f=val/rating; rows.append(name); print(f"  {name:52s} {val:7.3f} / {rating:6.3f} {unit:2s} = {100*f:4.0f}% (derate <= {100*lim:.0f}%) {'PASS' if f<=lim else 'FAIL'}")
cam_i_nom, cam_i_pk = 0.202, 0.228   # from ngspice @ 1.2/2.2 W, ~11-12 V
deser=3*0.564; logic=1.0; eff=0.85
p_cam_nom=6*V*cam_i_nom; p_cam_pk=6*V*cam_i_pk; p_log=(deser+logic)/eff
i_nom=(p_cam_nom+p_log)/V; i_pk=(p_cam_pk+p_log)/V
print("Tree: 12 V in -> LM74800 ideal diode -> TPS25940 eFuse -> {2x MAX20089 -> 6x PoC; LM61460 -> 1.8 V (3x UB954 1.69 W max) ; 3.3 V/misc 1.0 W [assumed]}; Orin powered by its carrier, not from CIB")
print(f"  12 V input: nominal {i_nom:.2f} A ({V*i_nom:.1f} W), peak {i_pk:.2f} A ({V*i_pk:.1f} W)")
r("eFuse TPS25940 current (5.3 A part)",i_pk,5.3,0.6,"A")
r("eFuse trip set 3.0 A: peak load / trip",i_pk,3.0,0.8,"A")
r("MAX20089 channel, peak camera vs 600 mA",cam_i_pk,0.6,0.7,"A")
r("ILIM 400 mA -8% = 368 mA: peak / min trip",cam_i_pk,0.368,0.8,"A")
r("ILIM +8% = 432 mA vs ferrite bead 500 mA (fault)",0.432,0.5,0.9,"A")
r("Ferrite bead steady current vs 500 mA (85 C)",cam_i_pk,0.5,0.7,"A")
r("L1 10 uH steady vs 450 mA",cam_i_pk,0.45,0.7,"A")
r("PoC rail vs MAX20089 15 V max",12.6,15,0.9,"V")
r("eFuse/protector: 12 V +5% vs TPS25940 18 V",12.6,18,0.8,"V")
r("LM61460 1.8 V output current (6 A)",(deser/1.8+0.2),6.0,0.7,"A")
r("LM61460 input vs 36 V",12.6,36,0.8,"V")
n_all=6*0.432+p_log/V
print(f"  fault: 1 channel shorted -> {i_pk-cam_i_pk+0.432:.2f} A input (< 3.0 A, other 5 cameras stay up); all 6 shorted {n_all:.2f} A (< 3.0 A)")
print(f"  protector dissipation per shorted channel until shutdown: {12*0.432:.1f} W")
C=200e-6
for t in (1e-3,5e-3): print(f"  eFuse inrush, {C*1e6:.0f} uF bulk, dVdT ramp {t*1e3:.0f} ms: {C*V/t:.2f} A (trip 3.0 A) {'PASS' if C*V/t<3 else 'FAIL'}")
print(f"  channel enable: 6 x 432 mA + logic = {n_all:.2f} A if simultaneous; sequence channels >= 3 ms apart")
