#!/usr/bin/env python3
"""RB01HAT on the red 65 x 56 mm Proto HAT: layout source, auto-wiring and checks.

This file is the source of truth for the protoboard build. It holds:
  - the board map (estimated from the seller photos, see docs/01-board-map.md)
  - where every module, header, resistor and capacitor sits
  - which strips are cut
  - the bus order of every net (taken from ../rb01hat/hardware/netlist.csv)

From that it picks the holes for every wire, routes the wires around the sockets and headers, and checks
the result against the rb01hat netlist: every net connected, no two nets shorted, one lead per hole,
no body colliding with another. It then writes docs/generated/ (layout.json for the 3D model, the
soldering map SVG and the wiring list).

Usage:
  python3 tools/layout.py check   # build and verify; exit 1 on errors
  python3 tools/layout.py gen     # verify, then rewrite docs/generated/*

Standard library only. A clean run proves the data is consistent. It does not prove the circuit works.
"""
from __future__ import annotations

import csv
import heapq
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HAT_HW = ROOT.parent / "rb01hat" / "hardware"
GEN = ROOT / "docs" / "generated"

# ---------------------------------------------------------------------------------------------------------
# Board map (top view, J1 along the top edge, pin 1 at the left; origin = top-left corner; mm)
# Estimated from the seller photos. Count and beep YOUR board before soldering (docs/01-board-map.md).
# ---------------------------------------------------------------------------------------------------------
P = 2.54
BOARD_W, BOARD_H = 65.0, 56.0
NOTCH = (0.0, 20.0, 4.0, 37.0)            # x0, y0, x1, y1: cut-out in the left edge (Pi 5 PCIe FFC)
MOUNT_HOLES = [(3.5, 3.5), (61.5, 3.5), (3.5, 52.5), (61.5, 52.5)]
X0 = 8.37                                  # x of J1 column 0 (pins 1/2)


def X(k: float) -> float:
    return round(X0 + P * k, 3)


Y_HOUT, Y_HIN = 2.23, 4.77                 # J1 rows: even pins outer, odd pins inner
Y_BO = (7.31, 9.85)                        # labelled GPIO breakout pads, two staggered rows
Y_R3V, Y_RG1 = 12.39, 14.93                # top rails: +3V, GND
YA = [round(17.47 + P * i, 3) for i in range(5)]   # bank A rows A0..A4 (5-hole vertical strips)
YB = [round(32.71 + P * i, 3) for i in range(5)]   # bank B rows B0..B4
Y_R5V, Y_RG2 = 45.41, 47.95                # bottom rails: +5V, GND (only under bank B, cols -1..13)
COLS = range(-1, 22)                       # 23 strip columns
BOT_RAIL_COLS = range(-1, 14)              # cols 14..21 of bank B are the "8-block" next to the EEPROM

# Breakout labels in silkscreen order (left to right) and the J1 pin each one is tied to.
BREAKOUT = [("SDA", 3), ("SCL", 5), ("TXD", 8), ("RXD", 10), ("#4", 7), ("#17", 11), ("#18", 12),
            ("#27", 13), ("#22", 15), ("#23", 16), ("#24", 18), ("#25", 22), ("MOSI", 19), ("MISO", 21),
            ("CLK", 23), ("CE0", 24), ("CE1", 26), ("#5", 29), ("#6", 31), ("#12", 32), ("#13", 33),
            ("#19", 35), ("#16", 36), ("#26", 37), ("#20", 38), ("#21", 40)]

# HAT EEPROM footprint (SOIC-8, bottom-right corner). Pad 5 = SDA = ID_SD (J1-27), pad 6 = SCL = ID_SC (J1-28).
# This board has no breakout pad for GPIO0/1, so I2C0 is taken from these pads.
EE_PADS = {"EE5": (54.6, 52.9, 27), "EE6": (54.6, 51.6, 28)}

J1_POWER = {1: "R3V", 17: "R3V", 2: "R5V", 4: "R5V", 6: "RG", 9: "RG", 14: "RG", 20: "RG", 25: "RG",
            30: "RG", 34: "RG", 39: "RG"}

# ---------------------------------------------------------------------------------------------------------
# Placement
# ---------------------------------------------------------------------------------------------------------
SOCKET_H = 8.5            # female header height
MOD_Z = 11.0              # module PCB bottom when plugged into the socket (socket + male header plastic)
CARD_OFF = 2.6            # right-angle header: distance from the pin row to the card's near face

# MAX31856 card (Adafruit 3263 class, 25.0 x 22.0 mm), header Vin 3Vo GND SCK SDO SDI CS FLT DRDY.
# Only the first 7 header pins are fitted (FLT and DRDY are NC in the netlist).
CARD_PINS = ["VIN", "3VO", "GND", "SCK", "SDO", "SDI", "CS"]
CARD_W, CARD_H = 25.0, 22.0


def card(ref: str, title: str, bank: str, col: int, face: str) -> dict:
    """A vertical MAX31856 card on a 7-pin right-angle header.

    face '-y': card stands on the -y side of its pin row, components facing -y; Vin at `col`, CS at col+6.
    face '+y': card stands on the +y side, components facing +y; seen from above the order flips, so CS is
    at `col` and Vin at col+6.
    """
    row = 4
    y = (YA if bank == "A" else YB)[row]
    if face == "-y":
        order = CARD_PINS
        span = (col, col + 8)             # FLT/DRDY positions extend to the right
    else:
        order = list(reversed(CARD_PINS))
        span = (col - 2, col + 6)
    pins = {name: f"{bank}{col + i}.{row}" for i, name in enumerate(order)}
    x0, x1 = X(span[0]) - 2.34, X(span[1]) + 2.34
    cx = (x0 + x1) / 2
    s = -1 if face == "-y" else 1
    near = y + s * CARD_OFF
    far = near + s * 1.6
    pcb = box(x0, min(near, far), 1.5, x1, max(near, far), 1.5 + CARD_H)
    chip = box(cx - 5, min(far, far + s * 1.8), 4.0, cx + 5, max(far, far + s * 1.8), 12.0)
    term = box(cx - 3.6, min(far, far + s * 8.5), CARD_H - 6.0, cx + 3.6, max(far, far + s * 8.5), CARD_H + 1.5)
    plastic = box(X(col) - 1.27, y - 1.27, 0, X(col + 6) + 1.27, y + 1.27, 2.54)
    return dict(kind="card", title=title, pins=pins, face=face, row_y=y, bank=bank,
                bodies={"plastic": plastic, "pcb": pcb, "chip": chip, "terminal": term},
                blocks=[plastic[:2] + plastic[3:5]])


def box(x0, y0, z0, x1, y1, z1):
    return [round(v, 3) for v in (x0, y0, z0, x1, y1, z1)]


def socket(bank: str, row: int, c0: int, c1: int) -> list:
    y = (YA if bank == "A" else YB)[row]
    return box(X(c0) - 1.27, y - 1.27, 0, X(c1) + 1.27, y + 1.27, SOCKET_H)


def pinheader(bank: str, row: int, c0: int, c1: int) -> list:
    y = (YA if bank == "A" else YB)[row]
    return box(X(c0) - 1.27, y - 1.27, 0, X(c1) + 1.27, y + 1.27, 2.5)


def mating(bank: str, row: int, c0: int, c1: int) -> list:
    y = (YA if bank == "A" else YB)[row]
    return box(X(c0) - 1.3, y - 1.3, 2.5, X(c1) + 1.3, y + 1.3, 16.5)


def lying_r(col: int) -> dict:
    """Axial resistor lying flat from the +3V rail (pin 1) down to row A1 of the same column (pin 2)."""
    y0, y1 = Y_R3V, YA[1]
    return dict(pins={"1": f"R3V.{col}", "2": f"A{col}.1"}, covers=[f"RG.{col}", f"A{col}.0"],
                bodies={"body": box(X(col) - 1.1, (y0 + y1) / 2 - 3.2, 0, X(col) + 1.1, (y0 + y1) / 2 + 3.2, 2.3)})


# Module pin orders and sizes are ASSUMED (see docs/02-layout.md). Match them to the silkscreen of your
# modules and change the tables here before soldering.
U1_PINS = ["VIN", "1V8", "GND", "SCL", "SDA"]          # Adafruit 4554: only these 5 header pins are fitted
U8_PINS = ["VDD", "GND", "SCL", "SDA", "ADDR", "ALRT", "A0", "A1", "A2", "A3"]
U14_LV = ["LSCL", "LSDA", "LV", "GND", "LV3", "LV4"]   # generic 4-ch BSS138 module, rows 0.4" apart
U14_HV = ["HSCL", "HSDA", "HV", "GND2", "HV3", "HV4"]
J11_PINS = ["1", "2", "3", "4", "5", "7", "8", "9", "10"]   # 1x9: netlist pin 6 (2nd GND) dropped
J2_PINS = ["1", "2", "3", "4", "5"]

COMP: dict[str, dict] = {
    "U1": dict(kind="module", title="ICM-20948 IMU (Adafruit 4554 class)",
               pins={n: f"A{-1 + i}.0" for i, n in enumerate(U1_PINS)},
               bodies={"socket": socket("A", 0, -1, 3),
                       "pcb": box(X(-1) - 2.68, YA[0] + 1.27 - 17.7, MOD_Z, X(-1) - 2.68 + 25.7, YA[0] + 1.27, MOD_Z + 1.6),
                       "parts": box(X(-1) + 3, YA[0] - 12, MOD_Z + 1.6, X(-1) + 14, YA[0] - 3, MOD_Z + 3.0)},
               socket_rows=[("A", 0, -1, 3)]),
    "U8": dict(kind="module", title="ADS1115 ADC (Adafruit 1085 class), 5 V",
               pins={n: f"A{11 + i}.0" for i, n in enumerate(U8_PINS)},
               bodies={"socket": socket("A", 0, 11, 20),
                       "pcb": box(X(15.5) - 14.0, YA[0] + 1.27 - 17.5, MOD_Z, X(15.5) + 14.0, YA[0] + 1.27, MOD_Z + 1.6),
                       "parts": box(X(15.5) - 6, YA[0] - 12, MOD_Z + 1.6, X(15.5) + 6, YA[0] - 4, MOD_Z + 3.0)},
               socket_rows=[("A", 0, 11, 20)]),
    "U3": card("U3", "MAX31856 CHT1", "A", 13, "-y"),
    "U4": card("U4", "MAX31856 CHT2", "A", 0, "-y"),
    "U5": card("U5", "MAX31856 CHT3", "B", 15, "+y"),
    "U6": card("U6", "MAX31856 CHT4", "B", 1, "+y"),
    "U14": dict(kind="module", title="I2C level translator 3V3/5V (4-ch BSS138)",
                pins={**{n: f"B{9 + i}.0" for i, n in enumerate(U14_LV)},
                      **{n: f"B{9 + i}.4" for i, n in enumerate(U14_HV)}},
                bodies={"socket_lv": socket("B", 0, 9, 14), "socket_hv": socket("B", 4, 9, 14),
                        "pcb": box(X(11.5) - 8.03, (YB[0] + YB[4]) / 2 - 6.67, MOD_Z,
                                   X(11.5) + 8.03, (YB[0] + YB[4]) / 2 + 6.67, MOD_Z + 1.6),
                        "parts": box(X(11.5) - 6, (YB[0] + YB[4]) / 2 - 3, MOD_Z + 1.6,
                                     X(11.5) + 6, (YB[0] + YB[4]) / 2 + 3, MOD_Z + 2.6)},
                socket_rows=[("B", 0, 9, 14), ("B", 4, 9, 14)]),
    "J11": dict(kind="header", title="J11 EGT harness to the extension (1x9 pin header)",
                pins={n: f"B{-1 + i}.1" for i, n in enumerate(J11_PINS)},
                bodies={"plastic": pinheader("B", 1, -1, 7), "plug": mating("B", 1, -1, 7)}),
    "J2": dict(kind="header", title="J2 ADC inputs A0-A3 + GND (1x5 pin header)",
               pins={n: f"B{16 + i}.1" for i, n in enumerate(J2_PINS)},
               bodies={"plastic": pinheader("B", 1, 16, 20), "plug": mating("B", 1, 16, 20)}),
    "R1": dict(kind="resistor", title="10k CHT1 CS pull-up", **lying_r(7)),
    "R2": dict(kind="resistor", title="10k CHT2 CS pull-up", **lying_r(6)),
    "R3": dict(kind="resistor", title="10k CHT3 CS pull-up", **lying_r(8)),
    "R4": dict(kind="resistor", title="10k CHT4 CS pull-up", **lying_r(9)),
    "R11": dict(kind="resistor", title="3.9k I2C0 SDA pull-up", **lying_r(10)),
    "R12": dict(kind="resistor", title="3.9k I2C0 SCL pull-up", **lying_r(21)),
    "C1": dict(kind="capacitor", title="22 uF X5R 3V3 bulk", pins={"1": "R3V.1", "2": "RG.1"},
               bodies={"body": box(X(1) - 2.0, Y_R3V - 0.8, 0, X(1) + 2.0, Y_RG1 + 0.8, 5.5)}),
    "C2": dict(kind="capacitor", title="100 nF X7R 3V3", pins={"1": "R3V.3", "2": "RG.3"},
               bodies={"body": box(X(3) - 2.0, Y_R3V - 0.8, 0, X(3) + 2.0, Y_RG1 + 0.8, 4.5)}),
}
for ref, c in COMP.items():
    c.setdefault("blocks", [])
    for name, b in c["bodies"].items():
        if name.startswith(("socket", "plastic")) or c["kind"] == "capacitor":
            c["blocks"].append(b[:2] + b[3:5])
    c.setdefault("covers", [])

# Cuts: strip cut between row r and r+1 ("A3" means bank A column 3 is cut between rows 1 and 2).
CUTS = {**{f"A{c}": 1 for c in (0, 1, 2, 3, 11, 13, 14, 16, 17, 18, 19, 20)},
        **{f"B{c}": 1 for c in (1, 2, 3, 4, 5, 6, 7, 9, 10, 11, 13, 14, 16, 17, 18, 19, 20)}}

# Bus order overrides: insert junction strips where a module socket leaves only one free hole.
JUNCTION = {
    "I2C1_SDA": ["J1:3", "seg:A11.2", "U1:SDA"],
    "I2C1_SCL": ["J1:5", "seg:A20.2", "U1:SCL"],
}

# Off-board sensors on pigtails (4-core stranded cable soldered into the board, strain relief at the edge).
# Each wire lands on the given strip, or on the nearest free hole of the net.
PIGTAILS = {
    "U2": dict(title="BME680 on a 10-20 cm pigtail (cabin air)", exit=(1.6, 39.6),
               pins={"VIN": "3V3", "GND": "GND", "SDA": "seg:A10.2", "SCL": "seg:A21.2"}),
    "U7": dict(title="MS4525DO on a pigtail (pitot/static tubes); C3 100 nF at the sensor pins", exit=(1.6, 42.1),
               pins={"VDD": "3V3", "GND": "GND", "SDA": "seg:A11.2", "SCL": "seg:A20.2"}),
}

OFF_HAT = {"J12", "U9", "U10", "U11", "U12", "R5", "R6", "R7", "R8"}   # on the extension carrier
DNP = {"U13", "R13", "TP1", "U17", "J13"}
AT_SENSOR = {"C3"}                                                      # fitted at the MS4525DO end
DROPPED = {("J11", "6")}                       # 1x9 harness: the second ribbon GND is not carried
EXTRA_PINS = {("U14", "GND2"): "GND"}          # module pins on a net the netlist lists only once

# ---------------------------------------------------------------------------------------------------------
# Variant "nocut": the same netlist with no strip cut at all (python3 tools/layout.py check --variant nocut).
# Every strip then carries one net, so modules may share a column only where the nets line up. The budget
# (46 strips for ~70 pin columns) forces two changes: the 5 V island (U8 ADS1115 + U14 + J2) moves to a small
# "ADC pod" board on a 5-wire pigtail, and J11 splits into a 2-pin and a 7-pin header.
# ---------------------------------------------------------------------------------------------------------
VARIANT = sys.argv[sys.argv.index("--variant") + 1] if "--variant" in sys.argv else "cuts"
if VARIANT == "nocut":
    GEN = GEN / "nocut"
    CUTS = {}
    JUNCTION = {}
    for ref in ("U8", "U14", "J2"):
        del COMP[ref]
    OFF_HAT = OFF_HAT | {"U8", "J2"}                 # on the ADC pod; U14 is the pod's pigtail end
    COMP["U4"] = card("U4", "MAX31856 CHT2", "A", 4, "+y")          # CS col 4 .. Vin col 10, faces the window
    for ref, col, title in (("R1", 19, "10k CHT1 CS pull-up"), ("R2", 4, "10k CHT2 CS pull-up"),
                            ("R3", 20, "10k CHT3 CS pull-up (junction strip)"),
                            ("R4", 11, "10k CHT4 CS pull-up (junction strip)"),
                            ("R11", 12, "3.9k I2C0 SDA pull-up"), ("R12", 21, "3.9k I2C0 SCL pull-up")):
        COMP[ref] = dict(kind="resistor", title=title, **lying_r(col))
    J11_A, J11_B = ["1", "2"], ["3", "4", "5", "7", "8", "9", "10"]
    COMP["J11"] = dict(kind="header", title="J11 EGT harness: 1x2 power + 1x7 SPI0/CS headers",
                       pins={**{n: f"B{-1 + i}.1" for i, n in enumerate(J11_A)},
                             **{n: f"B{8 + i}.1" for i, n in enumerate(J11_B)}},
                       bodies={"plastic": pinheader("B", 1, -1, 0), "plug": mating("B", 1, -1, 0),
                               "plastic_b": pinheader("B", 1, 8, 14), "plug_b": mating("B", 1, 8, 14)})
    COMP["C2"] = dict(kind="capacitor", title="100 nF X7R 3V3", pins={"1": "R3V.-1", "2": "RG.-1"},
                      bodies={"body": box(X(-1) - 2.0, Y_R3V - 0.8, 0, X(-1) + 2.0, Y_RG1 + 0.8, 4.5)})
    for ref in ("U4", "R1", "R2", "R3", "R4", "R11", "R12", "J11", "C2"):
        c = COMP[ref]
        c.setdefault("covers", [])
        c["blocks"] = [b[:2] + b[3:5] for n, b in c["bodies"].items()
                       if n.startswith(("socket", "plastic")) or c["kind"] == "capacitor"]
    PIGTAILS = {
        "U2": dict(title="BME680 on a 10-20 cm pigtail (cabin air)", exit=(1.6, 39.6),
                   pins={"VIN": "3V3", "GND": "GND", "SDA": "seg:A12.2", "SCL": "seg:A21.2"}),
        "U7": dict(title="MS4525DO on a pigtail (pitot/static tubes); C3 100 nF at the sensor pins", exit=(1.6, 42.1),
                   pins={"VDD": "3V3", "GND": "GND", "SDA": "seg:A3.2", "SCL": "seg:A2.2"}),
        "U14": dict(title="ADC pod (U8 ADS1115 + U14 translator + J2) on a 5-wire pigtail", exit=(1.6, 44.6),
                    pins={"LV": "3V3", "HV": "5V", "GND": "GND", "LSDA": "seg:A12.2", "LSCL": "seg:A21.2"}),
    }

NET_COLOR = {"3V3": "#d32f2f", "GND": "#212121", "5V": "#8d5524", "SCL": "#f9a825", "SDA": "#1565c0",
             "SCLK": "#ef6c00", "MOSI": "#2e7d32", "MISO": "#7b1fa2", "CS": "#9e9e9e", "ADC": "#00897b"}


def net_color(net: str) -> str:
    if net in NET_COLOR:
        return NET_COLOR[net]
    for key in ("SCLK", "MOSI", "MISO", "SCL", "SDA"):
        if key in net:
            return NET_COLOR[key]
    if net.endswith("_CS_N"):
        return NET_COLOR["CS"]
    if net.startswith("ADC"):
        return NET_COLOR["ADC"]
    return "#607d8b"


# ---------------------------------------------------------------------------------------------------------
# Board model: holes and base connectivity
# ---------------------------------------------------------------------------------------------------------
class UF:
    def __init__(self):
        self.p: dict[str, str] = {}

    def find(self, a: str) -> str:
        self.p.setdefault(a, a)
        while self.p[a] != a:
            self.p[a] = self.p[self.p[a]]
            a = self.p[a]
        return a

    def union(self, a: str, b: str) -> None:
        self.p[self.find(a)] = self.find(b)


def build_board():
    holes: dict[str, dict] = {}
    uf = UF()

    def add(name, x, y, kind, usable=True):
        holes[name] = dict(x=round(x, 3), y=round(y, 3), kind=kind, usable=usable)
        uf.find(name)

    for n in range(1, 41):
        col = (n - 1) // 2
        add(f"J1.{n}", X(col), Y_HIN if n % 2 else Y_HOUT, "j1", usable=False)
    for i, (label, pin) in enumerate(BREAKOUT):
        col = int(i * 19 / 25 + 0.5)
        add(f"BO:{label}", X(col), Y_BO[i % 2], "breakout")
        uf.union(f"BO:{label}", f"J1.{pin}")
    for name, (x, y, pin) in EE_PADS.items():
        add(name, x, y, "eeprom")
        uf.union(name, f"J1.{pin}")
    for c in COLS:
        add(f"R3V.{c}", X(c), Y_R3V, "rail")
        add(f"RG.{c}", X(c), Y_RG1, "rail")
        uf.union(f"R3V.{c}", "J1.1")
        uf.union(f"RG.{c}", "J1.6")
    for c in BOT_RAIL_COLS:
        add(f"R5V.{c}", X(c), Y_R5V, "rail")
        add(f"RGB.{c}", X(c), Y_RG2, "rail")
        uf.union(f"R5V.{c}", "J1.2")
        uf.union(f"RGB.{c}", "J1.6")
    for n, rail in J1_POWER.items():
        uf.union(f"J1.{n}", {"R3V": "J1.1", "R5V": "J1.2", "RG": "J1.6"}[rail])
    for bank, ys in (("A", YA), ("B", YB)):
        for c in COLS:
            cut = CUTS.get(f"{bank}{c}")
            for r in range(5):
                add(f"{bank}{c}.{r}", X(c), ys[r], "strip")
                if r and not (cut is not None and r == cut + 1):
                    uf.union(f"{bank}{c}.{r}", f"{bank}{c}.{r - 1}")
    return holes, uf


FLYING: dict[tuple[str, str], str] = {}      # (ref, pin) -> "seg:<hole>" or a hole name: free wire, no strip pin
FLY_HOLE: dict[tuple[str, str], str] = {}    # filled by build(): where each flying wire lands
NETLIST_PATCH = None                          # variant-level what-if on the rb01hat netlist (see nocut2)
ROUTED_PRIM = False                           # power tree picks by routed length, not straight distance (nocut3)


def card6(ref: str, title: str, bank: str, col: int, face: str, row: int = 4) -> dict:
    """MAX31856 card on a 6-pin right-angle header (Vin 3Vo GND SCK SDO SDI), 3Vo pin pulled out of the header.

    CS is not on the header: a flying wire is soldered to the card's CS pad. face '-y': Vin at `col`;
    face '+y': SDI at `col`, Vin at col+5, CS pad at col-1. `row` is the header row (4 = wall row).
    """
    y = (YA if bank == "A" else YB)[row]
    names = ["VIN", "3VO", "GND", "SCK", "SDO", "SDI", "CS", "FLT", "DRDY"]
    if face == "-y":
        pos = {n: col + i for i, n in enumerate(names)}
        span = (col, col + 8)
        hdr = (col, col + 5)
    else:
        pos = {n: col + 5 - i for i, n in enumerate(names)}
        span = (col - 3, col + 5)
        hdr = (col, col + 5)
    pins = {n: f"{bank}{pos[n]}.{row}" for n in ("VIN", "GND", "SCK", "SDO", "SDI")}
    x0, x1 = X(span[0]) - 2.34, X(span[1]) + 2.34
    cx = (x0 + x1) / 2
    s = -1 if face == "-y" else 1
    near = y + s * CARD_OFF
    far = near + s * 1.6
    plastic = box(X(hdr[0]) - 1.27, y - 1.27, 0, X(hdr[1]) + 1.27, y + 1.27, 2.54)
    return dict(kind="card", title=title, pins=pins, face=face, row_y=y, bank=bank,
                cs_pad=[X(pos["CS"]), round((near + far) / 2, 3), 3.0], empty=[f"{bank}{pos['3VO']}.{row}"],
                bodies={"plastic": plastic,
                        "pcb": box(x0, min(near, far), 1.5, x1, max(near, far), 1.5 + CARD_H),
                        "chip": box(cx - 5, min(far, far + s * 1.8), 4.0, cx + 5, max(far, far + s * 1.8), 12.0),
                        "terminal": box(cx - 3.6, min(far, far + s * 8.5), CARD_H - 6.0, cx + 3.6,
                                        max(far, far + s * 8.5), CARD_H + 1.5)},
                blocks=[plastic[:2] + plastic[3:5]], covers=[f"{bank}{pos['3VO']}.{row}"])


def standing_r(title: str, h1: str, h2: str) -> dict:
    """Resistor standing upright (hairpin) in two neighbouring holes; body over pin 1."""
    b, r = h1[0], h1[1:]
    col, row = r.split(".")
    y = (YA if b == "A" else YB)[int(row)]
    x = X(int(col))
    body = box(x - 1.25, y - 1.25, 0.5, x + 1.25, y + 1.25, 8.5)
    return dict(kind="resistor_standing", title=title, pins={"1": h1, "2": h2}, bodies={"body": body},
                blocks=[body[:2] + body[3:5]], covers=[])


# ---------------------------------------------------------------------------------------------------------
# Variant "nocut2": no strip cuts, no U14 (U8 on 3V3, I2C0 direct), U1/U2/U7 on pigtails, every SPI chip
# select on a flying wire. Changes the circuit: needs the rb01hat netlist change and 0-3.3 V ADC inputs.
# ---------------------------------------------------------------------------------------------------------
if VARIANT == "nocut2":
    GEN = ROOT / "docs" / "generated" / "nocut2"
    CUTS = {}

    def NETLIST_PATCH(rows):
        out = []
        for net, ref, pin in rows:
            if ref == "U14":
                continue
            if (ref, pin) == ("U8", "VDD"):
                net = "3V3"
            if net == "I2C0_SDA_5V":
                net = "I2C0_SDA"
            if net == "I2C0_SCL_5V":
                net = "I2C0_SCL"
            out.append((net, ref, pin))
        return out

    U8_PINS2 = ["VDD", "GND", "SCL", "SDA", "ADDR", None, "A0", "A1", "A2", "A3"]   # ALRT pin clipped off
    J2_ORDER = ["5", "1", "2", "3", "4"]                                             # GND first, then A0-A3
    J11_PINS2 = ["1", "2", "3", "4", "5"]                                            # 3V3 GND SCLK MOSI MISO
    COMP = {
        "U8": dict(kind="module", title="ADS1115 ADC on 3V3 (no translator)",
                   pins={n: f"A{6 + i}.0" for i, n in enumerate(U8_PINS2) if n},
                   bodies={"socket": socket("A", 0, 6, 15),
                           "pcb": box(X(10.5) - 14.0, YA[0] + 1.27 - 17.5, MOD_Z, X(10.5) + 14.0, YA[0] + 1.27, MOD_Z + 1.6),
                           "parts": box(X(10.5) - 6, YA[0] - 12, MOD_Z + 1.6, X(10.5) + 6, YA[0] - 4, MOD_Z + 3.0)},
                   covers=[f"A11.0"]),
        "J2": dict(kind="header", title="J2 ADC inputs (1x5: GND, A0-A3) on the ADS1115 strips",
                   pins={n: f"A{11 + i}.1" for i, n in enumerate(J2_ORDER)},
                   bodies={"plastic": pinheader("A", 1, 11, 15), "plug": mating("A", 1, 11, 15)}),
        # Slots follow the SPI1 bus order (J1 -> CHT1 -> CHT2 -> CHT3 -> CHT4) round the board.
        "U3": card6("U3", "MAX31856 CHT1", "A", 16, "+y"),     # wall 1 right, next to SPI1 on J1
        "U4": card6("U4", "MAX31856 CHT2", "B", 16, "+y"),     # wall 2 right
        "U5": card6("U5", "MAX31856 CHT3", "B", 2, "+y"),      # wall 2 left
        "U6": card6("U6", "MAX31856 CHT4", "A", 0, "-y"),      # wall 1 left
        "J11": dict(kind="header", title="J11 EGT harness power + SPI0 (1x5); EGT CS on flying wires",
                    pins={n: f"B{8 + i}.1" for i, n in enumerate(J11_PINS2)},
                    bodies={"plastic": pinheader("B", 1, 8, 12), "plug": mating("B", 1, 8, 12)}),
        "R1": standing_r("10k CHT1 CS pull-up", "B14.1", "B13.1"),
        "R2": standing_r("10k CHT2 CS pull-up", "B14.2", "B15.2"),
        "R3": standing_r("10k CHT3 CS pull-up", "B0.2", "B1.2"),
        "R4": standing_r("10k CHT4 CS pull-up", "B0.1", "B-1.1"),
        "R11": dict(kind="resistor", title="3.9k I2C0 SDA pull-up", **lying_r(20)),
        "R12": dict(kind="resistor", title="3.9k I2C0 SCL pull-up", **lying_r(1)),
        "C1": dict(kind="capacitor", title="22 uF X5R 3V3 bulk", pins={"1": "R3V.3", "2": "RG.3"},
                   bodies={"body": box(X(3) - 2.0, Y_R3V - 0.8, 0, X(3) + 2.0, Y_RG1 + 0.8, 5.5)}),
        "C2": dict(kind="capacitor", title="100 nF X7R 3V3", pins={"1": "R3V.5", "2": "RG.5"},
                   bodies={"body": box(X(5) - 2.0, Y_R3V - 0.8, 0, X(5) + 2.0, Y_RG1 + 0.8, 4.5)}),
    }
    for ref, c in COMP.items():
        c.setdefault("covers", [])
        c.setdefault("blocks", [b[:2] + b[3:5] for n, b in c["bodies"].items()
                                if n.startswith(("socket", "plastic")) or c["kind"] == "capacitor"])
    JUNCTION = {"I2C1_SDA": ["J1:3", "seg:A-1.2"], "I2C1_SCL": ["J1:5", "seg:B6.0"]}
    PIGTAILS = {
        "U1": dict(title="ICM-20948 on a pigtail (mount it rigid on the airframe, away from the fan)", exit=(1.6, 39.6),
                   pins={"VIN": "3V3", "GND": "GND", "SDA": "seg:A-1.2", "SCL": "seg:B6.0"}),
        "U7": dict(title="MS4525DO on a pigtail (pitot/static tubes); C3 100 nF at the sensor pins", exit=(1.6, 42.1),
                   pins={"VDD": "3V3", "GND": "GND", "SDA": "seg:A-1.2", "SCL": "seg:B6.0"}),
        "U2": dict(title="BME680 on a 10-20 cm pigtail (cabin air)", exit=(1.6, 44.6),
                   pins={"VIN": "3V3", "GND": "GND", "SDA": "seg:A9.2", "SCL": "seg:A8.2"}),
    }
    FLYING = {("U3", "CS"): "seg:B13.2", ("U4", "CS"): "seg:B15.1", ("U5", "CS"): "seg:B1.1",
              ("U6", "CS"): "seg:B-1.2",
              ("J12", "7"): "BO:#23", ("J12", "8"): "BO:CE0", ("J12", "9"): "BO:#24", ("J12", "10"): "BO:CE1"}
    OFF_HAT = OFF_HAT | {"J12"}
    DROPPED = {("J11", p) for p in ("6", "7", "8", "9", "10")}
    EXTRA_PINS = {}


# ---------------------------------------------------------------------------------------------------------
# Variant "nocut3": no strip cuts, mixed supplies. Sensors and MAX31856 cards on 3V3 (as their Adafruit-style
# boards expect on a Pi); U8 ADS1115 on 5 V behind U14, as in rb01hat (0-5 V inputs, no dividers); U7 is a
# Pixhawk-style MS4525DO module on a 5 V supply whose I2C stays at 3.3 V (the only netlist patch).
# Two tricks make it fit without cuts:
#   - U14 straddles the gap between the banks: HV row at A2 on U8's own VDD/GND/SCL/SDA strips, LV row at B0
#     (A2 -> B0 is exactly 0.4"). Only the channels in use have header pins.
#   - The cards stand back to back in pairs (row 3 facing -y, row 4 facing +y) and each pair shares its SDI
#     strip, so two cards take 11 strips instead of 12.
# ---------------------------------------------------------------------------------------------------------
if VARIANT == "nocut3":
    GEN = ROOT / "docs" / "generated" / "nocut3"
    CUTS = {}

    def NETLIST_PATCH(rows):
        out = []
        for net, ref, pin in rows:
            if (ref, pin) in (("U7", "VDD"), ("C3", "1")):
                net = "5V"                       # Pixhawk-style module: 5 V supply, on-board 3.3 V LDO
            out.append((net, ref, pin))
        return out

    U8_PINS3 = ["VDD", "GND", "SCL", "SDA", "ADDR", None, "A0", "A1", "A2", "A3"]   # ALRT pin clipped off
    J2_ORDER = ["5", "1", "2", "3", "4"]                                             # GND first, then A0-A3
    U14_YC = (YA[2] + YB[0]) / 2
    COMP = {
        "U8": dict(kind="module", title="ADS1115 ADC on 5 V (I2C0 through U14)",
                   pins={n: f"A{1 + i}.0" for i, n in enumerate(U8_PINS3) if n},
                   bodies={"socket": socket("A", 0, 1, 10),
                           "pcb": box(X(5.5) - 14.0, YA[0] + 1.27 - 17.5, MOD_Z, X(5.5) + 14.0, YA[0] + 1.27, MOD_Z + 1.6),
                           "parts": box(X(5.5) - 6, YA[0] - 12, MOD_Z + 1.6, X(5.5) + 6, YA[0] - 4, MOD_Z + 3.0)},
                   covers=["A6.0"]),
        # Channels 3/4 of the module carry SCL/SDA; channels 1/2 (cols -1, 0) have no header pins.
        "U14": dict(kind="module", title="I2C level translator 3V3/5V (4-ch BSS138), across the bank gap",
                    pins={"HV": "A1.2", "GND2": "A2.2", "HSCL": "A3.2", "HSDA": "A4.2",
                          "LV": "B1.0", "GND": "B2.0", "LSCL": "B3.0", "LSDA": "B4.0"},
                    bodies={"socket_hv": socket("A", 2, 1, 4), "socket_lv": socket("B", 0, 1, 4),
                            "pcb": box(X(1.5) - 8.03, U14_YC - 6.67, MOD_Z, X(1.5) + 8.03, U14_YC + 6.67, MOD_Z + 1.6),
                            "parts": box(X(1.5) - 6, U14_YC - 3, MOD_Z + 1.6, X(1.5) + 6, U14_YC + 3, MOD_Z + 2.6)}),
        "J2": dict(kind="header", title="J2 ADC inputs (1x5: GND, A0-A3) on the ADS1115 strips",
                   pins={n: f"A{6 + i}.3" for i, n in enumerate(J2_ORDER)},
                   bodies={"plastic": pinheader("A", 3, 6, 10), "plug": mating("A", 3, 6, 10)}),
        # Pairs share SDI: A16 (CHT1/CHT2) and B10 (CHT3/CHT4). Bus order J1 -> CHT1 -> CHT2 -> CHT3 -> CHT4.
        "U3": card6("U3", "MAX31856 CHT1", "A", 16, "+y", row=4),
        "U4": card6("U4", "MAX31856 CHT2", "A", 11, "-y", row=3),
        "U5": card6("U5", "MAX31856 CHT3", "B", 10, "+y", row=4),
        "U6": card6("U6", "MAX31856 CHT4", "B", 5, "-y", row=3),
        # CS pull-ups. Wall-1 cards: pin 1 (body) on the card's Vin strip, pin 2 on its pulled-3Vo strip, which
        # is the CS junction. Wall-2 cards: their CS junctions are cols -1/0 of bank A (free under U14's unused
        # channels), next to J1, with lying pull-ups from the +3V rail.
        "R1": standing_r("10k CHT1 CS pull-up", "A21.2", "A20.2"),
        "R2": standing_r("10k CHT2 CS pull-up", "A11.4", "A12.4"),
        "R3": dict(kind="resistor", title="10k CHT3 CS pull-up (junction strip)", **lying_r(-1)),
        "R4": dict(kind="resistor", title="10k CHT4 CS pull-up (junction strip)", **lying_r(0)),
        # I2C0 3V3-side pull-ups on junction strips B16 (SDA) / B17 (SCL) next to the EEPROM pads; B18 is a
        # 3V3 junction for R12.
        "R11": standing_r("3.9k I2C0 SDA pull-up (3V3 side)", "B15.2", "B16.2"),
        "R12": standing_r("3.9k I2C0 SCL pull-up (3V3 side)", "B18.2", "B17.2"),
        "C1": dict(kind="capacitor", title="22 uF X5R 3V3 bulk", pins={"1": "R3V.3", "2": "RG.3"},
                   bodies={"body": box(X(3) - 2.0, Y_R3V - 0.8, 0, X(3) + 2.0, Y_RG1 + 0.8, 5.5)}),
        "C2": dict(kind="capacitor", title="100 nF X7R 3V3", pins={"1": "R3V.5", "2": "RG.5"},
                   bodies={"body": box(X(5) - 2.0, Y_R3V - 0.8, 0, X(5) + 2.0, Y_RG1 + 0.8, 4.5)}),
    }
    for ref, c in COMP.items():
        c.setdefault("covers", [])
        c.setdefault("blocks", [b[:2] + b[3:5] for n, b in c["bodies"].items()
                                if n.startswith(("socket", "plastic")) or c["kind"] == "capacitor"])
    # A card facing -y from row 3 has its face right over row 2 (0.06 mm off the hole centres): keep those holes
    # free so no lead is soldered under a card edge.
    for ref, bank, c0 in (("U4", "A", 11), ("U6", "B", 5)):
        COMP[ref]["covers"] += [f"{bank}{c}.2" for c in range(c0, c0 + 9)]
    JUNCTION = {"I2C1_SDA": ["J1:3", "seg:B-1.2"], "I2C1_SCL": ["J1:5", "seg:B0.2"],
                "I2C0_SDA": ["J1:27", "R11:2", "U14:LSDA"], "I2C0_SCL": ["J1:28", "R12:2", "U14:LSCL"]}
    PIGTAILS = {
        "U1": dict(title="ICM-20948 on a pigtail, 3V3 (mount it rigid on the airframe, away from the fan)",
                   exit=(1.6, 39.6),
                   pins={"VIN": "3V3", "GND": "GND", "SDA": "seg:B-1.2", "SCL": "seg:B0.2"}),
        "U7": dict(title="MS4525DO Pixhawk-style module on a pigtail: 5 V supply, 3.3 V I2C; C3 at the module",
                   exit=(1.6, 42.1),
                   pins={"VDD": "seg:R5V.-1", "GND": "GND", "SDA": "seg:B-1.2", "SCL": "seg:B0.2"}),
        "U2": dict(title="BME680 on a 10-20 cm pigtail, 3V3 (cabin air)", exit=(1.6, 44.6),
                   pins={"VIN": "3V3", "GND": "GND", "SDA": "seg:B4.2", "SCL": "seg:B3.2"}),
    }
    # J11 is not fitted: the EGT harness is soldered straight to the breakout pads and the top rails, and
    # carries the EGT chip selects as before (J12 on the extension carrier stays a connector).
    FLYING = {("U3", "CS"): "seg:A20.0", ("U4", "CS"): "seg:A12.1", ("U5", "CS"): "seg:A-1.2",
              ("U6", "CS"): "seg:A0.2",
              ("J12", "1"): "R3V.21", ("J12", "2"): "RG.21", ("J12", "6"): "RG.20",
              ("J12", "3"): "BO:CLK", ("J12", "4"): "BO:MOSI", ("J12", "5"): "BO:MISO",
              ("J12", "7"): "BO:#23", ("J12", "8"): "BO:CE0", ("J12", "9"): "BO:#24", ("J12", "10"): "BO:CE1"}
    OFF_HAT = OFF_HAT | {"J12"}
    DROPPED = {("J11", str(p)) for p in range(1, 11)}
    EXTRA_PINS = {("U14", "GND2"): "GND"}
    ROUTED_PRIM = True


# ---------------------------------------------------------------------------------------------------------
# Netlist
# ---------------------------------------------------------------------------------------------------------
def load_netlist() -> list[tuple[str, str, str]]:
    rows = []
    with open(HAT_HW / "netlist.csv", newline="") as f:
        for line in f:
            if line.startswith("#") or not line.strip():
                continue
            rows.append(line)
    out = []
    for r in csv.DictReader(rows):
        out.append((r["net"], r["ref"], r["pin"]))
    return NETLIST_PATCH(out) if NETLIST_PATCH else out


PIN_ALIAS = {("U14", "LSDA"): "LSDA", ("U14", "LSCL"): "LSCL", ("U14", "HSDA"): "HSDA",
             ("U14", "HSCL"): "HSCL", ("U14", "LV"): "LV", ("U14", "HV"): "HV", ("U14", "GND"): "GND"}


def node_hole(ref: str, pin: str) -> str | None:
    if (ref, pin) in FLY_HOLE:
        return FLY_HOLE[(ref, pin)]
    if ref == "J1":
        return f"J1.{pin}"
    c = COMP.get(ref)
    if not c:
        return None
    pin = PIN_ALIAS.get((ref, pin), pin)
    return c["pins"].get(pin.upper()) or c["pins"].get(pin)


# ---------------------------------------------------------------------------------------------------------
# Router: Manhattan A* on a half-pitch grid; wires may cross each other and lie over resistors,
# but never pass under a socket, a header or a capacitor.
# ---------------------------------------------------------------------------------------------------------
GX0, GY0, GS = 0.75, 0.96, 1.27
NX, NY = 51, 44


def gpt(x, y):
    return (round((x - GX0) / GS), round((y - GY0) / GS))


def gxy(i, j):
    return (round(GX0 + i * GS, 3), round(GY0 + j * GS, 3))


class Router:
    def __init__(self, blocks, joints=()):
        self.blocked = set()
        self.joint = {gpt(x, y) for x, y in joints}
        for i in range(NX):
            for j in range(NY):
                x, y = gxy(i, j)
                if x < 1.0 or x > BOARD_W - 0.8 or y < 1.0 or y > BOARD_H - 0.8 or y < Y_HIN + 1.4:
                    self.blocked.add((i, j))
                if NOTCH[0] <= x <= NOTCH[2] + 0.6 and NOTCH[1] - 0.6 <= y <= NOTCH[3] + 0.6:
                    self.blocked.add((i, j))
                for mx, my in MOUNT_HOLES:
                    if math.hypot(x - mx, y - my) < 2.6:
                        self.blocked.add((i, j))
                for (x0, y0, x1, y1) in blocks:
                    if x0 - 0.3 < x < x1 + 0.3 and y0 - 0.3 < y < y1 + 0.3:
                        self.blocked.add((i, j))
        self.used = defaultdict(int)

    def route(self, a, b, commit=True):
        s, t = gpt(*a), gpt(*b)
        start = (s, None)
        dist = {start: 0}
        pq = [(0, 0, s, None)]
        prev = {}
        while pq:
            f, g, p, d = heapq.heappop(pq)
            if p == t:
                break
            if dist.get((p, d), 1e9) < g:
                continue
            for nd, (di, dj) in enumerate(((1, 0), (-1, 0), (0, 1), (0, -1))):
                q = (p[0] + di, p[1] + dj)
                if not (0 <= q[0] < NX and 0 <= q[1] < NY):
                    continue
                if q in self.blocked and q != t:
                    continue
                cost = (g + 1 + (4 if d is not None and nd != d else 0) + 2 * self.used[q]
                        + (6 if q in self.joint and q != t else 0))
                key = (q, nd)
                if cost < dist.get(key, 1e9):
                    dist[key] = cost
                    prev[key] = (p, d)
                    h = abs(q[0] - t[0]) + abs(q[1] - t[1])
                    heapq.heappush(pq, (cost + h, cost, q, nd))
        ends = [k for k in dist if k[0] == t]
        if not ends:
            return None
        k = min(ends, key=lambda k: dist[k])
        path = [k[0]]
        while k in prev:
            k = prev[k]
            path.append(k[0])
        path.reverse()
        if not commit:
            return [gxy(*q) for q in path]
        for q in path[1:-1]:
            self.used[q] += 1
        pts = [path[0]]
        for i in range(1, len(path) - 1):
            a0, a1, a2 = path[i - 1], path[i], path[i + 1]
            if (a1[0] - a0[0], a1[1] - a0[1]) != (a2[0] - a1[0], a2[1] - a1[1]):
                pts.append(a1)
        pts.append(path[-1])
        poly = [gxy(*q) for q in pts]
        poly[0], poly[-1] = (round(a[0], 3), round(a[1], 3)), (round(b[0], 3), round(b[1], 3))
        return poly


# ---------------------------------------------------------------------------------------------------------
# Build: occupancy, hole allocation, wires, checks
# ---------------------------------------------------------------------------------------------------------
def build():
    errors, warnings = [], []
    holes, uf = build_board()
    occ: dict[str, str] = {}

    def occupy(h, who):
        if h not in holes:
            errors.append(f"{who}: hole {h} does not exist on the board map")
            return
        if not holes[h]["usable"]:
            errors.append(f"{who}: hole {h} cannot take a lead")
            return
        if h in occ:
            errors.append(f"hole {h}: {occ[h]} and {who} both need it")
            return
        occ[h] = who

    for ref, c in COMP.items():
        for pin, h in c["pins"].items():
            occupy(h, f"{ref}.{pin}")
        for h in c["covers"]:
            occupy(h, f"{ref} (under body)")

    FLY_HOLE.clear()
    for (ref, pin), target in FLYING.items():
        if target.startswith("seg:"):
            g = uf.find(target[4:])
            cands = [h for h, v in holes.items() if v["usable"] and h not in occ and uf.find(h) == g]
            if not cands:
                errors.append(f"flying {ref}.{pin}: no free hole on {target}")
                continue
            pad = COMP.get(ref, {}).get("cs_pad")
            h = min(cands, key=lambda h: (abs(holes[h]["x"] - pad[0]) + abs(holes[h]["y"] - pad[1])) if pad else 0)
        else:
            h = target
        occupy(h, f"flying {ref}.{pin}")
        FLY_HOLE[(ref, pin)] = h

    netlist = load_netlist()
    nets: dict[str, list[tuple[str, str]]] = defaultdict(list)
    for net, ref, pin in netlist:
        if net == "NC":
            continue
        nets[net].append((ref, pin))

    # Expected net of every connectivity group, from the component pins on it.
    group_net: dict[str, str] = {}
    skipped = set()
    for net, nodes in nets.items():
        for ref, pin in nodes:
            if (ref, pin) in DROPPED:
                continue
            if (ref, pin) not in FLY_HOLE and (ref in OFF_HAT | DNP | AT_SENSOR or ref in PIGTAILS):
                skipped.add(ref)
                continue
            h = node_hole(ref, pin)
            if h is None:
                errors.append(f"{net}: no placement for {ref}.{pin}")
                continue
            g = uf.find(h)
            if group_net.get(g, net) != net:
                errors.append(f"short on the board: {net} and {group_net[g]} meet at {h} before wiring")
            group_net[g] = net

    def free_holes(g):
        return [h for h, v in holes.items() if v["usable"] and h not in occ and uf.find(h) == g]

    def nearest_pair(ga, gb, need_a_spare=False):
        best = None
        ha, hb = free_holes(ga), free_holes(gb)
        for a in ha:
            for b in hb:
                d = abs(holes[a]["x"] - holes[b]["x"]) + abs(holes[a]["y"] - holes[b]["y"])
                if best is None or d < best[0]:
                    best = (d, a, b)
        return best

    # Collect the connections each net needs, as (net, hole_a, hole_b).
    plan: list[tuple[str, str, str]] = []
    pig_plan: list[tuple[str, str, str, str]] = []
    for net, nodes in nets.items():
        seq = []
        if net in JUNCTION:
            for item in JUNCTION[net]:
                kind, val = item.split(":", 1)
                if kind == "seg":
                    seq.append(uf.find(val))
                else:
                    seq.append(uf.find(node_hole(kind, val)))
        else:
            for ref, pin in nodes:
                if (ref, pin) in DROPPED or ((ref, pin) not in FLY_HOLE and ref in skipped):
                    continue
                h = node_hole(ref, pin)
                if h:
                    seq.append(uf.find(h))
        groups = []
        for g in seq:
            if g not in groups:
                groups.append(g)
        for g in groups:
            group_net.setdefault(g, net)
        if net in ("3V3", "GND", "5V"):
            # Prim: grow from the rail group, always adding the nearest unconnected group.
            root = uf.find({"3V3": "J1.1", "GND": "J1.6", "5V": "J1.2"}[net])
            done = [root]
            todo = [g for g in groups if g != root]
            while todo:
                best = None
                cands = []
                for g in todo:
                    for d in done:
                        p = nearest_pair(d, g)
                        if p:
                            cands.append((p[0], p[1], p[2], g))
                if cands and ROUTED_PRIM:
                    # Straight distance hides detours round sockets: route the closest few, keep the shortest.
                    probe = Router([b for c in COMP.values() for b in c["blocks"]])
                    def routed(cnd):
                        poly = probe.route((holes[cnd[1]]["x"], holes[cnd[1]]["y"]),
                                           (holes[cnd[2]]["x"], holes[cnd[2]]["y"]), commit=False)
                        return (len(poly) - 1) * GS if poly else 1e9
                    best = min(sorted(cands)[:8], key=routed)
                else:
                    for cnd in cands:                    # first strict minimum, as before
                        if best is None or cnd[0] < best[0]:
                            best = cnd
                if best is None:
                    errors.append(f"{net}: no free hole left to connect {', '.join(todo)}")
                    break
                _, a, b, g = best
                occupy(a, f"wire {net}")
                occupy(b, f"wire {net}")
                plan.append((net, a, b))
                done.append(g)
                todo.remove(g)
        else:
            for ga, gb in zip(groups, groups[1:]):
                p = nearest_pair(ga, gb)
                if not p:
                    errors.append(f"{net}: no free hole to join {ga} and {gb}")
                    continue
                occupy(p[1], f"wire {net}")
                occupy(p[2], f"wire {net}")
                plan.append((net, p[1], p[2]))

    # Pigtails
    for ref, pt in PIGTAILS.items():
        for pin, target in pt["pins"].items():
            net = next(n for n, nodes in nets.items() if (ref, pin) in nodes)
            if target.startswith("seg:"):
                cands = free_holes(uf.find(target[4:]))
            else:
                gs = [g for g, n in group_net.items() if n == net]
                cands = [h for g in gs for h in free_holes(g)]
            if not cands:
                errors.append(f"pigtail {ref}.{pin} ({net}): no free hole")
                continue
            ex, ey = pt["exit"]
            h = min(cands, key=lambda h: abs(holes[h]["x"] - ex) + abs(holes[h]["y"] - ey))
            occupy(h, f"pigtail {ref}.{pin}")
            pig_plan.append((ref, pin, net, h))

    # Route
    blocks = [b for c in COMP.values() for b in c["blocks"]]
    router = Router(blocks, [(holes[h]["x"], holes[h]["y"]) for h in occ])
    wires = []
    plan.sort(key=lambda w: abs(holes[w[1]]["x"] - holes[w[2]]["x"]) + abs(holes[w[1]]["y"] - holes[w[2]]["y"]))
    for net, a, b in plan:
        pa, pb = (holes[a]["x"], holes[a]["y"]), (holes[b]["x"], holes[b]["y"])
        poly = router.route(pa, pb)
        if poly is None:
            errors.append(f"{net}: cannot route {a} -> {b}")
            poly = [pa, pb]
        length = sum(abs(poly[i + 1][0] - poly[i][0]) + abs(poly[i + 1][1] - poly[i][1]) for i in range(len(poly) - 1))
        wires.append(dict(net=net, a=a, b=b, path=poly, length=round(length, 1), bends=len(poly) - 2,
                          color=net_color(net)))
    pig_paths = {}
    for ref, pin, net, h in pig_plan:
        ex, ey = PIGTAILS[ref]["exit"]
        poly = router.route((holes[h]["x"], holes[h]["y"]), (ex, ey))
        if poly is None:
            errors.append(f"pigtail {ref}.{pin}: cannot route to the board edge")
            poly = [(holes[h]["x"], holes[h]["y"]), (ex, ey)]
        pig_paths[(ref, pin)] = poly
    wires.sort(key=lambda w: (wire_stage(w["net"]), w["net"], w["a"]))
    for i, w in enumerate(wires, 1):
        w["id"] = i

    # ---- Independent check: rebuild connectivity from the placed data and compare with the netlist ----
    uf2 = UF()
    for k in uf.p:
        uf2.union(k, uf.find(k))
    for w in wires:
        uf2.union(w["a"], w["b"])
    for ref, pin, net, h in pig_plan:
        uf2.union(h, f"PIG:{ref}.{pin}")
    for net, nodes in nets.items():
        reps = set()
        for ref, pin in nodes:
            if (ref, pin) in DROPPED or ((ref, pin) not in FLY_HOLE and ref in OFF_HAT | DNP | AT_SENSOR):
                continue
            if ref in PIGTAILS:
                reps.add(uf2.find(f"PIG:{ref}.{pin}"))
            else:
                h = node_hole(ref, pin)
                if h:
                    reps.add(uf2.find(h))
        if len(reps) > 1:
            errors.append(f"{net}: not fully connected ({len(reps)} islands)")
    seen: dict[str, str] = {}
    for net, nodes in nets.items():
        for ref, pin in nodes:
            if (ref, pin) in DROPPED or ((ref, pin) not in FLY_HOLE and ref in OFF_HAT | DNP | AT_SENSOR):
                continue
            h = f"PIG:{ref}.{pin}" if ref in PIGTAILS else node_hole(ref, pin)
            if not h:
                continue
            r = uf2.find(h)
            if seen.get(r, net) != net:
                errors.append(f"SHORT: {net} and {seen[r]} are connected")
            seen[r] = net
    # NC pins must sit on a strip segment that carries nothing else
    for ref, c in COMP.items():
        for pin, h in c["pins"].items():
            nl = [n for n, nodes in nets.items() if (ref, PIN_ALIAS.get((ref, pin), pin)) in nodes]
            if nl:
                continue
            r = uf2.find(h)
            if (ref, pin) in EXTRA_PINS:
                if seen.get(r) != EXTRA_PINS[(ref, pin)]:
                    errors.append(f"{ref}.{pin} must be on {EXTRA_PINS[(ref, pin)]}")
                continue
            others = [n for rr, n in seen.items() if rr == r]
            if others:
                errors.append(f"{ref}.{pin} is unused but its strip carries {others[0]}")

    # ---- Body collisions ----
    items = [(ref, name, b) for ref, c in COMP.items() for name, b in c["bodies"].items()]
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            ra, na, a = items[i]
            rb, nb, b = items[j]
            if ra == rb:
                continue
            ov = [min(a[k + 3], b[k + 3]) - max(a[k], b[k]) for k in range(3)]
            if all(o > 0.05 for o in ov):
                errors.append(f"collision: {ra} {na} and {rb} {nb} overlap by "
                              f"{ov[0]:.1f} x {ov[1]:.1f} x {ov[2]:.1f} mm")
    for ref, c in COMP.items():
        for name, b in c["bodies"].items():
            if b[0] < -0.01 or b[3] > BOARD_W + 0.01 or b[1] < -0.01 or b[4] > BOARD_H + 0.01:
                warnings.append(f"{ref} {name} overhangs the board edge")

    long_w = [w for w in wires if w["length"] > 45]
    if long_w:
        warnings.append(f"{len(long_w)} wires are longer than 45 mm (cut-to-length solid wire, not kit jumpers)")
    return dict(holes=holes, uf=uf, occ=occ, wires=wires, pigtails=pig_plan, pig_paths=pig_paths,
                flying=dict(FLY_HOLE), errors=errors,
                warnings=warnings, skipped=sorted(skipped))


def wire_stage(net: str) -> int:
    order = [("3V3", 0), ("GND", 0), ("I2C1", 1), ("I2C0_S", 2), ("SPI1", 3), ("CHT", 3), ("5V", 5),
             ("_5V", 5), ("ADC", 5), ("SPI0", 6), ("EGT", 6)]
    for key, st in order:
        if key in net:
            return st
    return 9


# ---------------------------------------------------------------------------------------------------------
# Outputs
# ---------------------------------------------------------------------------------------------------------
def kit_jumper(w) -> str:
    if w["bends"] == 0:
        span = round(w["length"] / P)
        if 1 <= span <= 10 or span in (20, 30, 40, 50):
            return f"kit {span} hole{'s' if span > 1 else ''}"
    return "cut wire"


def flying_list(res) -> list[dict]:
    holes = res["holes"]
    netof = {(r, p): n for n, r, p in load_netlist()}
    out = []
    for (ref, pin), h in res.get("flying", {}).items():
        c = COMP.get(ref)
        out.append(dict(ref=ref, pin=pin, net=netof.get((ref, pin), "?"), hole=h, x=holes[h]["x"], y=holes[h]["y"],
                        pad=c.get("cs_pad") if c else None, to=None if c else f"{ref} pin {pin} (harness)",
                        color=net_color(netof.get((ref, pin), ""))))
    return out


def gen_json(res) -> dict:
    holes = res["holes"]
    strips = []
    for bank, ys in (("A", YA), ("B", YB)):
        for c in COLS:
            cut = CUTS.get(f"{bank}{c}")
            segs = [(0, 4)] if cut is None else [(0, cut), (cut + 1, 4)]
            for r0, r1 in segs:
                strips.append(dict(x=X(c), y0=ys[r0], y1=ys[r1], bank=bank, col=c))
    rails = [dict(name="+3V", y=Y_R3V, x0=X(COLS[0]), x1=X(COLS[-1])),
             dict(name="GND", y=Y_RG1, x0=X(COLS[0]), x1=X(COLS[-1])),
             dict(name="+5V", y=Y_R5V, x0=X(BOT_RAIL_COLS[0]), x1=X(BOT_RAIL_COLS[-1])),
             dict(name="GND", y=Y_RG2, x0=X(BOT_RAIL_COLS[0]), x1=X(BOT_RAIL_COLS[-1]))]
    cuts = [dict(bank=k[0], col=int(k[1:]), x=X(int(k[1:])),
                 y=((YA if k[0] == "A" else YB)[r] + (YA if k[0] == "A" else YB)[r + 1]) / 2)
            for k, r in CUTS.items()]
    comps = {}
    for ref, c in COMP.items():
        comps[ref] = dict(kind=c["kind"], title=c["title"], bodies=c["bodies"],
                          pins={p: [holes[h]["x"], holes[h]["y"]] for p, h in c["pins"].items()},
                          face=c.get("face"))
    pig = defaultdict(list)
    for ref, pin, net, h in res["pigtails"]:
        pig[ref].append(dict(pin=pin, net=net, hole=h, x=holes[h]["x"], y=holes[h]["y"], color=net_color(net),
                             path=res["pig_paths"][(ref, pin)]))
    return dict(board=dict(w=BOARD_W, h=BOARD_H, notch=NOTCH, mount_holes=MOUNT_HOLES, pitch=P),
                holes={k: [v["x"], v["y"], v["kind"]] for k, v in holes.items()},
                breakout={lab: [holes[f"BO:{lab}"]["x"], holes[f"BO:{lab}"]["y"]] for lab, _ in BREAKOUT},
                strips=strips, rails=rails, cuts=cuts, components=comps, flying=flying_list(res),
                variant=VARIANT,
                pigtails={r: dict(title=PIGTAILS[r]["title"], exit=PIGTAILS[r]["exit"], wires=v) for r, v in pig.items()},
                wires=res["wires"])


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def gen_svg(res) -> str:
    S = 14  # px per mm
    W, H = int(BOARD_W * S) + 520, int(BOARD_H * S) + 80
    o = []
    a = o.append
    a(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
      f'font-family="DejaVu Sans, Arial, sans-serif">')
    a('<rect width="100%" height="100%" fill="#ffffff"/>')
    a(f'<g transform="translate(40,40) scale({S})">')
    # board outline with notch
    nx0, ny0, nx1, ny1 = NOTCH
    a(f'<path d="M3,0 H{BOARD_W - 3} Q{BOARD_W},0 {BOARD_W},3 V{BOARD_H - 3} Q{BOARD_W},{BOARD_H} {BOARD_W - 3},{BOARD_H} '
      f'H3 Q0,{BOARD_H} 0,{BOARD_H - 3} V{ny1} H{nx1} V{ny0} H0 V3 Q0,0 3,0 Z" fill="#c62828" stroke="#7f0000" stroke-width="0.2"/>')
    for mx, my in MOUNT_HOLES:
        a(f'<circle cx="{mx}" cy="{my}" r="1.4" fill="#fff" stroke="#d4a017" stroke-width="0.5"/>')
    d = gen_json(res)
    for s in d["strips"]:
        a(f'<rect x="{s["x"] - 1.0}" y="{s["y0"] - 1.0}" width="2.0" height="{s["y1"] - s["y0"] + 2.0}" rx="0.5" '
          f'fill="#d4a017" opacity="0.85"/>')
    for r in d["rails"]:
        a(f'<rect x="{r["x0"] - 1.0}" y="{r["y"] - 0.9}" width="{r["x1"] - r["x0"] + 2.0}" height="1.8" rx="0.5" '
          f'fill="#d4a017" opacity="0.85"/>')
        a(f'<text x="{r["x1"] + 1.6}" y="{r["y"] + 0.55}" font-size="1.5" fill="#fff">{r["name"]}</text>')
    for k, (x, y, kind) in d["holes"].items():
        if kind == "j1":
            a(f'<circle cx="{x}" cy="{y}" r="0.75" fill="#d4a017"/><circle cx="{x}" cy="{y}" r="0.4" fill="#333"/>')
        else:
            a(f'<circle cx="{x}" cy="{y}" r="0.42" fill="#fff8e1" stroke="#8d6e00" stroke-width="0.1"/>')
    for lab, (x, y) in d["breakout"].items():
        a(f'<text x="{x}" y="{y - 0.9}" font-size="0.85" fill="#fff" text-anchor="middle">{esc(lab)}</text>')
    a(f'<text x="{X(0) - 1.6}" y="{Y_HIN + 0.4}" font-size="1.1" fill="#fff" text-anchor="end">J1 pin 1</text>')
    for c in d["cuts"]:
        a(f'<g stroke="#00e5ff" stroke-width="0.35"><line x1="{c["x"] - 1.1}" y1="{c["y"] - 0.6}" x2="{c["x"] + 1.1}" '
          f'y2="{c["y"] + 0.6}"/><line x1="{c["x"] - 1.1}" y1="{c["y"] + 0.6}" x2="{c["x"] + 1.1}" y2="{c["y"] - 0.6}"/></g>')
    # bodies (outlines)
    for ref, c in d["components"].items():
        for name, b in c["bodies"].items():
            x0, y0, _, x1, y1, _ = b
            if name in ("socket", "socket_lv", "socket_hv", "plastic"):
                a(f'<rect x="{x0}" y="{y0}" width="{x1 - x0}" height="{y1 - y0}" fill="#263238" opacity="0.55"/>')
            elif name in ("pcb",):
                fill = "#1e88e5" if c["kind"] != "card" else "#6a1b9a"
                a(f'<rect x="{x0}" y="{y0}" width="{x1 - x0}" height="{y1 - y0}" fill="{fill}" opacity="0.10" '
                  f'stroke="{fill}" stroke-width="0.25" stroke-dasharray="0.8 0.5"/>')
            elif name == "terminal":
                a(f'<rect x="{x0}" y="{y0}" width="{x1 - x0}" height="{y1 - y0}" fill="#43a047" opacity="0.12" '
                  f'stroke="#2e7d32" stroke-width="0.15" stroke-dasharray="0.4 0.3"/>')
            elif name == "body" and c["kind"] == "resistor":
                a(f'<rect x="{x0}" y="{y0}" width="{x1 - x0}" height="{y1 - y0}" rx="1" fill="#c8a165" stroke="#5d4037" stroke-width="0.12"/>')
            elif name == "body":
                a(f'<rect x="{x0}" y="{y0}" width="{x1 - x0}" height="{y1 - y0}" rx="0.6" fill="#ffb300" stroke="#5d4037" stroke-width="0.12"/>')
        pcb = c["bodies"].get("pcb") or c["bodies"].get("body") or c["bodies"].get("plastic")
        lx, ly = (pcb[0] + pcb[3]) / 2, (pcb[1] + pcb[4]) / 2
        if c["kind"] == "card":
            lx = (c["bodies"]["pcb"][0] + c["bodies"]["pcb"][3]) / 2
            ly = c["bodies"]["plastic"][1] + (-2.2 if c["face"] == "-y" else 4.6)
        if c["kind"] in ("resistor", "capacitor"):
            a(f'<text x="{lx}" y="{ly}" font-size="0.9" fill="#000" text-anchor="middle" '
              f'transform="rotate(-90 {lx} {ly})" dy="0.3">{ref}</text>')
        else:
            a(f'<text x="{lx}" y="{ly}" font-size="1.6" font-weight="bold" fill="#0d47a1" text-anchor="middle">{ref}</text>')
        for p, (x, y) in c["pins"].items():
            if c["kind"] in ("resistor", "capacitor"):
                continue
            a(f'<rect x="{x - 0.55}" y="{y - 0.55}" width="1.1" height="1.1" fill="#ffd54f" stroke="#000" stroke-width="0.12"/>')
            a(f'<text x="{x}" y="{y + 1.9 if c["kind"] != "card" or c["face"] == "+y" else y - 1.2}" '
              f'font-size="0.7" fill="#fff" text-anchor="middle">{esc(p)}</text>')
    # wires
    for w in d["wires"]:
        pts = " ".join(f"{x},{y}" for x, y in w["path"])
        a(f'<polyline points="{pts}" fill="none" stroke="#000" stroke-width="0.62" stroke-linejoin="round" opacity="0.5"/>')
        a(f'<polyline points="{pts}" fill="none" stroke="{w["color"]}" stroke-width="0.42" stroke-linejoin="round"/>')
        for x, y in (w["path"][0], w["path"][-1]):
            a(f'<circle cx="{x}" cy="{y}" r="0.5" fill="{w["color"]}" stroke="#fff" stroke-width="0.12"/>')
        mx, my = w["path"][len(w["path"]) // 2]
        a(f'<text x="{mx}" y="{my}" font-size="0.75" fill="#fff" stroke="#000" stroke-width="0.12" '
          f'paint-order="stroke" text-anchor="middle" dy="0.25">{w["id"]}</text>')
    for f in d["flying"]:
        if f["pad"]:
            px, py = f["pad"][0], f["pad"][1]
            a(f'<path d="M{f["x"]},{f["y"]} Q{(f["x"] + px) / 2 + 3},{(f["y"] + py) / 2} {px},{py}" fill="none" '
              f'stroke="{f["color"]}" stroke-width="0.35" stroke-dasharray="0.25 0.5" stroke-linecap="round"/>')
            a(f'<circle cx="{px}" cy="{py}" r="0.7" fill="#fff" stroke="{f["color"]}" stroke-width="0.3"/>')
            a(f'<text x="{px}" y="{py - 1.0}" font-size="0.8" fill="#fff" stroke="#000" stroke-width="0.1" '
              f'paint-order="stroke" text-anchor="middle">{f["ref"]} CS pad</text>')
        else:
            a(f'<circle cx="{f["x"]}" cy="{f["y"]}" r="0.9" fill="none" stroke="{f["color"]}" stroke-width="0.3" '
              f'stroke-dasharray="0.3 0.3"/>')
        a(f'<circle cx="{f["x"]}" cy="{f["y"]}" r="0.5" fill="{f["color"]}" stroke="#fff" stroke-width="0.12"/>')
    for ref, pt in d["pigtails"].items():
        for w in pt["wires"]:
            pts = " ".join(f"{x},{y}" for x, y in w["path"])
            a(f'<polyline points="{pts}" fill="none" stroke="{w["color"]}" stroke-width="0.32" stroke-dasharray="0.9 0.45"/>')
            a(f'<circle cx="{w["x"]}" cy="{w["y"]}" r="0.65" fill="none" stroke="{w["color"]}" stroke-width="0.3"/>')
            a(f'<text x="{w["x"] + 0.9}" y="{w["y"] - 0.7}" font-size="0.75" fill="#fff" stroke="#000" '
              f'stroke-width="0.1" paint-order="stroke">{ref}.{w["pin"]}</text>')
    a('</g>')
    # legend
    lx = int(BOARD_W * S) + 70
    a(f'<g transform="translate({lx},50)" font-size="15">')
    a('<text font-size="20" font-weight="bold">RB01HAT on the red Proto HAT</text>')
    a('<text y="24" font-size="13" fill="#555">Top view, J1 at the top. Concept: not built, not tested.</text>')
    y = 60
    for name, col in (("3V3", "3V3"), ("GND", "GND"), ("5V (U8, U14 HV, U7 supply)" if VARIANT == "nocut3" else "5V (U14 HV / U8 only)", "5V"), ("I2C SCL", "SCL"),
                      ("I2C SDA", "SDA"), ("SPI SCLK", "SCLK"), ("SPI MOSI", "MOSI"), ("SPI MISO", "MISO"),
                      ("chip selects", "CS"), ("ADC inputs", "ADC")):
        a(f'<line x1="0" y1="{y - 5}" x2="34" y2="{y - 5}" stroke="{NET_COLOR[col]}" stroke-width="6"/>'
          f'<text x="44" y="{y}">{esc(name)}</text>')
        y += 24
    y += 8
    a(f'<g stroke="#00e5ff" stroke-width="3"><line x1="4" y1="{y - 12}" x2="30" y2="{y + 2}"/>'
      f'<line x1="4" y1="{y + 2}" x2="30" y2="{y - 12}"/></g><text x="44" y="{y}">strip cut (both sides)</text>')
    y += 26
    a(f'<rect x="2" y="{y - 14}" width="30" height="14" fill="#263238" opacity="0.55"/>'
      f'<text x="44" y="{y}">socket / header body</text>')
    y += 26
    a(f'<rect x="2" y="{y - 14}" width="30" height="14" fill="#6a1b9a" opacity="0.15" stroke="#6a1b9a" '
      f'stroke-dasharray="4 3"/><text x="44" y="{y}">vertical card outline (shadow)</text>')
    y += 26
    a(f'<circle cx="16" cy="{y - 6}" r="7" fill="none" stroke="#d32f2f" stroke-width="3"/>'
      f'<text x="44" y="{y}">pigtail lead (dashed) lands here</text>')
    if d["flying"]:
        y += 26
        a(f'<line x1="0" y1="{y - 5}" x2="34" y2="{y - 5}" stroke="#9e9e9e" stroke-width="3" stroke-dasharray="2 4" '
          f'stroke-linecap="round"/><text x="44" y="{y}">flying CS wire to the card pad</text>')
    y += 34
    for line in ("Numbers on wires = wiring list order.", "Card pins: CS/SDI/SDO/SCK/GND/3Vo/VIN.",
                 "3Vo strips stay unconnected.", "Pin orders are assumptions:", "check your modules first."):
        a(f'<text y="{y}" font-size="13">{esc(line)}</text>')
        y += 19
    a('</g></svg>')
    return "\n".join(o)


def where(h: str) -> str:
    if h.startswith("BO:"):
        return f"breakout pad {h[3:]}"
    if h.startswith("R3V."):
        return f"+3V rail col {h[4:]}"
    if h.startswith("RG."):
        return f"top GND rail col {h[3:]}"
    if h.startswith("RGB."):
        return f"bottom GND rail col {h[4:]}"
    if h.startswith("R5V."):
        return f"+5V rail col {h[4:]}"
    if h.startswith("EE"):
        return f"EEPROM footprint pad {h[2:]}"
    bank, rest = h[0], h[1:]
    col, row = rest.split(".")
    return f"{bank}{row} col {col}"


def gen_md(res) -> str:
    title = {"nocut": "no strip cuts, ADC pod", "nocut2": "no strip cuts, no U14, flying chip selects",
             "nocut3": "no strip cuts, mixed 3V3/5V, U8 and U14 on the HAT"}.get(
        VARIANT, "with strip cuts")
    o = [f"# Wiring list - RB01HAT on the red Proto HAT ({title})", "",
         "Generated by `tools/layout.py gen` from the layout data and `../rb01hat/hardware/netlist.csv`. "
         "Do not edit by hand.", "",
         "**Concept only.** Nothing here has been built or tested. Pin orders of the modules are assumptions "
         "(see [02-layout.md](../02-layout.md)). Beep every strip and pin before you solder; the builder is "
         "responsible for the result.", "",
         "Hole names: `A0`..`A4` and `B0`..`B4` are the rows of the two strip banks (A next to J1), column "
         "numbers follow J1 (column 0 = pins 1/2, column 19 = pins 39/40; -1 is the first strip left of pin 1).",
         "", "## Strip cuts", "",
         "Cut each strip between the two rows given, on both copper sides (the board is double-sided).", "",
         "| Bank | Columns | Cut between |", "|---|---|---|"]
    byrow = defaultdict(list)
    for k, r in CUTS.items():
        byrow[(k[0], r)].append(int(k[1:]))
    for (bank, r), cols in sorted(byrow.items()):
        o.append(f"| {bank} | {', '.join(str(c) for c in sorted(cols))} | {bank}{r} / {bank}{r + 1} |")
    if not CUTS:
        o.append("| - | none | no strip is cut in this variant |")
    o += ["", "## Parts and where their pins go", "", "| Ref | Part | Pins |", "|---|---|---|"]
    for ref, c in COMP.items():
        pins = ", ".join(f"{p}={where(h)}" for p, h in c["pins"].items())
        o.append(f"| {ref} | {c['title']} | {pins} |")
    o += ["", "## Wires", "",
          "Build in stage order (stage = rb01hat priority). Colours follow the code in "
          "[04-diy-build.md](../../../rb01hat/docs/04-diy-build.md). `kit n holes` = straight U-jumper from the kit.",
          "", "| # | Stage | Net | From | To | Length mm | Bends | Wire |", "|---|---|---|---|---|---|---|---|"]
    for w in res["wires"]:
        o.append(f"| {w['id']} | {wire_stage(w['net'])} | {w['net']} | {where(w['a'])} | {where(w['b'])} | "
                 f"{w['length']} | {w['bends']} | {kit_jumper(w)} |")
    fl = flying_list(res)
    if fl:
        o += ["", "## Flying wires (chip selects)", "",
              "Stranded 26-28 AWG, soldered straight to the pad, routed above the board and tied down. "
              "The card CS pin is not fitted in the header, so nothing on the strip touches it.", "",
              "| Net | From | To |", "|---|---|---|"]
        for f in fl:
            to = f"{f['ref']} CS pad on the card" if f["pad"] else f"{f['to']} (in the EGT harness, R5-R8 at J12)"
            o.append(f"| {f['net']} | {where(f['hole'])} | {to} |")
    o += ["", "## Pigtails (stranded 26 AWG, strain-relieved at the board edge)", "",
          "| Sensor | Pin | Net | Lands on |", "|---|---|---|---|"]
    for ref, pin, net, h in res["pigtails"]:
        o.append(f"| {ref} | {pin} | {net} | {where(h)} |")
    o += ["", "## Not on this board", "",
          "- U9-U12 (EGT1-EGT4), J12 and the EGT CS pull-ups R5-R8: on the extension carrier, next to J12.",
          "- C3: at the MS4525DO pins, on the pigtail end.",
          *(["- U8 ADS1115, U14 translator and J2: on the ADC pod (small perfboard), joined by the U14 pigtail "
             "(3V3, 5V, GND, I2C0 SDA, I2C0 SCL)."] if VARIANT == "nocut" else []),
          *(["- U14 is not used: U8 runs on 3V3 and sits on I2C0 directly. ADC inputs must stay within 0-3.3 V "
             "(dividers for 0-5 V senders). This changes the rb01hat netlist and the rb-ems-go ADC scaling."]
            if VARIANT == "nocut2" else []),
          *(["- J11 is not fitted: the EGT harness is soldered to the breakout pads (SCLK, MOSI, MISO, CE0, CE1, "
             "#23, #24) and to the top rails (3V3, 2x GND). J12 on the extension carrier stays a connector.",
             "- U7 is a Pixhawk-style MS4525DO module: 5 V supply from the bottom rail, I2C at 3.3 V through its own "
             "regulator and translator. Check that your module has both before connecting it to I2C1."]
            if VARIANT == "nocut3" else []),
          "- U13 / R13 / TP1 (HAT EEPROM set): not fitted (DNP, as in rb01hat).",
          "- U17 / J13 (second ADC at 0x49, oil pressure): not fitted (DNP, as in rb01hat). This build reads oil "
          "pressure on J2 pin 2 (A1), with its own ems-adc.json (rb01hat doc 07). J2 pin 4 (A3) is the battery sense ground.", ""]
    return "\n".join(o)


def main(argv):
    cmd = argv[1] if len(argv) > 1 else "check"
    res = build()
    for w in res["warnings"]:
        print("WARN ", w)
    for e in res["errors"]:
        print("ERROR", e)
    nw = len(res["wires"])
    tot = sum(w["length"] for w in res["wires"])
    print(f"{nw} wires, {tot / 1000:.2f} m of wire, {len(res['pigtails'])} pigtail leads, {len(CUTS)} strip cuts")
    print(f"{len(res['errors'])} errors, {len(res['warnings'])} warnings")
    if res["errors"]:
        return 1
    if cmd == "gen":
        GEN.mkdir(parents=True, exist_ok=True)
        (GEN / "layout.json").write_text(json.dumps(gen_json(res), indent=1))
        (GEN / "soldering-map.svg").write_text(gen_svg(res))
        (GEN / "wiring-list.md").write_text(gen_md(res))
        print(f"wrote {GEN.relative_to(ROOT)}/layout.json, soldering-map.svg, wiring-list.md")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
