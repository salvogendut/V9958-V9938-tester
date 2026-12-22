#ifndef REPORT_H
#define REPORT_H

/* Decoder for the byte stream sent by vdptest.rom. test_uf2.cjs checks it
   with streams captured from openMSX. */

#include <stdint.h>

enum { TX_BEGIN = 1, TX_STAGE = 2, TX_PASS = 3, TX_FAIL = 4 };

enum report_state {
    REPORT_WAITING,     /* the test ROM has not started */
    REPORT_RUNNING,
    REPORT_PASSED,
    REPORT_FAILED,
};

struct report {
    enum report_state state;
    uint8_t stage;      /* last stage announced, 1-6, 0 before the first */
    uint8_t want_stage; /* next byte is a stage number */
};

/* Consume one byte. Returns a character to forward to the log, or 0. */
char report_byte(struct report *r, uint8_t byte);
const char *report_stage_name(uint8_t stage);

#endif
