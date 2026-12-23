# Pico adapter for an MSXhdmi_tn20k cartridge PCB

Turns an unused [MSXhdmi_tn20k](https://github.com/salvogendut/MSXhdmi_tn20k) PCB into the [MSX cartridge tester](../msx-cartridge/). The adapter plugs into the holes of the Tang Nano 20K and carries the Pico, the address decoder, the power diode and the LEDs. It uses the same [UF2 image](../msx-cartridge/firmware/v9958_tester_msx.uf2) and test ROM as our own cartridge.

**Status: unbuilt prototype, revision T0.1.** The connections were traced through both PCB design files. Nothing has been tried on real hardware.

| Mounted on the cartridge PCB | Adapter | Assembled, from above |
|---|---|---|
| [![Adapter mounted on the cartridge](docs/V9958-Tester-TN20K-Adapter-mounted-3D.png)](docs/V9958-Tester-TN20K-Adapter-mounted-3D.png) | [![Adapter at an angle](docs/V9958-Tester-TN20K-Adapter-3D.png)](docs/V9958-Tester-TN20K-Adapter-3D.png) | [![Assembled adapter from above](docs/V9958-Tester-TN20K-Adapter-top.png)](docs/V9958-Tester-TN20K-Adapter-top.png) |

| Bare component side | Bare solder side |
|---|---|
| [![Bare component side](docs/V9958-Tester-TN20K-Adapter-T0.1-bare-top.png)](docs/V9958-Tester-TN20K-Adapter-T0.1-bare-top.png) | [![Bare solder side](docs/V9958-Tester-TN20K-Adapter-T0.1-bare-bottom.png)](docs/V9958-Tester-TN20K-Adapter-T0.1-bare-bottom.png) |

Do not use this adapter on a WonderTANG PCB. Its module holes carry different signals.

## 1. Prepare the cartridge PCB

Fit U1-U4 (SN74LVC245AN), C1-C4 and C6 (100n). Leave out R1 and the Tang Nano. Then make two changes:

| Chip leg | Change | Reason |
|---|---|---|
| U3 pin 19 | Bend it out so that it does not touch the board. Wire it to **TP1** on the adapter | U3 may only drive the MSX data bus while the ROM is read |
| U4 pin 5 | Bend it out so that it does not touch the board. Wire it to **slot contact 8** | Brings `/INT` to the Pico in place of `/WR` |

Solder the `/INT` wire at the very top of contact 8, above the part that enters the slot. Contact 8 is on the component side, fourth from the right.

**Never insert the cartridge with U3 pin 19 still in the board.** The PCB ties it to GND, so U3 would drive the data bus all the time and fight the MSX.

## 2. Build the adapter

Parts are in the [BOM](docs/BOM.csv), with two 1x20 pin strips for J1. The holes in the cartridge PCB are drawn at 0.8 mm. Ordinary 0.64 mm square pins measure 0.9 mm across the corners, so test one first or use strips with thin round pins.

1. Fit the pin strips on the **underside**, pointing down. Use the cartridge PCB to hold them straight.
2. Fit the other parts. D1's band goes to K, the long LED legs to `+`, and the C8 stripe away from `+`.
3. Fit the Pico last, with USB to the right.
4. Trim the legs under the adapter and put insulating tape on the cartridge PCB below it.

## 3. Check before inserting

With the cartridge out of the MSX and no USB connected:

1. U3 pin 19 must be connected to TP1 and **not** to GND.
2. U3 pin 1 must be connected to GND.
3. U4 pin 5 must be connected to contact 8, and not to contact 13.
4. Contact 45 to contact 41 must read about 2.2 kΩ, possibly lower with the ICs fitted.

Load the UF2 over USB, still out of the MSX. Both LEDs should blink together.

5. U1-U4 pin 20 must be at about 3.3 V.
6. TP1 must be **high**, about 3.3 V. If it is low, do not insert the cartridge.
7. Contact 45 must stay close to 0 V.

Then follow the [cartridge bring-up procedure](../msx-cartridge/docs/TEST-PROCEDURE.md) from step 6. Its U4 decoder is U5 here, and its U2 clock input is U4 of the cartridge PCB.

## Wiring table

For building the adapter on perfboard. "Tang" is the hole number of the Tang Nano 20K, with pin 1 at the top right seen from the component side. Pins 1-20 run right to left, and 21-40 run left to right along the lower row.

| Signal | Pico pin | Tang hole | Other |
|---|---|---|---|
| A0, A1, A2, A3 | 1, 2, 4, 5 | 9, 8, 7, 6 | |
| A4, A5, A6, A7 | 6, 7, 9, 10 | 5, 4, 2, 1 | |
| A8, A9, A10, A11, A12 | 11, 12, 14, 15, 16 | 31, 32, 33, 34, 35 | |
| D0, D1, D2, D3 | 17, 19, 20, 21 | 17, 16, 15, 14 | |
| D4, D5, D6, D7 | 22, 24, 25, 26 | 13, 12, 11, 10 | |
| A13, A14, A15 | | 36, 37, 38 | U5 pins 1, 2, 3 |
| /SLTSL | | 30 | U5 pin 4 |
| /RD | | 23 | U5 pin 5 |
| /ROMSEL | 27 | | U5 pin 13, TP1 |
| /INT | 29 | 24 | |
| CLOCK | 32 | 29 | |
| Green LED | 31 | | R2 (470), then D2 anode |
| Red LED | 34 | | R3 (470), then D3 anode |
| 3.3 V | 36 | 19, 25 | U5 pin 16, C7 |
| Slot 5 V | | 40 | U5 pin 6, D1 anode, R4 (2.2k to GND) |
| VSYS | 39 | | D1 cathode (band), C8 + |
| GND | 3, 8, 13, 18, 23, 28, 33, 38 | **18**, 20, 26, 39 | U5 pin 8, LED cathodes, R4, C7, C8 |

Hole 18 is the direction input of U3. GND sets it to "Pico to MSX".

## Limits

- The decoder sits behind the cartridge PCB's buffers, so data reaches the MSX one buffer delay (a few nanoseconds) later than on our own cartridge. Bus timing is unproven on both.
- The adapter extends about 24 mm beyond the cartridge PCB's top edge, so a closed shell does not fit.
- The `/INT` and TP1 wires should be short.

## Files

- [Schematic](docs/V9958-Tester-TN20K-Adapter-Schematic.pdf), [validation record](docs/VALIDATION.md) and [fabrication files](fabrication/)
- Design source: [tools/tn20k_adapter.py](../tools/tn20k_adapter.py)
