#!/usr/bin/env python3
"""Stackup loading + cross-section builders for mtl2d (lane openems-si)."""
import json, re, hashlib, pathlib
from mtl2d import XSection

MASK_DEFAULT = (0.020, 3.5, 0.025)      # LPI mask over outer copper: 20 um, Dk 3.5, Df 0.025 (ASSUMED, as lane stackup)


def load_stackup(path):
    """-> dict(name, layers=[dict(name,type,t,er,df)], sha256). Accepts a .kicad_pcb or lane-stackup STACKUP.json."""
    p = pathlib.Path(path); raw = p.read_bytes(); sha = hashlib.sha256(raw).hexdigest(); txt = raw.decode()
    L = []
    if p.suffix == ".json":
        d = json.loads(txt)
        for l in d["layers"]:
            L.append(dict(name=l["name"], type=l["type"], t=l["t_mm"], er=l.get("er"), df=l.get("df")))
        name = d.get("name", p.name) + " [" + d.get("status", "?") + "]"
    else:
        i = txt.index("(stackup")
        j = min(k for k in (txt.find("(copper_finish", i), txt.find("(dielectric_constraints", i)) if k > 0)
        for m in re.finditer(r'\(layer "([^"]+)"(.*?)(?=\(layer "|$)', txt[i:j], re.S):
            n, body = m.group(1), m.group(2)
            g = lambda k: (re.search(r'\(%s "?([^")]+)"?\)' % k, body) or [None, None])[1]
            typ = g("type"); th = g("thickness")
            if th is None: continue
            kind = typ if typ in ("copper", "core", "prepreg") else "soldermask"
            L.append(dict(name=n, type=kind, t=float(th), er=float(g("epsilon_r")) if g("epsilon_r") else None,
                          df=float(g("loss_tangent")) if g("loss_tangent") else None))
        m = re.search(r'\(property "STACKUP" "([^"]+)"', txt)
        name = (m.group(1) if m else "board stackup") + " [as in board file]"
    return dict(name=name, layers=L, sha256=sha, path=str(p))


def _idx(st, layer):
    return next(i for i, l in enumerate(st["layers"]) if l["name"] == layer)


def section(st, layer, traces_x, hmin=0.002, mask=MASK_DEFAULT, near_plane_solid=True, legacy=False):
    """Cross-section for copper `layer`; traces_x = [(x0, x1), ...] in mm.
    Outer layers: masked microstrip over the adjacent plane.
    THICKNESS CONVENTION: a dielectric row is the face-to-face distance between the two copper rows around it (copper has
    its own rows), so a trace's embedding height is the whole prepreg row.  Until 2026-12-27 this took the row minus the
    copper thickness (copper counted twice); legacy=True reproduces that for the FR-4 comparison-only results.
    Inner layers: stripline between the two neighbouring copper layers (both taken as solid reference:
    In4 POWER islands are an AC reference only through decoupling - the 3D slice covers the split)."""
    L = st["layers"]; i = _idx(st, layer); cu = [k for k, l in enumerate(L) if l["type"] == "copper"]
    pos = cu.index(i); t = L[i]["t"]
    if pos in (0, len(cu) - 1):
        d = L[i + 1] if pos == 0 else L[i - 1]
        h = d["t"]
        return XSection([(0, h, d["er"], d["df"])], [(a, b, h, h + t) for a, b in traces_x], top_plane=None,
                        mask=mask, hmin=hmin), dict(kind="masked microstrip", h=h, er=d["er"], df=d["df"], t=t)
    up, dn = L[i - 1], L[i + 1]
    # copper sits on the core and is pressed into the prepreg; if both are the same type, into the thicker one
    emb_up = (up["type"] == "prepreg" and dn["type"] != "prepreg") or (up["type"] == dn["type"] and up["t"] >= dn["t"])
    base, emb = (dn, up) if emb_up else (up, dn)
    hb = base["t"]; he = emb["t"] - (t if legacy else 0.0)
    X = XSection([(0, hb, base["er"], base["df"]), (hb, hb + t + he, emb["er"], emb["df"])],
                 [(a, b, hb, hb + t) for a, b in traces_x], top_plane=hb + t + he, mask=None, hmin=hmin, box=1.5)
    return X, dict(kind="offset stripline", base_h=hb, base_er=base["er"], emb_h=he, emb_er=emb["er"],
                   near_ref=(L[cu[pos - 1]]["name"] if (emb_up) else L[cu[pos + 1]]["name"]) if he < hb else
                            (L[cu[pos + 1]]["name"] if emb_up else L[cu[pos - 1]]["name"]), t=t)


def pair_x(w, s):
    return [(-s / 2 - w, -s / 2), (s / 2, s / 2 + w)]
