# MSX cartridge tester

A Raspberry Pi Pico cartridge that tests the V9938 or V9958 **already fitted in an MSX2, MSX2+ or turbo R**. The Z80 runs the tests from an 8 KB ROM that the Pico serves. The Pico listens to progress, watches the slot clock and `/INT`, and reports on two LEDs and USB serial, even when the machine has no usable picture.

**Status: unbuilt prototype, revision C0.2.** The ROM has been run in openMSX and the Pico binary in an RP2040 emulator. Neither the board nor the bus timing has been tried on a real MSX. [What was checked](docs/VALIDATION.md)

| Assembled | Component side | Solder side |
|---|---|---|
| [![Assembled cartridge at an angle](docs/V9958-Tester-MSX-Cartridge-3D.png)](docs/V9958-Tester-MSX-Cartridge-3D.png) | [![Bare component side](docs/V9958-Tester-MSX-Cartridge-C0.2-bare-top.png)](docs/V9958-Tester-MSX-Cartridge-C0.2-bare-top.png) | [![Bare solder side](docs/V9958-Tester-MSX-Cartridge-C0.2-bare-bottom.png)](docs/V9958-Tester-MSX-Cartridge-C0.2-bare-bottom.png) |

The outline follows existing MSX cartridges. The Pico sits in a tab that stays above a standard shell, with its USB connector facing left. Print the [1:1 fit template](docs/V9958-Tester-MSX-Cartridge-C0.2-fit-template-1to1.pdf) at 100% and compare it with a real cartridge before ordering. Do not build C0.1: its body was too wide on the right for some slots.

To reuse a spare MSXhdmi_tn20k cartridge PCB instead, see the [Pico adapter](../msx-tn20k-adapter/).

## What it tests

| Stage | Check |
|---|---|
| 1 Identification | S#1 ID: 0 is V9938, 2 is V9958 |
| 2 Sync flags | Lines per frame counted from the S#2 HR and VR flags: about 262 in NTSC and 313 in PAL mode |
| 3 VRAM | Two address-dependent passes over 128 KiB, the second inverted |
| 4 Interrupts | VBlank interrupt rate, status flag and release of `/INT`; line-interrupt flag |
| 5 Command engine | HMMV fill, HMMM copy and LMMV with XOR, verified in VRAM |
| 6 Sprites | Collision flag set for overlapping sprites and clear for separate ones |

Full-screen red, green and blue follow, for you to judge by eye. The result screen then lists every stage on a green (pass) or red (fail) background. Press SPACE to test again. Stages 5 and 6 are skipped when VRAM fails, because they depend on it.

## Compared with the bench testers

- It cannot measure RGB levels or the real sync pins.
- A failure may come from the VDP, the VRAM or the motherboard. Confirm it on a bench tester before condemning the chip.
- The BIOS initialises the VDP before it starts a cartridge, so a badly damaged VDP can hang the machine first. The Pico then reports that the ROM never started, and prints the slot clock and `/INT` activity.
- Machines with 64 KiB of VRAM fail stage 3.

## LEDs

| Green | Red | Meaning |
|---|---|---|
| blinking | blinking | Waiting for the MSX to start the ROM |
| blinking | off | Testing |
| on | off | All stages passed |
| off | on | At least one stage failed |
| off | blinking | No sign of life for 15 seconds; USB serial names the stage |

## Files

- [Schematic](docs/V9958-Tester-MSX-Cartridge-Schematic.pdf), [BOM](docs/BOM.csv) and [design notes](docs/DESIGN-NOTES.md)
- [Fabrication files](fabrication/) and [bring-up procedure](docs/TEST-PROCEDURE.md)
- [Pico firmware](firmware/) and the [UF2 image](firmware/v9958_tester_msx.uf2)
- [Z80 source](rom/vdptest.asm) and the [ROM image](vdptest.rom), which also runs from an ordinary flash cartridge at `4000h` without the Pico
