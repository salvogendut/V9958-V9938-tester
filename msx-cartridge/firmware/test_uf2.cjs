// Run the built UF2 in the rp2040js emulator against a simulated MSX slot.
//
//   npm install rp2040js@1.4.4      (any directory; pass it through NODE_PATH)
//   node test_uf2.cjs firmware.uf2 vdptest.rom bootrom.ts stream.txt...
//
// bootrom.ts is demo/bootrom.ts from the rp2040js repository. Each stream is a
// result file written by ../rom/test_rom.py. This checks function, not timing:
// the emulator ignores PIO delay cycles, input synchronisers and DMA latency.
const fs = require('fs');
const { Simulator, USBCDC, GPIOPinState } = require('rp2040js');

const [uf2File, romFile, bootFile, ...streams] = process.argv.slice(2);
const rom = fs.readFileSync(romFile);
const boot = fs.readFileSync(bootFile, 'utf8').match(/0x[0-9a-f]+/g)
  .slice(-4096).map(Number);

const ROMSEL = 21, D0 = 13, GREEN = 26, RED = 28;
const READ_CYCLES = 60;         // 300 ns at 200 MHz: /RD low to data sampled

function machine() {
  const sim = new Simulator();
  const mcu = sim.rp2040;
  const quiet = () => {};
  mcu.logger = { debug: quiet, info: quiet, warn: quiet, error: console.error };
  mcu.loadBootrom(new Uint32Array(boot));
  const uf2 = fs.readFileSync(uf2File);
  for (let at = 0; at < uf2.length; at += 512) {
    const address = uf2.readUInt32LE(at + 12), size = uf2.readUInt32LE(at + 16);
    if ((address >>> 24) === 0x10)
      mcu.flash.set(uf2.subarray(at + 32, at + 32 + size), address - 0x10000000);
  }
  mcu.core.PC = 0x10000000;
  // Step PIO in lockstep with the core instead of from a host timer.
  for (const pio of mcu.pio) pio.run = () => {};
  let log = '', connected = false;
  const cdc = new USBCDC(mcu.usbCtrl);
  cdc.onDeviceConnected = () => { connected = true; };
  cdc.onSerialData = (data) => { log += Buffer.from(data).toString('latin1'); };
  mcu.gpio[ROMSEL].setInputValue(true);
  mcu.gpio[22].setInputValue(true);

  let debt = 0, cycles = 0;
  function run(count) {
    const nanos = 1e9 / mcu.clkSys;
    for (let i = 0; i < count; i++) {
      if (debt <= 0) debt += mcu.core.waiting ? 1 : mcu.core.executeInstruction();
      debt--;
      cycles++;
      if (!mcu.pio[0].stopped) mcu.pio[0].step();
      sim.clock.tick(nanos);
    }
  }
  function data() {
    let value = 0;
    for (let bit = 0; bit < 8; bit++)
      if (mcu.gpio[D0 + bit].value === GPIOPinState.High) value |= 1 << bit;
    return value;
  }
  // One slot read. Returns the byte seen when the Z80 would sample it.
  function read(offset) {
    for (let bit = 0; bit < 13; bit++)
      mcu.gpio[bit].setInputValue(Boolean((offset >> bit) & 1));
    run(8);
    mcu.gpio[ROMSEL].setInputValue(false);
    run(READ_CYCLES);
    const value = data();
    mcu.gpio[ROMSEL].setInputValue(true);
    run(20);
    return value;
  }
  return { mcu, run, read, log: () => log, connected: () => connected,
           cycles: () => cycles,
           led: (pin) => mcu.gpio[pin].value === GPIOPinState.High };
}

let failures = 0;
function check(ok, text) {
  console.log(`${ok ? 'ok    ' : 'FAILED'} ${text}`);
  if (!ok) failures++;
}

const m = machine();
while (m.mcu.pio[0].stopped && m.cycles() < 40e6) m.run(1000);
check(!m.mcu.pio[0].stopped, `slot interface started after ${m.cycles()} cycles`);
m.run(2000);
check(m.mcu.clkSys === 200e6, `system clock ${m.mcu.clkSys / 1e6} MHz`);
let wrong = 0, first = '';
for (let i = 0; i < rom.length; i++) {
  const offset = (i * 5) % rom.length;          // every byte, not in order
  const got = m.read(offset);
  if (got !== rom[offset] && !wrong++)
    first = ` first at ${offset.toString(16)}: ${got} not ${rom[offset]}`;
}
check(wrong === 0, `${rom.length} ROM reads, ${wrong} wrong${first}`);

while (!m.connected() && m.cycles() < 400e6) m.run(10000);
check(m.connected(), 'USB serial enumerated');
for (const file of streams) {
  const bytes = fs.readFileSync(file, 'latin1').split('\n')[1].split(' ').map(Number);
  const pass = bytes[bytes.length - 1] === 3;
  let stages = 0;                               // the number after a 2 may itself be 2
  for (let i = 0; i < bytes.length; i++) if (bytes[i] === 2) { stages++; i++; }
  const before = m.log().length;
  for (const byte of bytes) {
    m.read(0x1e00 + byte);
    for (let i = 0; i < 6; i++) { m.read(0x0010 + i); m.run(500); }
  }
  m.run(1200000);
  const log = m.log().slice(before);
  const text = bytes.filter((b) => b >= 32).map((b) => String.fromCharCode(b)).join('');
  const shown = log.replace(/[\r\n]/g, '');
  const lines = text.match(/\d [A-Z0-9 ]+?(PASS|FAIL|SKIP)/g) || [];
  check(m.led(GREEN) === pass && m.led(RED) === !pass &&
        log.includes(pass ? 'VERDICT: PASS' : 'VERDICT: FAIL') &&
        (log.match(/^stage \d: /gm) || []).length === stages &&
        lines.length === 6 && lines.every((line) => shown.includes(line)),
        `${file.split('/').pop()}: LED ${pass ? 'green' : 'red'}, log complete`);
  if (process.env.SHOW_LOG) console.log(log);
}
process.exit(failures ? 1 : 0);
