# 2D cascade of the composed board on construction R4B

Simulation and calculation only. Nothing was built or measured. Not ready for fabrication. Working construction, not
confirmed by any board maker; the second press cycle of R4B is ASSUMED.

Board sha256 `e64ade02d51bd133e25f00ca29557363cdd5b5fa125a0bbcef060d36acae33ec`, stackup rows sha256
`22b3a37849be0a51f4186c0dd65acafa94619f5752eae43e2aec33abf3ea6e9d` (R4B). The board carries: six downstream ports
J3 to J8 on HD3SS3212 + TUSB321AI, the stub transform (two pairs on the bottom layer, 16 blind vias from the top layer
to In2), the impedance centring and the R4B widths. The upstream ports J1 / J2 are as built (USB-C receptacle and
HD3SS3220) and are **pending a change to a USB 3 Standard-B receptacle without a multiplexer** on another branch.

`run_r4b.sh <design dir> <out dir> <HD3SS3212 S4P file>` runs both topologies; `si_sum.py <out dir> summary.json` counts.
The TI S-parameter file (SLAR119) is not stored here.

| Folder | Upstream ports in the cascade |
|---|---|
| `as-built/` | USB-C receptacle model and the HD3SS3220 behavioural model: what the board file carries |
| `customer/` | no multiplexer (identity), present connector model as a stand-in: the ruled topology, simulation only |

## Return loss, channels worse than -10 dB to 2.5 GHz (near side / far side)

| Set | Old default board 49fd5eef (R4) | This board, nominal | This board, worst of ply and via-impedance sweeps |
|---|---|---|---|
| all 32 channels as built | 11 / 13, worst -7.31 dB | 0 / 0, worst -10.31 dB | 1 / 0, worst -9.81 dB (upstream lane 2, via impedance 30 ohm) |
| 28 channels, no upstream multiplexer | not run | 0 / 0, worst -11.41 dB | 0 / 0, worst -10.42 dB |
| 24 downstream channels | not counted separately | 0 / 0, worst -11.87 dB | 0 / 0, worst -10.53 dB |

Margins of a few tenths of a dB in a 2D model are not a pass on hardware: connector breakouts and capacitor lands are
not solved in 3D on this board. The upstream rows are UNMEASURED for the customer topology until the new connector is
placed and routed.

## Other rows (file `as-built/REQUIREMENTS-R4B.md`)

- Insertion loss at 2.5 GHz: 1.12 to 1.61 dB, worst with sweeps 1.68 dB (limit 2.5 dB).
- Via stubs: SuperSpeed 0 of 24 over 0.38 mm. The cascade now reads each via's own span, so a blind via has no stub
  below its last layer. USB 2.0 pair vias: 36 of 72 over 0.38 mm, not re-planned.
- Crosstalk, working limit -37 dB (borrowed from the mated-connector mask, informative): worst couple -37.0 dB
  (DS8 receive beside DS8 transmit, top layer), no margin. Against the earlier -34 dB limit: 3.0 dB margin.
- Tolerance corners of the target geometry (F.Cu 0.28 / 0.19 mm, In2 0.135 / 0.15 mm): root-sum-square 84.4 to 97.7 and
  83.5 to 96.3 ohm (inside 81 to 99), all tolerances at worst 77.4 to 109.4 and 76.9 to 106.3 ohm (FAIL).
- 3D: no window was solved on this board. `../3d/xt-fine/scripts/recheck.sh` reports the crosstalk window inputs
  DIFFERENT from the solved ones, so every 3D figure is UNMEASURED ON THIS BOARD.
