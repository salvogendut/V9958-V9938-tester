# MSX cartridge bring-up

Do the first run in a machine with a known-good VDP. Switch the MSX off before inserting or removing the cartridge.

1. Check polarity: D1's band at the K mark, the long LED legs at `+`, and the C5 stripe away from `+`.
2. Measure from contact 45 (5 V) to contact 41 (GND). Expect about 2.2 kΩ from R3, possibly lower with the ICs fitted. Do not continue with a short.
3. With the cartridge out of the MSX, hold BOOTSEL, connect USB and copy `firmware/v9958_tester_msx.uf2`. Both LEDs should blink together.
4. Still on USB only, check for about 3.3 V at U1-U3 pin 20 and U4 pin 16. U3 pin 19 must be **high** (about 3.3 V). If it is low, the cartridge could drive an unpowered MSX.
5. Check that contact 45 stays close to 0 V. A higher voltage means D1 is reversed or leaking.
6. Disconnect USB, check that the board and the tab clear the slot and its surroundings, and note which way the machine's contact 1 faces.
7. Insert the cartridge, connect USB serial if wanted, and switch the MSX on. The tests take about 13 seconds after the BIOS starts the ROM.
8. Expect a steady green LED, a green result screen and six PASS lines.

If the machine does not start or behaves erratically, scope `/RD` (contact 14) against D0 (contact 34). Data must be stable before `/RD` rises, with the 35 ns setup time of a Z80A.

| Symptom | First checks |
|---|---|
| Red blinking, "slot clock 0 kHz" | No clock at contact 42: machine dead, contacts, U2 |
| Red blinking, clock near 3580 kHz | BIOS hung before the cartridge, or ROM not seen: U1-U4, contacts |
| "Stopped responding in stage n" | The machine crashed during that stage |
| Picture unreadable, red LED | Read the result over USB serial |
| Stage 2 fails only | Check the line counts on the result screen |
| Stage 4 fails | VDP `/INT`, or another device holding `/INT` low |
