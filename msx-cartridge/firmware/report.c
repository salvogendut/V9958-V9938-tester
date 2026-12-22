#include "report.h"

char report_byte(struct report *r, uint8_t byte) {
    /* Stage 1 has the same value as TX_BEGIN, so a pending stage comes first. */
    if (byte == TX_BEGIN && !r->want_stage) {
        r->state = REPORT_RUNNING;
        r->stage = 0;
        r->want_stage = 0;
        return 0;
    }
    if (r->state == REPORT_WAITING) return 0;
    if (r->want_stage) {
        r->want_stage = 0;
        if (byte >= 1 && byte <= 6) r->stage = byte;
        return 0;
    }
    switch (byte) {
    case TX_STAGE: r->want_stage = 1; return 0;
    case TX_PASS: r->state = REPORT_PASSED; return 0;
    case TX_FAIL: r->state = REPORT_FAILED; return 0;
    default: break;
    }
    return byte == '\r' || byte == '\n' || (byte >= ' ' && byte < 127) ? (char)byte : 0;
}

const char *report_stage_name(uint8_t stage) {
    static const char *const names[] = {
        "start", "identification", "sync flags", "VRAM", "interrupts",
        "command engine", "sprite collision",
    };
    return names[stage <= 6 ? stage : 0];
}
