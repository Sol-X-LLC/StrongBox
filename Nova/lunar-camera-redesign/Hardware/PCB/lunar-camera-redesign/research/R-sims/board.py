#!/usr/bin/env python3
"""Rayleigh-Ritz Kirchhoff plate on point supports (penalty springs). needs numpy:
   uv run --with numpy python board.py"""
import numpy as np
from numpy.polynomial import legendre as L
from math import pi, sqrt
g = 9.80665

def solve(a, b, h, mass, pts, E=22e9, nu=0.15, N=10, load_g=40.0):
    D = E*h**3/(12*(1-nu*nu)); rho = mass/(a*b)
    xg, wg = L.leggauss(N+4)
    def basis(x, d):   # derivative d of P_0..P_{N-1} at x in [-1,1]
        return np.array([L.legval(x, L.legder(np.eye(N)[i], d) if d else np.eye(N)[i]) for i in range(N)])
    B = [basis(xg, d) for d in (0, 1, 2)]
    I = lambda p, q: (B[p]*wg) @ B[q].T
    sx, sy = 2/a, 2/b; J = a*b/4
    K = D*J*(sx**4*np.kron(I(2,2), I(0,0)) + sy**4*np.kron(I(0,0), I(2,2))
             + nu*sx**2*sy**2*(np.kron(I(2,0), I(0,2)) + np.kron(I(0,2), I(2,0)))
             + 2*(1-nu)*sx**2*sy**2*np.kron(I(1,1), I(1,1)))
    M = rho*J*np.kron(I(0,0), I(0,0))
    k = 1e5*D/min(a, b)**2
    for x, y in pts:
        v = np.kron(basis(2*x/a-1, 0), basis(2*y/b-1, 0)); K += k*np.outer(v, v)
    Lc = np.linalg.cholesky(M); Li = np.linalg.inv(Lc)
    f = np.sqrt(np.linalg.eigvalsh(Li@K@Li.T)[:3])/(2*pi)
    Bq = basis(np.array([0.0]), 0)[:, 0]
    bm = (B[0]*wg).sum(axis=1)
    F = rho*load_g*g*J*np.kron(bm, bm)
    c = np.linalg.solve(K, F)
    s = np.linspace(-1, 1, 41)
    P = basis(s, 0)
    W = P.T @ c.reshape(N, N) @ P
    return f, np.abs(W).max()

def pts(n, a, b, m=0.005):
    x0, x1, xm, y0, y1, ym = m, a-m, a/2, m, b-m, b/2
    c = [(x0,y0), (x1,y0), (x0,y1), (x1,y1)]
    if n == 4: return c
    if n == 5: return c+[(xm,ym)]
    if n == 6: return c+[(xm,y0), (xm,y1)]
    if n == 8: return c+[(xm,y0), (xm,y1), (x0,ym), (x1,ym)]
    if n == 9: return c+[(xm,y0), (xm,y1), (x0,ym), (x1,ym), (xm,ym)]
    if n == 12:
        return [(x, y) for x in np.linspace(x0, x1, 4) for y in (y0, ym, y1)]

def asd(f):   # GEVS Table 2.4-3 qualification
    if f < 50: return 0.026*(f/20)**2
    if f <= 800: return 0.16
    return 0.16*(800/f)**2

def steinberg(B, h, L_, C=1.75, r=1.0):   # inches in, metres out
    i = 0.0254
    return 0.00022*(B/i)/(C*(h/i)*r*sqrt(L_/i))*i

# validation: square free plate on 4 corner points, known lambda ~7.12 (Leissa, nu=0.3)
f, _ = solve(0.1, 0.1, 0.002, 0.05, pts(4, 0.1, 0.1, 0.0), nu=0.3)
D = 22e9*0.002**3/(12*(1-0.09))
print(f"validation: corner-supported square lambda = {f[0]*2*pi*0.1**2*sqrt(0.05/0.01/D):.2f} (literature 7.12)")

a, b = 0.150, 0.105
for h, mass in ((0.0016, 0.25), (0.0024, 0.28), (0.0024, 0.50)):
    za = steinberg(a, h, 0.035)
    print(f"\n== board {a*1e3:.0f}x{b*1e3:.0f} mm, h={h*1e3} mm, mass {mass} kg; Steinberg Z3s allow (35 mm BGA-class, C=1.75, center) = {za*1e3:.3f} mm")
    print("pts  f1[Hz]  static40g[mm]  Q   Grms  Z3sigma[mm]  margin(allow/Z)")
    for n in (4, 5, 6, 8, 9, 12):
        f, w = solve(a, b, h, mass, pts(n, a, b))
        f1 = f[0]
        for Q in (10.0, sqrt(f1)):
            gr = sqrt(pi/2*f1*Q*asd(f1))
            z = 3*gr*g/(2*pi*f1)**2
            print(f"{n:3d} {f1:7.0f} {w*1e3:10.3f}   {Q:5.1f} {gr:6.1f} {z*1e3:9.3f} {za/z:10.2f}")
print("\nF9 MPE (5.13 grms) scaling: ASD 0.01 at 300-700 Hz vs GEVS 0.16 => response x", round(sqrt(0.01/0.16), 2))
print("pyro/sep shock 1000 g at 1 kHz SRS -> pseudo-velocity", round(1000*g/(2*pi*1000), 2), "m/s (screening limit ~1.27 m/s = 50 in/s)")
