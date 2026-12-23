#!/usr/bin/env python3
"""Trace every used slot contact through the host PCB and the adapter to the Pico.

Run with KiCad's Python and give the path of the host board:
    audit_tn20k_adapter.py Cartucho_MSX_Tang_Nano_20k_V9958.kicad_pcb
"""
from pathlib import Path
import re
import sys

import pcbnew as p

ROOT = Path(__file__).resolve().parents[1]


def load(path):
    board = p.LoadBoard(str(path))
    return {(fp.GetReference(), pad.GetNumber()): pad
            for fp in board.GetFootprints() for pad in fp.Pads()}


adapter = load(ROOT/"msx-tn20k-adapter/V9958-Tester-TN20K-Adapter.kicad_pcb")
cartridge = load(ROOT/"msx-cartridge/V9958-Tester-MSX-Cartridge.kicad_pcb")
host = load(sys.argv[1])


def net(board, ref, pin):
    return board[ref, str(pin)].GetNetname()


# The adapter must land on the Tang holes, seen from the same side.
origin = {name: board[ref, "1"].GetPosition() for name, board, ref in
          (("adapter", adapter, "J1"), ("host", host, "U6"))}
for pin in range(1, 41):
    a = adapter["J1", str(pin)].GetPosition() - origin["adapter"]
    b = host["U6", str(pin)].GetPosition() - origin["host"]
    assert abs(p.ToMM(a.x - b.x)) < 0.05 and abs(p.ToMM(a.y - b.y)) < 0.05, pin

# Nets of the host with the two rewired legs applied.
legs = {(ref, pin): net(host, ref, pin) for ref in ("U1", "U2", "U3", "U4") for pin in range(1, 21)}
assert legs["U3", 19] == "GND" and legs["U4", 5] == "WR"
legs["U3", 19] = "ROMSEL"
legs["U4", 5] = net(host, "CON1", 8)
tang = {}
for pin in range(1, 41):
    tang.setdefault(net(host, "U6", pin), []).append(net(adapter, "J1", pin))


def through(contact, to_slot=False):
    """Slot contact -> host buffer -> Tang hole -> adapter net."""
    signal = net(host, "CON1", contact)
    (ref, pin), = [key for key, name in legs.items() if name == signal]
    assert 2 <= pin <= 9
    assert legs[ref, 20] == "+3.3V" and legs[ref, 10] == "GND"
    if to_slot:
        assert ref == "U3" and tang[legs[ref, 1]] == ["/GND"]       # DIR low: B to A
    else:
        assert legs[ref, 1] == "+3.3V" and legs[ref, 19] == "GND"   # always A to B
    adapter_net, = tang[legs[ref, 20 - pin]]
    return adapter_net


A = [28, 27, 30, 29, 32, 31, 22, 21, 24, 17, 20, 19, 23, 26, 25, 18]
D = [34, 33, 36, 35, 38, 37, 40, 39]
SLTSL, INT, RD, CLOCK = 4, 8, 14, 42
GPIO = dict(zip(list(range(23)) + [26, 27, 28],
                [1,2,4,5,6,7,9,10,11,12,14,15,16,17,19,20,21,22,24,25,26,27,29,31,32,34]))
source = (ROOT/"msx-cartridge/firmware/main.c").read_text()
gpio = {name: int(value) for name, value in re.findall(r"PIN_(\w+) = (\d+)", source)}


def pico(number):
    return net(adapter, "A1", GPIO[number])


for bit in range(13):
    assert through(A[bit]) == pico(gpio["A0"] + bit), f"A{bit}"
for bit in range(8):
    assert through(D[bit], True) == pico(gpio["D0"] + bit), f"D{bit}"
assert through(INT) == pico(gpio["INT_N"])
assert through(CLOCK) == pico(gpio["CLOCK"])
assert [net(adapter, "U5", n) for n in (1, 2, 3, 4, 5)] == \
    [through(n) for n in (A[13], A[14], A[15], SLTSL, RD)]
romsel = pico(gpio["ROMSEL_N"])
assert net(adapter, "U5", 13) == net(adapter, "TP1", 1) == romsel
assert net(adapter, "U5", 16) == net(adapter, "A1", 36) == "/+3V3" and net(adapter, "U5", 8) == "/GND"

# Power: slot 5 V only reaches VSYS through D1; the Pico supplies the host's 3.3 V.
assert net(host, "CON1", 45) == net(host, "CON1", 47) == "+5V"
assert tang["+5V"] == ["/SLOT_5V"] and set(tang["+3.3V"]) == {"/+3V3"} and set(tang["GND"]) == {"/GND"}
assert net(adapter, "U5", 6) == net(adapter, "D1", 2) == net(adapter, "R4", 1) == "/SLOT_5V"
assert net(adapter, "D1", 1) == net(adapter, "A1", 39) == net(adapter, "C8", 1) == "/VSYS"
for led, resistor, name in (("D2", "R2", "LED_GREEN"), ("D3", "R3", "LED_RED")):
    assert net(adapter, resistor, 1) == pico(gpio[name])
    assert net(adapter, resistor, 2) == net(adapter, led, 2) and net(adapter, led, 1) == "/GND"
for pin in range(1, 41):
    names = [re.sub("^unconnected-.*", "", net(board, "A1", pin)) for board in (adapter, cartridge)]
    assert names[0] == names[1], f"Pico pin {pin} differs from our own cartridge"
print("Slot contacts, host buffers, Tang holes, adapter and Pico pins passed")
