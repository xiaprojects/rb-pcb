# 03 - Evaluation: the build without strip cuts

Question: can the RB01HAT be built on the red Proto HAT without cutting any strip? Both layouts are in
`tools/layout.py` and both pass `make check` (0 errors against `../rb01hat/hardware/netlist.csv`). Neither has
been built or tested. A clean check proves the layout data is consistent, not that the circuit works.

![No-cut variant](../renders/hero_nocut.jpg)

## Removing the cuts from the current layout

Deleting the 29 cuts from the main layout (and changing nothing else) gives about 20 shorts. They are not
small ones:

- **5V to 3V3** at U14 (its LV and HV pins share strips): this would put 5 V on every 3.3 V sensor and on the
  Pi's 3V3 rail.
- **SPI0 onto SPI1** (J11 and the CHT4 card share strips): MOSI, MISO and SCLK of both buses joined.
- I2C1 SDA onto SPI1 SCLK, ADC inputs onto SPI1 MOSI/MISO, EGT chip-selects onto GND and 3V3.

So the current floor plan needs its cuts. A build without cuts needs a different floor plan.

## Why a different floor plan is needed

Without cuts each 5-hole strip carries exactly one net. Two parts can then share a column only where their
nets line up (ADS1115 A0-A3 and J2 do; two MAX31856 cards would, except for CS).

| | Strip columns needed |
|---|---|
| U1 IMU | 5 |
| U8 ADS1115 (+ J2 on the same strips, + 1 GND) | 11 |
| U14 translator (LV and HV rows on separate strips, GND shared) | 11 |
| 4 x MAX31856 | 28 |
| J11 harness | 9 |
| **Total** | **64** |
| Available (bank A 23 + bank B 23) | **46** |

18 columns too many, so something has to leave the board. Following the rb01hat rule (cut from the bottom of
the priority list), the 5 V island goes: **U8 ADS1115, U14 translator and J2 move to a small "ADC pod"
perfboard**, joined to the HAT by a 5-wire pigtail (3V3, 5V, GND, I2C0 SDA, I2C0 SCL). That leaves
5 + 28 + 9 = 42 columns, plus 4 junction strips for pull-ups, which is exactly 46.

## The no-cut variant (`--variant nocut`)

| Zone | Change from the main layout |
|---|---|
| Row A0 | U1 only. The ADS1115 is gone. |
| Wall 1 (row A4) | CHT2 now faces the window (CS col 4 .. Vin col 10), so its unused FLT/DRDY end sits over the IMU columns instead of on them. CHT1 unchanged. |
| Pull-ups | R1 and R2 lie from the +3V rail straight onto the CHT1/CHT2 CS strips. R3, R4 (CHT3/CHT4 CS) and R11, R12 (I2C0) use the four spare columns 11, 12, 20, 21 as junction strips. |
| Between the walls | Only J11, split into a 1x2 power header (cols -1, 0) and a 1x7 SPI0/CS header (cols 8..14). Netlist pin 6 stays dropped. |
| Wall 2 (row B4) | Unchanged. |
| C2 | Moved to rail column -1 (R2 now sits at column 4). |
| Pigtails | BME680, MS4525DO and the ADC pod, all out of the left edge below the PCIe notch. |

Generated: [generated/nocut/wiring-list.md](generated/nocut/wiring-list.md),
[generated/nocut/soldering-map.svg](generated/nocut/soldering-map.svg),
`model/rb01emshat_protoboard_nocut.glb`, `renders/*_nocut.jpg`.

## Comparison

| | With cuts (main) | Without cuts |
|---|---|---|
| Strip cuts | 29 (both copper sides each) | **0** |
| Wires on the HAT | 58 | **41** |
| Wire length on the HAT | 2.05 m | **1.19 m** |
| Longest wire | 86 mm | **61 mm** |
| Straight runs a kit jumper fits | 4 | 7 |
| Free strip holes left for rework | 54 | **111** |
| Pigtail leads soldered to the HAT | 8 | 13 |
| Pigtail lead length on the board | ~0.30 m | ~0.41 m |
| Parts off the HAT | BME680, MS4525DO | BME680, MS4525DO, **ADS1115, U14, J2** |
| Extra boards | none | ADC pod (~32 x 28 mm perfboard) |
| Spare strip columns | ~1 | 0 |
| Netlist deviations | J11 1x9, R5-R8 off-HAT, pigtails | same, plus the ADC pod |

## Assessment

For a double-sided plated board, **no cuts is the safer build.** Each cut has to be made twice, once on
each copper side, between the same pair of holes. A missed or partial cut is a short you can't see. With 29
cuts (58 scores) on one board the chance of a bad one is real, and in this layout a bad cut on the U14 columns puts 5 V
on the 3.3 V rail. The no-cut variant also has 30 % fewer wires, 40 % less wire length, and twice the free
holes for fixes.

What it costs:

- **The ADC pod.** It is a second small board and a 5-wire cable carrying 5 V and I2C0. Keep the cable short
  (under ~20 cm) because it extends the I2C0 bus, and use stranded wire with strain relief at both ends. In
  an EMS the pod can sit near the analog sensor connectors, which suits it.
- **Crowded pigtail exit.** 13 leads leave at the lower-left corner, and four I2C0 leads cross the board from
  the right-hand junction strips. A second exit on the right edge, or moving the I2C0 junctions to columns
  11/12, would shorten them. That is a refinement for the next iteration.
- **No room left.** All 46 columns are used, so adding anything later means a cut or another pod.
- **Wiring is still mostly bent, cut-to-length wire.** That was already true with cuts.

**Recommendation:** use the no-cut variant for the first prototype, if a separate ADC pod is acceptable.
Keep the main layout if the ADS1115 must be on the HAT. In that case make the cuts with a drill on both
sides and beep every cut strip before fitting anything, U14 columns first.

Decision for the user: ADC pod (no cuts) or ADS1115 on the HAT (29 cuts).
