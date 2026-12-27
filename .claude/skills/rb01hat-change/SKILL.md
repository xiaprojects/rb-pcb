---
name: rb01hat-change
description: Procedure for any change to the RB01HAT circuit (RB-01/rb01hat) - a pin, net, part, address, supply, module, BOM line, bring-up script or hand-written doc - from first edit to report, including the ripple into the protoboard layout and the KiCad concept board that consume its netlist. Use whenever the user asks to add, move, swap, fix or document anything about the RB01HAT sensors, GPIOs, buses or rb-ems-go alignment, even a one-line CSV tweak.
---

# Changing the RB01HAT

Rules: root `CLAUDE.md` and `RB-01/rb01hat/CLAUDE.md` (design invariants, conventions, don'ts). This is
the order to apply them in. Run everything from `RB-01/rb01hat/`.

## 0. Before editing

- Shared rules (root `CLAUDE.md`, "Shared rules"): an issue with testable criteria and impacts first. A change to a pin,
  supply, scaling, address, sensor or protection has a safety impact: the owner agrees before the work.
- Certification: if the change adds or removes a failure mode, update WP2 in `docs/certification/roadmap.md` (or
  `docs/09-failure-analysis.md` once it exists).
- `git status`, `git log -3`. The owner commits by hand. Don't fold their pending edits into yours.
- Is this a design decision the owner has to make? The invariants in the board CLAUDE.md (pins come from rb-ems-go,
  the 5 V ADS1115 island, I2C0 on GPIO0/1, no interrupt lines, priority order) change only on an explicit decision.
  Ask, offering the options and their cost in pins, parts and docs.
- Pin facts come from `../../../rb-ems-go` (JSON configs, plus the `RB-01-PIN.jpg` image where the JSON is
  silent). It is read-only and safety-critical. Write the changes it needs into `docs/07-rb-ems-alignment.md`.

## 1. Edit the source only

`hardware/*.csv`: `parts.csv`, `netlist.csv` (row order within a net = daisy-chain order), `bom-diy.csv`,
`gpio-reserved.csv`, `pi5-header.csv`. Never `docs/generated/`.

## 2. Gates (baselines from 2026-12-08, same on 2026-12-27)

```bash
make check                                 # 0 errors, 1 warning (EEPROM_WP, DNP) - expected
make rbems RB_EMS_GO=../../../rb-ems-go    # exits 1: only the known ems-adc.json oilpressure 0x49 error; 5 warnings
make docs                                  # regenerates gpio-map.md, wiring-list.md, rb01-system.svg
```

The Makefile's default `RB_EMS_GO` doesn't resolve from this folder, so always pass it. A new error in `rbems`
means the HAT and rb-ems-go disagree: stop and ask, don't "fix" rb-ems-go.

After touching `software/bringup/`: `python3 -m py_compile software/bringup/rb01hat_bringup.py && make pins`.
Both run without hardware. Nothing else in the bring-up can be tested here.

## 3. What moves together

| You change | Also update in the same change |
|---|---|
| A pin, address or CS | the priority table in `rb01hat/CLAUDE.md`, docs 02 and 07, then `make docs` |
| A part's position or zone | `docs/03-mechanical.md` |
| A module | the qualification checklist in docs/04 step 2, its I2C address and supply in `parts.csv`, a line in `bom-diy.csv` |
| A datasheet value stated as fact | the checked-facts table in `docs/references.md` (only once it really was checked) |
| `netlist.csv` at all | the protoboard (`protoboard-layout` skill: `make check`, then `make render`) and the concept board (`kicad-concept` skill), which both read it |
| Something a builder sees | `README.md`, keeping its status line and the builder's responsibility |

The protoboard's `nocut2`/`nocut3` variants patch this netlist in memory (`NETLIST_PATCH`). If the owner accepts
one, make the change here and remove the patch there.

## 4. Report

What changed, which gates ran and their output counts, what wasn't run (hardware bring-up, concept regeneration,
renders), and what stays open. Never call the board verified or ready. A clean `make check` shows the data is
consistent, not that the circuit works. Leave changes uncommitted. For a commit, use the `rb-pcb-commit` skill.
