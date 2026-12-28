"""Chosen stackup numbers used by every solver run (mm). Source: stackup/STACKUP.json / Isola 370HR construction table."""
W_O, S_O = 0.14, 0.11            # routed outer pair geometry (unchanged)
W_I, S_I = 0.11, 0.13            # routed inner pair geometry (unchanged)
H_O = 0.127                      # dielectric 1/7: 1 x 2116 prepreg 56 % RC, pressed
ER_O = 4.04                      # Isola table, 2 GHz
T_O = 0.043                      # finished outer copper: 17.5 um foil + ~25 um plate (range 0.033-0.050)
T_I = 0.018                      # 0.5 oz inner
TM, ERM = 0.020, 3.5             # LPI mask over copper / Dk: ASSUMED
NEAR, ER_NEAR = 0.102, 3.97      # dielectric 2/6: 0.004 in core 106/1080 60 % RC; trace sits on this core
FAR, ER_FAR = 0.245, 4.04        # dielectric 3/5: 2 x 2116 56 % RC pressed (trace top to far plane)
CORE_C, ER_C = 0.406, 4.25       # dielectric 4: 0.016 in core 2 x 7628
DF = 0.021
