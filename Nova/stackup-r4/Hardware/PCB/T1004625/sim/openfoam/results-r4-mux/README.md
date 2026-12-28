# Thermal inputs for the multiplexer part change (HD3SS3212 + TUSB321AI): CALCULATED, no case re-run

**Calculation only. Nothing was built or measured. The thermal cases were NOT re-run:** the model reads part positions and
values from the board file, and the board carried the HD3SS3220 on all 8 ports when this was written (see the board-state line at the end).

| Per port | Present | With the change | Source |
|---|---|---|---|
| Parts | HD3SS3220 | HD3SS3212I + TUSB321AI | - |
| Quiescent power | 0.7 mA typ / 0.9 mA max, taken at 5 / 5.5 V: 3.5 / 5.0 mW | switch 0.6 / 0.8 mA at 3.3 / 3.6 V: 2.0 / 2.9 mW; controller 70 uA at 5 / 5.5 V: 0.35 / 0.39 mW; together 2.3 / 3.3 mW | TI SLLSES1E p6; SLASE74F p6; SLLSER2A p5 |
| Heat the thermal model assigns | 15 mW + half of the VCONN power | not changed in the model; the data-sheet sum above is 11.7 mW lower | thermal-mech/electrothermal.py |
| VCONN switch loss at 200 mA | inside the HD3SS3220 | inside the TUSB321AI: 1.25 ohm x (0.2 A)^2 = 50 mW, in a 1.6 mm part with 83.4 K/W junction-to-board: about 4.2 K above the board at that load | SLLSER2A p4, p6 |
| Rated ambient | -40 to +85 C | -40 to +85 C for both parts | SLASE74F p5; SLLSER2A p4 |
| Junction-to-board | 22.6 K/W (psi-JB) | switch 1.6 K/W (psi-JB); controller 83.4 K/W | SLLSES1E p6; SLASE74F p5; SLLSER2A p4 |

What it means for the plate limit: today the multiplexers set it (73.9 C at zero margin, design load, set by UM7 with an 11.1 K
rise that is almost all board heating from the hubs and the port power path, results-r4/plate_limits.csv). The new parts have the
same +85 C rating and sit on the same board area, so the limit is expected to stay within a few tenths of a kelvin of 73.9 C: UNMEASURED
until the cases are re-run on a converted board. The -Q1 switch (+105 C) would not raise it, because the CC controller is a +85 C part.
Parts over rating at +85 C plate: 18 before; expected 18 + 6 (the 6 controllers of the converted downstream ports join the switches), UNMEASURED.

Board state: the six downstream ports (3 to 8) are converted, the two upstream ports are not. On converted ports the CC controller sits on the bottom side, about 5 mm from the switch. The thermal model reads the parts from the board, so the converted ports are in its input, but no case was re-run and no result here is for the converted board.
