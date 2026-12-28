#!/usr/bin/env python3
"""150x140 refit of enclosure.py with positions read from the board. CAD y = 140 - KiCad y."""
import json, enclosure as e

F = json.load(open("board_150x140.json"))["footprints"]
H = 140.0
xy = lambda r: (F[r]["x"], H - F[r]["y"])

def window(r, m=3.0):
    x0, y0, x1, y1 = F[r]["box"]
    return ((x0 + x1) / 2, H - (y0 + y1) / 2, x1 - x0 + 2 * m, y1 - y0 + 2 * m)

v = dict(L=150.0, W=H, hubs=[xy("U1"), xy("U2")], regs=[xy(f"U{i}") for i in (5, 6, 7, 8)],
         holes=[xy(f"H{i}") for i in range(1, 5)],
         ports={"-x": [xy("J1")[1], xy("J2")[1]], "+x": [xy(f"J{i}")[1] for i in range(3, 9)]},
         lid=[window("J9"), window("J10"), window("J11")])
res = e.build("150x140", v)
res.pop("port_to_corner_pad_mm")
OVERMOLD = 19.4
pitch = {}
for side in v["ports"]:
    ys = sorted(v["ports"][side])
    pitch[side] = [round(b - a, 2) for a, b in zip(ys, ys[1:])]
res.update(port_pitch_mm=pitch, overmold_gap_mm={s: [round(p - OVERMOLD, 2) for p in q] for s, q in pitch.items()},
           holes_cad=v["holes"], hubs_cad=v["hubs"])
json.dump(res, open("enclosure_150x140.json", "w"), indent=1)
print(json.dumps(res))
