# Hub thermal cases with 36 holes under each hub (candidate board)

Simulation and calculation only. Nothing was built or measured; the design files are not fab-ready.
The cases were solved on board sha256 `f774f3e482f9cf7f0511f3682088530aa686b1744441310dc587e86e516c9383`. The package board
`49fd5eef1ddced6e050883526c8bb141023b36e6884852bee164ffb441f20cd8` differs from it in three USB 2.0 pair widths (same parts,
holes, vias and stack) and was not solved again. Rows `bf4580588b7c...`. Same case definitions and solver as
`../results-r4/`; 16-hole figures are the committed `../results-r4/runs/`. Hub values include the +2.08 K mesh correction.

| Quantity | 16 holes | 36 holes as laid out |
|---|---|---|
| Hub U1 / U2, design load, plate +70 C | 90.6 / 90.9 C | 88.3 / 89.6 C |
| Hub U1 / U2, bound load, plate +70 C | 101.5 / 101.9 C | 98.0 / 99.9 C |
| Warmest all-parts-in-rating plate, with whole-board mesh change | 73.1 C | 73.2 C |
| The same with 10 K part margin | 63.1 C | 63.2 C |
| Parts over rating at plate +85 C | 18 | 16 |

The multiplexers set the plate limit, so the hub holes do not move it. The holes are placed clear of existing copper, not
on a regular grid: the ideal 6 x 6 field solved on the same board (`runs/grid_design_70.json`, not a legal layout here)
would cool the hubs a further 2.4 K (U1) and 3.3 K (U2). `therm_sum.py` rebuilds `candidate-thermal.json`.
