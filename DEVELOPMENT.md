# rb-pcb: board reference designs

KiCad and CSV designs, with Python tools that check them. A reference, not a product: the builder is responsible for the review and for
what is built. Guides: `CLAUDE.md` in the root and in each board's folder.

This repository owns this page: update it in the same pull request as the change that makes it wrong. The steps and rules
common to all projects are in the [RB-Avionics tutorial](https://github.com/xiaprojects/rb-platform/blob/main/docs/tutorial/README.md).

## Development box

**Needs:** Python 3, KiCad 9, numpy, Pillow; Blender only for the 3D pictures.

```bash
cd RB-01/rb01hat
make check                              # pins, addresses, supplies, parts list
make docs                               # writes docs/generated/ again
make rbems RB_EMS_GO=../../../rb-ems-go # pins against rb-ems-go: 0 errors. A DIY build: make rbems-rev0 ADC=<file>
cd ../rb01emshat_protoboard && make check
```

Change the CSV files or the scripts, never the generated files. Run the electrical and design rule checks of KiCad on a board you
changed, and give the number of errors and warnings. A clean check says that the data is consistent, not that the circuit works.

There are no GitHub Actions here: put the output of the checks in the pull request.

## Bench

`RB-01/rb01hat/docs/05-bringup.md` is the procedure. In short:

1. Before power: look for solder bridges; measure 3.3 V and 5 V to ground; no path from 5 V to a GPIO.
2. A supply with a current limit, and no Raspberry Pi. Then the Pi, with one module after the other.
3. `python3 software/bringup/rb01hat_bringup.py all --fitted <parts>`: ends with an error if a check fails.
4. Warm one thermocouple at a time: swapped channels are invisible to the script.
5. An hour under load: temperature of each regulator, and voltage at the far end.
6. Look for interference with [rb-emc-scanner](https://github.com/xiaprojects/rb-emc-scanner/blob/HEAD/DEVELOPMENT.md).

Write in the report what you changed on the board by hand.

## Flight

Only after the bench, an engine run on the ground, and a check of the fixing, the fuse and the wire sizes by somebody who did not build
it. The board does not feed the only source of anything the flight needs. Report temperature, restarts, and what the
engine did to the readings. Look at the solder joints again after five hours.

## Certification

No board here is certified. The plan, the first work packages and the open decisions are in
[docs/certification/roadmap.md](docs/certification/roadmap.md).

## Watch out

- Never write that a board is verified, approved or ready to make.
- Gerber and drill files stay out of git.
- Do not use `git add -f`, `git clean -x` or `git stash -a` here: the root `CLAUDE.md` says why.
- The pins belong to `rb-ems-go`. A pin that must change starts there.
