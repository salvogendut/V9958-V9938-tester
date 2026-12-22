#!/bin/sh
# Assemble vdptest.rom. RASM may be set to a specific assembler binary.
set -e
cd "$(dirname "$0")"
mkdir -p build
"${RASM:-rasm}" vdptest.asm -ob build/vdptest.rom -os build/vdptest.sym -s
cp build/vdptest.rom ../vdptest.rom
