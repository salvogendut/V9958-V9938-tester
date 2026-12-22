# Turn the ROM image into a C array: cmake -DROM=in -DOUT=out -P embed_rom.cmake
file(READ "${ROM}" hex HEX)
string(LENGTH "${hex}" digits)
if(NOT digits EQUAL 16384)
  message(FATAL_ERROR "${ROM} must be exactly 8192 bytes")
endif()
string(REGEX REPLACE "(..)" "0x\\1," bytes "${hex}")
file(WRITE "${OUT}" "static const unsigned char vdptest_rom[8192] = {${bytes}};\n")
