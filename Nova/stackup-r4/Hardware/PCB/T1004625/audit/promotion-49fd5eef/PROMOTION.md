# Board 49fd5eef promoted to the default branch

Simulation, calculation and file inspection only. Nothing was built or measured. The design is not ready for fabrication.

Default board `49fd5eef1ddced6e050883526c8bb141023b36e6884852bee164ffb441f20cd8`, package zip
`a0ee2393590fd956cd00de509d7fcc6b2f20149be98558eba1205fdde9b8b887`. The previous board `982745b4...` and its package stay in
history at commit `a885bcb`.

## Independent check before the merge (KiCad 10.0.9)

| Check | 982745b4 | 49fd5eef | File |
|---|---|---|---|
| ERC / DRC / unconnected / parity, project settings | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 | gates.json |
| Same with the 9 switched-off check types on | 24 warnings | the same 24 warnings | gates.json |
| Precheck | 150 pass / 112 fail / 65 unmeasured | 154 / 108 / 65, no pass lost | precheck-49fd5eef.txt |

## What differs between the two boards (object level: object-diff.json)

- Hub exposed pads U1 / U2 pad 89: 16 to 36 ground holes each (footprint pads).
- Tracks of DS4, DS5 and DS8 USB 2.0 only (six nets, In2): wider, and re-spaced to the wider geometry. Centre lines move at
  most 0.030 mm with the same end points (track-centrelines.txt).
- Zone fill: +1V2_A and +1V2_B on In4, within 2.7 mm of the hub centres. No zone outline changed.
- Unchanged: all 1451 vias, all 32 SuperSpeed nets (1178 segments, 0 differing), 442 board nets and the net of every pad,
  544 footprints and their positions, board drawings.

## What carries over in the trace

- Board-file facts: sysml/inspect_board.py re-run on 49fd5eef gives the same values; only the hash differs.
- 2D cascade rows: the table was re-run on 49fd5eef by the candidate.
- Thermal rows: judged again from the 36-hole runs, which were solved on f774f3e4 (same parts, holes, vias, stack; three
  USB 2.0 pair widths differ). Rows that need a case not solved on 36 holes went back to UNMEASURED.
- 3D signal-integrity results were solved on 982745b4. The J1 breakout (J1M) and via (VIA) inputs built from 49fd5eef are
  identical, so those carry over. The USB 2.0 window (XT, DS4 / DS5) differs and was not solved again. One solve is owed:
  that window on a second mesh and on 49fd5eef.

## Reading the passes

The independent re-audit (`../r4fix-reaudit/`) found that of the 11 PASS rows in the signal-integrity table only one is a
plain pass; the others are nominal-only, against a working or weaker limit, or a statement of inputs. Read the PASS rows of
the trace the same way.

3D notes in the trace come only from cases solved with absorbing (PML) side faces that pass the 3D work's own port
continuity gate (`../../sim/openems/rogers-R4/3d/results/open/port_gate.json`). That gate tests that each driven leg conducts and that
the two legs are not shorted; it does not separately test that every reference patch is joined to its plane.
