# 02 - Layout decisions

Concept for building the RB01HAT netlist on the red Proto HAT with breakout modules. Not built, not tested.
The builder is responsible for checking and building it.

![Top view](../renders/top.jpg)

## Why the thermocouple cards stand up

The board has 23 + 23 five-hole strips. The modules need about 60 pin positions (IMU 5, ADS1115 10,
translator 12, four MAX31856 at 7 each, J11 9, J2 5). Area is short too: a MAX31856 card is 25 x 22 mm, so
four of them lying flat would cover two thirds of the board before anything else.

What was tried:

| Option | Result |
|---|---|
| All modules flat in sockets | Doesn't fit: the four cards alone need ~2200 mm2 of the ~2700 mm2 below the J1 band. |
| Cards in pairs on the same strips, 10.16 mm apart (as in rb01hat doc 03) | Doesn't fit with a terminal block on the card: ~8.5 mm terminal + 1.6 mm PCB + solder tails is more than 10.16 mm. Back-to-back pairs flip the pin order, so they can't share strips. |
| Cards at 45 degrees | Lower, but a tilted card covers more board and its terminal leans over the neighbour. Kept as a fallback for a lower enclosure. |
| **Two walls of two vertical cards** (chosen) | Each card has its own 7 strips. Wall 1 faces J1 and its terminals overhang the low modules. Wall 2 faces the bottom edge. The space between the walls is free at full height for U14, J11 and J2. |

Thermocouple leads leave the terminals upward, so they never cross the board.

## Placement

| Zone | Parts | Notes |
|---|---|---|
| Row A0, bodies over the J1/rail band | U1 ICM-20948 (cols -1..3), U8 ADS1115 (cols 11..20) | The bodies hang over the band at socket height (~11 mm); wires and the lying resistors run underneath. U1 is flat and rigid, axes parallel to the board edges, near standoff H1 as rb01hat requires. |
| Row A4, wall 1 | U4 CHT2 (cols 0..6), U3 CHT1 (cols 13..19) | Cards face J1. Terminals at 16-24 mm height clear U1/U8 (top ~14 mm). |
| Between the walls | U14 (cols 9..14, LV row B0, HV row B4), J11 (B1, cols -1..7), J2 (B1, cols 16..20) | U14 straddles its own strips with a cut between the rows. J11/J2 take a Dupont housing from above. |
| Row B4, wall 2 | U6 CHT4 (cols 1..7), U5 CHT3 (cols 15..21) | Cards face the bottom edge; terminals end ~0.4 mm inside it. |
| Lying resistors, +3V rail to row A1 | R2 (col 6) on CHT2 CS; R1, R3, R4 (cols 7, 8, 9) and R11 (col 10), R12 (col 21) on junction strips | A junction strip carries the J1 wire in, the pull-up, and the wire out to the card. |
| Rails near pin 1 | C1 22 uF X5R (col 1), C2 100 nF (col 3) | Low parts (C1 must be an X5R radial, ~5 mm tall: it sits under U1). |
| Left edge below the notch | Pigtail exit for U2 and U7 | Strain-relieve the cables (cable tie through the H3 standoff area or a dab of hot glue). |

## Deviations from the RB01HAT docs

| What | RB01HAT | Here | Why |
|---|---|---|---|
| J11/J12 | 2x5 IDC box header | 1x9 pin header + Dupont housing, pin numbers kept | A 2x5 header shorts its two rows on a vertical strip; netlist pin 6 (second GND) is dropped to fit the 9 columns next to U14. |
| R5-R8 (EGT CS pull-ups) | On the HAT next to J11 | On the extension carrier next to J12 | No free holes next to J11. With the harness unplugged there are no EGT chips on those lines, so nothing needs holding deselected. |
| U2 BME680 | On the HAT, overhanging the left edge | Pigtail (10-20 cm) | The left edge y 20-37 is the PCIe FFC notch, and rb01hat already recommends a pigtail for accurate air readings. |
| U7 MS4525DO | On the HAT, ports out of the left edge | Pigtail, C3 at the sensor pins | Same notch; also keeps the pneumatic tubes off the HAT. |
| I2C0 source | J1 27/28 | EEPROM footprint pads 5/6 | This board has no breakout pads for GPIO0/1. |
| Zones Z1-Z6 | rb01hat docs/03-mechanical.md | Replaced by the table above for this board | Different board geometry. |

These need the user's agreement before building, and if accepted they belong in the rb01hat docs (doc 04
and doc 03), since the netlist itself is unchanged except for the J11/J12 connector type.

## Assumptions to check before soldering

All are in `tools/layout.py`, marked ASSUMED.

- **Module pin orders**, left to right as placed:
  - U1 (Adafruit 4554 class): VIN, 1V8, GND, SCL, SDA. Only these five header pins are fitted. The Adafruit
    guide lists the pins in this order but doesn't confirm the silkscreen order.
  - U8 (Adafruit 1085 class): VDD, GND, SCL, SDA, ADDR, ALRT, A0-A3.
  - MAX31856 (Adafruit 3263 class): Vin, 3Vo, GND, SCK, SDO, SDI, CS, (FLT, DRDY not fitted).
  - U14 (generic 4-ch BSS138): rows LV1 LV2 LV GND LV3 LV4 / HV1 HV2 HV GND HV3 HV4, rows 0.4 inch apart.
    If your module's rows are 0.5 inch apart, U14 needs a new spot.
- **Module sizes** (from retailer listings): MAX31856 25.0 x 22.0 mm, ICM-20948 25.7 x 17.7 mm, ADS1115
  28 x 17.5 mm (estimate), BSS138 16.0 x 13.3 mm. Terminal block 8.5 mm proud of the card (estimate).
- **Right-angle header**: card face 2.6 mm from the pin row. Measure your headers.
- **Board map**: see [01-board-map.md](01-board-map.md).
- **Stack**: S1 (about 20 mm), as in rb01hat. The model's Pi 5 is a simplified context shape.

## Clearances worth a dry fit

| Pair | Modelled gap |
|---|---|
| U14 PCB to wall 2 cards | ~1.0 mm |
| U1/U8 bodies to wall 1 card chips | ~2.9 mm (terminals pass 2 mm above U1/U8) |
| Wall 2 terminals to the bottom edge | ~0.4 mm inside |
| U14 PCB to J11 / J2 housings | ~2.1 mm each |
| CHT1/CHT3 cards to the right edge | ~1 mm inside |

## Wiring

58 wires, about 2 m of 24 AWG solid wire, 29 strip cuts, 8 pigtail leads. Only 4 wires are straight runs
that a kit U-jumper fits; the other 54 bend around sockets and headers, so they are cut-to-length solid wire
(the longest, ~86 mm, are the I2C0 leads from the EEPROM pads). Colour code and build stages as in
[rb01hat docs/04-diy-build.md](../../rb01hat/docs/04-diy-build.md). The list is generated:
[generated/wiring-list.md](generated/wiring-list.md), map:
[generated/soldering-map.svg](generated/soldering-map.svg).
