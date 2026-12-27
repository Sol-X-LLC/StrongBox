#!/usr/bin/env python3
"""Where the SuperSpeed / USB2 channels are NOT at the solved coupled geometry, and whether it matters.

Every 0.1 mm sample of each pad-to-pad path (sparam.py) that is not at the solved width/gap is named after
the nearest pad of its own pair (within REACH mm): connector entry, ESD array, AC capacitor, mux, hub;
anything farther is "open run" (bends, layer changes, length serpentines: NOT pinned by a pad pitch).
Each channel is then re-simulated (a) as routed, (b) with the pad-pinned samples forced to the solved geometry,
(c) with every sample forced to it. Same cascade and ASSUMED lumped models as sparam.py; simulated only.
usage: pinned.py board.kicad_pcb tag     (writes results/pinned_<tag>.{csv,json})"""
import csv, json, math, os, sys
import numpy as np
import sparam as P
import skew_report as S
import pcbnew

REACH = 2.0
NAMES = ["connector entry", "ESD array", "AC capacitor", "mux pins", "hub pins", "open run"]


def part_class(ref, value):
    if ref.startswith("J"):
        return "connector entry"
    if ref.startswith("D"):
        return "ESD array"
    if ref.startswith("C"):
        return "AC capacitor"
    if ref in ("U1", "U2"):
        return "hub pins"
    if "HD3SS" in value:
        return "mux pins"
    return None


def at_nominal(s):
    nw, ng = P.NOMINAL[s[1]]
    return s[3] is not None and abs(s[2] - nw) < 1e-3 and abs(s[3] - ng) <= 0.011


def ideal(s):
    w, g = P.NOMINAL[s[1]]
    return ("line", s[1], w, g) + s[4:]


def main():
    board, tag = sys.argv[1], sys.argv[2]
    bd = pcbnew.LoadBoard(board)
    S.load(bd)
    value = {f.GetReference(): f.GetValue() for f in bd.GetFootprints()}
    rows = []
    for name, kind, parts in S.channels():
        sec = P.channel_sections(name, kind, parts)
        pads = []
        for pn in parts:
            for net in pn:
                for k in S.NETS[net]:
                    c = part_class(k[0], value[k[0]])
                    if c:
                        q = S.pads[k].GetPosition()
                        pads.append((q.x, q.y, c))
        length = dict.fromkeys(NAMES, 0.0)
        pinned, full = [], []
        for s in sec:
            if s[0] != "line" or at_nominal(s):
                pinned.append(s)
                full.append(s)
                continue
            d, c = min((math.dist(s[5], (x, y)) / 1e6, c) for x, y, c in pads)
            c = c if d <= REACH else "open run"
            length[c] += s[4]
            pinned.append(s if c == "open run" else ideal(s))
            full.append(ideal(s))
        total = sum(s[4] for s in sec if s[0] == "line")
        spot = 2.5e9 if kind == "SuperSpeed" else 240e6
        fmax = 2.5e9 if kind == "SuperSpeed" else 720e6
        f = np.linspace(10e6, fmax, 250)
        row = dict(channel=name, kind=kind, length_mm=round(total, 2))
        row.update({f"off_{k.replace(' ', '_')}_mm": round(v, 2) for k, v in length.items()})
        for tagx, secx in (("routed", sec), ("pins_ideal", pinned), ("all_ideal", full)):
            s11, s21 = P.sdd(P.chain(secx, f))[:2]
            row[f"sdd11_{tagx}_db"] = round(float(20 * np.log10(np.abs(s11).max())), 2)
            row[f"sdd21_{tagx}_db"] = round(float(20 * np.log10(abs(s21[-1] if kind == "SuperSpeed" else s21[np.argmin(abs(f - spot))]))), 3)
        rows.append(row)
    json.dump(rows, open(os.path.join(P.HERE, "results", f"pinned_{tag}.json"), "w"), indent=1)
    with open(os.path.join(P.HERE, "results", f"pinned_{tag}.csv"), "w") as out:
        w = csv.DictWriter(out, list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    for kind in ("SuperSpeed", "USB2"):
        r = [x for x in rows if x["kind"] == kind]
        tot = sum(x["length_mm"] for x in r)
        print(f"== {kind}: {len(r)} channels, {tot:.0f} mm")
        for n in NAMES:
            v = [x[f"off_{n.replace(' ', '_')}_mm"] for x in r]
            print(f"  off geometry, {n}: {sum(v):.0f} mm total, mean {sum(v) / len(r):.2f}, max {max(v):.2f} mm per channel, "
                  f"in {sum(a > 0.05 for a in v)} channels")
        for t in ("routed", "pins_ideal", "all_ideal"):
            a = max(r, key=lambda x: x[f"sdd11_{t}_db"])
            b = min(r, key=lambda x: x[f"sdd21_{t}_db"])
            print(f"  {t}: worst SDD11 {a[f'sdd11_{t}_db']} dB ({a['channel']}), worst SDD21 {b[f'sdd21_{t}_db']} dB ({b['channel']})")
        d11 = [x["sdd11_routed_db"] - x["sdd11_all_ideal_db"] for x in r]
        d21 = [x["sdd21_all_ideal_db"] - x["sdd21_routed_db"] for x in r]
        print(f"  cost of all off-geometry copper per channel: SDD21 {min(d21):.3f} to {max(d21):.3f} dB, SDD11 {min(d11):+.1f} to {max(d11):+.1f} dB")


if __name__ == "__main__":
    main()
