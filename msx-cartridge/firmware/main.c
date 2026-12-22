/*
 * MSX cartridge tester, RP2040 Pico firmware.
 *
 * Serves the 8 KB Z80 test ROM at #4000-#5FFF from PIO and DMA, decodes the
 * ROM's mailbox reads, watches the slot clock and /INT, and reports on two LEDs
 * and USB serial. The Z80 runs the tests; see ../rom/vdptest.asm.
 */
#include <stdio.h>

#include "pico/stdlib.h"
#include "hardware/clocks.h"
#include "hardware/dma.h"
#include "hardware/irq.h"
#include "hardware/pio.h"
#include "hardware/pwm.h"

#include "report.h"
#include "slot.pio.h"
#include "vdptest_rom.h"

enum {
    PIN_A0 = 0, PIN_D0 = 13, PIN_ROMSEL_N = 21, PIN_INT_N = 22,
    PIN_LED_GREEN = 26, PIN_CLOCK = 27, PIN_LED_RED = 28,
    ROM_SIZE = 8192,
    STALL_MS = 15000,       /* longer than the slowest stage */
};

static uint8_t rom[ROM_SIZE] __attribute__((aligned(ROM_SIZE)));
static volatile uint32_t int_edges;
static volatile uint8_t queue[1024];
static volatile uint16_t queue_head;
static uint16_t queue_tail;
static uint mailbox_sm;

static void __not_in_flash_func(mailbox_irq)(void) {
    while (!pio_sm_is_rx_fifo_empty(pio0, mailbox_sm)) {
        uint8_t byte = (uint8_t)(pio_sm_get(pio0, mailbox_sm) >> 24);
        uint16_t next = (queue_head + 1u) % sizeof(queue);
        if (next != queue_tail) {
            queue[queue_head] = byte;
            queue_head = next;
        }
    }
}

static void int_irq(uint gpio, uint32_t events) {
    (void)gpio;
    (void)events;
    ++int_edges;
}

static void start_rom(void) {
    for (uint i = 0; i < ROM_SIZE; ++i) rom[i] = vdptest_rom[i];

    for (uint pin = PIN_A0; pin < PIN_D0; ++pin) gpio_init(pin);
    gpio_init(PIN_ROMSEL_N);

    uint sm = (uint)pio_claim_unused_sm(pio0, true);
    uint offset = pio_add_program(pio0, &rom_read_program);
    pio_sm_config c = rom_read_program_get_default_config(offset);
    sm_config_set_in_pins(&c, PIN_A0);
    sm_config_set_out_pins(&c, PIN_D0, 8);
    sm_config_set_in_shift(&c, false, true, 32);
    sm_config_set_out_shift(&c, true, true, 8);
    for (uint pin = PIN_D0; pin < PIN_D0 + 8; ++pin) pio_gpio_init(pio0, pin);
    pio_sm_set_consecutive_pindirs(pio0, sm, PIN_D0, 8, true);
    pio_sm_init(pio0, sm, offset, &c);

    /* address: RX FIFO -> read address of DATA, which starts it.
       data:    ROM byte -> TX FIFO, then re-arms ADDRESS. */
    uint address = (uint)dma_claim_unused_channel(true);
    uint data = (uint)dma_claim_unused_channel(true);
    dma_channel_config d = dma_channel_get_default_config(data);
    channel_config_set_transfer_data_size(&d, DMA_SIZE_8);
    channel_config_set_read_increment(&d, false);
    channel_config_set_high_priority(&d, true);
    channel_config_set_chain_to(&d, address);
    dma_channel_configure(data, &d, &pio0->txf[sm], rom, 1, false);

    dma_channel_config a = dma_channel_get_default_config(address);
    channel_config_set_read_increment(&a, false);
    channel_config_set_high_priority(&a, true);
    channel_config_set_dreq(&a, pio_get_dreq(pio0, sm, false));

    /* The start-up word goes in before the DMA can touch the TX FIFO. */
    pio_sm_put(pio0, sm, (uintptr_t)rom >> 13);
    dma_channel_configure(address, &a, &dma_hw->ch[data].al3_read_addr_trig,
                          &pio0->rxf[sm], 1, true);
    pio_sm_set_enabled(pio0, sm, true);
}

static void start_mailbox(void) {
    mailbox_sm = (uint)pio_claim_unused_sm(pio0, true);
    uint offset = pio_add_program(pio0, &mailbox_program);
    pio_sm_config c = mailbox_program_get_default_config(offset);
    sm_config_set_in_pins(&c, PIN_A0);
    sm_config_set_in_shift(&c, true, false, 32);
    sm_config_set_out_shift(&c, true, false, 32);
    sm_config_set_fifo_join(&c, PIO_FIFO_JOIN_RX);
    pio_sm_init(pio0, mailbox_sm, offset, &c);
    pio_set_irq0_source_enabled(pio0, (enum pio_interrupt_source)
                                (pis_sm0_rx_fifo_not_empty + mailbox_sm), true);
    irq_set_exclusive_handler(PIO0_IRQ_0, mailbox_irq);
    irq_set_enabled(PIO0_IRQ_0, true);
    pio_sm_set_enabled(pio0, mailbox_sm, true);
}

static void start_clock_counter(void) {
    gpio_set_function(PIN_CLOCK, GPIO_FUNC_PWM);    /* GP27 = slice 5 input B */
    pwm_config cfg = pwm_get_default_config();
    pwm_config_set_clkdiv_mode(&cfg, PWM_DIV_B_RISING);
    pwm_init(pwm_gpio_to_slice_num(PIN_CLOCK), &cfg, false);
}

/* Slot clock in kHz. Takes 10 ms; the counter holds up to 6.5 MHz. */
static uint32_t clock_khz(void) {
    uint slice = pwm_gpio_to_slice_num(PIN_CLOCK);
    pwm_set_counter(slice, 0);
    uint64_t start = time_us_64();
    pwm_set_enabled(slice, true);
    busy_wait_us_32(10000);
    pwm_set_enabled(slice, false);
    uint32_t elapsed = (uint32_t)(time_us_64() - start);
    return pwm_get_counter(slice) * 1000u / elapsed;
}

static void leds(bool green, bool red) {
    gpio_put(PIN_LED_GREEN, green);
    gpio_put(PIN_LED_RED, red);
}

int main(void) {
    /* The ROM must answer before the MSX BIOS scans the slots, so it comes
       first. CMakeLists.txt selects 200 MHz to shorten the read path. */
    start_rom();
    start_mailbox();

    gpio_init(PIN_LED_GREEN);
    gpio_init(PIN_LED_RED);
    gpio_set_dir(PIN_LED_GREEN, GPIO_OUT);
    gpio_set_dir(PIN_LED_RED, GPIO_OUT);
    gpio_init(PIN_INT_N);
    gpio_set_irq_enabled_with_callback(PIN_INT_N, GPIO_IRQ_EDGE_FALL, true, int_irq);
    start_clock_counter();
    stdio_init_all();

    struct report report = {0};
    enum report_state shown = REPORT_WAITING;
    bool stalled = false;
    absolute_time_t deadline = make_timeout_time_ms(STALL_MS);
    absolute_time_t next_status = make_timeout_time_ms(2000);
    uint32_t last_ints = 0;

    while (true) {
        while (queue_tail != queue_head) {
            uint8_t byte = queue[queue_tail];
            queue_tail = (queue_tail + 1u) % sizeof(queue);
            bool begin = byte == TX_BEGIN && !report.want_stage;
            uint8_t before = report.stage;
            char c = report_byte(&report, byte);
            if (c) putchar_raw(c);
            if (begin) {
                puts("\r\n--- test started ---\r");
                shown = REPORT_RUNNING;     /* print every verdict, even a repeat */
            }
            if (report.stage != before && report.stage)
                printf("stage %u: %s\r\n", report.stage, report_stage_name(report.stage));
            stalled = false;
            deadline = make_timeout_time_ms(STALL_MS);
        }
        if (report.state != shown) {
            shown = report.state;
            if (shown == REPORT_PASSED) puts("VERDICT: PASS\r");
            if (shown == REPORT_FAILED) puts("VERDICT: FAIL\r");
        }

        /* A machine that hangs before or during the tests never reports. */
        if (!stalled && report.state <= REPORT_RUNNING && time_reached(deadline)) {
            stalled = true;
            if (report.state == REPORT_WAITING)
                puts("The test ROM has not started. See the clock reading below.\r");
            else
                printf("Stopped responding in stage %u (%s)\r\n", report.stage,
                       report_stage_name(report.stage));
        }

        if (time_reached(next_status)) {
            next_status = make_timeout_time_ms(2000);
            if (report.state == REPORT_WAITING || stalled) {
                uint32_t ints = int_edges;
                printf("slot clock %lu kHz, /INT edges in 2 s: %lu\r\n",
                       (unsigned long)clock_khz(), (unsigned long)(ints - last_ints));
                last_ints = ints;
            }
        }

        bool blink = (to_ms_since_boot(get_absolute_time()) / 250u) & 1u;
        if (stalled) leds(false, blink);                    /* red blinking */
        else if (report.state == REPORT_PASSED) leds(true, false);
        else if (report.state == REPORT_FAILED) leds(false, true);
        else if (report.state == REPORT_RUNNING) leds(blink, false);
        else leds(blink, blink);                            /* waiting */
        sleep_ms(1);
    }
}
