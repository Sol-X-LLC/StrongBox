#!/usr/bin/env python3
"""Autoroute T1004625 (KiCad 10 python + freerouting 2.6.0 / OpenJDK 25).

  python3 route_board.py [passes] [timeout_s]
  python3 route_board.py --import-only <board.ses>   (import a finished SES into the placed board, refill, save)
1. ExportSpecctraDSN (In1/In3/In6 GND and In4 5V_A/5V_B zones become planes), restrict USB3 SS nets to F.Cu + B.Cu
   (microstrips over In1 / In6 GND, the solved 90-ohm geometry, zero-stub F<->B vias) via (use_layer F.Cu B.Cu);
2. freerouting -de board.dsn -do board.ses -mp <passes>;
3. ImportSpecctraSES, refill zones, save.
Freerouting does not couple differential pairs; intra-pair skew is measured afterwards by si_report.py.
"""
import os
import re
import subprocess
import sys
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
PCB = os.path.join(HERE, "T1004625-Orin-Camera-Connection.kicad_pcb")
JAVA = "/usr/lib/jvm/java-25-openjdk-amd64/bin/java"
JAR = os.path.expanduser("~/tools/freerouting.jar")


def restrict_ss_to_fcu(dsn_text):
    """Find the DSN net class that holds the USB3 SS nets and force it onto F.Cu/B.Cu."""
    def fix(m):
        body = m.group(0)
        if "USB3_SS_90R" in body and "use_layer" not in body:
            body = body.replace("(circuit", "(circuit\n        (use_layer F.Cu B.Cu)", 1)
        return body
    return re.sub(r"\(class USB3_SS_90R.*?\n    \)", fix, dsn_text, flags=re.S)


def import_ses(ses):
    b = pcbnew.LoadBoard(os.path.join(HERE, "build", "placed.kicad_pcb"))
    assert pcbnew.ImportSpecctraSES(b, ses), "SES import failed"
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    b.Save(PCB)
    vias = sum(1 for t in b.GetTracks() if t.GetClass() == "PCB_VIA")
    segs = sum(1 for t in b.GetTracks() if t.GetClass() == "PCB_TRACK")
    print("imported", ses, "tracks", segs, "vias", vias)


def main():
    if len(sys.argv) > 2 and sys.argv[1] == "--import-only":
        return import_ses(sys.argv[2])
    passes = sys.argv[1] if len(sys.argv) > 1 else "30"
    tmo = int(sys.argv[2]) if len(sys.argv) > 2 else 5400
    b = pcbnew.LoadBoard(PCB)
    build = os.path.join(HERE, "build")
    os.makedirs(build, exist_ok=True)
    dsn, ses = os.path.join(build, "board.dsn"), os.path.join(build, "board.ses")
    assert pcbnew.ExportSpecctraDSN(b, dsn), "DSN export failed"
    txt = open(dsn).read()
    txt2 = restrict_ss_to_fcu(txt)
    print("ss class restricted to F.Cu/B.Cu:", txt2 != txt)
    open(dsn, "w").write(txt2)
    cmd = [JAVA, "-Xmx6g", "-jar", JAR, "-de", dsn, "-do", ses, "-mp", passes, "-mt", "3", "--gui.enabled=false"]
    print(" ".join(cmd), flush=True)
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=tmo)
    open(os.path.join(build, "freerouting.log"), "w").write(r.stdout + r.stderr)
    print("freerouting rc", r.returncode)
    assert os.path.exists(ses), "no SES produced"
    b = pcbnew.LoadBoard(PCB)
    assert pcbnew.ImportSpecctraSES(b, ses), "SES import failed"
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    b.Save(PCB)
    vias = sum(1 for t in b.GetTracks() if t.GetClass() == "PCB_VIA")
    segs = sum(1 for t in b.GetTracks() if t.GetClass() == "PCB_TRACK")
    print("tracks", segs, "vias", vias)


if __name__ == "__main__":
    main()
