# 01 - Board map (red Proto HAT w/EEP)

**Estimated from the two seller photos in `example/`.** They are small and taken at an angle, so every count
and position here is an estimate. Beep your board before soldering and correct `tools/layout.py` (the
"Board map" block at the top) if it differs. Then run `make render`.

The layout matches the Adafruit Perma-Proto HAT (product 2314), which this board copies: retailer specs for
that board list "23 rows of 2 x 5 solder pads" and four power buses (5V, 3V, 2 x GND).

## Coordinates

Top view, J1 along the top edge, pin 1 at the left, origin at the top-left corner, mm (same convention as
[rb01hat docs/03-mechanical.md](../../rb01hat/docs/03-mechanical.md)). Strip **columns** follow J1: column 0
is under pins 1/2, column 19 under pins 39/40. The bank has one extra strip on the left (column -1) and two on
the right (columns 20, 21).

## What is on the board (top to bottom)

| y (mm, est.) | Feature | Model in layout.py |
|---|---|---|
| 2.2 / 4.8 | J1 2x20 pads (female header goes on the underside) | `J1.n` |
| 7.3 / 9.9 | Labelled GPIO breakout pads, two staggered rows, Adafruit order (SDA, SCL, TXD, RXD, #4, #17, ... #20, #21) | `BO:<label>` |
| 12.4 | +3V rail, full width | `R3V.<col>` |
| 14.9 | GND rail, full width | `RG.<col>` |
| 17.5-27.6 | **Bank A**: 23 vertical strips of 5 holes (rows A0-A4) | `A<col>.<row>` |
| ~30 | Centre channel with the "Pi A+ Proto HAT w/EEP" text, no holes | |
| 32.7-42.9 | **Bank B**: 15 strips (columns -1..13) plus an 8-strip block (14..21) next to the EEPROM | `B<col>.<row>` |
| 45.4 | +5V rail, under columns -1..13 only | `R5V.<col>` |
| 48.0 | GND rail, under columns -1..13 only | `RGB.<col>` |
| 46-54, right | HAT EEPROM footprint (SOIC-8) and its resistor pads | `EE5`, `EE6` |

Left edge, y 20-37: the notch for the Pi 5 PCIe FFC. Keep it clear.

## Things the photos can't show: check them

- [ ] **Strip length and count.** 5 holes per strip, 23 strips in bank A, 15 + 8 in bank B?
- [ ] **Double-sided?** The copper looks the same on both sides with plated holes. A strip cut must then be
  made on **both** sides (a 3.5 mm drill twisted by hand on each side, or a scalpel). Beep after every cut.
- [ ] **Breakout pads.** Which pad goes to which J1 pin. The model places the 26 labels in two staggered rows
  but the exact positions are guesses: always find a pad by its silkscreen label and beep it to J1.
  There is **no pad for GPIO0/GPIO1** (pins 27/28).
- [ ] **EEPROM footprint.** Pads 5 (SDA) and 6 (SCL) should beep to J1 pins 27 and 28. I2C0 is taken from
  there. If the footprint's resistor pads turn out to be the ID_SD/ID_SC pull-ups, 3.9 kOhm 0805 resistors
  there could replace R11/R12 (then remove R11/R12 from `COMP` in layout.py).
- [ ] **Rails.** Which J1 pins feed the +3V, +5V and the two GND rails. The bottom +5V rail is used **only** by
  U14 HV and U8 VDD. Nothing else may touch it.
- [ ] **Hole pitch alignment.** The model assumes the strip columns line up with the J1 columns. If they are
  offset, only the coordinates change, not the plan.

Record what you find here (photo of both sides, and the corrections), then fix `tools/layout.py`.
