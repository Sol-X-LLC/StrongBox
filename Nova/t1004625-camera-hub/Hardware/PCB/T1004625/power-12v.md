# 12 V input, 900 mA-class ports: chosen design (NOT applied to the board)

As of 2026-12-27. **Status: next engineering step. The committed board still takes 5.2 V at J9 with about 0.36 A
minimum port limits.** Every figure below is calculated or read from a datasheet, a distributor page or the board
geometry. Nothing is built or measured. The design is not fab-ready. Export classification (EAR 9A515 / ITAR) is
undetermined and must be settled before any fabrication or vendor step.

The direction (12 V in, 900 mA class per port) is **INFERRED, not confirmed by Blaze**. Confidence: medium for 12 V,
low to medium for 900 mA. Reversible: nothing on the board changed.

## 1. Evidence in Blaze's hub schematic (`Hardware/PCB/hx3-*`, head 7662d91)
| Fact | Where |
|---|---|
| 12 V barrel input, PJ-102AH | `hx3-power.kicad_sch`, `generate_schematic.py` |
| SF-1206F500-2 5 A fuse, SMBJ15A TVS | same |
| TPS56637 12 V to 5 V, 6 A buck (73.2k/10k) | same |
| TPS2553 port switches, ILIM 28.7k labelled "900mA" | `hx3-section-a..d.kicad_sch` |

Two cautions. That board is a different one (12 cameras, 4 hubs, USB-A). And 28.7k gives about 900 mA **nominal**
(minimum about 0.83 A by the TPS2553 equation), so it is not a 900 mA guarantee.

Alternatives considered: stay at 5 V input (current board); 4 V or bipolar input (the task prompt's "+-4 VDC",
still unexplained); keep 0.36 A ports (protects the budget, not a compliant USB source).

## 2. Chain
    J9 12 V -> F1 8 A fuse -> Q1 P-FET (reverse polarity) -> D11 TVS -> U9 eFuse (UV 9.45 V, OV 15.15 V,
    4.78 A min) -> U10 10 A buck, 5.31 V -> +5V_IN (existing) -> U3/U4 per-hub eFuse -> UP3..UP8 -> J3..J8

| Setting | Value | Result |
|---|---|---|
| Port limit, R3006..R8006 (six) | 64.9k -> **26.1k 1 %** | 0.908 / 0.989 / 1.081 A min / nom / max |
| Per-hub eFuse, R128 / R228 | 44.2k -> **21.0k 1 %** | 3.86 / 4.24 / 4.62 A; load with three ports at the limit is 3.71 A |
| 12 V eFuse ILIM | 16.9k 1 % | 4.78 / 5.20 / 5.62 A; worst input current 3.93 A at 10.8 V |
| 12 V eFuse dividers | 137k / 6.04k / 10.0k | UV 9.45 V, OV 15.15 V |
| Buck feedback | 100k / 23.2k, 0.1 %; CFF 10 pF + 4.99k | 5.31 V (5.25..5.37 V) |
| Buck frequency | RT to VCC, 400 kHz, forced PWM, spread spectrum off | |

**Why 5.31 V.** The receptacles are USB-C; vSafe5V is 4.75..5.5 V (USB Type-C / PD value recalled, not re-fetched:
confirm before build). At 5.167 V each port would need 24 mohm of copper or less; the board has 99..141 mohm. At 5.31 V
the limit is 152 mohm. Camera and cable tolerance of 5.37 V is **not checked** (Ximea). HD3SS3220 VDD5 is inside its
4.5..5.5 V range and under the 6 V absolute maximum.

## 3. Parts
"Fetched" = DigiKey product page read 2026-12-27. "Search" = undated search snippet, treat as weak.

| Ref | Part | Temperature | Grade | Stock | Lead |
|---|---|---|---|---|---|
| U10 | TI LM61495QRPHRQ1, 36 V 10 A buck | -40..+125 C ambient | AEC-Q100 grade 1 | **0** fetched (2,995 due 2027-03-23); a search snippet showed 4,766 | 26 wk |
| U9 | TI TPS25940AQRVCRQ1 eFuse | -40..+125 C | AEC-Q100 grade 1 | 13,396 fetched | 26 wk |
| Q1 | Vishay SQJ407EP-T1_GE3, 30 V P-FET, 4.4 mohm | -55..+150 C TJ on the page | AEC-Q101 | 15,111 fetched | 24 wk |
| D11 | Littelfuse SZ1SMB13AT3G, 13 V, 21.5 V clamp at 27.9 A | -65..+150 C | AEC-Q101 | 1,879 fetched | 19 wk |
| F1 | Littelfuse 0440008.WRA, 8 A, 63 V DC | -55..+150 C | AEC-Q200 per a distributor, maker test plan: confirm | 1,208 fetched | 27 wk |
| L9 | Vishay IHLP5050EZER2R2M5A, 2.2 uH, Isat 26 A, 13.5 x 12.9 x 5 mm | -55..+155 C | AEC-Q200 | 500 fetched | 23 wk |
| UP3..UP8 | TI TPS2553QDBVRQ1 (already fitted) | -40..+125 C | AEC-Q100 grade 1 | **0** fetched (3,000 due 2027-01-04) | 26 wk |
| Cin | Murata GCM32EC71H106KA03L, 10 uF 50 V 1210 X7S (x4) | -55..+125 C | AEC-Q200 | 56,991 search | - |
| D10 | 12 V zener, Nexperia BZT52H-C12 class (gate clamp) | not read | AEC-Q101 per listings | regional pages conflict | - |
| Cout | 8 x GRT21BD71A226ME13L 22 uF + KEMET T598D157M010ATE045 150 uF (both on the BOM) | -55..+125 C | AEC-Q200 | 0 / 0 (`bom-stock.csv`, 2026-12-26) | 19 / 39 wk |
| R, small C | E96 1 % / 0.1 % values in section 2; 100 nF, 470 nF, 1 uF, 22 nF, 10 pF | - | - | **MPNs not selected, stock not checked** | - |

Open part items: U10, D10 and Q1 have no footprint yet (RPH0016A, SOD-123F, PowerPAK SO-8L). The TPS25940 pin
limit is 20 V DC, 22 V for 10 ms; D11 can reach 21.5 V at its rated surge, so the margin is 0.5 V and the input
surge environment is unspecified. U9 and U10 are -40..+125 C parts; the board overall stays limited by hubs and
muxes (+85 C).

## 4. Current budget (from `power_12v_budget.py`; buck efficiency 92 % assumed)
| Case | 5 V out | Input at 10.8 / 12 / 13.2 V | Input power |
|---|---|---|---|
| Camera load (6 x 0.196 A) | 2.11 A | 1.10 / 0.99 / 0.90 A | 11.9 W |
| Compliance (6 x 0.90 A) | 6.33 A | 3.35 / 3.00 / 2.72 A | 36 W |
| All ports at limit maximum | 7.42 A | 3.93 / 3.52 / 3.20 A | 42 W |

The prompt's "7.0 +-0.5 A" is near the 5 V rail figure with all ports at the limit; that reading is a guess.

## 5. Loss and heat (W, at 12 V)
| Item | Camera load | Compliance | All at limit |
|---|---|---|---|
| Fuse, P-FET, 12 V eFuse | 0.05 | 0.49 | 0.68 |
| Buck with inductor (at 92 %) | 0.97 | 2.92 | 3.42 |
| Per-hub eFuses | 0.09 | 0.84 | 1.15 |
| Port switches | 0.02 | 0.41 | 0.60 |
| Port copper | 0.03 | 0.74 | 1.06 |
| **Total** | **1.17** | **5.41** | **6.92** |

The vehicle is in vacuum, so datasheet theta-JA figures do not apply. About 1 W more than today at camera load and
about 5..7 W at compliance load must reach the cold plate, concentrated at U10 and L9. `thermal-mech/` has **not**
been rerun. Owner: enclosure lane, after layout: add a pedestal and gap pad under the buck.

## 6. Copper
Port copper on 7662d91 (shortest track path, switch OUT to receptacle, 20 C):

| Port | J3 | J4 | J5 | J6 | J7 | J8 |
|---|---|---|---|---|---|---|
| mohm | 141 | 116 | 99 | 133 | 114 | 124 |
| V at receptacle pad, 0.9 A, 85 C copper | 4.763 | 4.790 | 4.810 | 4.772 | 4.793 | 4.782 |

Voltage meets 4.75 V by 13..60 mV, with 8 mohm per hub **assumed** for the 5 V planes and connector contacts and
cable excluded. **Temperature rise does not pass:** by the IPC-2221 long-trace estimate, the inner 0.6 mm runs (72 mm
on J3, 67 mm on J6) rise about 55 C at 1.08 A, and the 2..4 mm inner 0.25 mm necks are worse on paper (short necks
run cooler than that estimate).

| Net | Current | Outer 35 um, 10 / 20 C rise | Inner 18 um, 10 / 20 C rise |
|---|---|---|---|
| Port VBUS | 1.08 A | 0.33 / 0.22 mm | 1.69 / 1.11 mm |
| Per-hub 5 V | 4.6 A | 2.47 / 1.62 mm | 12.5 / 8.2 mm |
| Buck output | 7.5 A | 4.84 / 3.18 mm | 24.5 / 16.1 mm |
| 12 V input | 4.0 A | 2.03 / 1.33 mm | 10.3 / 6.8 mm |

Board work needed: move or widen the inner VBUS runs (outer 0.6 mm is enough, inner needs 1.1 mm or more); check
every 0.6 mm track and via count on the per-hub eFuse output and +5V_IN; pour the buck loop on outer copper. The
existing +5V_IN plane (16 mm, inner) is near a 20 C rise at 7.5 A.

## 7. Area, and why it is not on the board
39 front-end parts: about 554 mm2 of courtyard, about 1,100 mm2 with pours and routing (x2 assumed). The largest
free rectangles on 7662d91 (parts, outer tracks, vias and hole clearance marked) are 20.8 x 14.0 mm (top) and
45 x 14.2 mm (bottom). A buck power loop cannot be split across pockets, and a 5 mm tall inductor on the bottom
collides with the cold-plate side. Landing this needs placement changes, new power pours, VBUS rerouting, a mount and
mount re-screen and heat-model rerun. That is not a clean add-on, so **no resistor or copper change was applied**:
raising the port limits without the copper work would leave the inner VBUS runs overheating.

## 8. Scratch netlist check
`power_12v_scratch.py OUTDIR` patches a copy of `design.py` with the chain and the three resistor changes and writes
the schematic. KiCad 10.0.9 ERC on that copy: **0 violations** (556 parts). No scratch PCB layout was made, so DRC,
parity and signal-integrity effects are not evaluated.

## 9. Next engineering step, in order
1. Confirm with Blaze: input voltage and range, surge environment, whether 900 mA is required (keep 0.36 A if not).
2. Make room: outline growth or re-placement around J9 (the screw-lock option at about 150 x 182 mm would provide it).
3. Footprints for U10, Q1, D10; MPNs and stock for the passives; place and pour; widen VBUS and 5 V feeds.
4. Re-run ERC/DRC/parity, SS and USB2 skew and coupling, then the mount and heat models.
5. Bench: port voltage at 0.9 A, buck ripple and EMI next to SuperSpeed pairs, surge and reverse polarity.

## 10. Board gates at 7662d91 (rule check of the committed board; this design changes none of it)
`pcb_gate.py check` with `si/design-evidence.json` (coupling lane's ledger). Per-channel measurement lines are omitted.

```
G0 HEAD PASS
G1 PROVENANCE PASS
G2 RULECHECK PASS
G3 DIFFPAIR FAIL
    J1_RX1 coupled over 72.9% of its length, below 80%: not a controlled pair there
    J1_TX1 coupled over 69.8% of its length, below 80%: not a controlled pair there
    J1_TX2 coupled over 79.9% of its length, below 80%: not a controlled pair there
    J2_RX1 coupled over 72.9% of its length, below 80%: not a controlled pair there
    J2_TX1 coupled over 69.8% of its length, below 80%: not a controlled pair there
    J2_TX2 coupled over 79.9% of its length, below 80%: not a controlled pair there
    J3_RX1 coupled over 73.1% of its length, below 80%: not a controlled pair there
    J3_TX1 coupled over 70.0% of its length, below 80%: not a controlled pair there
    J3_TX2 coupled over 79.7% of its length, below 80%: not a controlled pair there
    J4_RX1 coupled over 73.1% of its length, below 80%: not a controlled pair there
    J4_TX1 coupled over 70.0% of its length, below 80%: not a controlled pair there
    J4_TX2 coupled over 79.7% of its length, below 80%: not a controlled pair there
    J5_RX1 coupled over 73.1% of its length, below 80%: not a controlled pair there
    J5_TX1 coupled over 70.0% of its length, below 80%: not a controlled pair there
    J5_TX2 coupled over 79.7% of its length, below 80%: not a controlled pair there
    J6_RX1 coupled over 73.1% of its length, below 80%: not a controlled pair there
    J6_TX1 coupled over 70.0% of its length, below 80%: not a controlled pair there
    J6_TX2 coupled over 79.7% of its length, below 80%: not a controlled pair there
    J7_RX1 coupled over 73.1% of its length, below 80%: not a controlled pair there
    J7_TX1 coupled over 70.0% of its length, below 80%: not a controlled pair there
    J7_TX2 coupled over 79.7% of its length, below 80%: not a controlled pair there
    J8_RX1 coupled over 73.1% of its length, below 80%: not a controlled pair there
    J8_TX1 coupled over 70.0% of its length, below 80%: not a controlled pair there
    J8_TX2 coupled over 79.7% of its length, below 80%: not a controlled pair there
    DS3 coupled over 74.9% of its length, below 80%: not a controlled pair there
    DS6 coupled over 73.7% of its length, below 80%: not a controlled pair there
    USB coupled over 76.2% of its length, below 80%: not a controlled pair there
G4 CLAIMS PASS
G5 MECH UNMEASURED
    UNMEASURED: ledger has no "mounts" section and no not_applicable reason for G5
G6 BOM UNMEASURED
    UNMEASURED: ledger has no "bom" section and no not_applicable reason for G6
G7 THERMAL UNMEASURED
    UNMEASURED: ledger has no "thermal" section and no not_applicable reason for G7
G8 POWER UNMEASURED
    UNMEASURED: ledger has no "power" section and no not_applicable reason for G8
G9 HARNESS UNMEASURED
    UNMEASURED: ledger has no "harness" section and no not_applicable reason for G9
G10 FAB UNMEASURED
    UNMEASURED: ledger has no "fab" section and no not_applicable reason for G10
G11 CHANGE PASS
G12 LANES UNMEASURED
    UNMEASURED: ledger has no "lanes" section and no not_applicable reason for G12
RESULT: 5 PASS, 1 FAIL, 7 UNMEASURED, 0 NA -> exit 2
```
