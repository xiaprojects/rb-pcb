# RB01HAT protoboard build (Rev 0 concept)

A layout for building the [RB01HAT](../rb01hat/README.md) sensors on the red 65 x 56 mm "Proto HAT w/EEP"
(AliExpress 1005010001574209), using ready-made breakout modules. The netlist is the same as the RB01HAT:
this folder only decides where the modules sit on the proto board and how the wires run.

![3D view of the concept](renders/hero.jpg)

**Status: concept.** Nothing here has been built or tested. The board map was estimated from the seller's
photos, and the module pin orders are assumptions. This is a reference design: **the builder takes full
responsibility for implementation and for review.** A clean `make check` proves the layout data matches the
RB01HAT netlist and that the modelled bodies don't collide. It does not prove the circuit works.

## What goes where

| Where | What |
|---|---|
| Flat, in sockets, bodies over the J1/rail band | U1 ICM-20948 (left), U8 ADS1115 (right) |
| Vertical wall 1 (row A4, cards face J1) | U4 CHT2, U3 CHT1 (MAX31856 on 7-pin right-angle headers) |
| Between the walls | U14 translator (across both banks), J11 EGT harness header (1x9), J2 ADC inputs (1x5) |
| Vertical wall 2 (row B4, cards face the bottom edge) | U6 CHT4, U5 CHT3 |
| Pigtails out of the left edge, below the PCIe notch | U2 BME680 (cabin air), U7 MS4525DO (pitot/static), C3 at the sensor |
| Extension plate over USB/Ethernet | U9-U12 EGT1-EGT4, J12, EGT CS pull-ups R5-R8 |

The four MAX31856 cards (25 x 22 mm each) don't fit flat on the board, so they stand up on right-angle
headers, as you suggested. Reasons, and the alternatives that were rejected: [docs/02-layout.md](docs/02-layout.md).

## Files

| File | Content |
|---|---|
| [tools/layout.py](tools/layout.py) | **Source of truth**: board map, placement, strip cuts. Picks holes, routes wires, checks against `../rb01hat/hardware/netlist.csv` |
| [tools/build3d.py](tools/build3d.py) | Blender script: builds the 3D model from `docs/generated/layout.json` |
| [docs/01-board-map.md](docs/01-board-map.md) | The proto board as read from the photos, and how to check yours |
| [docs/02-layout.md](docs/02-layout.md) | Layout decisions, deviations from the RB01HAT docs, assumptions to check |
| [docs/03-no-cut-evaluation.md](docs/03-no-cut-evaluation.md) | Variant with no strip cuts (ADC pod off-board), compared with the main layout |
| [docs/04-no-cut-v2.md](docs/04-no-cut-v2.md) | No cuts v2: no U14 (U8 on 3V3), U1/U2/U7 on pigtails, flying chip selects. Changes the circuit |
| [docs/05-no-cut-v3-mixed-supply.md](docs/05-no-cut-v3-mixed-supply.md) | No cuts v3: sensors and cards on 3V3, ADS1115 on 5 V behind U14 (both on the HAT), Pixhawk-style MS4525DO on 5 V. Why not everything on 5 V |
| [docs/generated/soldering-map.svg](docs/generated/soldering-map.svg) | Top view: strips, cuts, pins, every wire numbered (generated) |
| [docs/generated/wiring-list.md](docs/generated/wiring-list.md) | Cut list, part placement, wire-by-wire list (generated) |
| `model/rb01emshat_protoboard.glb` | 3D model (generated). Opens in any glTF viewer or Blender |
| `docs/generated/nocut*/`, `model/*_nocut*.glb`, `renders/*_nocut*.jpg` | The same outputs for the no-cut variants |
| `renders/` | Hero, right, top and front renders (generated) |

## Use

```bash
make check     # verify the layout against the RB01HAT netlist
make gen       # verify, then regenerate docs/generated/
make render    # regenerate, rebuild the 3D model and the renders (needs Blender 4.2+)
```

Change the layout only in `tools/layout.py`, then run `make render`. Never hand-edit `docs/generated/`,
`model/` or `renders/`.

## Before you solder

1. Beep the bare board and compare it with [docs/01-board-map.md](docs/01-board-map.md). Fix the map in
   `tools/layout.py` if your board differs, and regenerate.
2. Check every module's pin order against the tables at the top of `tools/layout.py` (they are marked
   ASSUMED). Fix them and regenerate.
3. Dry-fit the walls with the real cards and terminal blocks: the spacing has ~1 mm of margin in places.
4. Then follow the build stages in [rb01hat docs/04-diy-build.md](../rb01hat/docs/04-diy-build.md) and the
   generated wiring list, and the bring-up in [rb01hat docs/05-bringup.md](../rb01hat/docs/05-bringup.md).
