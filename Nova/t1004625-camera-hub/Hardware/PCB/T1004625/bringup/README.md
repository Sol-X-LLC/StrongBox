# T1004625 bring-up and test documents

Written against commit `5a7036b` of `Xmas-Token-Maxxing`. **Plans only: the board is preliminary and not fab-ready, and nothing has been built or measured.**

| File | Content |
|---|---|
| `01-bringup-plan.md` | Power sequencing, eFuse and port switches, VBUS droop, CC/mux, sync skew (BU-01..14) |
| `02-usb-camera-test-matrix.md` | Enumeration, orientation, boot, hot-plug, bandwidth, SI checks (USB-01..24) |
| `03-thermal-vacuum-test-plan.md` | TVAC tied to the thermal sims' sink assumptions (TV-01..17) |
| `04-acceptance-criteria.md` | Requirements against criteria and current status (AC-01..15) |
| `05-bench-equipment.md` | Bench equipment (EQ-01..20) |

## Read first: the captured design cannot be powered or tested yet

Found by reading `generate_kicad.py` and the committed PCB at `5a7036b`:

1. J9, eFuse and buck pins sit on isolated nets (`J9_*`, `U3_*`..`U6_*`), not on the board supply rails.
2. Camera VBUS nets have no source, and the 150 µF port capacitors are on `VBUS_5V`.
3. J1 and J2 VBUS share one net (`VBUS_US_SENSE`), shorting the two Orin port supplies together. Fix before both upstream cables are ever connected.
4. No downstream D+/D-, no CC network, no orientation mux, no test points, zero vias.

A replacement design (QFN88 CYUSB3314-88LTXI, 120×90 mm, routing in progress) is reported in the dispatch brief but is not on this commit. Re-check each item above and each document's re-check section against it.

## When sources disagree

The two thermal models (`power-thermal-environment.md` §5.3 and `sims/thermal/`) do not agree; see `03` section 2. Other conflicts (input voltage, J9 current limit, cable type, reference designators) are listed in `01` section 0 and `02` section 1.
