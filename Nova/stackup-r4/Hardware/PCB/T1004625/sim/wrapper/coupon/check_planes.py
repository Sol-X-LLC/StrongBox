#!/usr/bin/env python3
"""Fail (exit 1) when a copper layer of a gerber2ems geometry is not on a z mesh line.
An off-grid layer is dropped by openEMS without a message (gerber2ems z-grid truncation defect, patch 0001).
usage: check_planes.py <case dir | geometry.xml>"""
import os, sys
import xml.etree.ElementTree as ET

p = sys.argv[1]
if os.path.isdir(p):
    p = os.path.join(p, "ems", "geometry", "geometry.xml")
r = ET.parse(p).getroot()
z = [float(v) for v in r.find(".//RectilinearGrid").find("ZLines").text.split(",")]
bad = 0
for prop in r.find(".//Properties"):
    name = prop.get("Name", "")
    prims = prop.find("Primitives")
    if not name.startswith("Gerber_") or prims is None:
        continue
    zs = set()
    for pr in prims:
        if pr.tag == "Polygon":
            zs.add(float(pr.get("Elevation")))
        elif pr.tag == "LinPoly":
            e = float(pr.get("Elevation")); zs.add(e); zs.add(e + float(pr.get("Length")))
    for e in sorted(zs):
        d = min(abs(e - v) for v in z)
        ok = d < 1e-6
        bad += not ok
        print(f"{name} z={e:.4f} nearest mesh line off by {d:.4f} grid units  {'ok' if ok else 'OFF GRID: layer will be dropped'}")
sys.exit(1 if bad else 0)
