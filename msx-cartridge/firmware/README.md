# Cartridge firmware

`slot.pio` serves the ROM and picks out mailbox reads. `report.c` decodes them. `main.c` drives the LEDs, USB log, clock measurement and stall detection.

Build with Pico SDK 2.2.0. The ROM image `../vdptest.rom` is embedded at build time, so run `../rom/build.sh` (needs [RASM](https://github.com/EdouardBERGE/rasm)) first if you change the Z80 source.

```sh
export PICO_SDK_PATH=/path/to/pico-sdk
cmake -S . -B build -DPICO_BOARD=pico
cmake --build build -j4
```

## Tests

```sh
../rom/test_rom.py                      # ROM in openMSX: four machines and six injected faults
NODE_PATH=/path/to/node_modules node test_uf2.cjs build/v9958_tester_msx.uf2 \
    ../vdptest.rom bootrom.ts ../rom/build/v9958.txt ../rom/build/vram-bit.txt
```

The second test runs the UF2 in the [rp2040js](https://github.com/wokwi/rp2040js) emulator. It reads all 8192 bytes through simulated slot cycles, then replays mailbox bytes captured by the first test. It does not check timing.
