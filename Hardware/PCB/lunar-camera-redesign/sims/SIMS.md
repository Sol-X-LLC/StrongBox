# Lane D simulations (CIB + camera head), 2026-12-26

All numbers are model results on assumed inputs, not measurements. Limits tagged [assumed] are mine, not vendor limits.
Python: `uv run --with numpy --with scipy python X.py`. ngspice 39 (Daytona `kicad/kicad:9.0`): `run.sh` from inside `si/` or `power/`.

## Result summary

| Item | Result |
|---|---|
| Stackup impedance (+-10 %) | PASS after one loop (worst 8.9 %) |
| FPD-Link forward loss, 3 m | PASS, 8.1 dB vs 17 dB |
| PoC network | PASS nominal after adding 4.7 uH stage; marginal at derated corner (995 vs 1000 ohm) |
| CSI-2 loss / length | PASS; matching rules set |
| Power derating | PASS |
| Camera-rail step droop, SerDes-pin noise | PASS after design change (12 V PoC, 22 uF) |
| Coax short transient | **OPEN / FAIL** (passive energy above part ratings) |
| CIB thermal | PASS |
| Camera head thermal | PASS only with changes (G=0.02 W/K, 30 cm2 radiator, about 1.1 W heater); equator noon FAIL |
| CIB vibration, 12 mounts | PASS at GEVS; **FAIL** with x2 chassis amplification or a lost corner screw |

## Design changes this lane asks for
1. PoC rail = protected 12 V input directly (11.4 V worst), not a 9 V buck. Head regulator must accept 6-13 V.
2. PoC filter: 3 x BLM18HE152 + **4.7 uH (SRF >= 160 MHz) in parallel with 2 k** + 10 uH in parallel with 4.02 k, at both ends. Anti-pad under the first bead pad (pad C about 0.05 pF).
3. Head input capacitance 22 uF. MAX20089 ILIM 400 mA. Enable channels >= 3 ms apart.
4. Head: isolating mount 0.02 W/K (4 x G10 10 mm standoffs), 30 cm2 shaded radiator, thermostatic heater about 1.1 W.
5. CIB layout: FPD trace <= 5 cm (TI Table 8-3); CSI intra-pair <= 0.08 mm, pair-to-clock <= 2.5 mm, one layer per port.
6. Low-capacitance ESD/TVS at each coax node, pending abs-max check (section 3).

## 1. Stackup
See `stackup.md`. 8 layers, 2.4 mm, 370HR. 50 ohm: 349 um microstrip / 203 um stripline. 100 ohm: 226/200 um microstrip, 129/200 um stripline.

## 2. SI (`si/`)
Sources: DS90UB954-Q1 (SNLS570C) and DS90UB953A-Q1 (SNLS643C) from ti.com (`ds/`), Jetson AGX Orin design guide DG-10653 v1.7 (`ds/dg/`, third-party mirror).
**TI does not publish the total channel IL/RL mask ("contact TI").** The limit used is the 954 receiver test condition: coax attenuation 20 dB at 2.1 GHz (VIN min 40 mV), less 3 dB margin [assumed].

Forward channel (`budget.py`/`.out`), 3 m RG316 [length assumed; lane B gives none], +105 C:
coax 5.15 (1.50 dB/m room, x1.15 hot; catalogue-class value, not verified) + connectors 0.9 + CIB trace 0.73 + head trace 0.44 + PoC 0.2 + AC caps 0.2 + aging 0.5 = **8.1 dB, PASS**. Max length at 17 dB: 8.2 m. RX 204 mVpp vs 40 mV. Back channel 25 MHz: 1.1 dB, 167 mV from 190 mV minimum TX (953A back-channel sensitivity was not extracted; not judged).

PoC AC (`poc_gen.py`, `poc_post.py`, `poc.out`, first run `poc_iter1.out`). Limits: |Z| >= 1 k over 25 MHz-2.1 GHz (TI guidance); per board IL <= 1.5 dB, RL >= 20 dB at forward channel and >= 10 dB at back channel [assumed].

| Case (final network) | min abs(Z), ohm | board FC IL / RL, dB | board BC IL / RL, dB | two ends + lossless 3 m: FC RL |
|---|---|---|---|---|
| nominal | 1033 PASS | 0.05 / 28.2 | 0.06 / 21.6 | 22.4 |
| beads x0.5, inductors x0.7 | 995 marginal FAIL | 0.08 / 28.0 | 0.13 / 17.3 | 22.3 |
| pad C 0.3 pF | 235 FAIL | 0.10 / 18.4 (FAIL RL) | 0.06 / 21.6 | 12.6 |
| one bead only | 699 FAIL | 0.09 / 26.0 | 0.08 / 20.1 | 20.3 |
| no 4.7 uH, derated | 468 FAIL | 0.29 / 27.8 | 0.24 / 14.2 | 22.2 |

Debug loop: iteration 1 gave |Z| min 603 nominal / 468 derated. Causes: 0.1 pF pad capacitance is only 750 ohm at 2.1 GHz; and the 10 uH self-capacitance series-resonates with the bead inductance near 81 MHz. Fixes: anti-pad, and the damped 4.7 uH stage.

CSI-2 (800 Mbps/lane, 1.33 Gb/s needed per port, 3.2 Gb/s available). DG Table 10-6, 1 Gbps column: IL 3.1 dB, 435 mm, intra-pair 1 ps, clock-data 40 ps. Estimate 2.30 dB and 250 mm (carrier 150 mm assumed + CIB 100 mm): PASS. CIB takes half of each skew budget: 0.5 ps = 0.08 mm, 20 ps = 3 mm.

Not modelled: S-parameters of real beads, connectors and cable (bead/inductor models are RLC fits from headline values, not vendor SPICE; temperature and DC bias only as the derate corner), via transitions, crosstalk, jitter/eye, AEQ, coax ripple with loss, EMI.

## 3. Power (`power/`)
Tree and derating (`tree.py`, `tree.out`): 12 V -> LM74800 -> TPS25940 (trip 3.0 A) -> 2 x MAX20089 -> 6 coax; LM61460 1.8 V for 3 x UB954. Input 1.48 A nominal, 1.63 A peak; all derating lines PASS (tightest: ILIM max 432 mA vs 500 mA bead, 86 % against 90 %). One shorted channel: 1.84 A, others stay up; six shorted: 2.86 A. eFuse inrush 0.48 A with 5 ms ramp. Orin power is on its carrier, not included.

Transients (`gen.py`, `post.py`, `transient.out`, first run `transient_iter1.out`). Protector = 0.3 ohm with tanh current limit and 0.5 ms soft start; coax 0.92 ohm, 0.75 uH, 300 pF; "hot" = resistances x1.4; load 1.2 -> 2.2 W constant-power step [assumed]. The decks use a simplified filter (three beads lumped as 1.5 ohm, 3.6 uH, 5.4 k).

| Case | head V at 1.2 W / min on step | SerDes-pin transient, mVpp | time in current limit at start |
|---|---|---|---|
| 9 V, 10 uF, hot (first design) | 7.84 / 6.30 | 20.7 FAIL | 0.16 ms |
| 11.4 V, 10 uF, hot | 10.54 / 9.67 | 14.1 FAIL | 0.57 ms |
| **11.4 V, 22 uF, hot (chosen)** | 10.54 / 9.67 | **6.5 PASS** | 0.94 ms |
| 11.4 V, 47 uF, hot | 10.54 / 9.67 | 3.1 PASS | 1.64 ms |

Limits: head >= 6.0 V [assumed regulator], pin transient <= 10 mVpp. TI states 10 mVpp "VPOC noise" at the deserializer side; I applied it to the noise coupled through 33 nF/50 ohm to the pin. The DC shift at the protector output on the step is 42 mV; if TI means that node literally, this FAILS. Confirm with TI. Camera current 228 mA peak against a 368 mA minimum trip.
**Start-up risk:** MAX20089 fault blanking/retry timing was not obtained (only the datasheet front page text). Confirm that 0.94 ms in limit does not trip it.

Short circuit: protector holds 400 mA (about 5 W in the switch until it shuts down). But capacitance and inductance after the protector discharge freely: short at CIB connector gives **3.7 A peak** in the filter and **-9.8 V** at the coax node; at head end 2.6 A in the head filter. Bead rating 0.5 A, L1 0.45 A. Loop: VPoC cap 10 -> 1 uF still 2.1 A, so it cannot be removed this way. **OPEN:** needs bead pulse rating, RIN/DOUT abs-max check behind the AC cap, clamp at the node, and a repeated-short bench test.
Not modelled: inductor saturation (real peaks will differ, probably higher), protector turn-off kick, ESD diodes, buck loop dynamics, coax as a distributed line.

## 4. Thermal vacuum (`thermal/board_thermal.py`, `.out`)
CIB: 2-D conduction, 2.5 mm cells, k*t = 0.058 W/K, 12 mounts to chassis, 4.2 W total (max values). Chassis +70 C. Limits: Tj <= 110 C, board <= 105 C.

| Case | board max | worst Tj |
|---|---|---|
| nominal (2 K/W per mount, radiation) | 76.7 | 80.9 |
| 8 K/W, half copper, no radiation | 86.4 | 90.1 |
| same, 2 mounts lost | 92.3 | 98.3 |
| no mount conduction at all | 97.0 | 101.0 |

All PASS. Cold start at -35 C vs -40 C rating: PASS by 5 K; below that the CIB needs heat (lane R box heater).

Camera head (equilibrium node, lane R's MLI/aperture model; 2.2 W, Tj = housing + 22 K + 4.5 K). Baseline hot: polar, grazing sun on lens, structure 330 K.

| Design | hot Tj | -35 C hold power in indefinite shadow | verdict |
|---|---|---|---|
| lane R 0.05 W/K, no radiator | 116 | 4.7 W (452 mA) | FAIL both |
| 0.02 W/K, no radiator | 139 | 2.1 W | FAIL hot |
| 0.05 W/K + 50 cm2 | 79 | 5.5 W (525 mA) | FAIL power |
| 0.2 W/K | 94 | 18 W (1.7 A) | FAIL power |
| **0.02 W/K + 30 cm2** | **94** | **2.6 W (244 mA)** | **PASS** |

15 min descent over shadow from -20 C ends above -20 C without a heater: PASS. Unpowered indefinite shadow falls to about -59 C or lower: heater (or preheat) needed, and it must run over PoC. **Off-design equator noon: Tj 134 C, FAIL** with the chosen design; the polar site assumption is load-bearing. Night: unpowered head goes far below storage ratings (lane R: -153 C); not solved here.
Not modelled: view factors to the lander, dust on radiator, sun on radiator, gradients inside the head, interface conductance correlation, lens thermo-optics, image-sensor dark current. Every conductance is assumed; needs TVAC correlation.

## 5. Vibration and impact (`mech/vib.py`, `vib.out`)
Rayleigh-Ritz plate (lane R formulation; validated lambda 7.11 vs 7.12), 150 x 100 x 2.4 mm, Miles at GEVS qual, Steinberg with a 35 mm part at centre. Limit: margin >= 1.

| Case (12 mounts) | f1 Hz | margin |
|---|---|---|
| 0.25 / 0.40 kg | 901 / 712 | 2.53 / 1.67 PASS |
| 0.40 kg hot laminate (E 18 GPa) | 644 | 1.48 PASS |
| x2 chassis amplification | 712 | 0.84 **FAIL** |
| one corner screw lost | 301 | 0.57 **FAIL** |
| two lost | 173 | 0.29 **FAIL** |

Loop: 15, 16 and 12+4 layouts still fail; **20 mounts (5 x 4)** passes both (2.25 with x2; 1.26 with one lost) but is hard to fit around connectors. Kept 12, with conditions: chassis transmissibility at about 700 Hz <= 1.6 (verify on the chassis), thread locking and torque control; or go to 20 if that cannot be shown. Parts of 7 mm (the deserializers) have about 2.2x more margin than the 35 mm screen.
40 g quasi-static: board sag 0.02 mm, 13 N per mount: PASS. Head PCB (40 mm, 4 screws) margin 1.19 PASS (would fail at x2). Head assembly 0.15 kg [assumed]: about 2.9 kHz on standoffs, 59 N at 40 g vs 640 N friction: PASS.

**100 mph (44.7 m/s): no survival claim.** It needs 2.55 m of constant-deceleration stroke to stay at 40 g; with 100 mm it is about 1000 g (327 N per mount, 1.5 kN on a head). Static loads on screws alone could be carried, but that says nothing about solder joints, ceramic capacitors, crystals, connectors, lens or the Orin module (rated 50 g operating, 140 g non-operating), and none of it was analysed.
Not modelled: FEA of chassis/housing, separation shock (lane R: exceeds the screening limit at 1 kHz, test needed), real mass distribution and connector/cable loads, lens focus shift, fatigue beyond Steinberg.
