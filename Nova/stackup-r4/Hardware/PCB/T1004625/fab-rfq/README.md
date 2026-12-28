# T1004625 fab / RFQ pack (DRAFT, preliminary, NOT SENT)

The board is **not fab-ready**. No vendor has been contacted, nothing has been bought, and no RFQ has been sent. Sending needs Barklee's approval.

| File | Contents |
|---|---|
| [bom-sourcing.md](bom-sourcing.md) | Stock, lifecycle, lead time, temperature, second source per BOM line; STALE-BOM flags |
| [rfq-pack.md](rfq-pack.md) | Budgetary/DFM request for fab and assembly, qty 5/10/25 |
| [assembly-outgassing-checklist.md](assembly-outgassing-checklist.md) | Assembly, cleaning, coating, E595 and close-out items (all open) |
| [cost-leadtime.md](cost-leadtime.md) | ESTIMATE table, RFQ required |

## Before sending
1. Classify under EAR/ITAR (undetermined). This repository is public.
2. Freeze the design and regenerate `bom.csv`; produce fab files (none exist in releasable form).
3. Settle impedance tolerance (+-5 % here, +-10 % in branch notes), stackup and outline.
4. Choose base IPC-6012 Class 3 or the space addendum.

## Top risks
- Temperature: the camera (0 to +50 C), hub (-40 to +105 C, CYUSB3314-88LTXS) and mux (-40 to +85 C) do not meet -40/+125 C.
- Supply: 88-QFN hub, several TI automotive parts and J10 showed zero DigiKey stock.
- No verified drop-in second source for the hub or camera.
