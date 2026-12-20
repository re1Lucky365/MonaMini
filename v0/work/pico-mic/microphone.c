#include <stdint.h>
#include <string.h>
#include "pico/stdlib.h"
#include "hardware/clocks.h"
#include "hardware/dma.h"
#include "hardware/pio.h"
#include "tusb.h"
#include "inmp441.pio.h"
#include "microphone.h"

enum { sck = 20, ws = 21, sd = 22, sm = 0, rate = 48000, ring_bits = 12,
       words = (1u << ring_bits) / sizeof(uint32_t), mask = words - 1 };
static volatile uint32_t ring[words] __attribute__((aligned(1 << ring_bits)));
static int dma;
static uint offset, tail;
static bool active, buffered;
static uint32_t last_packet;
static int32_t dc;
static uint32_t head(void) {
    return (dma_channel_hw_addr(dma)->write_addr >> 2) & mask;
}
void mic_init(void) {
    pio_sm_claim(pio1, sm);
    offset = pio_add_program(pio1, &inmp441_program);
    pio_sm_config cfg = inmp441_program_get_default_config(offset);
    sm_config_set_in_pins(&cfg, sd);
    sm_config_set_sideset_pins(&cfg, sck);
    sm_config_set_in_shift(&cfg, false, true, 32);
    sm_config_set_fifo_join(&cfg, PIO_FIFO_JOIN_RX);
    sm_config_set_clkdiv(&cfg, (float)clock_get_hz(clk_sys) / (128 * rate));
    for (int n = sck; n <= sd; ++n) pio_gpio_init(pio1, n);
    gpio_pull_down(sd);
    pio_sm_set_consecutive_pindirs(pio1, sm, sd, 1, false);
    pio_sm_set_consecutive_pindirs(pio1, sm, sck, 2, true);
    pio_sm_set_pins_with_mask(pio1, sm, 0, (1u << sck) | (1u << ws));
    pio_sm_init(pio1, sm, offset, &cfg);
    dma = dma_claim_unused_channel(true);
    dma_channel_config d = dma_channel_get_default_config(dma);
    channel_config_set_transfer_data_size(&d, DMA_SIZE_32);
    channel_config_set_read_increment(&d, false);
    channel_config_set_write_increment(&d, true);
    channel_config_set_ring(&d, true, ring_bits);
    channel_config_set_dreq(&d, pio_get_dreq(pio1, sm, false));
    dma_channel_configure(dma, &d, ring, &pio1->rxf[sm],
                          dma_encode_endless_transfer_count(), true);
}
// Run the mic clocks only while the host requests input. The DMA waits
// for RX data. It does not consume any speaker DMA completions.
static void mic_start(void) {
    pio_sm_clear_fifos(pio1, sm);
    pio_sm_restart(pio1, sm);
    pio_sm_exec(pio1, sm, pio_encode_jmp(offset));
    tail = head();
    dc = 0;
    buffered = false;
    active = true;
    pio_sm_set_enabled(pio1, sm, true);
}
void mic_stop(void) {
    if (!active) return;
    pio_sm_set_enabled(pio1, sm, false);
    pio_sm_exec(pio1, sm, pio_encode_jmp(offset) | pio_encode_sideset(2, 0));
    active = buffered = false;
}
void mic_task(void) {
    if (active && (!tud_mounted() || tud_suspended() || time_us_32()-last_packet > 30000))
        mic_stop();
}
static int16_t from_word(uint32_t raw) {
    int32_t x = (int32_t)raw >> 8;
    // DC rejection around 30 Hz. Downmix 24 to 16 bits with 18 dB
    // voice gain, saturating before narrowing so peaks cannot wrap.
    dc += (x - dc) / 256;
    int32_t y = (x - dc) / 32;
    return (int16_t)(y < -32768 ? -32768 : y > 32767 ? 32767 : y);
}
bool tud_audio_tx_done_pre_load_cb(uint8_t port, uint8_t func, uint8_t ep, uint8_t alt) {
    (void)port; (void)func;
    if (ep != 0x84 || alt != 1) return true;
    last_packet = time_us_32();
    if (!active) mic_start();
    uint32_t h = head();
    __dmb();
    unsigned avail = (h - tail) & mask;
    int16_t data[49] = {0};
    unsigned n = 48;
    // Two milliseconds of slack. Vary by one sample for drift between
    // the USB host's SOF clock and the Pico's fractional PIO divider.
    if (avail > 336) {
        tail = (h - 144) & mask;
        avail = 144;
    }
    if (!buffered && avail >= 128) buffered = true;
    if (buffered && avail < 47) buffered = false;
    if (buffered) {
        n = avail > 168 ? 49 : avail < 120 ? 47 : 48;
        for (unsigned i = 0; i < n; i++) {
            data[i] = from_word(ring[tail]);
            tail = (tail + 1) & mask;
        }
    }
    return tud_audio_write(data, n * sizeof(int16_t)) == n * sizeof(int16_t);
}
