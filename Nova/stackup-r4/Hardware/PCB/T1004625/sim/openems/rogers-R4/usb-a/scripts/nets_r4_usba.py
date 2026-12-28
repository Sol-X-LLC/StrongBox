#!/usr/bin/env python3
"""Project 2D cascade (mux-swap/scripts/nets_r4_mux.py) plus an ASSUMED connector end on the upstream ports. CALCULATED only.
usage: CTHT_PF=<pF per leg> [CONN_ZDIFF=<ohm> CONN_TD_PS=<ps>] <same env and args as nets_r4_mux.py>
  CTHT_PF   lumped capacitance of one through-hole pad and barrel per leg (assumed, not extracted)
  CONN_*    mated connector as a uniform line; 80 / 100 ohm are the 90 +/- 10 ohm edges of USB 3.1 Legacy Cable and
            Connector r1.0 section 5.6.1.2; the delay is assumed. No maker S-parameter file is used."""
import os, pathlib
M = pathlib.Path(os.environ["MUXDIR"]) / "nets_r4_mux.py"
src = M.read_text()
ins = r'''
g2 = src
'''
extra = r'''
def _conn_end(name, T_is_first):
    import re, os
    if not re.search(r"J[12]", name): return ESD
    c = float(os.environ.get("CTHT_PF", "0")) * 1e-12; z = float(os.environ.get("CONN_ZDIFF", "0")) / 2; td = float(os.environ.get("CONN_TD_PS", "0")) * 1e-12
    cap = (ONE, ZERO, 1j * W * c, ONE); ends = two_leg(cap, cap)
    if z:
        th = W * td; ln = (np.cos(th) + 0j, 1j * z * np.sin(th), 1j * np.sin(th) / z, np.cos(th) + 0j); L = two_leg(ln, ln)
        return L @ ends @ ESD if T_is_first else ESD @ ends @ L
    return ends @ ESD if T_is_first else ESD @ ends
'''
a = 'src = src.replace(use,'
assert src.count(a) == 1
src = src.replace(a, "u2 = 'elif s[0] == \"esd\": T = T @ ESD'\nassert src.count(u2) == 1\nsrc = src.replace(u2, 'elif s[0] == \"esd\": T = T @ _conn_end(name, s is sections[0])', 1)\n" + a, 1)
src = src.replace("MUXINFO = dict(MUXINFO, model=_MM", extra.strip("\n") + "\nMUXINFO = dict(MUXINFO, model=_MM", 1)
exec(compile(src, str(M), "exec"), {"__name__": "__main__", "__file__": str(M)})
