# MSX cartridge design notes

## Division of work

The MSX slot has no bus-request line, so a cartridge cannot take the VDP over. The Z80 runs the tests through ports `98h`-`9Bh`. The Pico is the ROM and the independent observer.

The Pico has 26 usable GPIOs, and the board uses all of them:

| GPIO | Use |
|---|---|
| 0-12 | A0-A12, through U1 and U2 |
| 13-20 | D0-D7, through U3 |
| 21 | `/ROMSEL` from U4 |
| 22 | `/INT`, through U2 |
| 26, 28 | Green and red LEDs |
| 27 | Slot clock, through U2 |

## Glue

- **U1, U2, U3** are SN74LVC245AN at 3.3 V. Their inputs accept the slot's 5 V levels. DIR is tied high, so each one works in a single direction. U3 drives the MSX data bus only while `/ROMSEL` is low.
- **U4**, an SN74AHC138N at 3.3 V, decodes A13-A15 with `/SLTSL` and `/RD`. Output `/Y2` is low only for reads of `4000h`-`5FFFh` in this slot. It must be an AHC part: its inputs accept 5 V when it is powered from 3.3 V, and a 74HC138 has clamp diodes that would not. Confirm this against the datasheet of the part you buy. [TI SN74AHC138](https://www.ti.com/product/SN74AHC138)
- U4's active-high enable is the slot's 5 V rail, with R3 as a bleeder. With the MSX off and USB connected, U3 therefore stays off and cannot drive an unpowered machine.
- **D1** feeds VSYS from the slot. The Pico has its own diode from USB, so both supplies may be connected and neither feeds the other.

## Mailbox

The board saves the `/WR` pin by sending bytes with reads. Reading `5E00h + n` sends byte `n` to the Pico. Codes 1 to 4 mean test started, stage number follows, passed and failed; everything else is ASCII for the USB log. `5F00h`-`5FFFh` is reserved for data in the other direction. On a plain ROM cartridge the reads have no effect.

## Read timing

One PIO state machine collects the address. Two chained DMA channels fetch the byte without the CPU. The estimate at 200 MHz, not yet measured:

| Step | Time |
|---|---:|
| U4 decode at 3.3 V | about 15 ns |
| Input synchroniser and the PIO's 4-cycle settling wait | 30 ns |
| Address capture, two DMA transfers and output | about 90 ns |
| U3 to the slot | about 10 ns |
| **Total from `/RD` low** | **about 145 ns** |

A 3.58 MHz Z80 leaves roughly 290 ns from `/RD` to data sampling in an opcode fetch, before counting the wait state that MSX adds to each one. Machines running the Z80 faster have less margin.

## PCB

- 100 x 88 mm, two layers, 1.6 mm. The part that enters the slot is 65 mm wide and 18 mm deep.
- Contact 1 is on the solder side at the right-hand end, seen from the component side. Side and order match the published PCB files of two other MSX cartridges.
- Contacts 44 and 46 are joined, as MSX cartridges do to signal insertion.
- The Pico's USB connector overhangs the top edge by 1 mm so that a plug housing clears the PCB.
- The board is meant to be used bare. It has not been fitted to any cartridge shell.

## Regeneration

`tools/msx_cartridge.py` holds the connection table and placement. `tools/aux_projects.py cartridge schematic|bom|board|finish` works as it does for the Revision B boards. Placement discards the routing; `finish` imports `docs/routed.ses` again. `tools/audit_msx_cartridge.py` traces the finished PCB against the slot pinout and the pin numbers in `firmware/main.c`.
