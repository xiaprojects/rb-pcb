---
name: protoboard-layout
description: Procedure for changing the RB01HAT Rev 0 protoboard build (RB-01/rb01emshat_protoboard) - placement, strip cuts, wires, pigtails, board map, module pin orders, the cuts/nocut/nocut2/nocut3 variants, the 3D model and renders. Use whenever the user asks to move a module, re-route or shorten wires, add or evaluate a layout variant, correct the board map from measurements, or regenerate the soldering map, wiring list, GLB or renders.
---

# Changing the protoboard layout

Rules: `RB-01/rb01emshat_protoboard/CLAUDE.md`. The circuit belongs to `../rb01hat`. Run everything from
`RB-01/rb01emshat_protoboard/`.

## Sources and outputs

- Hand-edited: `tools/layout.py` only. It holds the board map, the module tables (pin orders marked ASSUMED),
  placement, cuts and routing, plus the variant blocks selected by `--variant` (`cuts` is the default).
  Variant knobs: `NETLIST_PATCH` (in-memory what-if on the rb01hat netlist: nocut2, nocut3), `ROUTED_PRIM`
  (nocut3 only, so the published wire lists of the other variants stay as they are) and `DROPPED` (J11 pin 6).
- Generated: `docs/generated/` (+ `nocut*/`), `model/*.glb`, `renders/*.jpg`. Never hand-edit them.
- A net change goes in `../rb01hat/hardware/netlist.csv` (`rb01hat-change` skill), never here.
- `example/` holds the seller's photos: git-ignored, never commit them.

## Gates (baselines from 2026-12-08)

```bash
make check    # all four variants: 0 errors, 1 warning each (wires > 45 mm)
make gen      # check + rewrite docs/generated/
make render   # gen + Blender GLB + renders, PNG converted to JPG (several minutes; Blender 4.2+)
```

| Variant | Wires | Length | Pigtails | Cuts | Long-wire warning |
|---|---|---|---|---|---|
| cuts | 58 | 2.05 m | 8 | 29 | 8 |
| nocut | 41 | 1.19 m | 13 | 0 | 7 |
| nocut2 | 41 | 1.22 m | 12 | 0 | 13 |
| nocut3 | 35 | 0.61 m | 12 | 0 | 3 |

Quote the new numbers whenever a change moves them. Those figures are how the owner compares variants.
`make model` rebuilds the GLBs without renders. Run `make render` only when the geometry changed or the owner asks.

## Working rules

- A new variant gets: a block in `layout.py`, a line in each Makefile target, a `docs/0N-*.md` that compares it
  with the main layout, a row in the README file table, and an entry in the board CLAUDE.md variant list.
- Never put a breakout's VIN on 5 V while its I2C/SPI reaches a Pi GPIO, unless a translator sits between them or
  the module's logic is confirmed to stay at 3.3 V (findings per board are in docs/05).
- The board map and pin orders are estimates from photos until someone measures the real parts. Record measured
  facts in `docs/01-board-map.md` / `docs/02-layout.md` and label which is which. Keep deviations from the
  RB01HAT docs listed in docs/02.
- Several sessions may share this checkout. If `make check` fails right after someone else regenerated, run it again.

## Report

Variant figures before and after, the gates you ran, whether renders were regenerated, and the assumptions still
unmeasured. Status stays "concept, not built, not tested".
