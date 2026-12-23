# Validation record, T0.1

All results come from design files. No board has been built.

| Check | Result |
|---|---|
| KiCad ERC | 0 violations |
| KiCad DRC with schematic parity | 0 errors, 0 unconnected, 12 accepted warnings |
| Slot contacts through the MSXhdmi_tn20k buffers and Tang holes to the Pico pins in the firmware source | Passed |
| Hole positions against the MSXhdmi_tn20k PCB file | All 40 within 0.05 mm |
| Pico wiring against our own cartridge, C0.2 | Identical on all 40 pins |
| Polarity marks and packaged silkscreen (`tools/polarity.py`) | Passed |

The DRC warnings are the Pico's silkscreen outline crossing the board edges.

The trace assumes that U3 pin 19 and U4 pin 5 of the cartridge PCB have been rewired as described in the [README](../README.md). It used the `Cartucho_MSX_Tang_Nano_20k_V9958.kicad_pcb` file, not a physical board. To repeat it, use KiCad's Python:

```sh
python3 tools/audit_tn20k_adapter.py path/to/Cartucho_MSX_Tang_Nano_20k_V9958.kicad_pcb
```

The firmware and ROM are unchanged; see the [cartridge validation record](../../msx-cartridge/docs/VALIDATION.md).

SHA-256 of the [Gerber archive](../fabrication/V9958-Tester-TN20K-Adapter-T0.1-gerbers.zip): `97f05ee16cc52ae7875e50407b3caaaf29f4574b621824ff5a25b0d5a05b41a5`

## Not tested

- Fit of the pins and the assembled height in a real MSX
- Bus timing, power draw and behaviour on a real MSX
- Whether physical MSXhdmi_tn20k boards match the design file
