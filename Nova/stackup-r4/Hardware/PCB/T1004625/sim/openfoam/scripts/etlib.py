#!/usr/bin/env python3
"""Case builder / reader for electroThermalFoam: board copper -> per-cell orthotropic fields on a blockMesh grid.
Units: mm in geometry helpers, SI in fields. Layer index k = 0 is F.Cu (component side), last is B.Cu."""
import json, math, os, re
import numpy as np
from PIL import Image, ImageDraw

PX = 1 / 32                    # raster pixel, mm (every cell edge is a multiple of it)
K_CU, SIG20, TP = 385.0, 1 / 1.72e-8, 0.020       # W/m/K, S/m, via plating mm (ASSUMED, IPC-6012 class 2 minimum average)
SIG_MIN = 1e-6 * SIG20
SB = 5.670374e-8
R_HOLE, R_PAD = 1.6, 3.2       # boss contact annulus under each M3 (same as thermal-mech/thermal_fv.py)


class Grid:
    def __init__(self, B, stack, dx, dxf, half=8.0, nz_diel=1):
        self.L, self.H = B["W"], B["H"]
        hubs = [f for f in B["footprints"] if "CYUSB33" in f["value"].upper()]
        self.xs = self._sections(self.L, sorted({f["x"] for f in hubs}), dx, dxf, half)
        self.ys = self._sections(self.H, sorted({f["y"] for f in hubs}), dx, dxf, half)
        self.zs = []                                    # (z0, z1, n, name, material)
        z = 0.0
        for name, t, mat in stack:
            n = 1 if name.endswith(".Cu") else nz_diel
            self.zs.append((z, z + t, n, name, mat)); z += t
        self.xe, self.ye, self.ze = (self._edges(s) for s in (self.xs, self.ys, self.zs))
        self.nx, self.ny, self.nz = len(self.xe) - 1, len(self.ye) - 1, len(self.ze) - 1
        self.kname = [s[3] for s in self.zs for _ in range(s[2])]
        self.kmat = [s[4] for s in self.zs for _ in range(s[2])]
        self.dz = np.diff(self.ze) * 1e-3
        self.area = np.outer(np.diff(self.xe), np.diff(self.ye)) * 1e-6          # m2
        self.vol = self.area[:, :, None] * self.dz[None, None, :]
        self.cellid = self._cellid()

    @staticmethod
    def _sections(length, centres, dx, dxf, half):
        cuts = {0.0, float(length)}
        for c in centres: cuts |= {max(round(c - half), 0.0), min(round(c + half), float(length))}
        cuts = sorted(cuts); out = []
        for a, b in zip(cuts, cuts[1:]):
            h = dxf if any(abs((a + b) / 2 - c) < half for c in centres) else dx
            n = int(round((b - a) / h)); assert abs(n * h - (b - a)) < 1e-9, (a, b, h)
            out.append((a, b, n))
        return out

    @staticmethod
    def _edges(secs):
        e = [secs[0][0]]
        for s in secs: e += list(np.linspace(s[0], s[1], s[2] + 1)[1:])
        return np.array(e)

    def _cellid(self):
        """OpenFOAM cell label of global (I, J, K): blocks written k-outer, j, i-inner; i fastest inside a block."""
        cid = np.empty((self.nx, self.ny, self.nz), np.int64); off = 0; K0 = 0
        for zs in self.zs:
            J0 = 0
            for ys in self.ys:
                I0 = 0
                for xs in self.xs:
                    nx, ny, nz = xs[2], ys[2], zs[2]
                    lab = off + np.arange(nx * ny * nz).reshape(nz, ny, nx).transpose(2, 1, 0)
                    cid[I0:I0 + nx, J0:J0 + ny, K0:K0 + nz] = lab; off += nx * ny * nz; I0 += nx
                J0 += ys[2]
            K0 += zs[2]
        return cid

    def blockmesh(self):
        xc = [self.xs[0][0]] + [s[1] for s in self.xs]; yc = [self.ys[0][0]] + [s[1] for s in self.ys]
        zc = [self.zs[0][0]] + [s[1] for s in self.zs]
        nxc, nyc = len(xc), len(yc)
        v = lambda i, j, k: i + nxc * (j + nyc * k)
        o = ["FoamFile { version 2.0; format ascii; class dictionary; object blockMeshDict; }", "scale 0.001;", "vertices ("]
        o += [f"({x:.6f} {y:.6f} {z:.6f})" for z in zc for y in yc for x in xc]
        o += [");", "blocks ("]
        for k, zs in enumerate(self.zs):
            for j, ys in enumerate(self.ys):
                for i, xs in enumerate(self.xs):
                    o.append(f"hex ({v(i,j,k)} {v(i+1,j,k)} {v(i+1,j+1,k)} {v(i,j+1,k)} {v(i,j,k+1)} {v(i+1,j,k+1)} {v(i+1,j+1,k+1)} {v(i,j+1,k+1)}) "
                             f"({xs[2]} {ys[2]} {zs[2]}) simpleGrading (1 1 1)")
        o += [");", "edges ();", "defaultPatch { name walls; type wall; }", "boundary ();", "mergePatchPairs ();"]
        return "\n".join(o) + "\n"

    # ---- raster helpers
    def canvas(self):
        return Image.new("1", (int(round(self.L / PX)), int(round(self.H / PX))), 0)

    def frac(self, img):
        """Area fraction of a raster mask in every (I, J) cell."""
        m = np.asarray(img, dtype=np.uint8).T.astype(np.int32)                 # [x, y]
        sat = np.zeros((m.shape[0] + 1, m.shape[1] + 1), np.int64); sat[1:, 1:] = m.cumsum(0).cumsum(1)
        i = np.rint(self.xe / PX).astype(int); j = np.rint(self.ye / PX).astype(int)
        v = sat[np.ix_(i, j)]
        tot = v[1:, 1:] - v[:-1, 1:] - v[1:, :-1] + v[:-1, :-1]
        return tot / np.outer(np.diff(i), np.diff(j))

    def rect_frac(self, x0, y0, x1, y1):
        cx = np.clip(np.minimum(self.xe[1:], x1) - np.maximum(self.xe[:-1], x0), 0, None) / np.diff(self.xe)
        cy = np.clip(np.minimum(self.ye[1:], y1) - np.maximum(self.ye[:-1], y0), 0, None) / np.diff(self.ye)
        return np.outer(cx, cy)

    def klayer(self, name):
        return [k for k, n in enumerate(self.kname) if n == name]

    def to_foam(self, arr):
        out = np.empty(arr.size); out[self.cellid.ravel()] = arr.ravel(); return out

    def from_foam(self, vec):
        return vec[self.cellid]


def pad_on(p, layer):
    if p["type"] == "np_thru_hole": return False
    L = p["layers"]
    return p["type"] == "thru_hole" or layer in L or "*.Cu" in L or ("F&B.Cu" in L and layer in ("F.Cu", "B.Cu"))


def copper_mask(G, B, layer, net=None):
    img = G.canvas(); d = ImageDraw.Draw(img); s = 1 / PX
    for z in B["zones"]:
        if z["layer"] == layer and (net is None or z["net"] == net) and len(z["pts"]) >= 3:
            d.polygon([(x * s, y * s) for x, y in z["pts"]], fill=1)
    for x0, y0, x1, y1, w, l, n in B["segments"]:
        if l != layer or (net is not None and n != net): continue
        r = w * s / 2
        d.line([(x0 * s, y0 * s), (x1 * s, y1 * s)], fill=1, width=max(int(round(w * s)), 1))
        for x, y in ((x0, y0), (x1, y1)): d.ellipse([x * s - r, y * s - r, x * s + r, y * s + r], fill=1)
    for x, y, size, drill, n in B["vias"]:
        if net is None or n == net:
            r = size * s / 2; d.ellipse([x * s - r, y * s - r, x * s + r, y * s + r], fill=1)
    for f in B["footprints"]:
        for p in f["pads"]:
            if pad_on(p, layer) and (net is None or p["net"] == net):
                d.rectangle([(p["x"] - p["ex"]) * s, (p["y"] - p["ey"]) * s, (p["x"] + p["ex"]) * s, (p["y"] + p["ey"]) * s], fill=1)
    return img


def barrel_frac(G, B, net=None, hub_holes=True):
    """Plated-barrel copper area per cell / cell area (through vias and plated pad holes). A barrel is spread over the
    cells its drill covers, so a cell smaller than a barrel does not clip it (a per-cell 0.5 cap did exactly that on
    0.125 mm cells and faked a mesh-dependent hub temperature); the fraction is limited to 1."""
    a = np.zeros((G.nx, G.ny))
    pts = [(x, y, dr) for x, y, size, dr, n in B["vias"] if net is None or n == net]
    for f in B["footprints"]:
        for p in f["pads"]:
            if p["type"] == "thru_hole" and p["drill"] > 0 and (net is None or p["net"] == net) and (net is not None or p["drill"] <= 0.6):
                pts.append((p["x"], p["y"], p["drill"]))
    for x, y, dr in pts:
        r = dr / 2
        i0 = max(int(np.searchsorted(G.xe, x - r, "right")) - 1, 0); i1 = min(int(np.searchsorted(G.xe, x + r, "left")), G.nx)
        j0 = max(int(np.searchsorted(G.ye, y - r, "right")) - 1, 0); j1 = min(int(np.searchsorted(G.ye, y + r, "left")), G.ny)
        if i1 <= i0 or j1 <= j0: continue
        wx = np.clip(np.minimum(G.xe[i0 + 1:i1 + 1], x + r) - np.maximum(G.xe[i0:i1], x - r), 0, None)
        wy = np.clip(np.minimum(G.ye[j0 + 1:j1 + 1], y + r) - np.maximum(G.ye[j0:j1], y - r), 0, None)
        w = np.outer(wx, wy)
        a[i0:i1, j0:j1] += math.pi * (dr - TP) * TP * 1e-6 * w / w.sum()
    return np.minimum(a / G.area, 1.0)


# ---- OpenFOAM field I/O
DIMS = dict(T="[0 0 0 1 0 0 0]", kxy="[1 1 -3 -1 0 0 0]", kz="[1 1 -3 -1 0 0 0]", Q="[1 -1 -3 0 0 0 0]", G1="[1 -1 -3 -1 0 0 0]",
            G2="[1 -1 -3 -1 0 0 0]", Rr="[1 -1 -3 -4 0 0 0]", sig="[-1 -3 3 0 0 2 0]", Isrc="[0 -3 0 0 0 1 0]", Gpin="[-1 -5 3 0 0 2 0]")


def write_field(path, name, dims, vec):
    with open(path, "w") as f:
        f.write(f"FoamFile {{ version 2.0; format ascii; class volScalarField; object {name}; }}\ndimensions {dims};\n")
        if np.isscalar(vec) or np.ptp(vec) == 0:
            f.write(f"internalField uniform {float(vec if np.isscalar(vec) else vec[0]):.9g};\n")
        else:
            f.write(f"internalField nonuniform List<scalar> {len(vec)}\n(\n")
            np.savetxt(f, vec, fmt="%.9g")
            f.write(")\n;\n")
        f.write("boundaryField { walls { type zeroGradient; } }\n")


def read_field(path):
    s = open(path).read()
    m = re.search(r"internalField\s+nonuniform\s+List<scalar>\s+(\d+)\s*\(", s)
    if not m:
        return float(re.search(r"internalField\s+uniform\s+([-\d.eE+]+)", s).group(1))
    a = np.fromstring(s[m.end():s.index(")", m.end())], sep="\n")
    assert len(a) == int(m.group(1)); return a
