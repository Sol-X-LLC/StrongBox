"""Delete the track/via stubs a DRC report flags as dangling (left over from rip-up); refill zones.

usage: strip_dangling.py <board.kicad_pcb> <drc.json>     exits 3 when nothing was flagged
"""
import json, sys
import pcbnew

board, rep = sys.argv[1], json.load(open(sys.argv[2]))
ids = {i["uuid"] for v in rep["violations"] if v["type"] in ("track_dangling", "via_dangling") for i in v["items"]}
if not ids:
    sys.exit(3)
pro_path = board.replace(".kicad_pcb", ".kicad_pro")
pro = open(pro_path).read()
bd = pcbnew.LoadBoard(board)
for t in list(bd.GetTracks()):
    if t.m_Uuid.AsString() in ids:
        bd.RemoveNative(t)
pcbnew.ZONE_FILLER(bd).Fill(bd.Zones())
pcbnew.SaveBoard(board, bd)
open(pro_path, "w").write(pro)
print("stripped", len(ids))
