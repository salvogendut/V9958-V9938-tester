#!/usr/bin/env python3
"""Trace every used MSX slot contact to the Pico pin the firmware expects.

Run with KiCad's Python. Works on the released PCB, not on the generator tables.
"""
from pathlib import Path
import re

import pcbnew as p

ROOT = Path(__file__).resolve().parents[1]
board = p.LoadBoard(str(ROOT/"msx-cartridge/V9958-Tester-MSX-Cartridge.kicad_pcb"))
pads = {(fp.GetReference(), pad.GetNumber()): pad
        for fp in board.GetFootprints() for pad in fp.Pads()}


# Mechanical reference: other cartridges' dimensions from the contact centre.
CENTRE = 55.24
BOTTOM = 89.53


def net(ref, pin):
    return pads[ref, str(pin)].GetNetname()


# Contact numbers from the MSX cartridge slot definition.
A = [28, 27, 30, 29, 32, 31, 22, 21, 24, 17, 20, 19, 23, 26, 25, 18]
D = [34, 33, 36, 35, 38, 37, 40, 39]
SLTSL, INT, RD, CLOCK = 4, 8, 14, 42
GPIO = dict(zip(list(range(23)) + [26, 27, 28],
                [1,2,4,5,6,7,9,10,11,12,14,15,16,17,19,20,21,22,24,25,26,27,29,31,32,34]))


def through_245(source, direction):
    """Follow a net through a 74x245 whose DIR pin is tied high (A to B)."""
    for ref in ("U1", "U2", "U3"):
        assert net(ref, 1) == "/+3V3" == net(ref, 20) and net(ref, 10) == "/GND"
        for a in range(2, 10):
            ends = (net(ref, a), net(ref, 20 - a))
            if ends[0] == source and direction == "in":
                assert net(ref, 19) == "/GND"
                return ends[1]
            if ends[1] == source and direction == "out":
                assert net(ref, 19) == net("U4", 13)
                return ends[0]
    raise AssertionError(f"{source} does not reach a buffer")


source = (ROOT/"msx-cartridge/firmware/main.c").read_text()
pin = {name: int(value) for name, value in re.findall(r"PIN_(\w+) = (\d+)", source)}

for bit in range(13):
    assert through_245(net("J1", A[bit]), "in") == net("A1", GPIO[pin["A0"] + bit]), f"A{bit}"
for bit in range(8):
    assert through_245(net("J1", D[bit]), "out") == net("A1", GPIO[pin["D0"] + bit]), f"D{bit}"
assert through_245(net("J1", INT), "in") == net("A1", GPIO[pin["INT_N"]])
assert through_245(net("J1", CLOCK), "in") == net("A1", GPIO[pin["CLOCK"]])
assert net("U4", 13) == net("A1", GPIO[pin["ROMSEL_N"]])
# Decoder: C B A = A15 A14 A13 = 010 selects /Y2 (pin 13), #4000-#5FFF.
assert [net("U4", n) for n in (1, 2, 3, 4, 5)] == [net("J1", n) for n in (A[13], A[14], A[15], SLTSL, RD)]
assert net("U4", 6) == net("J1", 45) == net("J1", 47) == net("D1", 2)
assert net("D1", 1) == net("A1", 39) and net("A1", 40) in ("", "unconnected-(A1-VBUS-Pad40)")
assert net("J1", 41) == net("J1", 43) == "/GND"
assert net("J1", 44) == net("J1", 46) != ""            # cartridge-present switch
for ref, name in (("D2", "LED_GREEN"), ("D3", "LED_RED")):
    resistor = {"D2": "R1", "D3": "R2"}[ref]
    assert net(resistor, 1) == net("A1", GPIO[pin[name]]) and net(resistor, 2) == net(ref, 2)
for number in range(1, 51):
    pad = pads["J1", str(number)]
    assert pad.IsOnLayer(p.B_Cu if number % 2 else p.F_Cu)
    assert not pad.IsOnLayer(p.F_Cu if number % 2 else p.B_Cu)
    assert abs(p.ToMM(pad.GetPosition().x) - (CENTRE + 30.48 - 2.54*((number - 1)//2))) < 0.001
for number in (48, 50):
    assert net("J1", number).startswith("unconnected"), "12 V rail in use"
outline = p.SHAPE_POLY_SET()
assert board.GetBoardPolygonOutlines(outline, False)
for x, up, inside in ((-55.0, 23.1, True), (-55.0, 22.6, False), (-44.9, 10.4, True),
                      (-45.4, 10.4, False), (43.6, 10.4, True), (44.1, 40, False),
                      (32.3, 5, True), (32.8, 5, False), (-32.3, 5, True), (-32.8, 5, False),
                      (43.6, 65.2, True), (0, 65.6, False), (-4.6, 89.3, True)):
    assert outline.Contains(p.VECTOR2I_MM(CENTRE + x, BOTTOM - up)) == inside, (x, up)
for ref, x, up in (("H1", -28.1, 21.05), ("H2", 28.1, 15.95)):
    hole, = (pad for pad in board.FindFootprintByReference(ref).Pads())
    spot = hole.GetPosition()
    assert abs(p.ToMM(spot.x) - CENTRE - x) < 0.01 and abs(BOTTOM - p.ToMM(spot.y) - up) < 0.01
    assert p.ToMM(hole.GetDrillSize().x) == 4.9
print("Outline and shell-post holes match the reference cartridges")
print("26 Pico GPIOs, 50 slot contacts, decoder, buffers and power paths passed")
