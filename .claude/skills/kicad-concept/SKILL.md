---
name: kicad-concept
description: Procedure for the generated RB01HAT Rev A concept board (RB-01/rb01hat/hardware/kicad/rb01hat-concept) and for KiCad work in this repo - generate.py, its maze router (astar.c), DRC via kicad-cli, 3D renders, footprints and placeholder RA-x defaults. Use when the user asks to regenerate, re-route, re-render or change the concept PCB, add a part or footprint to it, or starts real Rev A KiCad work.
---

# The KiCad concept board

**It is a visualisation, not the Rev A design, and must never be fabricated.** Its README says so. Keep it that way.

## Sources and outputs

- Hand-edited: `generate.py` (placement, `PIN_MAP` from vendor datasheets, added parts, routing, render setup),
  `astar.c`, `lib/RB01HAT.pretty/`, `fp-lib-table`.
- Generated: `rb01hat-concept.kicad_pcb` / `.kicad_pro`, `renders/`, `3dmodels/` (downloaded on first run,
  because `kicad-packages3d` isn't installed). Never edit the KiCad files by hand: change `generate.py`.
- Input: `../../netlist.csv`. The script stops if an on-board netlist row doesn't land on a pad of that net.

## Run (from the concept folder)

```bash
python3 generate.py            # board + routing + DRC
python3 generate.py --preview  # + 1600x900 renders
python3 generate.py --render   # + 4K renders, several minutes
```

It needs KiCad 9's `pcbnew` on the system Python (9.0.8 on 2026-12-08), numpy, Pillow, a C compiler and
`kicad-cli`. Last recorded result (README): DRC 0 errors, 0 warnings, 0 unconnected. It wasn't re-run on 2026-12-08.

- The script rewrites the board in place, so a check run during the rewrite fails falsely. Re-run it once the
  generator has finished.
- Renders use a throwaway `KICAD_CONFIG_HOME`. Never touch the user's KiCad settings.

## What moves together

- A new part: refdes in the README's "Added parts" table, or in `netlist.csv` if it belongs to the circuit
  (`rb01hat-change` skill).
- A placeholder decision (RA-1 to RA-7): the defaults table in the README. These are placeholders, not decisions.
  Real decisions go in `docs/06-custom-pcb.md`.
- Anything still missing for a real board goes in the README's "Not done" list. Never shorten that list without
  doing the work.

## Real Rev A

It doesn't exist yet and starts only after Rev 0 passes bring-up (`hardware/kicad/README.md`). When it starts:
schematic first, refdes and nets kept in step with the CSVs, ERC and DRC clean before any fab order, and the fab
outputs in `production/` git-ignored. A clean DRC proves the copper follows the rules. It doesn't prove the circuit works.
