# Port 6 conversion attempts (applied on top of the ports-3-to-5 board; KiCad 10.0.9 `stackup/checks/kicad_check.sh`; tool evidence only)
| Attempt | Input | Result | What stopped it |
|---|---|---|---|
| 0 | first step only (`--first-step`) | 49 items at this port: 10 shorts, 3 clearance, 8 mask bridges, 12 dangling, 16 open connections | the work list for the recipe |
| 1 | `recipe_6`: controller on the bottom side at local (-5.3, -1.55); select line on In2 under the bottom-layer USB2 pair; centre-land vias clear of that pair | 0 / 0 / 0 / 0 both ways; pre-pass PASS 178 / FAIL 108 / UNMEASURED 41 | nothing; applied to the tree |
