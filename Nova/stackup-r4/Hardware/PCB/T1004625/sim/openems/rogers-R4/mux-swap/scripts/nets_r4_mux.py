#!/usr/bin/env python3
"""The project 2D cascade (../../scripts/nets_r4.py) with a selectable multiplexer model. CALCULATED; nothing built or measured.
usage: MUXMODEL=<model> [MUX_S4P=<file>] [MUX_PORTS=3,4 (ports that carry the new part; default all)]
       [MUX_NONE=1,2 (ports where the multiplexer is taken out and the pair is wired straight through, no added copper)] nets_r4_mux.py <board.kicad_pcb> <board.json> <outdir>
  hd3ss3220        the project model, unchanged
  hd3ss3212_fit    C/2 - R - C/2 per leg fitted to TI SLASE74F typical -13 dB return loss, -0.8 dB insertion loss at 2.5 GHz
  hd3ss3212q1_fit  same form fitted to TI SLASEQ6A typical -11 dB, -1.0 dB at 2.5 GHz (HD3SS3212-Q1)
  hd3ss3212_s4p    TI S-parameter file SLAR119 (not stored here; 50 ohm, ports 1,2 and 3,4 are the two differential ports):
                   its differential-mode two-port is used on each leg; common mode and mode conversion of the file are not used.
The nets_r4.py source is read at run time and one block is inserted after its own model line, so it cannot drift."""
import os, sys, pathlib
SRC = pathlib.Path(__file__).resolve().parents[2] / "scripts" / "nets_r4.py"
HOOK = r'''
def _mux_fit(rl_db, il_db):
    w0 = 2 * np.pi * 2.5e9; RR, CC = np.meshgrid(np.linspace(0, 15, 301), np.linspace(0, 2e-12, 401)); y = 1j * w0 * CC / 2
    A = 1 + RR * y; Cc = 2 * y + RR * y * y; den = A + RR / Z0 + Cc * Z0 + A
    s11 = 20 * np.log10(np.abs((RR / Z0 - Cc * Z0) / den) + 1e-12); s21 = 20 * np.log10(np.abs(2 / den))
    k = np.unravel_index(np.argmin((s11 - rl_db) ** 2 + 16 * (s21 - il_db) ** 2), s11.shape); r, c = float(RR[k]), float(CC[k]); yy = 1j * W * c / 2
    leg = chain2((ONE, ZERO, yy, ONE), (ONE, r * ONE, ZERO, ONE), (ONE, ZERO, yy, ONE))
    return two_leg(leg, leg), dict(R_ohm=round(r, 3), C_total_pF=round(c * 1e12, 3), fit_rl_db=round(float(s11[k]), 2), fit_il_db=round(float(s21[k]), 2), target_rl_db=rl_db, target_il_db=il_db)

def _mux_s4p(path):
    import skrf, hashlib
    nw = skrf.Network(path); s = nw.s; f = nw.f; zr = 2 * float(np.real(nw.z0[0, 0]))
    dd = lambda i, j: 0.5 * (s[:, 2 * i, 2 * j] - s[:, 2 * i, 2 * j + 1] - s[:, 2 * i + 1, 2 * j] + s[:, 2 * i + 1, 2 * j + 1])
    ip = lambda v: np.interp(F, f, v.real) + 1j * np.interp(F, f, v.imag)
    s11, s12, s21, s22 = ip(dd(0, 0)), ip(dd(0, 1)), ip(dd(1, 0)), ip(dd(1, 1))
    A = ((1 + s11) * (1 - s22) + s12 * s21) / (2 * s21); B = zr * ((1 + s11) * (1 + s22) - s12 * s21) / (2 * s21)
    C = ((1 - s11) * (1 - s22) - s12 * s21) / (2 * s21) / zr; D = ((1 - s11) * (1 + s22) + s12 * s21) / (2 * s21)
    leg = (A, B / 2, 2 * C, D)                       # differential two-port (zr ohm) -> one leg of an uncoupled pair
    k = int(np.argmin(abs(F - 2.5e9))); dbv = lambda v: round(float(20 * np.log10(abs(v[k]))), 2)
    return two_leg(leg, leg), dict(file_sha256=hashlib.sha256(open(path, "rb").read()).hexdigest(), points=int(len(f)), f_max_ghz=float(f[-1] / 1e9),
                                  file_sdd11_db_2p5GHz_100ohm=dbv(s11), file_sdd22_db_2p5GHz_100ohm=dbv(s22), file_sdd21_db_2p5GHz_100ohm=dbv(s21),
                                  note="vendor measurement of an average ON channel; any fixture in the file is not removed")

_MM = __import__("os").environ.get("MUXMODEL", "hd3ss3220")
if _MM == "hd3ss3212_fit": MUX, MUXINFO = _mux_fit(-13.0, -0.8)
elif _MM == "hd3ss3212q1_fit": MUX, MUXINFO = _mux_fit(-11.0, -1.0)
elif _MM == "hd3ss3212_s4p": MUX, MUXINFO = _mux_s4p(__import__("os").environ["MUX_S4P"])
elif _MM != "hd3ss3220": raise SystemExit("unknown MUXMODEL " + _MM)
_MP = [x for x in __import__("os").environ.get("MUX_PORTS", "").split(",") if x]   # mixed board: ports that carry the new part
_MN = [x for x in __import__("os").environ.get("MUX_NONE", "").split(",") if x]    # ports with no multiplexer: identity in the cascade
MUXINFO = dict(MUXINFO, model=_MM, ports=_MP or "all", no_multiplexer_ports=_MN)
def _mux_for(name):
    import re
    m = re.search(r"J(\d)", name)
    if m and m.group(1) in _MN: return np.broadcast_to(np.eye(MUX.shape[-1], dtype=complex), MUX.shape)
    return MUX if (not _MP or (m and m.group(1) in _MP)) else MUX0
'''
src = SRC.read_text(); key = "MUX, MUXINFO = mux_abcd()\n"
assert src.count(key) == 1
use = 'if s[0] == "mux": T = T @ MUX\n'; assert src.count(use) == 1
src = src.replace(use, 'if s[0] == "mux": T = T @ _mux_for(name)\n', 1).replace(key, key + "MUX0 = MUX\n" + HOOK, 1).replace("behavioural HD3SS3220 +", "multiplexer model %s +" % os.environ.get("MUXMODEL", "hd3ss3220"))
g = {"__name__": "__main__", "__file__": str(SRC)}
exec(compile(src, str(SRC), "exec"), g)
