# V9958-Tester-MSX-Cartridge validation, revision C0.2

Checked on 2026-12-22 with KiCad 10.0.8, openMSX 22.0, Pico SDK 2.2.0 and rp2040js 1.4.4. **Nothing here has run on real hardware.**

| Check | Result |
|---|---|
| Schematic ERC | 0 violations |
| PCB DRC with filled zones | 0 errors, 12 accepted warnings |
| Unconnected items / schematic parity issues | 0 / 0 |
| Slot-to-Pico trace, decoder and power paths (`tools/audit_msx_cartridge.py`) | Passed on the finished PCB |
| Outline and shell-post holes against other cartridges' design files (same script) | Passed |
| Polarity and packaged front silkscreen (`tools/polarity.py`) | Passed |
| Test ROM in openMSX | 10 of 10 cases |
| Pico binary in rp2040js | 8192 of 8192 ROM bytes, 10 of 10 replayed runs |

All DRC warnings are the Pico footprint's silkscreen outline crossing the edges of its tab, which is as narrow as the module.

The openMSX cases are C-BIOS machines with a V9958 (PAL and NTSC), a V9938 and an MSX1, plus six injected faults: wrong ID, one flipped VRAM bit, missing interrupt, corrupted command result, disabled sprites and a stuck HR flag. Each fault failed the intended stage. A clean run took 13.5 emulated seconds.

Not covered by these checks:

- Slot bus timing. The emulator ignores PIO delays and DMA latency; the figures in the [design notes](DESIGN-NOTES.md#read-timing) are estimates.
- Electrical behaviour, slot fit, and power with the MSX and USB connected together.
- Slot clock and `/INT` measurement, and the stall messages.
- Original manufacturer BIOSes and real VDPs.

| File | SHA-256 |
|---|---|
| [Gerbers](../fabrication/V9958-Tester-MSX-Cartridge-C0.2-gerbers.zip) | `f53847b25645402ff7809414e693ea4147b941b55bee739905b56b9d3610b0f2` |
| [UF2](../firmware/v9958_tester_msx.uf2) | `caeaa1d783bb61eac7aef3ccf03367f12e7473f58ccfa47ccf90b6d0957d51f2` |
| [Test ROM](../vdptest.rom) | `9e63cb86277863b814869803f6065844c172839080eceb46d71c916aedae256a` |
