#!/usr/bin/env python3
"""Run vdptest.rom in openMSX, clean and with injected faults.

usage: test_rom.py [case ...]      OPENMSX overrides the emulator command.

Bytes the ROM would send to the Pico are captured with a read watchpoint, so
this also checks the mailbox protocol that the cartridge firmware relies on.
Cases run in parallel, each with a private openMSX home so that neither your
settings nor another case can be affected.
"""
import os
import re
import shlex
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
BUILD = HERE / "build"

WORKERS = max(1, min(6, (os.cpu_count() or 2) // 2))


def command(home):
    """openMSX command line using HOME as its private settings directory."""
    custom = shlex.split(os.environ.get("OPENMSX", ""))
    if custom or shutil.which("openmsx"):
        return ["env", f"OPENMSX_HOME={home}"] + (custom or ["openmsx"])
    return ["flatpak", "run", f"--filesystem={HERE}",
            f"--env=OPENMSX_HOME={home}", "org.openmsx.openMSX"]

SYM = {m[1]: int(m[2], 16) for m in re.finditer(
    r"^(\w+) #([0-9A-F]+)", (BUILD / "vdptest.sym").read_text(), re.M)}

EU2P, EU2 = "C-BIOS_MSX2+_EU", "C-BIOS_MSX2_EU"


def at(label, action):
    return f"debug set_bp {SYM[label]:#x} {{}} {{{action}}}\n"


# name: (machine, fault, expected VDP, expected outcome of stages 1-6)
P, F, S = "PASS", "FAIL", "SKIP"
CASES = {
    "v9958": (EU2P, "", "V9958", [P] * 6),
    "v9938": (EU2, "", "V9938", [P] * 6),
    "v9958-ntsc": ("C-BIOS_MSX2+_JP", "", "V9958", [P] * 6),
    "msx1": ("C-BIOS_MSX1_EU", "", "MSX1", [F] + [S] * 5),
    "bad-id": (EU2P, at("ID_READ", "reg a 0x0e"), "UNKNOWN", [F] + [S] * 5),
    "vram-bit": (EU2P, at("VRAM_VERIFY", "vpoke 0x12345 [expr {[vpeek 0x12345] ^ 8}]"),
                 "V9958", [P, P, F, P, S, S]),
    "no-interrupt": (EU2P, at("INTS_OFF", "debug write {VDP regs} 1 0x40"),
                     "V9958", [P, P, P, F, P, P]),
    "command": (EU2P, at("CMD_FILLED", "vpoke 0x123 0"), "V9958", [P, P, P, P, F, P]),
    "sprites": (EU2P, at("SPRITE_WAIT", "debug write {VDP regs} 8 0x0a"),
                "V9958", [P, P, P, P, P, F]),
    "stuck-hr": (EU2P, at("OL1_READ", "reg a 0"), "V9958", [P, F, P, P, P, P]),
}


def run(name):
    machine, fault, vdp, stages = CASES[name]
    out = BUILD / f"{name}.txt"
    out.unlink(missing_ok=True)
    home = BUILD / "home" / name
    home.mkdir(parents=True, exist_ok=True)
    tcl = BUILD / f"{name}.tcl"
    tcl.write_text(f"""
set renderer none
set throttle off
set mute on
set ::tx {{}}
debug set_watchpoint read_mem {{0x5E00 0x5EFF}} {{}} {{
    lappend ::tx [expr {{$::wp_last_address & 255}}]
}}
{fault}
proc finish {{why}} {{
    set f [open {{{out}}} w]
    puts $f $why
    puts $f $::tx
    puts $f [machine_info time]
    puts $f [debug read {{VDP regs}} 7]
    for {{set r 0}} {{$r < 24}} {{incr r}} {{
        set line {{}}
        for {{set c 0}} {{$c < 40}} {{incr c}} {{
            append line [format %c [expr {{[vpeek [expr {{$r*40+$c}}]] & 127}}]]
        }}
        puts $f $line
    }}
    close $f
    exit
}}
debug set_bp {SYM['RESULT_SHOWN']:#x} {{}} {{finish done}}
after time 90 {{finish timeout}}
""")
    try:
        done = subprocess.run(
            command(home) + ["-machine", machine, "-carta", str(BUILD / "vdptest.rom"),
                   "-romtype", "Normal4000", "-script", str(tcl)],
            capture_output=True, text=True, timeout=50)
        log = done.stdout + done.stderr
    except subprocess.TimeoutExpired:
        log = "emulator did not exit"
    if not out.exists():
        return False, f"FAILED {name}: no result\n{log}"
    why, tx, when, backdrop, *screen = out.read_text(errors="replace").splitlines()
    tx = [int(v) for v in tx.split()]
    text = "".join(chr(b) for b in tx if b >= 32 or b in (10, 13))
    shown = "\n".join(screen)
    got = re.findall(r"^\s*\d [A-Z0-9 ]+?(PASS|FAIL|SKIP)\s*$", shown, re.M)
    ok_all = stages == [P] * 6
    problems = []
    if why != "done":
        problems.append(why)
    if got != stages:
        problems.append(f"stages {got}, expected {stages}")
    if f"VDP: {vdp}" not in shown:
        problems.append("wrong VDP name")
    if tx[:1] != [1] or tx[-1:] != [3 if ok_all else 4]:
        problems.append(f"mailbox framing {tx[:3]}...{tx[-3:]}")
    if f"RESULT: {'PASS' if ok_all else 'FAIL'}" not in text:
        problems.append("verdict missing from the mailbox text")
    if name == "vram-bit" and "VRAM 12345" not in shown:
        problems.append("wrong VRAM address")
    if machine != "C-BIOS_MSX1_EU" and int(backdrop) != (0xF2 if ok_all else 0xF6):
        problems.append(f"backdrop {backdrop}")
    report = [f"{'FAILED' if problems else 'ok':6} {name:13} {float(when):5.1f} s  "
              + "; ".join(problems)]
    if problems or "-v" in sys.argv:
        report += [line.rstrip() for line in screen if line.strip()]
        if problems:
            report.append(log)
    return not problems, "\n".join(report)


names = [a for a in sys.argv[1:] if a != "-v"] or list(CASES)
with ThreadPoolExecutor(WORKERS) as pool:
    results = list(pool.map(run, names))
print("\n".join(text for _, text in results))
sys.exit(not all(passed for passed, _ in results))
