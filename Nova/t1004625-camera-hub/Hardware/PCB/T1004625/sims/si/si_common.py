"""Shared coupon constants, cases and analytic formulas (lengths in mm)."""
import math

H = 0.203        # L1 to GND dielectric
T = 0.035        # outer copper
ER = 3.55        # RO4003C design Dk
TAND = 0.0027
MASK_ER = 3.5    # assumed LPI solder mask Dk
MASK_SUB = 0.025 # assumed mask thickness on laminate
MASK_CU = 0.015  # assumed mask thickness on copper
C0 = 299792458.0

CASES = {                      # name: (w, gap)
    "as_routed": (0.28, 0.27),
    "lane_c_rec": (0.28, 0.17),
    "w032_g020": (0.32, 0.20),
}
SWEEP_W = [0.24, 0.28, 0.30, 0.32, 0.36]
SWEEP_G = [0.12, 0.17, 0.20, 0.24, 0.27, 0.30]


def hj_single(w, h=H, t=T, er=ER):
    """Hammerstad-Jensen style closed form with strip-thickness width correction."""
    we = w + (t / math.pi) * (1 + math.log(2 * h / t)) if t > 0 else w
    u = we / h
    ee = (er + 1) / 2 + (er - 1) / 2 * (1 + 12 / u) ** -0.5
    if t > 0:
        ee -= (er - 1) * (t / h) / (4.6 * math.sqrt(w / h))
    if u <= 1:
        z = 60 / math.sqrt(ee) * math.log(8 / u + u / 4)
    else:
        z = 120 * math.pi / (math.sqrt(ee) * (u + 1.393 + 0.667 * math.log(u + 1.444)))
    return z, ee


def coupling(gap, h=H):
    return 1 - 0.48 * math.exp(-0.96 * gap / h)


def hj_diff(w, gap, t=T):
    """H-J single-ended Z0 times the IPC-2141/NSC microstrip coupling factor."""
    return 2 * hj_single(w, t=t)[0] * coupling(gap)


def ipc2141_diff(w, gap, h=H, t=T, er=ER):
    z0 = 87 / math.sqrt(er + 1.41) * math.log(5.98 * h / (0.8 * w + t))
    return 2 * z0 * coupling(gap, h)
