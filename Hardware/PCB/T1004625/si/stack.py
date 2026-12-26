"""Single source of truth for stackup/material numbers used by every solver (mm)."""
T_OUT, T_IN = 0.035, 0.018          # finished outer / inner copper
CORE8, CORE12 = 0.203, 0.305        # RO4003C standard cores (Rogers pub 92-004)
PLY = 0.102                         # RO4450F, one ply, flat pressed (Rogers pub 92-005/92-150)
ER_CORE, ER_PLY = 3.52, 3.52   # outer dielectric is one RO4450F ply
ER_MASK, T_MASK = 3.5, 0.020        # LPI solder mask: ASSUMED, not from a datasheet
# F.Cu microstrip over In1
MS_H = 0.102
# In2 stripline: trace sits on the 0.305 core, embedded in one RO4450F ply.
# In1 plane to core face = PLY (resin fills around traces, see REPORT), so
# dielectric above the trace = PLY - T_IN.
SL_BELOW = CORE12
SL_ABOVE = PLY - T_IN               # 0.084
