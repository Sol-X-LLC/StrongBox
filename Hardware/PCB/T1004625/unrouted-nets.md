# T1004625 unrouted nets (KiCad 10.0.9 DRC on the committed board)

DRC: **0 violations, 1 unconnected items** on 1 nets. ERC: 0 violations. Schematic parity issues: 0. The board cannot work until these are routed.

Cause for every item below: the scripted router (route.py + tools/complete_nets.py) found no path that KiCad DRC accepts within its time bound; the two ends are given so they can be closed by hand.

| Net | Items | Open between |
|---|---|---|
| `USB_DM` | 1 | Track [USB_DM] at (9.88, 92.55) to Pad 72 [USB_DM] of U2 at (72.20, 88.08) |
