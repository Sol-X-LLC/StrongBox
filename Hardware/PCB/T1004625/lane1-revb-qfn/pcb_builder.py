#!/usr/bin/env python3
"""PCB builder (runs under KiCad 10's python: `python3` in the kicad/kicad:10.0 image).

Reads the schematic netlist exported by `kicad-cli sch export netlist --format kicadxml` (the same
data KiCad's "Update PCB from Schematic" uses), loads stock/project footprints, assigns pad nets by
pad number, links each footprint to its schematic symbol UUID (so DRC --schematic-parity works),
and places them per a placement table.  KIIDs of footprints are derived from the symbol UUIDs.
"""
import xml.etree.ElementTree as ET
import pcbnew

MM = pcbnew.FromMM


def read_netlist(path):
    root = ET.parse(path).getroot()
    comps = {}
    for c in root.find("components"):
        ref = c.get("ref")
        tstamps = c.find("tstamps")
        comps[ref] = dict(value=c.findtext("value"), footprint=c.findtext("footprint"), datasheet=(c.findtext("datasheet") or "").strip(),
                          uuid=(tstamps.text if tstamps is not None else c.findtext("tstamp")).strip(), pins={})
    for n in root.find("nets"):
        name = n.get("name")
        for node in n.findall("node"):
            ref, pin = node.get("ref"), node.get("pin")
            if ref in comps:
                comps[ref]["pins"][pin] = name
    return comps


def load_fp(fpid, libdirs):
    lib, name = fpid.split(":", 1)
    fp = pcbnew.FootprintLoad(libdirs[lib], name)
    if fp is None:
        raise RuntimeError(f"footprint not found {fpid}")
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    return fp


def populate(board, comps, placement, libdirs):
    """placement: {ref: (x_mm, y_mm, rot_deg, side 'F'|'B')}. Returns list of refs without placement."""
    netinfo = {}
    names = set()
    for c in comps.values():
        names.update(c["pins"].values())
    for nm in sorted(names):
        ni = pcbnew.NETINFO_ITEM(board, nm)
        board.Add(ni)
        netinfo[nm] = ni
    missing = []
    for ref in sorted(comps):
        c = comps[ref]
        fp = load_fp(c["footprint"], libdirs)
        fp.SetReference(ref)
        fp.SetValue(c["value"])
        fp.SetPath(pcbnew.KIID_PATH("/" + c["uuid"]))
        ds = c.get("datasheet", "")
        if ds and ds != "~":
            for fld in fp.GetFields():
                if fld.GetName() == "Datasheet":
                    fld.SetText(ds)
        if ref not in placement:
            missing.append(ref)
            x, y, rot, side = 0, 0, 0, "F"
        else:
            x, y, rot, side = placement[ref]
        board.Add(fp)
        if side == "B":
            fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_TOP_BOTTOM if hasattr(pcbnew, "FLIP_DIRECTION_TOP_BOTTOM") else False)
        fp.SetOrientationDegrees(rot)
        fp.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
        for pad in fp.Pads():
            num = pad.GetNumber()
            nm = c["pins"].get(num)
            if nm and nm in netinfo:
                pad.SetNet(netinfo[nm])
    return missing, netinfo


def add_zone(board, netinfo, net, layer, pts_mm, clearance=0.2, min_w=0.15, priority=0, thermal=True):
    z = pcbnew.ZONE(board)
    z.SetLayer(layer)
    if net:
        z.SetNet(netinfo[net])
    ol = z.Outline()
    ol.NewOutline()
    for x, y in pts_mm:
        ol.Append(MM(x), MM(y))
    z.SetLocalClearance(MM(clearance))
    z.SetMinThickness(MM(min_w))
    z.SetAssignedPriority(priority)
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL if thermal else pcbnew.ZONE_CONNECTION_FULL)
    z.SetThermalReliefGap(MM(0.25))
    z.SetThermalReliefSpokeWidth(MM(0.3))
    board.Add(z)
    return z


def add_via(board, netinfo, net, x, y, dia=0.6, drill=0.3):
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
    v.SetWidth(MM(dia))
    v.SetDrill(MM(drill))
    v.SetViaType(pcbnew.VIATYPE_THROUGH)
    v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    v.SetNet(netinfo[net])
    board.Add(v)
    return v


def add_track(board, netinfo, net, pts, width, layer):
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(pcbnew.VECTOR2I(MM(x1), MM(y1)))
        t.SetEnd(pcbnew.VECTOR2I(MM(x2), MM(y2)))
        t.SetWidth(MM(width))
        t.SetLayer(layer)
        t.SetNet(netinfo[net])
        board.Add(t)


def fill_zones(board):
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
