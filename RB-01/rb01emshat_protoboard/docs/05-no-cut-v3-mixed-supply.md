# 05 - No-cut design, version 3: mixed 3V3 / 5 V (`--variant nocut3`)

The user's request: "move all to 5V", using commercial breakout boards that accept VIN = 5 V. The choice
made after the review below was 1 + 2 + 3 with option B:

1. Adafruit-style boards (ICM-20948, BME680, all eight MAX31856) stay on 3V3.
2. The MS4525DO is a Pixhawk-style module: 5 V supply, I2C at 3.3 V.
3. The ADS1115 runs on 5 V behind the U14 translator, so the ADC inputs keep their 0-5 V range with no
   dividers (option B).

Status: concept, passes `make check` (0 errors). Not built, not tested. The builder is responsible for
checking and building it.

![No-cut v3](../renders/hero_nocut3.jpg)

## Why not everything on 5 V

Most breakout boards accept VIN = 5 V. On most of them, VIN also sets the logic level of their pins. The
Raspberry Pi GPIOs are 3.3 V only and are not 5 V tolerant.

| Chip | Commercial board class | At VIN = 5 V | Decision |
|---|---|---|---|
| ICM-20948 | Adafruit 4554 | Regulator, but the I2C pull-ups go to VIN: SDA/SCL idle at 5 V | 3V3 |
| BME680 | Adafruit 3660 | Same Adafruit level-shifter design | 3V3 |
| MAX31856 | Adafruit 3263 | Adafruit: "use whatever logic level is on Vin"; SDO likely follows Vin (not confirmed on the schematic) | 3V3 |
| ADS1115 | Adafruit 1085 / generic module | No regulator, pull-ups to VDD: 5 V on I2C | 5 V **behind U14** |
| MS4525DO | Pixhawk-style module (e.g. 3DR) | 5 V supply, on-board 3.3 V regulator and translator, I2C at 3.3 V | 5 V supply |

On a Pi, Adafruit's own wiring for these boards is Pi 3V3 to VIN. The sensors draw tens of mA, so powering
them from 5 V would not relieve the 3V3 rail in any useful way. The one place 5 V helps is the ADC: a 5 V
ADS1115 reads 0-5 V senders directly.

Sources: [Adafruit ICM-20948 guide](https://learn.adafruit.com/adafruit-tdk-invensense-icm-20948-9-dof-imu?view=all),
[Adafruit MAX31856 guide](https://learn.adafruit.com/adafruit-max31856-thermocouple-amplifier/wiring-and-test?view=all),
[Adafruit QT 5V to 3V shifter](https://learn.adafruit.com/adafruit-qt-5v-to-3v-shifter-breakout?view=all),
[Node-RED forum: ADS1115 pull-ups to 5 V](https://discourse.nodered.org/t/trouble-making-node-red-contrib-iiot-rpi-ads1115-2-0-5-work/81898),
[3DR MS4525 airspeed sensor](https://docs.3dr.com/accessories/airspeeds/airspeed-ms4525/),
[TE MS4525DO datasheet](https://www.mouser.com/datasheet/2/418/MS4525DO-710170.pdf).

## Circuit: almost the rb01hat netlist

The ADC side (U8 VDD on 5 V, I2C0 through U14) is what `../rb01hat/hardware/netlist.csv` already says.
Unlike v2, this variant doesn't need the "U8 on 3V3" change. The only patch (`NETLIST_PATCH` in
`tools/layout.py`, in memory; **the rb01hat netlist is not changed**) is:

| | rb01hat today | v3 |
|---|---|---|
| U7 VDD | 3V3 | **5V** (module input; its own LDO makes 3.3 V for the sensor) |
| C3 | 3V3, at U7 | 5V, at the module input |
| U7 SDA/SCL | I2C1, 3.3 V | unchanged: I2C1, 3.3 V |

**Check the module before you connect it.** Pixhawk-style MS4525DO boards differ. Use one only if it has
both a 3.3 V regulator and an I2C level translator (or 3.3 V pull-ups), so that SDA/SCL never rise above
3.3 V. Measure SDA and SCL to GND with the module powered from 5 V and nothing else connected. A module
whose I2C pull-ups go to 5 V would put 5 V on the Pi's I2C1 pins. If you can't confirm this, use the bare
3.3 V sensor as in rb01hat.

If accepted, the U7 change belongs in rb01hat (netlist, BOM, docs), and this variant then needs no patch.

## Layout

Two tricks make U8 and U14 fit on the HAT with no strip cut.

**U14 across the bank gap.** The distance from row A2 to row B0 is exactly 0.4 inch (the assumed row
spacing of the translator module). The HV row sits at A2 on U8's own strips: HV on U8 VDD (5 V), GND on U8
GND, channel 3 on SCL, channel 4 on SDA. That needs no wire. The LV row sits at B0, columns 1..4: LV (3V3),
GND, SCL, SDA. Channels 1 and 2 are unused, so they have no header pins. Their positions (columns -1 and 0)
stay free, and those two strips become junction strips.

**Cards back to back in pairs.** In each wall, one card stands on row 3 facing -y and one on row 4 facing +y.
Their pin rows overlap by one column, where both cards have SDI, so the pair shares that strip. Two cards
take 11 strips instead of 12, and the headers sit side by side.

| Zone | Parts |
|---|---|
| Row A0, flat, body over the J1 band | U8 ADS1115 (cols 1..10). Clip its ALRT header pin (NC). |
| Row A3, on the U8 strips | J2 1x5 (GND col 6, A0-A3 cols 7..10) |
| Rows A2 / B0, cols -1..4 | U14 translator, HV row on the U8 strips, LV row in bank B |
| Wall 1, cols 11..21 | CHT2 (row A3, faces J1), CHT1 (row A4, faces bank B); they share SDI at col 16 |
| Wall 2, cols 5..15 | CHT4 (row B3, faces bank A), CHT3 (row B4, faces the bottom edge); they share SDI at col 10 |
| Junction strips | A-1 / A0: CHT3 / CHT4 CS with lying pull-ups R3 / R4 from the +3V rail. B-1 / B0: I2C1 SDA / SCL. B16 / B17: I2C0 SDA / SCL (3V3 side) next to the EEPROM pads, standing R11 / R12. B18: 3V3 for R12. |
| Wall 1 card CS | Each card's empty 3Vo strip is its CS junction (A12, A20), with a standing pull-up to its Vin strip (R2 at A11.4/A12.4, R1 at A21.2/A20.2) |
| +3V rail | C1, C2 |
| Left edge below the notch | Pigtails: U1 IMU (3V3), U7 MS4525DO (5 V supply), U2 BME680 (3V3), 12 leads |
| Spare | Strips B19-B21, plus the empty 3Vo strips B6 and B14 |

**J11 is not fitted.** The EGT harness is soldered straight to the breakout pads (CLK, MOSI, MISO, CE0, CE1,
#23, #24) and to the top rails (3V3 and both ribbon grounds). J12 on the extension carrier stays a
connector, so the extension still unplugs at that end. Without this, the SPI0 wires to a header in the
bottom right corner ran 100-125 mm round the card walls.

**Flying wires (14).** Four go from a card CS pad to its junction hole. CHT1 and CHT2 are 13-14 mm. CHT3 and
CHT4 run about 30 mm from wall 2 up to columns -1/0, so tie them down halfway. The other ten are the EGT
harness.

## Comparison

| | No cuts v2 | **No cuts v3** |
|---|---|---|
| Strip cuts | 0 | **0** |
| U8 ADS1115 | on HAT, 3V3 | **on HAT, 5 V** |
| U14 translator | none | **on HAT, across the bank gap** |
| ADC inputs | 0-3.3 V, dividers needed | **0-5 V, as in rb01hat** |
| Netlist change | U14 removed, U8 on 3V3 | **U7 supply on 5 V only** |
| 5 V on the HAT | none | U8, U14 HV side, U7 pigtail supply |
| Wires on the HAT | 41 | **35** |
| Wire length | 1.22 m | **0.61 m** |
| Longest wire | 76 mm | **58 mm** |
| Flying wires | 8 | 14 (4 CS + 10 harness) |
| J11 header | 1x5 | none (harness soldered) |
| Pigtail leads | 12 | 12 |
| Free strip holes | 102 | 106 |

## Points to dry-fit and check

- **U14 module geometry (ASSUMED).** Rows 0.4 inch apart, pin order per row ch1, ch2, V, GND, ch3, ch4.
  If your module differs, the straddle doesn't work as drawn. Check this first.
- **U14 against the PCIe notch.** The modelled U14 PCB edge is 0.15 mm from the notch. With a PCIe FFC in use,
  dry-fit it. A narrower module, or trimming the PCB edge, may be needed.
- **Paired card headers** touch side by side (rows 3 and 4). Fit the row-3 card first.
- **Wires under the cards.** Several wires pass under the standing cards (1.5 mm gap). Fit all strip wires
  before the cards. Row 2 under the face of each row-3 card is kept empty (the card face is right over those
  holes).
- **U7 module I2C levels:** see above.
- **Wall-2 CS flying wires** (about 30 mm): strain relief.
- Pin orders and the board map are still the assumptions from docs/01 and docs/02.

## Not done yet

- rb01hat is unchanged (U7 supply, BOM entry for a Pixhawk-style module): waiting for the decision.
- No module has been measured; the MAX31856 SDO level at Vin = 3.3 V is as the Adafruit guide describes.

Generated: [generated/nocut3/wiring-list.md](generated/nocut3/wiring-list.md),
[generated/nocut3/soldering-map.svg](generated/nocut3/soldering-map.svg),
`model/rb01emshat_protoboard_nocut3.glb`, `renders/*_nocut3.jpg`.
