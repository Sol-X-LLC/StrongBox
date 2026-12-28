#!/usr/bin/env python3
"""Refill all zones and save (KiCad 10 pcbnew). The .kicad_pro next to the board is put back byte for byte.

usage: refill_zones.py <board.kicad_pcb>
"""
import pathlib, sys
import pcbnew
p = pathlib.Path(sys.argv[1]); pro = p.with_suffix(".kicad_pro")
keep = pro.read_bytes() if pro.exists() else None
b = pcbnew.LoadBoard(str(p))
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(str(p), b)
if keep is not None:
    pro.write_bytes(keep)
p.with_suffix(".kicad_prl").unlink(missing_ok=True)
