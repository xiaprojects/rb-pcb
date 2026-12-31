# 04 - No-cut design, version 2 (`--variant nocut2`)

The user's priorities for this iteration:

1. No U14 translator.
2. U1 ICM-20948, U2 BME680 and U7 MS4525DO on pigtails.
3. U8 ADS1115 on the HAT.
4. Every SPI chip select on its own flying wire, soldered straight to the chip's pad.

Status: concept, passes `make check` (0 errors). Not built, not tested. The builder is responsible for
checking and building it.

![No-cut v2](../renders/hero_nocut2.jpg)

## Circuit change: U8 on 3V3 without U14

This is the one priority that changes the circuit, not just the layout. It is the open decision in rb01hat
("ADS1115 at 5 V plus translator vs 3.3 V plus dividers"). The variant applies it as a patch on the rb01hat
netlist (`NETLIST_PATCH` in `tools/layout.py`). **`../rb01hat/hardware/netlist.csv` is not changed.**

| | rb01hat today | v2 |
|---|---|---|
| U8 VDD | 5V (pin 4) | 3V3 |
| U8 SDA/SCL | I2C0 through U14 | I2C0 directly |
| U14 | fitted | removed |
| 5 V on the HAT | U14 HV + U8 only | **none**: the bottom +5V rail is unused |
| ADC input range | 0-5 V | **0-3.3 V absolute** (VDD + 0.3 V max) |

Consequences, to agree before building:

- **Every 0-5 V sender needs a divider** before J2: oil temperature (A0) and rail50 / fuel pressure (A1).
  The battery pair A2/A3 already has an external divider, but it must be re-scaled for 3.3 V. This build has no oil
  pressure input: that is the second ADC of Rev A. There is
  no room for dividers on this board, so they go in the field harness or at the sensor connector. A sender
  wired straight to J2 at 5 V drives current into U8's input clamps and the 3V3 rail.
- **rb-ems-go scaling changes**: the ±6.144 V range still works, but each channel needs its divider ratio.
  That is a change in rb-ems-go `ems-adc.json`, to list in rb01hat doc 07 (rb-ems-go is not edited from here).
- **I2C0 pull-ups**: R11/R12 3.9 kOhm plus the U8 and BME680 module pull-ups (now all to 3V3) come to about
  2 kOhm per line. That is within the rb01hat budget (combined value at or above ~1.1 kOhm).
- Gain: no 5 V anywhere near a GPIO. The rb01hat open item "5 V ADS1115 wired straight to GPIO0/1" can't
  happen on this board.

If accepted, the change belongs in rb01hat (netlist, parts, BOM, docs 02/06/07, `make rbems`), and this
variant then needs no patch.

## Layout

| Zone | Parts |
|---|---|
| Row A0, flat, body over the J1 band | U8 ADS1115 (cols 6..15). Clip its ALRT header pin (NC). |
| Row A1, on the U8 strips | J2 1x5 (GND col 11, A0-A3 cols 12..15). No wires: J2 sits on the same strips as U8 A0-A3. |
| Wall 1 (row A4) | CHT4 left (faces J1), CHT1 right (faces the window) |
| Between the walls | J11 1x5 (3V3, GND, SCLK, MOSI, MISO), four standing CS pull-ups R1-R4 |
| Wall 2 (row B4) | CHT3 left, CHT2 right (both face the bottom edge) |
| +3V rail | R11, R12 (I2C0 pull-ups, lying), C1, C2 |
| Left edge below the notch | Pigtails: U1 IMU, U7 MS4525DO, U2 BME680 (12 leads) |

The card slots follow the SPI1 bus round the board: J1 → CHT1 (top right) → CHT2 (bottom right) →
CHT3 (bottom left) → CHT4 (top left). This cut wire length from 1.37 m to 1.22 m compared with the first
slot order.

**MAX31856 cards on 6-pin headers.** The right-angle header carries Vin, 3Vo, GND, SCK, SDO and SDI. Pull
the 3Vo pin out of the header plastic before soldering, so the card's regulator output touches no strip. CS,
FLT and DRDY have no header pin. A flying wire goes from the CS pad to a junction strip that holds the pull-up.

**Flying wires (8).**

| Net | From | To |
|---|---|---|
| CHT1_CS_N .. CHT4_CS_N | junction strip in bank B (with its standing 10k pull-up) | card CS pad |
| EGT1_CS_N .. EGT4_CS_N | breakout pads #23, CE0, #24, CE1 | straight into the EGT harness to J12 (R5-R8 at J12) |

Use stranded 26-28 AWG, keep the wires off the card terminals, and tie them down; vibration breaks unsupported
wires. A 1-pin Dupont at the card end makes a card replaceable without desoldering.

## Comparison

| | With cuts (main) | No cuts v1 (ADC pod) | **No cuts v2** |
|---|---|---|---|
| Strip cuts | 29 | 0 | **0** |
| U14 translator | on HAT | on pod | **none** |
| U8 ADS1115 | on HAT (5 V) | on pod (5 V) | **on HAT (3V3)** |
| Extra boards | none | ADC pod | **none** |
| 5 V on the HAT | yes | yes (pigtail) | **no** |
| Wires on the HAT | 58 | 41 | 41 |
| Wire length | 2.05 m | 1.19 m | 1.22 m |
| Longest wire | 86 mm | 61 mm | 76 mm |
| Flying wires | 0 | 0 | 8 |
| Pigtail leads on the HAT | 8 | 13 | 12 |
| Pigtail lead length on the board | 0.30 m | 0.41 m | 0.27 m |
| Free strip holes | 54 | 111 | 102 |
| ADC inputs | 0-5 V | 0-5 V | **0-3.3 V (dividers needed)** |
| Netlist change | none (J11 1x9) | none (J11 split) | **U14 removed, U8 on 3V3** |

## Assessment

v2 is the simplest build of the three: one board, no cuts, no translator, no 5 V on the HAT, and the
ADS1115 stays on the board. Its costs are elsewhere:

- **The ADC input change** is the real cost. It moves complexity into the harness (dividers) and into
  rb-ems-go (scaling). Decide it in rb01hat first.
- **IMU on a pigtail.** It can now sit on the airframe, aligned with the aircraft axes and away from the Pi's
  fan motor and heat, which can be better than the HAT. It also departs from rb01hat ("IMU flat and rigid next
  to H1"). Mount the sensor rigidly. Keep the I2C1 cable short (shared with the MS4525DO, the Pi's on-board
  1.8 kOhm pull-ups) and pair SDA and SCL each with a ground.
- **Flying wires are the weak point mechanically.** Eight free wires on a vibrating airframe need strain
  relief and inspection.
- **No spare strips.** As in v1, anything added later needs a cut or a pigtail.

## Not done yet

- rb01hat is unchanged (netlist, invariants, BOM, rb-ems-go alignment): waiting for the decision.
- Divider values per channel: depend on each sender's output range.
- Pin orders and the board map are still the assumptions from docs/01 and docs/02.
