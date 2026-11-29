# CLAUDE.md - RB01HAT protoboard build

Repo-wide rules (reference design, commercial boundary, git) are in the root [CLAUDE.md](../../CLAUDE.md).
The circuit, pins and design invariants are the RB01HAT's: read [../rb01hat/CLAUDE.md](../rb01hat/CLAUDE.md).

## What this folder is

The Rev 0 physical layout of the RB01HAT on the red Proto HAT (AliExpress 1005010001574209) with breakout
modules: placement, strip cuts, wires, and a 3D model. Status: concept, not built, not tested.

## Rules

- The netlist lives in `../rb01hat/hardware/netlist.csv`. Never copy or change nets here. If the layout
  needs a netlist change, change it there (following that project's workflow) and regenerate here.
- `tools/layout.py` is the only hand-edited design data. `docs/generated/`, `model/` and `renders/` are
  generated: run `make check`, then `make render`.
- Four layouts live in `tools/layout.py`: the main one (29 strip cuts), `--variant nocut` (no cuts, ADC pod
  off-board, docs/03), `--variant nocut2` (no cuts, no U14, flying chip selects, docs/04) and `--variant nocut3`
  (no cuts, mixed 3V3/5V, U8 and U14 on the HAT, J11 replaced by a soldered harness, docs/05). `make check`
  verifies all four.
- `nocut2` and `nocut3` patch the rb01hat netlist in memory (`NETLIST_PATCH`). nocut2: U14 removed, U8 on 3V3.
  nocut3: U7 (Pixhawk-style module) and C3 on 5V. Both are what-ifs awaiting the user's decision; if one is
  accepted, change rb01hat itself and drop the patch.
- Never put a breakout's VIN on 5 V where its I2C/SPI pins reach a Pi GPIO, unless a translator sits between
  them or the module's logic is confirmed to stay at 3.3 V (docs/05 has the per-board findings).
- nocut3 sets `ROUTED_PRIM` (power wires chosen by routed length). The other variants keep the old selection,
  so their published wire lists don't change.
- `make check` must report 0 errors before anything is regenerated. The warning about long wires is expected.
- Board map and module pin orders are estimates/assumptions until someone measures the real parts. Say so
  in any doc you touch, and record measured facts in `docs/01-board-map.md` / `docs/02-layout.md`.
- `example/` holds the seller's product photos. Don't commit them (they are the seller's images).

## Known deviations from the RB01HAT docs (keep them listed in docs/02-layout.md)

- J11/J12 are 1x9 pin headers, not 2x5 IDC: netlist pin 6 (second GND) is dropped (`DROPPED` in layout.py).
- EGT CS pull-ups R5-R8 sit on the extension carrier, not on the HAT.
- U2 BME680 and U7 MS4525DO are on pigtails; C3 is at the MS4525DO pins.
- I2C0 (GPIO0/1) is taken from the EEPROM footprint pads 5/6: the board has no breakout pad for them.
