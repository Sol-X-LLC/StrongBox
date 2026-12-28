#!/usr/bin/env python3
"""Audit lane: dump a KiCad board to plain JSON (tracks, vias, pads, zones, fills, rule areas). Own read, pcbnew only.
usage: extract.py board.kicad_pcb out.json"""
import sys, json, hashlib, pcbnew
T = pcbnew.ToMM
b = pcbnew.LoadBoard(sys.argv[1])
ln = lambda i: b.GetLayerName(i)
out = dict(sha256=hashlib.sha256(open(sys.argv[1], 'rb').read()).hexdigest(), tracks=[], arcs=[], vias=[], pads=[], fps=[], zones=[], fills={}, netclass={})
for t in b.GetTracks():
    c = t.GetClass()
    if c == 'PCB_VIA':
        p = t.GetPosition()
        out['vias'].append([t.GetNetname(), T(p.x), T(p.y), T(t.GetDrillValue()), T(t.GetWidth(pcbnew.F_Cu)), ln(t.TopLayer()), ln(t.BottomLayer())])
    else:
        a, e = t.GetStart(), t.GetEnd()
        rec = [t.GetNetname(), ln(t.GetLayer()), T(a.x), T(a.y), T(e.x), T(e.y), T(t.GetWidth())]
        if c == 'PCB_ARC':
            m = t.GetMid(); rec += [T(m.x), T(m.y)]; out['arcs'].append(rec)
        else:
            out['tracks'].append(rec)
for f in b.GetFootprints():
    p = f.GetPosition()
    out['fps'].append([f.GetReference(), f.GetValue(), T(p.x), T(p.y), f.GetOrientationDegrees(), ln(f.GetLayer()), str(f.GetFPID().GetUniStringLibId())])
    for pad in f.Pads():
        q = pad.GetPosition()
        layers = [ln(l) for l in pad.GetLayerSet().CuStack()]
        poly = pcbnew.SHAPE_POLY_SET()
        lay0 = pad.GetLayerSet().CuStack()[0] if layers else pcbnew.F_Cu
        pad.TransformShapeToPolygon(poly, lay0, 0, 2000, pcbnew.ERROR_INSIDE)
        pts = []
        if poly.OutlineCount():
            o = poly.Outline(0)
            pts = [[T(o.CPoint(i).x), T(o.CPoint(i).y)] for i in range(o.PointCount())]
        out['pads'].append([f.GetReference(), pad.GetNumber(), pad.GetNetname(), T(q.x), T(q.y), layers, T(pad.GetDrillSize().x), pts])
for z in b.Zones():
    o = z.Outline()
    pts = []
    for k in range(o.OutlineCount()):
        oo = o.Outline(k)
        pts.append([[T(oo.CPoint(i).x), T(oo.CPoint(i).y)] for i in range(oo.PointCount())])
    layers = [ln(l) for l in z.GetLayerSet().Seq()]
    out['zones'].append(dict(net=z.GetNetname(), name=z.GetZoneName(), layers=layers, rule_area=z.GetIsRuleArea(), prio=z.GetAssignedPriority(),
                             clearance=T(z.GetLocalClearance()) if z.GetLocalClearance() is not None else None, minw=T(z.GetMinThickness()),
                             no_tracks=z.GetDoNotAllowTracks() if z.GetIsRuleArea() else None, no_vias=z.GetDoNotAllowVias() if z.GetIsRuleArea() else None,
                             no_pour=z.GetDoNotAllowZoneFills() if z.GetIsRuleArea() else None, no_fp=z.GetDoNotAllowFootprints() if z.GetIsRuleArea() else None,
                             outline=pts))
    if not z.GetIsRuleArea():
        for l in z.GetLayerSet().Seq():
            fp = z.GetFilledPolysList(l)
            for k in range(fp.OutlineCount()):
                oo = fp.Outline(k)
                holes = []
                for h in range(fp.HoleCount(k)):
                    hh = fp.Hole(k, h)
                    holes.append([[T(hh.CPoint(i).x), T(hh.CPoint(i).y)] for i in range(hh.PointCount())])
                out['fills'].setdefault(ln(l), []).append([z.GetNetname(), [[T(oo.CPoint(i).x), T(oo.CPoint(i).y)] for i in range(oo.PointCount())], holes])
for code, net in b.GetNetsByNetcode().items():
    out['netclass'][net.GetNetname()] = net.GetNetClassName()
ds = b.GetDesignSettings()
st = []
try:
    sd = ds.GetStackupDescriptor()
    for it in sd.GetList():
        st.append([it.GetTypeName(), it.GetLayerName() if hasattr(it, 'GetLayerName') else '', T(it.GetThickness()), it.GetMaterial(), it.GetEpsilonR(), it.GetLossTangent()])
except Exception as ex:
    st = ['ERR ' + str(ex)]
out['stackup'] = st
out['thickness'] = T(ds.GetBoardThickness())
json.dump(out, open(sys.argv[2], 'w'))
print(sys.argv[1].split('/')[-1][:10], out['sha256'][:12], 'tracks', len(out['tracks']), 'arcs', len(out['arcs']), 'vias', len(out['vias']), 'pads', len(out['pads']), 'zones', len(out['zones']), 'fill polys', {k: len(v) for k, v in out['fills'].items()})
