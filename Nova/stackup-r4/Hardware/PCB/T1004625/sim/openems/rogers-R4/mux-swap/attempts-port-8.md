# Port 8 conversion attempts (applied on top of the ports-3-to-7 board; KiCad 10.0.9 `stackup/checks/kicad_check.sh`; tool evidence only)
| Attempt | Input | Result | What stopped it |
|---|---|---|---|
| 0 | first step only (`--first-step`) | 41 items at this port: 6 shorts, 4 clearance, 3 mask bridges, 13 dangling, 15 open connections | the work list for the recipe |
| 1 | `recipe_8` (hub side of `recipe_5`, connector side of ports 3 and 4; controller on the bottom side at local (-5.3, -2.5); VBUS-detect In2 run removed) | 0 / 0 / 0 / 0 both ways; pre-pass PASS 190 / FAIL 108 / UNMEASURED 29 | nothing; applied to the tree |
